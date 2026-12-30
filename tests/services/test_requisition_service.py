from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.models.purchase_order import PurchaseOrderStatus
from procurement_poc.models.requisition import (
    RequisitionDraft,
    RequisitionItem,
    RequisitionRecord,
    RequisitionStatus,
    RequisitionSummary,
)
from procurement_poc.models.user import Requester
from procurement_poc.services.requisition_service import RequisitionService


class FakeDatabase:
    def __init__(self) -> None:
        self.connection = object()
        self.was_committed = False
        self.was_rolled_back = False

    @contextmanager
    def transaction(self):
        try:
            yield self.connection
            self.was_committed = True
        except Exception:
            self.was_rolled_back = True
            raise

    @contextmanager
    def connect(self):
        yield self.connection


def make_draft() -> RequisitionDraft:
    return RequisitionDraft(
        justification="Replace a damaged laptop",
        items=(
            RequisitionItem(
                item_name="Laptop",
                quantity=Decimal("1"),
                estimated_unit_price=Decimal("1250.00"),
            ),
        ),
    )


def make_service(
    requester: Requester | None,
    manager_ids: list[int],
) -> tuple[RequisitionService, FakeDatabase, Mock, Mock, Mock]:
    database = FakeDatabase()
    users = Mock()
    users.get_active_requester.return_value = requester
    users.list_active_manager_ids.return_value = manager_ids
    requisitions = Mock()
    requisitions.create.return_value = 41
    purchase_orders = Mock()
    audit_logs = Mock()
    notifications = Mock()
    service = RequisitionService(
        database,
        users,
        requisitions,
        purchase_orders,
        audit_logs,
        notifications,
    )
    return service, database, requisitions, audit_logs, notifications


def test_create_requisition_commits_and_notifies_department_manager() -> None:
    service, database, requisitions, audit_logs, notifications = make_service(
        Requester(user_id=3, department_id=1),
        [2],
    )

    requisition_id = service.create_requisition(3, make_draft())

    assert requisition_id == 41
    assert database.was_committed
    requisitions.create.assert_called_once()
    audit_logs.record_requisition_submission.assert_called_once_with(
        database.connection,
        3,
        41,
        1,
    )
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [2],
        "Requisition 41 is awaiting approval.",
    )


def test_create_requisition_rejects_non_requester_without_writes() -> None:
    service, database, requisitions, audit_logs, notifications = make_service(
        None,
        [],
    )

    with pytest.raises(AuthorizationError, match="active requester"):
        service.create_requisition(12, make_draft())

    assert database.was_rolled_back
    requisitions.create.assert_not_called()
    audit_logs.record_requisition_submission.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_create_requisition_requires_department_manager() -> None:
    service, database, requisitions, audit_logs, notifications = make_service(
        Requester(user_id=5, department_id=3),
        [],
    )

    with pytest.raises(ValidationError, match="No active manager"):
        service.create_requisition(5, make_draft())

    assert database.was_rolled_back
    requisitions.create.assert_not_called()
    audit_logs.record_requisition_submission.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_requester_can_cancel_their_submitted_requisition() -> None:
    service, database, requisitions, audit_logs, notifications = make_service(
        Requester(user_id=3, department_id=1),
        [2],
    )
    requisitions.get_for_update.return_value = RequisitionRecord(
        requisition_id=41,
        requester_id=3,
        department_id=1,
        status=RequisitionStatus.SUBMITTED,
    )
    requisitions.update_status.return_value = True

    service.cancel_requisition(3, 41)

    assert database.was_committed
    requisitions.update_status.assert_called_once_with(
        database.connection,
        41,
        RequisitionStatus.SUBMITTED,
        RequisitionStatus.CANCELLED,
    )
    audit_logs.record_action.assert_called_once()
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [2],
        "Requisition 41 was cancelled by its requester.",
    )


def test_requester_cannot_cancel_another_users_requisition() -> None:
    service, database, requisitions, audit_logs, notifications = make_service(
        Requester(user_id=3, department_id=1),
        [2],
    )
    requisitions.get_for_update.return_value = RequisitionRecord(
        requisition_id=41,
        requester_id=8,
        department_id=1,
        status=RequisitionStatus.SUBMITTED,
    )

    with pytest.raises(AuthorizationError, match="own requisitions"):
        service.cancel_requisition(3, 41)

    assert database.was_rolled_back
    requisitions.update_status.assert_not_called()
    audit_logs.record_action.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_requester_can_list_their_requisitions() -> None:
    service, database, requisitions, _, _ = make_service(
        Requester(user_id=3, department_id=1),
        [2],
    )
    expected = [Mock()]
    requisitions.list_by_requester.return_value = expected

    result = service.list_my_requisitions(3)

    assert result == expected
    requisitions.list_by_requester.assert_called_once_with(
        database.connection,
        3,
    )


def test_non_requester_cannot_list_requisitions() -> None:
    service, _, requisitions, _, _ = make_service(None, [])

    with pytest.raises(AuthorizationError, match="active requester"):
        service.list_my_requisitions(99)

    requisitions.list_by_requester.assert_not_called()


def test_requester_cannot_view_another_users_requisition() -> None:
    service, database, requisitions, _, _ = make_service(
        Requester(user_id=3, department_id=1),
        [2],
    )
    requisitions.get_for_requester.return_value = None

    with pytest.raises(ValidationError, match="You have no requisition"):
        service.get_my_requisition(3, 99)

    requisitions.get_for_requester.assert_called_once_with(
        database.connection,
        3,
        99,
    )


@pytest.mark.parametrize(
    ("status", "order_status", "stage"),
    [
        ("Submitted", None, "Submitted - Awaiting Manager Approval"),
        ("Approved", None, "Approved - Awaiting Purchase Order"),
        ("Rejected", None, "Rejected"),
        ("Cancelled", None, "Cancelled"),
        ("Approved", "Created", "Purchase Order Created"),
        ("Approved", "Partially Received", "Purchase Order Partially Received"),
    ],
)
def test_requisition_stage_follows_the_purchase_order(
    status: str,
    order_status: str | None,
    stage: str,
) -> None:
    summary = RequisitionSummary(
        requisition_id=4,
        status=RequisitionStatus(status),
        justification="Broken keyboard",
        submitted_at=datetime(2026, 1, 1),
        purchase_order_status=(
            None if order_status is None else PurchaseOrderStatus(order_status)
        ),
    )

    assert summary.stage == stage
