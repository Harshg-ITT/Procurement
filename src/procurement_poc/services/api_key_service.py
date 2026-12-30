import hashlib
import secrets

from procurement_poc.core.exceptions import ValidationError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.models.user import AuthenticatedUser
from procurement_poc.repositories.api_key_repository import ApiKeyRepository
from procurement_poc.repositories.user_repository import UserRepository

API_KEY_BYTES = 32


class ApiKeyService:
    """Links each API key to exactly one database user."""

    def __init__(
        self,
        database: DatabaseConnection,
        users: UserRepository,
        api_keys: ApiKeyRepository,
    ) -> None:
        self._database = database
        self._users = users
        self._api_keys = api_keys

    def authenticate(self, api_key: bytes) -> AuthenticatedUser | None:
        if not api_key:
            return None
        with self._database.connect() as connection:
            return self._api_keys.find_active_user(
                connection,
                self._hash(api_key),
            )

    def issue_key(self, email: str) -> str:
        """Replace any active key for the user and return the new one."""
        api_key = secrets.token_urlsafe(API_KEY_BYTES)
        with self._database.transaction() as connection:
            user_id = self._users.get_user_id_by_email(
                connection,
                email,
                active_only=True,
            )
            if user_id is None:
                raise ValidationError(f"No active user has the email {email}.")
            self._api_keys.revoke_active(connection, user_id)
            self._api_keys.create(
                connection,
                user_id,
                self._hash(api_key.encode("utf-8")),
            )
        return api_key

    def revoke_key(self, email: str) -> None:
        with self._database.transaction() as connection:
            user_id = self._users.get_user_id_by_email(connection, email)
            if user_id is None:
                raise ValidationError(f"No user has the email {email}.")
            if not self._api_keys.revoke_active(connection, user_id):
                raise ValidationError(f"{email} has no active API key.")

    @staticmethod
    def _hash(api_key: bytes) -> bytes:
        # Keys are random 256-bit values, so a slow password hash is not needed.
        return hashlib.sha256(api_key).digest()
