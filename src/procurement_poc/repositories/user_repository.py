import pyodbc

from procurement_poc.models.user import (
    MANAGER_ROLE,
    PROCUREMENT_OFFICER_ROLE,
    REQUESTER_ROLE,
    ManagerContact,
    Requester,
)


class UserRepository:
    def get_user_id_by_email(
        self,
        connection: pyodbc.Connection,
        email: str,
        active_only: bool = False,
    ) -> int | None:
        query = "SELECT UserId FROM dbo.Users WHERE Email = ?"
        if active_only:
            query += " AND IsActive = 1"
        cursor = connection.cursor()
        cursor.execute(query, email)
        row = cursor.fetchone()
        cursor.close()
        return None if row is None else row[0]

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

    def list_active_manager_contacts(
        self,
        connection: pyodbc.Connection,
        department_id: int,
    ) -> list[ManagerContact]:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Users.UserId, Users.FullName, Users.Email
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
        contacts = [
            ManagerContact(user_id=row[0], full_name=row[1], email=row[2])
            for row in cursor.fetchall()
        ]
        cursor.close()
        return contacts

    def is_active_manager_for_department(
        self,
        connection: pyodbc.Connection,
        user_id: int,
        department_id: int,
    ) -> bool:
        return self._has_active_role(
            connection,
            user_id,
            MANAGER_ROLE,
            department_id,
        )

    def get_active_manager_department(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> int | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Users.DepartmentId
            FROM dbo.Users AS Users
            INNER JOIN dbo.Roles AS Roles ON Roles.RoleId = Users.RoleId
            WHERE Users.UserId = ?
              AND Users.IsActive = 1
              AND Roles.RoleName = ?
            """,
            user_id,
            MANAGER_ROLE,
        )
        row = cursor.fetchone()
        cursor.close()
        return None if row is None else row[0]

    def is_active_procurement_officer(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> bool:
        return self._has_active_role(
            connection,
            user_id,
            PROCUREMENT_OFFICER_ROLE,
        )

    @staticmethod
    def _has_active_role(
        connection: pyodbc.Connection,
        user_id: int,
        role_name: str,
        department_id: int | None = None,
    ) -> bool:
        cursor = connection.cursor()
        query = """
            SELECT 1
            FROM dbo.Users AS Users
            INNER JOIN dbo.Roles AS Roles ON Roles.RoleId = Users.RoleId
            WHERE Users.UserId = ?
              AND Users.IsActive = 1
              AND Roles.RoleName = ?
        """
        parameters: tuple[int | str, ...] = (user_id, role_name)
        if department_id is not None:
            query += " AND Users.DepartmentId = ?"
            parameters += (department_id,)
        cursor.execute(query, *parameters)
        is_authorized = cursor.fetchone() is not None
        cursor.close()
        return is_authorized
