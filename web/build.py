"""Write the data of the new site: the elections, the laws, and what the browser needs to run them.

Every number on a page comes from here, and every number here from the engine. The words are in
``src/texts/``, one file per language with the same keys. The build stops when a text is
missing in one of them.

    uv run --project ../wahlwerk python web/build.py
"""

from __future__ import annotations

import json
import re
import sys
import zipfile
from dataclasses import dataclass
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, cast

import wahlwerk
from wahlwerk import Law, LawRegistry
from wahlwerk.facts import Fact
from wahlwerk.io import get_folder, read_bundle, read_winners
from wahlwerk.io.files import read_toml
from wahlwerk.rules import (
    MANDATES_UNIT,
    get_ballot,
    get_election_inputs,
    leave_out_section,
)
from wahlwerk.systems import de, uk

WEB = Path(__file__).parent
sys.path[:0] = [str(WEB), str(WEB / "python")]

import workbench  # noqa: E402 -- it lies beside the site, not in a package

import archive  # noqa: E402
from archive import take_stock  # noqa: E402
from official import get_official  # noqa: E402
from outlines import get_map  # noqa: E402

ARCHIVE = WEB.parents[1] / "wahlwerk-data"
DOCS = "https://github.com/wahlwerk/wahlwerk/blob/main/docs/laws"
REGISTRY = LawRegistry([*de.LAWS, *uk.LAWS])
FIRST_VOTES = "erststimme"


@dataclass(frozen=True)
class Shown:
    """An election the site shows. A golden test of the engine compares each with its result."""

    land: str  # the first part of its address: the Land, or the country
    body: str
    day: date
    has_winners: bool = False  # the winners of the Wahlkreise are given, not worked out

    @property
    def slug(self) -> str:
        """Its address."""
        return f"{self.land}-{self.day.year}"


SAXONY_ANHALT, MECKLENBURG, BERLIN = (
    ("sachsen-anhalt", "de.st.landtag"),
    ("mecklenburg-vorpommern", "de.mv.landtag"),
    ("berlin", "de.be.abgeordnetenhaus"),
)
UNITED_KINGDOM = ("united-kingdom", "uk.union.commons")
GERMANY = ("deutschland", "de.bund.bundestag")
# every election to the Bundestag, the latest first; 2024 is that of 2021 after its repeat
DAYS_GERMANY = (
    date(2025, 2, 23),
    date(2024, 2, 11),
    date(2021, 9, 26),
    date(2017, 9, 24),
    date(2013, 9, 22),
    date(2009, 9, 27),
    date(2005, 9, 18),
    date(2002, 9, 22),
    date(1998, 9, 27),
    date(1994, 10, 16),
    date(1990, 12, 2),
    date(1987, 1, 25),
    date(1983, 3, 6),
    date(1980, 10, 5),
    date(1976, 10, 3),
    date(1972, 11, 19),
    date(1969, 9, 28),
    date(1965, 9, 19),
    date(1961, 9, 17),
    date(1957, 9, 15),
    date(1953, 9, 6),
    date(1949, 8, 14),
)
SHOWN = (
    *(Shown(*GERMANY, day) for day in DAYS_GERMANY),
    Shown(*SAXONY_ANHALT, date(2026, 9, 6)),
    Shown(*SAXONY_ANHALT, date(2021, 6, 6)),
    Shown(*MECKLENBURG, date(2026, 9, 20)),
    Shown(*MECKLENBURG, date(2021, 9, 26)),
    Shown(*MECKLENBURG, date(2016, 9, 4)),
    Shown(*MECKLENBURG, date(2011, 9, 4)),
    Shown(*BERLIN, date(2026, 9, 20)),
    Shown(*BERLIN, date(2023, 2, 12)),
    Shown(*BERLIN, date(2021, 9, 26)),
    Shown(*BERLIN, date(2016, 9, 18)),
    Shown(*BERLIN, date(2011, 9, 18)),
    Shown(*BERLIN, date(2006, 9, 17)),
    Shown(*BERLIN, date(2001, 10, 21)),
    Shown(*BERLIN, date(1999, 10, 10)),
    Shown(*BERLIN, date(1995, 10, 22)),
    Shown(*BERLIN, date(1990, 12, 2), has_winners=True),
    Shown(*UNITED_KINGDOM, date(2024, 7, 4)),
    Shown(*UNITED_KINGDOM, date(2019, 12, 12)),
    Shown(*UNITED_KINGDOM, date(2017, 6, 8)),
    Shown(*UNITED_KINGDOM, date(2015, 5, 7)),
    Shown(*UNITED_KINGDOM, date(2010, 5, 6)),
)


