from procurement_poc.exceptions import AuthorizationError
from procurement_poc.models.approval import ApprovalDecision, ApprovalDraft
from procurement_poc.models.user import MANAGER_ROLE
from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies


def resolve_actor_id(
    dependencies: ProcurementToolDependencies,
    email: str,
    role_name: str,
) -> int:
    with dependencies.database.connect() as connection:
        user_id = dependencies.users.get_active_user_id_by_email_and_role(
            connection,
            email,
            role_name,
        )
    if user_id is None:
        raise AuthorizationError(
            f"No active demo user is configured for the {role_name} role."
        )
    return user_id


def decide_requisition(
    dependencies: ProcurementToolDependencies,
    requisition_id: int,
    decision: ApprovalDecision,
    comment: str,
) -> None:
    manager_id = resolve_actor_id(
        dependencies,
        dependencies.settings.manager_email,
        MANAGER_ROLE,
    )
    dependencies.approvals.decide(
        manager_id,
        requisition_id,
        ApprovalDraft(decision, comment or None),
    )
