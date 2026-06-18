from pathlib import Path

import pytest

from carburants_dashboard import create_app


ROOT_DIR = Path(__file__).resolve().parent.parent
LOCAL_DB = ROOT_DIR / "carburants.db"


@pytest.fixture()
def app():
    return create_app(
        {
            "TESTING": True,
            "DATABASE_URL": f"sqlite:///{LOCAL_DB}",
            "SECRET_KEY": "test",
        }
    )


@pytest.fixture()
def client(app):
    return app.test_client()


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/prix",
        "/stations",
        "/stations/1000001",
        "/ruptures",
    ],
)
def test_main_routes_render(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert b"Carburants" in response.data


def test_filters_are_accepted(client):
    response = client.get(
        "/prix",
        query_string={
            "carburant_id": "1",
            "region_id": "1",
            "date_start": "2024-01-01",
            "date_end": "2026-12-31",
        },
    )
    assert response.status_code == 200


def test_api_departements(client):
    response = client.get("/api/departements", query_string={"region_id": "1"})
    assert response.status_code == 200
    payload = response.get_json()
    assert isinstance(payload, list)


def test_api_stations(client):
    response = client.get("/api/stations", query_string={"ville": "Bourg"})
    assert response.status_code == 200
    payload = response.get_json()
    assert "rows" in payload
    assert "total" in payload


def test_station_population_is_rendered_as_value(client):
    response = client.get("/stations/44600010")
    assert response.status_code == 200
    assert b"Rurale" in response.data
    assert b"built-in method pop" not in response.data


def test_station_detail_falls_back_to_department_from_postcode(client):
    response = client.get("/stations/56700003")
    assert response.status_code == 200
    assert b"Station #56700003 56700" in response.data
    assert b"None 56700" not in response.data
    assert b"Morbihan" in response.data
    assert b"Bretagne" in response.data


def test_station_map_uses_readable_hover_labels(client):
    response = client.get("/stations")
    assert response.status_code == 200
    assert b"Code postal:" in response.data
    assert b"Prix min:" in response.data
