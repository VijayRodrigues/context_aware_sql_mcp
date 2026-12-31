"""Small provider interface so database code is independent of an AI vendor."""
from typing import Protocol


class SQLProvider(Protocol):
    def generate_sql(self, question: str, context: str) -> str: ...


class MissingProviderConfiguration(RuntimeError):
    pass
