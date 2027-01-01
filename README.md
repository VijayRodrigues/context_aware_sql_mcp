# Context-Aware SQL MCP Server

An AI-powered, read-only SQL Server assistant for natural-language questions over a banking database. It combines schema discovery, relationship-aware synthetic data, local Parquet storage, MCP tools, SQL validation, privacy protection, pseudonym restoration and a Streamlit interface.

## What it does

The user asks a question in natural language. The application prepares relevant synthetic context, generates SQL, validates it, executes only approved read-only SQL against the original SQL Server, protects the actual results before AI interpretation, and displays a clear answer with the query and result details.

The original database is never recreated, modified, inserted into, updated or deleted from.

## Data and privacy boundary

| Data | Purpose | Sent to OpenAI? |
|---|---|---:|
| Original schema metadata | Discover real tables, columns and relationships | Relevant metadata only |
| Synthetic Parquet data | Context and SQL generation | Selected synthetic context |
| Original query results | Factual answer source | No, not unprotected |
| Protected query results | AI interpretation | Yes |
| Pseudonym mappings | Local restoration | Never |

Pseudonymisation is not anonymisation. The privacy engine is a configurable risk-reduction layer.

## Architecture

```mermaid
flowchart TD
    User[User question] --> UI[Streamlit UI]
    UI --> Scope[Server, database and table scope]
    Scope --> Agent[OpenAI Agent / SQL provider]
    Agent --> MCP[Local MCP stdio server]
    MCP --> ContextTool[get_relevant_database_context]
    ContextTool --> Synthetic[(Synthetic Parquet data)]
    ContextTool --> Metadata[Schema metadata and relationships]
    Agent --> SQL[Generated T-SQL]
    SQL --> Validator[SQLGlot parser and safety validator]
    Validator -->|Rejected| UI
    Validator -->|Approved SELECT| Executor[Read-only SQL executor]
    Executor --> Source[(Original SQL Server)]
    Source --> Privacy[Python privacy engine]
    Privacy --> Protected[Protected rows]
    Protected --> Interpreter[OpenAI result interpretation]
    Interpreter --> Restore[Local mapping restoration]
    Restore --> UI
```

Current design uses MCP for context retrieval and retains direct Python validation, execution and privacy gates as a reliability and safety boundary.

## Technology stack

- Python 3.12
- SQL Server and `pyodbc`
- Windows Integrated Authentication
- ODBC Driver 17 or 18 for SQL Server
- Official Python MCP SDK
- OpenAI Agents SDK and OpenAI Python client
- SQLGlot with T-SQL parsing
- Faker, pandas, PyArrow and Parquet
- PyYAML
- Streamlit and pytest

## Database configuration

| Setting | Value |
|---|---|
| Server | `LAPTOP-N2QTQTD1` |
| Database | `BankingMCPDemo` |
| Schema | `dbo` |
| Authentication | Windows Integrated Authentication |
| Writes | Not permitted by the application |

The application discovers actual tables, columns, types, primary keys, foreign keys and views through SQL Server metadata.

## Project structure

```text
context_aware_sql_mcp/
├── app.py
├── config.py
├── generate_synthetic.py
├── inspect_context.py
├── health_check.py
├── run_mcp_server.py
├── run_query.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/privacy_policy.yaml
├── data/synthetic/              # Local generated Parquet files
├── docs/architecture.md
├── src/ai/                      # Provider and Agents SDK integration
├── src/context/                 # Relevant context builder
├── src/database/                # Connection and schema discovery
├── src/mcp_server/              # MCP server and tools
├── src/privacy/                 # Policy, mappings and protection
├── src/sql/                     # Validation, execution and workflow
├── src/synthetic/               # Generation, storage and validation
└── tests/unit/                  # Unit tests
```

## Prerequisites and installation

Windows, Python 3.12+, SQL Server access, a compatible ODBC driver and an OpenAI API key are required.

```cmd
cd /d E:\Projects\context_aware_sql_mcp
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
copy .env.example .env
```

The driver detector prefers ODBC Driver 18, then Driver 17, then other installed SQL Server drivers. The current environment uses Driver 17.

## `.env` configuration

```env
SQL_SERVER=LAPTOP-N2QTQTD1
SQL_DATABASE=BankingMCPDemo
SQL_SERVERS=LAPTOP-N2QTQTD1
SQL_DATABASES=BankingMCPDemo
SQL_SCHEMA=dbo
SQL_ENCRYPT=true
SQL_TRUST_SERVER_CERTIFICATE=true
ODBC_DRIVER_PREFERENCE=ODBC Driver 18 for SQL Server
AI_PROVIDER=openai
OPENAI_API_KEY=your_actual_api_key
OPENAI_MODEL=gpt-6-luna
QUERY_TIMEOUT_SECONDS=30
MAX_RESULT_ROWS=1000
SYNTHETIC_DATA_DIR=data/synthetic
PRIVACY_POLICY_PATH=config/privacy_policy.yaml
LOG_LEVEL=INFO
```

