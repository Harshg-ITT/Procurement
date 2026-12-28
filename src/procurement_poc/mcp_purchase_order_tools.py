from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies
from procurement_poc.mcp_tool_helpers import resolve_actor_id
from procurement_poc.mcp_tool_inputs import PurchaseOrderPriceInput
from procurement_poc.models.purchase_order import (
    PurchaseOrderDraft,
    PurchaseOrderItemPrice,
)
from procurement_poc.models.user import PROCUREMENT_OFFICER_ROLE


def register_purchase_order_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def list_approved_requisitions() -> list[dict[str, Any]]:
        """List approved requests that do not yet have a purchase order."""
        officer_id = _procurement_officer_id(dependencies)
        return [
            {
                "requisition_id": item.requisition_id,
                "requester_name": item.requester_name,
                "justification": item.justification,
                "approved_at": item.approved_at.isoformat(),
            }
            for item in dependencies.purchase_order_queries.list_approved_requisitions(
                officer_id
            )
        ]

    @server.tool()
    def list_active_suppliers() -> list[dict[str, int | str]]:
        """List active suppliers available to the procurement officer."""
        officer_id = _procurement_officer_id(dependencies)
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
        """Create one purchase order from every line in an approved requisition."""
        officer_id = _procurement_officer_id(dependencies)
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
    def get_purchase_order(purchase_order_id: int) -> dict[str, Any]:
        """Get a purchase order and its received quantities."""
        officer_id = _procurement_officer_id(dependencies)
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
        """Mark a created purchase order as sent to its supplier."""
        officer_id = _procurement_officer_id(dependencies)
        dependencies.purchase_orders.mark_sent(officer_id, purchase_order_id)
        return {"status": "Sent"}

    @server.tool()
    def cancel_purchase_order(purchase_order_id: int) -> dict[str, str]:
        """Cancel an order before goods have been received."""
        officer_id = _procurement_officer_id(dependencies)
        dependencies.purchase_orders.cancel(officer_id, purchase_order_id)
        return {"status": "Cancelled"}


def _procurement_officer_id(
    dependencies: ProcurementToolDependencies,
) -> int:
    return resolve_actor_id(
        dependencies,
        dependencies.settings.procurement_officer_email,
        PROCUREMENT_OFFICER_ROLE,
    )
