from mcp.server.fastmcp import FastMCP

from procurement_poc.auth.api_key_middleware import AUTHENTICATED_USER_SCOPE_KEY
from procurement_poc.core.exceptions import AuthorizationError
from procurement_poc.models.user import AuthenticatedUser


def current_user(server: FastMCP) -> AuthenticatedUser:
    """Return the user who sent the HTTP request being handled.

    The identity is read from each request, not from the MCP session, so one
    user can never act through a session that another user opened.
    """
    try:
        request = server.get_context().request_context.request
    except ValueError:
        request = None
    user = None if request is None else request.scope.get(
        AUTHENTICATED_USER_SCOPE_KEY
    )
    if user is None:
        raise AuthorizationError("The request has no authenticated user.")
    return user


def require_role(server: FastMCP, role_name: str) -> int:
    """Return the caller's user ID, or refuse callers without the role."""
    user = current_user(server)
    if user.role_name != role_name:
        raise AuthorizationError(
            f"This action requires the {role_name} role. "
            f"You are signed in as {user.full_name} ({user.role_name})."
        )
    return user.user_id
