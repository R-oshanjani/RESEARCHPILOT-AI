from unittest.mock import patch
import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.urls import reverse
from rest_framework.test import APIClient

from research.models import AgentExecution, Research, ResearchSource, ResearchTask

User = get_user_model()


@pytest.mark.django_db
def test_research_models_and_unique_source_constraint():
    user = User.objects.create_user(
        email="owner@example.com", full_name="Owner User", password="Password!1234"
    )
    research = Research.objects.create(
        user=user,
        research_topic="Generative AI in Healthcare Diagnostics",
        research_depth="deep",
        maximum_sources=10,
    )
    assert research.title == "Generative AI in Healthcare Diagnostics"

    ResearchTask.objects.create(
        research=research,
        task_name="Plan questions",
        assigned_agent="Planner Agent",
        execution_order=1,
    )
    ResearchSource.objects.create(
        research=research,
        title="Source 1",
        url="https://example.org/article-1",
        source_type="academic",
        extracted_content="Sample evidence text.",
    )
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            ResearchSource.objects.create(
                research=research,
                title="Duplicate Source",
                url="https://example.org/article-1",
            )

    AgentExecution.objects.create(
        research=research,
        agent_name="Planner Agent",
        status="completed",
        execution_time=1.25,
    )
    assert research.tasks.count() == 1
    assert research.agent_executions.count() == 1


@pytest.mark.django_db
def test_research_api_crud_permissions_and_start():
    owner = User.objects.create_user(
        email="alice@example.com", full_name="Alice", password="Password!1234"
    )
    other = User.objects.create_user(
        email="bob@example.com", full_name="Bob", password="Password!1234"
    )

    alice_client = APIClient()
    alice_client.force_authenticate(user=owner)

    # Create research
    create_resp = alice_client.post(
        reverse("research-list-create"),
        {
            "research_topic": "Latest developments in Generative AI in healthcare",
            "description": "Focus on clinical trials and imaging.",
            "research_depth": "standard",
            "maximum_sources": 6,
        },
        format="json",
    )
    assert create_resp.status_code == 201
    research_id = create_resp.data["id"]

    # List & stats
    list_resp = alice_client.get(reverse("research-list-create"))
    assert list_resp.status_code == 200
    assert list_resp.data["count"] == 1

    stats_resp = alice_client.get(reverse("research-stats"))
    assert stats_resp.status_code == 200
    assert stats_resp.data["total_projects"] == 1

    # Bob cannot access Alice's research
    bob_client = APIClient()
    bob_client.force_authenticate(user=other)
    assert bob_client.get(reverse("research-detail-delete", args=[research_id])).status_code == 404
    assert bob_client.post(reverse("research-start", args=[research_id])).status_code == 404
    assert bob_client.delete(reverse("research-detail-delete", args=[research_id])).status_code == 404

    # Start workflow (mock Celery task dispatch)
    with patch("research.views.run_research_workflow_task.delay") as mock_delay:
        mock_delay.return_value.id = "celery-job-123"
        start_resp = alice_client.post(reverse("research-start", args=[research_id]))
        assert start_resp.status_code == 202
        assert start_resp.data["task_id"] == "celery-job-123"
        mock_delay.assert_called_once_with(research_id)

    # Status and agents endpoints
    status_resp = alice_client.get(reverse("research-status", args=[research_id]))
    assert status_resp.status_code == 200
    assert len(status_resp.data["agents"]) == 6

    agents_resp = alice_client.get(reverse("research-agents", args=[research_id]))
    assert agents_resp.status_code == 200

    # Delete by owner
    del_resp = alice_client.delete(reverse("research-detail-delete", args=[research_id]))
    assert del_resp.status_code == 204
