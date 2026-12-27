from procurement_poc.config import DatabaseSettings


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
