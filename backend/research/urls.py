from django.urls import path
from .views import (
    DashboardStatsView,
    ResearchAgentsView,
    ResearchApproveView,
    ResearchDetailDeleteView,
    ResearchListCreateView,
    ResearchSourcesView,
    ResearchStartView,
    ResearchStatusView,
    ResearchStreamView,
)

urlpatterns = [
    path("stats/", DashboardStatsView.as_view(), name="research-stats"),
    path("", ResearchListCreateView.as_view(), name="research-list-create"),
    path("<uuid:pk>/", ResearchDetailDeleteView.as_view(), name="research-detail-delete"),
    path("<uuid:pk>/start/", ResearchStartView.as_view(), name="research-start"),
    path("<uuid:pk>/approve/", ResearchApproveView.as_view(), name="research-approve"),
    path("<uuid:pk>/status/", ResearchStatusView.as_view(), name="research-status"),
    path("<uuid:pk>/agents/", ResearchAgentsView.as_view(), name="research-agents"),
    path("<uuid:pk>/sources/", ResearchSourcesView.as_view(), name="research-sources"),
    path("<uuid:pk>/stream/", ResearchStreamView.as_view(), name="research-stream"),
]
