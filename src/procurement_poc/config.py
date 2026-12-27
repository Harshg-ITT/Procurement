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


@dataclass(frozen=True)
class McpSettings:
    api_key: str
    host: str
    port: int
    requester_email: str
    manager_email: str
    procurement_officer_email: str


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


def load_mcp_settings() -> McpSettings:
    load_dotenv()

    api_key = os.getenv("MCP_API_KEY", "").strip()
    if len(api_key) < 32:
        raise ConfigurationError(
            "MCP_API_KEY must contain at least 32 characters."
        )

    port_text = os.getenv("MCP_PORT", "1010")
    try:
        port = int(port_text)
    except ValueError as exc:
        raise ConfigurationError("MCP_PORT must be an integer.") from exc
    if not 1 <= port <= 65535:
        raise ConfigurationError("MCP_PORT must be between 1 and 65535.")

    host = os.getenv("MCP_HOST", "127.0.0.1").strip()
    if not host:
        raise ConfigurationError("MCP_HOST cannot be empty.")

    return McpSettings(
        api_key=api_key,
        host=host,
        port=port,
        requester_email=os.getenv(
            "MCP_REQUESTER_EMAIL",
            "requester.it@procurement.local",
        ).strip(),
        manager_email=os.getenv(
            "MCP_MANAGER_EMAIL",
            "manager.it@procurement.local",
        ).strip(),
        procurement_officer_email=os.getenv(
            "MCP_PROCUREMENT_OFFICER_EMAIL",
            "officer@procurement.local",
        ).strip(),
    )
