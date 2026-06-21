"""
views.py
--------
This file wires together everything: it exposes the HTTP API endpoints
described in the project requirements.

    STEP 3: Upload + processing endpoint
            -> POST /api/documents/upload/

    STEP 4: Ranked reports + analytical SQL queries
            -> GET  /api/documents/                (list)
            -> GET  /api/documents/<id>/            (detail w/ top words)
            -> GET  /api/documents/<id>/report/      (full ranked report)
            -> GET  /api/analytics/top-words/        (cross-document SQL aggregation)
            -> GET  /api/analytics/summary/          (raw SQL summary stats)
"""

from django.db import connection
from django.db.models import Sum, Count
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework.generics import ListAPIView, RetrieveAPIView

from .models import Document, WordFrequency
from .serializers import (
    DocumentListSerializer,
    DocumentDetailSerializer,
    WordFrequencySerializer,
)
from .text_utils import compute_word_frequencies


# ---------------------------------------------------------------------------
# STEP 3: Upload & process a document
# ---------------------------------------------------------------------------
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def upload_document(request):
    """
    POST /api/documents/upload/

    Accepts multipart/form-data with:
        - title          (optional, string)
        - uploaded_file   (optional, a .txt file)
        - text            (optional, raw text pasted directly)

    At least ONE of `uploaded_file` or `text` must be provided.

    Pipeline:
        1. Read the raw text (from file or from the `text` field).
        2. Create the Document row (status="pending").
        3. Run compute_word_frequencies() -> clean + tokenize + count + rank.
        4. Bulk-create WordFrequency rows for every unique word.
        5. Mark the Document as "processed" and save summary stats.
    """
    title = request.data.get("title", "").strip()
    uploaded_file = request.FILES.get("uploaded_file")
    pasted_text = request.data.get("text", "")

    if not uploaded_file and not pasted_text:
        return Response(
            {"error": "Provide either 'uploaded_file' or 'text'."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Work out the raw text content and a sensible default title.
    if uploaded_file:
        raw_bytes = uploaded_file.read()
        raw_text = raw_bytes.decode("utf-8", errors="ignore")
        if not title:
            title = uploaded_file.name
    else:
        raw_text = pasted_text
        if not title:
            title = "Pasted text"

    # Create the Document row first (uploaded_file is saved automatically
    # by Django's FileField if it was provided).
    document = Document.objects.create(
        title=title,
        uploaded_file=uploaded_file if uploaded_file else None,
        raw_text=raw_text,
        status="pending",
    )

    try:
        cleaned_text, ranked, total_count, unique_count = compute_word_frequencies(raw_text)

        # Build WordFrequency rows in memory first, then bulk_create them
        # in a SINGLE database round-trip. This is far more efficient
        # than calling .save() in a loop (which would be N separate
        # INSERT statements for a document with N unique words).
        word_freq_objects = [
            WordFrequency(
                document=document,
                word=item["word"],
                count=item["count"],
                rank=item["rank"],
            )
            for item in ranked
        ]
        WordFrequency.objects.bulk_create(word_freq_objects)

        document.cleaned_text = cleaned_text
        document.total_word_count = total_count
        document.unique_word_count = unique_count
        document.status = "processed"
        document.save()

    except Exception as exc:
        document.status = "failed"
        document.save()
        return Response(
            {"error": f"Processing failed: {exc}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    serializer = DocumentDetailSerializer(document)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------------------
# STEP 4a: List & detail views (standard DRF generic views)
# ---------------------------------------------------------------------------
class DocumentListView(ListAPIView):
    """GET /api/documents/  -> list every uploaded document (lightweight)."""

    queryset = Document.objects.all()
    serializer_class = DocumentListSerializer


class DocumentDetailView(RetrieveAPIView):
    """GET /api/documents/<id>/  -> full detail + top 20 words."""

    queryset = Document.objects.all()
    serializer_class = DocumentDetailSerializer


# ---------------------------------------------------------------------------
# STEP 4b: Ranked report for ONE document (supports ?top=N)
# ---------------------------------------------------------------------------
@api_view(["GET"])
def document_report(request, pk):
    """
    GET /api/documents/<id>/report/?top=20

    Returns the FULL ranked word-frequency report for a single document,
    using the database's own ORDER BY (via the `rank` field we stored at
    upload time) rather than re-sorting in Python every time.
    """
    try:
        document = Document.objects.get(pk=pk)
    except Document.DoesNotExist:
        return Response({"error": "Document not found."}, status=404)

    top_n = int(request.query_params.get("top", 50))

    # This compiles to:
    #   SELECT * FROM analyzer_wordfrequency
    #   WHERE document_id = %s
    #   ORDER BY rank ASC
    #   LIMIT %s
    qs = document.word_frequencies.all().order_by("rank")[:top_n]

    return Response(
        {
            "document": document.title,
            "total_word_count": document.total_word_count,
            "unique_word_count": document.unique_word_count,
            "results": WordFrequencySerializer(qs, many=True).data,
        }
    )


# ---------------------------------------------------------------------------
# STEP 4c: Cross-document analytics using the Django ORM's SQL aggregation
# ---------------------------------------------------------------------------
@api_view(["GET"])
def top_words_across_documents(request):
    """
    GET /api/analytics/top-words/?top=20

    Finds the most frequent words ACROSS ALL documents combined.

    This uses Django's ORM aggregation, which is translated into a single
    efficient SQL query:

        SELECT word, SUM(count) AS total_count, COUNT(document_id) AS doc_appearances
        FROM analyzer_wordfrequency
        GROUP BY word
        ORDER BY total_count DESC
        LIMIT %s;

    Doing this in the database (GROUP BY + SUM) is dramatically faster
    than pulling every row into Python and summing manually -- especially
    once you have many documents.
    """
    top_n = int(request.query_params.get("top", 20))

    qs = (
        WordFrequency.objects
        .values("word")                                   # GROUP BY word
        .annotate(
            total_count=Sum("count"),                      # SUM(count)
            doc_appearances=Count("document", distinct=True),  # # of docs containing the word
        )
        .order_by("-total_count")[:top_n]
    )

    return Response({"top_n": top_n, "results": list(qs)})


@api_view(["GET"])
def analytics_summary(request):
    """
    GET /api/analytics/summary/

    Demonstrates writing a RAW SQL query directly (using Django's
    `connection.cursor()`), for cases where the ORM's query builder
    doesn't express what we need (or for showing raw SQL skill).

    Returns overall dataset statistics: total documents, total words
    processed, and the single most common word overall.
    """
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM analyzer_document)                AS total_documents,
                (SELECT COALESCE(SUM(count), 0) FROM analyzer_wordfrequency) AS total_words_counted,
                (SELECT COUNT(DISTINCT word) FROM analyzer_wordfrequency)    AS distinct_words_overall
            """
        )
        row = cursor.fetchone()
        columns = [col[0] for col in cursor.description]
        summary = dict(zip(columns, row))

        # Second query: the single most frequent word across the whole
        # dataset (raw SQL GROUP BY + ORDER BY + LIMIT 1).
        cursor.execute(
            """
            SELECT word, SUM(count) AS total_count
            FROM analyzer_wordfrequency
            GROUP BY word
            ORDER BY total_count DESC
            LIMIT 1
            """
        )
        top_row = cursor.fetchone()
        summary["most_common_word"] = (
            {"word": top_row[0], "total_count": top_row[1]} if top_row else None
        )

    return Response(summary)
