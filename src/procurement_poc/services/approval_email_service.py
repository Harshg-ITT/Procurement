import logging

from procurement_poc.auth.approval_links import ApprovalLink, ApprovalLinkSigner
from procurement_poc.core.exceptions import ProcurementError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.email_approvals.email_sender import EmailSender
from procurement_poc.models.requisition import RequisitionReview
from procurement_poc.repositories.requisition_repository import (
    RequisitionRepository,
)
from procurement_poc.repositories.user_repository import UserRepository

# Demo addresses such as requester.it@procurement.local cannot receive mail.
UNDELIVERABLE_SUFFIX = ".local"

logger = logging.getLogger(__name__)


class ApprovalEmailService:
    """Emails managers about new requests and requesters about decisions.

    Call it only after the related transaction has committed. An email problem
    is logged and never undoes or hides the saved change.
    """

    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        requisitions: RequisitionRepository,
        signer: ApprovalLinkSigner,
        sender: EmailSender,
        public_base_url: str,
    ) -> None:
        self._database = database
        self._users = users
        self._requisitions = requisitions
        self._signer = signer
        self._sender = sender
        self._public_base_url = public_base_url.rstrip("/")

    def request_approval(self, requisition_id: int) -> None:
        try:
            with self._database.connect() as connection:
                review = self._requisitions.get_review(connection, requisition_id)
                managers = (
                    []
                    if review is None
                    else self._users.list_active_manager_contacts(
                        connection,
                        review.department_id,
                    )
                )
        except ProcurementError:
            logger.exception("Unable to prepare the approval email.")
            return
        for manager in managers:
            token = self._signer.create_token(
                ApprovalLink(requisition_id, manager.user_id)
            )
            self._queue(
                manager.email,
                f"Requisition {requisition_id} needs your approval",
                f"Hello {manager.full_name},\n\n"
                f"{review.requester_name} submitted requisition "
                f"{requisition_id}.\n\n"
                f"Reason: {review.justification}\n\n"
                "Review the items, then approve or reject with a comment:\n"
                f"{self._public_base_url}/approvals/{token}\n\n"
                "This link is personal to you and expires in 7 days. "
                "Do not forward it.\n",
            )

    def announce_decision(self, requisition_id: int) -> None:
        try:
            with self._database.connect() as connection:
                review = self._requisitions.get_review(connection, requisition_id)
        except ProcurementError:
            logger.exception("Unable to prepare the decision email.")
            return
        if review is not None:
            self._queue(
                review.requester_email,
                f"Requisition {requisition_id} was {review.status.value.lower()}",
                self._decision_body(review),
            )

    @staticmethod
    def _decision_body(review: RequisitionReview) -> str:
        return (
            f"Hello {review.requester_name},\n\n"
            f"Your requisition {review.requisition_id} was "
            f"{review.status.value.lower()}.\n\n"
            f"Manager comment: {review.decision_comment or 'None'}\n"
        )

    def _queue(self, recipient: str, subject: str, body: str) -> None:
        if recipient.lower().endswith(UNDELIVERABLE_SUFFIX):
            logger.info("Skipped '%s': demo email address.", subject)
            return
        self._sender.queue(recipient, subject, body)
