import uuid
from django.db import models
from research.models import Research


class ResearchReport(models.Model):
    """Structured final research report and generated PDF artifact."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    research = models.OneToOneField(
        Research, on_delete=models.CASCADE, related_name="report"
    )
    title = models.CharField(max_length=350, blank=True, default="")
    executive_summary = models.TextField(blank=True, default="")
    introduction = models.TextField(blank=True, default="")
    methodology = models.TextField(blank=True, default="")
    findings = models.JSONField(default=list, blank=True)
    analysis = models.TextField(blank=True, default="")
    key_insights = models.JSONField(default=list, blank=True)
    advantages = models.JSONField(default=list, blank=True)
    challenges = models.JSONField(default=list, blank=True)
    future_opportunities = models.JSONField(default=list, blank=True)
    conclusion = models.TextField(blank=True, default="")
    limitations = models.TextField(blank=True, default="")
    references = models.JSONField(default=list, blank=True)
    pdf_file = models.FileField(upload_to="reports/pdfs/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Research Report"
        verbose_name_plural = "Research Reports"

    def __str__(self):
        return f"Report: {self.title or self.research.title}"
