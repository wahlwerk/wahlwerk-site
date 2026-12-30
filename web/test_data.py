"""The data files of the site against the published seats, and the workbench on changed laws.

The published seats are those of the golden tests of the engine, read from its repository beside
this one, so that they are typed in once.

    uv run --project ../wahlwerk pytest web/test_data.py
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

WEB = Path(__file__).parent
GOLDEN = WEB.parents[1] / "wahlwerk" / "tests" / "golden" / "de"
sys.path.insert(0, str(WEB / "python"))

import workbench  # noqa: E402

FILES = sorted((WEB / "src" / "data" / "elections").glob("*.json"))
LAWS = json.loads((WEB / "src" / "data" / "laws.json").read_text(encoding="utf-8"))


def load(path: Path) -> ModuleType:
    """A golden test as a module, for the seats that stand in it."""
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


BERLIN, LANDTAG = load(GOLDEN / "be" / "test_abgeordnetenhaus.py"), load(GOLDEN / "test_landtag.py")


def get_published(body: str, day: date) -> dict[str, int]:
    """The published seats per party."""
    if body == BERLIN.BODY:
        return dict(BERLIN.PUBLISHED[day].seats)
    seats, _ = LANDTAG.published(body, LANDTAG.folder(body, day))
    return {party: sum(both) for party, both in seats.items()}


def ask(slug: str, draft: list[dict[str, Any]]) -> dict[str, Any]:
    """What the page gets for a draft."""
    votes = (WEB / "static" / "votes" / f"{slug}.json").read_text(encoding="utf-8")
    reply: dict[str, Any] = json.loads(workbench.answer(slug, votes, json.dumps(draft)))
    return reply


def get_step(draft: list[dict[str, Any]], kind: str) -> dict[str, Any]:
    """The first step of a kind in a draft."""
    found: dict[str, Any] = next(
        entry
        for part in draft
        for step in part["steps"]
        for entry in (step, *(step["block"] or ()))
        if workbench.NODES[entry["id"]].name == kind
    )
    return found


def test_every_golden_election_is_shown() -> None:
    shown = {(its["body"], date.fromisoformat(its["day"])) for its in map(read, FILES)}
    assert shown == {(BERLIN.BODY, day) for day in BERLIN.PUBLISHED} | set(LANDTAG.ELECTIONS)


def read(path: Path) -> dict[str, Any]:
    election: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return election


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_seats_equal_the_published_result(path: Path) -> None:
    election = read(path)
    seats = {party["id"]: party["seats"] for party in election["parties"]}
    assert seats == get_published(election["body"], date.fromisoformat(election["day"]))
    assert election["size"] == sum(seats.values())


@pytest.mark.parametrize("day", BERLIN.PUBLISHED, ids=str)
def test_seats_per_bezirk_equal_the_published_result(day: date) -> None:
    election = read(WEB / "src" / "data" / "elections" / f"berlin-{day.year}.json")
    last = election["lists"][election["steps"][-1]["lists"]]
    units = sorted(election["places"])
    for party, seats in BERLIN.PUBLISHED[day].final.items():
        shown = tuple(last[party][unit] if unit in last[party] else 0 for unit in units)
        assert shown == seats, party


def test_a_step_that_is_off_blocks_those_that_need_it() -> None:
    draft = workbench.get_draft("de.be.lwahlg.2006")
    threshold = get_step(draft, "ApplyThreshold")
    threshold["off"] = True
    reply = ask("berlin-2023", draft)
    assert reply["result"] is None
    first = reply["problems"][0]
    assert workbench.NODES[first["key"]].name == "SetSeatsToApportion"
    assert first["missing"][0]["why"] == "off"
    assert first["missing"][0]["by"] == threshold["key"]


def test_a_step_that_stands_too_late_is_named() -> None:
    draft = workbench.get_draft("de.st.lwg.2021")
    steps = next(part["steps"] for part in draft if part["phase"] == "allocate")
    steps[0], steps[1] = steps[1], steps[0]
    reply = ask("sachsen-anhalt-2021", draft)
    assert reply["problems"][0]["missing"] == [
        {"fact": "seats_to_apportion", "why": "later", "by": steps[1]["key"]}
    ]


def test_without_its_loop_the_overhang_stays_without_levelling() -> None:
    draft = workbench.get_draft("de.be.lwahlg.2006")
    get_step(draft, "RaiseInProportion")["off"] = True
    result = ask("berlin-2023", draft)["result"]
    # 130 seats and the published overhang of the CDU
    assert result["size"] == 130 + sum(BERLIN.PUBLISHED[date(2023, 2, 12)].overhang.values())


def test_a_threshold_of_zero_lets_more_parties_in() -> None:
    draft = workbench.get_draft("de.st.lwg.2021")
    get_step(draft, "ApplyThreshold")["set"] = {"share": 0}
    result = ask("sachsen-anhalt-2021", draft)["result"]
    assert len(result["parties"]) > 6


@pytest.mark.parametrize("value", [-1, 101, "five"])
def test_a_wrong_setting_stops_with_a_reason(value: object) -> None:
    draft = workbench.get_draft("de.st.lwg.2021")
    get_step(draft, "ApplyThreshold")["set"] = {"share": value}
    reply = ask("sachsen-anhalt-2021", draft)
    assert reply["result"] is None and reply["error"]["message"]


def test_the_engine_in_the_browser_is_the_engine_of_the_build() -> None:
    import zipfile

    import wahlwerk

    package = Path(wahlwerk.__file__).parent
    with zipfile.ZipFile(WEB / "static" / "python" / "wahlwerk.zip") as archive:
        for name in archive.namelist():
            file = WEB / "python" / name if name == "workbench.py" else package.parent / name
            assert archive.read(name).decode() == file.read_text(encoding="utf-8"), name


def test_every_law_is_offered_where_it_runs() -> None:
    for path in FILES:
        election = read(path)
        assert LAWS["offered"][election["slug"]][0] == election["law"]["id"]
