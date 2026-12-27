USE [procurement_dummy];
GO

IF EXISTS (
    SELECT RequisitionId
    FROM dbo.PurchaseOrders
    GROUP BY RequisitionId
    HAVING COUNT(*) > 1
)
BEGIN
    ;THROW 50001,
        'Cannot enforce one purchase order per requisition: duplicate orders exist.',
        1;
END;
GO

IF NOT EXISTS (
    SELECT 1
    FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.PurchaseOrders')
      AND name = N'UX_PurchaseOrders_RequisitionId'
)
BEGIN
    CREATE UNIQUE INDEX UX_PurchaseOrders_RequisitionId
        ON dbo.PurchaseOrders (RequisitionId);
END;
GO
