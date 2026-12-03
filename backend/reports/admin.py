from django.contrib import admin
from .models import ResearchReport


@admin.register(ResearchReport)
class ResearchReportAdmin(admin.ModelAdmin):
    list_display = ("title", "research", "has_pdf", "created_at")
    search_fields = ("title", "research__title", "research__user__email")
    readonly_fields = ("id", "created_at", "updated_at")

    @admin.display(boolean=True, description="PDF Generated")
    def has_pdf(self, obj):
        return bool(obj.pdf_file)
