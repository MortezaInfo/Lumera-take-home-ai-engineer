"""Electricity bill reader: label-anchored candidates proven by arithmetic.

No amount is trusted because it is "the first number after Total due". The
reader collects money amounts with their positions and accepts exactly one
total for which a unique subset of the other amounts in the same numeric column
adds up exactly. Uniqueness is the guard: if two different totals could be
proved, the file is refused rather than guessed.

Then an independent check runs on the metered lines: printed quantity x rate.
A failure is reported as needs_review so the disagreement is visible.
"""
import itertools
import re
from datetime import datetime
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

import ocr
from domain import Fact, Refused

MONEY = re.compile(r'\$\s?([0-9][0-9,]*\.[0-9]{2})')
DATE = re.compile(r'(\d{2}/\d{2}/\d{4})')
DATE_TEXT = r'(\d{2}/\d{2}/\d{4})'
LABELS = ('day energy', 'night energy', 'standing charge', 'demand charge')


def money(text: str) -> Decimal:
    return Decimal(text.replace(',', ''))


def iso(day: str) -> str:
    try:
        return datetime.strptime(day, '%d/%m/%Y').date().isoformat()
    except ValueError as exc:
        raise Refused('invalid bill date') from exc


def amounts(pages: list[list[ocr.Line]]) -> list[tuple[int, ocr.Word, Decimal, str]]:
    """Money amounts that are values, not rates.

    A rate such as `$0.138/kWh` is skipped because the word carries a slash.
    Zero amounts are dropped: `$0.00` previous balance adds nothing to a proof
    but would create a second valid subset and destroy uniqueness.
    """
    found = []
    for page, page_lines in enumerate(pages, 1):
        for line in page_lines:
            for word in line.words:
                if '/' in word.text:
                    continue
                match = MONEY.search(word.text)
                if not match:
                    continue
                value = money(match.group(1))
                if value > 0:
                    found.append((page, word, value, line.text))
    return found


def clusters(items, tolerance: int = 25):
    """Amounts sharing a right edge form one printed numeric column."""
    groups: list[list] = []
    for item in sorted(items, key=lambda i: i[1].left + i[1].width):
        right = item[1].left + item[1].width
        if groups and abs((groups[-1][-1][1].left + groups[-1][-1][1].width) - right) <= tolerance:
            groups[-1].append(item)
        else:
            groups.append([item])
    return sorted(groups, key=len, reverse=True)


def exact_subsets(values, target):
    out = []
    for size in range(3, min(6, len(values)) + 1):
        for index in itertools.combinations(range(len(values)), size):
            if sum((values[i] for i in index), Decimal(0)) == target:
                out.append(list(index))
    return out


def reconcile(items) -> tuple[Decimal, list, str]:
    """The unique (total, proven charge rows, evidence) of the bill."""
    proofs = []
    for group in clusters(items):
        if len(group) < 4:
            continue
        for index, (page, word, value, line) in enumerate(group):
            others = group[:index] + group[index + 1:]
            hits = exact_subsets([row[2] for row in others], value)
            if len(hits) == 1:
                proofs.append((value, [others[i] for i in hits[0]], f'page {page}: "{line}"'))
            elif len(hits) > 1:
                raise Refused(f'amount {value} is proved by {len(hits)} different subsets; ambiguous')
    if len(proofs) != 1:
        raise Refused(f'{len(proofs)} different totals could be proved; refusing to guess')
    return proofs[0]


def field(lines, label: str, pattern) -> str | None:
    """First match on a line mentioning the label; compiled or text pattern."""
    regex = pattern if isinstance(pattern, re.Pattern) else re.compile(pattern, re.I)
    for line in lines:
        text = line if isinstance(line, str) else line.text
        if label in text.lower():
            found = regex.search(text)
            if found:
                return found.group(0)
    return None




def metered(lines: list[str]):
    """Energy quantities, labelled only when the label and rate pairing is unambiguous.

    On `IMG_4502.jpg` OCR merges rows: the day quantity (293,600) lands on the
    line starting "Night energy", and the night quantity (68,900) lands on the
    "Standing charge" line. Trusting the first word would report 293,600 kWh as
    night energy — wrong, and it would still add up.

    So every line carrying kWh, a $/kWh rate and an amount is collected, and a
    day/night label is used only when this file pairs each rate with exactly
    one label. Otherwise the quantity is reported by its printed rate, which
    cannot be mislabelled. Returns (rows, labelled) where rows are
    (quantity, rate, printed, expected) and labelled is False when the file is
    ambiguous.
    """
    rows, pairing = [], defaultdict(set)
    for text in lines:
        kwh = re.search(r'([0-9][0-9,]*)\s*kwh', text, re.I)
        rate = re.search(r'\$([0-9.]+)\s*/\s*kwh', text, re.I)
        amounts = MONEY.findall(text)
        if not (kwh and rate and amounts):
            continue
        quantity, unit_rate = money(kwh.group(1)), Decimal(rate.group(1))
        printed = Decimal(amounts[-1].replace(',', ''))
        expected = (quantity * unit_rate).quantize(Decimal('0.01'))
        rows.append((quantity, unit_rate, printed, expected))
        first = text.split()[0].lower() if text.split() else ''
        if first in ('day', 'night'):
            pairing[str(unit_rate)].add(first)
    labels = {rate: next(iter(names)) for rate, names in pairing.items() if len(names) == 1}
    unambiguous = len(rows) == len(labels) and len(labels) == len(pairing)
    return rows, labels, unambiguous




