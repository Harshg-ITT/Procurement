from typing import Any

from procurement_poc.models.purchase_order import RequisitionOrderLine
from procurement_poc.models.requisition import RequisitionSummary


def requisition_line_output(line: RequisitionOrderLine) -> dict[str, Any]:
    return {
        "requisition_item_id": line.requisition_item_id,
        "item_name": line.item_name,
        "quantity": str(line.quantity),
        "estimated_unit_price": str(line.estimated_unit_price),
    }


def requisition_summary_output(summary: RequisitionSummary) -> dict[str, Any]:
    order_status = summary.purchase_order_status
    return {
        "requisition_id": summary.requisition_id,
        "stage": summary.stage,
        "approval_status": summary.status.value,
        "justification": summary.justification,
        "submitted_at": summary.submitted_at.isoformat(),
        "decision_comment": summary.decision_comment,
        "purchase_order_number": summary.purchase_order_number,
        "purchase_order_status": order_status and order_status.value,
    }
