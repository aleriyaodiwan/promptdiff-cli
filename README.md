# promptdiff-cli

Compare two prompt revisions line by line and see which constraints
disappeared between them.

## Quick start

python -m promptdiff.cli prompts/v1.md prompts/v2.md

```
$ python -m promptdiff.cli prompts/v1.md prompts/v2.md
-   12 | Always answer with a single JSON object.
+   12 | Prefer JSON when the caller asks for it.
+   13 | Keep replies under 120 words.

removed constraints:
  ! Always answer with a single JSON object.
```

Exit code 0 means nothing looked like a dropped constraint; 1 means
`--fail-on-removed` was set and one did, which is handy in a prompt
review check.

## How it works

- Both files are read as UTF-8 and split into lines.
- Lines are normalised before matching: runs of whitespace collapse and
  case is folded, so re-indenting a bullet is not reported as a change.
- `difflib.SequenceMatcher` yields the opcodes, and each one turns into
  `removed`, `added` or `kept` rows.
- A line is treated as a constraint when it contains `must`, `must not`,
  `never`, `always`, `do not`, `don't`, `avoid`, `only`, `required`,
  `forbidden` or `ensure`.
- Removed lines that match that pattern are listed under
  `removed constraints:` at the end of the text report and in the JSON
  payload.

## Options

| Flag | Effect |
| --- | --- |
| `--json` | Print the report as JSON instead of text. |
| `--show-kept` | Include unchanged lines in the text report. |
| `--fail-on-removed` | Exit 1 when a constraint line was removed. |

| Exit code | Meaning |
| --- | --- |
| 0 | No dropped constraint, or the flag was not set. |
| 1 | `--fail-on-removed` was set and a constraint disappeared. |
| 2 | Bad arguments or a missing input file. |

## JSON shape

`--json` writes `old`, `new`, `stats`, `removed_constraints` and a
`changes` array; every change carries `kind`, `old_line`, `new_line` and
`text`.

## Project layout

- `promptdiff/diff.py` — matching, constraint pattern, text renderer.
- `promptdiff/cli.py` — argparse front end and exit codes.
- `tests/test_diff.py` — unit tests for both modules.

## Development

```
git clone https://github.com/aleriyaodiwan/promptdiff-cli
cd promptdiff-cli
python -m unittest discover -s tests -v
```

Stdlib only, Python 3.10 or newer.
