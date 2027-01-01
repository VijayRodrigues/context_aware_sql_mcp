from src.ai.agents_provider import AgentsMCPSQLProvider


def test_provider_falls_back_when_mcp_session_fails(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'test-key')
    provider = AgentsMCPSQLProvider('test-model')
    monkeypatch.setattr(provider, '_generate_sql', lambda question, context: (_ for _ in ()).throw(RuntimeError('Event loop is closed')))
    monkeypatch.setattr('src.ai.agents_provider.OpenAISQLProvider.generate_sql', lambda self, question, context: 'SELECT 1')
    assert provider.generate_sql('test', 'context') == 'SELECT 1'
