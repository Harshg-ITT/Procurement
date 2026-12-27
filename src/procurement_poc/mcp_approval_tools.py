from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies
from procurement_poc.mcp_tool_helpers import decide_requisition, resolve_actor_id
from procurement_poc.models.approval import ApprovalDecision
from procurement_poc.models.user import MANAGER_ROLE


def register_approval_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def list_pending_requisitions() -> list[dict[str, Any]]:
        """List pending requests for the configured demo manager's department."""
        manager_id = resolve_actor_id(
            dependencies,
            dependencies.settings.manager_email,
            MANAGER_ROLE,
        )
        return [
            {
                "requisition_id": item.requisition_id,
                "requester_id": item.requester_id,
                "requester_name": item.requester_name,
                "justification": item.justification,
                "submitted_at": item.submitted_at.isoformat(),
            }
            for item in dependencies.approvals.list_pending(manager_id)
        ]

    @server.tool()
    def approve_requisition(
        requisition_id: int,
        comment: str = "",
    ) -> dict[str, str]:
        """Approve a submitted requisition as the configured demo manager."""
        decide_requisition(
            dependencies,
            requisition_id,
            ApprovalDecision.APPROVED,
            comment,
        )
        return {"status": ApprovalDecision.APPROVED.value}

    @server.tool()
    def reject_requisition(
        requisition_id: int,
        comment: str = "",
    ) -> dict[str, str]:
        """Reject a submitted requisition as the configured demo manager."""
        decide_requisition(
            dependencies,
            requisition_id,
            ApprovalDecision.REJECTED,
            comment,
        )
        return {"status": ApprovalDecision.REJECTED.value}
