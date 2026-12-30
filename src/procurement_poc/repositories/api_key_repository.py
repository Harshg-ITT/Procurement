import pyodbc

from procurement_poc.models.user import AuthenticatedUser


class ApiKeyRepository:
    def find_active_user(
        self,
        connection: pyodbc.Connection,
        key_hash: bytes,
    ) -> AuthenticatedUser | None:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT Users.UserId,
                   Users.FullName,
                   Users.Email,
                   Roles.RoleName,
                   Departments.DepartmentName
            FROM dbo.UserApiKeys AS ApiKeys
            INNER JOIN dbo.Users AS Users ON Users.UserId = ApiKeys.UserId
            INNER JOIN dbo.Roles AS Roles ON Roles.RoleId = Users.RoleId
            INNER JOIN dbo.Departments AS Departments
                ON Departments.DepartmentId = Users.DepartmentId
            WHERE ApiKeys.KeyHash = ?
              AND ApiKeys.RevokedAt IS NULL
              AND Users.IsActive = 1
            """,
            key_hash,
        )
        row = cursor.fetchone()
        cursor.close()
        if row is None:
            return None
        return AuthenticatedUser(
            user_id=row[0],
            full_name=row[1],
            email=row[2],
            role_name=row[3],
            department_name=row[4],
        )

    def create(
        self,
        connection: pyodbc.Connection,
        user_id: int,
        key_hash: bytes,
    ) -> None:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO dbo.UserApiKeys (UserId, KeyHash) VALUES (?, ?)",
            user_id,
            key_hash,
        )
        cursor.close()

    def revoke_active(
        self,
        connection: pyodbc.Connection,
        user_id: int,
    ) -> bool:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE dbo.UserApiKeys
            SET RevokedAt = SYSUTCDATETIME()
            WHERE UserId = ? AND RevokedAt IS NULL
            """,
            user_id,
        )
        was_revoked = cursor.rowcount > 0
        cursor.close()
        return was_revoked
