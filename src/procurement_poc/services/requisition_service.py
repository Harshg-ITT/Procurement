from procurement_poc.database import DatabaseConnection
from procurement_poc.exceptions import AuthorizationError, ValidationError
from procurement_poc.models.requisition import (
    RequisitionDraft,
    RequisitionSummary,
    RequisitionStatus,
)
from procurement_poc.repositories.audit_log_repository import AuditLogRepository
from procurement_poc.repositories.notification_repository import (
    NotificationRepository,
)
from procurement_poc.repositories.requisition_repository import (
    RequisitionRepository,
)
from procurement_poc.repositories.user_repository import UserRepository


class RequisitionService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        requisitions: RequisitionRepository,
        audit_logs: AuditLogRepository,
        notifications: NotificationRepository,
    ) -> None:
        self._database = database
        self._users = users
        self._requisitions = requisitions
        self._audit_logs = audit_logs
        self._notifications = notifications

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
