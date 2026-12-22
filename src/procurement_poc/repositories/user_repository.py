import pyodbc

from procurement_poc.models.user import (
    MANAGER_ROLE,
    REQUESTER_ROLE,
    Requester,
)


class UserRepository:
    def get_active_requester(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> Requester | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Users.UserId, Users.DepartmentId
            FROM dbo.Users AS Users
            INNER JOIN dbo.Roles AS Roles ON Roles.RoleId = Users.RoleId
            WHERE Users.UserId = ?
              AND Users.IsActive = 1
              AND Roles.RoleName = ?
            """,
            user_id,
            REQUESTER_ROLE,
        )
        row = cursor.fetchone()
        cursor.close()
        if row is None:
            return None
        return Requester(user_id=row[0], department_id=row[1])

    def list_active_manager_ids(
        self,
        connection: pyodbc.Connection,
        department_id: int,
    ) -> list[int]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Users.UserId
            FROM dbo.Users AS Users
            INNER JOIN dbo.Roles AS Roles ON Roles.RoleId = Users.RoleId
            WHERE Users.DepartmentId = ?
              AND Users.IsActive = 1
              AND Roles.RoleName = ?
            ORDER BY Users.UserId
            """,
            department_id,
            MANAGER_ROLE,
        )
        manager_ids = [row[0] for row in cursor.fetchall()]
        cursor.close()
        return manager_ids
