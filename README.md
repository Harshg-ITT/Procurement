# Procurement POC

Python, Microsoft SQL Server, MCP and Copilot Studio procurement application.

## Foundation setup

1. Create the `.venv` environment and install dependencies:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and confirm the local SQL Server settings.

3. Test SQL Server connectivity:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -e .
   .\.venv\Scripts\python.exe -m procurement_poc.database_connection
   ```

## Project folders

- `database/` - SQL Server migrations and database documentation
- `src/procurement_poc/` - Configuration, database access and application code
- `src/procurement_poc/database_connection.py` - Foundation connectivity command
- `tests/` - Automated tests

## Requisition workflow foundation

The requisition service currently supports requester-only submission and listing.
Submitting a requisition stores its header and items, writes an audit entry, and
notifies active managers in the requester's department in one SQL transaction.
Invalid input, inactive or unauthorized requesters, and departments without an
active manager are rejected.

## Next steps

The console interface is intentionally deferred. The next implementation phase
is a Python MCP server exposing read-only procurement tools through the service
layer, followed by authenticated and authorized write tools and the Copilot
Studio connection. The MCP server will run on port `1010`; Dev Tunnel setup is
local-only and is not included in this repository.
