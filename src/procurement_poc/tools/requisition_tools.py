from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.models.requisition import RequisitionDraft, RequisitionItem
from procurement_poc.models.user import REQUESTER_ROLE
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.helpers import require_role
from procurement_poc.tools.inputs import RequisitionItemInput
from procurement_poc.tools.outputs import (
    requisition_line_output,
    requisition_summary_output,
)


def register_requisition_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def submit_requisition(
        justification: str,
        items: list[RequisitionItemInput],
    ) -> dict[str, int | str]:
        """Requester only: submit a requisition for the signed-in user."""
        requester_id = require_role(server, REQUESTER_ROLE)
        draft = RequisitionDraft(
            justification=justification,
            items=tuple(
                RequisitionItem(
                    item_name=item.item_name,
                    quantity=item.quantity,
                    estimated_unit_price=item.estimated_unit_price,
                )
                for item in items
            ),
        )
        requisition_id = dependencies.requisitions.create_requisition(
            requester_id,
            draft,
        )
        return {"requisition_id": requisition_id, "status": "Submitted"}

    @server.tool()
    def list_my_requisitions() -> list[dict[str, Any]]:
        """Requester only: list the signed-in user's requests and stages."""
        requester_id = require_role(server, REQUESTER_ROLE)
        return [
            requisition_summary_output(item)
            for item in dependencies.requisitions.list_my_requisitions(requester_id)
        ]

    @server.tool()
    def get_my_requisition(requisition_id: int) -> dict[str, Any]:
        """Requester only: track one of the signed-in user's own requests."""
        requester_id = require_role(server, REQUESTER_ROLE)
        details = dependencies.requisitions.get_my_requisition(
            requester_id,
            requisition_id,
        )
        return {
            **requisition_summary_output(details.summary),
            "items": [requisition_line_output(line) for line in details.items],
            "deliveries": [
                {
                    "item_name": item.item_name,
                    "ordered_quantity": str(item.ordered_quantity),
                    "received_quantity": str(item.received_quantity),
                }
                for item in details.order_items
            ],
        }

    @server.tool()
    def cancel_requisition(requisition_id: int) -> dict[str, str]:
        """Requester only: cancel the signed-in user's own submitted request."""
        requester_id = require_role(server, REQUESTER_ROLE)
        dependencies.requisitions.cancel_requisition(
            requester_id,
            requisition_id,
        )
        return {"status": "Cancelled"}
