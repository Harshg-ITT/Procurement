from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies
from procurement_poc.mcp_tool_helpers import resolve_actor_id
from procurement_poc.mcp_tool_inputs import RequisitionItemInput
from procurement_poc.models.requisition import RequisitionDraft, RequisitionItem
from procurement_poc.models.user import REQUESTER_ROLE


def register_requisition_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def submit_requisition(
        justification: str,
        items: list[RequisitionItemInput],
    ) -> dict[str, int | str]:
        """Submit a requisition for the configured demo requester."""
        requester_id = resolve_actor_id(
            dependencies,
            dependencies.settings.requester_email,
            REQUESTER_ROLE,
        )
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
        """List requisitions for the configured demo requester."""
        requester_id = resolve_actor_id(
            dependencies,
            dependencies.settings.requester_email,
            REQUESTER_ROLE,
        )
        return [
            {
                "requisition_id": item.requisition_id,
                "status": item.status.value,
                "justification": item.justification,
                "submitted_at": item.submitted_at.isoformat(),
            }
            for item in dependencies.requisitions.list_my_requisitions(requester_id)
        ]

    @server.tool()
    def cancel_requisition(requisition_id: int) -> dict[str, str]:
        """Cancel a submitted requisition owned by the demo requester."""
        requester_id = resolve_actor_id(
            dependencies,
            dependencies.settings.requester_email,
            REQUESTER_ROLE,
        )
        dependencies.requisitions.cancel_requisition(
            requester_id,
            requisition_id,
        )
        return {"status": "Cancelled"}
