from config import Settings, load_settings
from src.database.connection import build_connection_string, detect_sql_server_driver


def test_driver_detection_prefers_18(monkeypatch):
    monkeypatch.setattr("pyodbc.drivers", lambda: ["SQL Server", "ODBC Driver 17 for SQL Server", "ODBC Driver 18 for SQL Server"])
    assert detect_sql_server_driver() == "ODBC Driver 18 for SQL Server"


def test_driver_detection_falls_back_to_17(monkeypatch):
    monkeypatch.setattr("pyodbc.drivers", lambda: ["ODBC Driver 17 for SQL Server"])
    assert detect_sql_server_driver() == "ODBC Driver 17 for SQL Server"


def test_connection_string_uses_integrated_authentication():
    settings = Settings(trust_server_certificate=False)
    value = build_connection_string(settings, "ODBC Driver 17 for SQL Server")
    assert "Trusted_Connection=yes" in value
    assert "Encrypt=yes" in value
    assert "TrustServerCertificate=no" in value


def test_default_settings_are_confirmed_database():
    settings = load_settings(env_file="NUL")
    assert settings.database_name == "BankingMCPDemo"
    assert settings.schema_name == "dbo"
