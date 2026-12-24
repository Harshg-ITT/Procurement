from dataclasses import dataclass


REQUESTER_ROLE = "Requester"
MANAGER_ROLE = "Manager"
PROCUREMENT_OFFICER_ROLE = "Procurement Officer"


@dataclass(frozen=True)
class Requester:
    user_id: int
    department_id: int
