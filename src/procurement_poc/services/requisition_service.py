from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.requisition import (
    RequisitionDetails,
    RequisitionDraft,
    RequisitionSummary,
    RequisitionStatus,
)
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


class RequisitionService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        requisitions: RequisitionRepository,
        purchase_orders: PurchaseOrderRepository,
        audit_logs: AuditLogRepository,
        notifications: NotificationRepository,
        emails: ApprovalEmailService | None = None,
    ) -> None:
        self._database = database
        self._users = users
        self._requisitions = requisitions
        self._purchase_orders = purchase_orders
        self._audit_logs = audit_logs
        self._notifications = notifications
        self._emails = emails

    def create_requisition(
        self,
        requester_id: int,
        draft: RequisitionDraft,
    ) -> int:
        with self._database.transaction() as connection:
            requester = self._users.get_active_requester(connection, requester_id)
            if requester is None:
                raise AuthorizationError(
                    "Only an active requester can submit a requisition."
                )

            manager_ids = self._users.list_active_manager_ids(
                connection,
                requester.department_id,
            )
            if not manager_ids:
                raise ValidationError(
                    "No active manager is assigned to the requester's department."
                )

            requisition_id = self._requisitions.create(
                connection,
                requester.user_id,
                requester.department_id,
                draft,
            )
            self._audit_logs.record_requisition_submission(
                connection,
                requester.user_id,
                requisition_id,
                len(draft.items),
            )
            self._notifications.notify_users(
                connection,
                manager_ids,
                f"Requisition {requisition_id} is awaiting approval.",
            )
        if self._emails is not None:
            self._emails.request_approval(requisition_id)
        return requisition_id

    def list_my_requisitions(
        self,
        requester_id: int,
    ) -> list[RequisitionSummary]:
        with self._database.connect() as connection:
            requester = self._users.get_active_requester(connection, requester_id)
            if requester is None:
                raise AuthorizationError(
                    "Only an active requester can view their requisitions."
                )
            return self._requisitions.list_by_requester(
                connection,
                requester.user_id,
            )

    def get_my_requisition(
        self,
        requester_id: int,
        requisition_id: int,
    ) -> RequisitionDetails:
        with self._database.connect() as connection:
            requester = self._users.get_active_requester(connection, requester_id)
            if requester is None:
                raise AuthorizationError(
                    "Only an active requester can view their requisitions."
                )
            summary = self._requisitions.get_for_requester(
                connection,
                requester.user_id,
                requisition_id,
            )
            if summary is None:
                # Do not reveal whether another user's requisition exists.
                raise ValidationError(
                    f"You have no requisition with ID {requisition_id}."
                )
            items = self._purchase_orders.list_requisition_items(
                connection,
                requisition_id,
            )
            order = (
                None
                if summary.purchase_order_id is None
                else self._purchase_orders.get_details(
                    connection,
                    summary.purchase_order_id,
                )
            )
            return RequisitionDetails(
                summary=summary,
                items=tuple(items),
                order_items=() if order is None else order.items,
            )

    def cancel_requisition(
        self,
        requester_id: int,
        requisition_id: int,
    ) -> None:
        with self._database.transaction() as connection:
            requester = self._users.get_active_requester(connection, requester_id)
            if requester is None:
                raise AuthorizationError(
                    "Only an active requester can cancel a requisition."
                )
            requisition = self._requisitions.get_for_update(
                connection,
                requisition_id,
            )
            if requisition is None:
                raise ValidationError("The requisition does not exist.")
            if requisition.requester_id != requester.user_id:
                raise AuthorizationError(
                    "A requester can only cancel their own requisitions."
                )
            if requisition.status is not RequisitionStatus.SUBMITTED:
                raise ValidationError(
                    "Only submitted requisitions can be cancelled."
                )
            was_cancelled = self._requisitions.update_status(
                connection,
                requisition_id,
                RequisitionStatus.SUBMITTED,
                RequisitionStatus.CANCELLED,
            )
            if not was_cancelled:
                raise ValidationError(
                    "The requisition status changed before cancellation."
                )
            self._audit_logs.record_action(
                connection,
                requester.user_id,
                "RequisitionCancelled",
                f"Requisition:{requisition_id}",
                "Requester cancelled the submitted requisition.",
            )
            manager_ids = self._users.list_active_manager_ids(
                connection,
                requisition.department_id,
            )
            if manager_ids:
                self._notifications.notify_users(
                    connection,
                    manager_ids,
                    f"Requisition {requisition_id} was cancelled by its requester.",
                )
