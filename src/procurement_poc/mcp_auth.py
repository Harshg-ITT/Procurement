import secrets

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class ApiKeyMiddleware:
    def __init__(self, app: ASGIApp, api_key: str) -> None:
        self._app = app
        self._api_key = api_key.encode("utf-8")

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

        supplied_key = self._api_key_from(scope)
        if not secrets.compare_digest(supplied_key, self._api_key):
            response = JSONResponse(
                {"detail": "A valid X-API-Key header is required."},
                status_code=401,
            )
            await response(scope, receive, send)
            return

        await self._app(scope, receive, send)

    @staticmethod
    def _api_key_from(scope: Scope) -> bytes:
        for header_name, header_value in scope.get("headers", []):
            if header_name.lower() == b"x-api-key":
                return header_value
        return b""
