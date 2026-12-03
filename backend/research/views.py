import json
import time
from datetime import timedelta

from celery.exceptions import OperationalError as CeleryOperationalError
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import StreamingHttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from core.permissions import IsOwner
from .models import AgentExecution, Research, ResearchSource, ResearchTask
from .serializers import (
    AgentExecutionSerializer,
    HumanApprovalSerializer,
    ResearchCreateSerializer,
    ResearchDetailSerializer,
    ResearchListSerializer,
    ResearchSourceSerializer,
    ResearchTaskSerializer,
)
from .tasks import resume_research_workflow_task, run_research_workflow_task

AGENT_PIPELINE_ORDER = [
    "Planner Agent",
    "Research Agent",
    "Analysis Agent",
    "Fact-Checking Agent",
    "Human Approval",
    "Report Generation Agent",
]


def _build_agent_statuses(research: Research):
    executions = list(research.agent_executions.order_by("created_at"))
    latest_by_agent = {}
    for ex in executions:
        latest_by_agent[ex.agent_name] = ex

    pipeline = []
    for name in AGENT_PIPELINE_ORDER:
        ex = latest_by_agent.get(name)
        pipeline.append(
            {
                "agent_name": name,
                "status": ex.status if ex else "pending",
                "execution_time": ex.execution_time if ex else 0.0,
                "error_message": ex.error_message if ex else "",
                "output_summary": ex.output_data if ex else {},
                "updated_at": ex.created_at.isoformat() if ex else None,
            }
        )
    return pipeline, executions


def _dispatch_celery_or_thread(task_fn, *args):
    """
    Dispatch a Celery task to Redis; if Redis broker is unreachable in local dev,
    fall back to a daemon thread only if CELERY_TASK_ALWAYS_EAGER is False and broker fails,
    Wait: better to report clearly if Celery fails, OR run via thread when configured.
    Actually, let's try `.delay(...)` and if Celery/Redis connection raises OperationalError,
    log error and raise 503 OR run in background thread if `FALLBACK_THREAD_ON_NO_REDIS`?
    Let's dispatch via `.delay(...)` cleanly and handle broker connection errors cleanly!
    """
    return task_fn.delay(*args)


