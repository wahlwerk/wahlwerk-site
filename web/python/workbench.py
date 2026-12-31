"""Run an election under a law, as it stands or changed, and gather what a page shows of it.

The build and the browser use this one module: ``build.py`` for the elections as they were, and
the page on which a law can be changed for every other run. So both show the same thing.

A law is shown as a draft: its phases, and in each the steps by id. A step in a draft can be
switched off, get other settings, stand elsewhere in its phase, or come from another law.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import asdict, dataclass, fields, is_dataclass, replace
from fractions import Fraction
from typing import Any, cast

from wahlwerk import calc
from wahlwerk.draw import draw_chamber
from wahlwerk.draw.style import FALLBACK_COLORS
from wahlwerk.engine import Loop, Phase, Step, run_protocol
from wahlwerk.errors import SeatsOutsideError, UnresolvedTieError, WahlwerkError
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
from wahlwerk.rules.election import (
    AdmitEveryParty,
    ApplyThreshold,
    ApplyThresholdPerPart,
    ApportionToLists,
    Ballot,
    ElectOnePerUnit,
    RaiseUntilLeastSeats,
    SetLeastSeatsPerList,
    SumVotes,
    fit_inputs,
    fit_protocol,
)
from wahlwerk.systems import de, uk
from wahlwerk.systems.de import (
    BWAHLG_1956,
    BWAHLG_1964,
    BWAHLG_1985,
    BWAHLG_1990,
    BWAHLG_1993,
    BWAHLG_1998,
    BWAHLG_2008,
    BWAHLG_2013,
    BWAHLG_2020,
    BWAHLG_2024,
    LKWG_2011,
    LWAHLG_1990,
    LWAHLG_1995,
    LWAHLG_1999,
    LWAHLG_2006,
    LWAHLG_2025,
    LWG_2021,
    WAHLG_1949,
    WAHLG_1953,
)
from wahlwerk.systems.uk import RPA_2010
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
    "write_value",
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
        (RPA_2010, "RPA 1983"),
        (WAHLG_1949, "WahlG 1949"),
        (WAHLG_1953, "WahlG 1953"),
        (BWAHLG_1956, "BWahlG 1956"),
        (BWAHLG_1964, "BWahlG 1964"),
        (BWAHLG_1985, "BWahlG 1985"),
        (BWAHLG_1990, "BWahlG 1990"),
        (BWAHLG_1993, "BWahlG 1993"),
        (BWAHLG_1998, "BWahlG 1998"),
        (BWAHLG_2008, "BWahlG 2008"),
        (BWAHLG_2013, "BWahlG 2013"),
        (BWAHLG_2020, "BWahlG 2020"),
        (BWAHLG_2024, "BWahlG 2024"),
    )
}
"""The electoral laws a page can start from, with the short name they are cited by."""

PARTY_COLORS = {**de.PARTY_COLORS, **uk.PARTY_COLORS}
"""The colours of the parties of every country. No party id stands in two of them."""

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
    "number_ignored": "whole",
    "takes_mean": "yes",
}
"""The settings a page offers. The others say which votes and units a step works on."""

ONE_VOTE = "stimme"
"""The section of a paper with one vote, which counts for the person and for the party."""

LARGEST_CHAMBER = 5000
"""A chamber with more seats is not drawn; the run stops and says so."""

MAJORITIES: dict[str, tuple[Fraction, bool]] = {
    "half": (Fraction(1, 2), False),
    "three_fifths": (Fraction(3, 5), True),
    "two_thirds": (Fraction(2, 3), True),
}
"""The majorities a page asks for: the share, and whether exactly that share is enough."""

LONGEST_LOOP = 60
"""Of a loop with more rounds only the first and the last are listed, ``ROUNDS_KEPT`` of each."""

ROUNDS_KEPT = 5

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


def _works_on_persons(step: Step) -> bool:
    """Whether a step finds the winners of the units, which some records only name."""
    return isinstance(step, ElectOnePerUnit) or (isinstance(step, SumVotes) and step.by == "option")


def get_draft(law_id: str, *, has_winners: bool = False) -> list[dict[str, Any]]:
    """A law as a draft, unchanged.

    Where only the winners of the units were published and not the votes for them, the steps that
    work on these votes are off, as :func:`wahlwerk.rules.leave_out_section` does it for a run.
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
            is_off = has_winners and _works_on_persons(step)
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
        value = getattr(step, field.name)
        # seats that are named unit by unit are no one number a page can set
        if field.name not in SETTINGS or isinstance(value, tuple):
            continue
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
        "is_for_persons": _works_on_persons(step),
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


