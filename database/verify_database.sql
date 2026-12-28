USE [procurement_dummy];
GO

SELECT
    TABLE_NAME,
    TABLE_TYPE
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;

SELECT
    (SELECT COUNT(*) FROM dbo.Departments) AS DepartmentCount,
    (SELECT COUNT(*) FROM dbo.Roles) AS RoleCount,
    (SELECT COUNT(*) FROM dbo.Users) AS UserCount,
    (SELECT COUNT(*) FROM dbo.Suppliers) AS SupplierCount;
GO
