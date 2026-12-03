from django.contrib import admin
from .models import AgentExecution, Research, ResearchSource, ResearchTask


@admin.register(Research)
class ResearchAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "research_depth", "status", "current_agent", "created_at")
    list_filter = ("status", "research_depth", "created_at")
    search_fields = ("title", "research_topic", "user__email")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ResearchTask)
class ResearchTaskAdmin(admin.ModelAdmin):
    list_display = ("task_name", "research", "assigned_agent", "execution_order", "status")
    list_filter = ("status", "assigned_agent")
    search_fields = ("task_name", "research__title")


@admin.register(ResearchSource)
class ResearchSourceAdmin(admin.ModelAdmin):
    list_display = ("title", "research", "source_type", "url", "created_at")
    list_filter = ("source_type",)
    search_fields = ("title", "url", "research__title")


@admin.register(AgentExecution)
class AgentExecutionAdmin(admin.ModelAdmin):
    list_display = ("agent_name", "research", "status", "execution_time", "created_at")
    list_filter = ("status", "agent_name")
    search_fields = ("agent_name", "research__title")