def _find_stand_ins(draft: Sequence[Mapping[str, Any]], inputs: Iterable[str]) -> dict[str, Step]:
    """What runs in place of the steps that are off, by the key of each.

    Nothing does where its facts are known all the same: from the votes, or from another step.
    """
    known = set(inputs)
    for entry, is_on in _iterate(draft):
        if is_on:
            known |= {fact.name for fact in NODES[entry["id"]].get_writes()}
    found = {}
    for part in draft:
        for entry in part["steps"]:
            step = NODES[entry["id"]].get_stand_in() if entry["off"] else None
            if step is None:
                continue
            writes = {fact.name for fact in step.get_writes()}
            if not writes & known:
                found[entry["key"]] = step
                known |= writes
    return found


def build_protocol(draft: Sequence[Mapping[str, Any]], inputs: Iterable[str]) -> tuple[Phase, ...]:
    """The protocol a draft stands for: the steps that are on, in their order.

    In place of a rule that is off runs what the law amounts to without it, where the engine
    knows that. ``inputs`` names the facts of the votes.
    """
    stand_ins = _find_stand_ins(draft, inputs)
    phases = []
    for part in draft:
        steps = []
        for entry in part["steps"]:
            if not entry["off"]:
                steps.append(_build_step(entry))
            elif entry["key"] in stand_ins:
                steps.append(stand_ins[entry["key"]])
        phases.append(Phase(part["phase"], tuple(steps)))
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
    inputs = set(inputs)
    stand_ins = _find_stand_ins(draft, inputs)
    known = _Known(set(inputs), {})
    problems: list[dict[str, Any]] = []
    why: str
    by: str | None
    before: dict[str, list[str]] = {}
    for entry, is_on in _iterate(draft):
        step = NODES[entry["id"]]
        writes = [its.name for its in step.get_writes()]
        before[entry["key"]] = sorted(known.facts)
        stand_in = stand_ins.get(entry["key"])
        if stand_in and {fact.name for fact in stand_in.get_reads()} <= known.facts:
            known.facts.update(fact.name for fact in stand_in.get_writes())
            continue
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
        parts += [step.by, step.level]
        if step.section == ONE_VOTE:
            parts.append(ONE_VOTE)
    elif isinstance(step, ElectOnePerUnit):
        parts.append(step.level)
    elif isinstance(step, ApplyThreshold):
        parts.append("cast" if step.counts_invalid else "valid")
        if step.number_unit_seats is not None:
            parts.append("units")
    elif isinstance(step, ApplyThresholdPerPart):
        parts.append(step.part)
    elif isinstance(step, ApportionToLists):
        parts.append("held" if step.keeps_held else step.level)
    elif isinstance(step, SetLeastSeatsPerList) and step.takes_mean:
        parts.append("mean")
    elif isinstance(step, RaiseUntilLeastSeats) and step.number_ignored:
        parts.append("ignored")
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
    """Run a protocol and gather what a page shows: the steps, the parties and their seats."""
    trace = run_protocol(protocol, inputs)
    chamber = cast(Chamber, trace.get_fact("chamber"))
    seats = chamber.get_seats_by_party()
    if not seats:
        raise ValueError("nobody is elected")
    if sum(seats.values()) > LARGEST_CHAMBER:
        raise ValueError("size")
    options = cast("dict[str, str | None]", inputs[OPTIONS])
    votes = _get_votes(trace, options)
    # the most seats first, and of two with as many the one with more votes
    parties = sorted(
        (party for party in seats if party is not None),
        key=lambda party: (-seats[party], -votes[party], party),
    )
    colors = _get_colors(parties)
    steps, lists = _get_steps(protocol, trace, parties, names, options)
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
        # what the votes lack that the law asks for; the law of the election finds it all
        "assumed": [],
        "seats": _get_seats(trace, inputs, parties, seats),
        "majorities": get_majorities({party: seats[party] for party in parties}, chamber.size),
        "steps": steps,
        "lists": lists,
        # the step from which parties are out; a law without a threshold has none
        "threshold": next(
            (
                place
                for place, step in enumerate(steps)
                if any(fact.endswith("eligible party") for fact in step["writes"])
                and step["kind"] != AdmitEveryParty.__name__
            ),
            None,
        ),
    }


