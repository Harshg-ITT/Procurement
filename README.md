# Procurement POC

A chat assistant for buying equipment at work. An employee asks for an item,
their manager approves it, and a procurement officer orders it and records the
delivery. Each person can do only the steps that belong to their role.

Built with Python, FastMCP, Microsoft SQL Server and Copilot Studio.

## How it works

```text
User -> Copilot Studio agent -> Dev Tunnel -> MCP server -> SQL Server
```

1. Every user has a personal API key, linked to one row in `dbo.Users`.
2. Copilot Studio sends that key in the `X-API-Key` header of each request.
3. The server finds the user from the key, checks their role and applies the
   business rules.
4. The change is saved together with an audit entry and a notification row.

Users cannot supply or change their identity in chat. On the first message the
agent calls `who_am_i` and shows a welcome that lists the tasks for that role.

## Roles and tools

The server exposes 16 tools. Copilot Studio shows all of them to everyone, and
the server refuses any tool that does not belong to the caller's role.

| Role | Access | Tools |
|---|---|---|
| Everyone | Own profile and welcome message | `who_am_i` |
| Requester | Own requisitions only | `submit_requisition`, `list_my_requisitions`, `get_my_requisition`, `cancel_requisition` |
| Manager | Pending requisitions in their department | `list_pending_requisitions`, `approve_requisition`, `reject_requisition` |
| Procurement Officer | Approved requisitions, suppliers, orders and deliveries | `list_approved_requisitions`, `list_active_suppliers`, `create_purchase_order`, `list_purchase_orders`, `get_purchase_order`, `mark_purchase_order_sent`, `cancel_purchase_order`, `record_goods_receipt` |
| Administrator | No procurement actions | None |

A requisition moves through these stages: Submitted, Approved, Purchase Order
Created, Sent, Partially Received and Completed. It can also be Rejected or
Cancelled. Each requisition can have only one purchase order.

## Project structure

```text
database/                SQL Server migrations and database documentation
diagrams/                Rendered procurement diagrams (PNG)
docs/                    Copilot Studio setup and agent instructions
src/procurement_poc/
  mcp_server.py          Starts the MCP server
  api_key_admin.py       Command to issue or revoke user keys
  database_connection.py Command to test the database connection
  core/                  Configuration and shared exceptions
  database/              SQL Server connection handling
  auth/                  API key check and signed approval links
  tools/                 MCP tools, grouped by business area
  services/              Business rules and permissions
  repositories/          SQL queries
  models/                Data structures and validation
  email_approvals/       Email sending and the approval page
tests/                   Automated tests, grouped like the source folders
```

A request passes through `auth`, `tools`, `services` and `repositories`, in
that order, before it reaches SQL Server.

## Local setup

You need Windows, Python 3.12 or later, SQL Server and ODBC Driver 18 for SQL
Server. Run all commands from the repository root.

1. Create the virtual environment and install the project:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```

2. Copy `.env.example` to `.env` and set the SQL Server values. Set
   `SQL_TRUST_CERTIFICATE` to `yes` only for a local SQL Server certificate
   that the machine does not trust.

3. Create the database by running the migrations in the order given in
   [database/README_DB.md](database/README_DB.md), then test the connection:

   ```powershell
   .\.venv\Scripts\python.exe -m procurement_poc.database_connection
   ```

4. Issue a key for each user, as described below.

## User keys

```powershell
.\.venv\Scripts\python.exe -m procurement_poc.api_key_admin issue requester.it@procurement.local
.\.venv\Scripts\python.exe -m procurement_poc.api_key_admin revoke requester.it@procurement.local
```

The key is shown once and only its SHA-256 hash is stored in `dbo.UserApiKeys`.
Issuing a new key revokes the user's previous one.

A key identifies whoever holds it. Send it privately to its owner, never share
it and never commit it. This is weaker than single sign-on, which needs an
identity provider such as Microsoft Entra ID.

### Add a user

There is no command for adding users. Insert the user in SQL Server, then issue
a key for the same email:

```sql
INSERT INTO dbo.Users (FullName, Email, PasswordHash, DepartmentId, RoleId)
SELECT N'Full Name', N'person@company.com', 0x00,
       Departments.DepartmentId, Roles.RoleId
