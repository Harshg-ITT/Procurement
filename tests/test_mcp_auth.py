import asyncio

import httpx
from starlette.responses import JSONResponse
from starlette.types import Receive, Scope, Send

from procurement_poc.mcp_auth import ApiKeyMiddleware


async def protected_app(scope: Scope, receive: Receive, send: Send) -> None:
    await JSONResponse({"mcp": "reachable"})(scope, receive, send)


def test_api_key_middleware_protects_mcp_and_allows_health() -> None:
    app = ApiKeyMiddleware(protected_app, "a" * 40)

    async def send_requests() -> tuple[httpx.Response, ...]:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            health = await client.get("/health")
            unauthorized = await client.post("/mcp")
            authorized = await client.post(
                "/mcp",
                headers={"X-API-Key": "a" * 40},
            )
        return health, unauthorized, authorized

    health, unauthorized, authorized = asyncio.run(send_requests())

    assert health.status_code == 200
    assert unauthorized.status_code == 401
    assert authorized.status_code == 200
    assert authorized.json() == {"mcp": "reachable"}
