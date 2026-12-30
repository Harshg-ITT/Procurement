from decimal import Decimal

import pyodbc

from procurement_poc.models.purchase_order import (
    PurchaseOrderDetails,
    PurchaseOrderItemSummary,
    PurchaseOrderListEntry,
    PurchaseOrderRecord,
    PurchaseOrderStatus,
    PurchaseOrderSummary,
    RequisitionForProcurement,
    RequisitionOrderLine,
)
from procurement_poc.models.requisition import RequisitionStatus


class PurchaseOrderRepository:
    def list_all(
        self,
        connection: pyodbc.Connection,
    ) -> list[PurchaseOrderListEntry]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Orders.PurchaseOrderId,
                   Orders.PurchaseOrderNumber,
                   Orders.RequisitionId,
                   Suppliers.SupplierName,
                   Orders.Status
            FROM dbo.PurchaseOrders AS Orders
            INNER JOIN dbo.Suppliers AS Suppliers
                ON Suppliers.SupplierId = Orders.SupplierId
            ORDER BY Orders.PurchaseOrderId DESC
            """
        )
        orders = [
            PurchaseOrderListEntry(
                purchase_order_id=row[0],
                order_number=row[1],
                requisition_id=row[2],
                supplier_name=row[3],
                status=PurchaseOrderStatus(row[4]),
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return orders

    def get_details(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> PurchaseOrderDetails | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT PurchaseOrderNumber, RequisitionId, SupplierId, Status
            FROM dbo.PurchaseOrders
            WHERE PurchaseOrderId = ?
            """,
            purchase_order_id,
        )
        order_row = cursor.fetchone()
        cursor.close()
        if order_row is None:
            return None

        items = self._list_order_items(connection, purchase_order_id)
        return PurchaseOrderDetails(
            purchase_order_id=purchase_order_id,
            order_number=order_row[0],
            requisition_id=order_row[1],
            supplier_id=order_row[2],
            status=PurchaseOrderStatus(order_row[3]),
            items=tuple(items),
        )

    @staticmethod
    def _list_order_items(
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> list[PurchaseOrderItemSummary]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT PurchaseOrderItems.PurchaseOrderItemId,
                   PurchaseOrderItems.ItemName,
                   PurchaseOrderItems.OrderedQuantity,
                   PurchaseOrderItems.UnitPrice,
                   COALESCE(SUM(GoodsReceiptItems.ReceivedQuantity), 0)
            FROM dbo.PurchaseOrderItems AS PurchaseOrderItems
            LEFT JOIN dbo.GoodsReceiptItems AS GoodsReceiptItems
                ON GoodsReceiptItems.PurchaseOrderItemId =
                   PurchaseOrderItems.PurchaseOrderItemId
            WHERE PurchaseOrderItems.PurchaseOrderId = ?
            GROUP BY PurchaseOrderItems.PurchaseOrderItemId,
                     PurchaseOrderItems.ItemName,
                     PurchaseOrderItems.OrderedQuantity,
                     PurchaseOrderItems.UnitPrice
            ORDER BY PurchaseOrderItems.PurchaseOrderItemId
            """,
            purchase_order_id,
        )
        items = [
            PurchaseOrderItemSummary(
                purchase_order_item_id=row[0],
                item_name=row[1],
                ordered_quantity=row[2],
                unit_price=row[3],
                received_quantity=row[4],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return items

    def list_approved_requisitions(
        self,
        connection: pyodbc.Connection,
    ) -> list[RequisitionForProcurement]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Requisitions.RequisitionId,
                   Users.FullName,
                   Requisitions.Justification,
                   Requisitions.UpdatedAt
            FROM dbo.PurchaseRequisitions AS Requisitions
            INNER JOIN dbo.Users AS Users
                ON Users.UserId = Requisitions.RequesterId
            WHERE Requisitions.Status = ?
              AND NOT EXISTS (
                  SELECT 1
                  FROM dbo.PurchaseOrders AS Orders
                  WHERE Orders.RequisitionId = Requisitions.RequisitionId
              )
            ORDER BY Requisitions.UpdatedAt, Requisitions.RequisitionId
            """,
            RequisitionStatus.APPROVED.value,
        )
        requisitions = [
            RequisitionForProcurement(
                requisition_id=row[0],
                requester_name=row[1],
                justification=row[2],
                approved_at=row[3],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return requisitions

    def list_requisition_items(
        self,
        connection: pyodbc.Connection,
        requisition_id: int,
    ) -> list[RequisitionOrderLine]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT RequisitionItemId, ItemName, Quantity, EstimatedUnitPrice
            FROM dbo.RequisitionItems
            WHERE RequisitionId = ?
            ORDER BY RequisitionItemId
            """,
            requisition_id,
        )
        lines = [
            RequisitionOrderLine(
                requisition_item_id=row[0],
                item_name=row[1],
                quantity=row[2],
                estimated_unit_price=row[3],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return lines

    def exists_for_requisition(
        self,
        connection: pyodbc.Connection,
        requisition_id: int,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM dbo.PurchaseOrders
            WHERE RequisitionId = ?
            """,
            requisition_id,
        )
        exists = cursor.fetchone() is not None
        cursor.close()
        return exists

    def create(
        self,
        connection: pyodbc.Connection,
        order_number: str,
        requisition_id: int,
        supplier_id: int,
        created_by: int,
        lines: list[RequisitionOrderLine],
        item_prices: dict[int, Decimal],
    ) -> PurchaseOrderSummary:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.PurchaseOrders
                (PurchaseOrderNumber, RequisitionId, SupplierId, Status, CreatedBy)
            OUTPUT INSERTED.PurchaseOrderId
            VALUES (?, ?, ?, ?, ?)
            """,
            order_number,
            requisition_id,
            supplier_id,
            PurchaseOrderStatus.CREATED.value,
            created_by,
        )
        row = cursor.fetchone()
        if row is None:
            cursor.close()
            raise pyodbc.DataError("SQL Server returned no purchase order identifier.")
        purchase_order_id = row[0]
        cursor.executemany(
            """
            INSERT INTO dbo.PurchaseOrderItems
                (PurchaseOrderId, ItemName, OrderedQuantity, UnitPrice)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    purchase_order_id,
                    line.item_name,
                    line.quantity,
                    item_prices[line.requisition_item_id],
                )
                for line in lines
            ],
        )
        cursor.close()
        return PurchaseOrderSummary(
            purchase_order_id=purchase_order_id,
            order_number=order_number,
            requisition_id=requisition_id,
            supplier_id=supplier_id,
            status=PurchaseOrderStatus.CREATED,
        )

    def get_for_update(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> PurchaseOrderRecord | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT PurchaseOrders.PurchaseOrderId,
                   PurchaseOrders.PurchaseOrderNumber,
                   PurchaseOrders.RequisitionId,
                   PurchaseRequisitions.RequesterId,
                   PurchaseOrders.Status
            FROM dbo.PurchaseOrders AS PurchaseOrders WITH (UPDLOCK, HOLDLOCK)
            INNER JOIN dbo.PurchaseRequisitions AS PurchaseRequisitions
                ON PurchaseRequisitions.RequisitionId =
                   PurchaseOrders.RequisitionId
            WHERE PurchaseOrders.PurchaseOrderId = ?
            """,
            purchase_order_id,
        )
        row = cursor.fetchone()
        cursor.close()
        if row is None:
            return None
        return PurchaseOrderRecord(
            purchase_order_id=row[0],
            order_number=row[1],
            requisition_id=row[2],
            requester_id=row[3],
            status=PurchaseOrderStatus(row[4]),
        )

    def update_status(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
        current_status: PurchaseOrderStatus,
        new_status: PurchaseOrderStatus,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE dbo.PurchaseOrders
            SET Status = ?, UpdatedAt = SYSUTCDATETIME()
            WHERE PurchaseOrderId = ? AND Status = ?
            """,
            new_status.value,
            purchase_order_id,
            current_status.value,
        )
        was_updated = cursor.rowcount == 1
        cursor.close()
        return was_updated
