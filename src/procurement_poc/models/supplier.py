from dataclasses import dataclass


@dataclass(frozen=True)
class SupplierSummary:
    supplier_id: int
    supplier_name: str
