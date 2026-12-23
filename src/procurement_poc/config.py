from dataclasses import dataclass
import os

from dotenv import load_dotenv

from procurement_poc.exceptions import ConfigurationError


@dataclass(frozen=True)
class DatabaseSettings:
    server: str
    database: str
    odbc_driver: str
    trust_certificate: str

    @property
    def connection_string(self) -> str:
        return (
            f"DRIVER={{{self.odbc_driver}}};"
            f"SERVER={self.server};"
            f"DATABASE={self.database};"
            "Trusted_Connection=yes;"
            f"TrustServerCertificate={self.trust_certificate};"
        )


def load_database_settings() -> DatabaseSettings:
    load_dotenv()

    required_values = {
        "SQL_SERVER": os.getenv("SQL_SERVER"),
        "SQL_DATABASE": os.getenv("SQL_DATABASE"),
        "SQL_ODBC_DRIVER": os.getenv("SQL_ODBC_DRIVER"),
    }
    missing = [name for name, value in required_values.items() if not value]
    if missing:
        raise ConfigurationError(
            "Missing database configuration: " + ", ".join(missing)
        )

    return DatabaseSettings(
        server=required_values["SQL_SERVER"],
        database=required_values["SQL_DATABASE"],
        odbc_driver=required_values["SQL_ODBC_DRIVER"],
        trust_certificate=os.getenv("SQL_TRUST_CERTIFICATE", "yes"),
    )
