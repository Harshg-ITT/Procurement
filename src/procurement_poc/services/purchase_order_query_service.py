import pyodbc

from procurement_poc.database import DatabaseConnection
from procurement_poc.exceptions import AuthorizationError, ValidationError
from procurement_poc.models.purchase_order import (
    PurchaseOrderDetails,
    RequisitionForProcurement,
)
from procurement_poc.models.supplier import SupplierSummary
from procurement_poc.repositories.purchase_order_repository import (
    PurchaseOrderRepository,
)
from procurement_poc.repositories.supplier_repository import SupplierRepository
from procurement_poc.repositories.user_repository import UserRepository


class PurchaseOrderQueryService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        suppliers: SupplierRepository,
        purchase_orders: PurchaseOrderRepository,
    ) -> None:
        self._database = database
        self._users = users
        self._suppliers = suppliers
        self._purchase_orders = purchase_orders

    def list_approved_requisitions(
        self,
        procurement_user_id: int,
    ) -> list[RequisitionForProcurement]:
        with self._database.connect() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            return self._purchase_orders.list_approved_requisitions(connection)

    def list_active_suppliers(
        self,
        procurement_user_id: int,
    ) -> list[SupplierSummary]:
        with self._database.connect() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            return self._suppliers.list_active(connection)

    def get_order_details(
        self,
        procurement_user_id: int,
        purchase_order_id: int,
    ) -> PurchaseOrderDetails:
        with self._database.connect() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            details = self._purchase_orders.get_details(
                connection,
                purchase_order_id,
            )
            if details is None:
                raise ValidationError("The purchase order does not exist.")
            return details

    def _require_procurement_officer(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> None:
        if not self._users.is_active_procurement_officer(connection, user_id):
            raise AuthorizationError(
                "Only an active procurement officer can view purchase data."
            )
