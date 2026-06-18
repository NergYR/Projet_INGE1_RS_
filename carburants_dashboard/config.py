from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent


def _default_database_url() -> str:
    db_path = BASE_DIR / "carburants.db"
    return f"sqlite:///{db_path}"


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url.removeprefix("postgresql://")
    return url


def _database_label(url: str) -> str:
    if url.startswith("sqlite"):
        return "SQLite local"
    if url.startswith("postgresql"):
        return "PostgreSQL"
    return "Base SQL"


def load_config(test_config: dict | None = None) -> dict:
    load_dotenv(BASE_DIR / ".env")

    raw_database_url = os.getenv("DATABASE_URL", _default_database_url())
    database_url = _normalize_database_url(raw_database_url)
    config = {
        "DATABASE_URL": database_url,
        "DATABASE_LABEL": _database_label(database_url),
        "DB_SCHEMA": os.getenv("DB_SCHEMA") or None,
        "SECRET_KEY": os.getenv("FLASK_SECRET_KEY", "dev-only-change-me"),
    }
    if test_config:
        if "DATABASE_URL" in test_config:
            test_config = dict(test_config)
            test_config["DATABASE_URL"] = _normalize_database_url(test_config["DATABASE_URL"])
            test_config.setdefault("DATABASE_LABEL", _database_label(test_config["DATABASE_URL"]))
        config.update(test_config)
    return config
