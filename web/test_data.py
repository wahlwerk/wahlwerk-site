"""The data files of the site against the published seats, and the workbench on changed laws.

The published seats are those of the golden tests of the engine, read from its repository beside
this one, so that they are typed in once.

    uv run --project ../wahlwerk pytest web/test_data.py
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

WEB = Path(__file__).parent
sys.path[:0] = [str(WEB), str(WEB / "python")]

import workbench  # noqa: E402
from wahlwerk.model import Mandate  # noqa: E402
from wahlwerk.systems import de  # noqa: E402

from archive import take_stock  # noqa: E402
from official import BERLIN, BUNDESTAG, COMMONS, LANDTAG, get_official  # noqa: E402
from outlines import get_map  # noqa: E402

FILES = sorted((WEB / "src" / "data" / "elections").glob("*.json"))
LAWS = json.loads((WEB / "src" / "data" / "laws.json").read_text(encoding="utf-8"))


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
    assert shown == (
        {(BERLIN.BODY, day) for day in BERLIN.PUBLISHED}
        | set(LANDTAG.ELECTIONS)
        | {(COMMONS.BODY, day) for day in COMMONS.ELECTIONS}
        | {(BUNDESTAG.BODY, day) for day in BUNDESTAG.LAW_BY_DAY}
    )


def read(path: Path) -> dict[str, Any]:
    election: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return election


def test_every_election_has_its_place_on_the_map() -> None:
    drawn = read(WEB / "src" / "data" / "map.json")
    assert drawn == get_map(WEB.parents[1] / "wahlwerk-data")
    places = {its["key"] for kind in ("countries", "parts") for its in drawn[kind]}
    assert {read(path)["body"].rsplit(".", 1)[0] for path in FILES} <= places


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_seats_equal_the_published_result(path: Path) -> None:
    election = read(path)
    seats = {party["id"]: party["seats"] for party in election["parties"]}
    assert (
        seats
        == election["official"]
        == get_official(election["body"], date.fromisoformat(election["day"]))
    )
    assert election["size"] == sum(seats.values()) + election["independent"]


@pytest.mark.parametrize("day", COMMONS.ELECTIONS, ids=str)
def test_members_without_a_party_equal_the_published_number(day: date) -> None:
    election = read(WEB / "src" / "data" / "elections" / f"united-kingdom-{day.year}.json")
    assert election["independent"] == COMMONS.ELECTIONS[day]
    assert election["size"] == 650 == sum(election["official"].values()) + election["independent"]
    # no party is owed a seat by its votes, so there is no threshold, overhang or list
    assert election["threshold"] is None and election["lists"] == []


REASONS = (
    # the seats are divided among the parts of the country by a count the votes do not have
    "holds no count of kind 'population'",
    # the law names the parts of the country that get seats, and these are others
    "the law gives seats to",
    # more seats are won than the party has, and no rule says which of its lists falls short
    "and its lists hold",
)
"""Why a law does not run on the votes of an election, as the engine says it."""


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_every_law_runs_on_every_election_or_the_votes_do_not_allow_it(path: Path) -> None:
    election = read(path)
    given = election["winners"] == "given"
    for law in set(LAWS["laws"]) - set(LAWS["offered"][election["slug"]]):
        reply = ask(election["slug"], workbench.get_draft(law, has_winners=given))
        if reply["error"] is None:
            # the winners are given, and the law ranks them by their votes, which are not on record
            lacks = [lack for its in reply["problems"] for lack in its["missing"]]
            assert given and any(lack["why"] == "off" for lack in lacks), law
            continue
        # the reason the page gives
        message = reply["error"]["message"]
        assert (given and "adds up no votes" in message) or any(
            reason in message for reason in REASONS
        ), f"{law}: {message}"


@pytest.mark.parametrize(("year", "won"), [(2015, "79"), (2019, "72")])
def test_a_chamber_too_small_for_the_seats_won_begins_with_them(year: int, won: str) -> None:
    slug = f"united-kingdom-{year}"
    result = ask(slug, workbench.get_draft("de.mv.lkwg.2011"))["result"]
    assert result["assumed"][-1] == {"kind": "size", "asked": "71", "used": won}
    assert result["size"] % 2 == 1  # as this law has it for a raised chamber


def test_a_law_of_another_place_says_what_it_assumes() -> None:
    def get_assumed(slug: str, law: str) -> list[tuple[str, str]]:
        result = ask(slug, workbench.get_draft(law))["result"]
        return [(its["kind"], its["asked"]) for its in result["assumed"]]

    assert get_assumed("berlin-2023", "de.be.lwahlg.2006") == []
    assert get_assumed("berlin-2023", "de.st.lwg.2021") == []
    assert get_assumed("sachsen-anhalt-2026", "de.be.lwahlg.2006") == [("whole", "bezirk")]
    assert get_assumed("berlin-2023", "uk.union.rpa.2010") == [
        ("vote", "vote"),
        ("unit", "constituency"),
    ]
    # the invalid votes are on record there, so none of them is assumed
    assert get_assumed("united-kingdom-2024", "de.be.lwahlg.2006") == [
        ("vote", "erststimme"),
        ("vote", "zweitstimme"),
        ("unit", "wahlkreis"),
        ("whole", "bezirk"),
    ]


def test_one_vote_in_every_wahlkreis_makes_a_chamber_of_the_wahlkreise() -> None:
    result = ask("berlin-2023", workbench.get_draft("uk.union.rpa.2010"))["result"]
    election = read(WEB / "src" / "data" / "elections" / "berlin-2023.json")
    won = {party: len(its["won"]) for party, its in election["seats"].items() if its["won"]}
    assert {party["id"]: party["seats"] for party in result["parties"]} == won
    assert result["size"] == 78


def test_a_long_loop_says_how_many_rounds_are_not_listed() -> None:
    result = ask("united-kingdom-2024", workbench.get_draft("de.mv.lkwg.2011"))["result"]
    rounds = sorted({step["round"] for step in result["steps"] if step["round"]})
    left_out = sum(step["left_out"] for step in result["steps"])
    assert left_out == rounds[-1] - len(rounds) > 0


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_the_seats_have_their_share_after_every_step(path: Path) -> None:
    for step in read(path)["steps"]:
        total = sum(count for _, count, _ in step["seats"])
        for row in step["rows"].values():
            if "given" in row:
                assert row["part"] == pytest.approx(100 * row["given"] / total, abs=0.051)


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
    seats = get_step(draft, "SetSeatsToApportion")
    seats["off"] = True
    reply = ask("berlin-2023", draft)
    assert reply["result"] is None
    first = reply["problems"][0]
    assert workbench.NODES[first["key"]].name == "ApportionSeats"
    assert first["missing"][0]["why"] == "off"
    assert first["missing"][0]["by"] == seats["key"]


THRESHOLDS = {
    "de.be.lwahlg.1990": ("ApplyThresholdPerPart", "berlin-2023"),
    "de.bund.bwahlg.1990": ("ApplyThresholdPerPart", "berlin-2023"),
    # these laws run only on votes that have what they divide the seats by
    "de.bund.wahlg.1949": ("ApplyThresholdPerUnit", "deutschland-1949"),
    "de.bund.wahlg.1953": ("ApplyThreshold", "deutschland-1953"),
    "de.bund.bwahlg.2013": ("ApplyThreshold", "deutschland-2013"),
    "de.bund.bwahlg.2020": ("ApplyThreshold", "deutschland-2021"),
}
"""The kind of threshold of a law and an election it runs on, where they are not the usual ones."""


@pytest.mark.parametrize("law", [law for law in LAWS["laws"] if law.startswith("de.")])
def test_a_threshold_that_is_off_lets_every_party_in(law: str) -> None:
    kind, slug = THRESHOLDS[law] if law in THRESHOLDS else ("ApplyThreshold", "berlin-2023")
    draft = workbench.get_draft(law)
    get_step(draft, kind)["off"] = True
    result = ask(slug, draft)["result"]
    assert "AdmitEveryParty" in {step["kind"] for step in result["steps"]}
    assert result["threshold"] is None
    before = ask(slug, workbench.get_draft(law))["result"]
    assert len(result["parties"]) > len(before["parties"])


def test_without_seats_for_units_all_come_from_the_lists() -> None:
    draft = workbench.get_draft("de.st.lwg.2021")
    get_step(draft, "ElectOnePerUnit")["off"] = True
    result = ask("berlin-2023", draft)["result"]
    assert result["size"] == 83
    assert all(not its["won"] and not its["overhang"] for its in result["seats"].values())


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


def get_entries(draft: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every step of a draft, those inside a loop included."""
    steps = [entry for part in draft for entry in part["steps"]]
    return [inner for entry in steps for inner in (entry, *(entry["block"] or ()))]


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_the_quick_changes_run_on_every_election(path: Path) -> None:
    """The page offers them as one click, so none of them may lead to a law that cannot run."""
    election = read(path)
    for change in ("none", "low", "level", "d_hondt", "sainte_lague"):
        given = election["winners"] == "given"
        draft = workbench.get_draft(election["law"]["id"], has_winners=given)
        for entry in get_entries(draft):
            kind = workbench.NODES[entry["id"]].name
            if kind.startswith("ApplyThreshold") and change in ("none", "low"):
                entry["set"] = {"share": 0 if change == "none" else 3}
            elif kind == "RaiseUntilBalanced" and change == "level":
                entry["set"] = {"limit": 0}
            elif entry["block"] and change == "level":
                entry["off"] = True
            elif kind == "ApportionSeats" and change in workbench.METHODS:
                entry["set"] = {"method": change}
        reply = ask(election["slug"], draft)
        assert reply["result"], (change, reply["problems"], reply["error"])


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_every_seat_is_accounted_for(path: Path) -> None:
    election = read(path)
    for party in election["parties"]:
        its = election["seats"][party["id"]]
        lists = sum(count for _, count in its["lists"])
        assert len(its["won"]) + lists == party["seats"]
        by_votes = (its["owed"], its["overhang"], its["levelling"])
        if election["unit"] == "constituency":
            assert by_votes == (None, None, None)
        else:
            assert sum(by_votes) == party["seats"]
        assert all(winner["lead"] is None or winner["lead"] >= 0 for winner in its["won"])


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_a_won_seat_is_that_of_the_first_in_its_wahlkreis(path: Path) -> None:
    election = read(path)
    file = WEB / "static" / "districts" / path.name
    assert file.exists() == (election["winners"] == "counted")
    if not file.exists():
        return
    units = read(file)["units"]
    for party, its in election["seats"].items():
        for won in its["won"]:
            rows, valid = units[won["unit"]]["rows"], units[won["unit"]]["valid"]
            assert rows[0] == [party, won["votes"], won["share"]]
            assert won["lead"] == rows[0][1] - rows[1][1]
            assert won["has_majority"] == (2 * won["votes"] > valid)
            assert sum(row[1] for row in rows) == valid


