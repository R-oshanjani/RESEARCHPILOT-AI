from django.urls import path
from .views import (
    ResearchReportDetailView,
    ResearchReportDownloadPDFView,
    ResearchReportRegenerateView,
)

urlpatterns = [
    path("<uuid:pk>/report/", ResearchReportDetailView.as_view(), name="research-report"),
    path(
        "<uuid:pk>/report/regenerate/",
        ResearchReportRegenerateView.as_view(),
        name="research-report-regenerate",
    ),
    path(
        "<uuid:pk>/download/",
        ResearchReportDownloadPDFView.as_view(),
        name="research-report-download",
    ),
]
