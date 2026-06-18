from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from math import ceil
from typing import Any

from .connection import Database
from ..filters import QueryFilters


def _clean_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _clean_row(row: dict) -> dict:
    return {key: _clean_value(value) for key, value in row.items()}


def _rows(database: Database, sql: str, params: dict | None = None) -> list[dict]:
    return [_clean_row(row) for row in database.execute_all(sql, params)]


def _one(database: Database, sql: str, params: dict | None = None) -> dict | None:
    row = database.execute_one(sql, params)
    return _clean_row(row) if row else None


def _tables(database: Database) -> dict[str, str]:
    resolver = database.resolver
    return {
        "region": resolver.table("REGION"),
        "departement": resolver.table("DEPARTEMENT"),
        "station": resolver.table("STATION"),
        "carburant": resolver.table("CARBURANT"),
        "prix": resolver.table("PRIX"),
        "rupture": resolver.table("RUPTURE"),
        "service": resolver.table("SERVICE"),
        "station_service": resolver.table("STATION_SERVICE"),
        "horaire": resolver.table("HORAIRE"),
        "horaire_jour": resolver.table("HORAIRE_JOUR"),
    }


def _where_sql(conditions: list[str]) -> str:
    return "WHERE " + " AND ".join(conditions) if conditions else ""


def _station_conditions(
    database: Database,
    filters: QueryFilters,
    station_alias: str = "s",
    include_service: bool = True,
) -> list[str]:
    t = _tables(database)
    conditions: list[str] = []
    if filters.region_id:
        conditions.append("r.id = :region_id")
    if filters.departement_id:
        conditions.append("d.id = :departement_id")
    if filters.ville:
        conditions.append(f"LOWER({station_alias}.ville) LIKE :ville")
    if filters.service_id and include_service:
        conditions.append(
            "EXISTS ("
            f"SELECT 1 FROM {t['station_service']} ss_filter "
            f"WHERE ss_filter.station_id = {station_alias}.id "
            "AND ss_filter.service_id = :service_id"
            ")"
        )
    return conditions


def _price_conditions(
    database: Database,
    filters: QueryFilters,
    price_alias: str = "p",
    station_alias: str = "s",
) -> list[str]:
    resolver = database.resolver
    conditions = _station_conditions(database, filters, station_alias=station_alias)
    if filters.carburant_id:
        conditions.append(f"{price_alias}.carburant_id = :carburant_id")
    if filters.date_start:
        conditions.append(f"{resolver.date_expr(f'{price_alias}.maj')} >= :date_start")
    if filters.date_end:
        conditions.append(f"{resolver.date_expr(f'{price_alias}.maj')} <= :date_end")
    return conditions


def _rupture_conditions(
    database: Database,
    filters: QueryFilters,
    rupture_alias: str = "ru",
    station_alias: str = "s",
) -> list[str]:
    resolver = database.resolver
    conditions = _station_conditions(database, filters, station_alias=station_alias)
    if filters.carburant_id:
        conditions.append(f"{rupture_alias}.carburant_id = :carburant_id")
    if filters.date_start:
        conditions.append(f"{resolver.date_expr(f'{rupture_alias}.debut')} >= :date_start")
    if filters.date_end:
        conditions.append(f"{resolver.date_expr(f'{rupture_alias}.debut')} <= :date_end")
    return conditions


def _price_join(database: Database, filters: QueryFilters) -> str:
    resolver = database.resolver
    t = _tables(database)
    join_conditions = ["p.station_id = s.id"]
    if filters.carburant_id:
        join_conditions.append("p.carburant_id = :carburant_id")
    if filters.date_start:
        join_conditions.append(f"{resolver.date_expr('p.maj')} >= :date_start")
    if filters.date_end:
        join_conditions.append(f"{resolver.date_expr('p.maj')} <= :date_end")
    return f"LEFT JOIN {t['prix']} p ON {' AND '.join(join_conditions)}"


def _has_price_filter(filters: QueryFilters) -> bool:
    return bool(filters.carburant_id or filters.date_start or filters.date_end)


def _normalize_coordinate(value):
    if value is None:
        return None
    numeric = float(value)
    if abs(numeric) > 1000:
        return numeric / 100000
    return numeric


def _normalize_station_rows(rows: list[dict]) -> list[dict]:
    for row in rows:
        row["latitude"] = _normalize_coordinate(row.get("latitude"))
        row["longitude"] = _normalize_coordinate(row.get("longitude"))
        if row.get("ville") in (None, ""):
            row["ville_label"] = f"Station #{row['id']}"
        else:
            row["ville_label"] = row["ville"]
    return rows