# ------------------------------------------------------------------
# Texts
# ------------------------------------------------------------------
def read_texts() -> dict[str, dict[str, Any]]:
    """The texts of every language, after checking that they have the same keys and places.

    Raises
    ------
    ValueError
        If a text is missing or empty in one language, or its ``{places}`` differ.
    """
    texts = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((WEB / "src" / "texts").glob("*.json"))
    }

    def flatten(value: Any, key: str = "") -> dict[str, list[str]]:
        if isinstance(value, dict):
            found: dict[str, list[str]] = {}
            for name, inner in value.items():
                found |= flatten(inner, f"{key}.{name}")
            return found
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"the text {key!r} is empty")
        return {key: sorted(set(re.findall(r"\{(\w+)\}", value)))}

    flat = {language: flatten(value) for language, value in texts.items()}
    first = flat["en"]
    for language, found in flat.items():
        differ = sorted(
            key for key in first.keys() | found.keys() if first.get(key) != found.get(key)
        )
        if differ:
            raise ValueError(f"the texts of 'en' and {language!r} differ in {differ}")
    return texts


def check_steps(slug: str, steps: list[dict[str, Any]], texts: dict[str, dict[str, Any]]) -> None:
    """Every step has its text, and every number named under it a value.

    Raises
    ------
    ValueError
        If a text or a value is missing.
    """
    for language, words in texts.items():
        for number, step in enumerate(steps, start=1):
            where = f"{language}, {slug}, step {number}"
            if step["phase"] not in words["phases"]:
                raise ValueError(f"{where}: no name for the phase {step['phase']!r}")
            if step["text"] not in words["steps"]:
                raise ValueError(f"{where}: no text for {step['text']!r}")
            missing = sorted(
                words["steps"][step["text"]].get("numbers", {}).keys() - step["values"].keys()
            )
            if missing:
                raise ValueError(f"{where} ({step['text']}): no value for {missing}")


def check_nodes(nodes: dict[str, dict[str, Any]], texts: dict[str, dict[str, Any]]) -> None:
    """Every step of a law, every setting and every fact has its words.

    Raises
    ------
    ValueError
        If one of them has none.
    """
    asked = {
        "rules": {node["kind"] for node in nodes.values()},
        "steps": {node["text"] for node in nodes.values()},
        "settings": {its["name"] for node in nodes.values() for its in node["settings"]},
        "facts": {fact for node in nodes.values() for fact in (*node["reads"], *node["writes"])},
        "methods": set(workbench.METHODS),
    }
    for language, words in texts.items():
        for part, names in asked.items():
            missing = sorted(names - words[part].keys())
            if missing:
                raise ValueError(f"{language}: no {part} for {missing}")


def check_stock(stock: dict[str, Any], texts: dict[str, dict[str, Any]]) -> None:
    """Every body of the archive has its name, and every kind of vote in a chamber its word.

    Raises
    ------
    ValueError
        If one of them has none.
    """
    asked = {
        "bodies": {election["body"] for election in stock["elections"]},
        "matters": {
            division["matter"]
            for election in stock["elections"]
            for division in election["divisions"]
        },
    }
    for language, words in texts.items():
        for part, names in asked.items():
            missing = sorted(names - words[part].keys())
            if missing:
                raise ValueError(f"{language}: no {part} for {missing}")


