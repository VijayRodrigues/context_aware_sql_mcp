"""Validation checks for generated synthetic datasets."""
import pandas as pd

from src.database.schema import DatabaseSchema


def validate_dataset(frames: dict[str, pd.DataFrame], source_counts: dict[str, int], schema: DatabaseSchema) -> list[str]:
    errors = []
    for table in schema.tables:
        if table.name not in frames: errors.append(f"Missing table: {table.name}"); continue
        if len(frames[table.name]) != source_counts.get(table.name): errors.append(f"Row count mismatch: {table.name}")
        if table.primary_key:
            keys = frames[table.name][table.primary_key].dropna()
            if keys.duplicated().any(): errors.append(f"Duplicate synthetic key: {table.name}({','.join(table.primary_key)})")
    for fk in schema.foreign_keys:
        child = frames[fk.source_table][fk.source_column].dropna()
        parent = set(frames[fk.target_table][fk.target_column].dropna())
        if not set(child).issubset(parent): errors.append(f"Broken relationship: {fk.source_table}.{fk.source_column}")
    return errors
