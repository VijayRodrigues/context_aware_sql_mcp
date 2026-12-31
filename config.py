"""Application configuration loaded from environment variables."""
from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    sql_server: str = "LAPTOP-N2QTQTD1"
    database_name: str = "BankingMCPDemo"
    schema_name: str = "dbo"
    encrypt: bool = True
    trust_server_certificate: bool = False
    odbc_driver_preference: str = "ODBC Driver 18 for SQL Server"
    query_timeout_seconds: int = 30
    max_result_rows: int = 1000
    ai_provider: str = "openai"
    openai_model: str = ""
    synthetic_data_dir: str = "data/synthetic"
    privacy_policy_path: str = "config/privacy_policy.yaml"


def load_settings(env_file: str | Path | None = None) -> Settings:
    if env_file:
        load_dotenv(env_file, override=False)
    else:
        load_dotenv(override=False)
    return Settings(
        sql_server=os.getenv("SQL_SERVER", Settings.sql_server),
        database_name=os.getenv("SQL_DATABASE", Settings.database_name),
        schema_name=os.getenv("SQL_SCHEMA", Settings.schema_name),
        encrypt=os.getenv("SQL_ENCRYPT", "true").lower() == "true",
        trust_server_certificate=os.getenv("SQL_TRUST_SERVER_CERTIFICATE", "false").lower() == "true",
        odbc_driver_preference=os.getenv("ODBC_DRIVER_PREFERENCE", Settings.odbc_driver_preference),
        query_timeout_seconds=int(os.getenv("QUERY_TIMEOUT_SECONDS", "30")),
        max_result_rows=int(os.getenv("MAX_RESULT_ROWS", "1000")),
        ai_provider=os.getenv("AI_PROVIDER", "openai"),
        openai_model=os.getenv("OPENAI_MODEL", ""),
        synthetic_data_dir=os.getenv("SYNTHETIC_DATA_DIR", "data/synthetic"),
        privacy_policy_path=os.getenv("PRIVACY_POLICY_PATH", "config/privacy_policy.yaml"),
    )
