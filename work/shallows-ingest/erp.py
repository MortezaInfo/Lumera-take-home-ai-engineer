"""One observation per distinct ERP record; never silently resolve revisions."""
import csv
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

from domain import Fact, Refused

COLUMNS = {
    'Prod. order': 'order', 'Material': 'material', 'Line': 'line', 'Posting date': 'date',
    'Qty': 'qty', 'UoM': 'unit', 'Plant batch': 'batch', 'Entered by': 'entered_by',
}
REQUIRED = set(COLUMNS)
QUANTITY = re.compile(r'[0-9]+(?:[.,][0-9]{1,2})?')
DATE_FORMATS = ((re.compile(r'\d{4}-\d{2}-\d{2}'), '%Y-%m-%d'), (re.compile(r'\d{2}/\d{2}/\d{4}'), '%d/%m/%Y'))


def posting_date(raw: str) -> str:
    """ISO date for an unambiguous export format.

    Reject rather than swap day/month when only one reading is possible: a wrong
    qty on the wrong day is a silently wrong weekly total.
    """
    for pattern, fmt in DATE_FORMATS:
        if pattern.fullmatch(raw):
            try:
                return datetime.strptime(raw, fmt).date().isoformat()
            except ValueError:
                break
    raise Refused('invalid posting date')


def extract(path: Path) -> list[Fact]:
    records = defaultdict(dict)
    with path.open(encoding='utf-8-sig', newline='') as stream:
        for delimiter in (';', ',', '\t'):
            stream.seek(0)
            reader = csv.reader(stream, delimiter=delimiter, strict=True)
            header = next(reader, [])
            if REQUIRED.issubset(header) and len(header) == len(set(header)):
                break
        else:
            raise Refused('unsupported or duplicate ERP header')
        for row in reader:
            line = reader.line_num
            if len(row) != len(header):
                raise Refused(f'line {line}: column count mismatch')
            r = dict(zip(header, row))
            if not all(r[k].strip() for k in REQUIRED) or r['UoM'] != 'L':
                raise Refused(f'line {line}: missing field or unsupported unit')
            if not QUANTITY.fullmatch(r['Qty']):
                raise Refused(f'line {line}: unsupported quantity notation')
            try:
                day = posting_date(r['Posting date'])
            except Refused as exc:
                raise Refused(f'line {line}: {exc}') from exc
            variants = records[r['Prod. order'], r['Plant batch']]
            signature = tuple(row)
            if signature not in variants:
                key = '.'.join(quote(r[k], safe='').replace('.', '%2E') for k in ('Line', 'Material', 'Prod. order', 'Plant batch'))
                variants[signature] = (dict(fact='packed.' + key, value=str(Decimal(r['Qty'].replace(',', '.'))), unit='L', period_start=day, period_end=day, source_file=path.name, stated_by=r['Entered by']), [])
            variants[signature][1].append(str(line))
    if not records:
        raise Refused('no packing rows')
    return [Fact(**attrs, source_place='CSV lines ' + ', '.join(lines),
                 status='documented' if len(variants) == 1 else 'conflicting')
            for variants in records.values() for attrs, lines in variants.values()]
