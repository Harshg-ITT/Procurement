from procurement_poc.config import load_database_settings
from procurement_poc.database import DatabaseConnection
from procurement_poc.database_probe import DatabaseProbe
from procurement_poc.exceptions import ProcurementError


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
