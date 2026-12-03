from rest_framework import serializers
from .models import AgentExecution, Research, ResearchSource, ResearchTask


class ResearchTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchTask
        fields = (
            "id",
            "task_name",
            "description",
            "assigned_agent",
            "execution_order",
            "status",
            "created_at",
            "completed_at",
        )


class ResearchSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResearchSource
        fields = (
            "id",
            "title",
            "url",
            "source_type",
            "extracted_content",
            "publication_date",
            "metadata",
            "created_at",
        )


class AgentExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentExecution
        fields = (
            "id",
            "agent_name",
            "input_data",
            "output_data",
            "status",
            "execution_time",
            "error_message",
            "created_at",
        )


class ResearchCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Research
        fields = (
            "id",
            "title",
            "research_topic",
            "description",
            "research_depth",
            "maximum_sources",
            "additional_instructions",
            "status",
            "created_at",
        )
        read_only_fields = ("id", "status", "created_at")

    def validate_research_topic(self, value):
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise serializers.ValidationError(
                "Research topic must be at least 5 characters long."
            )
        return cleaned

    def create(self, validated_data):
        user = self.context["request"].user
        return Research.objects.create(user=user, **validated_data)


class ResearchListSerializer(serializers.ModelSerializer):
    sources_count = serializers.IntegerField(source="sources.count", read_only=True)
    has_report = serializers.SerializerMethodField()

    class Meta:
        model = Research
        fields = (
            "id",
            "title",
            "research_topic",
            "description",
            "research_depth",
            "maximum_sources",
            "status",
            "current_agent",
            "sources_count",
            "has_report",
            "created_at",
            "updated_at",
        )

    def get_has_report(self, obj) -> bool:
        return hasattr(obj, "report")


class ResearchDetailSerializer(serializers.ModelSerializer):
    tasks = ResearchTaskSerializer(many=True, read_only=True)
    sources_count = serializers.IntegerField(source="sources.count", read_only=True)
    has_report = serializers.SerializerMethodField()

    class Meta:
        model = Research
        fields = (
            "id",
            "title",
            "research_topic",
            "description",
            "research_depth",
            "maximum_sources",
            "additional_instructions",
            "status",
            "current_agent",
            "research_plan",
            "analysis_summary",
            "verification_summary",
            "approval_feedback",
            "error_message",
            "sources_count",
            "has_report",
            "tasks",
            "created_at",
            "updated_at",
        )

    def get_has_report(self, obj) -> bool:
        return hasattr(obj, "report")


class HumanApprovalSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=("approved", "request_more_research", "rejected")
    )
    feedback = serializers.CharField(required=False, allow_blank=True, default="")
