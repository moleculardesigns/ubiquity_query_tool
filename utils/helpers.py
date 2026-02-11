from __future__ import annotations

from datetime import datetime, timezone

from slugify import slugify as _slugify


def slugify_site_name(name: str) -> str:
    """Convert a site name to a safe filename slug.

    Example: "Molecular | 2PPark 1st Floor" -> "molecular_2ppark_1st_floor"
    """
    return _slugify(name, separator="_")


def make_timestamp() -> str:
    """Return an ISO-ish timestamp safe for directory names.

    Example: "2025-02-11T14-30-00"
    """
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H-%M-%S")
