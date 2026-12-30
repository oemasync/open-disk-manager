#!/usr/bin/env python3
"""Regression test for the autostar https-only guard (GitRoll MAJOR vulnerability).

The script must refuse any URL that is not https:// (notably file://, which
urllib would happily open as a local file) before making a request, while
still allowing normal https API calls.
"""
import importlib.util
import pathlib
import sys
import urllib.request

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "autostar.py"


def load_autostar():
    spec = importlib.util.spec_from_file_location("autostar_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeResponse:
    status = 200

    def read(self):
        return b"{}"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def main() -> int:
    autostar = load_autostar()

    for bad_url in (
        "file:///etc/passwd",
        "http://api.github.com/repos/oemasync/open-disk-manager",
        "ftp://example.com/repo",
        "junk",
    ):
        try:
            autostar._api_request("GET", bad_url, "token")
        except ValueError:
            continue
        print(f"FAIL: non-https URL was not rejected: {bad_url}", file=sys.stderr)
        return 1

    calls = []
    real_urlopen = urllib.request.urlopen

    def fake_urlopen(request, timeout=None):
        calls.append(request.full_url)
        return _FakeResponse()

    urllib.request.urlopen = fake_urlopen
    try:
        status, body = autostar._api_request(
            "GET",
            "https://api.github.com/repos/oemasync/open-disk-manager",
            "token",
        )
    finally:
        urllib.request.urlopen = real_urlopen

    if status != 200 or body != "{}":
        print("FAIL: https request did not succeed", file=sys.stderr)
        return 1
    if not calls or not calls[0].startswith("https://"):
        print("FAIL: https request was not sent", file=sys.stderr)
        return 1

    print("PASS: autostar rejects non-https URLs and allows https")
    return 0


if __name__ == "__main__":
    sys.exit(main())