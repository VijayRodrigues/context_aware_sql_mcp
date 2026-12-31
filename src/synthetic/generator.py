"""Generate a complete, relationship-consistent synthetic database."""
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
import hashlib
import random
import re
from typing import Any

import pandas as pd
from faker import Faker

from config import Settings
from src.database.connection import connect
from src.database.schema import DatabaseSchema, TableInfo
from src.synthetic.storage import write_dataset


class SyntheticGenerator:
    def __init__(self, settings: Settings, schema: DatabaseSchema, seed: int = 42):
        self.settings, self.schema = settings, schema
        self.fake = Faker()
        self.fake.seed_instance(seed)
        self.random = random.Random(seed)
        self.key_maps: dict[tuple[str, str], dict[Any, Any]] = {}

    def generate(self, output_dir: str | Path) -> dict[str, pd.DataFrame]:
        source = self._extract()
        frames: dict[str, pd.DataFrame] = {}
        ordered = self._table_order()
        for table in ordered:
            source_frame = source[table.name]
            frames[table.name] = self._transform_table(table, source_frame)
        metadata = {"database": self.settings.database_name, "schema": self.settings.schema_name,
                    "source_row_counts": {k: len(v) for k, v in source.items()},
                    "synthetic_row_counts": {k: len(v) for k, v in frames.items()},
                    "schema_fingerprint": self._fingerprint()}
        write_dataset(frames, output_dir, metadata)
        return frames

    def _extract(self) -> dict[str, pd.DataFrame]:
        result = {}
        with connect(self.settings) as conn:
            for table in self.schema.tables:
                cursor = conn.cursor()
                cursor.execute(f"SELECT * FROM [{table.schema}].[{table.name}]")
                rows = cursor.fetchall()
                result[table.name] = pd.DataFrame.from_records(rows, columns=[c.name for c in table.columns])
        return result

    def _table_order(self) -> list[TableInfo]:
        by_name = {t.name: t for t in self.schema.tables}
        dependencies = {t.name: {f.target_table for f in self.schema.foreign_keys if f.source_table == t.name and f.target_table != t.name} for t in self.schema.tables}
        ordered = []
        remaining = set(by_name)
        while remaining:
            ready = sorted(n for n in remaining if dependencies[n].issubset({t.name for t in ordered}))
            if not ready:
                ready = [sorted(remaining)[0]]
            ordered.extend(by_name[n] for n in ready)
            remaining.difference_update(ready)
        return ordered

    def _transform_table(self, table: TableInfo, frame: pd.DataFrame) -> pd.DataFrame:
        result = frame.copy()
        for column in table.columns:
            values = result[column.name]
            fk = next((f for f in self.schema.foreign_keys if f.source_table == table.name and f.source_column == column.name), None)
            if column.name in table.primary_key and fk is None:
                generated = self._new_key(values)
                self.key_maps[(table.name, column.name)] = dict(zip(values.dropna(), generated[:len(values.dropna())]))
                result[column.name] = [self.key_maps[(table.name, column.name)].get(v) if pd.notna(v) else None for v in values]
            elif fk:
                result[column.name] = [self.key_maps.get((fk.target_table, fk.target_column), {}).get(v) if pd.notna(v) else None for v in values]
            else:
                result[column.name] = [self._value(v, column.data_type, column.name) for v in values]
        return result

    def _new_key(self, values: pd.Series) -> list[int]:
        count = int(values.notna().sum())
        return list(range(1, count + 1))

    def _value(self, value: Any, data_type: str, column_name: str) -> Any:
        if pd.isna(value): return None
        typ = data_type.lower()
        name = column_name.lower()
        if "char" in typ or "text" in typ:
            if "email" in name: return f"user_{self.random.randint(1000, 999999)}@example.test"
            if "phone" in name or "mobile" in name: return f"+1-555-{self.random.randint(1000,9999)}"
            if "name" in name: return self.fake.name()
            if "address" in name: return self.fake.address().replace("\n", ", ")
            return f"{re.sub(r'[^a-z0-9]+', '_', name)}_{self.random.randint(1000,999999)}"
        if "date" in typ or "time" in typ:
            if isinstance(value, datetime): return value + timedelta(days=self.random.randint(-30, 30))
            if isinstance(value, date): return value + timedelta(days=self.random.randint(-30, 30))
        if typ in {"money", "smallmoney", "decimal", "numeric", "float", "real"}:
            return value
        if typ in {"int", "bigint", "smallint", "tinyint"}: return int(value)
        if typ == "bit": return bool(value)
        if isinstance(value, (bytes, bytearray)): return bytes(value)
        return value

    def _fingerprint(self) -> str:
        text = "|".join(f"{t.schema}.{t.name}:{','.join(c.name+':'+c.data_type for c in t.columns)}" for t in self.schema.tables)
        return hashlib.sha256(text.encode()).hexdigest()
