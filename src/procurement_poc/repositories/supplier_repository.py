import pyodbc

from procurement_poc.models.supplier import SupplierSummary


class SupplierRepository:
    def list_active(self, connection: pyodbc.Connection) -> list[SupplierSummary]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT SupplierId, SupplierName
            FROM dbo.Suppliers
            WHERE IsActive = 1
            ORDER BY SupplierName, SupplierId
            """
        )
        suppliers = [
            SupplierSummary(supplier_id=row[0], supplier_name=row[1])
            for row in cursor.fetchall()
        ]
        cursor.close()
        return suppliers

    def is_active(
        self,
        connection: pyodbc.Connection,
        supplier_id: int,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT 1
            FROM dbo.Suppliers
            WHERE SupplierId = ? AND IsActive = 1
            """,
            supplier_id,
        )
        is_active = cursor.fetchone() is not None
        cursor.close()
        return is_active
