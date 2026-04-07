"""Unit tests for AuditContext + IP extraction helpers."""

from unittest.mock import MagicMock

import pytest
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import (
    AuditContext,
    _extract_client_ip,
    get_anonymous_audit_context,
    get_audit_context,
)


def _make_request(
    *,
    headers: dict[str, str] | None = None,
    client_host: str | None = None,
) -> MagicMock:
    request = MagicMock()
    request.headers = headers or {}
    if client_host is None:
        request.client = None
    else:
        client = MagicMock()
        client.host = client_host
        request.client = client
    return request


@pytest.fixture
def trusted_proxy(monkeypatch):
    """Enable ``TRUSTED_PROXY_HEADERS`` for the duration of one test."""

    monkeypatch.setattr("src.audit.context.settings.TRUSTED_PROXY_HEADERS", True)


@pytest.fixture
def untrusted_proxy(monkeypatch):
    """Force ``TRUSTED_PROXY_HEADERS`` off (matches the production default)."""

    monkeypatch.setattr("src.audit.context.settings.TRUSTED_PROXY_HEADERS", False)


def test_extract_client_ip_prefers_forwarded_for_when_proxy_trusted(trusted_proxy):
    request = _make_request(
        headers={
            "x-forwarded-for": "203.0.113.10, 10.0.0.1",
            "x-real-ip": "10.0.0.2",
        },
        client_host="10.0.0.3",
    )
    assert _extract_client_ip(request) == "203.0.113.10"


def test_extract_client_ip_falls_back_to_real_ip_when_proxy_trusted(trusted_proxy):
    request = _make_request(
        headers={"x-real-ip": "203.0.113.11"},
        client_host="10.0.0.3",
    )
    assert _extract_client_ip(request) == "203.0.113.11"


def test_extract_client_ip_falls_back_to_client_host(untrusted_proxy):
    request = _make_request(client_host="10.0.0.4")
    assert _extract_client_ip(request) == "10.0.0.4"


def test_extract_client_ip_returns_none_when_no_source(untrusted_proxy):
    request = _make_request()
    assert _extract_client_ip(request) is None


def test_extract_client_ip_ignores_proxy_headers_when_proxy_untrusted(untrusted_proxy):
    """A spoofed XFF/X-Real-IP from a direct client must NOT win."""

    request = _make_request(
        headers={
            "x-forwarded-for": "203.0.113.99",
            "x-real-ip": "203.0.113.100",
        },
        client_host="10.0.0.7",
    )
    assert _extract_client_ip(request) == "10.0.0.7"


def test_get_audit_context_captures_user_and_client_metadata(trusted_proxy):
    request = _make_request(
        headers={
            "user-agent": "pytest/1.0",
            "x-forwarded-for": "203.0.113.42",
        },
    )
    user = MagicMock(id=7, tenant_id=3)

    ctx = get_audit_context(request=request, user=user)

    assert ctx.user_id == 7
    assert ctx.tenant_id == 3
    assert ctx.ip_address == "203.0.113.42"
    assert ctx.user_agent == "pytest/1.0"


def test_get_anonymous_audit_context_has_no_user_identity(untrusted_proxy):
    request = _make_request(
        headers={"user-agent": "pytest/1.0"},
        client_host="127.0.0.1",
    )

    ctx = get_anonymous_audit_context(request=request)

    assert ctx.user_id is None
    assert ctx.tenant_id is None
    assert ctx.ip_address == "127.0.0.1"
    assert ctx.user_agent == "pytest/1.0"


def test_audit_context_event_builds_fully_populated_audit_event():
    ctx = AuditContext(
        user_id=42,
        tenant_id=1,
        ip_address="203.0.113.1",
        user_agent="curl/8.4",
    )

    event = ctx.event(
        action=AuditAction.ACCOUNT_CREATED,
        resource_type=AuditResource.ACCOUNT,
        resource_id=99,
        details={"name": "Checking", "currency": "USD"},
    )

    assert event.action == "account_created"
    assert event.resource_type == "account"
    assert event.resource_id == 99
    assert event.user_id == 42
    assert event.tenant_id == 1
    assert event.ip_address == "203.0.113.1"
    assert event.user_agent == "curl/8.4"
    assert event.details == {"name": "Checking", "currency": "USD"}


def test_audit_context_event_allows_omitting_resource_and_details():
    ctx = AuditContext(
        user_id=None,
        tenant_id=None,
        ip_address=None,
        user_agent=None,
    )

    event = ctx.event(
        action=AuditAction.LOGIN,
        resource_type=AuditResource.AUTH,
    )

    assert event.resource_id is None
    assert event.details is None
    assert event.user_id is None
