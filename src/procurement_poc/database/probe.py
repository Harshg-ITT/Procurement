from procurement_poc.core.exceptions import DatabaseError
from procurement_poc.database.connection import DatabaseConnection


class DatabaseProbe:
    def __init__(self, connection: DatabaseConnection) -> None:
        self._connection = connection

    def get_status(self) -> dict[str, str | int]:
        with self._connection.connect() as sql_connection:
            cursor = sql_connection.cursor()
            cursor.execute(
                """
                SELECT
                    DB_NAME(),
                    @@SERVERNAME,
                    CAST(SERVERPROPERTY('ProductVersion') AS NVARCHAR(50))
                """
            )
            row = cursor.fetchone()
            cursor.close()

        if row is None:
            raise DatabaseError("SQL Server returned no connectivity status.")

        return {
            "database": row[0],
            "server": row[1],
            "sql_version": row[2],
        }