def _get_votes(trace: Trace, options: Mapping[str, str | None]) -> dict[str, int]:
    """The votes of each party: those the law adds up by party, or else those for its persons.

    Raises
    ------
    ValueError
        If the law adds up no votes at all.
    """
    written = [value for entry in trace.entries for value in entry.writes.values()]
    counts = [value for value in written if isinstance(value, Counts)]
    by_party = next((value for value in counts if value.by == "party"), None)
    if by_party is not None:
        return dict(by_party.compute_column_totals())
    by_option = next((value for value in counts if value.by == "option"), None)
    if by_option is None:
        raise ValueError("the law adds up no votes")
    return _sum_by_party(by_option, options)


def _sum_by_party(counts: Counts, options: Mapping[str, str | None]) -> dict[str, int]:
    """The votes for persons, added up for the party of each. A person without one is left out."""
    votes: Counter[str] = Counter()
    for option, count in counts.compute_column_totals().items():
        party = options[str(option)]
        if party is not None:
            votes[party] += count
    return dict(votes)


def _get_unit_votes(state: Mapping[str, object]) -> Counts | None:
    """The votes for persons in each unit, where a step has added them up."""
    return next(
        (value for value in state.values() if isinstance(value, Counts) and value.by == "option"),
        None,
    )


def _get_seats(
    trace: Trace,
    inputs: Mapping[Fact, object],
    parties: Sequence[str],
    seats: Mapping[str | None, int],
) -> dict[str, dict[str, Any]]:
    """How each seat of a party came about, in the order in which the seats are drawn.

    First come the units it won, with the votes and the lead where the votes for persons are
    on record, then the seats from each of its lists. The law does not say which single seat is
    one of overhang or levelling, only how many there are. Under a law that owes no seats by
    votes these three are not known, and stay empty.
    """
    state = trace.get_state(len(trace.entries) - 1)
    winners = cast("tuple[UnitResult, ...]", state["mandates_unit"])
    table = _get_unit_votes(state)
    won: dict[str, list[dict[str, Any]]] = {party: [] for party in parties}
    for winner in winners:
        if winner.party is None:
            continue
        its: dict[str, Any] = {"unit": winner.unit, "votes": None, "lead": None}
        its |= {"share": None, "margin": None, "has_majority": None}
        if table is not None and "mandates_unit" not in {fact.name for fact in inputs}:
            row = table.rows[winner.unit]
            votes = row[winner.option]
            others = [count for option, count in row.items() if option != winner.option]
            lead = votes - max(others, default=0)
            whole = votes + sum(others)
            its |= {"votes": votes, "lead": lead, "has_majority": 2 * votes > whole}
            # of all valid votes for persons there, in per cent
            its |= {"share": _get_part(votes, whole), "margin": _get_part(lead, whole)}
        won[winner.party].append(its)
    listed = cast("dict[str, int]", state["seats_list"] if "seats_list" in state else {})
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
            "owed": first if "entitlement" in state else None,
            "overhang": over.get(party, 0) if "entitlement" in state else None,
            # what came on top when the chamber was raised
            "levelling": (
                seats[party] - first - over.get(party, 0) if "entitlement" in state else None
            ),
        }
    return found


def _get_part(count: int, whole: int) -> float:
    """A part in per cent, rounded for the eye."""
    return float(round(100 * Fraction(count, whole), 1))


def get_districts(
    protocol: Sequence[Step | Phase],
    inputs: Mapping[Fact, object],
    names: Mapping[str, str],
    places: Mapping[str, str],
) -> dict[str, Any]:
    """The votes for persons in every unit, the most first, with their share in per cent.

    They do not depend on the law, so the page reads them once per election. A person without a
    party has no name in ``names``. ``places`` names the units that are known by a name and not
    by a number.

    Raises
    ------
    ValueError
        If the law adds up no votes for persons, or invalid votes stand among them.
    """
    trace = run_protocol(protocol, inputs)
    table = _get_unit_votes(trace.get_state(len(trace.entries) - 1))
    if table is None:
        raise ValueError("the law adds up no votes for persons")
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
        "places": {unit: places[unit] for unit in units if unit in places},
        "units": units,
    }


