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
from pathlib import Path
from typing import Any

import wahlwerk
from wahlwerk.facts import Fact
from wahlwerk.io import get_folder, read_bundle, read_winners
from wahlwerk.rules import ELECTION, MANDATES_UNIT, get_election_inputs, leave_out_section
from wahlwerk.systems.de import LAWS as REGISTRY

WEB = Path(__file__).parent
sys.path.insert(0, str(WEB / "python"))

import workbench  # noqa: E402 -- it lies beside the site, not in a package

ARCHIVE = WEB.parents[1] / "wahlwerk-data"
DOCS = "https://github.com/wahlwerk/wahlwerk/blob/main/docs/laws"
FIRST_VOTES = "erststimme"


@dataclass(frozen=True)
class Shown:
    """An election the site shows. A golden test of the engine compares each with its result."""

    land: str  # the first part of its address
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
SHOWN = (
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
    """Every step has its text, and every place in it a value.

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
            places = set(re.findall(r"\{(\w+)\}", words["steps"][step["text"]]["text"]))
            missing = sorted(places - step["values"].keys())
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


# ------------------------------------------------------------------
# Elections
# ------------------------------------------------------------------
def get_names() -> dict[str, str]:
    """The name of every party on record, the short one where it has one."""
    path = ARCHIVE / "parties" / "de" / "de.bund.json"
    parties = json.loads(path.read_text(encoding="utf-8"))["parties"]
    return {party: entry.get("short_name", entry["name"]) for party, entry in parties.items()}


def get_places(day: date) -> dict[str, str]:
    """The name of every Bezirk of Berlin on a day, by its id."""
    path = ARCHIVE / "places" / "de" / "de.be.json"
    periods = json.loads(path.read_text(encoding="utf-8"))["periods"]
    found = [its for its in periods if date.fromisoformat(its["first_election"]) <= day]
    units: dict[str, str] = found[-1]["units"]
    return units


def build_election(
    shown: Shown, names: dict[str, str]
) -> tuple[dict[str, Any], dict[Fact, object]]:
    """Run one election and gather what its page shows, and the inputs it was run with."""
    law = REGISTRY.get_in_force(shown.body, shown.day, matter=ELECTION)
    folder = ARCHIVE / "elections" / get_folder(shown.body) / shown.day.isoformat()
    bundle = read_bundle(folder)
    # every law is offered every input, so that a law of another body can be tried
    inputs: dict[Fact, object] = get_election_inputs(bundle, workbench.INPUTS)
    protocol = law.protocol
    if shown.has_winners:
        inputs[MANDATES_UNIT] = read_winners(
            folder, bundle.hierarchies["electoral"], level="wahlkreis"
        )
        protocol = leave_out_section(protocol, FIRST_VOTES)
    result = workbench.get_result(protocol, inputs, names)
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
        "places": get_places(shown.day) if has_lists else {},
        **result,
        "threshold": next(
            place
            for place, step in enumerate(result["steps"])
            if any(fact.endswith("eligible party") for fact in step["writes"])
        ),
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
        draft = workbench.get_draft(law_id, FIRST_VOTES if shown.has_winners else None)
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
            workbench.pack_votes(inputs, names),
            indent=None,
        )
        offered[shown.slug] = get_offered(shown, election, packed, texts)
        write_json(WEB / "src" / "data" / "elections" / f"{shown.slug}.json", election)
        print(
            f"{shown.slug}: {election['size']} seats, {len(election['steps'])} steps, "
            f"{len(offered[shown.slug])} laws, votes {len(packed) // 1000} kB"
        )
    laws = {
        law_id: {"short": short, "draft": workbench.get_draft(law_id)}
        for law_id, (_, short) in workbench.LAWS.items()
    }
    write_json(
        WEB / "src" / "data" / "laws.json",
        {"laws": laws, "nodes": nodes, "methods": list(workbench.METHODS), "offered": offered},
    )
    write_engine(WEB / "static" / "python" / "wahlwerk.zip")


if __name__ == "__main__":
    main()
