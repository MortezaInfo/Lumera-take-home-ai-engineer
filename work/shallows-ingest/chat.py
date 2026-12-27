"""Shift-leads chat export reader.

A chat message is evidence of what one person said at one time, not a verified
plant fact. Every message therefore keeps its speaker, its timestamp and the
status `reported`; nothing is promoted to `documented` just because it was
typed. Two people can disagree (changeover time, glass cover target) and both
statements survive, because the store is append-only.
"""
import re
from datetime import datetime
from pathlib import Path

from domain import Fact, Refused

MESSAGE = re.compile(r'^(\d{2})/(\d{2})/(\d{4}), (\d{2}):(\d{2}) - ([^:]+?)(?: left| added)?$')
SPEAK = re.compile(r'^(\d{2})/(\d{2})/(\d{4}), (\d{2}):(\d{2}) - ([^:]+): (.*)$')
SYSTEM = re.compile(r'^(\d{2})/(\d{2})/(\d{4}), (\d{2}):(\d{2}) - (.+? (?:left|added .+))$')


def iso(day: str, month: str, year: str) -> str:
    try:
        return datetime(int(year), int(month), int(day)).date().isoformat()
    except ValueError as exc:
        raise Refused('invalid chat date') from exc


def extract(path: Path) -> list[Fact]:
    facts = []
    seen = 0
    for number, raw in enumerate(path.read_text(encoding='utf-8-sig').splitlines(), 1):
        line = raw.strip()
        if not line or line.lower().startswith('chat export'):
            continue
        spoken = SPEAK.match(line)
        event = SYSTEM.match(line)
        if spoken:
            day, month, year, hour, minute, speaker, text = spoken.groups()
            date = iso(day, month, year)
            if int(hour) > 23 or int(minute) > 59:
                raise Refused(f'line {number}: invalid chat time')
            seen += 1
            facts.append(Fact(
                fact=f'chat.message.{date}.{hour}{minute}',
                value=text, unit='text', period_start=date, period_end=date,
                status='reported', source_file=path.name,
                source_place=f'line {number}: message at {date} {hour}:{minute}',
                stated_by=speaker.strip(), stated_on=date))
        elif event:
            stamp, text = event.groups()[:5], event.group(6)
            date = iso(*stamp[:3])
            if int(stamp[3]) > 23 or int(stamp[4]) > 59:
                raise Refused(f'line {number}: invalid chat time')
            facts.append(Fact(
                fact=f'chat.event.{date}.{stamp[3]}{stamp[4]}',
                value=text, unit='text', period_start=date, period_end=date,
                status='reported', source_file=path.name,
                source_place=f'line {number}: system event at {date} {stamp[3]}:{stamp[4]}',
                stated_by='', stated_on=date))
        elif MESSAGE.match(line):
            continue
        else:
            raise Refused(f'line {number}: unrecognised chat format; refusing to drop it silently')
    if not seen:
        raise Refused('no chat messages recognised')
    return facts
