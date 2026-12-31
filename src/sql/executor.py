"""Execute validated read-only SQL against the source SQL Server."""
from time import perf_counter
from typing import Any
from config import Settings
from src.database.connection import connect
from src.sql.validator import validate_sql


def execute_read_query(settings: Settings, sql: str, allowed_tables: set[str]) -> dict[str, Any]:
    valid, message = validate_sql(sql, allowed_tables)
    if not valid: raise ValueError(message)
    started = perf_counter()
    with connect(settings) as connection:
        cursor = connection.cursor()
        cursor.timeout = settings.query_timeout_seconds
        cursor.execute(sql)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(settings.max_result_rows)
    return {"columns": columns, "rows": [dict(zip(columns, row)) for row in rows], "row_count": len(rows), "duration_ms": round((perf_counter() - started) * 1000, 2)}
