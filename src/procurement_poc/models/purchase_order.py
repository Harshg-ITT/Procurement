from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import MAX_DECIMAL_18_2

MAX_UNIT_PRICE_DECIMAL_PLACES = 2


class PurchaseOrderStatus(StrEnum):
    CREATED = "Created"
    SENT = "Sent"
    PARTIALLY_RECEIVED = "Partially Received"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"


@dataclass(frozen=True)
class RequisitionOrderLine:
    requisition_item_id: int
    item_name: str
    quantity: Decimal
    estimated_unit_price: Decimal


@dataclass(frozen=True)
class RequisitionForProcurement:
    requisition_id: int
    requester_name: str
    justification: str
    approved_at: datetime
    items: tuple[RequisitionOrderLine, ...] = ()


@dataclass(frozen=True)
class PurchaseOrderItemPrice:
    requisition_item_id: int
    unit_price: Decimal

    def __post_init__(self) -> None:
        if self.requisition_item_id <= 0:
            raise ValidationError("A valid requisition item is required.")
        if not isinstance(self.unit_price, Decimal) or not self.unit_price.is_finite():
            raise ValidationError("Unit price must be a finite decimal value.")
        if self.unit_price < 0:
            raise ValidationError("Unit price cannot be negative.")
        if self.unit_price > MAX_DECIMAL_18_2:
            raise ValidationError(
                "Unit price cannot exceed the SQL Server DECIMAL(18,2) limit."
            )
        if -self.unit_price.as_tuple().exponent > MAX_UNIT_PRICE_DECIMAL_PLACES:
            raise ValidationError("Unit price cannot have more than 2 decimals.")


@dataclass(frozen=True)
class PurchaseOrderDraft:
    supplier_id: int
    item_prices: tuple[PurchaseOrderItemPrice, ...]

    def __post_init__(self) -> None:
        if self.supplier_id <= 0:
            raise ValidationError("A valid supplier is required.")
        if not self.item_prices:
            raise ValidationError("A purchase order must contain requisition items.")
        if not all(
            isinstance(item, PurchaseOrderItemPrice)
            for item in self.item_prices
        ):
            raise ValidationError("Purchase order prices must be valid items.")
        item_ids = [item.requisition_item_id for item in self.item_prices]
        if len(item_ids) != len(set(item_ids)):
            raise ValidationError("Each requisition item can be priced only once.")
        object.__setattr__(self, "item_prices", tuple(self.item_prices))


@dataclass(frozen=True)
class PurchaseOrderRecord:
    purchase_order_id: int
    order_number: str
    requisition_id: int
    requester_id: int
    status: PurchaseOrderStatus


@dataclass(frozen=True)
class PurchaseOrderSummary:
    purchase_order_id: int
    order_number: str
    requisition_id: int
    supplier_id: int
    status: PurchaseOrderStatus


@dataclass(frozen=True)
class PurchaseOrderListEntry:
    purchase_order_id: int
    order_number: str
    requisition_id: int
    supplier_name: str
    status: PurchaseOrderStatus


@dataclass(frozen=True)
class PurchaseOrderItemSummary:
    purchase_order_item_id: int
    item_name: str
    ordered_quantity: Decimal
    unit_price: Decimal
    received_quantity: Decimal


@dataclass(frozen=True)
class PurchaseOrderDetails:
    purchase_order_id: int
    order_number: str
    requisition_id: int
    supplier_id: int
    status: PurchaseOrderStatus
    items: tuple[PurchaseOrderItemSummary, ...]
