import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.types import ASGIApp

from procurement_poc.auth.api_key_middleware import ApiKeyMiddleware
from procurement_poc.auth.approval_links import ApprovalLinkSigner
from procurement_poc.core.config import (
    load_database_settings,
    load_email_settings,
    load_mcp_settings,
)
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.email_approvals.approval_pages import register_approval_pages
from procurement_poc.email_approvals.email_sender import EmailSender
from procurement_poc.repositories.api_key_repository import ApiKeyRepository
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
from procurement_poc.services.api_key_service import ApiKeyService
from procurement_poc.services.approval_email_service import ApprovalEmailService
from procurement_poc.services.goods_receipt_service import GoodsReceiptService
from procurement_poc.services.purchase_order_query_service import (
    PurchaseOrderQueryService,
)
from procurement_poc.services.purchase_order_service import PurchaseOrderService
from procurement_poc.services.requisition_approval_service import (
    RequisitionApprovalService,
)
from procurement_poc.services.requisition_service import RequisitionService
from procurement_poc.tools.dependencies import ProcurementToolDependencies
from procurement_poc.tools.registry import create_fastmcp_server


def create_app() -> ASGIApp:
    database = DatabaseConnection(load_database_settings())
    users = UserRepository()
    requisitions = RequisitionRepository()
    purchase_orders = PurchaseOrderRepository()
    goods_receipts = GoodsReceiptRepository()
    suppliers = SupplierRepository()
    audit_logs = AuditLogRepository()
    notifications = NotificationRepository()

    email_settings = load_email_settings()
    signer = None
    emails = None
    if email_settings is not None:
        signer = ApprovalLinkSigner(email_settings.link_secret)
        emails = ApprovalEmailService(
            database,
            users,
            requisitions,
            signer,
            EmailSender(email_settings),
            email_settings.public_base_url,
        )

    requisition_service = RequisitionService(
        database,
        users,
        requisitions,
        purchase_orders,
        audit_logs,
        notifications,
        emails,
    )
    approval_service = RequisitionApprovalService(
        database,
        users,
        requisitions,
        ApprovalRepository(),
        purchase_orders,
        audit_logs,
        notifications,
        emails,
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
        requisitions=requisition_service,
        approvals=approval_service,
        purchase_orders=purchase_order_service,
        purchase_order_queries=purchase_order_query_service,
        goods_receipts=goods_receipt_service,
    )
    api_key_service = ApiKeyService(database, users, ApiKeyRepository())
    mcp_server: FastMCP = create_fastmcp_server(dependencies)
    if signer is not None:
        register_approval_pages(mcp_server, approval_service, signer)
    mcp_app = mcp_server.streamable_http_app()
    return ApiKeyMiddleware(mcp_app, api_key_service.authenticate)


settings = load_mcp_settings()
app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port)
