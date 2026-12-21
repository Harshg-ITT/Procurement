from contextlib import contextmanager
from collections.abc import Iterator

import pyodbc

from procurement_poc.config import DatabaseSettings
from procurement_poc.exceptions import DatabaseError


class DatabaseConnection:
    def __init__(self, settings: DatabaseSettings) -> None:
        self._settings = settings

    @contextmanager
    def connect(self) -> Iterator[pyodbc.Connection]:
        try:
            connection = pyodbc.connect(
                self._settings.connection_string,
                timeout=5,
            )
        except pyodbc.Error as exc:
            raise DatabaseError(
                f"Unable to connect to SQL Server database "
                f"{self._settings.database}."
            ) from exc

        try:
            yield connection
        finally:
            connection.close()
