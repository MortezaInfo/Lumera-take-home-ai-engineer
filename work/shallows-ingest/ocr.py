"""Perception only: turn an image/PDF into positioned text lines.

This module never decides which number is the bill total. It returns lines with
their geometry so a label-anchored reader can decide, and so every extracted
value can point back at a place on the page.

Requires `tesseract` on PATH (see apt.txt). Degrades to Refused if unavailable,
because guessing without reading is worse than admitting failure.
"""
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from domain import Refused

ROTATIONS = (270, 90, 180, 0)  # invoice photos are often stored sideways
ANCHORS = ('total due', 'billing period', 'electricity bill', 'measurements')


@dataclass(frozen=True)
class Word:
    left: int
    top: int
    width: int
    height: int
    text: str

    @property
    def cx(self) -> int:
        return self.left + self.width // 2

    @property
    def cy(self) -> int:
        return self.top + self.height // 2


@dataclass(frozen=True)
class Line:
    top: int
    words: tuple[Word, ...]

    @property
    def text(self) -> str:
        return ' '.join(word.text for word in self.words)


def _tesseract(image: Path, extra: list[str]) -> str:
    if not shutil.which('tesseract'):
        raise Refused('tesseract not installed')
    try:
        done = subprocess.run(['tesseract', str(image), 'stdout', '--psm', '6', *extra],
                              check=True, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired as exc:
        raise Refused('OCR timed out') from exc
    except subprocess.CalledProcessError as exc:
        raise Refused(f'OCR failed: {exc.stderr.strip()[:120]}') from exc
    return done.stdout


def _words(tsv: str) -> list[Word]:
    out = []
    for row in tsv.splitlines()[1:]:
        cells = row.split('\t')
        if len(cells) != 12 or not cells[11].strip():
            continue
        try:
            out.append(Word(int(cells[6]), int(cells[7]), int(cells[8]), int(cells[9]), cells[11].strip()))
        except ValueError:
            continue
    return out


def _group(words: list[Word]) -> list[Line]:
    """Cluster words into rows by vertical centre, keeping left-to-right order."""
    lines: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (w.cy, w.left)):
        if lines and abs(lines[-1][-1].cy - word.cy) <= max(8, word.height // 2):
            lines[-1].append(word)
        else:
            lines.append([word])
    return [Line(min(w.top for w in line), tuple(sorted(line, key=lambda w: w.left))) for line in lines]


def _render(pdf: Path, folder: Path) -> list[Path]:
    if not shutil.which('pdftoppm'):
        raise Refused('pdftoppm not installed for scanned PDF')
    done = subprocess.run(['pdftoppm', '-r', '200', '-png', str(pdf), str(folder / 'page')],
                          capture_output=True, text=True, timeout=180)
    pages = sorted(folder.glob('page*.png'))
    if done.returncode or not pages:
        raise Refused('PDF rasterization failed')
    return pages


def _score(pages: list[Path]) -> int:
    hits = 0
    for page in pages:
        text = _tesseract(page, []).lower()
        hits += sum(anchor in text for anchor in ANCHORS)
    return hits


def _orient(pages: list[Path], folder: Path) -> list[Path]:
    """Pick the rotation with the most recognisable document labels.

    A single sideways photo and a scanned PDF both pass through here. Ties keep
    the untransformed page, so the choice is deterministic.
    """
    if _score(pages) >= 2:
        return pages
    if not shutil.which('magick'):
        raise Refused('rotation check needs magick for a sideways scan')
    best, best_score = pages, _score(pages)
    for degrees in ROTATIONS:
        turned = []
        for index, page in enumerate(pages):
            target = folder / f'rot{degrees}-{index}.png'
            subprocess.run(['magick', str(page), '-background', 'white', '-rotate', str(degrees),
                            '-alpha', 'remove', '-alpha', 'off', str(target)],
                           check=True, capture_output=True, timeout=120)
            turned.append(target)
        score = _score(turned)
        if score > best_score:
            best, best_score = turned, score
    return best


def read(path: Path) -> list[list[Line]]:
    """One list of positioned lines per page."""
    with tempfile.TemporaryDirectory() as raw:
        folder = Path(raw)
        pages = _render(path, folder) if path.suffix.lower() == '.pdf' else [path]
        return [_group(_words(_tesseract(page, ['tsv']))) for page in _orient(pages, folder)]
