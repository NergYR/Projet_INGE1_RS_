from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine


EXPECTED_TABLES = (
    "REGION",
    "DEPARTEMENT",
    "STATION",
    "CARBURANT",
    "PRIX",
    "RUPTURE",
    "SERVICE",
    "STATION_SERVICE",
    "HORAIRE",
    "HORAIRE_JOUR",
)


@dataclass
class TableResolver:
    engine: Engine
    schema: str | None = None

    def __post_init__(self) -> None:
        inspector = inspect(self.engine)
        table_names = inspector.get_table_names(schema=self.schema)
        if not table_names and self.schema is None and self.engine.dialect.name == "postgresql":
            table_names = inspector.get_table_names(schema="public")
            if table_names:
                self.schema = "public"

        lookup = {name.lower(): name for name in table_names}
        self._tables: dict[str, str] = {}
        missing = []
        for logical_name in EXPECTED_TABLES:
            actual_name = lookup.get(logical_name.lower())
            if actual_name is None:
                missing.append(logical_name)
            else:
                self._tables[logical_name] = actual_name

        if missing:
            available = ", ".join(sorted(table_names)) or "aucune table trouvee"
            missing_list = ", ".join(missing)
            raise RuntimeError(
                f"Tables manquantes dans la base: {missing_list}. Tables detectees: {available}."
            )

    @property
    def dialect_name(self) -> str:
        return self.engine.dialect.name

    def table(self, logical_name: str) -> str:
        preparer = self.engine.dialect.identifier_preparer
        actual_name = self._tables[logical_name]
        quoted_table = preparer.quote(actual_name)
        if self.schema:
            return f"{preparer.quote_schema(self.schema)}.{quoted_table}"
        return quoted_table

    def date_expr(self, expression: str) -> str:
        if self.dialect_name == "postgresql":
            return f"CAST({expression} AS date)"
        return f"date({expression})"


class Database:
    def __init__(self, url: str, schema: str | None = None) -> None:
        self.url = url
        self.schema = schema
        self.engine = create_engine(url, future=True, pool_pre_ping=True)
        self._resolver: TableResolver | None = None

    @property
    def resolver(self) -> TableResolver:
        if self._resolver is None:
            self._resolver = TableResolver(self.engine, self.schema)
        return self._resolver

    @property
    def url_for_display(self) -> str:
        if "://" not in self.url:
            return self.url
        scheme, rest = self.url.split("://", 1)
        if "@" in rest:
            return f"{scheme}://***@{rest.rsplit('@', 1)[1]}"
        return self.url

    def execute_all(self, sql: str, params: dict | None = None) -> list[dict]:
        with self.engine.connect() as connection:
            result = connection.execute(text(sql), params or {})
            return [dict(row) for row in result.mappings()]

    def execute_one(self, sql: str, params: dict | None = None) -> dict | None:
        with self.engine.connect() as connection:
            row = connection.execute(text(sql), params or {}).mappings().first()
            return dict(row) if row else None

    def scalar(self, sql: str, params: dict | None = None):
        with self.engine.connect() as connection:
            return connection.execute(text(sql), params or {}).scalar()
