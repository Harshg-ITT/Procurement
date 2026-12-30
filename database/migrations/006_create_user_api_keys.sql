USE [procurement_dummy];
GO
SET ANSI_NULLS ON;
GO
SET QUOTED_IDENTIFIER ON;
GO

-- Only SHA-256 hashes are stored; the key itself is shown once when issued.
IF OBJECT_ID(N'dbo.UserApiKeys', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserApiKeys (
        UserApiKeyId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_UserApiKeys PRIMARY KEY,
        UserId INT NOT NULL,
        KeyHash BINARY(32) NOT NULL
            CONSTRAINT UQ_UserApiKeys_KeyHash UNIQUE,
        CreatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_UserApiKeys_CreatedAt DEFAULT (SYSUTCDATETIME()),
        RevokedAt DATETIME2 NULL,
        CONSTRAINT FK_UserApiKeys_User FOREIGN KEY (UserId)
            REFERENCES dbo.Users (UserId)
    );
END;
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.UserApiKeys')
      AND name = N'UX_UserApiKeys_ActiveUser'
)
BEGIN
    CREATE UNIQUE INDEX UX_UserApiKeys_ActiveUser
        ON dbo.UserApiKeys (UserId)
        WHERE RevokedAt IS NULL;
END;
GO
