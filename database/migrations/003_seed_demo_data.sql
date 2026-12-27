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
DECLARE @demoPasswordHash VARBINARY(32) =
    HASHBYTES('SHA2_256', CONVERT(NVARCHAR(100), N'Demo@123'));

MERGE dbo.Users AS target
USING (VALUES
    (N'Admin User', N'admin@procurement.local', @demoPasswordHash, @itDepartmentId, N'Administrator'),
    (N'Amit Manager', N'manager.it@procurement.local', @demoPasswordHash, @itDepartmentId, N'Manager'),
    (N'Priya Requester', N'requester.it@procurement.local', @demoPasswordHash, @itDepartmentId, N'Requester'),
    (N'Ravi Finance', N'manager.finance@procurement.local', @demoPasswordHash, @financeDepartmentId, N'Manager'),
    (N'Sana Requester', N'requester.hr@procurement.local', @demoPasswordHash, @hrDepartmentId, N'Requester'),
    (N'Kabir Officer', N'officer@procurement.local', @demoPasswordHash, @financeDepartmentId, N'Procurement Officer')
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
