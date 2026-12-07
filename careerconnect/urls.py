from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("student/", include("students.urls")),
    path("company/", include("companies.urls")),
    path("admin-portal/", include("adminportal.urls")),
    path("jobs/", include("jobs.urls")),
    path("applications/", include("applications.urls")),
    path("resume/", include("resumes.urls")),
    path("matching/", include("matching.urls")),
    path("notifications/", include("notifications.urls")),
    path("interviews/", include("interviews.urls")),
    path("", include("accounts.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)