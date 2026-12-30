from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import (
    MAX_DECIMAL_18_2,
    MAX_DECIMAL_18_3,
)
from procurement_poc.models.purchase_order import (
    PurchaseOrderItemSummary,
    PurchaseOrderStatus,
    RequisitionOrderLine,
)

MAX_ITEM_NAME_LENGTH = 200
MAX_JUSTIFICATION_LENGTH = 1000
MAX_QUANTITY_DECIMAL_PLACES = 3
MAX_PRICE_DECIMAL_PLACES = 2


class RequisitionStatus(StrEnum):
    SUBMITTED = "Submitted"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"


@dataclass(frozen=True)
class RequisitionItem:
    item_name: str
    quantity: Decimal
    estimated_unit_price: Decimal

    def __post_init__(self) -> None:
        normalized_name = self.item_name.strip()
        if not normalized_name:
            raise ValidationError("An item name is required.")
        if len(normalized_name) > MAX_ITEM_NAME_LENGTH:
            raise ValidationError(
                f"Item names cannot exceed {MAX_ITEM_NAME_LENGTH} characters."
            )
        if not isinstance(self.quantity, Decimal) or not self.quantity.is_finite():
            raise ValidationError("Quantity must be a finite decimal value.")
        if self.quantity <= 0:
            raise ValidationError("Quantity must be greater than zero.")
        if self.quantity > MAX_DECIMAL_18_3:
            raise ValidationError(
                "Quantity cannot exceed the SQL Server DECIMAL(18,3) limit."
            )
        if self._decimal_places(self.quantity) > MAX_QUANTITY_DECIMAL_PLACES:
            raise ValidationError("Quantity cannot have more than 3 decimal places.")
        if (
            not isinstance(self.estimated_unit_price, Decimal)
            or not self.estimated_unit_price.is_finite()
        ):
            raise ValidationError("Estimated unit price must be a finite decimal value.")
        if self.estimated_unit_price < 0:
            raise ValidationError("Estimated unit price cannot be negative.")
        if self.estimated_unit_price > MAX_DECIMAL_18_2:
            raise ValidationError(
                "Estimated unit price cannot exceed the SQL Server "
                "DECIMAL(18,2) limit."
            )
        if self._decimal_places(self.estimated_unit_price) > MAX_PRICE_DECIMAL_PLACES:
            raise ValidationError("Estimated unit price cannot have more than 2 decimals.")
        object.__setattr__(self, "item_name", normalized_name)

    @staticmethod
    def _decimal_places(value: Decimal) -> int:
        return max(0, -value.as_tuple().exponent)


@dataclass(frozen=True)
class RequisitionDraft:
    justification: str
    items: tuple[RequisitionItem, ...]

    def __post_init__(self) -> None:
        normalized_justification = self.justification.strip()
        if not normalized_justification:
            raise ValidationError("A business justification is required.")
        if len(normalized_justification) > MAX_JUSTIFICATION_LENGTH:
            raise ValidationError(
                "Business justification cannot exceed "
                f"{MAX_JUSTIFICATION_LENGTH} characters."
            )
        if not self.items:
            raise ValidationError("A requisition must contain at least one item.")
        if not all(isinstance(item, RequisitionItem) for item in self.items):
            raise ValidationError("All requisition lines must be valid items.")
        object.__setattr__(self, "justification", normalized_justification)
        object.__setattr__(self, "items", tuple(self.items))


@dataclass(frozen=True)
class RequisitionSummary:
    requisition_id: int
    status: RequisitionStatus
    justification: str
    submitted_at: datetime
    decision_comment: str | None = None
    purchase_order_id: int | None = None
    purchase_order_number: str | None = None
    purchase_order_status: PurchaseOrderStatus | None = None

    @property
    def stage(self) -> str:
        """Describe overall progress, from submission to delivery."""
        if self.purchase_order_status is not None:
            return f"Purchase Order {self.purchase_order_status.value}"
        if self.status is RequisitionStatus.SUBMITTED:
            return "Submitted - Awaiting Manager Approval"
        if self.status is RequisitionStatus.APPROVED:
            return "Approved - Awaiting Purchase Order"
        return self.status.value


@dataclass(frozen=True)
class RequisitionDetails:
    summary: RequisitionSummary
    items: tuple[RequisitionOrderLine, ...]
    order_items: tuple[PurchaseOrderItemSummary, ...]


@dataclass(frozen=True)
class RequisitionRecord:
    requisition_id: int
    requester_id: int
    department_id: int
    status: RequisitionStatus


@dataclass(frozen=True)
class RequisitionReview:
    requisition_id: int
    department_id: int
    status: RequisitionStatus
    justification: str
    requester_name: str
    requester_email: str
    decision_comment: str | None = None
    items: tuple[RequisitionOrderLine, ...] = ()


@dataclass(frozen=True)
class RequisitionForApproval:
    requisition_id: int
    requester_id: int
    requester_name: str
    justification: str
    submitted_at: datetime
    items: tuple[RequisitionOrderLine, ...] = ()
