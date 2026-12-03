import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Research(models.Model):
    """Represents a user-initiated autonomous multi-agent research project."""

    DEPTH_CHOICES = (
        ("basic", "Basic"),
        ("standard", "Standard"),
        ("deep", "Deep"),
    )

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("running", "Running"),
        ("awaiting_approval", "Awaiting Approval"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("rejected", "Rejected"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="researches",
        db_index=True,
    )
    title = models.CharField(max_length=255, blank=True)
    research_topic = models.CharField(max_length=500, db_index=True)
    description = models.TextField(blank=True, default="")
    research_depth = models.CharField(
        max_length=20, choices=DEPTH_CHOICES, default="standard"
    )
    maximum_sources = models.PositiveIntegerField(
        default=8,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
    )
    additional_instructions = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=30, choices=STATUS_CHOICES, default="pending", db_index=True
    )
    current_agent = models.CharField(max_length=100, blank=True, default="")
    research_plan = models.JSONField(default=dict, blank=True)
    analysis_summary = models.JSONField(default=dict, blank=True)
    verification_summary = models.JSONField(default=dict, blank=True)
    approval_feedback = models.TextField(blank=True, default="")
    celery_task_id = models.CharField(max_length=255, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "-created_at"]),
        ]
        verbose_name = "Research"
        verbose_name_plural = "Researches"

    def save(self, *args, **kwargs):
        if not self.title and self.research_topic:
            self.title = self.research_topic[:250]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title or self.research_topic} ({self.status})"


class ResearchTask(models.Model):
    """Planned research sub-task assigned to a specialized agent."""

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("skipped", "Skipped"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    research = models.ForeignKey(
        Research, on_delete=models.CASCADE, related_name="tasks", db_index=True
    )
    task_name = models.CharField(max_length=255)
    description = models.TextField(blank=True, default="")
    assigned_agent = models.CharField(max_length=100)
    execution_order = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["execution_order", "created_at"]
        indexes = [
            models.Index(fields=["research", "execution_order"]),
        ]

    def __str__(self):
        return f"[{self.execution_order}] {self.task_name} ({self.status})"


class ResearchSource(models.Model):
    """Web source collected and extracted during research."""

    SOURCE_TYPE_CHOICES = (
        ("web", "Web Page"),
        ("article", "Article"),
        ("academic", "Academic"),
        ("news", "News"),
        ("documentation", "Documentation"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    research = models.ForeignKey(
        Research, on_delete=models.CASCADE, related_name="sources", db_index=True
    )
    title = models.CharField(max_length=500)
    url = models.URLField(max_length=1000)
    source_type = models.CharField(
        max_length=30, choices=SOURCE_TYPE_CHOICES, default="web"
    )
    extracted_content = models.TextField(blank=True, default="")
    publication_date = models.CharField(max_length=100, blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["research", "url"], name="unique_source_url_per_research"
            )
        ]

    def __str__(self):
        return f"{self.title[:60]} ({self.url})"


class AgentExecution(models.Model):
    """Execution audit log for each agent run inside a research workflow."""

    STATUS_CHOICES = (
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("awaiting_approval", "Awaiting Approval"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    research = models.ForeignKey(
        Research, on_delete=models.CASCADE, related_name="agent_executions", db_index=True
    )
    agent_name = models.CharField(max_length=100, db_index=True)
    input_data = models.JSONField(default=dict, blank=True)
    output_data = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="running")
    execution_time = models.FloatField(default=0.0)
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["research", "created_at"]),
        ]

    def __str__(self):
        return f"{self.agent_name} - {self.status} ({self.execution_time:.2f}s)"
