# `Textualize/rich` Manual Audit

- Repo: `Textualize/rich`
- Commit: `fc41075a3206d2a5fd846c6f41c4d2becab814fa`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/rich.json`

## Scope

This audit covers a conservative mixed-symbol slice of `Textualize/rich` at the pinned commit. Each scored label was checked directly against the frozen tree, and anything that had gone stale or turned out to be live on this commit was dropped.

Conservative outcome:

1. stale earlier candidates such as `_svg_hash` and `MARKDOWN` were dropped because they are live on the pinned commit
2. one internal SVG-format constant is scored `dead`
3. five obviously exercised API symbols are scored `alive`

## Key decisions

### Scored dead label

- `rich/_export_format.py::_SVG_FONT_FAMILY`

Reasoning standard:

1. repo-wide search over `rich/` and `tests/` found only the definition
2. deleting it from a disposable copy preserved the selected pytest slice and the focused runtime smoke script
3. earlier candidates were rejected rather than kept on inertia

### Scored alive labels

- `rich/console.py::Console`
- `rich/console.py::Console.export_svg`
- `rich/console.py::Console.save_svg`
- `rich/logging.py::RichHandler.emit`
- `rich/prompt.py::Prompt`

Reasoning standard:

1. each symbol has direct test usage on the pinned commit
2. the same API surface was exercised again in a focused runtime smoke

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/Textualize/rich.git /tmp/deadcode-benchmark-rich
git -C /tmp/deadcode-benchmark-rich rev-parse HEAD
```

Repo-wide search for the dead candidate:

```bash
rg -n "\\b_SVG_FONT_FAMILY\\b" \
  /tmp/deadcode-benchmark-rich/rich \
  /tmp/deadcode-benchmark-rich/tests
```

Selected pytest slice on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-rich python -m pytest \
  /tmp/deadcode-benchmark-rich/tests/test_console.py::test_export_svg \
  /tmp/deadcode-benchmark-rich/tests/test_console.py::test_save_svg \
  /tmp/deadcode-benchmark-rich/tests/test_logging.py::test_markup_and_highlight \
  /tmp/deadcode-benchmark-rich/tests/test_prompt.py::test_prompt_str -q
```

Observed result:

```text
4 passed in 0.19s
```

Focused runtime smoke on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-rich python - <<'PY'
import io
import logging
import tempfile

from rich.console import Console
from rich.logging import RichHandler
from rich.prompt import Prompt

console = Console(record=True, width=80)
console.print("hello")
svg = console.export_svg()
assert "<svg" in svg

with tempfile.TemporaryDirectory() as path:
    export_path = f"{path}/example.svg"
    console = Console(record=True, width=80)
    console.print("hello")
    console.save_svg(export_path)
    with open(export_path, "rt", encoding="utf-8") as svg_file:
        assert "<svg" in svg_file.read()

prompt_console = Console(file=io.StringIO())
name = Prompt.ask(
    "what is your name",
    console=prompt_console,
    choices=["foo", "bar"],
    default="baz",
    stream=io.StringIO("foo\n"),
)
assert name == "foo"

log_stream = io.StringIO()
log_console = Console(
    file=log_stream,
    force_terminal=True,
    width=100,
    color_system="truecolor",
    _environ={},
)
handler = RichHandler(console=log_console)
logger = logging.getLogger("rich-audit")
logger.handlers = [handler]
logger.setLevel(logging.ERROR)
logger.propagate = False
logger.error("boom")
assert "boom" in log_stream.getvalue()

print("runtime-smoke-ok")
PY
```

Observed result:

```text
runtime-smoke-ok
```

Deletion validation on a disposable pruned copy:

```bash
git clone /tmp/deadcode-benchmark-rich /tmp/deadcode-benchmark-rich-pruned-audit
```

`_SVG_FONT_FAMILY` was then removed from `rich/_export_format.py`, and the same pytest slice plus the same runtime smoke script were rerun against the pruned tree.

Observed results on the pruned tree:

```text
4 passed in 0.20s
runtime-smoke-ok
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The dead set is intentionally small because stale earlier candidates were rejected unless they still had clean current-commit evidence.
