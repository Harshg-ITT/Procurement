from collections.abc import Callable
import logging

from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from procurement_poc.core.exceptions import DatabaseError
from procurement_poc.models.user import AuthenticatedUser

AUTHENTICATED_USER_SCOPE_KEY = "procurement_user"
APPROVAL_PATH_PREFIX = "/approvals/"

logger = logging.getLogger(__name__)


class ApiKeyMiddleware:
    """Identifies the user behind every HTTP request from their own API key."""

    def __init__(
        self,
        app: ASGIApp,
        authenticate: Callable[[bytes], AuthenticatedUser | None],
    ) -> None:
        self._app = app
        self._authenticate = authenticate

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        if scope["path"] == "/health" and scope["method"] == "GET":
            await JSONResponse({"status": "ok"})(scope, receive, send)
            return

        if scope["path"].startswith(APPROVAL_PATH_PREFIX):
            # These pages check the signed link that was emailed to a manager.
            await self._app(scope, receive, send)
            return

        try:
            user = await run_in_threadpool(
                self._authenticate,
                self._api_key_from(scope),
            )
        except DatabaseError:
            logger.exception("Unable to verify an API key.")
            response = JSONResponse(
                {"detail": "User verification is temporarily unavailable."},
                status_code=503,
            )
            await response(scope, receive, send)
            return

        if user is None:
            response = JSONResponse(
                {"detail": "A valid personal X-API-Key header is required."},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        await self._app(
            {**scope, AUTHENTICATED_USER_SCOPE_KEY: user},
            receive,
            send,
        )

    @staticmethod
    def _api_key_from(scope: Scope) -> bytes:
        for header_name, header_value in scope.get("headers", []):
            if header_name.lower() == b"x-api-key":
                return header_value
        return b""
