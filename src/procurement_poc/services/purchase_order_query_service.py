from dataclasses import replace

import pyodbc

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.purchase_order import (
    PurchaseOrderDetails,
    PurchaseOrderListEntry,
    RequisitionForProcurement,
)
from procurement_poc.models.supplier import SupplierSummary
from procurement_poc.repositories.purchase_order_repository import (
    PurchaseOrderRepository,
)
from procurement_poc.repositories.supplier_repository import SupplierRepository
from procurement_poc.repositories.user_repository import UserRepository

MAX_SUGGESTED_ORDERS = 20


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
            approved = self._purchase_orders.list_approved_requisitions(connection)
            return [
                replace(
                    requisition,
                    items=tuple(
                        self._purchase_orders.list_requisition_items(
                            connection,
                            requisition.requisition_id,
                        )
                    ),
                )
                for requisition in approved
            ]

    def list_active_suppliers(
        self,
        procurement_user_id: int,
    ) -> list[SupplierSummary]:
        with self._database.connect() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            return self._suppliers.list_active(connection)

    def list_orders(
        self,
        procurement_user_id: int,
    ) -> list[PurchaseOrderListEntry]:
        with self._database.connect() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            return self._purchase_orders.list_all(connection)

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
                recent_orders = self._purchase_orders.list_all(connection)
                raise ValidationError(
                    self._unknown_order_message(
                        purchase_order_id,
                        recent_orders[:MAX_SUGGESTED_ORDERS],
                    )
                )
            return details

    @staticmethod
    def _unknown_order_message(
        purchase_order_id: int,
        recent_orders: list[PurchaseOrderListEntry],
    ) -> str:
        """Help callers who took the ID from the order number."""
        message = f"No purchase order has purchase_order_id {purchase_order_id}."
        if not recent_orders:
            return message
        known_orders = "; ".join(
            f"{order.order_number} has purchase_order_id "
            f"{order.purchase_order_id} ({order.status.value})"
            for order in recent_orders
        )
        return (
            f"{message} The ID differs from the digits in the order number. "
            f"Recent orders: {known_orders}."
        )

    def _require_procurement_officer(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> None:
        if not self._users.is_active_procurement_officer(connection, user_id):
            raise AuthorizationError(
                "Only an active procurement officer can view purchase data."
            )
