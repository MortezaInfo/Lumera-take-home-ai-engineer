import argparse
import csv
import os
import tempfile
from dataclasses import asdict
from pathlib import Path

import bill
import chat
import erp
import prices
import report
from domain import COLUMNS, Fact, Refused, summary

ADAPTERS = {'csv': erp.extract, 'xlsx': prices.extract, 'txt': chat.extract,
            'jpg': bill.extract, 'jpeg': bill.extract, 'pdf': report.extract}


def process(path: Path) -> list[Fact]:
    """Suffix selects an adapter; the adapter then proves content by anchors."""
    reason = ''
    try:
        if path.is_symlink() or path.stat().st_size > 16 * 1024 * 1024:
            raise Refused('symlink or input larger than 16 MiB')
        adapter = ADAPTERS.get(path.suffix.lower().lstrip('.'))
        if not adapter:
            raise Refused('no installed adapter for this format')
        facts = adapter(path)
    except (Refused, UnicodeError, csv.Error, OSError, KeyError, ValueError) as exc:
        reason = str(exc)
        facts = []
    return [*facts, summary(path, len(facts), reason)]


def run(folder: Path, output: Path) -> None:
    folder = folder.resolve(strict=True)
    if output.resolve().is_relative_to(folder):
        raise ValueError('output must be outside the input folder to protect evidence')
    inputs = sorted(p for p in folder.iterdir() if p.is_file() or p.is_symlink())
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=output.parent, delete=False) as out:
            tmp = Path(out.name)
            writer = csv.DictWriter(out, fieldnames=COLUMNS)
            writer.writeheader()
            for path in inputs:
                writer.writerows(asdict(f) for f in process(path))
        os.replace(tmp, output)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Offline Lumera evidence extraction')
    parser.add_argument('input_folder', type=Path)
    parser.add_argument('output_csv', type=Path)
    args = parser.parse_args()
    try:
        run(args.input_folder, args.output_csv)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'ingest: {exc}\n')