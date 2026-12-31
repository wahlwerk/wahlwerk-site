"""What is on record for each election: its votes, its law, the published seats, the chamber.

It takes stock of the archive and of the laws of the engine and runs nothing. The page of the
archive shows it once as a timeline and once as a table.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date
from pathlib import Path
from typing import Any, cast

from wahlwerk import Law
from wahlwerk.io.files import read_toml
from wahlwerk.rules import ELECTION


def read_records(archive: Path, part: str, file: str) -> list[tuple[Path, dict[str, Any]]]:
    """Every record of one part of the archive, as its folder and what the record says of itself.

    Parameters
    ----------
    archive : Path
        The folder of the archive.
    part : str
        ``elections``, ``terms`` or ``divisions``.
    file : str
        The file each record describes itself in, such as ``election.toml``.
    """
    return [
        (path.parent, cast("dict[str, Any]", read_toml(path)))
        for path in sorted((archive / part).rglob(file))
    ]


LAW_OF_DAY = {("de.bund.bundestag", date(2024, 2, 11)): date(2021, 9, 26)}
"""The day whose law decides an election that repeats an earlier one in part."""


def get_law(laws: Iterable[Law], body: str, day: date) -> Law | None:
    """The law a body was elected under on a day, or nothing where none is on record.

    An election that repeats an earlier one in part is decided under the law of that one.

    Raises
    ------
    ValueError
        If several laws on record were in force that day.
    """
    if (body, day) in LAW_OF_DAY:
        day = LAW_OF_DAY[body, day]
    found = [
        law for law in laws if law.body == body and law.matter == ELECTION and law.is_in_force(day)
    ]
    if len(found) > 1:
        raise ValueError(f"several laws for {body} on {day}: {sorted(law.id for law in found)}")
    return found[0] if found else None


def take_stock(
    archive: Path,
    laws: Iterable[Law],
    names_short: Mapping[str, str],
    slugs: Mapping[tuple[str, date], str],
) -> dict[str, Any]:
    """Every election of the archive with what is on record for it, and every law of an election.

    Parameters
    ----------
    archive : Path
        The folder of the archive.
    laws : Iterable of Law
        The laws of the engine.
    names_short : Mapping of str to str
        The short name of each law the site offers to try, by its id. A law that is on record
        only goes by its title.
    slugs : Mapping of (str, date) to str
        The address of each election the site works out, by body and day.

    Returns
    -------
    dict
        ``elections``, by body and the newest first, and ``laws``.

    Raises
    ------
    ValueError
        If a vote in a chamber is older than every election of its body, or an election the site
        works out, or a term, has no votes in the archive.
    """
    laws = [law for law in laws if law.matter == ELECTION and law.based_on is None]
    names = {law.id: names_short[law.id] if law.id in names_short else law.title for law in laws}
    elections: dict[tuple[str, date], dict[str, Any]] = {}
    for folder, record in read_records(archive, "elections", "election.toml"):
        body, day = record["body"], record["date"]
        law = get_law(laws, body, day)
        slug = slugs.get((body, day))
        elections[body, day] = {
            "body": body,
            "day": day.isoformat(),
            # its page, where the site works out its seats and they equal the published ones
            "slug": slug,
            "law": law and {"id": law.id, "short": names[law.id]},
            "source": {key: record["source"][key] for key in ("publisher", "url")},
            "published": slug is not None or (folder / "official").is_dir(),
            "members": False,
            "divisions": [],
        }
    lost = sorted(str(key) for key in slugs.keys() - elections.keys())
    if lost:
        raise ValueError(f"no votes in the archive for {lost}")

    for _, record in read_records(archive, "terms", "term.toml"):
        key = (record["body"], record["election"])
        if key not in elections:
            raise ValueError(f"the term of {key} has no election in the archive")
        elections[key]["members"] = True

    # a vote in the chamber belongs to the last election before it
    for _, record in read_records(archive, "divisions", "division.toml"):
        body, day = record["body"], record["date"]
        before = [its for its_body, its in elections if its_body == body and its <= day]
        if not before:
            raise ValueError(f"the vote of {body} on {day} is older than every election of it")
        elections[body, max(before)]["divisions"].append(
            {"day": day.isoformat(), "matter": record["matter"], "subject": record["subject"]}
        )

    return {
        "elections": [
            elections[key]
            for key in sorted(elections, key=lambda its: (its[0], -its[1].toordinal()))
        ],
        "laws": [
            {
                "id": law.id,
                "short": names[law.id],
                "body": law.body,
                "from": law.in_force_from and law.in_force_from.isoformat(),
                "until": law.in_force_until and law.in_force_until.isoformat(),
            }
            for law in laws
        ],
    }
