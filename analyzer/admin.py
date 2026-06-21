"""
admin.py
--------
Registers our models with Django's built-in admin site, so we can
inspect uploaded documents and their word frequencies at /admin/
without writing any extra UI. Handy for debugging during development.
"""

from django.contrib import admin
from .models import Document, WordFrequency


class WordFrequencyInline(admin.TabularInline):
    """Shows a document's top words inline on its own admin page."""
    model = WordFrequency
    extra = 0
    ordering = ["rank"]
    max_num = 25  # don't flood the admin page with every single word


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "status", "total_word_count", "unique_word_count", "uploaded_at"]
    list_filter = ["status"]
    search_fields = ["title"]
    inlines = [WordFrequencyInline]


@admin.register(WordFrequency)
class WordFrequencyAdmin(admin.ModelAdmin):
    list_display = ["word", "count", "rank", "document"]
    search_fields = ["word"]
    list_filter = ["document"]
