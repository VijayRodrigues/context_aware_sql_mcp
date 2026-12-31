"""Simple YAML-backed privacy policy."""
from pathlib import Path
import re
import yaml

DEFAULT_RULES = {"name": "pseudonymise", "email": "pseudonymise", "phone": "redact", "accountnumber": "pseudonymise", "customernumber": "pseudonymise", "customerid": "retain", "amount": "retain", "balance": "retain", "count": "retain"}

class PrivacyPolicy:
    def __init__(self, rules=None, allow_restoration=True):
        self.rules = {**DEFAULT_RULES, **(rules or {})}
        self.allow_restoration = allow_restoration

    @classmethod
    def from_file(cls, path="config/privacy_policy.yaml"):
        file = Path(path)
        if not file.exists(): return cls()
        data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
        return cls(data.get("columns", {}), data.get("allow_restoration", True))

    def action_for(self, column: str) -> str:
        key = re.sub(r"[^a-z0-9]", "", column.lower())
        for pattern, action in self.rules.items():
            if pattern in key: return action
        return "retain"