@pytest.mark.parametrize(
    "day", [day for day, its in BERLIN.PUBLISHED.items() if its.overhang], ids=str
)
def test_overhang_and_levelling_equal_the_published_result(day: date) -> None:
    seats = read(WEB / "src" / "data" / "elections" / f"berlin-{day.year}.json")["seats"]
    for kind in ("overhang", "levelling"):
        shown = {party: its[kind] for party, its in seats.items() if its[kind]}
        assert shown == getattr(BERLIN.PUBLISHED[day], kind)


def test_a_majority_can_be_formed_from_the_seats() -> None:
    election = read(WEB / "src" / "data" / "elections" / "berlin-2023.json")
    half = election["majorities"]["half"]
    assert half["needed"] == 80
    assert ["cdu", "spd"] in half["groups"]
    # two thirds are reached with exactly two thirds: 106 of 159
    assert election["majorities"]["two_thirds"]["needed"] == 106


@pytest.mark.parametrize(
    "plan", ["semicircle", "horseshoe", "circle", "opposing_benches", "classroom"]
)
def test_a_chamber_is_drawn_in_every_plan(plan: str) -> None:
    question = {
        "seats": [["cdu", 40], ["spd", 30], [None, 1]],
        "plan": plan,
        "left": ["spd"],
        "majority": 36,
        "has_seats": True,
        "width": 440,
    }
    drawing = workbench.draw(json.dumps(question))
    assert drawing.count("<circle") == 71
    # the chosen party sits first, and the line of the majority is there
    assert drawing.index('id="party-spd"') < drawing.index('id="party-cdu"')
    assert 'class="dimension"' in drawing
    shape = workbench.draw(json.dumps({**question, "has_seats": False, "majority": None}))
    assert "<circle" not in shape and 'class="dimension"' not in shape


