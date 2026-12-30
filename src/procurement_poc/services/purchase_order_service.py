from decimal import Decimal, localcontext

import pyodbc

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.decimal_limits import MAX_DECIMAL_18_2
from procurement_poc.models.purchase_order import (
    PurchaseOrderDraft,
    PurchaseOrderRecord,
    PurchaseOrderStatus,
    PurchaseOrderSummary,
    RequisitionOrderLine,
)
from procurement_poc.models.requisition import RequisitionStatus
from procurement_poc.repositories.audit_log_repository import AuditLogRepository
from procurement_poc.repositories.goods_receipt_repository import (
    GoodsReceiptRepository,
)
from procurement_poc.repositories.notification_repository import (
    NotificationRepository,
)
from procurement_poc.repositories.purchase_order_repository import (
    PurchaseOrderRepository,
)
from procurement_poc.repositories.requisition_repository import (
    RequisitionRepository,
)
from procurement_poc.repositories.supplier_repository import SupplierRepository
from procurement_poc.repositories.user_repository import UserRepository


class PurchaseOrderService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        requisitions: RequisitionRepository,
        suppliers: SupplierRepository,
        purchase_orders: PurchaseOrderRepository,
        goods_receipts: GoodsReceiptRepository,
        audit_logs: AuditLogRepository,
        notifications: NotificationRepository,
    ) -> None:
        self._database = database
        self._users = users
        self._requisitions = requisitions
        self._suppliers = suppliers
        self._purchase_orders = purchase_orders
        self._goods_receipts = goods_receipts
        self._audit_logs = audit_logs
        self._notifications = notifications

    def create_purchase_order(
        self,
        procurement_user_id: int,
        requisition_id: int,
        draft: PurchaseOrderDraft,
    ) -> PurchaseOrderSummary:
        with self._database.transaction() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            requisition = self._requisitions.get_for_update(
                connection,
                requisition_id,
            )
            if requisition is None:
                raise ValidationError("The requisition does not exist.")
            if requisition.status is not RequisitionStatus.APPROVED:
                raise ValidationError(
                    "A purchase order can only be created for an approved requisition."
                )
            self._require_active_supplier(connection, draft.supplier_id)
            if self._purchase_orders.exists_for_requisition(
                connection,
                requisition_id,
            ):
                raise ValidationError(
                    "A purchase order already exists for this requisition."
                )
            lines = self._purchase_orders.list_requisition_items(
                connection,
                requisition_id,
            )
            item_prices = self._prices_for_all_lines(lines, draft)
            order_number = f"PO-{requisition_id:06d}"
            order = self._purchase_orders.create(
                connection,
                order_number,
                requisition_id,
                draft.supplier_id,
                procurement_user_id,
                lines,
                item_prices,
            )
            self._audit_logs.record_action(
                connection,
                procurement_user_id,
                "PurchaseOrderCreated",
                f"PurchaseOrder:{order.purchase_order_id}",
                f"Created {order.order_number} for requisition {requisition_id}.",
            )
            self._notifications.notify_users(
                connection,
                [requisition.requester_id],
                f"Purchase order {order.order_number} has been created.",
            )
            return order

    def mark_sent(
        self,
        procurement_user_id: int,
        purchase_order_id: int,
    ) -> None:
        with self._database.transaction() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            order = self._get_order(connection, purchase_order_id)
            self._require_status(order.status, PurchaseOrderStatus.CREATED)
            self._update_status(
                connection,
                purchase_order_id,
                order.status,
                PurchaseOrderStatus.SENT,
            )
            self._record_status_change(
                connection,
                procurement_user_id,
                order.order_number,
                "PurchaseOrderSent",
                "Marked as sent to the supplier.",
            )
            self._notifications.notify_users(
                connection,
                [order.requester_id],
                f"Purchase order {order.order_number} was sent to the supplier.",
            )

    def cancel(
        self,
        procurement_user_id: int,
        purchase_order_id: int,
    ) -> None:
        with self._database.transaction() as connection:
            self._require_procurement_officer(connection, procurement_user_id)
            order = self._get_order(connection, purchase_order_id)
            if order.status not in (
                PurchaseOrderStatus.CREATED,
                PurchaseOrderStatus.SENT,
            ):
                raise ValidationError(
                    "Only created or sent purchase orders can be cancelled."
                )
            if self._goods_receipts.has_receipts(
                connection,
                purchase_order_id,
            ):
                raise ValidationError(
                    "A purchase order with a goods receipt cannot be cancelled."
                )
            self._update_status(
                connection,
                purchase_order_id,
                order.status,
                PurchaseOrderStatus.CANCELLED,
            )
            self._record_status_change(
                connection,
                procurement_user_id,
                order.order_number,
                "PurchaseOrderCancelled",
                "Cancelled before goods were received.",
            )
            self._notifications.notify_users(
                connection,
                [order.requester_id],
                f"Purchase order {order.order_number} was cancelled.",
            )

    def _require_procurement_officer(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> None:
        if not self._users.is_active_procurement_officer(connection, user_id):
            raise AuthorizationError(
                "Only an active procurement officer can manage purchase orders."
            )

    def _require_active_supplier(
        self,
        connection: pyodbc.Connection,
        supplier_id: int,
    ) -> None:
        if not self._suppliers.is_active(connection, supplier_id):
            raise ValidationError("The selected supplier is not active.")

    def _get_order(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
    ) -> PurchaseOrderRecord:
        order = self._purchase_orders.get_for_update(
            connection,
            purchase_order_id,
        )
        if order is None:
            raise ValidationError("The purchase order does not exist.")
        return order

    @staticmethod
    def _prices_for_all_lines(
        lines: list[RequisitionOrderLine],
        draft: PurchaseOrderDraft,
    ) -> dict[int, Decimal]:
        line_ids = {line.requisition_item_id for line in lines}
        prices = {
            item.requisition_item_id: item.unit_price
            for item in draft.item_prices
        }
        if not lines or line_ids != set(prices):
            raise ValidationError(
                "Final prices must be supplied for every requisition item and "
                "no other items."
            )
        with localcontext() as context:
            context.prec = 40
            for line in lines:
                if (
                    line.quantity * prices[line.requisition_item_id]
                    > MAX_DECIMAL_18_2
                ):
                    raise ValidationError(
                        "A purchase order line total cannot exceed the "
                        "SQL Server DECIMAL(18,2) limit."
                    )
        return prices

    def _update_status(
        self,
        connection: pyodbc.Connection,
        purchase_order_id: int,
        current_status: PurchaseOrderStatus,
        new_status: PurchaseOrderStatus,
    ) -> None:
        was_updated = self._purchase_orders.update_status(
            connection,
            purchase_order_id,
            current_status,
            new_status,
        )
        if not was_updated:
            raise ValidationError(
                "The purchase order status changed before the update was saved."
            )

    @staticmethod
    def _require_status(
        actual: PurchaseOrderStatus,
        expected: PurchaseOrderStatus,
    ) -> None:
        if actual is not expected:
            raise ValidationError(
                f"Purchase orders must be {expected.value.lower()} before this action."
            )

    def _record_status_change(
        self,
        connection: pyodbc.Connection,
        user_id: int,
        order_number: str,
        action_name: str,
        details: str,
    ) -> None:
        self._audit_logs.record_action(
            connection,
            user_id,
            action_name,
            f"PurchaseOrder:{order_number}",
            details,
        )
