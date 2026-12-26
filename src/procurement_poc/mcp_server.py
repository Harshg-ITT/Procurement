import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.types import ASGIApp

from procurement_poc.config import (
    McpSettings,
    load_database_settings,
    load_mcp_settings,
)
from procurement_poc.database import DatabaseConnection
from procurement_poc.mcp_auth import ApiKeyMiddleware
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


def create_app(settings: McpSettings | None = None) -> ASGIApp:
    server_settings = settings or load_mcp_settings()
    database = DatabaseConnection(load_database_settings())
    users = UserRepository()
    requisitions = RequisitionRepository()
    purchase_orders = PurchaseOrderRepository()
    goods_receipts = GoodsReceiptRepository()
    suppliers = SupplierRepository()
    audit_logs = AuditLogRepository()
    notifications = NotificationRepository()

    requisition_service = RequisitionService(
        database,
        users,
        requisitions,
        audit_logs,
        notifications,
    )
    approval_service = RequisitionApprovalService(
        database,
        users,
        requisitions,
        ApprovalRepository(),
        audit_logs,
        notifications,
    )
    purchase_order_service = PurchaseOrderService(
        database,
        users,
        requisitions,
        suppliers,
        purchase_orders,
        goods_receipts,
        audit_logs,
        notifications,
    )
    purchase_order_query_service = PurchaseOrderQueryService(
        database,
        users,
        suppliers,
        purchase_orders,
    )
    goods_receipt_service = GoodsReceiptService(
        database,
        users,
        purchase_orders,
        goods_receipts,
        audit_logs,
        notifications,
    )
    dependencies = ProcurementToolDependencies(
        settings=server_settings,
        database=database,
        users=users,
        requisitions=requisition_service,
        approvals=approval_service,
        purchase_orders=purchase_order_service,
        purchase_order_queries=purchase_order_query_service,
        goods_receipts=goods_receipt_service,
    )
    mcp_server: FastMCP = create_fastmcp_server(dependencies)
    mcp_app = mcp_server.streamable_http_app()
    return ApiKeyMiddleware(mcp_app, server_settings.api_key)


settings = load_mcp_settings()
app = create_app(settings)


if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)
