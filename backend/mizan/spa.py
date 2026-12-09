from django.conf import settings
from django.http import Http404, HttpResponse


def spa_view(request, **kwargs):
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse(
            "Frontend build not found. Run `npm --prefix frontend run build` first.",
            status=503,
            content_type="text/plain",
        )
    return HttpResponse(index.read_text(encoding="utf-8"), content_type="text/html")
