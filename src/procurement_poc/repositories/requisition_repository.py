import pyodbc

from procurement_poc.models.requisition import (
    RequisitionDraft,
    RequisitionForApproval,
    RequisitionRecord,
    RequisitionStatus,
    RequisitionSummary,
)


class RequisitionRepository:
    def get_for_update(
        self,
        connection: pyodbc.Connection,
        requisition_id: int,
    ) -> RequisitionRecord | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT RequisitionId, RequesterId, DepartmentId, Status
            FROM dbo.PurchaseRequisitions WITH (UPDLOCK, HOLDLOCK)
            WHERE RequisitionId = ?
            """,
            requisition_id,
        )
        row = cursor.fetchone()
        cursor.close()
        if row is None:
            return None
        return RequisitionRecord(
            requisition_id=row[0],
            requester_id=row[1],
            department_id=row[2],
            status=RequisitionStatus(row[3]),
        )

    def update_status(
        self,
        connection: pyodbc.Connection,
        requisition_id: int,
        current_status: RequisitionStatus,
        new_status: RequisitionStatus,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE dbo.PurchaseRequisitions
            SET Status = ?, UpdatedAt = SYSUTCDATETIME()
            WHERE RequisitionId = ? AND Status = ?
            """,
            new_status.value,
            requisition_id,
            current_status.value,
        )
        was_updated = cursor.rowcount == 1
        cursor.close()
        return was_updated

    def list_pending_for_department(
        self,
        connection: pyodbc.Connection,
        department_id: int,
    ) -> list[RequisitionForApproval]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Requisitions.RequisitionId,
                   Requisitions.RequesterId,
                   Users.FullName,
                   Requisitions.Justification,
                   Requisitions.SubmittedAt
            FROM dbo.PurchaseRequisitions AS Requisitions
            INNER JOIN dbo.Users AS Users
                ON Users.UserId = Requisitions.RequesterId
            WHERE Requisitions.DepartmentId = ?
              AND Requisitions.Status = ?
            ORDER BY Requisitions.SubmittedAt, Requisitions.RequisitionId
            """,
            department_id,
            RequisitionStatus.SUBMITTED.value,
        )
        requisitions = [
            RequisitionForApproval(
                requisition_id=row[0],
                requester_id=row[1],
                requester_name=row[2],
                justification=row[3],
                submitted_at=row[4],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return requisitions

    def create(
        self,
        connection: pyodbc.Connection,
        requester_id: int,
        department_id: int,
        draft: RequisitionDraft,
    ) -> int:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.PurchaseRequisitions
                (RequesterId, DepartmentId, Justification, Status)
            OUTPUT INSERTED.RequisitionId
            VALUES (?, ?, ?, ?)
            """,
            requester_id,
            department_id,
            draft.justification,
            RequisitionStatus.SUBMITTED.value,
        )
        row = cursor.fetchone()
        if row is None:
            cursor.close()
            raise pyodbc.DataError("SQL Server returned no requisition identifier.")
        requisition_id = row[0]
        cursor.executemany(
            """
            INSERT INTO dbo.RequisitionItems
                (RequisitionId, ItemName, Quantity, EstimatedUnitPrice)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    requisition_id,
                    item.item_name,
                    item.quantity,
                    item.estimated_unit_price,
                )
                for item in draft.items
            ],
        )
        cursor.close()
        return requisition_id

    def list_by_requester(
        self,
        connection: pyodbc.Connection,
        requester_id: int,
    ) -> list[RequisitionSummary]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT RequisitionId, Status, Justification, SubmittedAt
            FROM dbo.PurchaseRequisitions
            WHERE RequesterId = ?
            ORDER BY SubmittedAt DESC, RequisitionId DESC
            """,
            requester_id,
        )
        requisitions = [
            RequisitionSummary(
                requisition_id=row[0],
                status=RequisitionStatus(row[1]),
                justification=row[2],
                submitted_at=row[3],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return requisitions
