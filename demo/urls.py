"""URLs of the demo: the shop's URLs and the carousel add-on's, plus uploaded files, which Django serves itself here because nginx cannot see
the container's files (the media live in the container, so a reset is recreating it)."""

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.urls import include, path, re_path
from django.views.static import serve
from lfs_carousel.views import carousel

from project.urls import urlpatterns as shop_urlpatterns

# Shown inline; everything else (HTML, SVG, PDFs, ... uploaded as product attachments) is only offered as a download,
# so a visitor cannot host a page on the demo's domain.
INLINE_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp")


def media(request: HttpRequest, path: str) -> HttpResponse:
    """Serves an uploaded file from MEDIA_ROOT, sandboxed (no scripts) and as download unless it is a raster image."""
    response = serve(request, path, document_root=settings.MEDIA_ROOT)
    response["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'"
    response["X-Content-Type-Options"] = "nosniff"
    if response.get("Content-Type", "").split(";")[0] not in INLINE_TYPES:
        response["Content-Disposition"] = "attachment"
    return response


urlpatterns = [
    re_path(r"^media/(?P<path>.*)$", media),
    path("carousel/", include(carousel.urls)),
    *shop_urlpatterns,
]