`SQL_TRUST_SERVER_CERTIFICATE=true` is an explicit local-development exception for an untrusted local certificate. Use trusted certificate validation in production. Never commit `.env`.

## Synthetic data generation

```cmd
set "SQL_TRUST_SERVER_CERTIFICATE=true"
python generate_synthetic.py
```

The generator extracts every row from all discovered tables, replaces sensitive/text values with synthetic values, remaps primary and foreign keys consistently, preserves NULLs and compatible types, handles the composite `AccountHolder` key, writes Parquet atomically and creates metadata with row counts and schema fingerprint.

## Run the application

```cmd
set "SQL_TRUST_SERVER_CERTIFICATE=true"
python -m streamlit run app.py
```

Open `http://localhost:8501`.

The UI includes server/database/table scope selection, select-all tables, connection status, query progress, SQL display, result details, execution metrics, plain-language explanations, progressive rendering, CSV export and session-only query history.

## Example questions

```text
For every active customer who has one or more loans, show the customer’s full name, total sanctioned loan amount, total amount paid and outstanding amount. Sort by outstanding amount from highest to lowest.
```

```text
Which branches have the highest total account balance, and how many accounts does each branch manage?
```

```text
Find customers who have multiple accounts and unpaid loan payments. Show their name, account count, total account balance, total amount due and total amount paid.
```

## MCP server and tools

```cmd
python run_mcp_server.py
```

The stdio server appears idle because it waits for an MCP client. Available tools are:

- `get_database_summary`
- `list_tables`
- `describe_table`
- `get_table_relationships`
- `get_table_statistics`
- `get_synthetic_data_status`
- `get_relevant_database_context`
- `validate_sql_query`
- `execute_read_query_tool`

The local MCP server is not exposed to the internet.

## SQL validation and security

Only one read-only query is allowed. SQLGlot AST parsing and explicit rules reject `INSERT`, `UPDATE`, `DELETE`, `MERGE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `EXEC`, multiple statements, `SELECT INTO`, external access patterns and unknown tables. Query timeouts, result-row limits and controlled serialization are applied.

For defense in depth, use a dedicated SQL Server principal with only required read permissions. The application does not change Windows permissions.

## Privacy engine

Privacy rules are configured in `config/privacy_policy.yaml` and support `retain`, `pseudonymise`, `redact`, `mask` and `suppress`.

```yaml
allow_restoration: true
columns:
  firstname: pseudonymise
  lastname: pseudonymise
  email: pseudonymise
  phone: redact
  accountnumber: pseudonymise
  amount: retain
  balance: retain
```

Mappings are session-scoped in memory. They are never written to disk, logged, exposed through MCP or sent to OpenAI. Set `allow_restoration: false` to keep pseudonyms in final answers.

## Health check and tests

```cmd
set "SQL_TRUST_SERVER_CERTIFICATE=true"
python health_check.py
python -m pytest -q
```

The health check verifies the ODBC driver, SQL Server, synthetic data, privacy policy, OpenAI configuration and MCP/Agents SDK imports. The unit suite covers configuration, driver selection, synthetic relationships, context selection, SQL safety, CTEs, privacy, mappings, workflow gates and MCP fallback behavior.

## Troubleshooting

### Certificate error

```cmd
set "SQL_TRUST_SERVER_CERTIFICATE=true"
```

Use proper certificate validation for production.

### MCP appears idle

That is expected for stdio. It waits for an MCP client.

### Event loop closed

The Agents SDK/MCP connection runs in an isolated worker thread. If a transient MCP subprocess failure occurs, the application falls back to the direct OpenAI provider while retaining SQL validation and privacy gates.

### OpenAI configuration

```cmd
python -c "from config import load_settings; import os; s=load_settings(); print(s.openai_model, bool(os.getenv('OPENAI_API_KEY')))"
```

## Git safety

Do not commit `.env`, API keys, original database exports, raw query results, pseudonym mappings, logs, virtual environments or local generated data. Before committing:

```cmd
git status
git diff --cached
```

## Known limitations

This is a local Windows portfolio application. Production deployment would require authentication, authorization, a properly permissioned read-only principal, secret management, monitoring and more live integration tests. Privacy policies must be reviewed when the schema changes. Pseudonymisation reduces exposure but is not anonymisation.

## License and portfolio use

Review the licenses of this project’s dependencies and any database/provider terms before redistribution or commercial deployment.
