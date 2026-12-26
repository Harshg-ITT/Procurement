from contextlib import contextmanager
from unittest.mock import Mock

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
