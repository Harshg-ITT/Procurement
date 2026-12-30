import asyncio
from datetime import datetime
import json
from unittest.mock import Mock

from mcp.server.fastmcp import FastMCP
import pytest
from starlette.testclient import TestClient

from procurement_poc.auth.api_key_middleware import ApiKeyMiddleware
from procurement_poc.models.purchase_order import PurchaseOrderStatus
from procurement_poc.models.requisition import (
    RequisitionStatus,
    RequisitionSummary,
)
from procurement_poc.models.user import (
    MANAGER_ROLE,
    PROCUREMENT_OFFICER_ROLE,
    REQUESTER_ROLE,
    AuthenticatedUser,
)
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.registry import create_fastmcp_server

ROLES = {
    "requester": REQUESTER_ROLE,
    "manager": MANAGER_ROLE,
    "officer": PROCUREMENT_OFFICER_ROLE,
    "admin": "Administrator",
}
USERS = {
    key.encode(): AuthenticatedUser(
        user_id, key.title(), f"{key}@example.test", role, "IT"
    )
    for user_id, (key, role) in enumerate(ROLES.items(), start=1)
}
ITEM = {"item_name": "Mouse", "quantity": "1", "estimated_unit_price": "10"}
PRICE = {"requisition_item_id": 1, "unit_price": "10"}
RECEIPT = {"purchase_order_item_id": 1, "received_quantity": "1"}

# tool name -> (the only role allowed, valid arguments)
ROLE_TOOLS = {
    "submit_requisition": (
        "requester", {"justification": "Broken", "items": [ITEM]}
    ),
    "list_my_requisitions": ("requester", {}),
    "get_my_requisition": ("requester", {"requisition_id": 4}),
    "cancel_requisition": ("requester", {"requisition_id": 4}),
    "list_pending_requisitions": ("manager", {}),
    "approve_requisition": ("manager", {"requisition_id": 4}),
    "reject_requisition": ("manager", {"requisition_id": 4}),
    "list_approved_requisitions": ("officer", {}),
    "list_active_suppliers": ("officer", {}),
    "create_purchase_order": (
        "officer",
        {"requisition_id": 4, "supplier_id": 1, "item_prices": [PRICE]},
    ),
    "list_purchase_orders": ("officer", {}),
    "get_purchase_order": ("officer", {"purchase_order_id": 1}),
    "mark_purchase_order_sent": ("officer", {"purchase_order_id": 1}),
    "cancel_purchase_order": ("officer", {"purchase_order_id": 1}),
    "record_goods_receipt": (
        "officer",
        {
            "purchase_order_id": 1,
            "received_date": "2026-12-29",
            "items": [RECEIPT],
        },
    ),
}


class McpSession:
    """One HTTP MCP session whose API key can differ on every request."""

    def __init__(self, client: TestClient) -> None:
        self._client = client
        self._headers = {"Accept": "application/json, text/event-stream"}
        response = self._post(
            "requester",
            "initialize",
            {
                "protocolVersion": "2025-03-26",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        )
        self._headers["mcp-session-id"] = response.headers["mcp-session-id"]

    def call(self, key: str, tool: str, arguments: dict) -> dict:
        response = self._post(
            key, "tools/call", {"name": tool, "arguments": arguments}
        )
        data = next(
            line for line in response.text.splitlines()
            if line.startswith("data: {")
        )
        return json.loads(data.removeprefix("data: "))["result"]

    def _post(self, key: str, method: str, params: dict):
        response = self._client.post(
            "/mcp",
            headers={**self._headers, "X-API-Key": key},
            json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
        )
        assert response.status_code == 200, response.text
        return response


@pytest.fixture
def services() -> dict[str, Mock]:
    return {
        name: Mock()
        for name in ProcurementToolDependencies.__dataclass_fields__
    }


@pytest.fixture
def server(services) -> FastMCP:
    return create_fastmcp_server(ProcurementToolDependencies(**services))


@pytest.fixture
def session(server):
    app = ApiKeyMiddleware(server.streamable_http_app(), USERS.get)
    with TestClient(app, base_url="http://127.0.0.1:1010") as client:
        yield McpSession(client)


def test_every_tool_has_a_tested_role_rule(server) -> None:
    tools = asyncio.run(server.list_tools())

    assert {tool.name for tool in tools} == {*ROLE_TOOLS, "who_am_i"}


def test_requisition_tool_schema_exposes_structured_item_fields(server) -> None:
    tools = asyncio.run(server.list_tools())
    submit_tool = next(tool for tool in tools if tool.name == "submit_requisition")
    item_schema = submit_tool.inputSchema["$defs"]["RequisitionItemInput"]

    assert item_schema["properties"]["item_name"]["maxLength"] == 200
    assert "quantity" in item_schema["properties"]
    assert "estimated_unit_price" in item_schema["properties"]


@pytest.mark.parametrize("tool", ROLE_TOOLS)
def test_tool_refuses_every_other_role(session, services, tool) -> None:
    allowed_key, arguments = ROLE_TOOLS[tool]

    for key in ROLES.keys() - {allowed_key}:
        result = session.call(key, tool, arguments)
        assert result["isError"], (tool, key)
        assert f"requires the {ROLES[allowed_key]} role" in (
            result["content"][0]["text"]
        )

    assert all(not service.mock_calls for service in services.values())


@pytest.mark.parametrize("tool", ROLE_TOOLS)
def test_tool_acts_as_the_calling_user(session, services, tool) -> None:
    key, arguments = ROLE_TOOLS[tool]

    session.call(key, tool, arguments)

    calls = [call for service in services.values() for call in service.mock_calls]
    assert calls[0].args[0] == USERS[key.encode()].user_id


def test_identity_follows_the_key_and_not_the_session(session) -> None:
    roles = [
        session.call(key, "who_am_i", {})["structuredContent"]["role"]
        for key in ("requester", "manager", "officer", "requester")
    ]

    assert roles == [
        REQUESTER_ROLE, MANAGER_ROLE, PROCUREMENT_OFFICER_ROLE, REQUESTER_ROLE
    ]


def test_requester_sees_the_delivery_stage(session, services) -> None:
    services["requisitions"].list_my_requisitions.return_value = [
        RequisitionSummary(
            requisition_id=4,
            status=RequisitionStatus.APPROVED,
            justification="Broken keyboard",
            submitted_at=datetime(2026, 12, 29),
            decision_comment="OK",
            purchase_order_id=1,
            purchase_order_number="PO-000004",
            purchase_order_status=PurchaseOrderStatus.COMPLETED,
        )
    ]

    result = session.call("requester", "list_my_requisitions", {})

    requisition = result["structuredContent"]["result"][0]
    assert requisition["stage"] == "Purchase Order Completed"
    assert requisition["purchase_order_number"] == "PO-000004"
    assert requisition["decision_comment"] == "OK"


@pytest.mark.parametrize(
    ("key", "expected", "forbidden"),
    [
        ("requester", "Raise a request", ["Approve a request", "Create a purchase"]),
        ("manager", "Approve a request", ["Raise a request", "Create a purchase"]),
        ("officer", "Create a purchase", ["Raise a request", "Approve a request"]),
        ("admin", "No procurement actions", ["You can:"]),
    ],
)
def test_welcome_message_describes_only_the_callers_role(
    session, key, expected, forbidden
) -> None:
    profile = session.call(key, "who_am_i", {})["structuredContent"]

    message = profile["welcome_message"]
    assert f"Hello {key.title()}" in message
    assert ROLES[key] in message
    assert expected in message
    assert not any(text in message for text in forbidden)
