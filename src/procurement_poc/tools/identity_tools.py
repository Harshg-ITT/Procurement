from mcp.server.fastmcp import FastMCP

from procurement_poc.models.user import (
    MANAGER_ROLE,
    PROCUREMENT_OFFICER_ROLE,
    REQUESTER_ROLE,
    AuthenticatedUser,
)
from procurement_poc.tools.helpers import current_user

# Each entry pairs an allowed task with an example the user can type.
ROLE_TASKS: dict[str, tuple[tuple[str, str], ...]] = {
    REQUESTER_ROLE: (
        ("Raise a request", "I need 1 wireless mouse, about 800. Mine is broken."),
        ("See all your requests", "Show my requests"),
        ("Track one request", "What is the status of request 5?"),
        ("Cancel a request that is not yet approved", "Cancel request 5"),
    ),
    MANAGER_ROLE: (
        ("See requests waiting for your approval", "Show pending requests"),
        ("Approve a request", "Approve request 5 with comment OK"),
        ("Reject a request", "Reject request 5 because it is over budget"),
    ),
    PROCUREMENT_OFFICER_ROLE: (
        ("See approved requests that need an order", "Show approved requests"),
        ("See suppliers", "Show active suppliers"),
        ("Create a purchase order", "Create a purchase order for request 5"),
        ("View an order", "Show purchase order PO-000005"),
        ("Mark an order as sent", "Mark PO-000005 as sent"),
        ("Cancel an order before delivery", "Cancel PO-000005"),
        ("Record a delivery", "Record full delivery of PO-000005 today"),
    ),
}

ROLE_LIMITS = {
    REQUESTER_ROLE: (
        "You can see only your own requests. Your department manager approves "
        "them, and a Procurement Officer places the order."
    ),
    MANAGER_ROLE: (
        "You can see only your own department's requests. A Procurement Officer "
        "places the order after you approve."
    ),
    PROCUREMENT_OFFICER_ROLE: (
        "You can order only requests that a manager has already approved."
    ),
}


def register_identity_tools(server: FastMCP) -> None:
    @server.tool()
    def who_am_i() -> dict[str, str]:
        """Get the signed-in user's name, role, department and allowed actions.

        Also returns a welcome_message to show at the start of a conversation.
        """
        user = current_user(server)
        return {
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role_name,
            "department": user.department_name,
            "allowed_actions": _allowed_actions(user.role_name),
            "welcome_message": _welcome_message(user),
        }


def _allowed_actions(role_name: str) -> str:
    tasks = ROLE_TASKS.get(role_name)
    if tasks is None:
        return "No procurement actions are available for this role."
    return "; ".join(task for task, _ in tasks) + "."


def _welcome_message(user: AuthenticatedUser) -> str:
    introduction = (
        f"Hello {user.full_name}, I am the Procurement Agent. You are signed in "
        f"as **{user.role_name}** ({user.department_name})."
    )
    tasks = ROLE_TASKS.get(user.role_name)
    if tasks is None:
        return f"{introduction}\n\n{_allowed_actions(user.role_name)}"
    task_lines = "\n".join(
        f'- **{task}** - for example: "{example}"' for task, example in tasks
    )
    return (
        f"{introduction}\n\nYou can:\n{task_lines}\n\n"
        f"{ROLE_LIMITS[user.role_name]}"
    )
