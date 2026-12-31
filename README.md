# Context-Aware SQL MCP Server

Stage 1 foundation for a read-only, context-aware SQL Server MCP application.

This project will use synthetic local data for AI context and SQL generation, execute validated read-only SQL against the original SQL Server database, and protect actual results before any future AI interpretation. The original database is never modified.

## Stage 1

The foundation currently provides environment configuration, automatic SQL Server ODBC driver selection, Windows Integrated Authentication connection handling, connection testing, and metadata discovery for tables, columns, primary keys, foreign keys, and views.

Prerequisites: Windows, Python 3.12+, SQL Server access, and a compatible SQL Server ODBC driver. Driver 18 is preferred; Driver 17 is supported as a fallback.

```cmd
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
copy .env.example .env
py -m pytest -q
```

The application does not yet generate synthetic data, expose MCP tools, call OpenAI, or provide the Streamlit UI. Those are intentionally deferred to later stages.
