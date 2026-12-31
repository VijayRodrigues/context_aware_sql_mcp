"""Question-to-SQL workflow with validation as a mandatory gate."""
from dataclasses import dataclass
from typing import Any
from config import Settings
from src.context.builder import ContextBuilder
from src.database.schema import discover_schema
from src.sql.executor import execute_read_query
from src.sql.validator import validate_sql


@dataclass
class QueryWorkflow:
    settings: Settings
    provider: Any

    def run(self, question: str) -> dict[str, Any]:
        schema = discover_schema(self.settings)
        context = ContextBuilder(schema).as_text(question)
        sql = self.provider.generate_sql(question, context)
        allowed = {t.name for t in schema.tables} | {v[1] for v in schema.views}
        valid, message = validate_sql(sql, allowed)
        if not valid:
            return {"question": question, "context": context, "sql": sql, "validated": False, "validation_message": message, "executed": False}
        result = execute_read_query(self.settings, sql, allowed)
        return {"question": question, "context": context, "sql": sql, "validated": True, "validation_message": message, "executed": True, "result": result}
