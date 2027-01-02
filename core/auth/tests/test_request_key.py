import pytest
from django.test import Client

from core.auth.models import CustomSession, OrgUser
from core.tests.test_helpers import create_org_user


@pytest.fixture
def user(org):
    return create_org_user(org=org, email="session@example.com")


def login_with_key(client, user):
    client.force_login(user["user"])
    session = client.session
    key = user["org_user"].keyring.get_user_key_from_password(user["password"])
    session["user_key"] = key.as_unsafe_dict()
    session.save()


def test_optimize_uses_authenticated_session_after_logout(client, user, monkeypatch):
    login_with_key(client, user)

    def logout(actor):
        CustomSession.objects.filter(user_id=actor.user_id).delete()

    monkeypatch.setattr(OrgUser, "check_login_allowed", logout)
    response = client.post("/api/command/", {"action": "data_sheets/optimize"})

    assert response.status_code == 200


def test_optimize_cannot_borrow_another_sessions_key(client, user):
    client.force_login(user["user"])
    login_with_key(Client(), user)

    response = client.post("/api/command/", {"action": "data_sheets/optimize"})

    assert response.status_code == 401
