import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from reports.models import ResearchReport
from reports.pdf_generator import generate_research_pdf
from research.models import Research

User = get_user_model()


@pytest.mark.django_db
def test_pdf_generation_and_owner_download():
    owner = User.objects.create_user(
        email="pdfowner@example.com", full_name="Marie Curie", password="Password!1234"
    )
    intruder = User.objects.create_user(
        email="intruder@example.com", full_name="Intruder", password="Password!1234"
    )
    research = Research.objects.create(
        user=owner,
        research_topic="Generative AI Drug Discovery",
        research_depth="standard",
        status="completed",
    )
    report = ResearchReport.objects.create(
        research=research,
        title="Generative AI in Drug Discovery",
        executive_summary="Executive overview of generative molecular design.",
        introduction="Introduction paragraph.",
        methodology="Multi-agent RAG pipeline with Tavily and FAISS.",
        findings=[
            {
                "heading": "De Novo Molecule Generation",
                "summary": "Diffusion models accelerate lead optimization.",
                "evidence_points": ["Reduced screening cost in preclinical benchmarks."],
                "source_urls": ["https://example.org/drug-discovery"],
            }
        ],
        analysis="Detailed cross-source synthesis.",
        key_insights=["Faster hit-to-lead timelines"],
        advantages=["Explores vast chemical space"],
        challenges=["Wet-lab validation bottlenecks"],
        future_opportunities=["Closed-loop robotic synthesis"],
        conclusion="Transformative potential with rigorous validation.",
        limitations="Limited public clinical Phase III datasets.",
        references=[
            {
                "index": 1,
                "title": "AI Drug Discovery Review",
                "url": "https://example.org/drug-discovery",
                "source_type": "academic",
                "publication_date": "2026-01-20",
            }
        ],
    )

    pdf_content = generate_research_pdf(report)
    pdf_bytes = pdf_content.read()
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 1500

    report.pdf_file.save(pdf_content.name, pdf_content, save=True)

    owner_client = APIClient()
    owner_client.force_authenticate(user=owner)

    rep_resp = owner_client.get(reverse("research-report", args=[research.id]))
    assert rep_resp.status_code == 200
    assert rep_resp.data["pdf_available"] is True

    dl_resp = owner_client.get(reverse("research-report-download", args=[research.id]))
    assert dl_resp.status_code == 200
    assert dl_resp["Content-Type"] == "application/pdf"

    intruder_client = APIClient()
    intruder_client.force_authenticate(user=intruder)
    assert intruder_client.get(reverse("research-report-download", args=[research.id])).status_code == 404
