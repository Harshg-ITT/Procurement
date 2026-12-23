import pyodbc


class NotificationRepository:
    def notify_users(
        self,
        connection: pyodbc.Connection,
        recipient_user_ids: list[int],
        message: str,
    ) -> None:
        cursor = connection.cursor()
        cursor.executemany(
            """
            INSERT INTO dbo.Notifications (RecipientUserId, Message)
            VALUES (?, ?)
            """,
            [(recipient_id, message) for recipient_id in recipient_user_ids],
        )
        cursor.close()
