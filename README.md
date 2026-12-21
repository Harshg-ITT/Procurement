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
- `devtunnel/` - Local public-tunnel executable and instructions
- `clean_code/` - Python clean-code coding guidelines