# ------------------------------------------------------------------
# Elections
# ------------------------------------------------------------------
WIDTH_DRAWING = 440
"""The width of a drawing in pixels; the page sets how large it is shown."""

PLANS = {"united-kingdom": "opposing_benches"}
"""How the seats stand when a page opens, where it is not the semicircle."""

PARTY_FILES = ("de/de.bund.json", "uk/uk.union.json")


def get_names() -> dict[str, str]:
    """The name of every party on record, the short one where it has one.

    Raises
    ------
    ValueError
        If two countries use the same id for a party.
    """
    names: dict[str, str] = {}
    for file in PARTY_FILES:
        parties = json.loads((ARCHIVE / "parties" / file).read_text(encoding="utf-8"))["parties"]
        twice = sorted(names.keys() & parties.keys())
        if twice:
            raise ValueError(f"{file}: the party ids {twice} stand in another country too")
        names |= {party: entry.get("short_name", entry["name"]) for party, entry in parties.items()}
    return names


def get_government(slug: str, seats: dict[str, int]) -> dict[str, Any] | None:
    """The first government after an election, or nothing where none is on record.

    Raises
    ------
    ValueError
        If a party of it has no seats.
    """
    governments = cast("dict[str, dict[str, Any]]", read_toml(WEB / "governments.toml"))
    unknown = sorted(governments.keys() - {shown.slug for shown in SHOWN})
    if unknown:
        raise ValueError(f"governments.toml: no election {unknown}")
    if slug not in governments:
        return None
    strange = sorted(set(governments[slug]["parties"]) - seats.keys())
    if strange:
        raise ValueError(f"governments.toml, {slug}: no seats for {strange}")
    return governments[slug]


def get_places(body: str, day: date) -> dict[str, str]:
    """The name of every unit of a body that has one on a day, by its id.

    These are the Bezirke of Berlin, and the constituencies of the United Kingdom. A body
    without a file of names has none.
    """
    country, land, _ = body.split(".")
    path = ARCHIVE / "places" / country / f"{country}.{land}.json"
    if not path.exists():
        return {}
    periods = json.loads(path.read_text(encoding="utf-8"))["periods"]
    found = [its for its in periods if date.fromisoformat(its["first_election"]) <= day]
    units: dict[str, str] = found[-1]["units"]
    return units


def draw(
    seats: list[list[Any]], plan: str, *, left: list[str] | None = None, majority: int | None = None
) -> str:
    """A chamber of seats per party, with some parties on the left and the line of a majority."""
    return workbench.draw(
        json.dumps(
            {
                "seats": seats,
                "plan": plan,
                "left": left or [],
                "majority": majority,
                "has_seats": True,
                "width": WIDTH_DRAWING,
            }
        )
    )


def get_seats(result: dict[str, Any]) -> list[list[Any]]:
    """The seats of each party in a result, and those of members without one."""
    seats: list[list[Any]] = [[party["id"], party["seats"]] for party in result["parties"]]
    return [*seats, [None, result["independent"]]] if result["independent"] else seats


def draw_steps(result: dict[str, Any], plan: str, government: list[str]) -> dict[str, Any]:
    """The chamber after each step, as the page opens with it: each drawing once.

    The government sits on the left as soon as it has a seat, behind the line of one half.
    ``drawn`` holds for every step the place of its drawing. ``formed`` is the chamber for the
    list of all elections, without the line.
    """
    drawings: list[str] = []
    drawn: list[int] = []
    for step in result["steps"]:
        seats = [[party, count] for party, count, _ in step["seats"]]
        left = [party for party, count in seats if count and party in government]
        line = step["needed"]["half"] if left else None
        drawing = draw(seats, plan, left=left, majority=line)
        if drawing not in drawings:
            drawings.append(drawing)
        drawn.append(drawings.index(drawing))
    # where two sides face each other, the government has one of them
    left = government if plan == "opposing_benches" else []
    return {
        "drawings": drawings,
        "drawn": drawn,
        "formed": draw(get_seats(result), plan, left=left),
    }


