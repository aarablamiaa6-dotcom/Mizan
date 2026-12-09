from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.static import serve

from . import settings
from .spa import spa_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls_auth")),
    path("api/me/", include("accounts.urls_me")),
    path("api/", include("plans.urls")),
    path("api/health/", lambda request: HttpResponse("ok", content_type="text/plain")),
]

# Serve the built SPA. In production a reverse proxy should do this instead.
urlpatterns += [
    re_path(r"^assets/(?P<path>.*)$", serve, {"document_root": settings.FRONTEND_DIST / "assets"}),
    re_path(r"^(?P<path>(favicon|logo)\.(?:svg|png|ico))$", serve, {"document_root": settings.FRONTEND_DIST}),
    re_path(r"^(?!api/|admin/|static/|media/).*$", spa_view),
]
