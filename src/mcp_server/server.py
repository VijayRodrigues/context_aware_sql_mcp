"""Context-Aware SQL MCP server using stdio transport."""
import json
import logging
from pathlib import Path
from mcp.server.fastmcp import FastMCP

from config import load_settings
from src.context.builder import ContextBuilder
from src.database.schema import discover_schema
from src.sql.executor import execute_read_query
from src.sql.validator import validate_sql
from src.synthetic.storage import load_metadata
from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy
from src.privacy.protection import protect_rows

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)
settings = load_settings()
mcp = FastMCP("context-aware-sql")
privacy_policy = PrivacyPolicy.from_file(settings.privacy_policy_path)
privacy_mappings = PseudonymMappings()


def _schema(): return discover_schema(settings)
def _tables(): return {t.name for t in _schema().tables} | {v[1] for v in _schema().views}


@mcp.tool()
def get_database_summary() -> dict:
    """Return database name, schema, tables and views without returning source data."""
    schema = _schema()
    return {"database": settings.database_name, "schema": settings.schema_name, "tables": [t.name for t in schema.tables], "views": [v[1] for v in schema.views]}


@mcp.tool()
def list_tables() -> list[str]:
    """List allowed source database tables."""
    return [t.name for t in _schema().tables]


@mcp.tool()
def describe_table(table_name: str) -> dict:
    """Describe columns and primary key metadata for one allowed table."""
    table = next((t for t in _schema().tables if t.name.lower() == table_name.lower()), None)
    if not table: raise ValueError(f"Unknown table: {table_name}")
    return {"schema": table.schema, "name": table.name, "columns": [c.__dict__ for c in table.columns], "primary_key": table.primary_key}


@mcp.tool()
def get_table_relationships() -> list[dict]:
    """Return discovered foreign-key relationships."""
    return [f.__dict__ for f in _schema().foreign_keys]


@mcp.tool()
def get_table_statistics(table_name: str) -> dict:
    """Return synthetic row count and metadata for one table."""
    metadata = load_metadata("data/synthetic")
    if table_name not in metadata["synthetic_row_counts"]: raise ValueError(f"Unknown table: {table_name}")
    return {"table": table_name, "source_row_count": metadata["source_row_counts"].get(table_name), "synthetic_row_count": metadata["synthetic_row_counts"][table_name]}


@mcp.tool()
def get_synthetic_data_status() -> dict:
    """Return synthetic dataset status without exposing original values."""
    path = Path("data/synthetic/metadata.json")
    return load_metadata(path.parent) if path.exists() else {"available": False}


@mcp.tool()
def get_relevant_database_context(question: str) -> str:
    """Build relevant schema and synthetic context for a natural-language question."""
    return ContextBuilder(_schema()).as_text(question)


@mcp.tool()
def validate_sql_query(sql: str) -> dict:
    """Validate one SQL Server SELECT against the allowlisted source tables."""
    valid, message = validate_sql(sql, _tables())
    return {"valid": valid, "message": message}


@mcp.tool()
def execute_read_query_tool(sql: str) -> dict:
    """Execute one validated read-only query with timeout and row limits."""
    result = execute_read_query(settings, sql, _tables())
    result["rows"] = protect_rows(result["rows"], privacy_policy, privacy_mappings)
    return result


if __name__ == "__main__":
    mcp.run(transport="stdio")