def write_chambers(election: dict[str, Any]) -> None:
    """The published chamber as the page to try laws opens with it, so that it needs no engine."""
    folder = WEB / "static" / "chambers"
    folder.mkdir(parents=True, exist_ok=True)
    slug, plan, government = election["slug"], election["plan"], election["government"]
    seats = get_seats(election)
    files = {slug: draw(seats, plan)}
    if government:
        needed = election["majorities"]["half"]["needed"]
        left = government["parties"]
        files[f"{slug}-government"] = draw(seats, plan, left=left, majority=needed)
    for name, drawing in files.items():
        (folder / f"{name}.svg").write_text(drawing, encoding="utf-8", newline="\n")


def get_law(shown: Shown) -> Law:
    """The law an election was held under."""
    law = archive.get_law(REGISTRY, shown.body, shown.day)
    if law is None:
        raise ValueError(f"{shown.slug}: no law is on record for its day")
    return law


def build_election(
    shown: Shown, names: dict[str, str]
) -> tuple[dict[str, Any], dict[Fact, object]]:
    """Run one election and gather what its page shows, and the inputs it was run with."""
    law = get_law(shown)
    folder = ARCHIVE / "elections" / get_folder(shown.body) / shown.day.isoformat()
    bundle = read_bundle(folder)
    # every law is offered every input, so that a law of another body can be tried
    inputs: dict[Fact, object] = get_election_inputs(bundle, workbench.INPUTS)
    protocol = law.protocol
    ballot = get_ballot(law.protocol)
    level = ballot.level_unit
    # a paper with one vote has no second votes to speak of
    kind = f"{level}.{ballot.section_unit}" if ballot.section_unit == workbench.ONE_VOTE else level
    if shown.has_winners:
        inputs[MANDATES_UNIT] = read_winners(folder, bundle.hierarchies["electoral"], level=level)
        protocol = leave_out_section(protocol, FIRST_VOTES)
    result = workbench.get_result(protocol, inputs, names)
    government = get_government(shown.slug, official := get_official(shown.body, shown.day))
    plan = PLANS.get(shown.land, "semicircle")
    country, land, *rest = law.id.split(".")
    has_lists = any(len(its) > 1 for table in result["lists"] for its in table.values())
    return {
        "slug": shown.slug,
        "land": shown.land,
        "body": shown.body,
        "day": shown.day.isoformat(),
        "law": {
            "id": law.id,
            "short": workbench.LAWS[law.id][1],
            "docs": f"{DOCS}/{country}/{land}/{'.'.join(rest)}.md",
        },
        "source": {key: bundle.source[key] for key in ("publisher", "url", "licence")},
        "winners": "given" if shown.has_winners else "counted",
        # the kind of unit in which one person each is elected; the texts speak of it
        "unit": kind,
        "places": get_places(shown.body, shown.day) if has_lists else {},
        # as published, beside our own calculation
        "official": official,
        "government": government,
        **result,
        # how the seats stand when a page opens
        "plan": plan,
        **draw_steps(result, plan, government["parties"] if government else []),
        "built": date.today().isoformat(),
    }, inputs


