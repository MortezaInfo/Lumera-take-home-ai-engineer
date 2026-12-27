"""Scanned maintenance and energy report reader.

The PDF has no text layer, so everything here comes from local OCR. Two
decisions follow from the file itself:

* Measurements are numeric and anchored by label and date, so they can be
  `documented` (the report states them) with the page as evidence.
* The "one third less cooling energy" claim cites the assistant pilot report
  as its source, not a measurement. It is kept as `reported_secondary`: a
  number quoted from another document must not be presented as this report's
  own finding.
"""
import re
from pathlib import Path

import ocr
from domain import Fact, Refused

DATE = r'(\d{2}/\d{2}/\d{4})'


def iso(day: str) -> str:
    d, m, y = day.split('/')
    return f'{y}-{m}-{d}'


def extract(path: Path) -> list[Fact]:
    pages = ocr.read(path)
    lines = [(number, line.text) for number, page in enumerate(pages, 1) for line in page]
    flat = '\n'.join(text for _, text in lines)
    if 'maintenance and energy report' not in flat.lower():
        raise Refused('no maintenance and energy report anchors found')
    facts = []
    owner = 'Imre Kader (maintenance and energy lead)'
    issued = next((re.search(DATE, t).group(1) for _, t in lines if 'report date' in t.lower()), None)
    stated = iso(issued) if issued else ''
    if issued:
        facts.append(Fact(fact='report.issued_on', value=iso(issued), unit='date',
                          period_start=iso(issued), period_end=iso(issued), status='documented',
                          source_file=path.name, source_place='page 1: report date',
                          stated_by=owner, stated_on=iso(issued)))
    for page, text in lines:
        facts.extend(_measurements(path, page, text, owner, stated))
    if not any(f.fact.startswith(('water.', 'cold.', 'elec.')) for f in facts):
        raise Refused('report read but no anchored measurements found')
    return facts



def _measurements(path: Path, page: int, text: str, owner: str, stated: str) -> list[Fact]:
    """One line at a time, so an unanchored line simply produces nothing."""
    facts: list[Fact] = []

    def add(fact, value, unit, source_place, **extra):
        facts.append(Fact(fact=fact, value=value, unit=unit, status=extra.pop('status', 'documented'),
                          source_file=path.name, source_place=source_place,
                          stated_by=owner, stated_on=extra.pop('stated_on', stated), **extra))

    found = re.search(r'RO permeate flow, normal\s+([0-9.]+)\s*m3/h', text)
    if found:
        add('water.ro.permeate_flow.normal', found.group(1), 'm3/h', f'page {page}: measurements')
    found = re.search(r'RO permeate flow,\s*' + DATE + r'\s+([0-9.]+)\s*m3/h', text)
    if found:
        day = iso(found.group(1))
        add('water.ro.permeate_flow', found.group(2), 'm3/h', f'page {page}: measurements',
            period_start=day, period_end=day)
    found = re.search(r'Glycol supply setpoint\s+(-?[0-9.]+)\s*°C', text)
    if found:
        add('cold.glycol_setpoint', found.group(1), '°C', f'page {page}: measurements')
    found = re.search(r'Cold store,\s*' + DATE + r'[^°]*?([0-9.]+)\s*°C', text)
    if found:
        day = iso(found.group(1))
        add('cold.store.temperature', found.group(2), '°C', f'page {page}: measurements',
            period_start=day, period_end=day)
    found = re.search(r'Electricity, October 2026:\s*([0-9,]+)\s*kWh on the bill', text)
    if found:
        add('elec.bill.october_kwh', found.group(1).replace(',', ''), 'kWh',
            f'page {page}: energy notes', status='reported',
            period_start='2026-10-01', period_end='2026-10-31')
    found = re.search(r'Saving from the cooling job:\s*(.+)$', text)
    if found:
        add('cold.cooling_job.saving_claim', found.group(1).strip(), 'text',
            f'page {page}: energy notes, cited from assistant pilot report',
            status='reported_secondary')
    found = re.search(r'Cooling job of ' + DATE + r':\s*(.+)$', text)
    if found:
        day = iso(found.group(1))
        add('cold.cooling_job.description', found.group(2).strip(), 'text',
            f'page {page}: energy notes', period_start=day, period_end=day)
    found = re.match(r'(WO-\d{4}-\d{2})\s+' + DATE + r'\s+(.+?)\s+Closed\s+' + DATE, text)
    if found:
        add(f'maintenance.{found.group(1)}.status', 'closed', 'text',
            f'page {page}: work order {found.group(1)} "{found.group(3)}"',
            period_start=iso(found.group(2)), period_end=iso(found.group(4)))
    found = re.match(r'(WO-\d{4}-\d{2})\s+' + DATE + r'\s+(.+?)\s+(?:CIP .*|Membranes due .*)\s+Open$', text)
    if found:
        add(f'maintenance.{found.group(1)}.status', 'open', 'text',
            f'page {page}: work order {found.group(1)} "{found.group(3)}"',
            period_start=iso(found.group(2)), period_end=stated)
    return facts
