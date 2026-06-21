"""
urls.py (analyzer app)
-----------------------
Maps URL paths to the view functions/classes in views.py.
This file gets `include()`-ed into the project-level urls.py.
"""

from django.urls import path
from . import views

urlpatterns = [
    # STEP 3: upload + process a new document
    path("documents/upload/", views.upload_document, name="document-upload"),

    # STEP 4: list / detail / per-document report
    path("documents/", views.DocumentListView.as_view(), name="document-list"),
    path("documents/<int:pk>/", views.DocumentDetailView.as_view(), name="document-detail"),
    path("documents/<int:pk>/report/", views.document_report, name="document-report"),

    # STEP 4: cross-document analytics (SQL-driven)
    path("analytics/top-words/", views.top_words_across_documents, name="analytics-top-words"),
    path("analytics/summary/", views.analytics_summary, name="analytics-summary"),
]
