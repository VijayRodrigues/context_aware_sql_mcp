# Context-Aware SQL MCP Server

A locally runnable, read-only SQL Server assistant using synthetic context, MCP tools, SQL validation, privacy protection and a Streamlit interface.

This project will use synthetic local data for AI context and SQL generation, execute validated read-only SQL against the original SQL Server database, and protect actual results before any future AI interpretation. The original database is never modified.

## Architecture

See [docs/architecture.md](docs/architecture.md). The original SQL Server is never modified. Synthetic Parquet data is used for context; actual validated queries run against SQL Server; protected results are used for AI interpretation.

## Setup

Create and activate a virtual environment, then install dependencies:

Prerequisites: Windows, Python 3.12+, SQL Server access, and a compatible SQL Server ODBC driver. Driver 18 is preferred; Driver 17 is supported as a fallback.

```cmd
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
copy .env.example .env
```

Set `OPENAI_API_KEY`, `OPENAI_MODEL=gpt-6-luna`, and the local SQL settings in `.env`. For this local SQL Server certificate setup, use `SQL_TRUST_SERVER_CERTIFICATE=true` only when explicitly accepted.

Generate synthetic data:

```cmd
set "SQL_TRUST_SERVER_CERTIFICATE=true"
python generate_synthetic.py
```

Run tests:

```cmd
python -m pytest -q
```

Run the application:

```cmd
python -m streamlit run app.py
```

Open `http://localhost:8501`.

Run the MCP server separately when an MCP client is configured:

```cmd
python run_mcp_server.py
```
