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


def get_official(body: str, day: date) -> dict[str, int]:
    """The published seats per party.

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
    seats, _ = LANDTAG.published(body, LANDTAG.folder(body, day))
    return {party: sum(both) for party, both in seats.items()}
