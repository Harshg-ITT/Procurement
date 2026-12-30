from contextlib import contextmanager
from datetime import datetime
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.models.approval import ApprovalDecision, ApprovalDraft
from procurement_poc.models.requisition import (
    RequisitionForApproval,
    RequisitionRecord,
    RequisitionStatus,
)
from procurement_poc.services.requisition_approval_service import (
    RequisitionApprovalService,
)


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


def make_service(
    status: RequisitionStatus = RequisitionStatus.SUBMITTED,
    is_department_manager: bool = True,
):
    database = FakeDatabase()
    users = Mock()
    users.is_active_manager_for_department.return_value = is_department_manager
    requisitions = Mock()
    requisitions.get_for_update.return_value = RequisitionRecord(
        requisition_id=41,
        requester_id=3,
        department_id=1,
        status=status,
    )
    requisitions.update_status.return_value = True
    approvals = Mock()
    purchase_orders = Mock()
    purchase_orders.list_requisition_items.return_value = ["line"]
    audit_logs = Mock()
    notifications = Mock()
    service = RequisitionApprovalService(
        database,
        users,
        requisitions,
        approvals,
        purchase_orders,
        audit_logs,
        notifications,
    )
    return (
        service,
        database,
        users,
        requisitions,
        approvals,
        audit_logs,
        notifications,
    )


def test_manager_approval_updates_status_and_notifies_requester() -> None:
    service, database, _, requisitions, approvals, audit_logs, notifications = (
        make_service()
    )

    service.decide(2, 41, ApprovalDraft(ApprovalDecision.APPROVED, "Approved"))

    assert database.was_committed
    requisitions.update_status.assert_called_once_with(
        database.connection,
        41,
        RequisitionStatus.SUBMITTED,
        RequisitionStatus.APPROVED,
    )
    approvals.create.assert_called_once()
    audit_logs.record_action.assert_called_once()
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [3],
        "Requisition 41 was approved.",
    )


def test_manager_rejection_records_comment() -> None:
    service, database, _, _, approvals, _, notifications = make_service()
    draft = ApprovalDraft(ApprovalDecision.REJECTED, "Not in budget")

    service.decide(2, 41, draft)

    approvals.create.assert_called_once_with(database.connection, 41, 2, draft)
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [3],
        "Requisition 41 was rejected.",
    )


def test_non_department_manager_cannot_decide() -> None:
    service, database, _, requisitions, approvals, audit_logs, notifications = (
        make_service(is_department_manager=False)
    )

    with pytest.raises(AuthorizationError, match="requester's department"):
        service.decide(9, 41, ApprovalDraft(ApprovalDecision.APPROVED))

    assert database.was_rolled_back
    requisitions.update_status.assert_not_called()
    approvals.create.assert_not_called()
    audit_logs.record_action.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_already_decided_requisition_cannot_be_decided_again() -> None:
    service, database, _, _, approvals, _, _ = make_service(
        status=RequisitionStatus.APPROVED,
    )

    with pytest.raises(ValidationError, match="Only submitted"):
        service.decide(2, 41, ApprovalDraft(ApprovalDecision.REJECTED))

    assert database.was_rolled_back
    approvals.create.assert_not_called()


def test_manager_can_list_only_their_department_queue() -> None:
    service, database, users, requisitions, _, _, _ = make_service()
    users.get_active_manager_department.return_value = 1
    requisitions.list_pending_for_department.return_value = [
        RequisitionForApproval(41, 3, "Priya", "Laptop", datetime(2026, 1, 1))
    ]

    pending = service.list_pending(2)

    assert [item.requisition_id for item in pending] == [41]
    assert pending[0].items == ("line",)
    requisitions.list_pending_for_department.assert_called_once_with(
        database.connection,
        1,
    )
