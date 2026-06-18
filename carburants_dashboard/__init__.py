from __future__ import annotations

from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from . import charts
from .config import load_config
from .db.connection import Database
from .db import queries
from .filters import QueryFilters, parse_int


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).resolve().parent.parent / "templates"),
        static_folder=str(Path(__file__).resolve().parent.parent / "static"),
    )
    config = load_config(test_config)
    app.config.update(config)

    database = Database(
        app.config["DATABASE_URL"],
        schema=app.config.get("DB_SCHEMA"),
    )
    app.extensions["carburants_db"] = database

    @app.template_filter("number")
    def format_number(value):
        if value is None:
            return "-"
        return f"{int(value):,}".replace(",", " ")

    @app.template_filter("price")
    def format_price(value):
        if value is None:
            return "-"
        return f"{float(value):.3f} EUR/L"

    @app.template_filter("short_date")
    def format_short_date(value):
        if not value:
            return "-"
        text = str(value)
        return text[:10] if len(text) >= 10 else text

    @app.template_filter("population")
    def format_population(value):
        labels = {
            "R": "Rurale",
            "A": "Autoroute",
        }
        if value is None or value == "":
            return "-"
        return labels.get(str(value), str(value))

    @app.context_processor
    def inject_common() -> dict:
        def url_with_page(page: int) -> str:
            args = request.args.to_dict(flat=True)
            args["page"] = page
            return url_for(request.endpoint or "dashboard", **args)

        return {
            "app_name": "Carburants",
            "database_label": app.config["DATABASE_LABEL"],
            "url_with_page": url_with_page,
        }

    @app.errorhandler(RuntimeError)
    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error: Exception):
        return render_template("error.html", error=error), 500

    @app.get("/static/vendor/plotly.min.js")
    def plotly_bundle():
        return Response(charts.plotly_bundle_source(), mimetype="application/javascript")

    @app.get("/health")
    def health():
        queries.check_connection(database)
        return jsonify({"status": "ok", "database": database.url_for_display})

    @app.get("/")
    def dashboard():
        filters = QueryFilters.from_args(request.args)
        options = queries.get_filter_options(database)
        kpis = queries.get_kpis(database, filters)
        price_summary = queries.get_price_summary(database, filters)
        station_distribution = queries.get_station_distribution(database, filters)
        latest_prices = queries.get_latest_prices(database, filters, limit=12)

        return render_template(
            "dashboard.html",
            filters=filters,
            options=options,
            kpis=kpis,
            price_summary=price_summary,
            latest_prices=latest_prices,
            charts={
                "price_summary": charts.price_summary_chart(price_summary),
                "station_distribution": charts.station_distribution_chart(station_distribution),
            },
        )

    @app.get("/prix")
    def prices():
        filters = QueryFilters.from_args(request.args)
        options = queries.get_filter_options(database)
        summary = queries.get_price_summary(database, filters)
        by_region = queries.get_price_by_region(database, filters)
        history = queries.get_price_history(database, filters)

        return render_template(
            "prices.html",
            filters=filters,
            options=options,
            summary=summary,
            by_region=by_region,
            history=history,
            charts={
                "summary": charts.price_summary_chart(summary),
                "by_region": charts.price_by_region_chart(by_region),
                "history": charts.price_history_chart(history),
            },
        )

    @app.get("/stations")
    def stations():
        filters = QueryFilters.from_args(request.args)
        page = max(parse_int(request.args.get("page")) or 1, 1)
        options = queries.get_filter_options(database)
        result = queries.search_stations(database, filters, page=page, per_page=25)

        return render_template(
            "stations.html",
            filters=filters,
            options=options,
            result=result,
            page=page,
            charts={
                "map": charts.station_map_chart(result["rows"]),
            },
        )

    @app.get("/stations/<int:station_id>")
    def station_detail(station_id: int):
        detail = queries.get_station_detail(database, station_id)
        if detail is None:
            return render_template("not_found.html", entity="station"), 404

        return render_template("station_detail.html", detail=detail)

    @app.get("/ruptures")
    def ruptures():
        filters = QueryFilters.from_args(request.args)
        page = max(parse_int(request.args.get("page")) or 1, 1)
        options = queries.get_filter_options(database)
        summary = queries.get_rupture_summary(database, filters)
        by_region = queries.get_ruptures_by_region(database, filters)
        result = queries.search_ruptures(database, filters, page=page, per_page=25)

        return render_template(
            "ruptures.html",
            filters=filters,
            options=options,
            summary=summary,
            by_region=by_region,
            result=result,
            page=page,
            charts={
                "summary": charts.rupture_summary_chart(summary),
                "by_region": charts.ruptures_by_region_chart(by_region),
            },
        )

    @app.get("/api/departements")
    def api_departements():
        region_id = parse_int(request.args.get("region_id"))
        return jsonify(queries.get_departements(database, region_id=region_id))

    @app.get("/api/prix/summary")
    def api_price_summary():
        filters = QueryFilters.from_args(request.args)
        return jsonify(queries.get_price_summary(database, filters))

    @app.get("/api/stations")
    def api_stations():
        filters = QueryFilters.from_args(request.args)
        page = max(parse_int(request.args.get("page")) or 1, 1)
        return jsonify(queries.search_stations(database, filters, page=page, per_page=25))

    @app.get("/api/ruptures")
    def api_ruptures():
        filters = QueryFilters.from_args(request.args)
        page = max(parse_int(request.args.get("page")) or 1, 1)
        return jsonify(queries.search_ruptures(database, filters, page=page, per_page=25))

    return app