def get_majorities(seats: Mapping[str, int], size: int) -> dict[str, dict[str, Any]]:
    """For each kind of majority the seats it needs, and the parties that could reach it."""
    return {
        name: {"needed": needed, "groups": _get_groups(seats, needed)}
        for name, needed in _get_needed(size).items()
    }


def _get_needed(size: int) -> dict[str, int]:
    """The seats each kind of majority needs in a chamber of a size."""
    return {
        name: (calc.compute_share_needed if is_enough else calc.compute_majority_needed)(
            size, share
        )
        for name, (share, is_enough) in MAJORITIES.items()
    }


def _get_groups(seats: Mapping[str, int], needed: int) -> list[list[str]]:
    """The groups of the largest parties that hold so many seats and need each member."""
    largest = dict(sorted(seats.items(), key=lambda its: -its[1])[:LARGEST_GROUPS])
    return [list(its) for its in calc.compute_minimal_majorities(largest, needed)]


def list_groups(question: str) -> str:
    """The possible majorities for a number of seats. Texts in and out are JSON.

    The question holds ``seats``, a list of ``[party, seats]``, and the seats ``needed``.
    """
    asked = json.loads(question)
    return json.dumps(_get_groups(dict(asked["seats"]), asked["needed"]))


def draw(question: str) -> str:
    """Draw a chamber as the question, a text in JSON, asks for it.

    It holds ``seats``, a list of ``[party, seats]`` with ``null`` for members without a party;
    the seating ``plan``; ``left``, the parties that sit together on the left of the chair;
    ``majority``, the seat after which a line is drawn, or ``null``; and ``has_seats``, false for
    one plain shape per party; and the ``width`` in pixels, at which its numbers can be read.
    """
    asked = json.loads(question)
    given: dict[str | None, int] = dict(asked["seats"])
    return str(
        draw_chamber(
            given,
            colors=_get_colors([party for party in given if party is not None]),
            width=asked["width"],
            plan=asked["plan"],
            side_left=asked["left"],
            majority=asked["majority"],
            has_seats=asked["has_seats"],
            has_words=False,  # the page says them, in its language
        )
    )


def _get_colors(parties: Sequence[str]) -> dict[str, tuple[str, str]]:
    """The colour of each party, in the order from left to right; the unknown ones come last."""
    colors = {party: tones for party, tones in PARTY_COLORS.items() if party in parties}
    for place, party in enumerate(party for party in parties if party not in colors):
        tone = FALLBACK_COLORS[place % len(FALLBACK_COLORS)]
        colors[party] = (tone.light, tone.dark)
    return colors


LONGEST = 12
"""So many entries of a collection are written out; of the others only the number is said."""

WIDTH_CODE = 84
"""Characters in a line of a value written as code."""


def _get_order(item: tuple[object, object]) -> tuple[bool, list[tuple[bool, int, str]]]:
    """Where an entry of a mapping stands: by its key, numbers in it by size, ``None`` last."""
    parts = re.findall(r"\d+|\D+", str(item[0]))
    return item[0] is None, [
        (not its.isdigit(), int(its) if its.isdigit() else 0, its) for its in parts
    ]


def write_value(value: object, *, room: int = WIDTH_CODE) -> str:
    """A value as the code that makes it: on one line where it fits, else a line per part.

    A long collection is cut, and a comment says how many entries are missing. A mapping has no
    order that means something, so it is written by its keys.
    """
    rest = 0
    if is_dataclass(value) and not isinstance(value, type):
        begin, end = f"{type(value).__name__}(", ")"
        pairs = [(f"{its.name}=", getattr(value, its.name)) for its in fields(value) if its.repr]
    elif isinstance(value, Mapping):
        begin, end = "{", "}"
        pairs = [
            (f"{key!r}: ", its) for key, its in sorted(value.items(), key=_get_order)[:LONGEST]
        ]
        rest = len(value) - len(pairs)
    elif isinstance(value, (tuple, list)):
        begin, end = ("(", ",)" if len(value) == 1 else ")") if isinstance(value, tuple) else "[]"
        pairs = [("", its) for its in value[:LONGEST]]
        rest = len(value) - len(pairs)
    else:
        return repr(value)
    parts = [name + write_value(its, room=room - 4 - len(name)) for name, its in pairs]
    line = begin + ", ".join(parts) + end
    if not rest and len(line) <= room and "\n" not in line:
        return line
    lines = [f"{part}," for part in parts] + ([f"...  # {rest} more"] if rest else [])
    inside = "\n".join(lines).replace("\n", "\n    ")
    return f"{begin}\n    {inside}\n{end[-1]}"


