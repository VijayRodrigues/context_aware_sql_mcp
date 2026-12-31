"""SQL Server metadata discovery."""
from dataclasses import dataclass, field
from typing import Any

from config import Settings
from src.database.connection import connect


@dataclass
class ColumnInfo:
    name: str
    data_type: str
    nullable: bool
    ordinal: int
    max_length: int | None = None


@dataclass
class TableInfo:
    schema: str
    name: str
    columns: list[ColumnInfo] = field(default_factory=list)
    primary_key: list[str] = field(default_factory=list)


@dataclass
class ForeignKeyInfo:
    name: str
    source_schema: str
    source_table: str
    source_column: str
    target_schema: str
    target_table: str
    target_column: str


@dataclass
class DatabaseSchema:
    tables: list[TableInfo]
    foreign_keys: list[ForeignKeyInfo]
    views: list[tuple[str, str]]


def discover_schema(settings: Settings) -> DatabaseSchema:
    with connect(settings) as conn:
        tables = _tables(conn, settings.schema_name)
        foreign_keys = _foreign_keys(conn, settings.schema_name)
        views = _views(conn, settings.schema_name)
    return DatabaseSchema(tables, foreign_keys, views)


def _tables(conn: Any, schema: str) -> list[TableInfo]:
    rows = conn.cursor().execute("""SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA=? AND TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME""", schema).fetchall()
    result = []
    for row in rows:
        columns = conn.cursor().execute("""SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, ORDINAL_POSITION, CHARACTER_MAXIMUM_LENGTH FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=? AND TABLE_NAME=? ORDER BY ORDINAL_POSITION""", row.TABLE_SCHEMA, row.TABLE_NAME).fetchall()
        pk = conn.cursor().execute("""SELECT ku.COLUMN_NAME FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE ku ON tc.CONSTRAINT_NAME=ku.CONSTRAINT_NAME AND tc.TABLE_SCHEMA=ku.TABLE_SCHEMA AND tc.TABLE_NAME=ku.TABLE_NAME WHERE tc.CONSTRAINT_TYPE='PRIMARY KEY' AND tc.TABLE_SCHEMA=? AND tc.TABLE_NAME=? ORDER BY ku.ORDINAL_POSITION""", schema, row.TABLE_NAME).fetchall()
        result.append(TableInfo(row.TABLE_SCHEMA, row.TABLE_NAME, [ColumnInfo(c.COLUMN_NAME, c.DATA_TYPE, c.IS_NULLABLE == 'YES', c.ORDINAL_POSITION, c.CHARACTER_MAXIMUM_LENGTH) for c in columns], [p.COLUMN_NAME for p in pk]))
    return result


def _foreign_keys(conn: Any, schema: str) -> list[ForeignKeyInfo]:
    rows = conn.cursor().execute("""SELECT fk.CONSTRAINT_NAME, fk.TABLE_SCHEMA, fk.TABLE_NAME, fk.COLUMN_NAME, pk.TABLE_SCHEMA, pk.TABLE_NAME, pk.COLUMN_NAME FROM INFORMATION_SCHEMA.REFERENTIAL_CONSTRAINTS rc JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE fk ON rc.CONSTRAINT_NAME=fk.CONSTRAINT_NAME JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE pk ON rc.UNIQUE_CONSTRAINT_NAME=pk.CONSTRAINT_NAME AND fk.ORDINAL_POSITION=pk.ORDINAL_POSITION WHERE fk.TABLE_SCHEMA=? ORDER BY fk.TABLE_NAME, fk.COLUMN_NAME""", schema).fetchall()
    return [ForeignKeyInfo(*row) for row in rows]


def _views(conn: Any, schema: str) -> list[tuple[str, str]]:
    return [(row.TABLE_SCHEMA, row.TABLE_NAME) for row in conn.cursor().execute("SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.VIEWS WHERE TABLE_SCHEMA=? ORDER BY TABLE_NAME", schema).fetchall()]
