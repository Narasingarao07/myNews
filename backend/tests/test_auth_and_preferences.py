"""Tests for user registration, login, refresh tokens, theme, and preferences."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_login_refresh_and_me(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={"name": "Aarav", "email": "aarav@example.com", "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "aarav@example.com"
    assert data["user"]["onboarding_completed"] is False
    access = data["access_token"]
    refresh = data["refresh_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Aarav"

    login = client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200

    refreshed = client.post("/api/auth/refresh", json={"refresh_token": refresh})
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()


def test_preferences_onboarding_and_theme(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={"name": "Maya", "email": "maya@example.com", "password": "StrongPassword123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    pref = client.get("/api/preferences", headers=headers)
    assert pref.status_code == 200
    assert "Agentic AI" in pref.json()["interests"]

    updated = client.put(
        "/api/preferences",
        headers=headers,
        json={
            "role": "AI Product Manager",
            "interests": ["Agentic AI", "Product Strategy"],
            "followed_tools": ["Cursor", "Claude Code"],
            "complete_onboarding": True,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["onboarding_completed"] is True
    assert updated.json()["role"] == "AI Product Manager"

    theme = client.put("/api/users/theme", headers=headers, json={"theme_preference": "dark"})
    assert theme.status_code == 200
    assert theme.json()["theme_preference"] == "dark"
