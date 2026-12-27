import asyncio

from mcp.server.fastmcp import FastMCP

from procurement_poc.config import DatabaseSettings, McpSettings
from procurement_poc.database import DatabaseConnection
from procurement_poc.mcp_tool_dependencies import ProcurementToolDependencies
from procurement_poc.mcp_tools import create_fastmcp_server
from procurement_poc.repositories.approval_repository import ApprovalRepository
from procurement_poc.repositories.audit_log_repository import AuditLogRepository
from procurement_poc.repositories.goods_receipt_repository import (
    GoodsReceiptRepository,
)
from procurement_poc.repositories.notification_repository import (
    NotificationRepository,
)
from procurement_poc.repositories.purchase_order_repository import (
    PurchaseOrderRepository,
)
from procurement_poc.repositories.requisition_repository import (
    RequisitionRepository,
)
from procurement_poc.repositories.supplier_repository import SupplierRepository
from procurement_poc.repositories.user_repository import UserRepository
from procurement_poc.services.goods_receipt_service import GoodsReceiptService
from procurement_poc.services.purchase_order_query_service import (
    PurchaseOrderQueryService,
)
from procurement_poc.services.purchase_order_service import PurchaseOrderService
from procurement_poc.services.requisition_approval_service import (
    RequisitionApprovalService,
)
from procurement_poc.services.requisition_service import RequisitionService


def make_dependencies() -> ProcurementToolDependencies:
    settings = McpSettings(
        api_key="x" * 40,
        host="127.0.0.1",
        port=1010,
        requester_email="requester@example.test",
        manager_email="manager@example.test",
        procurement_officer_email="officer@example.test",
    )
    database = DatabaseConnection(
        DatabaseSettings(
            server="localhost",
            database="procurement_dummy",
            odbc_driver="ODBC Driver 18 for SQL Server",
            trust_certificate="yes",
        )
    )
    users = UserRepository()
    requisitions = RequisitionRepository()
    purchase_orders = PurchaseOrderRepository()
    goods_receipts = GoodsReceiptRepository()
    suppliers = SupplierRepository()
    audit_logs = AuditLogRepository()
    notifications = NotificationRepository()
    return ProcurementToolDependencies(
        settings=settings,
        database=database,
        users=users,
        requisitions=RequisitionService(
            database,
            users,
            requisitions,
            audit_logs,
            notifications,
        ),
        approvals=RequisitionApprovalService(
            database,
            users,
            requisitions,
            ApprovalRepository(),
            audit_logs,
            notifications,
        ),
        purchase_orders=PurchaseOrderService(
            database,
            users,
            requisitions,
            suppliers,
            purchase_orders,
            goods_receipts,
            audit_logs,
            notifications,
        ),
        purchase_order_queries=PurchaseOrderQueryService(
            database,
            users,
            suppliers,
            purchase_orders,
        ),
        goods_receipts=GoodsReceiptService(
            database,
            users,
            purchase_orders,
            goods_receipts,
            audit_logs,
            notifications,
        ),
    )


def test_fastmcp_registers_procurement_workflow_tools() -> None:
    server = create_fastmcp_server(make_dependencies())
    tools = asyncio.run(server.list_tools())
    tool_names = {tool.name for tool in tools}

    assert isinstance(server, FastMCP)
    assert tool_names == {
        "submit_requisition",
        "list_my_requisitions",
        "cancel_requisition",
        "list_pending_requisitions",
        "approve_requisition",
        "reject_requisition",
        "list_approved_requisitions",
        "list_active_suppliers",
        "create_purchase_order",
        "get_purchase_order",
        "mark_purchase_order_sent",
        "cancel_purchase_order",
        "record_goods_receipt",
    }


def test_requisition_tool_schema_exposes_structured_item_fields() -> None:
    server = create_fastmcp_server(make_dependencies())

    tools = asyncio.run(server.list_tools())
    submit_tool = next(tool for tool in tools if tool.name == "submit_requisition")
    item_schema = submit_tool.inputSchema["$defs"]["RequisitionItemInput"]

    assert item_schema["properties"]["item_name"]["maxLength"] == 200
    assert "quantity" in item_schema["properties"]
    assert "estimated_unit_price" in item_schema["properties"]
