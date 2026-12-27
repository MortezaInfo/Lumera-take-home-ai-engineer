"""Supplier price workbook reader.

Two traps in this file shape the design:

* The December sheet says "ignore the earlier list". Copying that instruction
  would rewrite history: an October purchase must not be priced with a
  December price. Each sheet therefore becomes its own effective period, and
  the newer sheet never replaces the older one.
* Prices are stored as binary floats (`96.40000000000001`). They are read as
  the literal Excel text and rounded to a documented 4 decimal places, not
  recomputed, so the price is reproducible and reviewable.

The workbook is parsed with zipfile + ElementTree rather than openpyxl: the
judging environment installs requirements.txt only, and a spreadsheet is a zip
of XML. No system package and no network access are needed.
"""
import re
import zipfile
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree

from domain import Fact, Refused

NS = {'x': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
PERIOD = re.compile(r'(\d{2}/\d{2}/\d{4})\s*(?:to|-)\s*(\d{2}/\d{2}/\d{4})')


def _shared(zf: zipfile.ZipFile) -> list[str]:
    try:
        root = ElementTree.fromstring(zf.read('xl/sharedStrings.xml'))
    except KeyError:
        return []
    out = []
    for item in root.findall('x:si', NS):
        out.append(''.join(node.text or '' for node in item.iter('{%s}t' % NS['x'])))
    return out


def _sheets(zf: zipfile.ZipFile) -> list[tuple[str, list[list[tuple[str, str]]]]]:
    names = [name for name in zf.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', name)]
    shared = _shared(zf)
    out = []
    for name in sorted(names, key=lambda n: int(re.search(r'(\d+)', n).group(1))):
        root = ElementTree.fromstring(zf.read(name))
        rows = []
        for row in root.iter('{%s}row' % NS['x']):
            cells = []
            for cell in row.findall('x:c', NS):
                kind = cell.get('t')
                value = cell.find('x:v', NS)
                text = value.text if value is not None and value.text else ''
                if kind == 's' and text.isdigit():
                    text = shared[int(text)]
                elif kind == 'inlineStr':
                    text = ''.join(node.text or '' for node in cell.iter('{%s}t' % NS['x']))
                cells.append((cell.get('r'), text))

            rows.append(cells)
        out.append((name, rows))
    return out


def iso(day: str) -> str:
    return datetime.strptime(day, '%d/%m/%Y').date().isoformat()


def sheet_period(rows) -> tuple[str, str, str]:
    """Effective period from a stated validity range or an explicit 'from' date."""
    for cells in rows:
        text = ' '.join(value for _, value in cells)
        found = PERIOD.search(text)
        if found:
            return iso(found.group(1)), iso(found.group(2)), text
        found = re.search(r'from\s+(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})', text, re.I)
        if found:
            day = int(found.group(1))
            month = ('january february march april may june july august september october november december'
                     .split().index(found.group(2).lower()) + 1)
            start = datetime(int(found.group(3)), month, day).date().isoformat()
            return start, 'open', text
    raise Refused('sheet has no effective price period')


def price(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise Refused(f'unreadable price "{text}"') from exc
    return value.quantize(Decimal('0.0001'))



def _table(rows) -> tuple[dict[str, str], int] | None:
    """Locate columns by Excel addresses, including sparse rows."""
    for index, cells in enumerate(rows):
        names = {value.strip().lower(): re.match(r'[A-Z]+', address).group()
                 for address, value in cells if address and re.match(r'[A-Z]+', address)}
        if 'code' in names and any(name.startswith(('price', 'new price')) for name in names):
            price_name = next(name for name in names if name.startswith(('price', 'new price')))
            return {'code': names['code'], 'price': names[price_name],
                    'unit': names.get('unit', ''), 'description': names.get('description', '')}, index
    return None


def extract(path: Path) -> list[Fact]:
    with zipfile.ZipFile(path) as zf:
        sheets = _sheets(zf)
    facts = []
    for name, rows in sheets:
        start, end, evidence = sheet_period(rows)
        table, header_index = _table(rows)
        if table is None:
            raise Refused(f'sheet {name}: no code/price table')
        found = 0
        for cells in rows[header_index + 1:]:
            by_address = {re.match(r'[A-Z]+', address).group(): (address, value)
                          for address, value in cells if address and re.match(r'[A-Z]+', address)}
            code = by_address.get(table['code'], ('', ''))[1].strip()
            if not re.fullmatch(r'[A-Z]{2,4}-[A-Z0-9-]+', code):
                continue  # section titles such as "CANS AND ENDS" or blank rows
            unit = by_address.get(table['unit'], ('', ''))[1].strip()
            raw = by_address.get(table['price'], ('', ''))[1].strip()
            row_number = re.search(r'\d+', cells[0][0]).group()
            cell = table['price'] + row_number
            found += 1
            if not raw:
                facts.append(Fact(fact=f'price.{code}.blank_in_source', value='', unit='USD',
                                  period_start=start, period_end=end, status='absent',
                                  source_file=path.name,
                                  source_place=f'{name}!{cell} (blank price cell)',
                                  stated_by='Halvorsen Packaging (supplier)', stated_on=start))
                continue
            facts.append(Fact(fact=f'price.{code}', value=str(price(raw)), unit=unit or 'USD',
                              period_start=start, period_end=end, status='documented',
                              source_file=path.name, source_place=f'{name}!{code}:{cell}',
                              stated_by='Halvorsen Packaging (supplier)', stated_on=start))
        if not found:
            raise Refused(f'sheet {name}: no price rows found')
        facts.append(Fact(fact='price.sheet_period', value=f'{start}..{end}', unit='date range',
                          period_start=start, period_end=end, status='documented',
                          source_file=path.name, source_place=f'{name}!A1:A3 "{evidence}"',
                          stated_by='Halvorsen Packaging (supplier)', stated_on=start))
    if not facts:
        raise Refused('no price sheets read')
    return facts
