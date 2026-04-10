# `pallets/click` Manual Audit

- Repo: `pallets/click`
- Commit: `04ef3a6f473deb2499721a8d11f92a7d2c0912f2`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/click.json`

## Scope

This audit covers a conservative mixed-symbol slice of `pallets/click` at the pinned commit. I kept only labels that had direct evidence in the frozen tree and dropped anything that looked platform-specific, brittle, or ambiguous.

Conservative outcome:

1. one internal cached-stream helper is scored `dead`
2. five directly exercised or directly referenced symbols are scored `alive`
3. older Windows-oriented or platform-sensitive candidate labels were not carried forward because they were too brittle for a conservative public candidate release

## Key decisions

### Scored dead label

- `src/click/_compat.py::_default_text_stdin`

Reasoning standard:

1. repo-wide search over `src/` and `tests/` found only the definition
2. the symbol is internal and unexported
3. deleting it from a disposable copy preserved the selected pytest slice and the focused runtime smoke script

### Scored alive labels

- `src/click/testing.py::CliRunner`
- `src/click/testing.py::CliRunner.invoke`
- `src/click/testing.py::EchoingStdin`
- `src/click/exceptions.py::ClickException.show`
- `src/click/decorators.py::version_option`

Reasoning standard:

1. each symbol has direct test usage, a direct call site, or a concrete runtime exercise on the pinned commit
2. dynamic claims were avoided here; the scored alive set stays close to obvious, directly exercised behavior

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/pallets/click.git /tmp/deadcode-benchmark-click
git -C /tmp/deadcode-benchmark-click rev-parse HEAD
```

Repo-wide search for the dead candidate:

```bash
rg -n "\\b_default_text_stdin\\b" \
  /tmp/deadcode-benchmark-click/src \
  /tmp/deadcode-benchmark-click/tests
```

Selected pytest slice on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-click python -m pytest \
  /tmp/deadcode-benchmark-click/tests/test_testing.py::test_echo_stdin_stream \
  /tmp/deadcode-benchmark-click/tests/test_testing.py::test_echo_stdin_prompts \
  /tmp/deadcode-benchmark-click/tests/test_testing.py::test_with_color_errors -q
```

Observed result:

```text
3 passed in 0.05s
```

Focused runtime smoke on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-click python - <<'PY'
import click
from click.exceptions import ClickException
from click.testing import CliRunner

@click.command()
@click.version_option("1.2.3")
def versioned():
    click.echo("ok")

@click.command()
def echo_stdin_cmd():
    data = click.get_text_stream("stdin").read()
    click.echo(data.rstrip("\n"))

class CLIError(ClickException):
    def format_message(self) -> str:
        return click.style(self.message, fg="red")

@click.command()
def broken():
    raise CLIError("Red error")

runner = CliRunner(echo_stdin=True)
version_result = runner.invoke(versioned, ["--version"])
assert version_result.exit_code == 0
echo_result = runner.invoke(echo_stdin_cmd, input="hello\n")
assert echo_result.output == "hello\nhello\n"
error_result = CliRunner().invoke(broken, color=True)
assert error_result.output == f"Error: {click.style('Red error', fg='red')}\n"
print("runtime-smoke-ok")
PY
```

Observed result:

```text
runtime-smoke-ok
```

Deletion validation on a disposable pruned copy:

```bash
git clone /tmp/deadcode-benchmark-click /tmp/deadcode-benchmark-click-pruned-audit
```

`_default_text_stdin` was then removed from `src/click/_compat.py`, and the same pytest slice plus the same runtime smoke script were rerun against the pruned tree.

Observed results on the pruned tree:

```text
3 passed in 0.06s
runtime-smoke-ok
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The scored dead set is intentionally small because earlier candidate labels were filtered aggressively rather than imported wholesale.
