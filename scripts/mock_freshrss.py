#!/usr/bin/env python3
"""Tiny FreshRSS GReader API mock for emulator testing.

Run:  python3 scripts/mock_freshrss.py [port]
Then point the emulator's phone config at http://127.0.0.1:<port> with any
username/password (ClientLogin accepts anything).
"""
import json
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

ITEMS = [
    {
        "timestampUsec": "1700000001000000",
        "title": "A very long article title that should wrap over multiple lines on a round watch",
        "origin": {"title": "Test Feed", "streamId": "feed/1"},
        "summary": {"content": "<p>This is the first article summary with some long text for readability testing on Pebble round. It should be clipped or need round margins.</p>"},
        "published": 1700000001,
        "categories": ["user/-/state/com.google/reading-list", "user/-/label/Tech"],
    },
    {
        "timestampUsec": "1700000002000000",
        "title": "Second article",
        "origin": {"title": "Test Feed", "streamId": "feed/1"},
        "summary": {"content": "<p>Short summary.</p>"},
        "published": 1700000002,
        "categories": ["user/-/state/com.google/reading-list", "user/-/label/Tech", "user/-/state/com.google/read"],
    },
    {
        "timestampUsec": "1700000003000000",
        "title": "Third article",
        "origin": {"title": "Another Feed", "streamId": "feed/2"},
        "summary": {"content": "<p>Another short summary.</p>"},
        "published": 1700000003,
        "categories": ["user/-/state/com.google/reading-list", "user/-/label/News"],
    },
]
SUBS = {"subscriptions": [
    {"id": "feed/1", "title": "Test Feed", "categories": [{"id": "user/-/label/Tech", "label": "Tech"}], "url": "https://example.com/1.xml", "iconUrl": ""},
    {"id": "feed/2", "title": "Another Feed", "categories": [{"id": "user/-/label/News", "label": "News"}], "url": "https://example.com/2.xml", "iconUrl": ""},
]}
COUNTS = {"max": 3, "unreadcounts": [
    {"id": "user/-/state/com.google/reading-list", "count": 2},
    {"id": "feed/1", "count": 1},
    {"id": "feed/2", "count": 1},
    {"id": "user/-/label/Tech", "count": 1},
    {"id": "user/-/label/News", "count": 1},
    {"id": "user/-/state/com.google/starred", "count": 1},
]}
LOGIN = "SID=x\nLSID=x\nAuth=test/abc\n"


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path.endswith("/accounts/ClientLogin"):
            return self._send(200, LOGIN, "text/plain")
        if path.endswith("/subscription/list"):
            return self._send(200, json.dumps(SUBS))
        if path.endswith("/unread-count"):
            return self._send(200, json.dumps(COUNTS))
        if path.endswith("/stream/items/ids"):
            return self._send(200, json.dumps({"itemRefs": [{"id": "1700000001000000"}]}))
        if "/stream/contents/" in path:
            return self._send(200, json.dumps({"items": ITEMS, "continuation": ""}))
        if path.endswith("/api/greader.php"):
            return self._send(200, "OK", "text/plain")
        return self._send(404, "not found", "text/plain")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        path = urllib.parse.urlparse(self.path).path
        if path.endswith("/accounts/ClientLogin"):
            return self._send(200, LOGIN, "text/plain")
        if path.endswith("/stream/items/contents"):
            return self._send(200, json.dumps({"items": ITEMS[:1]}))
        return self._send(200, "OK", "text/plain")

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"mock FreshRSS listening on http://127.0.0.1:{port}", flush=True)
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
