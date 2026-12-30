from procurement_poc.core.config import DatabaseSettings
from procurement_poc.core.config import load_database_settings


def test_database_connection_string_uses_windows_authentication() -> None:
    settings = DatabaseSettings(
        server="localhost",
        database="procurement_dummy",
        odbc_driver="ODBC Driver 18 for SQL Server",
        trust_certificate="yes",
    )

    connection_string = settings.connection_string

    assert "DATABASE=procurement_dummy" in connection_string
    assert "Trusted_Connection=yes" in connection_string
    assert "TrustServerCertificate=yes" in connection_string


def test_database_settings_default_to_certificate_validation(
    monkeypatch,
) -> None:
    monkeypatch.setattr("procurement_poc.core.config.load_dotenv", lambda: None)
    monkeypatch.setenv("SQL_SERVER", "localhost")
    monkeypatch.setenv("SQL_DATABASE", "procurement_dummy")
    monkeypatch.setenv("SQL_ODBC_DRIVER", "ODBC Driver 18 for SQL Server")
    monkeypatch.delenv("SQL_TRUST_CERTIFICATE", raising=False)

    settings = load_database_settings()

    assert settings.trust_certificate == "no"
    assert "TrustServerCertificate=no" in settings.connection_string