def check_connection(database: Database) -> None:
    database.scalar("SELECT 1")


def get_filter_options(database: Database) -> dict:
    t = _tables(database)
    return {
        "carburants": _rows(
            database,
            f"SELECT id, nom FROM {t['carburant']} ORDER BY nom",
        ),
        "regions": _rows(
            database,
            f"SELECT id, nom_region FROM {t['region']} ORDER BY nom_region",
        ),
        "departements": _rows(
            database,
            f"""
            SELECT d.id, d.num_dep, d.dep_name, d.region_id, r.nom_region
            FROM {t['departement']} d
            JOIN {t['region']} r ON r.id = d.region_id
            ORDER BY d.num_dep, d.dep_name
            """,
        ),
        "services": _rows(
            database,
            f"SELECT id, nom FROM {t['service']} ORDER BY nom",
        ),
    }


def get_departements(database: Database, region_id: int | None = None) -> list[dict]:
    t = _tables(database)
    conditions = ["d.region_id = :region_id"] if region_id else []
    return _rows(
        database,
        f"""
        SELECT d.id, d.num_dep, d.dep_name, d.region_id
        FROM {t['departement']} d
        {_where_sql(conditions)}
        ORDER BY d.num_dep, d.dep_name
        """,
        {"region_id": region_id} if region_id else {},
    )


def get_kpis(database: Database, filters: QueryFilters) -> dict:
    t = _tables(database)
    params = filters.as_params()
    station_conditions = _station_conditions(database, filters)
    price_conditions = _price_conditions(database, filters)
    rupture_conditions = _rupture_conditions(database, filters)

    station_row = _one(
        database,
        f"""
        SELECT COUNT(*) AS station_count
        FROM {t['station']} s
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(station_conditions)}
        """,
        params,
    )
    price_row = _one(
        database,
        f"""
        SELECT
            COUNT(*) AS price_count,
            AVG(p.valeur) AS average_price,
            MAX(p.maj) AS last_price_update
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        JOIN {t['station']} s ON s.id = p.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(price_conditions)}
        """,
        params,
    )
    rupture_row = _one(
        database,
        f"""
        SELECT COUNT(*) AS rupture_count
        FROM {t['rupture']} ru
        JOIN {t['carburant']} c ON c.id = ru.carburant_id
        JOIN {t['station']} s ON s.id = ru.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(rupture_conditions)}
        """,
        params,
    )
    carburant_row = _one(
        database,
        f"SELECT COUNT(*) AS fuel_count FROM {t['carburant']}",
    )

    return {
        "station_count": station_row["station_count"] if station_row else 0,
        "fuel_count": carburant_row["fuel_count"] if carburant_row else 0,
        "price_count": price_row["price_count"] if price_row else 0,
        "average_price": price_row["average_price"] if price_row else None,
        "last_price_update": price_row["last_price_update"] if price_row else None,
        "rupture_count": rupture_row["rupture_count"] if rupture_row else 0,
    }


def get_price_summary(database: Database, filters: QueryFilters) -> list[dict]:
    t = _tables(database)
    conditions = _price_conditions(database, filters)
    return _rows(
        database,
        f"""
        SELECT
            c.id AS carburant_id,
            c.nom AS carburant,
            COUNT(p.id) AS observations,
            AVG(p.valeur) AS prix_moyen,
            MIN(p.valeur) AS prix_min,
            MAX(p.valeur) AS prix_max,
            MAX(p.maj) AS derniere_maj
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        JOIN {t['station']} s ON s.id = p.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        GROUP BY c.id, c.nom
        ORDER BY c.nom
        """,
        filters.as_params(),
    )


def get_price_by_region(database: Database, filters: QueryFilters) -> list[dict]:
    t = _tables(database)
    conditions = _price_conditions(database, filters)
    return _rows(
        database,
        f"""
        SELECT
            COALESCE(r.nom_region, 'Non renseignee') AS region,
            c.nom AS carburant,
            COUNT(p.id) AS observations,
            AVG(p.valeur) AS prix_moyen,
            MIN(p.valeur) AS prix_min,
            MAX(p.valeur) AS prix_max
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        JOIN {t['station']} s ON s.id = p.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        GROUP BY r.nom_region, c.nom
        ORDER BY r.nom_region, c.nom
        """,
        filters.as_params(),
    )


