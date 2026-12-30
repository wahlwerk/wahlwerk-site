"""Write ``design/example.html``: one page in the design of ``DESIGN.md``, to look at.

It shows the election of the Landtag of Sachsen-Anhalt of 2021 step by step. Every number on
it is read from the trace of the engine. It is a sample for the design and not a page of the
site.

    uv run --project ../wahlwerk python design/example.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from wahlwerk import Trace
from wahlwerk.draw import draw_chamber
from wahlwerk.io import get_folder, read_bundle
from wahlwerk.model import Chamber
from wahlwerk.rules import ELECTION, get_election_inputs
from wahlwerk.systems.de import LAWS, PARTY_COLORS

HERE = Path(__file__).parent
ARCHIVE = HERE.parents[1] / "wahlwerk-data" / "elections"
BODY, DAY = "de.st.landtag", date(2021, 6, 6)
NAMES = {
    "cdu": "CDU",
    "afd": "AfD",
    "linke": "Die Linke",
    "spd": "SPD",
    "gruene": "Grüne",
    "fdp": "FDP",
}

# what each kind of step does, in both languages; {…} is filled from the trace
TEXTS: dict[str, tuple[tuple[str, str], tuple[str, str]]] = {
    "SetChamberSize": (
        ("Set the size", "The law starts from {size} seats."),
        ("Größe festlegen", "Das Gesetz geht von {size} Sitzen aus."),
    ),
    "SumVotes option": (
        (
            "Count the first votes",
            (
                "The <i lang=de>Erststimmen</i> are added up in each of the {units} "
                "<i lang=de>Wahlkreise</i>."
            ),
        ),
        (
            "Erststimmen zählen",
            "Die Erststimmen werden in jedem der {units} Wahlkreise zusammengezählt.",
        ),
    ),
    "SumVotes party": (
        (
            "Count the second votes",
            "The <i lang=de>Zweitstimmen</i> are added up for the whole <i lang=de>Land</i>.",
        ),
        (
            "Zweitstimmen zählen",
            "Die Zweitstimmen werden im ganzen Land zusammengezählt.",
        ),
    ),
    "ElectOnePerUnit": (
        (
            "Elect one per Wahlkreis",
            (
                "In each <i lang=de>Wahlkreis</i> the candidate with the most "
                "<i lang=de>Erststimmen</i> wins. The CDU wins {won} of {units}."
            ),
        ),
        (
            "Wahlkreise vergeben",
            (
                "In jedem Wahlkreis gewinnt, wer die meisten Erststimmen hat. "
                "Die CDU gewinnt {won} von {units}."
            ),
        ),
    ),
    "ApplyThreshold": (
        (
            "Apply the threshold",
            (
                "Parties below 5&nbsp;% of the valid <i lang=de>Zweitstimmen</i> get no seats. "
                "{passed} of {number} parties are over it."
            ),
        ),
        (
            "Sperrklausel anwenden",
            (
                "Parteien unter 5&nbsp;% der gültigen Zweitstimmen erhalten keine Sitze. "
                "{passed} von {number} Parteien liegen darüber."
            ),
        ),
    ),
    "SetSeatsToApportion": (
        ("Seats to share out", "{seats} seats are shared out by the second votes."),
        (
            "Zu verteilende Sitze",
            "{seats} Sitze werden nach den Zweitstimmen verteilt.",
        ),
    ),
    "ApportionSeats": (
        (
            "Share out the seats",
            "Each party gets the seats its votes are worth, by <i lang=de>Hare/Niemeyer</i>.",
        ),
        (
            "Sitze verteilen",
            "Jede Partei erhält die Sitze, die ihren Stimmen entsprechen, nach Hare/Niemeyer.",
        ),
    ),
    "DeductUnitSeats": (
        (
            "Deduct the seats won",
            (
                "The CDU is owed {owed} seats and has won {won} <i lang=de>Wahlkreise</i>. "
                "Its overhang is {overhang}."
            ),
        ),
        (
            "Wahlkreise abziehen",
            (
                "Der CDU stehen {owed} Sitze zu, und sie hat {won} Wahlkreise gewonnen. "
                "Ihr Überhang ist {overhang}."
            ),
        ),
    ),
    "SetCaucusSizeFromAllVotes": (
        ("Size of a caucus", "A <i lang=de>Fraktion</i> needs {caucus} members."),
        ("Fraktionsstärke", "Eine Fraktion braucht {caucus} Mitglieder."),
    ),
    "RaiseChamberSize": (
        (
            "Raise the chamber",
            "Two seats are added for each seat of overhang. The chamber now has {size} seats.",
        ),
        (
            "Landtag vergrößern",
            "Für jeden Sitz Überhang kommen zwei Sitze hinzu. Der Landtag hat jetzt {size} Sitze.",
        ),
    ),
    "FormChamber": (
        ("Form the chamber", "The Landtag has {size} members."),
        ("Landtag bilden", "Der Landtag hat {size} Mitglieder."),
    ),
}


def run_election() -> tuple[Trace, str]:
    """The trace of the election, and the id of the law it ran under."""
    law = LAWS.get_in_force(BODY, DAY, matter=ELECTION)
    bundle = read_bundle(ARCHIVE / get_folder(BODY) / DAY.isoformat())
    return law.run(get_election_inputs(bundle, law.inputs)), law.id


def get_steps(trace: Trace) -> list[dict[str, Any]]:
    """Every entry of the trace, with the state of the table after it."""
    steps: list[dict[str, Any]] = []
    known: dict[str, Any] = {}
    table: dict[str, dict[str, int | float]] = {
        party: {} for party in [*NAMES, "other"]
    }
    for entry in trace.entries:
        changed: list[str] = []

        def fill(
            column: str, values: dict[str, Any], changed: list[str] = changed
        ) -> None:
            for party in NAMES:
                table[party][column] = values.get(party, 0)
            changed.append(column)

        kind = entry.step
        known.update(entry.writes)
        for name, value in entry.writes.items():
            if name == "zweitstimme per land and party":
                votes = value.compute_column_totals()
                fill("votes", votes)
                table["other"]["votes"] = sum(
                    n for p, n in votes.items() if p not in NAMES
                )
                total = sum(votes.values())
                for row in table.values():
                    row["share"] = round(100 * row["votes"] / total, 1)
                changed.append("share")
                known["number"] = len(votes)
            elif name == "mandates_unit":
                won = [result.party for result in value]
                fill("won", {party: won.count(party) for party in NAMES})
                known["units"] = len(value)
            elif name in ("entitlement", "seats_list", "overhang"):
                fill(name, value)
            elif name.startswith("erststimme per"):
                known["units"] = len(value.rows)
            elif name.endswith("eligible party"):
                known["passed"] = len(value.compute_column_totals())
        if kind == "SumVotes":
            kind += " option" if "option" in next(iter(entry.writes)) else " party"
        filled = {
            "size": known["size_chamber"],
            "units": known.get("units"),
            "number": known.get("number"),
            "passed": known.get("passed"),
            "seats": known.get("seats_to_apportion"),
            "caucus": known.get("size_caucus"),
            "won": table["cdu"].get("won"),
            "owed": table["cdu"].get("entitlement"),
            "overhang": table["cdu"].get("overhang"),
        }
        steps.append(
            {
                "kind": entry.step,
                "phase": entry.phase,
                "provision": entry.provision,
                "round": None if entry.round is None else entry.round + 1,
                "size": known["size_chamber"],
                "changed": changed,
                "table": {party: dict(row) for party, row in table.items()},
                "title": [text[0] for text in TEXTS[kind]],
                "text": [text[1].format(**filled) for text in TEXTS[kind]],
                "reads": list(entry.reads),
                "writes": list(entry.writes),
            }
        )
    return steps


def main() -> None:
    """Run the election and write the page."""
    trace, law_id = run_election()
    steps = get_steps(trace)
    chamber = trace.get_fact("chamber")
    assert isinstance(chamber, Chamber)
    # a chamber of the size of each round, without parties until the last step
    drawings = {"formed": str(draw_chamber(chamber, colors=PARTY_COLORS, width=440))}
    for size in sorted({step["size"] for step in steps}):
        drawings[str(size)] = str(draw_chamber({None: size}, width=440))
    data = {
        "steps": steps,
        "names": NAMES,
        "colors": {party: PARTY_COLORS[party] for party in NAMES},
        "drawings": drawings,
        "law": law_id,
    }
    page = (HERE / "example.template.html").read_text(encoding="utf-8")
    text = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    (HERE / "example.html").write_text(
        page.replace("/*DATA*/null", text), encoding="utf-8", newline="\n"
    )
    print("written:", HERE / "example.html")


if __name__ == "__main__":
    main()
