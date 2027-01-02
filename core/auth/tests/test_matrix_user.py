import pytest

from core.auth.oidc_provider_settings import userinfo
from core.auth.use_cases.matrix_user import create_matrix_user
from core.models import MatrixUser, Org, UserProfile
from core.tests import test_helpers


@pytest.fixture
def user1(db):
    org = Org.objects.create(name="Test RLC")
    org_user = test_helpers.create_org_user(org=org)
    user = org_user["user"]
    m_user = MatrixUser.objects.create(user=user)
    yield m_user


@pytest.fixture
def user2(db):
    org = Org.objects.create(name="Test RLC")
    org_user = test_helpers.create_org_user(org=org, email="tester1@law-orga.de")
    user = org_user["user"]
    m_user = MatrixUser.objects.create(user=user, _group="Different Group")
    yield m_user


@pytest.fixture
def user3(db):
    user = UserProfile.objects.create(email="tester2@law-orga.de", name="Tester2")
    user.set_password("pass1234")
    user.save()
    m_user = MatrixUser.objects.create(user=user)
    yield m_user


def test_groups_of_users(db, user1, user2, user3):
    assert user1.group == "Test RLC"
    assert user2.group == "Different Group"
    assert user3.group == ""


def test_userinfo(db, user1):
    claims = userinfo({}, user1.user)
    assert claims["name"] == "Dummy 1"
    assert claims["email"] == "dummy@law-orga.de"


def test_matrix_user_create(db):
    user = test_helpers.create_org_user()
    create_matrix_user(user["org_user"])
    matrix_user = MatrixUser.objects.get(user=user["user"])
    assert len(matrix_user.matrix_id) == 8
    assert not matrix_user.matrix_id.isnumeric()


def test_matrix_id_survives_group_change(user1):
    original_id = user1.matrix_id
    user1._group = "New group"
    user1.save()
    user1.refresh_from_db()
    assert user1.matrix_id == original_id
    assert user1.group == "New group"


def test_matrix_id_retries_numeric_and_duplicate_candidates(db, monkeypatch):
    candidates = iter(["abcd1234", "12345678", "abcd1234", "abcde123"])
    monkeypatch.setattr(
        "core.auth.models.matrix_user.token_hex", lambda size: next(candidates)
    )
    first = UserProfile.objects.create(email="first@example.org", name="First")
    MatrixUser.objects.create(user=first)
    user = UserProfile.objects.create(email="another@example.org", name="Another")
    assert MatrixUser.objects.create(user=user).matrix_id == "abcde123"
