"""Write the data of the new site: one file per election, read from the trace of a run.

Every number on a page comes from here, and every number here from the engine. The words are in
``src/texts/``, one file per language with the same keys. The build stops when a text is
missing in one of them.

    uv run --project ../wahlwerk python web/build.py
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Any, cast

from wahlwerk.draw import draw_chamber
from wahlwerk.io import get_folder, read_bundle
from wahlwerk.model import Chamber, Counts, UnitResult
from wahlwerk.rules import ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS, PARTY_COLORS
from wahlwerk.trace import Trace

WEB = Path(__file__).parent
ARCHIVE = WEB.parents[1] / "wahlwerk-data"
DOCS = "https://github.com/wahlwerk/wahlwerk/blob/main/docs/laws"
WIDTH_DRAWING = 440

Table = dict[str, dict[str, int | float]]
"""Party, then column, then the number that is known. The parties without seats are ``other``."""


@dataclass(frozen=True)
class Shown:
    """An election the site shows, with what the engine does not know about its page."""

    slug: str  # its address
    body: str
    day: date
    law_short: str  # how the law is cited after a provision


SHOWN = (Shown("sachsen-anhalt-2021", "de.st.landtag", date(2021, 6, 6), "LWG LSA"),)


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
            key
            for key in first.keys() | found.keys()
            if first.get(key) != found.get(key)
        )
        if differ:
            raise ValueError(f"the texts of 'en' and {language!r} differ in {differ}")
    return texts


def get_names() -> dict[str, str]:
    """The name of every party on record, the short one where it has one."""
    path = ARCHIVE / "parties" / "de" / "de.bund.json"
    parties = json.loads(path.read_text(encoding="utf-8"))["parties"]
    return {
        party: entry.get("short_name", entry["name"])
        for party, entry in parties.items()
    }


def get_steps(
    trace: Trace, parties: list[str], names: dict[str, str]
) -> list[dict[str, Any]]:
    """Every entry of the trace, with what is known of each party after it."""
    steps: list[dict[str, Any]] = []
    table: Table = {party: {} for party in [*parties, "other"]}
    values: dict[str, int | str] = {}  # for the places in the texts
    for entry in trace.entries:
        changed: list[str] = []

        def fill(
            column: str, numbers: dict[str, int], changed: list[str] = changed
        ) -> None:
            for party in parties:
                # a party that is not named has none of these seats
                table[party][column] = numbers.get(party, 0)
            changed.append(column)

        text = entry.step
        for fact, value in entry.writes.items():
            if isinstance(value, Counts) and value.by == "option":
                text += ".option"
                values["units"] = len(value.rows)
            elif isinstance(value, Counts) and value.by == "party":
                text += ".party"
                votes = value.compute_column_totals()
                fill("votes", votes)
                rest = sum(
                    count for party, count in votes.items() if party not in parties
                )
                table["other"]["votes"] = rest
                total = sum(votes.values())
                for row in table.values():
                    share = 100 * Fraction(row["votes"]) / total
                    row["share"] = float(round(share, 1))
                changed.append("share")
                values["number"] = len(votes)
            elif isinstance(value, Counts):
                values["passed"] = len(value.compute_column_totals())
            elif fact == "mandates_unit":
                winners = cast("tuple[UnitResult, ...]", value)
                won = Counter(
                    winner.party for winner in winners if winner.party is not None
                )
                fill("won", dict(won))
                # the texts speak of the party that won the most
                first = won.most_common(1)[0][0]
                values |= {"party": names[first], "won": won[first]}
                leading = first
            elif fact in ("entitlement", "seats_list", "overhang"):
                fill(fact, cast("dict[str, int]", value))
            elif fact == "size_chamber":
                values["size"] = cast(int, value)
            elif fact == "seats_to_apportion":
                values["seats"] = cast(int, value)
            elif fact == "size_caucus":
                values["caucus"] = cast(int, value)
        if "overhang" in changed:
            values["owed"] = int(table[leading]["entitlement"])
            values["overhang"] = int(table[leading]["overhang"])
        steps.append(
            {
                "text": text,
                "kind": entry.step,
                "phase": entry.phase,
                "provision": entry.provision,
                "round": None if entry.round is None else entry.round + 1,
                "size": values["size"],
                "changed": changed,
                "rows": {party: dict(row) for party, row in table.items()},
                "values": dict(values),
                "writes": list(entry.writes),
            }
        )
    return steps


def check_texts(
    shown: Shown, steps: list[dict[str, Any]], texts: dict[str, dict[str, Any]]
) -> None:
    """Every step has its text, and every place in it a value.

    Raises
    ------
    ValueError
        If a text or a value is missing.
    """
    for language, words in texts.items():
        if shown.slug not in words["elections"]:
            raise ValueError(f"{language}: no title for {shown.slug!r}")
        for number, step in enumerate(steps, start=1):
            if step["phase"] not in words["phases"]:
                raise ValueError(f"{language}: no name for the phase {step['phase']!r}")
            if step["text"] not in words["steps"]:
                raise ValueError(f"{language}: no text for the step {step['text']!r}")
            places = set(re.findall(r"\{(\w+)\}", words["steps"][step["text"]]["text"]))
            missing = sorted(places - step["values"].keys())
            if missing:
                raise ValueError(
                    f"{language}: step {number} has no value for {missing}"
                )


def build_election(shown: Shown, texts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Run one election and gather what its page shows."""
    law = LAWS.get_in_force(shown.body, shown.day, matter=ELECTION)
    folder = ARCHIVE / "elections" / get_folder(shown.body) / shown.day.isoformat()
    bundle = read_bundle(folder)
    trace = law.run(get_election_inputs(bundle, law.inputs))
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    seats = chamber.get_seats_by_party()
    parties = [
        party
        for party, _ in sorted(seats.items(), key=lambda item: -item[1])
        if party is not None
    ]
    names = get_names()
    steps = get_steps(trace, parties, names)
    check_texts(shown, steps, texts)
    # a chamber of the size of each round, without parties until the last step
    drawings = {
        str(size): str(draw_chamber({None: size}, width=WIDTH_DRAWING))
        for size in sorted({step["size"] for step in steps})
    }
    drawings["formed"] = str(
        draw_chamber(chamber, colors=PARTY_COLORS, width=WIDTH_DRAWING)
    )
    kinds = [step["kind"] for step in steps]
    country, land, *rest = law.id.split(".")
    return {
        "slug": shown.slug,
        "day": shown.day.isoformat(),
        "law": {
            "id": law.id,
            "short": shown.law_short,
            "docs": f"{DOCS}/{country}/{land}/{'.'.join(rest)}.md",
        },
        "source": {key: bundle.source[key] for key in ("publisher", "url", "licence")},
        "parties": [
            {
                "id": party,
                "name": names[party],
                "colors": list(PARTY_COLORS[party]),
                "seats": seats[party],
            }
            for party in parties
        ],
        "steps": steps,
        "drawings": drawings,
        "threshold": kinds.index("ApplyThreshold"),
        "built": date.today().isoformat(),
    }


def main() -> None:
    """Check the texts and write the file of every election shown."""
    texts = read_texts()
    target = WEB / "src" / "data" / "elections"
    target.mkdir(parents=True, exist_ok=True)
    for shown in SHOWN:
        election = build_election(shown, texts)
        path = target / f"{shown.slug}.json"
        text = json.dumps(election, ensure_ascii=False, indent=1)
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"{path.name}: {len(election['steps'])} steps")


if __name__ == "__main__":
    main()
