from contextlib import contextmanager
from decimal import Decimal
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import (
    MAX_DECIMAL_18_2,
    MAX_DECIMAL_18_3,
)
from procurement_poc.models.purchase_order import (
    PurchaseOrderDraft,
    PurchaseOrderItemPrice,
    PurchaseOrderRecord,
    PurchaseOrderStatus,
    PurchaseOrderSummary,
    RequisitionOrderLine,
)
from procurement_poc.models.requisition import (
    RequisitionRecord,
    RequisitionStatus,
)
from procurement_poc.services.purchase_order_service import PurchaseOrderService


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

    @contextmanager
    def connect(self):
        yield self.connection


def make_service():
    database = FakeDatabase()
    users = Mock()
    users.is_active_procurement_officer.return_value = True
    requisitions = Mock()
    requisitions.get_for_update.return_value = RequisitionRecord(
        41,
        requester_id=3,
        department_id=1,
        status=RequisitionStatus.APPROVED,
    )
    suppliers = Mock()
    suppliers.is_active.return_value = True
    purchase_orders = Mock()
    purchase_orders.exists_for_requisition.return_value = False
    purchase_orders.list_requisition_items.return_value = [
        RequisitionOrderLine(
            requisition_item_id=101,
            item_name="Laptop",
            quantity=Decimal("2"),
            estimated_unit_price=Decimal("1200.00"),
        ),
    ]
    purchase_orders.create.return_value = PurchaseOrderSummary(
        purchase_order_id=71,
        order_number="PO-000041",
        requisition_id=41,
        supplier_id=5,
        status=PurchaseOrderStatus.CREATED,
    )
    goods_receipts = Mock()
    audit_logs = Mock()
    notifications = Mock()
    service = PurchaseOrderService(
        database,
        users,
        requisitions,
        suppliers,
        purchase_orders,
        goods_receipts,
        audit_logs,
        notifications,
    )
    return (
        service,
        database,
        purchase_orders,
        goods_receipts,
        audit_logs,
        notifications,
    )


def test_create_order_copies_requisition_lines_with_final_prices() -> None:
    service, database, orders, _, audit_logs, notifications = make_service()
    draft = PurchaseOrderDraft(
        supplier_id=5,
        item_prices=(PurchaseOrderItemPrice(101, Decimal("1150.00")),),
    )

    order_number = service.create_purchase_order(6, 41, draft)

    assert order_number.order_number == "PO-000041"
    assert order_number.purchase_order_id == 71
    assert database.was_committed
    orders.create.assert_called_once_with(
        database.connection,
        "PO-000041",
        41,
        5,
        6,
        orders.list_requisition_items.return_value,
        {101: Decimal("1150.00")},
    )
    audit_logs.record_action.assert_called_once()
    notifications.notify_users.assert_called_once_with(
        database.connection,
        [3],
        "Purchase order PO-000041 has been created.",
    )


def test_create_order_requires_a_price_for_every_requisition_item() -> None:
    service, database, orders, _, _, _ = make_service()

    with pytest.raises(ValidationError, match="every requisition item"):
        service.create_purchase_order(
            6,
            41,
            PurchaseOrderDraft(
                supplier_id=5,
                item_prices=(PurchaseOrderItemPrice(999, Decimal("10.00")),),
            ),
        )

    assert database.was_rolled_back
    orders.create.assert_not_called()


def test_create_order_requires_an_approved_requisition() -> None:
    service, _, orders, _, _, _ = make_service()
    service._requisitions.get_for_update.return_value = RequisitionRecord(
        41,
        requester_id=3,
        department_id=1,
        status=RequisitionStatus.SUBMITTED,
    )

    with pytest.raises(ValidationError, match="approved requisition"):
        service.create_purchase_order(
            6,
            41,
            PurchaseOrderDraft(
                supplier_id=5,
                item_prices=(PurchaseOrderItemPrice(101, Decimal("10.00")),),
            ),
        )

    orders.create.assert_not_called()


def test_mark_sent_transitions_created_order_and_notifies_requester() -> None:
    service, database, orders, _, audit_logs, notifications = make_service()
    orders.get_for_update.return_value = PurchaseOrderRecord(
        71,
        "PO-000041",
        requisition_id=41,
        requester_id=3,
        status=PurchaseOrderStatus.CREATED,
    )
    orders.update_status.return_value = True

    service.mark_sent(6, 71)

    assert database.was_committed
    orders.update_status.assert_called_once_with(
        database.connection,
        71,
        PurchaseOrderStatus.CREATED,
        PurchaseOrderStatus.SENT,
    )
    audit_logs.record_action.assert_called_once()
    notifications.notify_users.assert_called_once()


def test_cancel_order_is_blocked_after_receipt_exists() -> None:
    service, database, orders, receipts, audit_logs, notifications = make_service()
    orders.get_for_update.return_value = PurchaseOrderRecord(
        71,
        "PO-000041",
        requisition_id=41,
        requester_id=3,
        status=PurchaseOrderStatus.SENT,
    )
    receipts.has_receipts.return_value = True

    with pytest.raises(ValidationError, match="goods receipt"):
        service.cancel(6, 71)

    assert database.was_rolled_back
    orders.update_status.assert_not_called()
    audit_logs.record_action.assert_not_called()
    notifications.notify_users.assert_not_called()


def test_purchase_order_unit_price_accepts_column_maximum() -> None:
    price = PurchaseOrderItemPrice(101, MAX_DECIMAL_18_2)

    assert price.unit_price == MAX_DECIMAL_18_2


def test_purchase_order_unit_price_rejects_value_above_column_maximum() -> None:
    with pytest.raises(ValidationError, match="DECIMAL\\(18,2\\) limit"):
        PurchaseOrderItemPrice(101, Decimal("10000000000000000.00"))


def test_purchase_order_rejects_line_total_above_decimal_column_limit() -> None:
    service, database, orders, _, _, _ = make_service()
    orders.list_requisition_items.return_value = [
        RequisitionOrderLine(
            requisition_item_id=101,
            item_name="Laptop",
            quantity=MAX_DECIMAL_18_3,
            estimated_unit_price=Decimal("1"),
        ),
    ]

    with pytest.raises(ValidationError, match="line total"):
        service.create_purchase_order(
            6,
            41,
            PurchaseOrderDraft(
                supplier_id=5,
                item_prices=(PurchaseOrderItemPrice(101, Decimal("11")),),
            ),
        )

    assert database.was_rolled_back
    orders.create.assert_not_called()