def get_price_history(database: Database, filters: QueryFilters, limit: int = 180) -> list[dict]:
    t = _tables(database)
    resolver = database.resolver
    conditions = _price_conditions(database, filters)
    day_expr = resolver.date_expr("p.maj")
    return _rows(
        database,
        f"""
        SELECT
            {day_expr} AS jour,
            c.nom AS carburant,
            COUNT(p.id) AS observations,
            AVG(p.valeur) AS prix_moyen
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        JOIN {t['station']} s ON s.id = p.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        GROUP BY {day_expr}, c.nom
        ORDER BY {day_expr} DESC, c.nom
        LIMIT :limit
        """,
        {**filters.as_params(), "limit": limit},
    )


def get_station_distribution(database: Database, filters: QueryFilters) -> list[dict]:
    t = _tables(database)
    params = filters.as_params()
    conditions = _station_conditions(database, filters)
    if _has_price_filter(filters):
        conditions.append("p.id IS NOT NULL")
    return _rows(
        database,
        f"""
        SELECT
            COALESCE(r.nom_region, 'Non renseignee') AS region,
            COUNT(DISTINCT s.id) AS station_count
        FROM {t['station']} s
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_price_join(database, filters)}
        {_where_sql(conditions)}
        GROUP BY r.nom_region
        ORDER BY station_count DESC, region
        """,
        params,
    )


def get_latest_prices(database: Database, filters: QueryFilters, limit: int = 12) -> list[dict]:
    t = _tables(database)
    conditions = _price_conditions(database, filters)
    rows = _rows(
        database,
        f"""
        SELECT
            s.id AS station_id,
            s.ville,
            s.cp,
            COALESCE(r.nom_region, 'Non renseignee') AS region,
            c.nom AS carburant,
            p.valeur,
            p.maj
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        JOIN {t['station']} s ON s.id = p.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        ORDER BY p.maj DESC
        LIMIT :limit
        """,
        {**filters.as_params(), "limit": limit},
    )
    return rows


