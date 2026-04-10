# `encode/httpx` Manual Audit

- Repo: `encode/httpx`
- Commit: `b5addb64f0161ff6bfe94c124ef76f6a1fba5254`
- Audit date: `2026-04-09`
- Auditor: `codex`
- Dataset case: `dead_code_benchmarks/cases/httpx.json`

## Scope

This audit defines a curated `zero_dead_precision` slice of `encode/httpx` at the pinned commit. It is intentionally not a whole-repository claim that `httpx` contains no dead code.

Case design:

1. only symbols with strong positive evidence of liveness were scored
2. no symbols were scored as `dead`
3. the case is intended to measure false positives on a clean alive-only slice, not to make a whole-repo zero-dead claim

## Key decisions

### Scored alive labels

- `httpx/_api.py::request`
- `httpx/_api.py::get`
- `httpx/_client.py::Client`
- `httpx/_models.py::Request`
- `httpx/_models.py::Response`
- `httpx/_urls.py::URL`
- `httpx/_models.py::Cookies._CookieCompatRequest`
- `httpx/_models.py::Cookies._CookieCompatResponse`

Reasoning standard:

1. direct test usage, internal call-site evidence, or package-export evidence exists on the pinned commit
2. a focused local runtime smoke script exercised the public API and cookie compatibility path

### Scored `alive_dynamic` labels

- `tests/conftest.py::clean_environ`

Reasoning standard:

1. the fixture is registered in top-level `tests/conftest.py`
2. it is declared `autouse=True`, so pytest injects it implicitly across function-scoped tests
3. it is therefore a framework-driven live symbol, not a dead helper

## Commands used

Clone and pin:

```bash
git clone --depth 1 https://github.com/encode/httpx.git /tmp/deadcode-benchmark-httpx
git -C /tmp/deadcode-benchmark-httpx rev-parse HEAD
```

Search and line-audit examples:

```bash
rg -n "def get\\(|def request\\(|class Client\\b|class Request\\b|class Response\\b|class URL\\b" \
  /tmp/deadcode-benchmark-httpx/httpx/_api.py \
  /tmp/deadcode-benchmark-httpx/httpx/_client.py \
  /tmp/deadcode-benchmark-httpx/httpx/_models.py \
  /tmp/deadcode-benchmark-httpx/httpx/_urls.py

rg -n "_CookieCompatRequest\\(|_CookieCompatResponse\\(" \
  /tmp/deadcode-benchmark-httpx/httpx \
  /tmp/deadcode-benchmark-httpx/tests

nl -ba /tmp/deadcode-benchmark-httpx/tests/test_api.py | sed -n '1,120p'
nl -ba /tmp/deadcode-benchmark-httpx/tests/client/test_client.py | sed -n '1,240p'
nl -ba /tmp/deadcode-benchmark-httpx/tests/models/test_requests.py | sed -n '1,220p'
nl -ba /tmp/deadcode-benchmark-httpx/tests/models/test_responses.py | sed -n '1,220p'
nl -ba /tmp/deadcode-benchmark-httpx/tests/models/test_url.py | sed -n '1,220p'
nl -ba /tmp/deadcode-benchmark-httpx/tests/conftest.py | sed -n '1,220p'
```

Focused runtime smoke on the pinned tree:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-httpx python - <<'PY'
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"method": "GET", "path": self.path}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Set-Cookie", "session=from-server; Path=/")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(length)
        body = json.dumps(
            {
                "method": "POST",
                "path": self.path,
                "payload": payload.decode(),
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return

server = HTTPServer(("127.0.0.1", 0), Handler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
thread.start()
base = f"http://127.0.0.1:{server.server_port}"

try:
    response_get = httpx.get(f"{base}/hello", trust_env=False)
    assert response_get.status_code == 200
    assert response_get.json()["method"] == "GET"

    response_request = httpx.request(
        "POST",
        f"{base}/submit",
        json={"value": 1},
        trust_env=False,
    )
    assert response_request.status_code == 200
    assert response_request.json()["method"] == "POST"

    with httpx.Client(trust_env=False) as client:
        client_response = client.get(f"{base}/client")
    assert client_response.status_code == 200

    url = httpx.URL(f"{base}/resource?x=1")
    assert url.path == "/resource"
    assert url.query == b"x=1"

    request = httpx.Request("GET", url)
    assert request.url == url

    response = httpx.Response(200, json={"ok": True}, request=request)
    assert response.request is request
    assert response.json() == {"ok": True}

    cookies = httpx.Cookies({"prefill": "1"})
    cookies.set_cookie_header(request)
    assert "cookie" in {key.lower() for key in request.headers.keys()}

    cookie_response = httpx.Response(
        200,
        headers={"set-cookie": "session=from-response; Path=/"},
        request=request,
    )
    cookies.extract_cookies(cookie_response)
    assert cookies.get("session") == "from-response"
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=1)

print("runtime-smoke-ok")
PY
```

Observed result:

```text
runtime-smoke-ok
```

Environment check relevant to test execution:

```bash
PYTHONPATH=/tmp/deadcode-benchmark-httpx python -c "import importlib.util; print(importlib.util.find_spec('trustme') is not None)"
```

Observed result:

```text
False
```

## Known limitations

- This is a single-review manual audit, not a dual-review adjudicated case yet.
- The case is a curated alive-only precision slice, not an exhaustive claim that `encode/httpx` has zero dead code.
- I did not run the full pinned pytest suite in this sandbox because `tests/conftest.py` imports `trustme`, which is not installed here.
