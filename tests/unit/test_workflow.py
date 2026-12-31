from config import Settings
from src.sql.workflow import QueryWorkflow


class FakeProvider:
    def __init__(self, sql): self.sql = sql
    def generate_sql(self, question, context): return self.sql


def test_workflow_rejects_unsafe_sql_before_execution(monkeypatch):
    monkeypatch.setattr('src.sql.workflow.discover_schema', lambda settings: type('S', (), {'tables': [], 'views': [], 'foreign_keys': []})())
    result = QueryWorkflow(Settings(), FakeProvider('DELETE FROM Customer')).run('remove data')
    assert result['validated'] is False
    assert result['executed'] is False
