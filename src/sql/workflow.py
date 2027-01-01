"""Question-to-SQL workflow with validation as a mandatory gate."""
from dataclasses import dataclass
from typing import Any
from config import Settings
from src.context.builder import ContextBuilder
from src.database.schema import discover_schema
from src.sql.executor import execute_read_query
from src.sql.validator import validate_sql
from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy
from src.privacy.protection import protect_rows


@dataclass
class QueryWorkflow:
    settings: Settings
    provider: Any
    privacy_policy: PrivacyPolicy | None = None
    mappings: PseudonymMappings | None = None
    selected_tables: list[str] | None = None

    def run(self, question: str) -> dict[str, Any]:
        schema = discover_schema(self.settings)
        if self.selected_tables:
            selected = set(self.selected_tables)
            schema = type(schema)([t for t in schema.tables if t.name in selected], [f for f in schema.foreign_keys if f.source_table in selected and f.target_table in selected], schema.views)
        context = ContextBuilder(schema, self.settings.synthetic_data_dir).as_text(question)
        sql = self.provider.generate_sql(question, context)
        allowed = {t.name for t in schema.tables} | {v[1] for v in schema.views}
        valid, message = validate_sql(sql, allowed)
        if not valid:
            return {"question": question, "context": context, "sql": sql, "validated": False, "validation_message": message, "executed": False}
        result = execute_read_query(self.settings, sql, allowed)
        policy = self.privacy_policy or PrivacyPolicy.from_file(self.settings.privacy_policy_path)
        mappings = self.mappings or PseudonymMappings()
        result["rows"] = protect_rows(result["rows"], policy, mappings)
        return {"question": question, "context": context, "sql": sql, "validated": True, "validation_message": message, "executed": True, "result": result}
