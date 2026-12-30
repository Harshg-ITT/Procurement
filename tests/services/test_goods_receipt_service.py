from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import MAX_DECIMAL_18_3
from procurement_poc.models.goods_receipt import (
    GoodsReceiptDraft,
    GoodsReceiptItem,
    PurchaseOrderLineBalance,
)
from procurement_poc.models.purchase_order import (
    PurchaseOrderRecord,
    PurchaseOrderStatus,
)
from procurement_poc.services.goods_receipt_service import GoodsReceiptService


class FakeDatabase:
    def __init__(self) -> None:
        self.connection = object()
        self.was_committed = False
        self.was_rolled_back = False

    @contextmanager
    def transaction(self):
        try:
            yield self.connection
            self.was_committed = True
        except Exception:
            self.was_rolled_back = True
            raise


def make_service(
    ordered: Decimal = Decimal("5"),
    received: Decimal = Decimal("0"),
):
    database = FakeDatabase()
    users = Mock()
    users.is_active_procurement_officer.return_value = True
    purchase_orders = Mock()
    purchase_orders.get_for_update.return_value = PurchaseOrderRecord(
        71,
        "PO-000041",
        requisition_id=41,
        requester_id=3,
        status=PurchaseOrderStatus.SENT,
    )
    purchase_orders.update_status.return_value = True
    goods_receipts = Mock()
    goods_receipts.list_order_line_balances.return_value = [
        PurchaseOrderLineBalance(
            purchase_order_item_id=1001,
            ordered_quantity=ordered,
            received_quantity=received,
        ),
    ]
    goods_receipts.create.return_value = 81
    audit_logs = Mock()
    notifications = Mock()
    service = GoodsReceiptService(
        database,
        users,
        purchase_orders,
        goods_receipts,
        audit_logs,
        notifications,
    )
    return service, database, purchase_orders, goods_receipts, notifications


def test_partial_receipt_updates_order_status() -> None:
    service, database, orders, receipts, notifications = make_service()
    draft = GoodsReceiptDraft(
        date(2026, 12, 22),
        (GoodsReceiptItem(1001, Decimal("2")),),
    )

    receipt_id = service.record_receipt(6, 71, draft)

    assert receipt_id == 81
    assert database.was_committed
    orders.update_status.assert_called_once_with(
        database.connection,
        71,
        PurchaseOrderStatus.SENT,
        PurchaseOrderStatus.PARTIALLY_RECEIVED,
    )
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [3],
        "Items for purchase order PO-000041 were partially received.",
    )
    receipts.create.assert_called_once_with(database.connection, 71, 6, draft)


def test_final_receipt_completes_order() -> None:
    service, database, orders, _, notifications = make_service(
        ordered=Decimal("5"),
        received=Decimal("3"),
    )
    orders.get_for_update.return_value = PurchaseOrderRecord(
        71,
        "PO-000041",
        requisition_id=41,
        requester_id=3,
        status=PurchaseOrderStatus.PARTIALLY_RECEIVED,
    )

    service.record_receipt(
        6,
        71,
        GoodsReceiptDraft(
            date(2026, 12, 22),
            (GoodsReceiptItem(1001, Decimal("2")),),
        ),
    )

    orders.update_status.assert_called_once_with(
        database.connection,
        71,
        PurchaseOrderStatus.PARTIALLY_RECEIVED,
        PurchaseOrderStatus.COMPLETED,
    )
    assert "All items" in notifications.notify_users.call_args.args[2]


def test_receipt_cannot_exceed_remaining_order_quantity() -> None:
    service, database, orders, receipts, notifications = make_service(
        ordered=Decimal("5"),
        received=Decimal("4"),
    )

    with pytest.raises(ValidationError, match="cannot exceed"):
        service.record_receipt(
            6,
            71,
            GoodsReceiptDraft(
                date(2026, 12, 22),
                (GoodsReceiptItem(1001, Decimal("2")),),
            ),
        )

    assert database.was_rolled_back
    receipts.create.assert_not_called()
    orders.update_status.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_receipt_rejects_order_item_from_another_order() -> None:
    service, _, _, receipts, _ = make_service()

    with pytest.raises(ValidationError, match="does not belong"):
        service.record_receipt(
            6,
            71,
            GoodsReceiptDraft(
                date(2026, 12, 22),
                (GoodsReceiptItem(9999, Decimal("1")),),
            ),
        )

    receipts.create.assert_not_called()


def test_goods_receipt_quantity_accepts_column_maximum() -> None:
    item = GoodsReceiptItem(1001, MAX_DECIMAL_18_3)

    assert item.received_quantity == MAX_DECIMAL_18_3


def test_goods_receipt_quantity_rejects_value_above_column_maximum() -> None:
    with pytest.raises(ValidationError, match="DECIMAL\\(18,3\\) limit"):
        GoodsReceiptItem(1001, Decimal("999999999999999.9991"))
