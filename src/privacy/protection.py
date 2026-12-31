"""Protect query result rows before model use."""
from typing import Any
from src.privacy.mappings import PseudonymMappings
from src.privacy.policy import PrivacyPolicy

def protect_rows(rows: list[dict[str, Any]], policy: PrivacyPolicy, mappings: PseudonymMappings) -> list[dict[str, Any]]:
    protected = []
    for row in rows:
        output = {}
        for column, value in row.items():
            action = policy.action_for(column)
            if value is None or action == "retain": output[column] = value
            elif action == "redact": output[column] = "[REDACTED]"
            elif action == "mask": output[column] = _mask(value)
            elif action == "suppress": output[column] = "[SUPPRESSED]"
            else: output[column] = mappings.pseudonym(value, "Customer" if any(word in column.lower() for word in ("customer", "name", "email")) else "Value")
        protected.append(output)
    return protected

def restore_response(text: str, policy: PrivacyPolicy, mappings: PseudonymMappings) -> str:
    return mappings.restore(text) if policy.allow_restoration else text

def _mask(value: Any) -> str:
    text = str(value)
    return "*" * max(0, len(text) - 4) + text[-4:]
