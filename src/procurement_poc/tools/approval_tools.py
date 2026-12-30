from typing import Any

from mcp.server.fastmcp import FastMCP

from procurement_poc.models.approval import ApprovalDecision, ApprovalDraft
from procurement_poc.models.user import MANAGER_ROLE
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.helpers import require_role
from procurement_poc.tools.outputs import requisition_line_output


def register_approval_tools(
    server: FastMCP,
    dependencies: ProcurementToolDependencies,
) -> None:
    @server.tool()
    def list_pending_requisitions() -> list[dict[str, Any]]:
        """Manager only: list pending requests in the manager's department."""
        manager_id = require_role(server, MANAGER_ROLE)
        return [
            {
                "requisition_id": item.requisition_id,
                "requester_id": item.requester_id,
                "requester_name": item.requester_name,
                "justification": item.justification,
                "submitted_at": item.submitted_at.isoformat(),
                "items": [requisition_line_output(line) for line in item.items],
            }
            for item in dependencies.approvals.list_pending(manager_id)
        ]

    @server.tool()
    def approve_requisition(
        requisition_id: int,
        comment: str = "",
    ) -> dict[str, str]:
        """Manager only: approve a pending request in the manager's department."""
        return _decide(requisition_id, ApprovalDecision.APPROVED, comment)

    @server.tool()
    def reject_requisition(
        requisition_id: int,
        comment: str = "",
    ) -> dict[str, str]:
        """Manager only: reject a pending request in the manager's department."""
        return _decide(requisition_id, ApprovalDecision.REJECTED, comment)

    def _decide(
        requisition_id: int,
        decision: ApprovalDecision,
        comment: str,
    ) -> dict[str, str]:
        dependencies.approvals.decide(
            require_role(server, MANAGER_ROLE),
            requisition_id,
            ApprovalDraft(decision, comment or None),
        )
        return {"status": decision.value}
