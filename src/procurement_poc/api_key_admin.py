"""Issue or revoke the personal API key that identifies a procurement user."""

import argparse

from procurement_poc.core.config import load_database_settings
from procurement_poc.core.exceptions import ProcurementError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.repositories.api_key_repository import ApiKeyRepository
from procurement_poc.repositories.user_repository import UserRepository
from procurement_poc.services.api_key_service import ApiKeyService


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("issue", "revoke"))
    parser.add_argument("email", help="Email of the user in dbo.Users")
    options = parser.parse_args(arguments)

    try:
        service = ApiKeyService(
            DatabaseConnection(load_database_settings()),
            UserRepository(),
            ApiKeyRepository(),
        )
        if options.action == "issue":
            api_key = service.issue_key(options.email)
            print(f"API key for {options.email} (shown only once):")
            print(api_key)
        else:
            service.revoke_key(options.email)
            print(f"API key revoked for {options.email}.")
        return 0
    except ProcurementError as exc:
        print(f"API key {options.action} failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
