# Procurement Dummy Database

The POC database is named `procurement_dummy`. It runs on Microsoft SQL Server
and uses Windows authentication for local development.

## Tables

The database has 14 application tables. The row counts are those of a newly
created and seeded database:

| Table | Purpose | Rows after seeding |
|---|---|---:|
| Departments | Department master data | 4 |
| Roles | Application role master data | 4 |
| Users | Employee accounts and role assignment | 6 |
| UserApiKeys | Hashed personal API keys, one active per user | 0 |
| Suppliers | Supplier master data | 3 |
| PurchaseRequisitions | Requisition headers | 0 |
| RequisitionItems | Requisition line items | 0 |
| Approvals | Approval decisions | 0 |
| PurchaseOrders | Purchase order headers | 0 |
| PurchaseOrderItems | Purchase order line items | 0 |
| GoodsReceipts | Goods receipt headers | 0 |
| GoodsReceiptItems | Received quantities by PO line | 0 |
| AuditLogs | User actions and record history | 0 |
| Notifications | Messages saved for managers and requesters | 0 |

Only reference data and demo users are seeded. API keys are issued separately,
as described in the [README](../README.md).

## Table relationships

- `Users.DepartmentId` -> `Departments.DepartmentId`
- `Users.RoleId` -> `Roles.RoleId`
- `UserApiKeys.UserId` -> `Users.UserId`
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
key bytes. The application does not use these passwords: users are
identified by the personal API keys in `UserApiKeys`. Keep demo credentials out
of production.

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
sqlcmd -S localhost -E -C -i "database/migrations/006_create_user_api_keys.sql"
```

Verify:

```powershell
sqlcmd -S localhost -E -C -i "database/verify_database.sql"
```

## Reset behavior

Recreating `procurement_dummy` removes all transactions and audit history.
Run all the scripts above again to restore the demo users and
suppliers, then issue new API keys.

Re-running only the seed script on an existing database keeps its data, but
re-creates any demo user whose email was changed, without an API key. A second
active manager in a department would also receive that department's requests.
