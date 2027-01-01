"""Conservative SQL Server read-only validation."""
import re
import sqlglot
from sqlglot import exp


BLOCKED = {"insert", "update", "delete", "merge", "drop", "alter", "create", "truncate", "exec", "execute", "grant", "revoke", "deny"}


def validate_sql(sql: str, allowed_tables: set[str]) -> tuple[bool, str]:
    if not sql or not sql.strip(): return False, "SQL is empty."
    if ";" in sql.strip().rstrip(";"): return False, "Multiple SQL statements are not allowed."
    if re.search(r"\b(select\s+into|openrowset|opendatasource|linkedserver)\b", sql, re.I): return False, "The SQL contains a prohibited construct."
    try:
        statements = sqlglot.parse(sql, read="tsql")
        if len(statements) != 1: return False, "Exactly one SQL statement is required."
        tree = statements[0]
    except sqlglot.errors.ParseError as exc:
        return False, f"SQL parsing failed: {exc}"
    if not isinstance(tree, (exp.Select, exp.Union, exp.With)) and not tree.find(exp.Select): return False, "Only SELECT queries are allowed."
    for node in tree.walk():
        if node.key in BLOCKED: return False, f"SQL operation is not allowed: {node.key}"
    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE) if cte.alias_or_name}
    allowed_lower = {t.lower() for t in allowed_tables}
    for table in tree.find_all(exp.Table):
        name = table.name
        if name and name.lower() not in allowed_lower and name.lower() not in cte_names:
            return False, f"Table is not allowed: {name}"
    return True, "SQL is valid and read-only."
