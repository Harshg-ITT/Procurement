from dataclasses import dataclass
from enum import StrEnum

from procurement_poc.core.exceptions import ValidationError

MAX_APPROVAL_COMMENT_LENGTH = 1000


class ApprovalDecision(StrEnum):
    APPROVED = "Approved"
    REJECTED = "Rejected"


@dataclass(frozen=True)
class ApprovalDraft:
    decision: ApprovalDecision
    comment: str | None = None

    def __post_init__(self) -> None:
        if self.comment is None:
            return
        normalized_comment = self.comment.strip()
        if len(normalized_comment) > MAX_APPROVAL_COMMENT_LENGTH:
            raise ValidationError(
                "Approval comments cannot exceed "
                f"{MAX_APPROVAL_COMMENT_LENGTH} characters."
            )
        object.__setattr__(self, "comment", normalized_comment or None)
