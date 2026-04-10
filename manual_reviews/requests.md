# `psf/requests` Manual Audit

- Repo: `psf/requests`
- Commit: `ef439eb779c1eba7cbdeeeb302b11e1e061b4b7d`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/requests.json`

## Scope

This audit covers a conservative symbol-level slice of `psf/requests` at the pinned commit. Every scored label in this case was checked directly against the frozen tree and kept only when the evidence met the labeling rubric.

Case design:

1. multiple internal helpers are scored `dead` only where repo-wide search and deletion validation both supported that decision
2. clearly exercised API and implementation symbols are scored `alive` or `alive_dynamic`
3. ambiguous externally reachable symbols are excluded as `uncertain_external` rather than guessed dead

## Key decisions

### Scored dead labels

- `tests/compat.py::u`
- `src/requests/cookies.py::_find`
- `src/requests/utils.py::dict_to_sequence`
- `src/requests/utils.py::from_key_val_list`
- `src/requests/utils.py::parse_list_header`
- `src/requests/adapters.py::DEFAULT_POOL_TIMEOUT`

Reasoning standard:

1. repo-wide search found no internal use beyond the definition or docstring self-reference
2. the symbols were deleted from a disposable copy
3. the selected smoke suite and focused runtime smoke script still passed

### Scored alive / alive-dynamic labels

- `src/requests/api.py::request`
- `src/requests/api.py::get`
- `src/requests/sessions.py::Session`
- `src/requests/sessions.py::session`
- `src/requests/models.py::Request`
- `src/requests/cookies.py::RequestsCookieJar`
- `src/requests/utils.py::check_header_validity`
- `src/requests/adapters.py::HTTPAdapter`
- `src/requests/adapters.py::SOCKSProxyManager` -> labeled `alive_dynamic`

Reasoning standard:

1. direct test usage or internal call-site evidence exists on the pinned commit
2. the focused runtime smoke script exercised the code path where practical

### Excluded as `uncertain_external`

- `src/requests/cookies.py::get_dict`
- `src/requests/_internal_utils.py::HEADER_VALIDATORS`

These were not scored as dead because internal evidence was insufficient while external or backwards-compat consumption remained plausible.

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/psf/requests.git /tmp/deadcode-benchmark-requests
git -C /tmp/deadcode-benchmark-requests rev-parse HEAD
```

Repo-wide search examples:

```bash
rg -n "\\bfrom_key_val_list\\b" /tmp/deadcode-benchmark-requests/src /tmp/deadcode-benchmark-requests/tests /tmp/deadcode-benchmark-requests/docs
rg -n "\\bparse_list_header\\b" /tmp/deadcode-benchmark-requests/src /tmp/deadcode-benchmark-requests/tests /tmp/deadcode-benchmark-requests/docs
rg -n "\\bdict_to_sequence\\b" /tmp/deadcode-benchmark-requests/src /tmp/deadcode-benchmark-requests/tests /tmp/deadcode-benchmark-requests/docs
rg -n "\\bDEFAULT_POOL_TIMEOUT\\b" /tmp/deadcode-benchmark-requests/src /tmp/deadcode-benchmark-requests/tests /tmp/deadcode-benchmark-requests/docs
rg -n "\\b_find\\b|\\._find\\b" /tmp/deadcode-benchmark-requests/src /tmp/deadcode-benchmark-requests/tests /tmp/deadcode-benchmark-requests/docs
```

Selected smoke suite run on original and pruned trees:

```bash
python -m pytest \
  tests/test_requests.py::TestRequests::test_entry_points \
  tests/test_requests.py::TestRequests::test_basic_building \
  tests/test_requests.py::TestRequests::test_cookie_parameters \
  tests/test_requests.py::TestRequests::test_cookie_as_dict_keeps_len \
  tests/test_requests.py::TestRequests::test_cookie_duplicate_names_different_domains \
  tests/test_requests.py::TestRequests::test_cookie_policy_copy -q
```

Observed result on both original and pruned trees:

```text
6 passed in 0.46s
```

Focused runtime smoke run on original and pruned trees:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-requests python - <<'PY'
from unittest.mock import patch
import requests
from requests.adapters import HTTPAdapter
from requests.exceptions import InvalidSchema

with patch('requests.sessions.Session.request', autospec=True, return_value='ok') as mock_request:
    assert requests.request('GET', 'http://example.com') == 'ok'
    assert requests.get('http://example.com') == 'ok'
    assert mock_request.call_count == 2

s = requests.session()
assert isinstance(s, requests.sessions.Session)

req = requests.Request(method='GET', url='http://127.0.0.1:10000//v:h').prepare()
a = HTTPAdapter()
assert a.request_url(req, {}) == '/v:h'

requests.utils.check_header_validity(('X-Test', 'value'))

try:
    a.proxy_manager_for('socks5://user:pass@example.com:1080')
except InvalidSchema:
    pass

jar = requests.cookies.RequestsCookieJar()
jar.set('a', 'b', domain='example.com')
assert dict(jar)['a'] == 'b'
print('runtime-smoke-ok')
PY
```

Observed result on both original and pruned trees:

```text
runtime-smoke-ok
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The full `requests` test suite was not used as the sole validation source because unrelated environment-specific failures exist in this sandbox.
- The current release stage should remain `candidate` until a second reviewer signs off on the scored dead labels.
