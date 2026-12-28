from decimal import Decimal

from pydantic import BaseModel, Field


class RequisitionItemInput(BaseModel):
    item_name: str = Field(min_length=1, max_length=200)
    quantity: Decimal
    estimated_unit_price: Decimal


class PurchaseOrderPriceInput(BaseModel):
    requisition_item_id: int
    unit_price: Decimal


class GoodsReceiptItemInput(BaseModel):
    purchase_order_item_id: int
    received_quantity: Decimal
