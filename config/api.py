from typing import Optional

from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest

from core.auth.domain.user_key import UserKey
from core.auth.models import OrgUser, StatisticUser, UserProfile
from core.mail.models import MailUser
from core.seedwork.api_layer import ApiError
from core.seedwork.domain_layer import DomainError

not_authenticated_error = ApiError(
    message="You need to be logged in.",
    status=401,
)


def get_anonymous_user(request: HttpRequest) -> AnonymousUser:
    if isinstance(request.user, AnonymousUser):
        return request.user
    return AnonymousUser()


def get_user(request: HttpRequest) -> UserProfile:
    if not request.user.is_authenticated:
        raise not_authenticated_error

    return UserProfile.objects.get(pk=request.user.pk)


def get_mail_user(request: HttpRequest) -> MailUser:
    if not request.user.is_authenticated:
        raise not_authenticated_error

    user: UserProfile = request.user  # type: ignore
    if not hasattr(user, "mail_user"):
        raise ApiError(
            message="Mail User Required",
            detail="You need to have the mail user role.",
            status=403,
        )

    mail_user = user.mail_user
    mail_user.check_login_allowed()
    return mail_user


def bind_request_key(request: HttpRequest, org_user: OrgUser) -> OrgUser:
    data = request.session.get("user_key")

    def get_request_key() -> UserKey:
        if not isinstance(data, dict):
            raise not_authenticated_error
        try:
            return UserKey.create_from_unsafe_dict(data)
        except AssertionError:
            raise not_authenticated_error from None

    org_user.get_request_key = get_request_key
    return org_user


def get_org_user(request: HttpRequest) -> OrgUser:
    if not request.user.is_authenticated:
        raise not_authenticated_error

    user: UserProfile = request.user  # type: ignore
    if not hasattr(user, "org_user"):
        raise ApiError(
            message="Org User Required",
            detail="You need to have the org user role.",
            status=403,
        )

    org_user = user.org_user
    org_user.check_login_allowed()
    return bind_request_key(request, org_user)


def get_optional_org_user(request: HttpRequest) -> Optional[OrgUser]:
    """Return the org user if one is logged in and allowed to log in, else None.

    For public endpoints that show more to members of an organization but must
    keep working for anonymous visitors. Never raises for missing auth.
    """
    if not request.user.is_authenticated:
        return None

    user: UserProfile = request.user  # type: ignore
    if not hasattr(user, "org_user"):
        return None

    org_user = user.org_user
    try:
        org_user.check_login_allowed()
    except DomainError:
        return None
    return bind_request_key(request, org_user)


def get_statistics_user(request: HttpRequest) -> StatisticUser:
    if not request.user.is_authenticated:
        raise not_authenticated_error

    user: UserProfile = request.user  # type: ignore
    if not hasattr(user, "statistic_user"):
        raise ApiError(
            message="Statistics User Required",
            detail="You need to have the statistics user role.",
            status=403,
        )

    statistics_user = user.statistic_user
    statistics_user.check_login_allowed()
    return statistics_user
