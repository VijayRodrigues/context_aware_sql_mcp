"""Run local readiness checks for the portfolio application."""
import os
from pathlib import Path
from config import load_settings
from src.database.connection import detect_sql_server_driver, test_connection
from src.synthetic.storage import load_metadata


def main() -> int:
    settings = load_settings()
    checks = []
    try: checks.append(("ODBC driver", detect_sql_server_driver(settings.odbc_driver_preference)))
    except Exception as exc: checks.append(("ODBC driver", f"FAIL: {exc}"))
    ok, message = test_connection(settings)
    checks.append(("SQL Server", message if ok else f"FAIL: {message}"))
    metadata = Path(settings.synthetic_data_dir) / "metadata.json"
    checks.append(("Synthetic dataset", "ready" if metadata.exists() else "FAIL: generate_synthetic.py has not been run"))
    checks.append(("Privacy policy", "ready" if Path(settings.privacy_policy_path).exists() else "FAIL: policy missing"))
    checks.append(("OpenAI API key", "configured" if os.getenv("OPENAI_API_KEY") else "FAIL: missing"))
    checks.append(("OpenAI model", settings.openai_model or "FAIL: missing"))
    try:
        import mcp, agents
        checks.append(("MCP + Agents SDK", "ready"))
    except Exception as exc: checks.append(("MCP + Agents SDK", f"FAIL: {exc}"))
    failed = False
    for name, value in checks:
        print(f"[{name}] {value}")
        failed |= str(value).startswith("FAIL")
    return 1 if failed else 0


if __name__ == "__main__": raise SystemExit(main())
