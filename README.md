# Procurement POC

Python, Microsoft SQL Server, FastMCP and Copilot Studio procurement
application.

## Project structure

- `database/` - SQL Server migrations and database documentation
- `diagrams/` - rendered procurement diagrams (PNG)
- `src/procurement_poc/` - configuration, repositories, services and MCP server
- `tests/` - automated unit and integration-boundary tests

## Local setup

1. Create the virtual environment and install dependencies:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e .
   ```

2. Copy `.env.example` to `.env`. Set the SQL Server connection values and
   configure a private `MCP_API_KEY` with at least 32 characters. Generate a
   key locally if needed:

   ```powershell
   .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Put the generated value only in the local `.env` and Copilot Studio's
   connection configuration. Do not commit or paste it into chat.

3. Confirm SQL Server is running and the `procurement_dummy` database and its
   migrations are available. See [database/README_DB.md](database/README_DB.md).
   Test connectivity:

   ```powershell
   .\.venv\Scripts\python.exe -m procurement_poc.database_connection
   ```

## MCP server

The server exposes 13 workflow tools for requisitions, manager approvals,
purchase orders and goods receipts. It uses configured demo identities and
checks each operation against the corresponding requester, manager or
procurement-officer role. The API key authenticates the MCP connection; it
does not identify the signed-in Copilot user. Every call uses the configured
demo actor for that role, and callers cannot supply an actor ID. This is
demo-only identity mapping, not per-employee authentication. A production
deployment must validate the signed-in user's token and map its verified
identity to an active database user before enabling user-specific actions.

Start the server from the repository root:

```powershell
.\.venv\Scripts\python.exe -m procurement_poc.mcp_server
```

By default, Uvicorn listens on `127.0.0.1:1010`. The unauthenticated health
check is `http://127.0.0.1:1010/health`. All MCP requests require the
`X-API-Key` header and use FastMCP Streamable HTTP at `/mcp`.

Only after the local health check succeeds, expose port `1010` through the
dedicated Procurement Dev Tunnel. The executable is kept under `devtunnel/`
(it is intentionally not committed). Sign in and create/configure the tunnel
once:

```powershell
$devtunnel = ".\devtunnel\devtunnel.exe"
& $devtunnel user login
& $devtunnel create procurement-poc-mcp --allow-anonymous `
  --description "Procurement MCP POC"
$tunnelId = "procurement-poc-mcp.inc1"
& $devtunnel port create $tunnelId -p 1010 --protocol http
```

The tunnel is separate from other Dev Tunnels. For each run, start Uvicorn as
above, then host this same configured tunnel in another terminal:

```powershell
$devtunnel = ".\devtunnel\devtunnel.exe"
$tunnelId = "procurement-poc-mcp.inc1"
& $devtunnel host $tunnelId
```

Do not repeat `create` or `port create` when restarting the host. Configure
the Copilot Studio MCP connection with the tunnel HTTPS URL ending in `/mcp`
and the `X-API-Key` header. The tunnel port allows anonymous network access,
so keep the API key private and share the endpoint only with trusted testers.
`SQL_TRUST_CERTIFICATE` defaults to `no`; set it to `yes` in `.env` only for
local SQL Server certificates that are not trusted by the machine.

Suggested end-to-end sequence:

1. Submit a requisition as the configured requester.
2. List and approve it as the configured manager.
3. List approved requisitions and suppliers, then create a purchase order as
   the configured procurement officer.
4. Explicitly mark the purchase order as sent.
5. Record one or more receipts without exceeding the ordered quantities.

The database, tunnel and Copilot Studio connection must be available to run
this end-to-end scenario. Automated tests use mocks and do not require SQL
Server.
