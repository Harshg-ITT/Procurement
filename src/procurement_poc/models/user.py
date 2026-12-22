from dataclasses import dataclass


REQUESTER_ROLE = "Requester"
MANAGER_ROLE = "Manager"


@dataclass(frozen=True)
class Requester:
    user_id: int
    department_id: int
