"""OpenAI SQL generation provider."""
import os
from openai import OpenAI
from src.ai.base import MissingProviderConfiguration


class OpenAISQLProvider:
    def __init__(self, model: str):
        if not os.getenv("OPENAI_API_KEY"): raise MissingProviderConfiguration("OPENAI_API_KEY is not configured.")
        if not model: raise MissingProviderConfiguration("OPENAI_MODEL is not configured.")
        self.client, self.model = OpenAI(), model

    def generate_sql(self, question: str, context: str) -> str:
        response = self.client.responses.create(model=self.model, input=[
            {"role": "system", "content": "Generate exactly one read-only SQL Server SELECT query. Use only tables and columns in the supplied context. Return SQL only, with no markdown."},
            {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{question}"},
        ])
        return response.output_text.strip()
