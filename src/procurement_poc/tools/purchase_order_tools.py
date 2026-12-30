from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.models.purchase_order import (
    PurchaseOrderDraft,
    PurchaseOrderItemPrice,
)
from procurement_poc.models.user import PROCUREMENT_OFFICER_ROLE
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.helpers import require_role
from procurement_poc.tools.inputs import PurchaseOrderPriceInput
from procurement_poc.tools.outputs import requisition_line_output


def register_purchase_order_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def list_approved_requisitions() -> list[dict[str, Any]]:
        """Procurement Officer only: list approved requests without an order."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        return [
            {
                "requisition_id": item.requisition_id,
                "requester_name": item.requester_name,
                "justification": item.justification,
                "approved_at": item.approved_at.isoformat(),
                "items": [requisition_line_output(line) for line in item.items],
            }
            for item in dependencies.purchase_order_queries.list_approved_requisitions(
                officer_id
            )
        ]

    @server.tool()
    def list_active_suppliers() -> list[dict[str, int | str]]:
        """Procurement Officer only: list active suppliers."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        return [
            {
                "supplier_id": supplier.supplier_id,
                "supplier_name": supplier.supplier_name,
            }
            for supplier in dependencies.purchase_order_queries.list_active_suppliers(
                officer_id
            )
        ]

    @server.tool()
    def create_purchase_order(
        requisition_id: int,
        supplier_id: int,
        item_prices: list[PurchaseOrderPriceInput],
    ) -> dict[str, int | str]:
        """Procurement Officer only: order every line of an approved request."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        draft = PurchaseOrderDraft(
            supplier_id=supplier_id,
            item_prices=tuple(
                PurchaseOrderItemPrice(
                    requisition_item_id=item.requisition_item_id,
                    unit_price=item.unit_price,
                )
                for item in item_prices
            ),
        )
        order = dependencies.purchase_orders.create_purchase_order(
            officer_id,
            requisition_id,
            draft,
        )
        return {
            "purchase_order_id": order.purchase_order_id,
            "purchase_order_number": order.order_number,
            "status": order.status.value,
        }

    @server.tool()
    def list_purchase_orders() -> list[dict[str, int | str]]:
        """Procurement Officer only: list orders, newest first.

        Use this to find the purchase_order_id for a number like PO-000005.
        """
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        return [
            {
                "purchase_order_id": order.purchase_order_id,
                "purchase_order_number": order.order_number,
                "requisition_id": order.requisition_id,
                "supplier_name": order.supplier_name,
                "status": order.status.value,
            }
            for order in dependencies.purchase_order_queries.list_orders(officer_id)
        ]

    @server.tool()
    def get_purchase_order(purchase_order_id: int) -> dict[str, Any]:
        """Procurement Officer only: get an order and its received quantities."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        order = dependencies.purchase_order_queries.get_order_details(
            officer_id,
            purchase_order_id,
        )
        return {
            "purchase_order_id": order.purchase_order_id,
            "purchase_order_number": order.order_number,
            "requisition_id": order.requisition_id,
            "supplier_id": order.supplier_id,
            "status": order.status.value,
            "items": [
                {
                    "purchase_order_item_id": item.purchase_order_item_id,
                    "item_name": item.item_name,
                    "ordered_quantity": str(item.ordered_quantity),
                    "unit_price": str(item.unit_price),
                    "received_quantity": str(item.received_quantity),
                }
                for item in order.items
            ],
        }

    @server.tool()
    def mark_purchase_order_sent(purchase_order_id: int) -> dict[str, str]:
        """Procurement Officer only: mark a created order as sent."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        dependencies.purchase_orders.mark_sent(officer_id, purchase_order_id)
        return {"status": "Sent"}

    @server.tool()
    def cancel_purchase_order(purchase_order_id: int) -> dict[str, str]:
        """Procurement Officer only: cancel an order before goods arrive."""
        officer_id = require_role(server, PROCUREMENT_OFFICER_ROLE)
        dependencies.purchase_orders.cancel(officer_id, purchase_order_id)
        return {"status": "Cancelled"}
