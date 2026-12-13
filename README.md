# SpendFlow — Procurement & Spend Approval Workspace

A no-AI business application operated through Claude using a remote Model Context Protocol (MCP) server.

## Features
- Create, edit, approve and reject purchase requests.
- Spending summary for requested, pending, approved and rejected amounts.
- Vendor, department, requester and priority fields.
- Append-only style audit events for key workflow actions.
- REST API for the web dashboard and MCP tools for Claude.
- Demo seed data on first startup.

## Stack
FastAPI, SQLAlchemy, SQLite for local development (PostgreSQL through `DATABASE_URL` in deployment), MCP Python SDK, HTML/CSS/JavaScript dashboard.

## Run locally (Windows CMD)
```bat
cd path\to\spendflow
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. MCP endpoint: http://127.0.0.1:8000/mcp.

## Claude connection
Deploy the service to a public HTTPS URL, then add a custom connector in Claude using `https://YOUR-DOMAIN/mcp`. The MCP server exposes create, list, get, update, approve, reject and spending-summary tools.

## Environment
- `DATABASE_URL`: PostgreSQL connection string in production. If omitted, local SQLite is used.

## Important production notes
This is an MVP foundation, not a production financial-control system. Before real customer use, add authentication, workspace/tenant isolation, role-based approval policies, CSRF/rate limiting, immutable audit storage, backups, and stronger authorization around approval actions. The current dashboard is a demo workspace and should not be used to approve real purchases.
