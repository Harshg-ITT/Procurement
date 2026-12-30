from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import MAX_DECIMAL_18_3

MAX_RECEIVED_QUANTITY_DECIMAL_PLACES = 3


@dataclass(frozen=True)
class GoodsReceiptItem:
    purchase_order_item_id: int
    received_quantity: Decimal

    def __post_init__(self) -> None:
        if self.purchase_order_item_id <= 0:
            raise ValidationError("A valid purchase order item is required.")
        if (
            not isinstance(self.received_quantity, Decimal)
            or not self.received_quantity.is_finite()
        ):
            raise ValidationError("Received quantity must be a finite decimal value.")
        if self.received_quantity <= 0:
            raise ValidationError("Received quantity must be greater than zero.")
        if self.received_quantity > MAX_DECIMAL_18_3:
            raise ValidationError(
                "Received quantity cannot exceed the SQL Server "
                "DECIMAL(18,3) limit."
            )
        decimal_places = -self.received_quantity.as_tuple().exponent
        if decimal_places > MAX_RECEIVED_QUANTITY_DECIMAL_PLACES:
            raise ValidationError(
                "Received quantity cannot have more than 3 decimal places."
            )


@dataclass(frozen=True)
class GoodsReceiptDraft:
    received_date: date
    items: tuple[GoodsReceiptItem, ...]

    def __post_init__(self) -> None:
        if not self.items:
            raise ValidationError("A goods receipt must contain at least one item.")
        if not all(isinstance(item, GoodsReceiptItem) for item in self.items):
            raise ValidationError("Goods receipt lines must be valid items.")
        item_ids = [item.purchase_order_item_id for item in self.items]
        if len(item_ids) != len(set(item_ids)):
            raise ValidationError("Each purchase order item can be received once.")
        object.__setattr__(self, "items", tuple(self.items))


@dataclass(frozen=True)
class PurchaseOrderLineBalance:
    purchase_order_item_id: int
    ordered_quantity: Decimal
    received_quantity: Decimal