def search_stations(
    database: Database,
    filters: QueryFilters,
    page: int = 1,
    per_page: int = 25,
) -> dict:
    t = _tables(database)
    params = {**filters.as_params(), "limit": per_page, "offset": (page - 1) * per_page}
    conditions = _station_conditions(database, filters)
    if _has_price_filter(filters):
        conditions.append("p.id IS NOT NULL")

    from_sql = f"""
        FROM {t['station']} s
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_price_join(database, filters)}
        {_where_sql(conditions)}
    """
    total_row = _one(
        database,
        f"SELECT COUNT(DISTINCT s.id) AS total {from_sql}",
        params,
    )
    rows = _rows(
        database,
        f"""
        SELECT
            s.id,
            s.adresse,
            s.ville,
            s.cp,
            s.pop AS population_type,
            s.latitude,
            s.longitude,
            COALESCE(d.dep_name, 'Non renseigne') AS departement,
            COALESCE(r.nom_region, 'Non renseignee') AS region,
            COUNT(DISTINCT p.id) AS prix_count,
            MIN(p.valeur) AS prix_min,
            MAX(p.maj) AS derniere_maj
        {from_sql}
        GROUP BY
            s.id, s.adresse, s.ville, s.cp, s.pop, s.latitude, s.longitude,
            d.dep_name, r.nom_region
        ORDER BY s.ville, s.cp, s.id
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    total = total_row["total"] if total_row else 0
    return {
        "rows": _normalize_station_rows(rows),
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": ceil(total / per_page) if total else 0,
    }


def get_station_detail(database: Database, station_id: int) -> dict | None:
    t = _tables(database)
    station = _one(
        database,
        f"""
        SELECT
            s.id,
            s.adresse,
            s.ville,
            s.cp,
            s.pop AS population_type,
            s.latitude,
            s.longitude,
            COALESCE(d.dep_name, 'Non renseigne') AS departement,
            d.num_dep,
            COALESCE(r.nom_region, 'Non renseignee') AS region
        FROM {t['station']} s
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        WHERE s.id = :station_id
        """,
        {"station_id": station_id},
    )
    if station is None:
        return None
    station = _normalize_station_rows([station])[0]

    prices = _rows(
        database,
        f"""
        SELECT c.nom AS carburant, p.valeur, p.maj
        FROM {t['prix']} p
        JOIN {t['carburant']} c ON c.id = p.carburant_id
        WHERE p.station_id = :station_id
        ORDER BY c.nom, p.maj DESC
        """,
        {"station_id": station_id},
    )
    services = _rows(
        database,
        f"""
        SELECT se.nom
        FROM {t['service']} se
        JOIN {t['station_service']} ss ON ss.service_id = se.id
        WHERE ss.station_id = :station_id
        ORDER BY se.nom
        """,
        {"station_id": station_id},
    )
    hours = _rows(
        database,
        f"""
        SELECT hj.jour_nom, hj.ferme, hj.ouverture, hj.fermeture, h.automate_24_24
        FROM {t['horaire']} h
        LEFT JOIN {t['horaire_jour']} hj ON hj.horaire_id = h.id
        WHERE h.station_id = :station_id
        ORDER BY hj.id
        """,
        {"station_id": station_id},
    )
    ruptures = _rows(
        database,
        f"""
        SELECT c.nom AS carburant, ru.debut, ru.fin, ru.type
        FROM {t['rupture']} ru
        JOIN {t['carburant']} c ON c.id = ru.carburant_id
        WHERE ru.station_id = :station_id
        ORDER BY ru.debut DESC
        """,
        {"station_id": station_id},
    )

    return {
        "station": station,
        "prices": prices,
        "services": services,
        "hours": hours,
        "ruptures": ruptures,
    }


def get_rupture_summary(database: Database, filters: QueryFilters) -> list[dict]:
    t = _tables(database)
    conditions = _rupture_conditions(database, filters)
    return _rows(
        database,
        f"""
        SELECT
            c.nom AS carburant,
            COALESCE(NULLIF(ru.type, ''), 'Non renseigne') AS type_rupture,
            COUNT(ru.id) AS ruptures,
            SUM(CASE WHEN ru.fin IS NULL OR ru.fin = '' THEN 1 ELSE 0 END) AS ruptures_ouvertes,
            MIN(ru.debut) AS premiere_rupture,
            MAX(ru.debut) AS derniere_rupture
        FROM {t['rupture']} ru
        JOIN {t['carburant']} c ON c.id = ru.carburant_id
        JOIN {t['station']} s ON s.id = ru.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        GROUP BY c.nom, COALESCE(NULLIF(ru.type, ''), 'Non renseigne')
        ORDER BY ruptures DESC, c.nom
        """,
        filters.as_params(),
    )


def get_ruptures_by_region(database: Database, filters: QueryFilters) -> list[dict]:
    t = _tables(database)
    conditions = _rupture_conditions(database, filters)
    return _rows(
        database,
        f"""
        SELECT
            COALESCE(r.nom_region, 'Non renseignee') AS region,
            c.nom AS carburant,
            COUNT(ru.id) AS ruptures
        FROM {t['rupture']} ru
        JOIN {t['carburant']} c ON c.id = ru.carburant_id
        JOIN {t['station']} s ON s.id = ru.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
        GROUP BY r.nom_region, c.nom
        ORDER BY ruptures DESC, region, c.nom
        """,
        filters.as_params(),
    )


def search_ruptures(
    database: Database,
    filters: QueryFilters,
    page: int = 1,
    per_page: int = 25,
) -> dict:
    t = _tables(database)
    params = {**filters.as_params(), "limit": per_page, "offset": (page - 1) * per_page}
    conditions = _rupture_conditions(database, filters)
    from_sql = f"""
        FROM {t['rupture']} ru
        JOIN {t['carburant']} c ON c.id = ru.carburant_id
        JOIN {t['station']} s ON s.id = ru.station_id
        LEFT JOIN {t['departement']} d ON d.id = s.departement_id
        LEFT JOIN {t['region']} r ON r.id = d.region_id
        {_where_sql(conditions)}
    """
    total_row = _one(
        database,
        f"SELECT COUNT(*) AS total {from_sql}",
        params,
    )
    rows = _rows(
        database,
        f"""
        SELECT
            ru.id,
            c.nom AS carburant,
            COALESCE(NULLIF(ru.type, ''), 'Non renseigne') AS type_rupture,
            ru.debut,
            ru.fin,
            s.id AS station_id,
            s.ville,
            s.cp,
            COALESCE(d.dep_name, 'Non renseigne') AS departement,
            COALESCE(r.nom_region, 'Non renseignee') AS region
        {from_sql}
        ORDER BY ru.debut DESC
        LIMIT :limit OFFSET :offset
        """,
        params,
    )
    total = total_row["total"] if total_row else 0
    return {
        "rows": rows,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": ceil(total / per_page) if total else 0,
    }