def _get_type(values: Iterable[object]) -> str:
    """The type that all these values share, with that of what they hold."""
    kinds: dict[type, list[object]] = {}
    for value in values:
        kinds.setdefault(type(value), []).append(value)
    names = []
    for kind, its in kinds.items():
        if issubclass(kind, Mapping):
            keys = [key for value in its for key in cast("Mapping[object, object]", value)]
            held = [
                part for value in its for part in cast("Mapping[object, object]", value).values()
            ]
            names.append(f"dict[{_get_type(keys)}, {_get_type(held)}]" if keys else "dict")
        elif issubclass(kind, tuple):
            held = [part for value in its for part in cast("tuple[object, ...]", value)]
            names.append(f"tuple[{_get_type(held)}, ...]" if held else "tuple")
        else:
            names.append("None" if kind is type(None) else kind.__name__)
    # None last, as it is written in Python
    return " | ".join(sorted(names, key=lambda name: (name == "None", name)))


def _describe_facts(writes: Mapping[str, object]) -> dict[str, dict[str, Any]]:
    """Each fact a step wrote: its type, how many entries it has, and the value as code."""
    return {
        fact: {
            "type": _get_type([value]),
            "entries": len(value) if isinstance(value, (tuple, Mapping)) else None,
            "code": write_value(value),
        }
        for fact, value in writes.items()
    }


class _Filling:
    """The chamber while it fills: the seats of each party so far, and those that are given.

    A party is owed seats by its votes before they are filled, and keeps a seat it has won even
    where it is owed fewer. So its seats are the larger of the two, and what is given of them are
    the seats won and those from a list.

    A seat of the chamber that no party is owed yet is open. So a chamber that gains a seat shows
    it empty until the seats are divided again, under whatever law raised it.
    """

    def __init__(self, parties: Sequence[str]) -> None:
        self.parties = parties
        self.seats = dict.fromkeys(parties, 0)
        self.given = dict.fromkeys(parties, 0)
        self.independent = 0
        self._won = dict.fromkeys(parties, 0)
        self._owed: dict[str, int] | None = None  # not known before the seats are divided

    def set_winners(self, winners: Sequence[UnitResult]) -> None:
        """Give the seats won in a unit."""
        won = _count_won(winners)
        self._won = {party: won[party] for party in self.parties}
        self.seats, self.given = dict(self._won), dict(self._won)
        self.independent = len(winners) - won.total()

    def set_owed(self, owed: Mapping[str, int]) -> None:
        """Set aside the seats owed by votes. What was given beyond them is open again."""
        self._owed = {party: owed.get(party, 0) for party in self.parties}
        self.seats = {party: max(self._won[party], owed.get(party, 0)) for party in self.parties}
        self.given = {party: min(self.given[party], self.seats[party]) for party in self.parties}

    def set_listed(self, listed: Mapping[str, int]) -> None:
        """Give the seats from the lists."""
        self.given = {party: self._won[party] + listed.get(party, 0) for party in self.parties}
        self.seats = dict(self.given)

    def describe(self, size: int | None) -> list[list[Any]]:
        """Every party with its seats and those given; last, under ``None``, what is no party's.

        The seats that are not a party's are those of members without one, who come first, and
        those that are still open.
        """
        rows: list[list[Any]] = [
            [party, self.seats[party], self.given[party]] for party in self.parties
        ]
        # of the size, the seats that are owed to a party; before that, those that are held
        if self._owed is None:
            taken = sum(self.seats.values())
        else:
            # a party that is owed nothing keeps what it won: it took no part in the division
            taken = sum(owed or self._won[party] for party, owed in self._owed.items())
        others = max(self.independent, (size or 0) - taken)
        return [*rows, [None, others, self.independent]]


