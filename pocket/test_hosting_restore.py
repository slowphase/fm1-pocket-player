#!/usr/bin/env python3
"""hosting_restore.fetch: temporary download failures are retried a few times; permanent ones fail at once; either
way the error names the file."""
import io
import unittest
import urllib.error
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hosting_restore import fetch, ATTEMPTS


class Opener:
    def __init__(self, *answers): self.answers, self.calls = list(answers), 0
    def __call__(self, url, timeout):
        self.calls += 1
        a = self.answers.pop(0)
        if isinstance(a, Exception): raise a
        return io.BytesIO(a)


def http(code): return urllib.error.HTTPError("https://x/pkg/a.fwsc", code, "Service Unavailable" if code == 503 else "Not Found", {}, None)


class Fetch(unittest.TestCase):
    def setUp(self): self.waits = []

    def test_a_temporary_failure_is_retried(self):
        o = Opener(http(503), http(503), b"bytes")
        self.assertEqual(fetch("https://x/pkg/a.fwsc", "a's package", o, self.waits.append), b"bytes")
        self.assertEqual(o.calls, 3); self.assertEqual(self.waits, [5, 15])

    def test_a_dropped_connection_is_retried(self):
        o = Opener(urllib.error.URLError("connection reset"), b"ok")
        self.assertEqual(fetch("https://x/a", "a", o, self.waits.append), b"ok")

    def test_not_found_fails_at_once_naming_the_file(self):
        o = Opener(http(404))
        with self.assertRaisesRegex(RuntimeError, r"a's package from https://x/pkg/a.fwsc \(HTTP 404 Not Found, after 1 attempt\)"):
            fetch("https://x/pkg/a.fwsc", "a's package", o, self.waits.append)
        self.assertEqual(o.calls, 1); self.assertEqual(self.waits, [])

    def test_it_gives_up_after_a_few_tries(self):
        o = Opener(*[http(503)] * ATTEMPTS)
        with self.assertRaisesRegex(RuntimeError, rf"HTTP 503 Service Unavailable, after {ATTEMPTS} attempts"):
            fetch("https://x/pkg/a.fwsc", "a's package", o, self.waits.append)
        self.assertEqual(o.calls, ATTEMPTS)


if __name__ == "__main__": unittest.main()
