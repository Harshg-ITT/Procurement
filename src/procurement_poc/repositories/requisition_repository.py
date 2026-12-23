import pyodbc

from procurement_poc.models.requisition import (
    RequisitionDraft,
    RequisitionStatus,
    RequisitionSummary,
)


class RequisitionRepository:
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
