from decimal import Decimal

import pytest

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.models.decimal_limits import (
    MAX_DECIMAL_18_2,
    MAX_DECIMAL_18_3,
)
from procurement_poc.models.requisition import RequisitionDraft, RequisitionItem


def test_requisition_item_normalizes_name_and_accepts_valid_amounts() -> None:
    item = RequisitionItem(
        item_name="  Laptop  ",
        quantity=Decimal("2"),
        estimated_unit_price=Decimal("1250.00"),
    )

    assert item.item_name == "Laptop"


def test_requisition_item_accepts_decimal_column_maximums() -> None:
    item = RequisitionItem(
        "Laptop",
        MAX_DECIMAL_18_3,
        MAX_DECIMAL_18_2,
    )

    assert item.quantity == MAX_DECIMAL_18_3
    assert item.estimated_unit_price == MAX_DECIMAL_18_2


@pytest.mark.parametrize(
    ("quantity", "price", "message"),
    [
        (Decimal("0"), Decimal("10.00"), "Quantity must be greater than zero."),
        (Decimal("1"), Decimal("-0.01"), "Estimated unit price cannot be negative."),
        (
            Decimal("1.0001"),
            Decimal("1.00"),
            "Quantity cannot have more than 3 decimal places.",
        ),
        (
            Decimal("1"),
            Decimal("1.001"),
            "Estimated unit price cannot have more than 2 decimals.",
        ),
        (
            Decimal("999999999999999.9991"),
            Decimal("1"),
            "DECIMAL\\(18,3\\) limit",
        ),
        (
            Decimal("1"),
            Decimal("10000000000000000.00"),
            "DECIMAL\\(18,2\\) limit",
        ),
    ],
)
def test_requisition_item_rejects_invalid_values(
    quantity: Decimal,
    price: Decimal,
    message: str,
) -> None:
    with pytest.raises(ValidationError, match=message):
        RequisitionItem("Laptop", quantity, price)


def test_requisition_draft_requires_justification_and_one_item() -> None:
    valid_item = RequisitionItem(
        "Laptop",
        Decimal("1"),
        Decimal("1250.00"),
    )

    with pytest.raises(ValidationError, match="business justification"):
        RequisitionDraft("  ", (valid_item,))

    with pytest.raises(ValidationError, match="at least one item"):
        RequisitionDraft("For new employee equipment", ())
