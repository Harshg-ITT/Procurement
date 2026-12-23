import pyodbc


class AuditLogRepository:
    def record_requisition_submission(
        self,
        connection: pyodbc.Connection,
        requester_id: int,
        requisition_id: int,
        item_count: int,
    ) -> None:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.AuditLogs
                (ActingUserId, ActionName, RecordReference, Details)
            VALUES (?, ?, ?, ?)
            """,
            requester_id,
            "RequisitionSubmitted",
            f"Requisition:{requisition_id}",
            f"Submitted with {item_count} item(s).",
        )
        cursor.close()
