"""The map of the page of all elections: outlines of the archive as paths of one drawing.

Everything is in km on one flat map, so that a country is the same drawing, only seen closer.
The projection is Lambert's of equal area, around a point between the two countries.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

CENTRE = (4.0, 53.0)  # longitude and latitude, in degrees
RADIUS = 6371.0  # km
MARGIN = 1.08  # room around what a view shows
# an area lower than this, in km, has its name above it, this far from its upper edge
LOW, ABOVE = 60.0, 14.0

Point = tuple[float, float]
Ring = list[Point]


def project(longitude: float, latitude: float) -> Point:
    """A place on the map, in km from its centre, y downwards."""
    turn = math.radians(longitude - CENTRE[0])
    height, middle = math.radians(latitude), math.radians(CENTRE[1])
    cosine = math.sin(middle) * math.sin(height)
    cosine += math.cos(middle) * math.cos(height) * math.cos(turn)
    factor = RADIUS * math.sqrt(2 / (1 + cosine))
    x = math.cos(height) * math.sin(turn)
    y = math.cos(middle) * math.sin(height) - math.sin(middle) * math.cos(height) * math.cos(turn)
    return factor * x, -factor * y


def get_rings(geometry: dict[str, Any]) -> list[Ring]:
    """Every ring of an area on the map."""
    kind, coordinates = geometry["type"], geometry["coordinates"]
    if kind not in ("Polygon", "MultiPolygon"):
        raise ValueError(f"an outline is a Polygon or a MultiPolygon, not a {kind}")
    parts = [coordinates] if kind == "Polygon" else coordinates
    return [[project(*point) for point in ring] for part in parts for ring in part]


def write_path(rings: list[Ring], digits: int = 1) -> str:
    """The rings as the path of an SVG, in km with so many digits."""
    return "".join(
        "M" + "L".join(f"{x:.{digits}f} {y:.{digits}f}" for x, y in ring[:-1]) + "Z"
        for ring in rings
    )


def frame(rings: list[Ring]) -> dict[str, float]:
    """The square that shows all of the rings."""
    across = [x for ring in rings for x, _ in ring]
    down = [y for ring in rings for _, y in ring]
    size = max(max(across) - min(across), max(down) - min(down)) * MARGIN
    return {
        "x": round((min(across) + max(across) - size) / 2, 1),
        "y": round((min(down) + max(down) - size) / 2, 1),
        "size": round(size, 1),
    }


def get_map(archive: Path) -> dict[str, Any]:
    """The land around, the countries with the square that shows each, and their parts."""
    path = archive / "places" / "outlines" / "outlines.geojson"
    features = json.loads(path.read_text(encoding="utf-8"))["features"]
    rings = {its["id"]: get_rings(its["geometry"]) for its in features}

    def describe(feature: dict[str, Any]) -> dict[str, Any]:
        x, y = project(*feature["properties"]["label"])
        own = rings[feature["id"]]
        down = [height for ring in own for _, height in ring]
        if max(down) - min(down) < LOW:
            y = min(down) - ABOVE
        path = write_path(own)
        return {"key": feature["id"], "path": path, "label": [round(x, 1), round(y, 1)]}

    kinds = {
        kind: [its for its in features if its["properties"]["kind"] == kind]
        for kind in ("whole", "part", "around")
    }
    return {
        "frame": frame([ring for its in kinds["whole"] for ring in rings[its["id"]]]),
        "around": "".join(write_path(rings[its["id"]], 0) for its in kinds["around"]),
        "countries": [
            {**describe(its), "frame": frame(rings[its["id"]])} for its in kinds["whole"]
        ],
        "parts": [{**describe(its), "names": its["properties"]["names"]} for its in kinds["part"]],
    }
