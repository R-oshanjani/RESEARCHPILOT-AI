from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from agents.services import regenerate_report_only
from research.models import Research
from .models import ResearchReport
from .pdf_generator import generate_research_pdf
from .serializers import ResearchReportSerializer


class ResearchReportDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        research = get_object_or_404(Research, id=pk, user=request.user)
        report = getattr(research, "report", None)
        if not report:
            return Response(
                {"detail": "Research report has not been generated yet."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ResearchReportSerializer(report).data, status=status.HTTP_200_OK)


class ResearchReportRegenerateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        research = get_object_or_404(Research, id=pk, user=request.user)
        if not research.sources.exists():
            return Response(
                {"detail": "Cannot regenerate report without collected research sources."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instructions = request.data.get("instructions", "")
        try:
            report = regenerate_report_only(str(research.id), instructions=instructions)
        except Exception as exc:
            return Response(
                {"detail": f"Failed to regenerate report: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return Response(ResearchReportSerializer(report).data, status=status.HTTP_200_OK)


class ResearchReportDownloadPDFView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        research = get_object_or_404(Research, id=pk, user=request.user)
        report = getattr(research, "report", None)
        if not report:
            return Response(
                {"detail": "Report not found for this research project."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not report.pdf_file or not report.pdf_file.storage.exists(report.pdf_file.name):
            pdf_content = generate_research_pdf(report)
            report.pdf_file.save(pdf_content.name, pdf_content, save=True)

        file_handle = report.pdf_file.open("rb")
        safe_title = (
            "".join(ch if ch.isalnum() or ch in (" ", "-", "_") else "_" for ch in (report.title or "research_report"))
            .strip()
            .replace(" ", "_")[:60]
        )
        filename = f"{safe_title or 'research_report'}.pdf"
        response = FileResponse(file_handle, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
