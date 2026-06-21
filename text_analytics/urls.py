"""
urls.py (project level)
------------------------
The top-level URL router. Everything API-related lives under /api/,
delegated to analyzer/urls.py. We also serve uploaded media files
during development.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('analyzer.urls')),
]

# Serve uploaded files (media/) directly during local development.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