def get_offered(
    shown: Shown, election: dict[str, Any], packed: str, texts: dict[str, dict[str, Any]]
) -> list[str]:
    """The laws that can be run on an election, the one in force first.

    Raises
    ------
    ValueError
        If the small file of the votes does not lead to the same result as the archive.
    """
    offered = []
    for law_id in sorted(workbench.LAWS, key=lambda its: its != election["law"]["id"]):
        draft = workbench.get_draft(law_id, has_winners=shown.has_winners)
        reply = json.loads(workbench.answer(shown.slug, packed, json.dumps(draft)))
        if reply["result"] is None:
            continue
        check_steps(f"{shown.slug} under {law_id}", reply["result"]["steps"], texts)
        offered.append(law_id)
        if law_id == election["law"]["id"]:
            differ = [key for key, value in reply["result"].items() if value != election[key]]
            if differ:
                raise ValueError(
                    f"{shown.slug}: the small file of the votes differs in {differ}: "
                    f"{[(reply['result'][key], election[key]) for key in differ][:1]}"
                )
    if election["law"]["id"] not in offered:
        raise ValueError(f"{shown.slug}: its own law does not run on the small file of the votes")
    return offered


# ------------------------------------------------------------------
# Laws
# ------------------------------------------------------------------
FAMILIES = {
    "deutschland": tuple(name for name in workbench.LAWS if name.startswith("de.bund.")),
    "berlin": tuple(name for name in workbench.LAWS if name.startswith("de.be.")),
    "sachsen-anhalt": ("de.st.lwg.2021",),
    "mecklenburg-vorpommern": ("de.mv.lkwg.2011",),
    "united-kingdom": ("uk.union.rpa.2010",),
}
"""The versions of each law, the oldest first, by the last part of the address of its page."""


def describe_law(law_id: str) -> dict[str, Any]:
    """What a page says about a version of a law."""
    law, short = workbench.LAWS[law_id]
    country, land, *rest = law.id.split(".")
    return {
        "short": short,
        "title": law.title,
        "version": law.version,
        "source": law.source,
        "from": law.in_force_from and law.in_force_from.isoformat(),
        "until": law.in_force_until and law.in_force_until.isoformat(),
        "docs": f"{DOCS}/{country}/{land}/{'.'.join(rest)}.md",
        "draft": workbench.get_draft(law_id),
    }


