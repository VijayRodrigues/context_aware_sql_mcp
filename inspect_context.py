from config import load_settings
from src.context.builder import ContextBuilder
from src.database.schema import discover_schema

question = " ".join(__import__("sys").argv[1:]) or "Which customers have loans and loan payments?"
settings = load_settings()
print(ContextBuilder(discover_schema(settings)).as_text(question))
