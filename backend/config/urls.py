"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.http import HttpResponse
from django.views.static import serve as static_serve
from django.template.loader import get_template
from django.template.exceptions import TemplateDoesNotExist
import logging

logger = logging.getLogger(__name__)


# API URL patterns
urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("dj_rest_auth.urls")),
    path("api/auth/registration/", include("dj_rest_auth.registration.urls")),
    path("api/auth/social/", include("allauth.socialaccount.urls")),
    path("api/clients/", include("clients.urls")),
    path("api/rules/", include("rules.urls")),
    path("api/cleanser/", include("cleanser.urls")),
    path("api/jobs/", include("jobs.urls")),
    path("api/analytics/", include("analytics.urls")),
    path("api/users/", include("users.urls")),
    path("api/review/", include("review.urls")),
    path("api/approvals/", include("approvals.urls")),
    path("api/ingestion/", include("ingestion.urls")),
]


# Serve React frontend in production (when frontend is built and copied to static/)
def serve_frontend(_request):
    """Serve the React SPA index.html for all non-API routes."""
    try:
        # Use Django's template loader for better error handling and caching
        template = get_template('index.html')
        return HttpResponse(template.render(), content_type='text/html')
    except TemplateDoesNotExist:
        logger.error("Frontend index.html not found. Ensure 'npm run build' has been executed.")
        return HttpResponse(
            "Frontend not built. Run 'npm run build' in frontend/",
            status=404
        )
    except UnicodeDecodeError as e:
        logger.error(f"Encoding error reading frontend index.html: {e}")
        return HttpResponse(
            "Error loading frontend due to encoding issues",
            status=500
        )
    except IOError as e:
        logger.error(f"IO error reading frontend index.html: {e}")
        return HttpResponse(
            "Error loading frontend",
            status=500
        )
    except Exception as e:
        logger.error(f"Unexpected error serving frontend: {e}", exc_info=True)
        return HttpResponse(
            "Internal server error",
            status=500
        )


def serve_assets(request, path):
    """Serve frontend assets from static/assets/"""
    document_root = settings.BASE_DIR / "static" / "assets"
    return static_serve(request, path, document_root=document_root)


# Only add catchall route in production (when DEBUG is False)
if not settings.DEBUG:
    urlpatterns += [
        # Explicitly serve assets before catchall
        re_path(r'^assets/(?P<path>.*)$', serve_assets),
        # Catch all other routes and serve the React SPA
        re_path(r'^(?!api/|admin/|static/).*$', serve_frontend),
    ]
