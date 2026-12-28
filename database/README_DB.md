# Procurement Dummy Database

The POC database is named `procurement_dummy`. It runs on Microsoft SQL Server
and uses Windows authentication for local development.

## Current state

The database contains all 13 application tables, but it is not fully empty:

| Table | Purpose | Current rows |
|---|---|---:|
| Departments | Department master data | 4 |
| Roles | Application role master data | 4 |
| Users | Employee accounts and role assignment | 6 |
| Suppliers | Supplier master data | 3 |
| PurchaseRequisitions | Requisition headers | 0 |
| RequisitionItems | Requisition line items | 0 |
| Approvals | Approval decisions | 0 |
| PurchaseOrders | Purchase order headers | 0 |
| PurchaseOrderItems | Purchase order line items | 0 |
| GoodsReceipts | Goods receipt headers | 0 |
| GoodsReceiptItems | Received quantities by PO line | 0 |
| AuditLogs | User actions and record history | 0 |
| Notifications | Console and future notification records | 0 |

Reference data and users are seeded. Procurement workflow tables are empty
and ready for POC transactions.

## Table relationships

- `Users.DepartmentId` -> `Departments.DepartmentId`
- `Users.RoleId` -> `Roles.RoleId`
- `PurchaseRequisitions.RequesterId` -> `Users.UserId`
- `PurchaseRequisitions.DepartmentId` -> `Departments.DepartmentId`
- `RequisitionItems.RequisitionId` -> `PurchaseRequisitions.RequisitionId`
- `Approvals.RequisitionId` -> `PurchaseRequisitions.RequisitionId`
- `Approvals.ApproverId` -> `Users.UserId`
- `PurchaseOrders.RequisitionId` -> `PurchaseRequisitions.RequisitionId`
- `PurchaseOrders.SupplierId` -> `Suppliers.SupplierId`
- `PurchaseOrders.CreatedBy` -> `Users.UserId`
- `PurchaseOrderItems.PurchaseOrderId` -> `PurchaseOrders.PurchaseOrderId`
- `GoodsReceipts.PurchaseOrderId` -> `PurchaseOrders.PurchaseOrderId`
- `GoodsReceipts.RecordedBy` -> `Users.UserId`
- `GoodsReceiptItems.GoodsReceiptId` -> `GoodsReceipts.GoodsReceiptId`
- `GoodsReceiptItems.PurchaseOrderItemId` ->
  `PurchaseOrderItems.PurchaseOrderItemId`
- `AuditLogs.ActingUserId` -> `Users.UserId`
- `Notifications.RecipientUserId` -> `Users.UserId`

Primary keys, foreign keys, unique constraints, check constraints and indexes
are included. Requisition items and PO items are deleted by cascade when their
parent is deleted.

## Seeded reference data

### Departments

- Information Technology
- Finance
- Human Resources
- Operations

### Roles

- Requester
- Manager
- Procurement Officer
- Administrator

### Suppliers

- TechSource Supplies
- OfficePro Stationery
- SafeCart Office Furniture

### Demo users

All demo accounts use password `Demo@123`.
Their seeded hashes use a per-user random salt and scrypt (N=16384, r=8,
p=1). The binary value is version byte `01`, 16 salt bytes, and 32 derived
key bytes. No application login currently verifies these hashes; keep demo
credentials out of production and use a supported password-hashing library
before adding authentication.

The Human Resources requester intentionally has no department manager. This
seed case exercises the validation that prevents submitting a requisition
when no active approver is assigned.

| Email | Role |
|---|---|
| `admin@procurement.local` | Administrator |
| `manager.it@procurement.local` | Manager |
| `requester.it@procurement.local` | Requester |
| `manager.finance@procurement.local` | Manager |
| `requester.hr@procurement.local` | Requester |
| `officer@procurement.local` | Procurement Officer |

## Create and seed

Run these files in order:

```powershell
sqlcmd -S localhost -E -C -i "database/migrations/001_create_database.sql"
sqlcmd -S localhost -E -C -i "database/migrations/002_create_schema.sql"
sqlcmd -S localhost -E -C -i "database/migrations/005_widen_password_hash.sql"
sqlcmd -S localhost -E -C -i "database/migrations/003_seed_demo_data.sql"
sqlcmd -S localhost -E -C -i "database/migrations/004_enforce_one_po_per_requisition.sql"
```

Verify:

```powershell
sqlcmd -S localhost -E -C -i "database/verify_database.sql"
```

## Reset behavior

Recreating `procurement_dummy` removes all transactions and audit history.
Re-run `003_seed_demo_data.sql` afterward to restore the demo users and
suppliers.
