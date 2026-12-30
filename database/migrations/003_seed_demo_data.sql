USE [procurement_dummy];
GO

MERGE dbo.Roles AS target
USING (VALUES
    (N'Requester'),
    (N'Manager'),
    (N'Procurement Officer'),
    (N'Administrator')
) AS source (RoleName)
ON target.RoleName = source.RoleName
WHEN NOT MATCHED THEN INSERT (RoleName) VALUES (source.RoleName);

MERGE dbo.Departments AS target
USING (VALUES
    (N'Information Technology'),
    (N'Finance'),
    (N'Human Resources'),
    (N'Operations')
) AS source (DepartmentName)
ON target.DepartmentName = source.DepartmentName
WHEN NOT MATCHED THEN INSERT (DepartmentName, IsActive)
VALUES (source.DepartmentName, 1);

DECLARE @itDepartmentId INT =
    (SELECT DepartmentId FROM dbo.Departments WHERE DepartmentName = N'Information Technology');
DECLARE @financeDepartmentId INT =
    (SELECT DepartmentId FROM dbo.Departments WHERE DepartmentName = N'Finance');
DECLARE @hrDepartmentId INT =
    (SELECT DepartmentId FROM dbo.Departments WHERE DepartmentName = N'Human Resources');
MERGE dbo.Users AS target
USING (VALUES
    (N'Admin User', N'admin@procurement.local', 0x010b21aeff904662ae3d5f51cbef9a35f2ca76919dba85734185711832aa63f8edbf4d83d33f041a085bd70d8fa4738f4d, @itDepartmentId, N'Administrator'),
    (N'Amit Manager', N'manager.it@procurement.local', 0x01af78ab2a56b69a5076a101c2f39112c970578f10ba0ad60fd58df54d5aab3771a1006c7d495b51cafa72cdc152085d27, @itDepartmentId, N'Manager'),
    (N'Priya Requester', N'requester.it@procurement.local', 0x0173794ba1007ae290ab0f82d52e36cff9064bd70d255d7ee7e2bd059aa98a7b072a0e6e5b09c9f7536fa5a66436acf8ee, @itDepartmentId, N'Requester'),
    (N'Ravi Finance', N'manager.finance@procurement.local', 0x017f972a0f6cc1b188607f414b6522083798bc4ab947b27dfb77ea934e53f9c7c48ca70cb9d087230031486538fc6269db, @financeDepartmentId, N'Manager'),
    -- Intentionally no HR manager is seeded; this exercises the no-approver validation path.
    (N'Sana Requester', N'requester.hr@procurement.local', 0x01c102715fff4c0dc03a70323061d964233b90099655ed16d40d4520f39155ee66721087c40cac32ba4cb23d666f5aaddf, @hrDepartmentId, N'Requester'),
    (N'Kabir Officer', N'officer@procurement.local', 0x010a18db126c60469c229dd8939eec61be54bd295733ff5d97b37ab3f066156f779306a50d017dc5c4c2760a1470de64e3, @financeDepartmentId, N'Procurement Officer')
) AS source (FullName, Email, PasswordHash, DepartmentId, RoleName)
ON target.Email = source.Email
WHEN NOT MATCHED THEN
    INSERT (FullName, Email, PasswordHash, DepartmentId, RoleId, IsActive)
    VALUES (
        source.FullName,
        source.Email,
        source.PasswordHash,
        source.DepartmentId,
        (SELECT RoleId FROM dbo.Roles WHERE RoleName = source.RoleName),
        1
    );

MERGE dbo.Suppliers AS target
USING (VALUES
    (N'TechSource Supplies', N'Neha Shah', N'neha@techsource.example', N'+91-9876500010', N'Pune, India'),
    (N'OfficePro Stationery', N'Vikram Rao', N'vikram@officepro.example', N'+91-9876500011', N'Mumbai, India'),
    (N'SafeCart Office Furniture', N'Meera Nair', N'meera@safecart.example', N'+91-9876500012', N'Bengaluru, India')
) AS source (SupplierName, ContactPerson, Email, Phone, Address)
ON target.SupplierName = source.SupplierName
WHEN NOT MATCHED THEN
    INSERT (SupplierName, ContactPerson, Email, Phone, Address, IsActive)
    VALUES (source.SupplierName, source.ContactPerson, source.Email, source.Phone, source.Address, 1);
GO
