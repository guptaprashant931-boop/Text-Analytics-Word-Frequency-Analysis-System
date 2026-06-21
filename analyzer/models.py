"""
models.py
---------
Defines the database schema for the Text Analytics & Word Frequency
Analysis System.

We have two tables (models):

1. Document       -> stores every text file the user uploads, along with
                      its raw text and a cleaned/normalized version.
2. WordFrequency   -> stores ONE ROW PER (document, word) pair, along with
                      how many times that word appeared and its rank
                      inside that document. Storing this in the database
                      (instead of recomputing it every time) is what lets
                      us write fast, efficient SQL queries later for
                      analytical reporting (Step 4 of the assignment).
"""

from django.db import models


class Document(models.Model):
    """
    Represents a single uploaded text dataset (a .txt file, or text typed
    directly through the API).
    """

    # A human-friendly name for the document. If the user uploads a file,
    # we default this to the file name.
    title = models.CharField(max_length=255)

    # The actual uploaded file is stored on disk; Django keeps the path
    # in the database. upload_to='uploads/' means files land in
    # MEDIA_ROOT/uploads/
    uploaded_file = models.FileField(upload_to="uploads/", blank=True, null=True)

    # The untouched, original text exactly as it was submitted.
    raw_text = models.TextField()

    # The text AFTER cleaning (lowercased, punctuation stripped, stopwords
    # removed, etc). We keep both raw and cleaned so nothing is lost.
    cleaned_text = models.TextField(blank=True)

    # Basic bookkeeping fields.
    uploaded_at = models.DateTimeField(auto_now_add=True)

    # Quick stats we calculate once at processing time and cache here,
    # so listing documents doesn't require re-scanning all their words.
    total_word_count = models.IntegerField(default=0)
    unique_word_count = models.IntegerField(default=0)

    # STATUS lets the frontend show "processing..." vs "done" if we ever
    # move analysis to a background task (e.g. Celery) later.
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processed", "Processed"),
        ("failed", "Failed"),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")

    class Meta:
        ordering = ["-uploaded_at"]  # newest documents first by default

    def __str__(self):
        return f"{self.title} ({self.status})"


class WordFrequency(models.Model):
    """
    One row = one word's frequency statistics within ONE document.

    Example: if document #3 contains the word "python" 12 times, there
    will be exactly one row: (document_id=3, word='python', count=12).

    Storing frequencies as rows (instead of one big JSON blob) is what
    makes SQL-level aggregation/reporting possible -- we can GROUP BY,
    ORDER BY, SUM, etc. directly in the database, which is fast even for
    very large datasets.
    """

    document = models.ForeignKey(
        Document, related_name="word_frequencies", on_delete=models.CASCADE
    )
    word = models.CharField(max_length=100, db_index=True)  # indexed: filtered/grouped a lot
    count = models.IntegerField(default=0)
    rank = models.IntegerField(default=0)  # 1 = most frequent word in this document

    class Meta:
        ordering = ["rank"]
        # A given word should only appear once per document (we increment
        # `count` instead of creating duplicate rows).
        unique_together = ("document", "word")
        indexes = [
            models.Index(fields=["document", "rank"]),
            models.Index(fields=["word"]),
        ]

    def __str__(self):
        return f"{self.word} ({self.count}) in doc#{self.document_id}"
