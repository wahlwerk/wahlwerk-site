"""The seats as they were published, for the build and its tests.

They stand in the golden tests of the engine: those of Berlin are typed in there from the final
reports, those of the other bodies are read from the published files of the archive. This module
reads them from there, so that no number is typed in twice.
"""

from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path
from types import ModuleType

GOLDEN = Path(__file__).parents[2] / "wahlwerk" / "tests" / "golden"


def _load(path: Path) -> ModuleType:
    """A golden test as a module, for the seats that stand in it."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"no module at {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


BERLIN = _load(GOLDEN / "de" / "be" / "test_abgeordnetenhaus.py")
LANDTAG = _load(GOLDEN / "de" / "test_landtag.py")
COMMONS = _load(GOLDEN / "uk" / "test_commons.py")
BUNDESTAG = _load(GOLDEN / "de" / "bund" / "test_bundestag.py")


def get_official(body: str, day: date) -> dict[str, int]:
    """The published seats per party, each seat with the party whose list won it.

    Raises
    ------
    KeyError
        If no result is on record for the election.
    """
    if body == BERLIN.BODY:
        return dict(BERLIN.PUBLISHED[day].seats)
    if body == COMMONS.BODY:
        if day not in COMMONS.ELECTIONS:
            raise KeyError(day)
        return dict(COMMONS.published_seats(day))
    if body == BUNDESTAG.BODY:
        if day not in BUNDESTAG.LAW_BY_DAY:
            raise KeyError(day)
        path = BUNDESTAG.ARCHIVE / BUNDESTAG.get_folder(body) / day.isoformat()
        found: dict[str, int] = {}
        # the seats of every Land added up; the winners of no party are counted apart
        for (_, option), (number, _) in BUNDESTAG.read_published(path).items():
            if option != BUNDESTAG.OTHERS:
                found[option] = (found[option] if option in found else 0) + number
        # seats the publisher books under another party go back to the list that won them
        if day in BUNDESTAG.BOOKED_UNDER:
            for (_, party), (other, number) in BUNDESTAG.BOOKED_UNDER[day].items():
                found[other] -= number
                found[party] = (found[party] if party in found else 0) + number
        return found
    seats, _ = LANDTAG.published(body, LANDTAG.folder(body, day))
    return {party: sum(both) for party, both in seats.items()}
