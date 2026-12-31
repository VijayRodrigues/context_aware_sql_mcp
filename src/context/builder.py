"""Build compact, relevant context from schema metadata and synthetic Parquet data."""
from dataclasses import asdict
from pathlib import Path
import re
from typing import Any

import pandas as pd

from src.database.schema import DatabaseSchema
from src.synthetic.storage import load_dataset


class ContextBuilder:
    def __init__(self, schema: DatabaseSchema, synthetic_dir: str | Path = "data/synthetic"):
        self.schema = schema
        self.frames = load_dataset(synthetic_dir)

    def build(self, question: str, sample_rows: int = 3) -> dict[str, Any]:
        selected = self._select_tables(question)
        return {
            "database_schema": self.schema.tables[0].schema if self.schema.tables else "dbo",
            "question": question,
            "tables": [self._table_context(name, sample_rows) for name in selected],
            "relationships": [asdict(f) for f in self.schema.foreign_keys if f.source_table in selected or f.target_table in selected],
        }

    def as_text(self, question: str, sample_rows: int = 3) -> str:
        context = self.build(question, sample_rows)
        lines = [f"Database schema: {context['database_schema']}", f"Question: {question}", "Tables:"]
        for table in context["tables"]:
            lines.append(f"- {table['name']} ({table['row_count']} rows), columns: " + ", ".join(table['columns']))
            if table["sample_rows"]: lines.append(f"  Synthetic samples: {table['sample_rows']}")
            if table["statistics"]: lines.append(f"  Statistics: {table['statistics']}")
        if context["relationships"]:
            lines.append("Relationships:")
            lines.extend(f"- {r['source_table']}.{r['source_column']} -> {r['target_table']}.{r['target_column']}" for r in context["relationships"])
        return "\n".join(lines)

    def _select_tables(self, question: str) -> list[str]:
        words = set(re.findall(r"[a-z0-9]+", question.lower()))
        scores = {}
        for table in self.schema.tables:
            names = {table.name.lower(), *(c.name.lower() for c in table.columns)}
            scores[table.name] = sum(1 for word in words if any(word in name for name in names))
        selected = {name for name, score in scores.items() if score > 0}
        if not selected:
            selected = {t.name for t in self.schema.tables}
        for fk in self.schema.foreign_keys:
            if fk.source_table in selected: selected.add(fk.target_table)
            if fk.target_table in selected: selected.add(fk.source_table)
        return [t.name for t in self.schema.tables if t.name in selected]

    def _table_context(self, name: str, sample_rows: int) -> dict[str, Any]:
        table = next(t for t in self.schema.tables if t.name == name)
        frame = self.frames[name]
        stats = {}
        for column in frame.columns:
            if pd.api.types.is_numeric_dtype(frame[column]): stats[column] = {"min": frame[column].min(), "max": frame[column].max(), "nulls": int(frame[column].isna().sum())}
            elif frame[column].dtype == "object": stats[column] = {"distinct": int(frame[column].nunique(dropna=True)), "nulls": int(frame[column].isna().sum())}
        return {"name": name, "columns": [f"{c.name} {c.data_type}" for c in table.columns], "primary_key": table.primary_key, "row_count": len(frame), "sample_rows": frame.head(sample_rows).where(frame.head(sample_rows).notna(), None).to_dict("records"), "statistics": stats}
