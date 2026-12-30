import base64
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import hmac
import time

from procurement_poc.core.exceptions import AuthorizationError

LINK_LIFETIME_SECONDS = 7 * 24 * 60 * 60


@dataclass(frozen=True)
class ApprovalLink:
    requisition_id: int
    manager_id: int


class ApprovalLinkSigner:
    """Creates tamper-proof links that let one manager decide one request."""

    def __init__(
        self,
        secret: str,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._secret = secret.encode("utf-8")
        self._clock = clock

    def create_token(self, link: ApprovalLink) -> str:
        expires_at = int(self._clock()) + LINK_LIFETIME_SECONDS
        payload = f"{link.requisition_id}.{link.manager_id}.{expires_at}"
        return f"{payload}.{self._signature(payload)}"

    def read_token(self, token: str) -> ApprovalLink:
        payload, _, signature = token.rpartition(".")
        if not hmac.compare_digest(
            signature.encode("utf-8"),
            self._signature(payload).encode("utf-8"),
        ):
            raise AuthorizationError("This approval link is not valid.")
        requisition_id, manager_id, expires_at = map(int, payload.split("."))
        if self._clock() > expires_at:
            raise AuthorizationError("This approval link has expired.")
        return ApprovalLink(requisition_id, manager_id)

    def _signature(self, payload: str) -> str:
        digest = hmac.new(
            self._secret,
            payload.encode("utf-8"),
            hashlib.sha256,
        ).digest()
        return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
