"""Read-only SQL Server connection helpers."""
import pyodbc

from config import Settings


def detect_sql_server_driver(preference: str = "ODBC Driver 18 for SQL Server") -> str:
    installed = pyodbc.drivers()
    preferred = [preference, "ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server"]
    for driver in preferred + installed:
        if driver in installed and "SQL Server" in driver:
            return driver
    raise RuntimeError("No compatible SQL Server ODBC driver found. Install ODBC Driver 17 or 18 for SQL Server.")


def build_connection_string(settings: Settings, driver: str | None = None) -> str:
    selected = driver or detect_sql_server_driver(settings.odbc_driver_preference)
    parts = [f"DRIVER={{{selected}}}", f"SERVER={settings.sql_server}", f"DATABASE={settings.database_name}", "Trusted_Connection=yes"]
    if settings.encrypt:
        parts.append("Encrypt=yes")
        parts.append(f"TrustServerCertificate={'yes' if settings.trust_server_certificate else 'no'}")
    else:
        parts.append("Encrypt=no")
    return ";".join(parts) + ";"


def connect(settings: Settings) -> pyodbc.Connection:
    try:
        return pyodbc.connect(build_connection_string(settings), timeout=settings.query_timeout_seconds, readonly=True)
    except pyodbc.Error as exc:
        raise ConnectionError(f"Unable to connect to SQL Server '{settings.sql_server}', database '{settings.database_name}': {exc}") from exc


def test_connection(settings: Settings) -> tuple[bool, str]:
    try:
        with connect(settings) as connection:
            connection.execute("SELECT 1 AS connection_test")
        return True, "SQL Server connection succeeded."
    except (ConnectionError, RuntimeError) as exc:
        return False, str(exc)
