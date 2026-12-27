"""Replay supplied deliveries by arrival week, with chat at message time."""
import csv
import datetime as dt
import io
import sys
import time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from ingest import process
from domain import COLUMNS

DATA = Path(__file__).resolve().parents[2] / 'data'
ARRIVAL = {
    'IMG_4471.jpg': '2026-11-05',
    'Halvorsen_price_list_2026.xlsx': '2026-11-13',
    'IMG_4502.jpg': '2026-12-03',
    'ERP_export_packing_Nov2026.csv': '2026-11-30',
    'scan_20261130_0912.pdf': '2026-11-30',
}
CHAT = 'shift-leads-group-chat.txt'


def week_of(day: str) -> tuple[int, int]:
    date = dt.date.fromisoformat(day)
    iso = date.isocalendar()
    return iso.year, iso.week


def serialized_size(facts) -> int:
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=COLUMNS)
    writer.writerows(asdict(fact) for fact in facts)
    return len(stream.getvalue().encode('utf-8'))


def main(out: Path) -> None:
    by_week = defaultdict(list)
    elapsed = defaultdict(float)
    files = defaultdict(set)
    for path in sorted(DATA.iterdir()):
        started = time.perf_counter()
        result = process(path)
        seconds = time.perf_counter() - started
        facts = [fact for fact in result if fact.fact != 'file']
        if result[-1].status == 'refused':
            raise RuntimeError(f'{path.name}: {result[-1].source_place}')
        if path.name == CHAT:
            for fact in facts:
                by_week[week_of(fact.stated_on)].append(fact)
            first_week = min(week_of(f.stated_on) for f in facts)
            elapsed[first_week] += seconds
            files[first_week].add(path.name)
        else:
            week = week_of(ARRIVAL[path.name])
            by_week[week].extend(facts)
            elapsed[week] += seconds
            files[week].add(path.name)
    first, last = min(by_week), max(by_week)
    rows = []
    retained = []
    for week in range(first[1], last[1] + 1):
        key = (first[0], week)
        added = by_week[key]
        retained.extend(added)
        rows.append({
            'week': f'{key[0]}-W{week:02d}',
            'files_arrived': '; '.join(sorted(files[key])),
            'facts_added': len(added),
            'facts_in_memory': len(retained),
            'memory_bytes_added': serialized_size(added),
            'memory_bytes_total': serialized_size(retained),
            'seconds_measured': f'{elapsed[key]:.3f}',
        })
    with out.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(retained)} facts, {sum(elapsed.values()):.2f}s, {len(rows)} weeks')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
