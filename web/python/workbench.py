"""Run an election under a law, as it stands or changed, and gather what a page shows of it.

The build and the browser use this one module: ``build.py`` for the elections as they were, and
the page on which a law can be changed for every other run. So both show the same thing.

A law is shown as a draft: its phases, and in each the steps by id. A step in a draft can be
switched off, get other settings, stand elsewhere in its phase, or come from another law.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, fields, replace
from fractions import Fraction
from typing import Any, cast

from wahlwerk import calc
from wahlwerk.draw import draw_chamber
from wahlwerk.draw.style import FALLBACK_COLORS
from wahlwerk.engine import Loop, Phase, Step, run_protocol
from wahlwerk.errors import UnresolvedTieError, WahlwerkError
from wahlwerk.facts import Fact
from wahlwerk.law import Law
from wahlwerk.model import (
    INVALID,
    Chamber,
    Counts,
    Hierarchy,
    ListsPerUnit,
    Tally,
    TallyRow,
    UnitResult,
)
from wahlwerk.rules import (
    ELECTION_INPUTS,
    HIERARCHIES,
    LISTS,
    LOTS,
    MANDATES_UNIT,
    OPTIONS,
    TALLY,
)
from wahlwerk.rules.election import ApplyThreshold, ApportionToLists, SumVotes
from wahlwerk.systems.de import (
    LKWG_2011,
    LWAHLG_1990,
    LWAHLG_1995,
    LWAHLG_1999,
    LWAHLG_2006,
    LWAHLG_2025,
    LWG_2021,
    PARTY_COLORS,
)
from wahlwerk.trace import Entry, Trace

__all__ = [
    "INPUTS",
    "LAWS",
    "METHODS",
    "NODES",
    "Table",
    "answer",
    "build_protocol",
    "describe_node",
    "draw",
    "get_draft",
    "get_result",
    "pack_votes",
    "unpack_votes",
]

INPUTS = (*ELECTION_INPUTS, LISTS)
"""What every election is given to every law, whether the law asks for it or not."""

LAWS: dict[str, tuple[Law, str]] = {
    law.id: (law, short)
    for law, short in (
        (LWG_2021, "LWG LSA"),
        (LKWG_2011, "LKWG M-V"),
        (LWAHLG_1990, "LWahlG Berlin 1990"),
        (LWAHLG_1995, "LWahlG Berlin 1995"),
        (LWAHLG_1999, "LWahlG Berlin 1999"),
        (LWAHLG_2006, "LWahlG Berlin 2006"),
        (LWAHLG_2025, "LWahlG Berlin 2025"),
    )
}
"""The electoral laws a page can start from, with the short name they are cited by."""

METHODS: dict[str, Callable[..., Any]] = {
    "largest_remainder": calc.compute_largest_remainder,
    "majority_first": calc.compute_majority_first,
    "d_hondt": calc.compute_d_hondt,
    "sainte_lague": calc.compute_sainte_lague,
    "modified_sainte_lague": calc.compute_modified_sainte_lague,
    "adams": calc.compute_adams,
    "huntington_hill": calc.compute_huntington_hill,
    "dean": calc.compute_dean,
    "danish": calc.compute_danish,
    "imperiali": calc.compute_imperiali,
    "macau": calc.compute_macau,
}
"""The methods that can take the place of the one a law names."""

SETTINGS: dict[str, str] = {
    "seats": "whole",
    "share": "share",
    "counts_invalid": "yes",
    "number_unit_seats": "whole",
    "method": "method",
    "keeps_held": "yes",
    "number_rounds_full": "whole",
    "factor": "whole",
    "limit": "whole",
    "has_odd_size": "yes",
}
"""The settings a page offers. The others say which votes and units a step works on."""

LARGEST_CHAMBER = 5000
"""A chamber with more seats is not drawn; the run stops and says so."""

WIDTH_DRAWING = 440

MAJORITIES: dict[str, tuple[Fraction, bool]] = {
    "half": (Fraction(1, 2), False),
    "three_fifths": (Fraction(3, 5), True),
    "two_thirds": (Fraction(2, 3), True),
}
"""The majorities a page asks for: the share, and whether exactly that share is enough."""

LARGEST_GROUPS = 8
"""Possible majorities are listed for this many parties, the largest. With thirty of them, as
without a threshold, there would be millions."""

Table = dict[str, dict[str, int | float]]
"""Party, then column, then the number that is known. The parties without seats are ``other``."""


# ------------------------------------------------------------------
# A law as a page shows it
# ------------------------------------------------------------------
def _collect_nodes() -> dict[str, Step]:
    """Every step of every law by its id: the law, the phase, and the places in it."""
    nodes: dict[str, Step] = {}
    for law_id, (law, _) in LAWS.items():
        for part in law.protocol:
            assert isinstance(part, Phase)  # every electoral law has phases
            for place, step in enumerate(part.steps):
                name = f"{law_id}/{part.name}.{place}"
                nodes[name] = step
                if isinstance(step, Loop):
                    for inside, inner in enumerate(step.block):
                        nodes[f"{name}.{inside}"] = inner
    return nodes


NODES = _collect_nodes()


def get_draft(law_id: str, section_missing: str | None = None) -> list[dict[str, Any]]:
    """A law as a draft, unchanged.

    Where the votes of one section were not published, the steps that work on them are off, as
    :func:`wahlwerk.rules.leave_out_section` does it for a run.
    """
    law, _ = LAWS[law_id]
    draft: list[dict[str, Any]] = []
    for part in law.protocol:
        assert isinstance(part, Phase)
        steps = []
        for place, step in enumerate(part.steps):
            name = f"{law_id}/{part.name}.{place}"
            block = (
                [_get_entry(f"{name}.{inside}") for inside in range(len(step.block))]
                if isinstance(step, Loop)
                else None
            )
            is_off = (
                section_missing is not None and getattr(step, "section", None) == section_missing
            )
            steps.append({**_get_entry(name), "off": is_off, "block": block})
        draft.append({"phase": part.name, "steps": steps})
    return draft


def _get_entry(name: str) -> dict[str, Any]:
    return {"id": name, "key": name, "off": False, "set": {}, "block": None}


def describe_node(name: str) -> dict[str, Any]:
    """What a page needs to know of a step: its text, its provision and its settings."""
    step = NODES[name]
    law_id = name.split("/")[0]
    settings = []
    for field in fields(step):
        if field.name not in SETTINGS:
            continue
        value = getattr(step, field.name)
        settings.append(
            {
                "name": field.name,
                "kind": SETTINGS[field.name],
                "value": _show_setting(field.name, value),
                # a clause the law can do without
                "optional": "None" in str(field.type),
            }
        )
    # equal steps of a law, such as those a loop repeats, are set together
    same = next(
        other for other, its in NODES.items() if its == step and other.startswith(f"{law_id}/")
    )
    return {
        "id": name,
        "kind": step.name,
        "text": _get_text(step),
        "provision": step.provision,
        "law": LAWS[law_id][1],
        "section": getattr(step, "section", None),
        "phases": sorted(step.phases or ()),
        "settings": settings,
        "same": same,
        "reads": [fact.name for fact in step.get_reads()],
        "writes": [fact.name for fact in step.get_writes()],
    }


def _show_setting(name: str, value: Any) -> Any:
    if name == "method":
        return next(key for key, method in METHODS.items() if method is value)
    if name == "share":
        return float(100 * value)
    return value


def _read_setting(name: str, value: Any) -> Any:
    """A setting as the engine takes it, from what was typed or chosen."""
    if name == "method":
        return METHODS[value]
    if name == "share":
        # the number as it is written, so that 0.1 stays a tenth
        share = Fraction(str(value)) / 100
        if not 0 <= share <= 1:
            raise ValueError("share")
        return share
    if value is None or isinstance(value, bool):
        return value
    if int(value) != value or not 0 <= value <= LARGEST_CHAMBER:
        raise ValueError(name)
    return int(value)


def _build_step(entry: Mapping[str, Any]) -> Step:
    """The step of a draft with its settings, and of a loop the steps that are on."""
    step = NODES[entry["id"]]
    changes = {name: _read_setting(name, value) for name, value in entry["set"].items()}
    if isinstance(step, Loop):
        changes["block"] = tuple(_build_step(inner) for inner in entry["block"] if not inner["off"])
    return replace(step, **changes) if changes else step


def build_protocol(draft: Sequence[Mapping[str, Any]]) -> tuple[Phase, ...]:
    """The protocol a draft stands for: the steps that are on, in their order."""
    phases = [
        Phase(
            part["phase"], tuple(_build_step(entry) for entry in part["steps"] if not entry["off"])
        )
        for part in draft
    ]
    return tuple(phase for phase in phases if phase.steps)


# ------------------------------------------------------------------
# Whether a draft can run
# ------------------------------------------------------------------
@dataclass
class _Known:
    """The facts there are at one place of a draft, and what became of the others."""

    facts: set[str]
    lost: dict[str, tuple[str, str]]  # fact -> why it is missing, and the key of its step


def _iterate(draft: Sequence[Mapping[str, Any]]) -> Iterator[tuple[Mapping[str, Any], bool]]:
    """Every step of a draft in the order it runs, and whether it is on."""
    for part in draft:
        for entry in part["steps"]:
            yield entry, not entry["off"]
            for inner in entry["block"] or ():
                yield inner, not (entry["off"] or inner["off"])


def find_problems(
    draft: Sequence[Mapping[str, Any]], inputs: Iterable[str]
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    """The steps that lack something to work with, and what is known before each step.

    Unlike :func:`wahlwerk.engine.check_protocol` it does not stop at the first one, so that a
    page can mark everything that hangs on a step that was taken out.
    """
    # who supplies each fact, in the order of the law: the key of the step and whether it is on
    writers: dict[str, list[tuple[str, bool]]] = {}
    for entry, is_on in _iterate(draft):
        if entry["block"] is None:
            for supplied in NODES[entry["id"]].get_writes():
                writers.setdefault(supplied.name, []).append((entry["key"], is_on))
    known = _Known(set(inputs), {})
    problems: list[dict[str, Any]] = []
    why: str
    by: str | None
    before: dict[str, list[str]] = {}
    for entry, is_on in _iterate(draft):
        step = NODES[entry["id"]]
        writes = [its.name for its in step.get_writes()]
        before[entry["key"]] = sorted(known.facts)
        if not is_on:
            for fact in writes:
                known.lost.setdefault(fact, ("off", entry["key"]))
            continue
        built = _build_step(entry)
        # what a loop needs, the steps inside it say themselves
        reads = built.get_own_reads() if isinstance(built, Loop) else built.get_reads()
        missing = []
        for fact in [needed.name for needed in reads]:
            if fact in known.facts:
                continue
            # those before this step are in known.lost, so what is left comes after it
            later = [its for its in writers.get(fact, ()) if its[0] != entry["key"]]
            if fact in known.lost:
                why, by = known.lost[fact]
            elif later:
                # the next one that is on, and only if there is none, one that is off
                by, is_there = next((its for its in later if its[1]), later[0])
                why = "later" if is_there else "off"
            else:
                why, by = "none", None
            missing.append({"fact": fact, "why": why, "by": by})
        if isinstance(built, Loop):
            if not built.block:
                missing.append({"fact": None, "why": "empty", "by": None})
            writes = [its.name for its in built.get_own_writes()]
        if missing:
            problems.append({"key": entry["key"], "missing": missing})
            for fact in writes:
                known.lost.setdefault(fact, ("blocked", entry["key"]))
        else:
            known.facts.update(writes)
    if not problems and "chamber" not in known.facts:
        why, by = known.lost.get("chamber", ("none", None))
        problems.append({"key": None, "missing": [{"fact": "chamber", "why": why, "by": by}]})
    return problems, before


# ------------------------------------------------------------------
# What a run shows
# ------------------------------------------------------------------
def _get_text(step: Step) -> str:
    """The key of the text of a step. Where a setting changes what is said, it is part of it."""
    parts = [step.name]
    if isinstance(step, SumVotes):
        parts += ["option"] if step.by == "option" else ["party", step.level]
    elif isinstance(step, ApplyThreshold):
        parts.append("cast" if step.counts_invalid else "valid")
        if step.number_unit_seats is not None:
            parts.append("units")
    elif isinstance(step, ApportionToLists) and step.keeps_held:
        parts.append("held")
    return ".".join(parts)


def _match(protocol: Sequence[Step | Phase], trace: Trace) -> Iterator[tuple[Entry, Step, bool]]:
    """Every entry of a trace with the step it came from, and whether a loop wrote it itself."""
    entries = list(trace.entries)
    at = 0
    for part in protocol:
        for step in part.steps if isinstance(part, Phase) else (part,):
            if not isinstance(step, Loop):
                yield entries[at], step, False
                at += 1
                continue
            inside, turn = 0, 0
            while at < len(entries) and entries[at].within == step.name:
                entry = entries[at]
                if (entry.round or 0) < turn:  # the next loop of the same kind
                    break
                turn = entry.round or 0
                if entry.step == step.name:
                    yield entry, step, True
                else:
                    yield entry, step.block[inside % len(step.block)], False
                    inside += 1
                at += 1


def get_result(
    protocol: Sequence[Step | Phase], inputs: Mapping[Fact, object], names: Mapping[str, str]
) -> dict[str, Any]:
    """Run a protocol and gather what a page shows: the steps, the parties and the drawings."""
    trace = run_protocol(protocol, inputs)
    chamber = cast(Chamber, trace.get_fact("chamber"))
    seats = chamber.get_seats_by_party()
    if sum(seats.values()) > LARGEST_CHAMBER:
        raise ValueError("size")
    votes = next(
        value.compute_column_totals()
        for entry in trace.entries
        for value in entry.writes.values()
        if isinstance(value, Counts) and value.by == "party"
    )
    # the most seats first, and of two with as many the one with more votes
    parties = sorted(
        (party for party in seats if party is not None),
        key=lambda party: (-seats[party], -votes[party], party),
    )
    colors = _get_colors(parties)
    steps, lists = _get_steps(protocol, trace, parties, names)
    # a chamber of the size of each round, without parties until the last step
    drawings = {
        str(size): str(draw_chamber({None: size}, width=WIDTH_DRAWING))
        for size in sorted({step["size"] for step in steps if step["size"]})
    }
    drawings["formed"] = str(draw_chamber(chamber, colors=colors, width=WIDTH_DRAWING))
    return {
        "size": sum(seats.values()),
        "parties": [
            {
                "id": party,
                "name": names.get(party, party),
                "colors": list(colors[party]),
                "seats": seats[party],
                # its share of all seats, in per cent
                "part": float(round(100 * Fraction(seats[party], sum(seats.values())), 1)),
            }
            for party in parties
        ],
        "independent": seats[None] if None in seats else 0,
        "seats": _get_seats(trace, inputs, parties, seats),
        "majorities": get_majorities({party: seats[party] for party in parties}, chamber.size),
        "steps": steps,
        "lists": lists,
        "drawings": drawings,
    }


def _get_seats(
    trace: Trace,
    inputs: Mapping[Fact, object],
    parties: Sequence[str],
    seats: Mapping[str | None, int],
) -> dict[str, dict[str, Any]]:
    """How each seat of a party came about, in the order in which the seats are drawn.

    First come the Wahlkreise it won, with the votes and the lead where the votes for persons are
    on record, then the seats from each of its lists. The law does not say which single seat is
    one of overhang or levelling, only how many there are.
    """
    state = trace.get_state(len(trace.entries) - 1)
    winners = cast("tuple[UnitResult, ...]", state["mandates_unit"])
    table = next((state[name] for name in state if name.startswith("erststimme per")), None)
    won: dict[str, list[dict[str, Any]]] = {party: [] for party in parties}
    for winner in winners:
        if winner.party is None:
            continue
        its: dict[str, Any] = {"unit": winner.unit, "votes": None, "lead": None}
        its |= {"share": None, "margin": None, "has_majority": None}
        if table is not None and "mandates_unit" not in {fact.name for fact in inputs}:
            row = cast(Counts, table).rows[winner.unit]
            votes = row[winner.option]
            others = [count for option, count in row.items() if option != winner.option]
            lead = votes - max(others, default=0)
            whole = votes + sum(others)
            its |= {"votes": votes, "lead": lead, "has_majority": 2 * votes > whole}
            # of all valid votes for persons there, in per cent
            its |= {"share": _get_part(votes, whole), "margin": _get_part(lead, whole)}
        won[winner.party].append(its)
    listed = cast("dict[str, int]", state["seats_list"])
    per_list = cast(
        "dict[str, dict[str | None, int]]",
        state["seats_per_list"] if "seats_per_list" in state else {},
    )

    def get_first(fact: str) -> dict[str, int]:
        return cast("dict[str, int]", trace.get_history(fact)[0][1]) if fact in state else {}

    owed, over = get_first("entitlement"), get_first("overhang")
    found = {}
    for party in parties:
        lists = per_list[party] if party in per_list else {None: listed.get(party, 0)}
        first = owed.get(party, 0)
        found[party] = {
            "won": won[party],
            "lists": [[unit or "", count] for unit, count in lists.items() if count],
            "owed": first,
            "overhang": over.get(party, 0),
            # what came on top when the chamber was raised
            "levelling": seats[party] - first - over.get(party, 0),
        }
    return found


def _get_part(count: int, whole: int) -> float:
    """A part in per cent, rounded for the eye."""
    return float(round(100 * Fraction(count, whole), 1))


def get_districts(
    protocol: Sequence[Step | Phase], inputs: Mapping[Fact, object], names: Mapping[str, str]
) -> dict[str, Any]:
    """The votes for persons in every Wahlkreis, the most first, with their share in per cent.

    They do not depend on the law, so the page reads them once per election. A person without a
    party has no name in ``names``.
    """
    trace = run_protocol(protocol, inputs)
    state = trace.get_state(len(trace.entries) - 1)
    table = cast(Counts, next(state[name] for name in state if name.startswith("erststimme per")))
    units: dict[str, Any] = {}
    for unit, row in table.rows.items():
        if INVALID in row:
            raise ValueError(f"{unit}: invalid votes among the candidates")
        whole = sum(row.values())
        ranked = sorted(row.items(), key=lambda its: (-its[1], str(its[0])))
        units[unit] = {
            "valid": whole,
            "rows": [[option, count, _get_part(count, whole)] for option, count in ranked if count],
        }
    options = sorted({str(option) for row in table.rows.values() for option in row if row[option]})
    return {
        "names": {option: names[option] for option in options if option in names},
        "colors": {
            option: list(PARTY_COLORS[option]) for option in options if option in PARTY_COLORS
        },
        "units": units,
    }


def get_majorities(seats: Mapping[str, int], size: int) -> dict[str, dict[str, Any]]:
    """For each kind of majority the seats it needs, and the parties that could reach it."""
    largest = dict(sorted(seats.items(), key=lambda its: -its[1])[:LARGEST_GROUPS])
    found = {}
    for name, (share, is_enough) in MAJORITIES.items():
        needed = (calc.compute_share_needed if is_enough else calc.compute_majority_needed)(
            size, share
        )
        found[name] = {
            "needed": needed,
            "groups": [list(its) for its in calc.compute_minimal_majorities(largest, needed)],
        }
    return found


def draw(seats: str, plan: str, left: str) -> str:
    """Draw a chamber in a seating plan. Texts in are JSON.

    ``seats`` lists ``[party, seats]`` as a result does, with ``null`` for members without a
    party. ``left`` lists the parties on the left of the chair, which counts for opposing
    benches only.
    """
    given: dict[str | None, int] = dict(json.loads(seats))
    return str(
        draw_chamber(
            given,
            colors=_get_colors([party for party in given if party is not None]),
            width=WIDTH_DRAWING,
            plan=plan,
            side_left=json.loads(left) if plan == "opposing_benches" else (),
        )
    )


def _get_colors(parties: Sequence[str]) -> dict[str, tuple[str, str]]:
    """The colour of each party, in the order from left to right; the unknown ones come last."""
    colors = {party: tones for party, tones in PARTY_COLORS.items() if party in parties}
    for place, party in enumerate(party for party in parties if party not in colors):
        tone = FALLBACK_COLORS[place % len(FALLBACK_COLORS)]
        colors[party] = (tone.light, tone.dark)
    return colors


def _get_steps(
    protocol: Sequence[Step | Phase],
    trace: Trace,
    parties: Sequence[str],
    names: Mapping[str, str],
) -> tuple[list[dict[str, Any]], list[dict[str, dict[str, int]]]]:
    """Every entry of the trace with what is known after it, and the tables of the lists."""
    steps: list[dict[str, Any]] = []
    lists: list[dict[str, dict[str, int]]] = []
    table: Table = {party: {} for party in [*parties, "other"]}
    values: dict[str, int | float | str] = {}  # for the places in the texts
    size: int | None = None
    winners = trace.get_state(-1).get("mandates_unit")
    if winners is not None:  # known from the start, where the votes for them are not on record
        _fill(table, parties, "won", _count_won(winners))
    for entry, step, is_own in _match(protocol, trace):
        changed: list[str] = []
        text = _get_text(step)
        if entry.skipped_because is not None:
            text += ".skipped"
        if isinstance(step, Loop) and not is_own:
            raise AssertionError(f"{step.name} stands inside another loop")
        for name in ("share", "number_unit_seats", "factor", "limit"):
            if getattr(step, name, None) is not None:
                values[name] = _show_setting(name, getattr(step, name))
        if hasattr(step, "method"):
            values["method"] = _show_setting("method", step.method)
        for fact, value in entry.writes.items():
            if isinstance(value, Counts) and value.by == "option":
                values["units"] = len(value.rows)
            elif isinstance(value, Counts) and value.by == "party":
                votes = value.compute_column_totals()
                values["number"] = len(votes)
                values["parts"] = len(value.rows)
                if "votes" in table["other"]:
                    continue  # the same votes, added up for other units
                _fill(table, parties, "votes", votes)
                table["other"]["votes"] = sum(
                    count for party, count in votes.items() if party not in parties
                )
                total = sum(votes.values())
                for row in table.values():
                    row["share"] = float(round(100 * Fraction(row["votes"]) / total, 1))
                changed += ["votes", "share"]
            elif isinstance(value, Counts):
                values["passed"] = len(value.compute_column_totals())
            elif fact == "mandates_unit":
                won = _count_won(value)
                _fill(table, parties, "won", won)
                changed.append("won")
                values["units"] = len(cast("tuple[UnitResult, ...]", value))
                if won:
                    first = won.most_common(1)[0][0]
                    values |= {"party": names.get(first, first), "won": won[first]}
            elif fact in ("entitlement", "seats_list", "overhang"):
                _fill(table, parties, fact, cast("dict[str, int]", value))
                changed.append(fact)
            elif fact in ("entitlement_per_list", "held_per_list"):
                lists.append(
                    {
                        party: {unit or "": count for unit, count in per_unit.items()}
                        for party, per_unit in cast(
                            "dict[str, dict[str | None, int]]", value
                        ).items()
                    }
                )
            elif fact == "size_chamber":
                size = cast(int, value)
            elif fact == "seats_to_apportion":
                values["seats"] = cast(int, value)
            elif fact == "size_caucus":
                values["caucus"] = cast(int, value)
            elif isinstance(value, int):
                values["cast"] = value
        if "overhang" in changed:
            over = {
                party: row.get("overhang", 0) for party, row in table.items() if party != "other"
            }
            values["over"] = int(sum(over.values()))
            # the texts speak of the party with the most of it
            most = max(over, key=lambda party: over[party])
            if over[most]:
                values |= {
                    "party": names.get(most, most),
                    "owed": int(table[most]["entitlement"]),
                    "won": int(table[most]["won"]),
                    "overhang": int(over[most]),
                }
            else:
                text += ".none"
        if entry.step == "FormChamber":
            values["members"] = len(cast(Chamber, entry.writes["chamber"]).mandates)
        steps.append(
            {
                "text": text,
                "kind": entry.step,
                "phase": entry.phase,
                "provision": entry.provision,
                "round": None if entry.round is None else entry.round + 1,
                "size": size,
                "changed": changed,
                "rows": {party: dict(row) for party, row in table.items()},
                "values": {"size": size, **values},
                "writes": list(entry.writes),
                "lists": len(lists) - 1 if lists else None,
            }
        )
    return steps, lists


def _fill(table: Table, parties: Sequence[str], column: str, numbers: Mapping[str, int]) -> None:
    """Set a column. A party that is not named has none of these seats."""
    for party in parties:
        table[party][column] = numbers[party] if party in numbers else 0


def _count_won(winners: object) -> Counter[str]:
    return Counter(
        winner.party
        for winner in cast("tuple[UnitResult, ...]", winners)
        if winner.party is not None
    )


# ------------------------------------------------------------------
# The votes of an election as a small file
# ------------------------------------------------------------------
UNIT = "wahlkreis"
OTHER_WAYS = ("stadthaelfte",)
"""The other hierarchies a law asks for, beside the electoral one."""


def pack_votes(inputs: Mapping[Fact, object], names: Mapping[str, str]) -> dict[str, Any]:
    """The inputs of an election, with the votes added up as far as no law can tell.

    A row is a Wahlkreis, or the part of it that lies in one half of a city, where a law asks
    for these. So a file of some 100,000 rows becomes one of a few thousand numbers.
    """
    ways = cast("dict[str, Hierarchy]", inputs[HIERARCHIES])
    kept = {name: ways[name] for name in ("electoral", *OTHER_WAYS) if name in ways}
    if inputs[LOTS]:
        raise ValueError("an election with a lot needs it in the file of the votes")
    units: dict[str, dict[str, str]] = {}
    votes: dict[str, Counter[str]] = {}
    for row in cast(Tally, inputs[TALLY]).rows:
        if row.option is None and row.kind != INVALID:
            continue  # who was entitled and who voted decides no seat
        parents = {
            name: way.get_ancestor(row.unit, UNIT if name == "electoral" else name)
            for name, way in kept.items()
        }
        unit = "/".join(("votes", *parents.values()))
        units[unit] = parents
        column = f"{row.section}:{row.option or ''}"
        votes.setdefault(unit, Counter())[column] += row.count
    columns = sorted({column for row in votes.values() for column in row})
    options = cast("dict[str, str | None]", inputs[OPTIONS])
    winners = cast("tuple[UnitResult, ...] | None", inputs.get(MANDATES_UNIT))
    return {
        "units": units,
        "ways": {
            name: [item for item in way.get_items() if item[1] in ("land", "bezirk", UNIT, name)]
            for name, way in kept.items()
        },
        "columns": columns,
        "votes": {
            unit: [row[column] if column in row else None for column in columns]
            for unit, row in votes.items()
        },
        "options": options,
        "lists": [
            {"level": its.level, "parties": sorted(its.parties)}
            for its in cast("tuple[ListsPerUnit, ...]", inputs[LISTS])
        ],
        "winners": winners and [[its.unit, its.party] for its in winners],
        "names": {
            party: names[party]
            for party in sorted({party for party in options.values() if party and party in names})
        },
    }


def unpack_votes(packed: Mapping[str, Any]) -> dict[Fact, object]:
    """The inputs of an election from its small file."""
    ways = {}
    for name, items in packed["ways"].items():
        units = {unit: (level, parent) for unit, level, parent in items}
        units |= {unit: ("teil", parents[name]) for unit, parents in packed["units"].items()}
        ways[name] = Hierarchy(name, units)
    rows = []
    for unit, counts in packed["votes"].items():
        for column, count in zip(packed["columns"], counts, strict=True):
            if count is None:
                continue
            section, option = column.split(":", 1)
            kind = "votes" if option else INVALID
            rows.append(TallyRow(unit, kind, section, None, option or None, count))
    inputs: dict[Fact, object] = {
        TALLY: Tally(rows),
        OPTIONS: dict(packed["options"]),
        HIERARCHIES: ways,
        LOTS: (),
        LISTS: tuple(
            ListsPerUnit(level=its["level"], parties=frozenset(its["parties"]))
            for its in packed["lists"]
        ),
    }
    if packed["winners"]:
        inputs[MANDATES_UNIT] = tuple(
            UnitResult(unit, party, party, 0) for unit, party in packed["winners"]
        )
    return inputs


# ------------------------------------------------------------------
# One question of the page
# ------------------------------------------------------------------
_unpacked: dict[str, tuple[dict[Fact, object], dict[str, str]]] = {}


def answer(slug: str, packed: str, draft: str) -> str:
    """Say whether a draft can run on an election, and run it. Texts in and out are JSON.

    The answer holds ``problems`` (the steps that lack something), ``before`` (what is known
    before each step, for the steps that could be added there), and either ``result`` or
    ``error``, the reason the run stopped.
    """
    if slug not in _unpacked:
        votes = json.loads(packed)
        _unpacked[slug] = unpack_votes(votes), votes["names"]
    inputs, names = _unpacked[slug]
    parts = json.loads(draft)
    reply: dict[str, Any] = {"problems": [], "before": {}, "result": None, "error": None}
    try:
        reply["problems"], reply["before"] = find_problems(parts, [fact.name for fact in inputs])
        if not reply["problems"]:
            reply["result"] = get_result(build_protocol(parts), inputs, names)
    except UnresolvedTieError as error:
        reply["error"] = {"kind": "tie", "message": str(error)}
    except (WahlwerkError, ValueError) as error:
        reply["error"] = {"kind": "stopped", "message": str(error)}
    except Exception as error:  # noqa: BLE001 -- a law nobody wrote can fail anywhere; say so
        reply["error"] = {"kind": "stopped", "message": f"{type(error).__name__}: {error}"}
    return json.dumps(reply, ensure_ascii=False)
