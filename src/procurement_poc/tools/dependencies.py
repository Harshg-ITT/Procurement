from dataclasses import dataclass

from procurement_poc.services.goods_receipt_service import GoodsReceiptService
from procurement_poc.services.purchase_order_query_service import (
    PurchaseOrderQueryService,
)
from procurement_poc.services.purchase_order_service import PurchaseOrderService
from procurement_poc.services.requisition_approval_service import (
    RequisitionApprovalService,
)
from procurement_poc.services.requisition_service import RequisitionService


@dataclass(frozen=True)
class ProcurementToolDependencies:
    requisitions: RequisitionService
    approvals: RequisitionApprovalService
    purchase_orders: PurchaseOrderService
    purchase_order_queries: PurchaseOrderQueryService
    goods_receipts: GoodsReceiptService
