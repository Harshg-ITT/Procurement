USE [procurement_dummy];
GO

IF EXISTS (
    SELECT 1
    FROM sys.columns
    WHERE object_id = OBJECT_ID(N'dbo.Users')
      AND name = N'PasswordHash'
      AND max_length < 255
)
BEGIN
    ALTER TABLE dbo.Users
    ALTER COLUMN PasswordHash VARBINARY(255) NOT NULL;
END;

UPDATE Users
SET PasswordHash = Seed.PasswordHash
FROM dbo.Users AS Users
INNER JOIN (VALUES
    (N'admin@procurement.local', 0x010b21aeff904662ae3d5f51cbef9a35f2ca76919dba85734185711832aa63f8edbf4d83d33f041a085bd70d8fa4738f4d),
    (N'manager.it@procurement.local', 0x01af78ab2a56b69a5076a101c2f39112c970578f10ba0ad60fd58df54d5aab3771a1006c7d495b51cafa72cdc152085d27),
    (N'requester.it@procurement.local', 0x0173794ba1007ae290ab0f82d52e36cff9064bd70d255d7ee7e2bd059aa98a7b072a0e6e5b09c9f7536fa5a66436acf8ee),
    (N'manager.finance@procurement.local', 0x017f972a0f6cc1b188607f414b6522083798bc4ab947b27dfb77ea934e53f9c7c48ca70cb9d087230031486538fc6269db),
    (N'requester.hr@procurement.local', 0x01c102715fff4c0dc03a70323061d964233b90099655ed16d40d4520f39155ee66721087c40cac32ba4cb23d666f5aaddf),
    (N'officer@procurement.local', 0x010a18db126c60469c229dd8939eec61be54bd295733ff5d97b37ab3f066156f779306a50d017dc5c4c2760a1470de64e3)
) AS Seed (Email, PasswordHash)
    ON Seed.Email = Users.Email;
GO
