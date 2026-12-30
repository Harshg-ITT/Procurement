from dataclasses import dataclass, field
import os

from dotenv import load_dotenv

from procurement_poc.core.exceptions import ConfigurationError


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
    host: str
    port: int


@dataclass(frozen=True)
class EmailSettings:
    host: str
    port: int
    username: str
    password: str = field(repr=False)
    sender: str
    public_base_url: str
    link_secret: str = field(repr=False)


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
        trust_certificate=os.getenv("SQL_TRUST_CERTIFICATE", "no"),
    )


def load_mcp_settings() -> McpSettings:
    load_dotenv()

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

    return McpSettings(host=host, port=port)


def load_email_settings() -> EmailSettings | None:
    """Return email settings, or None while no SMTP password is configured."""
    load_dotenv()

    # Google displays app passwords in groups separated by spaces.
    password = os.getenv("SMTP_PASSWORD", "").replace(" ", "")
    if not password:
        return None

    names = (
        "SMTP_HOST",
        "SMTP_USERNAME",
        "PUBLIC_BASE_URL",
        "APPROVAL_LINK_SECRET",
    )
    values = {name: os.getenv(name, "").strip() for name in names}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ConfigurationError(
            "Missing email configuration: " + ", ".join(missing)
        )
    if len(values["APPROVAL_LINK_SECRET"]) < 32:
        raise ConfigurationError(
            "APPROVAL_LINK_SECRET must contain at least 32 characters."
        )
    if not values["PUBLIC_BASE_URL"].startswith("https://"):
        raise ConfigurationError("PUBLIC_BASE_URL must start with https://.")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as exc:
        raise ConfigurationError("SMTP_PORT must be an integer.") from exc

    return EmailSettings(
        host=values["SMTP_HOST"],
        port=port,
        username=values["SMTP_USERNAME"],
        password=password,
        sender=os.getenv("SMTP_SENDER", "").strip() or values["SMTP_USERNAME"],
        public_base_url=values["PUBLIC_BASE_URL"],
        link_secret=values["APPROVAL_LINK_SECRET"],
    )
