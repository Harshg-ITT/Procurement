from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.goods_receipt import (
    GoodsReceiptDraft,
    PurchaseOrderLineBalance,
)
from procurement_poc.models.purchase_order import (
    PurchaseOrderStatus,
)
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
from procurement_poc.repositories.user_repository import UserRepository


class GoodsReceiptService:
    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        purchase_orders: PurchaseOrderRepository,
        goods_receipts: GoodsReceiptRepository,
        audit_logs: AuditLogRepository,
        notifications: NotificationRepository,
    ) -> None:
        self._database = database
        self._users = users
        self._purchase_orders = purchase_orders
        self._goods_receipts = goods_receipts
        self._audit_logs = audit_logs
        self._notifications = notifications

    def record_receipt(
        self,
        procurement_user_id: int,
        purchase_order_id: int,
        draft: GoodsReceiptDraft,
    ) -> int:
        with self._database.transaction() as connection:
            if not self._users.is_active_procurement_officer(
                connection,
                procurement_user_id,
            ):
                raise AuthorizationError(
                    "Only an active procurement officer can record goods receipts."
                )
            order = self._purchase_orders.get_for_update(
                connection,
                purchase_order_id,
            )
            if order is None:
                raise ValidationError("The purchase order does not exist.")
            if order.status not in (
                PurchaseOrderStatus.SENT,
                PurchaseOrderStatus.PARTIALLY_RECEIVED,
            ):
                raise ValidationError(
                    "Goods can only be received for sent or partially received "
                    "purchase orders."
                )
            balances = self._goods_receipts.list_order_line_balances(
                connection,
                purchase_order_id,
            )
            new_status = self._status_after_receipt(balances, draft)
            receipt_id = self._goods_receipts.create(
                connection,
                purchase_order_id,
                procurement_user_id,
                draft,
            )
            was_updated = self._purchase_orders.update_status(
                connection,
                purchase_order_id,
                order.status,
                new_status,
            )
            if not was_updated:
                raise ValidationError(
                    "The purchase order status changed before receipt was saved."
                )
            self._audit_logs.record_action(
                connection,
                procurement_user_id,
                "GoodsReceiptRecorded",
                f"GoodsReceipt:{receipt_id}",
                f"Recorded {len(draft.items)} received line(s) for "
                f"{order.order_number}.",
            )
            self._notifications.notify_users(
                connection,
                [order.requester_id],
                self._receipt_message(order.order_number, new_status),
            )
            return receipt_id

    @staticmethod
    def _status_after_receipt(
        balances: list[PurchaseOrderLineBalance],
        draft: GoodsReceiptDraft,
    ) -> PurchaseOrderStatus:
        if not balances:
            raise ValidationError("The purchase order has no order items.")
        balances_by_id = {
            balance.purchase_order_item_id: balance for balance in balances
        }
        received_by_id = {
            item.purchase_order_item_id: item.received_quantity
            for item in draft.items
        }
        if not set(received_by_id).issubset(balances_by_id):
            raise ValidationError(
                "A receipt item does not belong to this purchase order."
            )
        is_complete = True
        for item_id, balance in balances_by_id.items():
            total_received = balance.received_quantity + received_by_id.get(
                item_id,
                0,
            )
            if total_received > balance.ordered_quantity:
                raise ValidationError(
                    "Received quantity cannot exceed the ordered quantity."
                )
            if total_received < balance.ordered_quantity:
                is_complete = False
        if is_complete:
            return PurchaseOrderStatus.COMPLETED
        return PurchaseOrderStatus.PARTIALLY_RECEIVED

    @staticmethod
    def _receipt_message(
        order_number: str,
        status: PurchaseOrderStatus,
    ) -> str:
        if status is PurchaseOrderStatus.COMPLETED:
            return f"All items for purchase order {order_number} were received."
        return f"Items for purchase order {order_number} were partially received."
