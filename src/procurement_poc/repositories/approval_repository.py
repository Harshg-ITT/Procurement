import pyodbc

from procurement_poc.models.approval import ApprovalDraft


class ApprovalRepository:
    def create(
        self,
        connection: pyodbc.Connection,
        requisition_id: int,
        approver_id: int,
        draft: ApprovalDraft,
    ) -> None:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.Approvals
                (RequisitionId, ApproverId, Decision, Comment)
            VALUES (?, ?, ?, ?)
            """,
            requisition_id,
            approver_id,
            draft.decision.value,
            draft.comment,
        )
        cursor.close()
