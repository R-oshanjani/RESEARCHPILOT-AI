from rest_framework import serializers
from .models import ResearchReport


class ResearchReportSerializer(serializers.ModelSerializer):
    research_id = serializers.UUIDField(source="research.id", read_only=True)
    research_topic = serializers.CharField(source="research.research_topic", read_only=True)
    research_depth = serializers.CharField(source="research.research_depth", read_only=True)
    pdf_available = serializers.SerializerMethodField()

    class Meta:
        model = ResearchReport
        fields = (
            "id",
            "research_id",
            "research_topic",
            "research_depth",
            "title",
            "executive_summary",
            "introduction",
            "methodology",
            "findings",
            "analysis",
            "key_insights",
            "advantages",
            "challenges",
            "future_opportunities",
            "conclusion",
            "limitations",
            "references",
            "pdf_available",
            "created_at",
            "updated_at",
        )

    def get_pdf_available(self, obj) -> bool:
        return bool(obj.pdf_file)
