# `tqdm/tqdm` Manual Audit

- Repo: `tqdm/tqdm`
- Commit: `75bdb6c379bcfc6c592b6342dc791a092b5d6ae0`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/tqdm.json`

## Scope

This audit covers a conservative mixed-symbol slice of `tqdm/tqdm` at the pinned commit. Every scored label in this case was selected from direct inspection of the frozen tree and kept only when the evidence met the labeling rubric.

This case is intentionally one of the public `test` repos in the standalone dataset:

1. one validated dead helper is scored
2. several alive symbols are scored from direct tests and runtime checks
3. one deprecated public classmethod is excluded as `uncertain_external` instead of being guessed dead

## Key decisions

### Scored dead labels

- `tqdm/contrib/__init__.py::builtin_iterable`

Reasoning standard:

1. repo-wide search over `tqdm/`, `tests/`, `examples/`, and `README.rst` found only the definition
2. the containing module does not export `builtin_iterable` in `__all__`
3. deleting it from a disposable copy preserved the selected pytest slice and the focused runtime smoke script

### Scored alive labels

- `tqdm/contrib/__init__.py::DummyTqdmFile`
- `tqdm/contrib/logging.py::logging_redirect_tqdm`
- `tqdm/contrib/logging.py::tqdm_logging_redirect`
- `tqdm/asyncio.py::tqdm_asyncio.gather`
- `tqdm/std.py::tqdm.set_postfix_str`
- `tqdm/std.py::tqdm.wrapattr`

Reasoning standard:

1. direct test usage or internal call-site evidence exists on the pinned commit
2. a focused runtime smoke script exercised the public behavior where feasible

### Excluded as `uncertain_external`

- `tqdm/std.py::tqdm.create_th_lock`

This classmethod has no in-repo usage on the pinned commit, but the public top-level package exports the `tqdm` class, so the method remains externally reachable. It was therefore excluded from scoring instead of being guessed dead.

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/tqdm/tqdm.git /tmp/deadcode-benchmark-tqdm
git -C /tmp/deadcode-benchmark-tqdm rev-parse HEAD
```

Repo-wide search examples:

```bash
rg -n "\\bbuiltin_iterable\\b" \
  /tmp/deadcode-benchmark-tqdm/tqdm \
  /tmp/deadcode-benchmark-tqdm/tests \
  /tmp/deadcode-benchmark-tqdm/examples \
  /tmp/deadcode-benchmark-tqdm/README.rst

rg -n "\\bcreate_th_lock\\b" \
  /tmp/deadcode-benchmark-tqdm/tqdm \
  /tmp/deadcode-benchmark-tqdm/tests \
  /tmp/deadcode-benchmark-tqdm/examples \
  /tmp/deadcode-benchmark-tqdm/README.rst

rg -n "DummyTqdmFile|logging_redirect_tqdm|tqdm_logging_redirect|set_postfix_str|wrapattr|gather" \
  /tmp/deadcode-benchmark-tqdm/tests \
  /tmp/deadcode-benchmark-tqdm/tqdm
```

Selected sync pytest slice on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-tqdm python -m pytest -o addopts='' \
  /tmp/deadcode-benchmark-tqdm/tests/tests_contrib_logging.py::TestRedirectLoggingToTqdm::test_should_add_and_remove_tqdm_handler \
  /tmp/deadcode-benchmark-tqdm/tests/tests_contrib_logging.py::TestTqdmWithLoggingRedirect::test_should_add_and_remove_handler_from_root_logger_by_default \
  /tmp/deadcode-benchmark-tqdm/tests/tests_tqdm.py::test_postfix \
  /tmp/deadcode-benchmark-tqdm/tests/tests_tqdm.py::test_file_redirection \
  /tmp/deadcode-benchmark-tqdm/tests/tests_tqdm.py::test_wrapattr -q
```

Observed result:

```text
5 passed, 2 warnings in 0.98s
```

Focused runtime smoke on the original pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-tqdm python - <<'PY'
import asyncio
import logging
import sys
from io import StringIO

from tqdm import tqdm
from tqdm.asyncio import tqdm_asyncio
from tqdm.contrib import DummyTqdmFile
from tqdm.contrib.logging import logging_redirect_tqdm, tqdm_logging_redirect

async def main():
    buf = StringIO()
    writer = StringIO()
    logger = logging.Logger('audit')
    logger.setLevel(logging.INFO)
    logger.handlers = [logging.StreamHandler(sys.stderr)]

    dummy = DummyTqdmFile(buf)
    dummy.write('alpha\n')
    del dummy
    assert 'alpha' in buf.getvalue()

    with tqdm(total=1, file=buf, miniters=0, mininterval=0) as bar:
        bar.set_postfix_str('audit', refresh=False)
        bar.update(1)
    assert 'audit' in buf.getvalue()

    with tqdm.wrapattr(writer, 'write', total=3, file=buf, bytes=False,
                       miniters=0, mininterval=0) as wrapped:
        wrapped.write('abc')
    assert writer.getvalue() == 'abc'

    with logging_redirect_tqdm(loggers=[logger]):
        assert len(logger.handlers) == 1
        logger.info('redirected')

    with tqdm_logging_redirect(total=1, loggers=[logger], file=buf,
                               miniters=0, mininterval=0) as pbar:
        pbar.update(1)

    async def double(i):
        return i * 2

    result = await tqdm_asyncio.gather(
        *[double(i) for i in range(5)],
        file=buf,
        miniters=0,
        mininterval=0,
    )
    assert result == [0, 2, 4, 6, 8]

asyncio.run(main())
print('runtime-smoke-ok')
PY
```

Observed result:

```text
redirected
runtime-smoke-ok
```

Deletion validation on a disposable pruned copy:

```bash
git clone /tmp/deadcode-benchmark-tqdm /tmp/deadcode-benchmark-tqdm-pruned-audit
```

`builtin_iterable` was then removed from `tqdm/contrib/__init__.py`, and the same sync pytest slice plus the same runtime smoke script were rerun against the pruned tree.

Observed results on the pruned tree:

```text
5 passed, 2 warnings in 0.22s
redirected
runtime-smoke-ok
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The full `tqdm` pytest suite was not used as the sole validation source because the pinned repo config expects asyncio-related pytest options that are not available in this sandbox.
- I worked around that by overriding `addopts` for the selected sync slice and by running a direct asyncio runtime smoke for `tqdm_asyncio.gather`.
