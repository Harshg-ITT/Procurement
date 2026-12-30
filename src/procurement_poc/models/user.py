from dataclasses import dataclass


REQUESTER_ROLE = "Requester"
MANAGER_ROLE = "Manager"
PROCUREMENT_OFFICER_ROLE = "Procurement Officer"


@dataclass(frozen=True)
class Requester:
    user_id: int
    department_id: int


@dataclass(frozen=True)
class ManagerContact:
    user_id: int
    full_name: str
    email: str


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: int
    full_name: str
    email: str
    role_name: str
    department_name: str
