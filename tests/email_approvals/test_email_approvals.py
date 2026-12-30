from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import Mock

from mcp.server.fastmcp import FastMCP
import pytest
from starlette.testclient import TestClient

from procurement_poc.auth.api_key_middleware import ApiKeyMiddleware
from procurement_poc.auth.approval_links import (
    LINK_LIFETIME_SECONDS,
    ApprovalLink,
    ApprovalLinkSigner,
)
from procurement_poc.core.config import load_email_settings
from procurement_poc.core.exceptions import AuthorizationError, ConfigurationError
from procurement_poc.email_approvals.approval_pages import register_approval_pages
from procurement_poc.models.approval import ApprovalDecision, ApprovalDraft
from procurement_poc.models.purchase_order import RequisitionOrderLine
from procurement_poc.models.requisition import (
    RequisitionReview,
    RequisitionStatus,
)
from procurement_poc.models.user import ManagerContact
from procurement_poc.services.approval_email_service import ApprovalEmailService

SIGNER = ApprovalLinkSigner("s" * 40)
LINK = ApprovalLink(requisition_id=41, manager_id=2)


def make_review(**changes) -> RequisitionReview:
    values = {
        "requisition_id": 41,
        "department_id": 1,
        "status": RequisitionStatus.SUBMITTED,
        "justification": "<script>alert(1)</script>",
        "requester_name": "Priya",
        "requester_email": "priya@example.test",
        "items": (RequisitionOrderLine(1, "Mouse", Decimal(1), Decimal(10)),),
    }
    return RequisitionReview(**{**values, **changes})


@pytest.fixture
def approvals() -> Mock:
    service = Mock()
    service.get_review.return_value = make_review()
    return service


@pytest.fixture
def client(approvals) -> TestClient:
    server = FastMCP("test")
    register_approval_pages(server, approvals, SIGNER)
    app = ApiKeyMiddleware(server.streamable_http_app(), lambda _: None)
    return TestClient(app)


def test_token_round_trip() -> None:
    assert SIGNER.read_token(SIGNER.create_token(LINK)) == LINK


@pytest.mark.parametrize("token", ["", "x", "41.2.9999999999.bad", "é.é"])
def test_invalid_tokens_are_refused(token: str) -> None:
    with pytest.raises(AuthorizationError, match="not valid"):
        SIGNER.read_token(token)


def test_token_cannot_be_moved_to_another_requisition() -> None:
    token = SIGNER.create_token(LINK).replace("41.", "42.", 1)

    with pytest.raises(AuthorizationError, match="not valid"):
        SIGNER.read_token(token)


def test_token_expires() -> None:
    old = ApprovalLinkSigner("s" * 40, clock=lambda: 0).create_token(LINK)
    later = ApprovalLinkSigner(
        "s" * 40, clock=lambda: LINK_LIFETIME_SECONDS + 1
    )

    with pytest.raises(AuthorizationError, match="expired"):
        later.read_token(old)


def test_opening_the_link_shows_the_request_without_deciding(
    client, approvals
) -> None:
    response = client.get(f"/approvals/{SIGNER.create_token(LINK)}")

    assert response.status_code == 200
    assert "Mouse" in response.text
    assert "<script>" not in response.text
    approvals.decide.assert_not_called()


def test_submitting_the_page_decides_as_the_linked_manager(
    client, approvals
) -> None:
    client.post(
        f"/approvals/{SIGNER.create_token(LINK)}",
        data={"decision": "Rejected", "comment": "Not in budget"},
    )

    approvals.decide.assert_called_once_with(
        2, 41, ApprovalDraft(ApprovalDecision.REJECTED, "Not in budget")
    )


def test_bad_link_or_decision_changes_nothing(client, approvals) -> None:
    bad_link = client.post("/approvals/bad", data={"decision": "Approved"})
    bad_decision = client.post(
        f"/approvals/{SIGNER.create_token(LINK)}", data={"decision": "Maybe"}
    )

    assert bad_link.status_code == 403
    assert bad_decision.status_code == 400
    approvals.decide.assert_not_called()


def test_mcp_endpoint_still_requires_a_key(client) -> None:
    assert client.post("/mcp").status_code == 401


class FakeDatabase:
    @contextmanager
    def connect(self):
        yield "connection"


def make_email_service(review: RequisitionReview):
    users = Mock()
    users.list_active_manager_contacts.return_value = [
        ManagerContact(2, "Amit", "amit@example.test"),
        ManagerContact(7, "Demo", "demo@procurement.local"),
    ]
    requisitions = Mock()
    requisitions.get_review.return_value = review
    sender = Mock()
    service = ApprovalEmailService(
        FakeDatabase(), users, requisitions, SIGNER, sender, "https://x.test/"
    )
    return service, sender


def test_manager_email_contains_their_personal_link() -> None:
    service, sender = make_email_service(make_review())

    service.request_approval(41)

    sender.queue.assert_called_once()
    recipient, _, body = sender.queue.call_args.args
    token = body.split("https://x.test/approvals/")[1].split()[0]
    assert recipient == "amit@example.test"
    assert SIGNER.read_token(token) == LINK


def test_requester_email_reports_the_decision_and_comment() -> None:
    service, sender = make_email_service(
        make_review(status=RequisitionStatus.REJECTED, decision_comment="Later")
    )

    service.announce_decision(41)

    recipient, subject, body = sender.queue.call_args.args
    assert recipient == "priya@example.test"
    assert subject == "Requisition 41 was rejected"
    assert "Later" in body


def test_email_is_off_without_a_password_and_checks_the_rest(monkeypatch) -> None:
    monkeypatch.setattr("procurement_poc.core.config.load_dotenv", lambda: None)
    for name in ("SMTP_PASSWORD", "SMTP_HOST", "PUBLIC_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    assert load_email_settings() is None

    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    with pytest.raises(ConfigurationError, match="SMTP_HOST"):
        load_email_settings()
