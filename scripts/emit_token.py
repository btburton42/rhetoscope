#!/usr/bin/env python3
"""Emit a token from an env file on stdout. Used only by git's GIT_ASKPASS.

Exists so the secret is read from disk at push time instead of being placed in
an argument list, an environment variable, or a generated script body.
"""
from __future__ import annotations

import pathlib
import sys

TOKEN_VARS = ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_PAT", "TOKEN")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: emit_token.py <env-file>", file=sys.stderr)
        return 2
    path = pathlib.Path(sys.argv[1]).expanduser()
    try:
        text = path.read_text()
    except OSError as exc:
        print(f"error reading {path}: {exc}", file=sys.stderr)
        return 1
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        val = val.strip().strip('"').strip("'")
        if key in TOKEN_VARS and val:
            sys.stdout.write(val)
            return 0
    print(f"error: no token var in {path}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
