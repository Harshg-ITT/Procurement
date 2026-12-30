from html import escape

from mcp.server.fastmcp import FastMCP
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import HTMLResponse, Response

from procurement_poc.auth.api_key_middleware import APPROVAL_PATH_PREFIX
from procurement_poc.auth.approval_links import ApprovalLinkSigner
from procurement_poc.core.exceptions import (
    AuthorizationError,
    DatabaseError,
    ValidationError,
)
from procurement_poc.models.approval import (
    MAX_APPROVAL_COMMENT_LENGTH,
    ApprovalDecision,
    ApprovalDraft,
)
from procurement_poc.models.requisition import RequisitionReview, RequisitionStatus
from procurement_poc.services.requisition_approval_service import (
    RequisitionApprovalService,
)

RESPONSE_HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
}


def register_approval_pages(
    server: FastMCP,
    approvals: RequisitionApprovalService,
    signer: ApprovalLinkSigner,
) -> None:
    """Serve the page opened from a manager's approval email."""

    @server.custom_route(
        APPROVAL_PATH_PREFIX + "{token}",
        methods=["GET", "POST"],
    )
    async def approval_page(request: Request) -> Response:
        try:
            link = signer.read_token(request.path_params["token"])
            # Opening the link never decides: mail scanners open links too.
            if request.method == "POST":
                form = await request.form()
                draft = ApprovalDraft(
                    _decision_from(form.get("decision")),
                    str(form.get("comment") or ""),
                )
                await run_in_threadpool(
                    approvals.decide,
                    link.manager_id,
                    link.requisition_id,
                    draft,
                )
            review = await run_in_threadpool(
                approvals.get_review,
                link.manager_id,
                link.requisition_id,
            )
        except AuthorizationError as exc:
            return _page("Access denied", f"<p>{escape(str(exc))}</p>", 403)
        except ValidationError as exc:
            return _page("Not saved", f"<p>{escape(str(exc))}</p>", 400)
        except DatabaseError:
            return _page("Unavailable", "<p>Please try again later.</p>", 503)
        return _page(f"Requisition {review.requisition_id}", _review_body(review))


def _decision_from(value: object) -> ApprovalDecision:
    try:
        return ApprovalDecision(value)
    except ValueError as exc:
        raise ValidationError("Choose Approve or Reject.") from exc


def _review_body(review: RequisitionReview) -> str:
    rows = "".join(
        f"<tr><td>{escape(line.item_name)}</td><td>{line.quantity}</td>"
        f"<td>{line.estimated_unit_price}</td></tr>"
        for line in review.items
    )
    details = (
        f"<p><b>Requested by:</b> {escape(review.requester_name)}</p>"
        f"<p><b>Reason:</b> {escape(review.justification)}</p>"
        "<table><tr><th>Item</th><th>Quantity</th><th>Estimated price</th></tr>"
        f"{rows}</table>"
    )
    if review.status is not RequisitionStatus.SUBMITTED:
        return (
            f"{details}<p><b>Status:</b> {review.status.value}</p>"
            f"<p><b>Comment:</b> {escape(review.decision_comment or 'None')}</p>"
        )
    return (
        f'{details}<form method="post"><label>Comment (optional)'
        f'<textarea name="comment" rows="4" '
        f'maxlength="{MAX_APPROVAL_COMMENT_LENGTH}"></textarea></label>'
        '<button name="decision" value="Approved">Approve</button> '
        '<button name="decision" value="Rejected">Reject</button></form>'
    )


def _page(title: str, body: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width">'
        f"<title>{escape(title)}</title><style>"
        "body{font:16px sans-serif;max-width:640px;margin:2rem auto;padding:0 1rem}"
        "table{width:100%;border-collapse:collapse}"
        "th,td{text-align:left;padding:.5rem;border-bottom:1px solid #ccc}"
        "textarea{width:100%;box-sizing:border-box;margin:.5rem 0 1rem}"
        "form{margin-top:1.5rem}button{font:inherit;padding:.6rem 1.4rem}"
        f"</style></head><body><h1>{escape(title)}</h1>{body}</body></html>",
        status_code=status_code,
        headers=RESPONSE_HEADERS,
    )
