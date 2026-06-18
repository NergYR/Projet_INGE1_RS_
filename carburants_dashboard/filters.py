from __future__ import annotations

from dataclasses import dataclass
from datetime import date


def parse_int(value: str | int | None) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        return None


def clean_text(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


@dataclass(frozen=True)
class QueryFilters:
    carburant_id: int | None = None
    region_id: int | None = None
    departement_id: int | None = None
    service_id: int | None = None
    ville: str | None = None
    date_start: str | None = None
    date_end: str | None = None

    @classmethod
    def from_args(cls, args) -> "QueryFilters":
        return cls(
            carburant_id=parse_int(args.get("carburant_id")),
            region_id=parse_int(args.get("region_id")),
            departement_id=parse_int(args.get("departement_id")),
            service_id=parse_int(args.get("service_id")),
            ville=clean_text(args.get("ville")),
            date_start=parse_date(args.get("date_start")),
            date_end=parse_date(args.get("date_end")),
        )

    def as_params(self) -> dict:
        params = {
            "carburant_id": self.carburant_id,
            "region_id": self.region_id,
            "departement_id": self.departement_id,
            "service_id": self.service_id,
            "date_start": self.date_start,
            "date_end": self.date_end,
        }
        if self.ville:
            params["ville"] = f"%{self.ville.lower()}%"
        return {key: value for key, value in params.items() if value is not None}

    def without_service(self) -> "QueryFilters":
        return QueryFilters(
            carburant_id=self.carburant_id,
            region_id=self.region_id,
            departement_id=self.departement_id,
            ville=self.ville,
            date_start=self.date_start,
            date_end=self.date_end,
        )
