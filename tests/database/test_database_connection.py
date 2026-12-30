from unittest.mock import MagicMock, patch

import pyodbc
import pytest

from procurement_poc.core.config import DatabaseSettings
from procurement_poc.core.exceptions import DatabaseError
from procurement_poc.database.connection import DatabaseConnection


def make_database() -> DatabaseConnection:
    return DatabaseConnection(
        DatabaseSettings(
            server="localhost",
            database="procurement_dummy",
            odbc_driver="ODBC Driver 18 for SQL Server",
            trust_certificate="no",
        )
    )


def test_transaction_commits_and_closes_connection_on_success() -> None:
    connection = MagicMock()
    with patch("procurement_poc.database.connection.pyodbc.connect", return_value=connection):
        with make_database().transaction() as active_connection:
            assert active_connection is connection

    connection.commit.assert_called_once_with()
    connection.rollback.assert_not_called()
    connection.close.assert_called_once_with()


def test_transaction_rolls_back_query_error_and_raises_database_error() -> None:
    connection = MagicMock()
    query_error = pyodbc.ProgrammingError("query failed")
    with patch("procurement_poc.database.connection.pyodbc.connect", return_value=connection):
        with pytest.raises(
            DatabaseError,
            match="The database transaction failed",
        ) as error:
            with make_database().transaction():
                raise query_error

    assert error.value.__cause__ is query_error
    connection.commit.assert_not_called()
    connection.rollback.assert_called_once_with()
    connection.close.assert_called_once_with()


def test_read_connection_wraps_query_error_and_closes_connection() -> None:
    connection = MagicMock()
    query_error = pyodbc.ProgrammingError("query failed")
    with patch("procurement_poc.database.connection.pyodbc.connect", return_value=connection):
        with pytest.raises(DatabaseError, match="Database operation failed"):
            with make_database().connect():
                raise query_error

    connection.close.assert_called_once_with()
