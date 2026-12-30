from procurement_poc.core.config import load_database_settings
from procurement_poc.core.exceptions import ProcurementError
from procurement_poc.database.connection import DatabaseConnection
from procurement_poc.database.probe import DatabaseProbe


def main() -> int:
    try:
        settings = load_database_settings()
        probe = DatabaseProbe(DatabaseConnection(settings))
        status = probe.get_status()
        print("Database connection successful.")
        print(f"Server: {status['server']}")
        print(f"Database: {status['database']}")
        print(f"SQL Server version: {status['sql_version']}")
        return 0
    except ProcurementError as exc:
        print(f"Database connection failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