def extract(path: Path) -> list[Fact]:

    pages = ocr.read(path)
    lines = [line.text for page in pages for line in page]
    text = '\n'.join(lines).lower()
    if 'kestrin energy' not in text or 'electricity bill' not in text:
        raise Refused('no electricity bill anchors found')
    total, charges, where = reconcile(amounts(pages))
    period = field(lines, 'billing period', DATE_TEXT + r'.{1,6}' + DATE_TEXT)
    if not period:
        raise Refused('billing period not found; a total without its period is not a fact')
    first, second = DATE.findall(period)
    start, end = iso(first), iso(second)
    issued = field(lines, 'bill date', DATE)
    number = field(lines, 'bill number', r'\d{2}-\d{3}-\d{4}')
    # Read types sit at the end of meter-reading rows, e.g. "Day ... kWh A".
    read_types = re.findall(r'\bkwh\s+([AER])\b', text, re.I)
    status = 'estimated' if 'E' in (letter.upper() for letter in read_types) else 'documented'
    owner = 'Kestrin Energy (issuer)'
    stated = iso(issued) if issued else ''

    facts = [
        Fact(fact='elec.bill.total_usd', value=str(total), unit='USD', period_start=start,
             period_end=end, status=status, source_file=path.name, source_place=where,
             stated_by=owner, stated_on=stated),
        Fact(fact='elec.bill.period', value=f'{start}..{end}', unit='date range',
             period_start=start, period_end=end, status='documented', source_file=path.name,
             source_place=f'billing period "{period}"', stated_by=owner, stated_on=stated),
    ]
    if issued:
        facts.append(Fact(fact='elec.bill.issued_on', value=iso(issued), unit='date',
                          period_start=iso(issued), period_end=iso(issued), status='documented',
                          source_file=path.name, source_place=f'bill date "{issued}"',
                          stated_by=owner, stated_on=iso(issued)))
    if number:
        facts.append(Fact(fact='elec.bill.number', value=number, unit='text', status='documented',
                          source_file=path.name, source_place=f'bill number "{number}"',
                          stated_by=owner, stated_on=stated))
    if read_types:
        facts.append(Fact(fact='elec.bill.read_type', value=''.join(sorted(set(read_types))),
                          unit='A/E/R', period_start=start, period_end=end, status='documented',
                          source_file=path.name, source_place='meter reading read-type column',
                          stated_by=owner, stated_on=stated))
    proven = sum((row[2] for row in charges), Decimal(0))
    facts.append(Fact(fact='elec.bill.charges_sum_check', value=f'{proven}',
                      unit='USD', period_start=start, period_end=end, status='documented',
                      source_file=path.name,
                      source_place=f'{len(charges)} proven charge lines sum to the total',
                      stated_by='computed from bill', stated_on=stated))
    rows, labels, unambiguous = metered(lines)
    for quantity, rate, printed, expected in rows:
        ok = printed == expected
        rate_text = str(rate)
        label = labels.get(rate_text) if unambiguous else None
        key = f'elec.bill.{label}_energy' if label else f'elec.bill.energy_at_rate.{rate_text}'
        where = (f'{label} energy charge line' if label else
                 f'energy line at ${rate_text}/kWh; day/night label merged by OCR, reported by rate only')
        facts.append(Fact(fact=key, value=str(quantity), unit='kWh', period_start=start,
                          period_end=end, status=status, source_file=path.name,
                          source_place=where, stated_by=owner, stated_on=stated))
        facts.append(Fact(fact=(f'elec.bill.{label}_arithmetic_check' if label
                                else f'elec.bill.arithmetic_check_rate.{rate_text}'),
                          value=f'{quantity} x {rate} = {expected} vs printed {printed}',
                          unit='USD', period_start=start, period_end=end,
                          status='documented' if ok else 'needs_review',
                          source_file=path.name, source_place=where,
                          stated_by='computed from bill', stated_on=stated))
    return facts

