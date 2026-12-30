from contextlib import contextmanager
import hashlib
from unittest.mock import Mock

import pytest

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.services.api_key_service import ApiKeyService


class FakeDatabase:
    @contextmanager
    def connect(self):
        yield "connection"

    transaction = connect


def make_service(user_id: int | None = 3):
    users = Mock()
    users.get_user_id_by_email.return_value = user_id
    api_keys = Mock()
    return ApiKeyService(FakeDatabase(), users, api_keys), api_keys


def test_issue_key_replaces_old_key_and_stores_only_the_hash() -> None:
    service, api_keys = make_service()

    api_key = service.issue_key("priya@example.test")

    api_keys.revoke_active.assert_called_once_with("connection", 3)
    api_keys.create.assert_called_once_with(
        "connection",
        3,
        hashlib.sha256(api_key.encode()).digest(),
    )


def test_issue_key_requires_an_active_user() -> None:
    service, api_keys = make_service(user_id=None)

    with pytest.raises(ValidationError, match="No active user"):
        service.issue_key("unknown@example.test")

    api_keys.create.assert_not_called()


def test_authenticate_looks_up_the_key_hash() -> None:
    service, api_keys = make_service()

    user = service.authenticate(b"secret")

    assert user is api_keys.find_active_user.return_value
    api_keys.find_active_user.assert_called_once_with(
        "connection",
        hashlib.sha256(b"secret").digest(),
    )


def test_authenticate_rejects_a_missing_key_without_a_lookup() -> None:
    service, api_keys = make_service()

    assert service.authenticate(b"") is None
    api_keys.find_active_user.assert_not_called()


def test_revoke_key_reports_when_there_is_nothing_to_revoke() -> None:
    service, api_keys = make_service()
    api_keys.revoke_active.return_value = False

    with pytest.raises(ValidationError, match="no active API key"):
        service.revoke_key("priya@example.test")