def test_a_number_of_seats_has_its_possible_majorities() -> None:
    election = read(WEB / "src" / "data" / "elections" / "berlin-2023.json")
    seats = [[party["id"], party["seats"]] for party in election["parties"]]
    for kind in ("half", "two_thirds"):
        its = election["majorities"][kind]
        question = {"seats": seats, "needed": its["needed"]}
        assert json.loads(workbench.list_groups(json.dumps(question))) == its["groups"]
    assert json.loads(workbench.list_groups(json.dumps({"seats": seats, "needed": 160}))) == []


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_the_first_drawing_of_an_election_lies_in_a_file(path: Path) -> None:
    election = read(path)
    names = [path.stem] + [f"{path.stem}-government"] * bool(election["government"])
    for name in names:
        drawing = (WEB / "static" / "chambers" / f"{name}.svg").read_text(encoding="utf-8")
        assert drawing.count("<circle") == election["size"]
        assert ('class="dimension"' in drawing) == name.endswith("-government")


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_the_chamber_fills_step_by_step(path: Path) -> None:
    election = read(path)
    final = [[party["id"], party["seats"], party["seats"]] for party in election["parties"]]
    steps = election["steps"]
    assert steps[-1]["seats"] == [*final, [None, *[election["independent"]] * 2]]
    for step, place in zip(steps, election["drawn"], strict=True):
        assert all(0 <= given <= seats for _, seats, given in step["seats"])
        total = sum(seats for _, seats, _ in step["seats"])
        # more than the size of the chamber only by overhang that is not levelled yet
        assert total >= step["size"]
        assert election["drawings"][place].count("<circle") == total
        rows = step["rows"]
        for party, _, given in step["seats"]:
            assert rows[party or "other"].get("given", 0) == given
    won = next(step for step in steps if "won" in step["rows"][final[0][0]])
    for party, seats, given in won["seats"][:-1]:
        assert seats == given == won["rows"][party]["won"]


