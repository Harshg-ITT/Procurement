from contextlib import contextmanager
from collections.abc import Iterator

import pyodbc

from procurement_poc.core.config import DatabaseSettings
from procurement_poc.core.exceptions import DatabaseError, ProcurementError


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
        except pyodbc.Error as exc:
            raise DatabaseError(
                f"Database operation failed for "
                f"{self._settings.database}."
            ) from exc
        finally:
            connection.close()

    @contextmanager
    def transaction(self) -> Iterator[pyodbc.Connection]:
        with self.connect() as connection:
            try:
                yield connection
                connection.commit()
            except pyodbc.Error as exc:
                connection.rollback()
                raise DatabaseError("The database transaction failed.") from exc
            except ProcurementError:
                connection.rollback()
                raise
            except Exception:
                connection.rollback()
                raise
