USE [procurement_dummy];
GO
SET ANSI_NULLS ON;
GO
SET QUOTED_IDENTIFIER ON;
GO

SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

IF OBJECT_ID(N'dbo.Approvals', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Departments (
        DepartmentId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Departments PRIMARY KEY,
        DepartmentName NVARCHAR(100) NOT NULL
            CONSTRAINT UQ_Departments_Name UNIQUE,
        IsActive BIT NOT NULL
            CONSTRAINT DF_Departments_IsActive DEFAULT (1)
    );

    CREATE TABLE dbo.Roles (
        RoleId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Roles PRIMARY KEY,
        RoleName NVARCHAR(50) NOT NULL
            CONSTRAINT UQ_Roles_Name UNIQUE
    );

    CREATE TABLE dbo.Users (
        UserId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Users PRIMARY KEY,
        FullName NVARCHAR(150) NOT NULL,
        Email NVARCHAR(250) NOT NULL
            CONSTRAINT UQ_Users_Email UNIQUE,
        PasswordHash VARBINARY(255) NOT NULL,
        DepartmentId INT NOT NULL,
        RoleId INT NOT NULL,
        IsActive BIT NOT NULL
            CONSTRAINT DF_Users_IsActive DEFAULT (1),
        CreatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_Users_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_Users_Department FOREIGN KEY (DepartmentId)
            REFERENCES dbo.Departments (DepartmentId),
        CONSTRAINT FK_Users_Role FOREIGN KEY (RoleId)
            REFERENCES dbo.Roles (RoleId)
    );

    CREATE TABLE dbo.Suppliers (
        SupplierId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Suppliers PRIMARY KEY,
        SupplierName NVARCHAR(150) NOT NULL,
        ContactPerson NVARCHAR(150) NULL,
        Email NVARCHAR(250) NULL,
        Phone NVARCHAR(50) NULL,
        Address NVARCHAR(500) NULL,
        IsActive BIT NOT NULL
            CONSTRAINT DF_Suppliers_IsActive DEFAULT (1),
        CreatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_Suppliers_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT UQ_Suppliers_Name UNIQUE (SupplierName)
    );

    CREATE TABLE dbo.PurchaseRequisitions (
        RequisitionId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_PurchaseRequisitions PRIMARY KEY,
        RequesterId INT NOT NULL,
        DepartmentId INT NOT NULL,
        Justification NVARCHAR(1000) NOT NULL,
        Status NVARCHAR(30) NOT NULL
            CONSTRAINT DF_PurchaseRequisitions_Status DEFAULT ('Submitted'),
        SubmittedAt DATETIME2 NOT NULL
            CONSTRAINT DF_PurchaseRequisitions_SubmittedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_PurchaseRequisitions_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_PurchaseRequisitions_Requester FOREIGN KEY (RequesterId)
            REFERENCES dbo.Users (UserId),
        CONSTRAINT FK_PurchaseRequisitions_Department FOREIGN KEY (DepartmentId)
            REFERENCES dbo.Departments (DepartmentId),
        CONSTRAINT CK_PurchaseRequisitions_Status CHECK (
            Status IN ('Submitted', 'Approved', 'Rejected', 'Cancelled')
        )
    );

    CREATE TABLE dbo.RequisitionItems (
        RequisitionItemId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_RequisitionItems PRIMARY KEY,
        RequisitionId INT NOT NULL,
        ItemName NVARCHAR(200) NOT NULL,
        Quantity DECIMAL(18,3) NOT NULL,
        EstimatedUnitPrice DECIMAL(18,2) NOT NULL,
        CONSTRAINT FK_RequisitionItems_Requisition FOREIGN KEY (RequisitionId)
            REFERENCES dbo.PurchaseRequisitions (RequisitionId)
            ON DELETE CASCADE,
        CONSTRAINT CK_RequisitionItems_Quantity CHECK (Quantity > 0),
        CONSTRAINT CK_RequisitionItems_Price CHECK (EstimatedUnitPrice >= 0)
    );

    CREATE TABLE dbo.Approvals (
        ApprovalId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Approvals PRIMARY KEY,
        RequisitionId INT NOT NULL,
        ApproverId INT NOT NULL,
        Decision NVARCHAR(20) NOT NULL,
        Comment NVARCHAR(1000) NULL,
        DecisionAt DATETIME2 NOT NULL
            CONSTRAINT DF_Approvals_DecisionAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_Approvals_Requisition FOREIGN KEY (RequisitionId)
            REFERENCES dbo.PurchaseRequisitions (RequisitionId),
        CONSTRAINT FK_Approvals_Approver FOREIGN KEY (ApproverId)
            REFERENCES dbo.Users (UserId),
        CONSTRAINT CK_Approvals_Decision CHECK (Decision IN ('Approved', 'Rejected')),
        CONSTRAINT UQ_Approvals_Requisition UNIQUE (RequisitionId)
    );

    CREATE TABLE dbo.PurchaseOrders (
        PurchaseOrderId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_PurchaseOrders PRIMARY KEY,
        PurchaseOrderNumber NVARCHAR(30) NOT NULL
            CONSTRAINT UQ_PurchaseOrders_Number UNIQUE,
        RequisitionId INT NOT NULL,
        SupplierId INT NOT NULL,
        OrderDate DATETIME2 NOT NULL
            CONSTRAINT DF_PurchaseOrders_OrderDate DEFAULT (SYSUTCDATETIME()),
        Status NVARCHAR(30) NOT NULL
            CONSTRAINT DF_PurchaseOrders_Status DEFAULT ('Created'),
        CreatedBy INT NOT NULL,
        UpdatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_PurchaseOrders_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_PurchaseOrders_Requisition FOREIGN KEY (RequisitionId)
            REFERENCES dbo.PurchaseRequisitions (RequisitionId),
        CONSTRAINT FK_PurchaseOrders_Supplier FOREIGN KEY (SupplierId)
            REFERENCES dbo.Suppliers (SupplierId),
        CONSTRAINT FK_PurchaseOrders_Creator FOREIGN KEY (CreatedBy)
            REFERENCES dbo.Users (UserId),
        CONSTRAINT CK_PurchaseOrders_Status CHECK (
            Status IN ('Created', 'Sent', 'Partially Received', 'Completed', 'Cancelled')
        )
    );

    CREATE TABLE dbo.PurchaseOrderItems (
        PurchaseOrderItemId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_PurchaseOrderItems PRIMARY KEY,
        PurchaseOrderId INT NOT NULL,
        ItemName NVARCHAR(200) NOT NULL,
        OrderedQuantity DECIMAL(18,3) NOT NULL,
        UnitPrice DECIMAL(18,2) NOT NULL,
        LineTotal AS (CONVERT(DECIMAL(18,2), OrderedQuantity * UnitPrice)) PERSISTED,
        CONSTRAINT FK_PurchaseOrderItems_Order FOREIGN KEY (PurchaseOrderId)
            REFERENCES dbo.PurchaseOrders (PurchaseOrderId)
            ON DELETE CASCADE,
        CONSTRAINT CK_PurchaseOrderItems_Quantity CHECK (OrderedQuantity > 0),
        CONSTRAINT CK_PurchaseOrderItems_Price CHECK (UnitPrice >= 0)
    );

    CREATE TABLE dbo.GoodsReceipts (
        GoodsReceiptId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_GoodsReceipts PRIMARY KEY,
        PurchaseOrderId INT NOT NULL,
        ReceivedDate DATE NOT NULL,
        RecordedBy INT NOT NULL,
        CreatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_GoodsReceipts_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_GoodsReceipts_Order FOREIGN KEY (PurchaseOrderId)
            REFERENCES dbo.PurchaseOrders (PurchaseOrderId),
        CONSTRAINT FK_GoodsReceipts_Recorder FOREIGN KEY (RecordedBy)
            REFERENCES dbo.Users (UserId)
    );

    CREATE TABLE dbo.GoodsReceiptItems (
        GoodsReceiptItemId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_GoodsReceiptItems PRIMARY KEY,
        GoodsReceiptId INT NOT NULL,
        PurchaseOrderItemId INT NOT NULL,
        ReceivedQuantity DECIMAL(18,3) NOT NULL,
        CONSTRAINT FK_GoodsReceiptItems_Receipt FOREIGN KEY (GoodsReceiptId)
            REFERENCES dbo.GoodsReceipts (GoodsReceiptId)
            ON DELETE CASCADE,
        CONSTRAINT FK_GoodsReceiptItems_OrderItem FOREIGN KEY (PurchaseOrderItemId)
            REFERENCES dbo.PurchaseOrderItems (PurchaseOrderItemId),
        CONSTRAINT CK_GoodsReceiptItems_Quantity CHECK (ReceivedQuantity > 0)
    );

    CREATE TABLE dbo.AuditLogs (
        AuditLogId BIGINT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_AuditLogs PRIMARY KEY,
        ActingUserId INT NULL,
        ActionName NVARCHAR(100) NOT NULL,
        RecordReference NVARCHAR(100) NOT NULL,
        Details NVARCHAR(1000) NULL,
        ActionAt DATETIME2 NOT NULL
            CONSTRAINT DF_AuditLogs_ActionAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_AuditLogs_User FOREIGN KEY (ActingUserId)
            REFERENCES dbo.Users (UserId)
    );

    CREATE TABLE dbo.Notifications (
        NotificationId INT IDENTITY(1,1) NOT NULL
            CONSTRAINT PK_Notifications PRIMARY KEY,
        RecipientUserId INT NOT NULL,
        Message NVARCHAR(500) NOT NULL,
        IsRead BIT NOT NULL
            CONSTRAINT DF_Notifications_IsRead DEFAULT (0),
        CreatedAt DATETIME2 NOT NULL
            CONSTRAINT DF_Notifications_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_Notifications_User FOREIGN KEY (RecipientUserId)
            REFERENCES dbo.Users (UserId)
    );

    CREATE INDEX IX_Users_Department ON dbo.Users (DepartmentId);
    CREATE INDEX IX_PurchaseRequisitions_Status ON dbo.PurchaseRequisitions (Status);
    CREATE INDEX IX_PurchaseRequisitions_Requester ON dbo.PurchaseRequisitions (RequesterId);
    CREATE INDEX IX_PurchaseOrders_Status ON dbo.PurchaseOrders (Status);
    CREATE INDEX IX_PurchaseOrders_Supplier ON dbo.PurchaseOrders (SupplierId);
    CREATE INDEX IX_GoodsReceipts_PurchaseOrder ON dbo.GoodsReceipts (PurchaseOrderId);
    CREATE INDEX IX_AuditLogs_ActionAt ON dbo.AuditLogs (ActionAt DESC);
END;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
