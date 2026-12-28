from datetime import date

from mcp.server.fastmcp import FastMCP

from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies
from procurement_poc.mcp_tool_helpers import resolve_actor_id
from procurement_poc.mcp_tool_inputs import GoodsReceiptItemInput
from procurement_poc.models.goods_receipt import (
    GoodsReceiptDraft,
    GoodsReceiptItem,
)
from procurement_poc.models.user import PROCUREMENT_OFFICER_ROLE


def register_goods_receipt_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def record_goods_receipt(
        purchase_order_id: int,
        received_date: date,
        items: list[GoodsReceiptItemInput],
    ) -> dict[str, int | str]:
        """Record a full or partial delivery against a sent purchase order."""
        officer_id = resolve_actor_id(
            dependencies,
            dependencies.settings.procurement_officer_email,
            PROCUREMENT_OFFICER_ROLE,
        )
        draft = GoodsReceiptDraft(
            received_date=received_date,
            items=tuple(
                GoodsReceiptItem(
                    purchase_order_item_id=item.purchase_order_item_id,
                    received_quantity=item.received_quantity,
                )
                for item in items
            ),
        )
        receipt_id = dependencies.goods_receipts.record_receipt(
            officer_id,
            purchase_order_id,
            draft,
        )
        return {
            "goods_receipt_id": receipt_id,
            "purchase_order_id": purchase_order_id,
            "status": "Recorded",
        }
