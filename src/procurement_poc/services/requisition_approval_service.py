from dataclasses import replace

import pyodbc

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.approval import ApprovalDecision, ApprovalDraft
from procurement_poc.models.requisition import (
    RequisitionForApproval,
    RequisitionReview,
    RequisitionStatus,
)
from procurement_poc.repositories.approval_repository import ApprovalRepository
from procurement_poc.repositories.audit_log_repository import AuditLogRepository
from procurement_poc.repositories.notification_repository import (
    NotificationRepository,
)
from procurement_poc.repositories.purchase_order_repository import (
    PurchaseOrderRepository,
)
from procurement_poc.repositories.requisition_repository import (
    RequisitionRepository,
)
from procurement_poc.repositories.user_repository import UserRepository
from procurement_poc.services.approval_email_service import ApprovalEmailService


class RequisitionApprovalService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        requisitions: RequisitionRepository,
        approvals: ApprovalRepository,
        purchase_orders: PurchaseOrderRepository,
        audit_logs: AuditLogRepository,
        notifications: NotificationRepository,
        emails: ApprovalEmailService | None = None,
    ) -> None:
        self._database = database
        self._users = users
        self._requisitions = requisitions
        self._approvals = approvals
        self._purchase_orders = purchase_orders
        self._audit_logs = audit_logs
        self._notifications = notifications
        self._emails = emails

    def list_pending(self, manager_id: int) -> list[RequisitionForApproval]:
        with self._database.connect() as connection:
            department_id = self._users.get_active_manager_department(
                connection,
                manager_id,
            )
            if department_id is None:
                raise AuthorizationError(
                    "Only an active manager can view pending requisitions."
                )
            pending = self._requisitions.list_pending_for_department(
                connection,
                department_id,
            )
            return [
                replace(
                    requisition,
                    items=tuple(
                        self._purchase_orders.list_requisition_items(
                            connection,
                            requisition.requisition_id,
                        )
                    ),
                )
                for requisition in pending
            ]

    def get_review(
        self,
        manager_id: int,
        requisition_id: int,
    ) -> RequisitionReview:
        with self._database.connect() as connection:
            review = self._requisitions.get_review(connection, requisition_id)
            if review is None:
                raise ValidationError("The requisition does not exist.")
            if not self._users.is_active_manager_for_department(
                connection,
                manager_id,
                review.department_id,
            ):
                raise AuthorizationError(
                    "Only an active manager in the requester's department "
                    "can review this requisition."
                )
            items = self._purchase_orders.list_requisition_items(
                connection,
                requisition_id,
            )
            return replace(review, items=tuple(items))

    def decide(
        self,
        manager_id: int,
        requisition_id: int,
        draft: ApprovalDraft,
    ) -> None:
        with self._database.transaction() as connection:
            requisition = self._requisitions.get_for_update(
                connection,
                requisition_id,
            )
            if requisition is None:
                raise ValidationError("The requisition does not exist.")
            if not self._users.is_active_manager_for_department(
                connection,
                manager_id,
                requisition.department_id,
            ):
                raise AuthorizationError(
                    "Only an active manager in the requester's department "
                    "can decide this requisition."
                )
            self._require_submitted(requisition.status)
            new_status = self._status_for(draft.decision)
            was_updated = self._requisitions.update_status(
                connection,
                requisition_id,
                requisition.status,
                new_status,
            )
            if not was_updated:
                raise ValidationError(
                    "The requisition status changed before the decision was saved."
                )
            self._approvals.create(
                connection,
                requisition_id,
                manager_id,
                draft,
            )
            self._record_decision(
                connection,
                manager_id,
                requisition_id,
                draft,
            )
            self._notify_requester(
                connection,
                requisition.requester_id,
                requisition_id,
                draft.decision,
            )
        if self._emails is not None:
            self._emails.announce_decision(requisition_id)

    @staticmethod
    def _require_submitted(status: RequisitionStatus) -> None:
        if status is not RequisitionStatus.SUBMITTED:
            raise ValidationError("Only submitted requisitions can be decided.")

    @staticmethod
    def _status_for(decision: ApprovalDecision) -> RequisitionStatus:
        if decision is ApprovalDecision.APPROVED:
            return RequisitionStatus.APPROVED
        return RequisitionStatus.REJECTED

    def _record_decision(
        self,
        connection: pyodbc.Connection,
        manager_id: int,
        requisition_id: int,
        draft: ApprovalDraft,
    ) -> None:
        action_name = f"Requisition{draft.decision.value}"
        details = draft.comment or f"Requisition {draft.decision.value.lower()}."
        self._audit_logs.record_action(
            connection,
            manager_id,
            action_name,
            f"Requisition:{requisition_id}",
            details,
        )

    def _notify_requester(
        self,
        connection: pyodbc.Connection,
        requester_id: int,
        requisition_id: int,
        decision: ApprovalDecision,
    ) -> None:
        message = (
            f"Requisition {requisition_id} was {decision.value.lower()}."
        )
        self._notifications.notify_users(
            connection,
            [requester_id],
            message,
        )