def test_overhang_stands_beyond_the_size_until_it_is_levelled() -> None:
    steps = read(WEB / "src" / "data" / "elections" / "sachsen-anhalt-2021.json")["steps"]
    first = next(step for step in steps if "overhang" in step["changed"])
    assert (first["size"], sum(seats for _, seats, _ in first["seats"])) == (83, 89)


def test_a_seat_that_a_larger_chamber_adds_is_open_until_it_is_shared_out() -> None:
    steps = read(WEB / "src" / "data" / "elections" / "mecklenburg-vorpommern-2021.json")["steps"]
    raised = [place for place, step in enumerate(steps) if step["text"] == "RaiseUntilBalanced"]
    assert raised
    for place in raised:
        before, after = steps[place - 1], steps[place]
        assert after["size"] == before["size"] + 1
        # the seats of the parties stay, and the new one belongs to none of them yet
        assert after["seats"][:-1] == before["seats"][:-1]
        assert after["seats"][-1] == [None, before["seats"][-1][1] + 1, before["seats"][-1][2]]


def test_a_value_is_written_as_the_code_that_makes_it() -> None:
    mandate = Mandate("ewk-1", "spd", won_in="1")
    assert workbench.write_value(mandate) == repr(mandate)
    assert workbench.write_value({"b10": 1, None: 3, "b9": 2}) == "{'b9': 2, 'b10': 1, None: 3}"
    assert workbench.write_value((1,)) == "(1,)"
    long = workbench.write_value({str(number): number for number in range(20)})
    assert long.startswith("{\n    '0': 0,\n    '1': 1,") and long.endswith("...  # 8 more\n}")


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_every_fact_a_step_wrote_is_there_to_be_read(path: Path) -> None:
    for step in json.loads(path.read_text(encoding="utf-8"))["steps"]:
        assert list(step["facts"]) == step["writes"]
        assert step["entry"].startswith("Entry(")


STOCK = json.loads((WEB / "src" / "data" / "archive.json").read_text(encoding="utf-8"))


def test_the_archive_page_has_every_election_of_the_archive() -> None:
    folders = list((WEB.parents[1] / "wahlwerk-data" / "elections").rglob("election.toml"))
    assert len(STOCK["elections"]) == len(folders)
    worked = [its for its in STOCK["elections"] if its["slug"]]
    assert {its["slug"] for its in worked} == {path.stem for path in FILES}
    # what is worked out has a law and the seats to compare with
    assert all(its["law"] and its["published"] for its in worked)


def write_record(folder: Path, name: str, text: str) -> None:
    """A record of an archive that is made up for a test."""
    folder.mkdir(parents=True)
    (folder / name).write_text(text, encoding="utf-8")


def test_a_vote_in_the_chamber_belongs_to_the_last_election_before_it(tmp_path: Path) -> None:
    body = de.LWG_2021.body
    for day in ("2021-06-06", "2026-09-06"):
        write_record(
            tmp_path / "elections" / day,
            "election.toml",
            f'body = "{body}"\ndate = {day}\n[source]\npublisher = "nobody"\nurl = "none"\n',
        )
    vote = 'body = "{}"\ndate = {}\nmatter = "motion"\nsubject = "made up"\n'
    write_record(tmp_path / "divisions" / "one", "division.toml", vote.format(body, "2026-05-20"))
    names = {de.LWG_2021.id: "its law"}  # every other law goes by its title
    first, second = take_stock(tmp_path, de.LAWS, names, {})["elections"]
    assert (first["day"], first["divisions"]) == ("2026-09-06", [])
    assert [its["day"] for its in second["divisions"]] == ["2026-05-20"]
    assert first["law"] == {"id": de.LWG_2021.id, "short": "its law"}
    assert not first["published"] and first["slug"] is None

    write_record(tmp_path / "divisions" / "two", "division.toml", vote.format(body, "2020-01-01"))
    with pytest.raises(ValueError, match="older than every election"):
        take_stock(tmp_path, de.LAWS, names, {})
