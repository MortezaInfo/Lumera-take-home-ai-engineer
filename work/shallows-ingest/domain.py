"""Shared vocabulary. A Fact is an observation with a location, never a decision."""
from dataclasses import asdict, dataclass, fields
from pathlib import Path

class Refused(ValueError):
    """The input cannot be interpreted under the adapter's contract."""


@dataclass(frozen=True, kw_only=True)
class Fact:
    fact: str
    value: str
    unit: str
    period_start: str = ''
    period_end: str = ''
    status: str
    source_file: str
    source_place: str
    stated_by: str = ''
    stated_on: str = ''


COLUMNS = [f.name for f in fields(Fact)]


def summary(path: Path, count: int, reason: str = '') -> Fact:
    """Exactly one file-level row per input: read or refused, with a reason."""
    return Fact(fact='file', value=str(count), unit='facts',
                status='refused' if reason else 'read',
                source_file=path.name, source_place=reason)


def rows(facts: list[Fact]) -> list[dict]:
    return [asdict(fact) for fact in facts]