def _find_left_out(trace: Trace) -> set[int]:
    """The entries of the rounds in the middle of a long loop, which a page does not list."""
    entries = [entry for entry in trace.entries if entry.round is not None]
    last: dict[str | None, int] = {}
    for entry in entries:
        last[entry.within] = max(last.get(entry.within, 0), entry.round or 0)
    return {
        entry.index
        for entry in entries
        if last[entry.within] >= LONGEST_LOOP
        and ROUNDS_KEPT <= (entry.round or 0) <= last[entry.within] - ROUNDS_KEPT
    }


def _get_steps(
    protocol: Sequence[Step | Phase],
    trace: Trace,
    parties: Sequence[str],
    names: Mapping[str, str],
    options: Mapping[str, str | None],
) -> tuple[list[dict[str, Any]], list[dict[str, dict[str, int]]]]:
    """Every entry of the trace with what is known after it, and the tables of the lists."""
    # a law that never adds up votes by party shows those for the persons of each party
    has_party_votes = any(
        isinstance(value, Counts) and value.by == "party"
        for entry in trace.entries
        for value in entry.writes.values()
    )
    steps: list[dict[str, Any]] = []
    lists: list[dict[str, dict[str, int]]] = []
    table: Table = {party: {} for party in [*parties, "other"]}
    values: dict[str, int | float | str] = {}  # for the places in the texts
    size: int | None = None
    filling = _Filling(parties)
    left_out = _find_left_out(trace)
    winners = trace.get_state(-1).get("mandates_unit")
    if winners is not None:  # known from the start, where the votes for them are not on record
        _fill(table, parties, "won", _count_won(winners))
        filling.set_winners(cast("tuple[UnitResult, ...]", winners))
        table["other"]["won"] = filling.independent
    for entry, step, is_own in _match(protocol, trace):
        changed: list[str] = []
        text = _get_text(step)
        if entry.skipped_because is not None:
            text += ".skipped"
        if isinstance(step, Loop) and not is_own:
            raise AssertionError(f"{step.name} stands inside another loop")
        for name in ("share", "number_unit_seats", "factor", "limit", "number_ignored"):
            if getattr(step, name, None) is not None:
                values[name] = _show_setting(name, getattr(step, name))
        if hasattr(step, "method"):
            values["method"] = _show_setting("method", step.method)
        for fact, value in entry.writes.items():
            if isinstance(value, Counts) and value.by == "option":
                values["units"] = len(value.rows)
                if not has_party_votes:
                    all_votes = sum(value.compute_column_totals().values())
                    _fill_votes(table, parties, _sum_by_party(value, options), all_votes)
                    changed += ["votes", "share"]
            elif isinstance(value, Counts) and value.by == "party":
                votes = value.compute_column_totals()
                values["number"] = len(votes)
                values["parts"] = len(value.rows)
                if "votes" in table["other"]:
                    continue  # the same votes, added up for other units
                _fill_votes(table, parties, votes, sum(votes.values()))
                changed += ["votes", "share"]
            elif isinstance(value, Counts):
                values["passed"] = len(value.compute_column_totals())
            elif fact == "mandates_unit":
                won = _count_won(value)
                _fill(table, parties, "won", won)
                changed.append("won")
                filling.set_winners(cast("tuple[UnitResult, ...]", value))
                table["other"]["won"] = filling.independent
                values["units"] = len(cast("tuple[UnitResult, ...]", value))
                if won:
                    first = won.most_common(1)[0][0]
                    values |= {"party": names.get(first, first), "won": won[first]}
            elif fact in ("entitlement", "seats_list", "overhang"):
                numbers = cast("dict[str, int]", value)
                _fill(table, parties, fact, numbers)
                changed.append(fact)
                if fact == "entitlement":
                    filling.set_owed(numbers)
                elif fact == "seats_list":
                    filling.set_listed(numbers)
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
            elif fact == "size_per_unit":
                values["parts"] = len(cast("dict[str, int]", value))
            elif fact == "seats_least":
                values["least"] = sum(cast("dict[str, int]", value).values())
            elif fact == "winners_without_seat":
                values["unseated"] = len(cast("tuple[UnitResult, ...]", value))
            elif fact == "seats_to_apportion":
                values["seats"] = cast(int, value)
            elif fact == "size_caucus":
                values["caucus"] = cast(int, value)
            elif isinstance(value, int):
                values["cast"] = value
        # votes for parties that are added up in several units are said to be
        if isinstance(step, SumVotes) and step.by == "party" and step.level == "land":
            if cast(int, values["parts"]) > 1:
                text += ".each"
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
            elif entry.step != "CoverUnitSeatsPerList":  # which never leaves any
                text += ".none"
        if entry.step == "FormChamber":
            values["members"] = len(cast(Chamber, entry.writes["chamber"]).mandates)
        seats = filling.describe(size)
        total = sum(count for _, count, _ in seats)
        # known once somebody has a seat
        if any(given for *_, given in seats):
            before = {party: row.get("given") for party, row in table.items()}
            _fill(table, parties, "given", filling.given)
            table["other"]["given"] = filling.independent
            for row in table.values():  # in per cent of all seats there are after this step
                row["part"] = float(round(100 * Fraction(int(row["given"]), total), 1))
            if before != {party: row["given"] for party, row in table.items()}:
                changed += ["given", "part"]
        if entry.index in left_out:
            continue
        since = (steps[-1]["round"] or 0) if steps else 0
        turn = 0 if entry.round is None else entry.round + 1
        steps.append(
            {
                "text": text,
                "kind": entry.step,
                "phase": entry.phase,
                "provision": entry.provision,
                "round": turn or None,
                # the rounds of a long loop that are not listed before this one
                "left_out": max(0, turn - since - 1) if since else 0,
                "size": size,
                "seats": seats,
                "needed": _get_needed(total) if total else None,
                "changed": changed,
                "rows": {party: dict(row) for party, row in table.items()},
                "values": {"size": size, **values},
                "writes": list(entry.writes),
                # the step and its facts as the engine holds them
                "entry": write_value(entry),
                "facts": _describe_facts(entry.writes),
                "lists": len(lists) - 1 if lists else None,
            }
        )
    return steps, lists