FROM dbo.Departments AS Departments
CROSS JOIN dbo.Roles AS Roles
WHERE Departments.DepartmentName = N'Information Technology'
  AND Roles.RoleName = N'Requester';
```

`PasswordHash` is required by the table but is not used for sign-in. A
requester's department needs an active manager, or submissions are refused.
The seed data has managers only for Information Technology and Finance.

## Run the server

1. Start the server and leave the terminal open:

   ```powershell
   .\.venv\Scripts\python.exe -m procurement_poc.mcp_server
   ```

   It listens on `127.0.0.1:1010` by default. Check that
   `http://127.0.0.1:1010/health` returns `{"status":"ok"}`.

2. In a second terminal, host the Dev Tunnel:

   ```powershell
   .\devtunnel\devtunnel.exe host procurement-poc-mcp.inc1
   ```

   Open the tunnel's HTTPS address followed by `/health` to check it.

The MCP endpoint is the tunnel's HTTPS address followed by `/mcp`. Both
terminals must stay open while anyone uses the agent. Restart the server after
any code or `.env` change.

### Create the tunnel (first time only)

`devtunnel.exe` is kept in `devtunnel/` and is not committed.

```powershell
$devtunnel = ".\devtunnel\devtunnel.exe"
& $devtunnel user login
& $devtunnel create procurement-poc-mcp --allow-anonymous `
  --description "Procurement MCP POC"
& $devtunnel port create procurement-poc-mcp.inc1 -p 1010 --protocol http
```

The suffix `.inc1` depends on the region, so use the tunnel ID that `create`
prints. The tunnel accepts anonymous network connections. The server still
requires a valid key for MCP requests, and a signed link for approval pages.

## Connect Copilot Studio

Follow [docs/copilot_studio_setup.md](docs/copilot_studio_setup.md) for the
connection, the agent instructions and a test for each role.

## Email approvals

This feature is built but stays off while `SMTP_PASSWORD` is empty. It has been
covered by automated tests only and has not yet sent a real email. Until it is
enabled, managers approve in chat.

To enable it, set the `SMTP_*`, `PUBLIC_BASE_URL` and `APPROVAL_LINK_SECRET`
values in `.env` and restart the server. The mail server must allow password
sign-in (SMTP AUTH) with STARTTLS.

1. A new requisition emails each manager in the department a personal signed
   link, valid for 7 days.
2. The link opens a page where the manager approves or rejects with a comment.
3. The server checks the manager's role and department again before saving. A
   requisition can be decided only once.
4. The requester is emailed the result.

Whoever holds a link can use it, so managers must not forward it. Addresses
ending in `.local` are skipped, so set real addresses in `dbo.Users`. Sending
problems are written to the server log and never block a request.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The tests use mocks and need neither SQL Server nor a tunnel. They check every
tool against every role, including the refusals.

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| 401 error in chat | The key is wrong or revoked, or the chat uses an old connection. Reconnect with the current key. |
| "This action requires the ... role" | Working as intended: the user's role does not allow that tool. |
| A new tool is missing in chat | Remove the tool from the agent, add it again, save and start a new chat. |
| "Who am I?" shows the wrong person | Preview remembers the first connection used. See the setup guide. |
| "No active manager is assigned" | The requester's department has no active manager. |
| No approval email | Email is off, the address ends in `.local`, or the server log shows "Unable to send". |

## Files that are not committed

`.env`, `procurement_api_keys*`, `Procurement_Project_Guide.pdf` and
`devtunnel/` are listed in `.gitignore`.
