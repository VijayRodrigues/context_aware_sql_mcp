"""Run a question through the Stage 5 workflow."""
import sys
from config import load_settings
from src.ai.openai_provider import OpenAISQLProvider
from src.sql.workflow import QueryWorkflow


if __name__ == "__main__":
    settings = load_settings()
    question = " ".join(sys.argv[1:]) or "How many customers are active?"
    result = QueryWorkflow(settings, OpenAISQLProvider(settings.openai_model)).run(question)
    print(result)
