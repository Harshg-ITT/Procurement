import pyodbc


class AuditLogRepository:
    def record_action(
        self,
        connection: pyodbc.Connection,
        acting_user_id: int,
        action_name: str,
        record_reference: str,
        details: str,
    ) -> None:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.AuditLogs
                (ActingUserId, ActionName, RecordReference, Details)
            VALUES (?, ?, ?, ?)
            """,
            acting_user_id,
            action_name,
            record_reference,
            details,
        )
        cursor.close()

    def record_requisition_submission(
        self,
        connection: pyodbc.Connection,
        requester_id: int,
        requisition_id: int,
        item_count: int,
    ) -> None:
        self.record_action(
            connection,
            requester_id,
            "RequisitionSubmitted",
            f"Requisition:{requisition_id}",
            f"Submitted with {item_count} item(s).",
        )