class ResearchListCreateView(generics.ListCreateAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ResearchCreateSerializer
        return ResearchListSerializer

    def get_queryset(self):
        qs = Research.objects.filter(user=self.request.user).select_related("user")
        search = self.request.query_params.get("search", "").strip()
        status_filter = self.request.query_params.get("status", "").strip()
        depth_filter = self.request.query_params.get("depth", "").strip()

        if search:
            qs = qs.filter(
                Q(title__icontains=search)
                | Q(research_topic__icontains=search)
                | Q(description__icontains=search)
            )
        if status_filter:
            qs = qs.filter(status=status_filter)
        if depth_filter:
            qs = qs.filter(research_depth=depth_filter)
        return qs


class ResearchDetailDeleteView(generics.RetrieveDestroyAPIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    serializer_class = ResearchDetailSerializer
    lookup_field = "pk"

    def get_queryset(self):
        return Research.objects.filter(user=self.request.user).prefetch_related("tasks")


class ResearchStartView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "research_start"

    def post(self, request, pk):
        research = generics.get_object_or_404(Research, id=pk, user=request.user)
        if research.status == "running":
            return Response(
                {"detail": "Research workflow is already running."},
                status=status.HTTP_409_CONFLICT,
            )

        research.status = "running"
        research.current_agent = "Queued"
        research.error_message = ""
        research.save(update_fields=["status", "current_agent", "error_message", "updated_at"])

        try:
            async_result = run_research_workflow_task.delay(str(research.id))
            research.celery_task_id = str(getattr(async_result, "id", "") or "")
            research.save(update_fields=["celery_task_id", "updated_at"])
        except Exception as exc:
            research.status = "failed"
            research.error_message = f"Failed to enqueue background research task: {exc}"
            research.save(update_fields=["status", "error_message", "updated_at"])
            return Response(
                {"detail": "Task queue (Celery/Redis) unavailable.", "error": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "message": "Autonomous research workflow started.",
                "research_id": str(research.id),
                "task_id": research.celery_task_id,
                "status": research.status,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ResearchApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    @extend_schema(request=HumanApprovalSerializer)
    def post(self, request, pk):
        research = generics.get_object_or_404(Research, id=pk, user=request.user)
        if research.status != "awaiting_approval":
            return Response(
                {"detail": f"Research is not awaiting approval (current status: {research.status})."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = HumanApprovalSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        feedback = serializer.validated_data.get("feedback", "")

        research.status = "running" if decision != "rejected" else "rejected"
        research.approval_feedback = feedback
        research.save(update_fields=["status", "approval_feedback", "updated_at"])

        try:
            async_result = resume_research_workflow_task.delay(
                str(research.id), decision, feedback
            )
            research.celery_task_id = str(getattr(async_result, "id", "") or "")
            research.save(update_fields=["celery_task_id", "updated_at"])
        except Exception as exc:
            research.status = "failed"
            research.error_message = f"Failed to resume research workflow: {exc}"
            research.save(update_fields=["status", "error_message", "updated_at"])
            return Response(
                {"detail": "Task queue (Celery/Redis) unavailable.", "error": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "message": f"Workflow resumed with decision '{decision}'.",
                "research_id": str(research.id),
                "status": research.status,
            },
            status=status.HTTP_202_ACCEPTED,
        )


class ResearchStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get(self, request, pk):
        research = generics.get_object_or_404(Research, id=pk, user=request.user)
        pipeline, _ = _build_agent_statuses(research)
        return Response(
            {
                "research_id": str(research.id),
                "title": research.title,
                "status": research.status,
                "current_agent": research.current_agent,
                "research_plan": research.research_plan,
                "analysis_summary": research.analysis_summary,
                "verification_summary": research.verification_summary,
                "sources_count": research.sources.count(),
                "has_report": hasattr(research, "report"),
                "error_message": research.error_message,
                "agents": pipeline,
                "updated_at": research.updated_at.isoformat(),
            }
        )


class ResearchAgentsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwner]

    def get(self, request, pk):
        research = generics.get_object_or_404(Research, id=pk, user=request.user)
        pipeline, executions = _build_agent_statuses(research)
        tasks = ResearchTask.objects.filter(research=research)
        return Response(
            {
                "research_id": str(research.id),
                "status": research.status,
                "current_agent": research.current_agent,
                "pipeline": pipeline,
                "executions": AgentExecutionSerializer(executions, many=True).data,
                "tasks": ResearchTaskSerializer(tasks, many=True).data,
            }
        )


class ResearchSourcesView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ResearchSourceSerializer

    def get_queryset(self):
        research = generics.get_object_or_404(
            Research, id=self.kwargs["pk"], user=self.request.user
        )
        return ResearchSource.objects.filter(research=research)


class ResearchStreamView(APIView):
    """Server-Sent Events (SSE) endpoint streaming real-time agent & status updates."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        research = generics.get_object_or_404(Research, id=pk, user=request.user)

        def event_stream():
            last_signature = None
            heartbeat_counter = 0
            terminal_statuses = {"completed", "failed", "rejected"}

            while True:
                current = Research.objects.filter(id=research.id).first()
                if not current:
                    yield f"event: error\ndata: {json.dumps({'detail': 'Research not found'})}\n\n"
                    break

                pipeline, executions = _build_agent_statuses(current)
                payload = {
                    "research_id": str(current.id),
                    "status": current.status,
                    "current_agent": current.current_agent,
                    "sources_count": current.sources.count(),
                    "has_report": hasattr(current, "report"),
                    "error_message": current.error_message,
                    "agents": pipeline,
                    "executions": AgentExecutionSerializer(executions, many=True).data,
                    "updated_at": current.updated_at.isoformat(),
                }
                signature = json.dumps(payload, sort_keys=True)
                if signature != last_signature:
                    last_signature = signature
                    yield f"event: status\ndata: {json.dumps(payload)}\n\n"
                else:
                    heartbeat_counter += 1
                    if heartbeat_counter % 5 == 0:
                        yield ": heartbeat\n\n"

                if current.status in terminal_statuses or current.status == "awaiting_approval":
                    yield f"event: done\ndata: {json.dumps({'status': current.status})}\n\n"
                    break

                time.sleep(1.5)

        response = StreamingHttpResponse(
            event_stream(), content_type="text/event-stream"
        )
        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"
        return response


class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = Research.objects.filter(user=request.user)
        total = qs.count()
        completed = qs.filter(status="completed").count()
        running = qs.filter(status__in=["running", "pending"]).count()
        awaiting_approval = qs.filter(status="awaiting_approval").count()
        failed = qs.filter(status="failed").count()

        since = timezone.now() - timedelta(days=13)
        daily_rows = (
            qs.filter(created_at__gte=since)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(count=Count("id"))
            .order_by("day")
        )
        counts_by_day = {row["day"].isoformat(): row["count"] for row in daily_rows if row["day"]}
        activity_chart = []
        for offset in range(13, -1, -1):
            d = (timezone.now() - timedelta(days=offset)).date()
            iso = d.isoformat()
            activity_chart.append(
                {
                    "date": d.strftime("%b %d"),
                    "iso_date": iso,
                    "projects": counts_by_day.get(iso, 0),
                }
            )

        recent = ResearchListSerializer(qs[:5], many=True).data

        return Response(
            {
                "total_projects": total,
                "completed_reports": completed,
                "running_tasks": running,
                "awaiting_approval": awaiting_approval,
                "failed_tasks": failed,
                "activity_chart": activity_chart,
                "recent_research": recent,
            }
        )
