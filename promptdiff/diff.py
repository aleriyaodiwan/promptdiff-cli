"""Line-level diffing for prompt revisions.

Prompts are usually edited a line or a bullet at a time, so the
comparison here stays line based: it is readable even when the wording
inside a paragraph changes.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

CONSTRAINT_WORDS = (
    'must not',
    'must',
    'never',
    'always',
    'do not',
    "don't",
    'avoid',
    'only',
    'required',
    'forbidden',
    'ensure',
)

CONSTRAINT_PATTERN = re.compile(
    r'\b(' + '|'.join(re.escape(word) for word in CONSTRAINT_WORDS) + r')\b',
    re.IGNORECASE,
)

KINDS = ('removed', 'added', 'kept')


@dataclass(frozen=True)
class LineChange:
    """One row of the diff between two prompt revisions."""

    kind: str
    old_line: int | None
    new_line: int | None
    text: str


@dataclass
class DiffReport:
    """Diff rows plus the constraint findings for one revision pair."""

    old_path: str
    new_path: str
    changes: list[LineChange] = field(default_factory=list)

    def count(self, kind: str) -> int:
        return sum(1 for change in self.changes if change.kind == kind)

    def removed_constraints(self) -> list[str]:
        return [
            change.text.strip()
            for change in self.changes
            if change.kind == 'removed' and is_constraint(change.text)
        ]

    def stats(self) -> dict[str, int]:
        return {kind: self.count(kind) for kind in KINDS}

    def to_dict(self) -> dict:
        return {
            'old': self.old_path,
            'new': self.new_path,
            'stats': self.stats(),
            'removed_constraints': self.removed_constraints(),
            'changes': [
                {
                    'kind': change.kind,
                    'old_line': change.old_line,
                    'new_line': change.new_line,
                    'text': change.text,
                }
                for change in self.changes
            ],
        }


def normalize(line: str) -> str:
    """Collapse whitespace and fold case so re-indents are not changes."""
    return ' '.join(line.split()).casefold()


def is_constraint(line: str) -> bool:
    """Return True when the line looks like a rule rather than prose."""
    return bool(CONSTRAINT_PATTERN.search(line))


def read_lines(path: Path) -> list[str]:
    return path.read_text(encoding='utf-8').splitlines()


def build_report(old_path, new_path, old_lines, new_lines) -> DiffReport:
    """Compare two lists of lines and return a populated report."""
    report = DiffReport(old_path=str(old_path), new_path=str(new_path))
    matcher = difflib.SequenceMatcher(
        a=[normalize(line) for line in old_lines],
        b=[normalize(line) for line in new_lines],
        autojunk=False,
    )
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'equal':
            for offset in range(i2 - i1):
                report.changes.append(
                    LineChange('kept', i1 + offset + 1, j1 + offset + 1, old_lines[i1 + offset])
                )
            continue
        if tag in {'replace', 'delete'}:
            for offset in range(i2 - i1):
                report.changes.append(
                    LineChange('removed', i1 + offset + 1, None, old_lines[i1 + offset])
                )
        if tag in {'replace', 'insert'}:
            for offset in range(j2 - j1):
                report.changes.append(
                    LineChange('added', None, j1 + offset + 1, new_lines[j1 + offset])
                )
    return report


def render_text(report: DiffReport, show_kept: bool = False) -> str:
    """Render the report as a unified-style text block."""
    markers = {'removed': '-', 'added': '+', 'kept': ' '}
    lines = []
    for change in report.changes:
        if change.kind == 'kept' and not show_kept:
            continue
        number = change.old_line if change.kind == 'removed' else change.new_line
        lines.append(f'{markers[change.kind]} {number:>4} | {change.text}')
    lines.append('')
    removed = report.removed_constraints()
    if removed:
        lines.append('removed constraints:')
        lines.extend(f'  ! {text}' for text in removed)
    else:
        lines.append('removed constraints: none')
    return '\n'.join(lines)


def load_and_compare(old_path: Path, new_path: Path) -> DiffReport:
    """Read both files from disk and diff them."""
    return build_report(old_path, new_path, read_lines(old_path), read_lines(new_path))
