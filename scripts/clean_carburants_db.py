from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path


TEXT_COLUMNS = {
    "REGION": ["nom_region"],
    "DEPARTEMENT": ["num_dep", "dep_name"],
    "STATION": ["adresse", "ville", "cp", "pop"],
    "CARBURANT": ["nom"],
    "PRIX": ["maj"],
    "RUPTURE": ["debut", "fin", "type"],
    "SERVICE": ["nom"],
    "HORAIRE_JOUR": ["jour_nom", "ouverture", "fermeture"],
}


CP_DEPARTMENT_EXPR = """
CASE
  WHEN STATION.cp IS NULL OR trim(STATION.cp) = '' THEN NULL
  WHEN substr(trim(STATION.cp), 1, 3) IN ('971', '972', '973', '974', '976')
    THEN substr(trim(STATION.cp), 1, 3)
  WHEN substr(trim(STATION.cp), 1, 2) = '20'
    THEN CASE
      WHEN substr(trim(STATION.cp), 1, 3) IN ('200', '201') THEN '2A'
      ELSE '2B'
    END
  ELSE substr(trim(STATION.cp), 1, 2)
END
"""


def execute_change(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> int:
    cursor = connection.execute(sql, params)
    return cursor.rowcount if cursor.rowcount != -1 else 0


def scalar(connection: sqlite3.Connection, sql: str) -> int | str:
    value = connection.execute(sql).fetchone()[0]
    return value if value is not None else 0


def collect_metrics(connection: sqlite3.Connection) -> dict[str, int | str]:
    metrics: dict[str, int | str] = {}
    for table in [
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
    ]:
        metrics[f"{table.lower()}_rows"] = scalar(connection, f"SELECT COUNT(*) FROM {table}")

    metrics["station_empty_city"] = scalar(
        connection,
        "SELECT COUNT(*) FROM STATION WHERE ville IS NULL OR trim(ville) = ''",
    )
    metrics["station_missing_department_reference"] = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM STATION s
        LEFT JOIN DEPARTEMENT d ON d.id = s.departement_id
        WHERE d.id IS NULL
        """,
    )
    metrics["station_department_can_be_inferred"] = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM STATION
        JOIN DEPARTEMENT d ON d.num_dep = {CP_DEPARTMENT_EXPR}
        WHERE STATION.departement_id IS NULL
        """,
    )
    metrics["station_department_inconsistent_with_postcode"] = scalar(
        connection,
        f"""
        SELECT COUNT(*)
        FROM STATION
        JOIN DEPARTEMENT d ON d.num_dep = {CP_DEPARTMENT_EXPR}
        WHERE STATION.departement_id IS NOT NULL
          AND STATION.departement_id <> d.id
        """,
    )
    metrics["foreign_key_issues"] = scalar(
        connection,
        "SELECT COUNT(*) FROM pragma_foreign_key_check",
    )
    metrics["integrity_check"] = scalar(connection, "PRAGMA integrity_check")
    return metrics


def clean_database(db_path: Path, vacuum: bool = True) -> dict:
    connection = sqlite3.connect(db_path)
    connection.execute("PRAGMA foreign_keys = ON")

    before = collect_metrics(connection)
    actions: list[dict[str, int | str]] = []

    try:
        connection.execute("BEGIN")

        for table, columns in TEXT_COLUMNS.items():
            for column in columns:
                empty_to_null = execute_change(
                    connection,
                    f"""
                    UPDATE {table}
                    SET {column} = NULL
                    WHERE {column} IS NOT NULL
                      AND trim({column}) = ''
                    """,
                )
                if empty_to_null:
                    actions.append(
                        {
                            "action": f"{table}.{column}: chaines vides converties en NULL",
                            "rows_changed": empty_to_null,
                        }
                    )

                trimmed = execute_change(
                    connection,
                    f"""
                    UPDATE {table}
                    SET {column} = trim({column})
                    WHERE {column} IS NOT NULL
                      AND {column} <> trim({column})
                    """,
                )
                if trimmed:
                    actions.append(
                        {
                            "action": f"{table}.{column}: espaces superflus supprimes",
                            "rows_changed": trimmed,
                        }
                    )

        inferred_departments = execute_change(
            connection,
            f"""
            UPDATE STATION
            SET departement_id = (
                SELECT d.id
                FROM DEPARTEMENT d
                WHERE d.num_dep = {CP_DEPARTMENT_EXPR}
            )
            WHERE EXISTS (
                SELECT 1
                FROM DEPARTEMENT d
                WHERE d.num_dep = {CP_DEPARTMENT_EXPR}
            )
              AND (
                STATION.departement_id IS NULL
                OR STATION.departement_id <> (
                    SELECT d.id
                    FROM DEPARTEMENT d
                    WHERE d.num_dep = {CP_DEPARTMENT_EXPR}
                )
              )
            """,
        )
        if inferred_departments:
            actions.append(
                {
                    "action": "STATION.departement_id: complete/corrige depuis le code postal",
                    "rows_changed": inferred_departments,
                }
            )

        connection.commit()
    except Exception:
        connection.rollback()
        raise

    connection.execute("ANALYZE")
    connection.execute("PRAGMA optimize")
    if vacuum:
        connection.execute("VACUUM")

    after = collect_metrics(connection)
    connection.close()

    return {
        "database": str(db_path),
        "before": before,
        "after": after,
        "actions": actions,
        "total_rows_changed": sum(int(action["rows_changed"]) for action in actions),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Nettoie la base carburants SQLite.")
    parser.add_argument("db_path", nargs="?", default="carburants.db")
    parser.add_argument("--no-vacuum", action="store_true")
    args = parser.parse_args()

    report = clean_database(Path(args.db_path), vacuum=not args.no_vacuum)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
