# `pallets/flask` Manual Audit

- Repo: `pallets/flask`
- Commit: `2ac89889f4cc330eabd50f295dcef02828522c69`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/flask.json`

## Scope

This audit covers a conservative mixed-symbol slice of `pallets/flask` at the pinned commit. Every scored label was checked directly against the frozen tree before inclusion, with framework-driven entrypoints called out explicitly rather than treated as ordinary static usage.

Conservative outcome:

1. one internal CLI helper is scored `dead`
2. two obviously exercised application methods are scored `alive`
3. three framework-driven entrypoints are scored `alive_dynamic` rather than being flattened into ordinary `alive`

Public or typing-oriented candidate labels that were not strong dead-code candidates on the pinned commit were dropped from the scored set.

## Key decisions

### Scored dead label

- `src/flask/cli.py::_path_is_ancestor`

Reasoning standard:

1. repo-wide search over `src/` and `tests/` found only the definition
2. the symbol is internal and unexported
3. deleting it from a disposable copy preserved the selected pytest slice and the focused runtime smoke script

### Scored alive labels

- `src/flask/app.py::Flask.make_shell_context`
- `src/flask/app.py::Flask.open_instance_resource`

Reasoning standard:

1. `make_shell_context` has a direct internal call site in `flask.cli`
2. both methods were exercised in a focused runtime smoke on the pinned commit

### Scored alive_dynamic labels

- `src/flask/sansio/app.py::App.shell_context_processor`
- `tests/conftest.py::_reset_os_environ`
- `tests/conftest.py::leak_detector`

Reasoning standard:

1. `shell_context_processor` is a decorator-style registration entrypoint, so it is labeled `alive_dynamic`
2. the pytest fixtures are `autouse=True` framework hooks, so they are also labeled `alive_dynamic`
3. all three were tied to concrete execution in the selected pytest slice or the focused runtime smoke

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/pallets/flask.git /tmp/deadcode-benchmark-flask
git -C /tmp/deadcode-benchmark-flask rev-parse HEAD
```

Repo-wide search for the dead candidate:

```bash
rg -n "\\b_path_is_ancestor\\b" \
  /tmp/deadcode-benchmark-flask/src \
  /tmp/deadcode-benchmark-flask/tests
```

Selected pytest slice on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-flask python -m pytest -o addopts='' \
  /tmp/deadcode-benchmark-flask/tests/test_instance_config.py::test_explicit_instance_paths \
  /tmp/deadcode-benchmark-flask/tests/test_instance_config.py::test_uninstalled_module_paths -q
```

Observed result:

```text
2 passed in 0.03s
```

Focused runtime smoke on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-flask python - <<'PY'
import tempfile

from flask import Flask

tmpdir = tempfile.mkdtemp(prefix="flask-audit-")
app = Flask("audit_app", instance_path=tmpdir)

@app.shell_context_processor
def inject_answer():
    return {"answer": 42}

ctx = app.make_shell_context()
assert ctx["answer"] == 42

with app.open_instance_resource("value.txt", mode="w") as handle:
    handle.write("ok")

with app.open_instance_resource("value.txt", mode="r") as handle:
    assert handle.read() == "ok"

print("runtime-smoke-ok")
PY
```

Observed result:

```text
runtime-smoke-ok
```

Deletion validation on a disposable pruned copy:

```bash
git clone /tmp/deadcode-benchmark-flask /tmp/deadcode-benchmark-flask-pruned-audit
```

`_path_is_ancestor` was then removed from `src/flask/cli.py`, and the same pytest slice plus the same runtime smoke script were rerun against the pruned tree.

Observed results on the pruned tree:

```text
2 passed in 0.02s
runtime-smoke-ok
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The selected pytest slice is intentionally focused; it is used as corroborating smoke coverage rather than a claim that the full upstream suite was rerun.
