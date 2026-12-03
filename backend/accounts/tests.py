import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import PasswordResetToken

User = get_user_model()


@pytest.mark.django_db
def test_register_login_refresh_and_logout_flow():
    client = APIClient()

    # Register
    resp = client.post(
        reverse("auth-register"),
        {
            "email": "researcher@example.com",
            "full_name": "Ada Lovelace",
            "organization": "Analytical Lab",
            "password": "StrongPassword!2026",
            "password_confirm": "StrongPassword!2026",
        },
        format="json",
    )
    assert resp.status_code == 201
    assert "access" in resp.data
    assert "refresh" in resp.data
    assert resp.data["user"]["email"] == "researcher@example.com"

    # Login
    login_resp = client.post(
        reverse("auth-login"),
        {"email": "researcher@example.com", "password": "StrongPassword!2026"},
        format="json",
    )
    assert login_resp.status_code == 200
    access = login_resp.data["access"]
    refresh = login_resp.data["refresh"]

    # Protected profile GET & PUT
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    prof_resp = client.get(reverse("auth-profile"))
    assert prof_resp.status_code == 200
    assert prof_resp.data["full_name"] == "Ada Lovelace"

    upd_resp = client.put(
        reverse("auth-profile"),
        {"full_name": "Ada Byron", "organization": "AI Institute", "theme_preference": "midnight"},
        format="json",
    )
    assert upd_resp.status_code == 200
    assert upd_resp.data["full_name"] == "Ada Byron"

    # Token refresh
    refresh_resp = client.post(
        reverse("auth-token-refresh"), {"refresh": refresh}, format="json"
    )
    assert refresh_resp.status_code == 200
    new_refresh = refresh_resp.data.get("refresh", refresh)

    # Logout blacklists refresh token
    logout_resp = client.post(
        reverse("auth-logout"), {"refresh": new_refresh}, format="json"
    )
    assert logout_resp.status_code == 200


@pytest.mark.django_db
def test_forgot_and_reset_password():
    user = User.objects.create_user(
        email="resetme@example.com", full_name="Alan Turing", password="OldPassword!2026"
    )
    client = APIClient()

    forgot_resp = client.post(
        reverse("auth-forgot-password"),
        {"email": "resetme@example.com"},
        format="json",
    )
    assert forgot_resp.status_code == 200

    token_obj = PasswordResetToken.objects.filter(user=user).first()
    assert token_obj is not None and token_obj.is_valid()

    reset_resp = client.post(
        reverse("auth-reset-password"),
        {
            "token": token_obj.token,
            "new_password": "NewPassword!2026",
            "confirm_new_password": "NewPassword!2026",
        },
        format="json",
    )
    assert reset_resp.status_code == 200
    user.refresh_from_db()
    assert user.check_password("NewPassword!2026")