def align_versions(
    versions: tuple[str, ...], nodes: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """The steps of every version of a law, those that do the same job in one row.

    Each version is laid beside the one before it. Where a step was replaced by another one, the
    two share a row; where one came or went, the other version has none there.
    """
    rows: list[dict[str, Any]] = []
    phases = [part["phase"] for part in workbench.get_draft(versions[0])]
    for phase in phases:
        lines: list[list[str | None]] = []
        for at, version in enumerate(versions):
            steps = [name for name in nodes if name.startswith(f"{version}/{phase}.")]
            before = [next((its for its in reversed(line) if its), "") for line in lines]
            matcher = SequenceMatcher(
                None,
                [(nodes[its]["kind"], its.count("."), nodes[its]["text"]) for its in before],
                [(nodes[its]["kind"], its.count("."), nodes[its]["text"]) for its in steps],
                autojunk=False,
            )
            merged: list[list[str | None]] = []
            for _, start, end, first, last in matcher.get_opcodes():
                old, new = lines[start:end], steps[first:last]
                for place in range(max(len(old), len(new))):
                    line = old[place] if place < len(old) else [None] * at
                    merged.append([*line, new[place] if place < len(new) else None])
            lines = merged
        for line in lines:
            steps_here = [its for its in line if its]
            look = {
                json.dumps([nodes[its]["kind"], nodes[its]["text"], nodes[its]["settings"]])
                for its in steps_here
            }
            rows.append(
                {
                    "phase": phase,
                    "inside": steps_here[0].split("/")[1].count(".") > 1,
                    "steps": line,
                    "differs": len(look) > 1 or None in line,
                }
            )
    return rows


# ------------------------------------------------------------------
# The first page
# ------------------------------------------------------------------
FIRST_SLUG = "berlin-2023"
FIRST_LAWS = ("de.be.lwahlg.2006", "de.be.lwahlg.1990", "de.st.lwg.2021", "de.mv.lkwg.2011")
"""The votes of the first page and the laws it runs on them, the one in force first."""


def build_first() -> dict[str, Any]:
    """The same votes under several laws, for the drawing the site opens with."""
    packed = (WEB / "static" / "votes" / f"{FIRST_SLUG}.json").read_text(encoding="utf-8")
    runs = []
    for law_id in FIRST_LAWS:
        draft = json.dumps(workbench.get_draft(law_id))
        result = json.loads(workbench.answer(FIRST_SLUG, packed, draft))["result"]
        runs.append(
            {
                "law": law_id,
                **{key: result[key] for key in ("size", "parties", "independent")},
                "drawing": draw(get_seats(result), "semicircle"),
            }
        )
    return {"slug": FIRST_SLUG, "runs": runs}


# ------------------------------------------------------------------
# Files
# ------------------------------------------------------------------
def write_json(path: Path, value: Any, *, indent: int | None = 1) -> str:
    """Write a file and return what stands in it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    separators = None if indent else (",", ":")
    text = json.dumps(value, ensure_ascii=False, indent=indent, separators=separators)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
    return text


def write_engine(path: Path) -> None:
    """Pack the engine and the workbench for the browser, the same bytes for the same code."""
    package = Path(wahlwerk.__file__).parent
    files = {
        file.relative_to(package.parent).as_posix(): file for file in sorted(package.rglob("*.py"))
    }
    files["workbench.py"] = Path(workbench.__file__)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, file in files.items():
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, file.read_text(encoding="utf-8"))


def main() -> None:
    """Check the texts and write the files of every election and law shown."""
    texts = read_texts()
    names = get_names()
    nodes = {name: workbench.describe_node(name) for name in workbench.NODES}
    check_nodes(nodes, texts)
    offered: dict[str, list[str]] = {}
    for shown in SHOWN:
        election, inputs = build_election(shown, names)
        check_steps(shown.slug, election["steps"], texts)
        packed = write_json(
            WEB / "static" / "votes" / f"{shown.slug}.json",
            workbench.pack_votes(
                inputs, names, get_ballot(workbench.LAWS[election["law"]["id"]][0].protocol)
            ),
            indent=None,
        )
        offered[shown.slug] = get_offered(shown, election, packed, texts)
        write_json(WEB / "src" / "data" / "elections" / f"{shown.slug}.json", election)
        write_chambers(election)
        if not shown.has_winners:
            law = get_law(shown)
            write_json(
                WEB / "static" / "districts" / f"{shown.slug}.json",
                workbench.get_districts(
                    law.protocol, inputs, names, get_places(shown.body, shown.day)
                ),
                indent=None,
            )
        print(
            f"{shown.slug}: {election['size']} seats, {len(election['steps'])} steps, "
            f"{len(offered[shown.slug])} laws, votes {len(packed) // 1000} kB"
        )
    laws = {law_id: describe_law(law_id) for law_id in workbench.LAWS}
    families = {
        slug: {"versions": versions, "rows": align_versions(versions, nodes)}
        for slug, versions in FAMILIES.items()
    }
    write_json(
        WEB / "src" / "data" / "laws.json",
        {
            "laws": laws,
            "nodes": nodes,
            "methods": list(workbench.METHODS),
            "offered": offered,
            "families": families,
        },
    )
    write_json(WEB / "src" / "data" / "first.json", build_first())
    write_json(WEB / "src" / "data" / "map.json", get_map(ARCHIVE))
    stock = take_stock(
        ARCHIVE,
        REGISTRY,
        {law_id: short for law_id, (_, short) in workbench.LAWS.items()},
        {(shown.body, shown.day): shown.slug for shown in SHOWN},
    )
    check_stock(stock, texts)
    write_json(WEB / "src" / "data" / "archive.json", stock)
    write_engine(WEB / "static" / "python" / "wahlwerk.zip")


if __name__ == "__main__":
    main()