def _fill(table: Table, parties: Sequence[str], column: str, numbers: Mapping[str, int]) -> None:
    """Set a column. A party that is not named has none of these seats."""
    for party in parties:
        table[party][column] = numbers[party] if party in numbers else 0


def _fill_votes(table: Table, parties: Sequence[str], votes: Mapping[str, int], total: int) -> None:
    """Set the votes and the share of each party. ``other`` are all votes that are not theirs."""
    _fill(table, parties, "votes", votes)
    table["other"]["votes"] = total - sum(int(table[party]["votes"]) for party in parties)
    for row in table.values():
        row["share"] = float(round(100 * Fraction(row["votes"]) / total, 1))


def _count_won(winners: object) -> Counter[str]:
    return Counter(
        winner.party
        for winner in cast("tuple[UnitResult, ...]", winners)
        if winner.party is not None
    )


# ------------------------------------------------------------------
# The votes of an election as a small file
# ------------------------------------------------------------------
OTHER_WAYS = {"stadthaelfte": "stadthaelfte", "wahlgebiet": "wahlgebiet", "laender_1949": "land"}
"""The other hierarchies a law asks for, beside the electoral one, and the level it reads there."""

COUNTS = ("population",)
"""The counts that are no votes and by which a law divides seats."""


def pack_votes(
    inputs: Mapping[Fact, object], names: Mapping[str, str], ballot: Ballot
) -> dict[str, Any]:
    """The inputs of an election, with the votes added up as far as no law can tell.

    A row is a unit in which one person is elected, or the part of it that lies in one half of a
    city, where a law
    asks for these. So a file of some 100,000 rows becomes one of a few thousand numbers. Of a
    row only the votes that were cast stand in the file, each after the place of its column.
    """
    level = ballot.level_unit
    ways = cast("dict[str, Hierarchy]", inputs[HIERARCHIES])
    asked = {"electoral": level, **OTHER_WAYS}
    kept = {name: ways[name] for name in asked if name in ways}
    if inputs[LOTS]:
        raise ValueError("an election with a lot needs it in the file of the votes")
    units: dict[str, dict[str, str]] = {}
    votes: dict[str, Counter[str]] = {}
    counts = []
    for row in cast(Tally, inputs[TALLY]).rows:
        if row.kind in COUNTS:
            counts.append([row.unit, row.kind, row.count])
            continue
        if row.option is None and row.kind != INVALID:
            continue  # who was entitled and who voted decides no seat
        parents = {name: way.get_ancestor(row.unit, asked[name]) for name, way in kept.items()}
        unit = "/".join(("votes", *parents.values()))
        units[unit] = parents
        column = f"{row.section}:{row.option or ''}"
        votes.setdefault(unit, Counter())[column] += row.count
    columns = sorted({column for row in votes.values() for column in row})
    options = cast("dict[str, str | None]", inputs[OPTIONS])
    winners = cast("tuple[UnitResult, ...] | None", inputs.get(MANDATES_UNIT))
    return {
        # what was voted on, so that a law with another ballot paper finds its votes
        "ballot": asdict(ballot),
        "units": units,
        "ways": {
            name: [item for item in way.get_items() if _is_kept(way, item[0], {level, asked[name]})]
            for name, way in kept.items()
        },
        "columns": columns,
        "counts": counts,
        "votes": {
            unit: [
                number
                for place, column in enumerate(columns)
                if column in row
                for number in (place, row[column])
            ]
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


def _is_kept(way: Hierarchy, unit: str, lowest: set[str]) -> bool:
    """Whether a unit is one of the lowest levels a file keeps, or lies above one of them."""
    if way.get_level(unit) in lowest:
        return True
    return not any(level in lowest for level in _get_levels_above(way, unit))


def _get_levels_above(way: Hierarchy, unit: str) -> Iterator[str]:
    parent = way.get_parent(unit)
    while parent is not None:
        yield way.get_level(parent)
        parent = way.get_parent(parent)


def unpack_votes(packed: Mapping[str, Any]) -> dict[Fact, object]:
    """The inputs of an election from its small file."""
    ways = {}
    for name, items in packed["ways"].items():
        units = {unit: (level, parent) for unit, level, parent in items}
        units |= {unit: ("teil", parents[name]) for unit, parents in packed["units"].items()}
        ways[name] = Hierarchy(name, units)
    rows = []
    for unit, counts in packed["votes"].items():
        for place, count in zip(counts[::2], counts[1::2], strict=True):
            section, option = packed["columns"][place].split(":", 1)
            kind = "votes" if option else INVALID
            rows.append(TallyRow(unit, kind, section, None, option or None, count))
    counts = packed["counts"]
    rows += [TallyRow(unit, kind, None, None, None, count) for unit, kind, count in counts]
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
_unpacked: dict[str, tuple[dict[Fact, object], dict[str, str], Ballot]] = {}


def answer(slug: str, packed: str, draft: str) -> str:
    """Say whether a draft can run on an election, and run it. Texts in and out are JSON.

    The answer holds ``problems`` (the steps that lack something), ``before`` (what is known
    before each step, for the steps that could be added there), and either ``result`` or
    ``error``, the reason the run stopped.
    """
    if slug not in _unpacked:
        votes = json.loads(packed)
        _unpacked[slug] = unpack_votes(votes), votes["names"], Ballot(**votes["ballot"])
    inputs, names, ballot = _unpacked[slug]
    given = [fact.name for fact in inputs]
    parts = json.loads(draft)
    reply: dict[str, Any] = {"problems": [], "before": {}, "result": None, "error": None}
    try:
        reply["problems"], reply["before"] = find_problems(parts, given)
        if not reply["problems"]:
            protocol = build_protocol(parts, given)
            fitted, assumed = fit_inputs(inputs, ballot, protocol)
            try:
                result = get_result(protocol, fitted, names)
            except SeatsOutsideError as error:
                widened, begun = fit_protocol(protocol, error)
                result, assumed = get_result(widened, fitted, names), (*assumed, begun)
            reply["result"] = {**result, "assumed": [asdict(its) for its in assumed]}
    except UnresolvedTieError as error:
        reply["error"] = {"kind": "tie", "message": str(error)}
    except (WahlwerkError, ValueError) as error:
        reply["error"] = {"kind": "stopped", "message": str(error)}
    except Exception as error:  # noqa: BLE001 -- a law nobody wrote can fail anywhere; say so
        reply["error"] = {"kind": "stopped", "message": f"{type(error).__name__}: {error}"}
    return json.dumps(reply, ensure_ascii=False)
