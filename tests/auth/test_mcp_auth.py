import asyncio

import httpx
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from procurement_poc.auth.api_key_middleware import (
    AUTHENTICATED_USER_SCOPE_KEY,
    ApiKeyMiddleware,
)
from procurement_poc.core.exceptions import DatabaseError
from procurement_poc.models.user import MANAGER_ROLE, AuthenticatedUser

USER = AuthenticatedUser(2, "Amit", "amit@example.test", MANAGER_ROLE, "IT")


async def protected_app(scope: Scope, receive: Receive, send: Send) -> None:
    user = scope[AUTHENTICATED_USER_SCOPE_KEY]
    await JSONResponse({"user_id": user.user_id})(scope, receive, send)


def send(app, method: str, path: str, headers=None) -> httpx.Response:
    async def request() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            return await client.request(method, path, headers=headers)

    return asyncio.run(request())


def test_middleware_identifies_the_key_owner_and_allows_health() -> None:
    app = ApiKeyMiddleware(protected_app, {b"amit-key": USER}.get)

    assert send(app, "GET", "/health").status_code == 200
    assert send(app, "POST", "/mcp").status_code == 401
    assert send(app, "POST", "/mcp", {"X-API-Key": "wrong"}).status_code == 401
    authorized = send(app, "POST", "/mcp", {"X-API-Key": "amit-key"})
    assert authorized.status_code == 200
    assert authorized.json() == {"user_id": 2}


def test_middleware_denies_access_when_the_database_is_unavailable() -> None:
    def unavailable(_: bytes) -> None:
        raise DatabaseError("offline")

    app = ApiKeyMiddleware(protected_app, unavailable)

    response = send(app, "POST", "/mcp", {"X-API-Key": "amit-key"})

    assert response.status_code == 503
