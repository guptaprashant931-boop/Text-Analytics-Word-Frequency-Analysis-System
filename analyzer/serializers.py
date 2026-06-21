"""
serializers.py
---------------
DRF serializers convert our Django model instances <-> JSON for the API.
Think of them as the "translation layer" between Python objects and the
JSON that the frontend (or Postman/curl) sends and receives.
"""

from rest_framework import serializers
from .models import Document, WordFrequency


class WordFrequencySerializer(serializers.ModelSerializer):
    """Represents a single word's stats -- used inside the report endpoints."""

    class Meta:
        model = WordFrequency
        fields = ["word", "count", "rank"]


class DocumentListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for LIST views (GET /api/documents/).
    We deliberately leave out raw_text/cleaned_text here because they can
    be large -- list views should stay fast and small.
    """

    class Meta:
        model = Document
        fields = [
            "id", "title", "status", "uploaded_at",
            "total_word_count", "unique_word_count",
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):
    """
    Full serializer for DETAIL views (GET /api/documents/<id>/).
    Includes the cleaned text and the top frequencies nested inline.
    """

    # `source='word_frequencies'` pulls from the related_name we set on
    # the ForeignKey in models.py. We only show the top 20 here; the
    # dedicated /report/ endpoint supports pagination for the full list.
    top_words = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id", "title", "status", "uploaded_at",
            "raw_text", "cleaned_text",
            "total_word_count", "unique_word_count",
            "top_words",
        ]

    def get_top_words(self, obj):
        qs = obj.word_frequencies.all()[:20]
        return WordFrequencySerializer(qs, many=True).data


class DocumentUploadSerializer(serializers.ModelSerializer):
    """
    Used for STEP 3: the upload endpoint.
    Accepts EITHER a file upload OR raw pasted text (both optional here;
    the view itself enforces that at least one was provided).
    """

    text = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Document
        fields = ["title", "uploaded_file", "text"]
