import pyodbc

from procurement_poc.models.goods_receipt import (
    GoodsReceiptDraft,
    PurchaseOrderLineBalance,
)


class GoodsReceiptRepository:
    def list_order_line_balances(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> list[PurchaseOrderLineBalance]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT PurchaseOrderItems.PurchaseOrderItemId,
                   PurchaseOrderItems.OrderedQuantity,
                   COALESCE(SUM(GoodsReceiptItems.ReceivedQuantity), 0)
            FROM dbo.PurchaseOrderItems AS PurchaseOrderItems
            LEFT JOIN dbo.GoodsReceiptItems AS GoodsReceiptItems
                ON GoodsReceiptItems.PurchaseOrderItemId =
                   PurchaseOrderItems.PurchaseOrderItemId
            WHERE PurchaseOrderItems.PurchaseOrderId = ?
            GROUP BY PurchaseOrderItems.PurchaseOrderItemId,
                     PurchaseOrderItems.OrderedQuantity
            ORDER BY PurchaseOrderItems.PurchaseOrderItemId
            """,
            purchase_order_id,
        )
        balances = [
            PurchaseOrderLineBalance(
                purchase_order_item_id=row[0],
                ordered_quantity=row[1],
                received_quantity=row[2],
            )
            for row in cursor.fetchall()
        ]
        cursor.close()
        return balances

    def has_receipts(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT 1 FROM dbo.GoodsReceipts WHERE PurchaseOrderId = ?",
            purchase_order_id,
        )
        has_receipts = cursor.fetchone() is not None
        cursor.close()
        return has_receipts

    def create(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
        recorded_by: int,
        draft: GoodsReceiptDraft,
    ) -> int:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO dbo.GoodsReceipts
                (PurchaseOrderId, ReceivedDate, RecordedBy)
            OUTPUT INSERTED.GoodsReceiptId
            VALUES (?, ?, ?)
            """,
            purchase_order_id,
            draft.received_date,
            recorded_by,
        )
        row = cursor.fetchone()
        if row is None:
            cursor.close()
            raise pyodbc.DataError("SQL Server returned no goods receipt identifier.")
        goods_receipt_id = row[0]
        cursor.executemany(
            """
            INSERT INTO dbo.GoodsReceiptItems
                (GoodsReceiptId, PurchaseOrderItemId, ReceivedQuantity)
            VALUES (?, ?, ?)
            """,
            [
                (
                    goods_receipt_id,
                    item.purchase_order_item_id,
                    item.received_quantity,
                )
                for item in draft.items
            ],
        )
        cursor.close()
        return goods_receipt_id
