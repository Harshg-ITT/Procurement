from contextlib import contextmanager
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import AuthorizationError, ValidationError
from procurement_poc.models.purchase_order import (
    PurchaseOrderListEntry,
    PurchaseOrderStatus,
)
from procurement_poc.services.purchase_order_query_service import (
    PurchaseOrderQueryService,
)


class FakeDatabase:
    def __init__(self) -> None:
        self.connection = object()

    @contextmanager
    def connect(self):
        yield self.connection


def test_procurement_officer_can_list_approved_requisitions() -> None:
    database = FakeDatabase()
    users = Mock()
    users.is_active_procurement_officer.return_value = True
    purchase_orders = Mock()
    purchase_orders.list_approved_requisitions.return_value = []
    service = PurchaseOrderQueryService(
        database,
        users,
        Mock(),
        purchase_orders,
    )

    approved = service.list_approved_requisitions(6)

    assert approved == []
    purchase_orders.list_approved_requisitions.assert_called_once_with(
        database.connection,
    )


def test_only_a_procurement_officer_can_list_orders() -> None:
    users = Mock()
    users.is_active_procurement_officer.return_value = False
    purchase_orders = Mock()
    service = PurchaseOrderQueryService(
        FakeDatabase(),
        users,
        Mock(),
        purchase_orders,
    )

    with pytest.raises(AuthorizationError, match="procurement officer"):
        service.list_orders(3)

    purchase_orders.list_all.assert_not_called()


def test_unknown_order_id_error_shows_the_ids_of_recent_orders() -> None:
    purchase_orders = Mock()
    purchase_orders.get_details.return_value = None
    purchase_orders.list_all.return_value = [
        PurchaseOrderListEntry(
            2, "PO-000005", 5, "TechSource", PurchaseOrderStatus.SENT
        )
    ]
    service = PurchaseOrderQueryService(
        FakeDatabase(),
        Mock(),
        Mock(),
        purchase_orders,
    )

    with pytest.raises(
        ValidationError,
        match="PO-000005 has purchase_order_id 2",
    ):
        service.get_order_details(4, 5)
