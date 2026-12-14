#!/usr/bin/env python3
"""Publish this repo to GitHub without exposing the token.

Reads a token from an env file (never from argv, never printed), verifies it
grants write access to the target repo, then pushes with GIT_ASKPASS so the
secret never lands in .git/config, the remote URL, or a shell history line.

Usage:
    python scripts/publish.py [--dry-run]
    GITHUB_ENV_FILE=/path/to/file python scripts/publish.py

Env file format (any of these variable names is accepted):
    GITHUB_TOKEN=ghp_xxx
    GH_TOKEN=...
    TOKEN=...
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

OWNER = "btburton42"
REPO = "rhetoscope"
REMOTE = f"https://github.com/{OWNER}/{REPO}.git"
DEFAULT_ENV_FILE = pathlib.Path("/home/papa/ .hermes/secrets/github.env")
TOKEN_VARS = ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_PAT", "TOKEN")


def read_token(path: pathlib.Path) -> str:
    if not path.exists():
        sys.exit(
            f"error: {path} does not exist.\n"
            f"       Create it with one line: GITHUB_TOKEN=<your-token>\n"
            f"       then: chmod 600 {path}"
        )
    mode = path.stat().st_mode
    if mode & (stat.S_IRWXG | stat.S_IRWXO):
        print(f"warning: {path} is group/world accessible; "
              f"run: chmod 600 {path}", file=sys.stderr)

    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip().removeprefix("export ").strip()
        val = val.strip().strip('"').strip("'")
        if key in TOKEN_VARS and val:
            return val
    sys.exit(f"error: no token found in {path} "
             f"(looked for {', '.join(TOKEN_VARS)})")


def api(path: str, token: str) -> tuple[int, dict]:
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "rhetoscope-publish",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true",
                    help="verify token and permissions, do not push")
    args = ap.parse_args()

    env_file = pathlib.Path(
        os.environ.get("GITHUB_ENV_FILE", str(DEFAULT_ENV_FILE))
    ).expanduser()
    token = read_token(env_file)
    print(f"token loaded from {env_file} (length {len(token)}, not shown)")

    status, user = api("/user", token)
    if status != 200:
        sys.exit(f"error: token rejected by GitHub (HTTP {status}): "
                 f"{user.get('message', '')}")
    print(f"authenticated as: {user.get('login')}")

    status, repo = api(f"/repos/{OWNER}/{REPO}", token)
    if status != 200:
        sys.exit(f"error: cannot see {OWNER}/{REPO} (HTTP {status}): "
                 f"{repo.get('message', '')}")
    perms = repo.get("permissions", {})
    print(f"repo {OWNER}/{REPO}: private={repo.get('private')} "
          f"push={perms.get('push')} admin={perms.get('admin')}")
    if not perms.get("push"):
        sys.exit("error: token lacks push permission on this repo")

    if args.dry_run:
        print("\ndry run: everything checks out; would push to", REMOTE)
        return 0

    # GIT_ASKPASS keeps the secret out of argv and out of .git/config.
    with tempfile.TemporaryDirectory() as td:
        askpass = pathlib.Path(td) / "askpass.sh"
        # The script reads the env file itself, so the secret is never placed
        # in an argument list, an environment variable, or the script body.
        askpass.write_text(
            "#!/bin/sh\n"
            f'exec "{sys.executable}" '
            f'"{pathlib.Path(__file__).parent / "emit_token.py"}" '
            f'"{env_file}"\n'
        )
        askpass.chmod(0o700)

        env = dict(os.environ)
        env.update({
            "GIT_ASKPASS": str(askpass),
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_CONFIG_GLOBAL": "/dev/null",  # ignore any global insteadOf rules
        })
        subprocess.run(["git", "remote", "remove", "origin"],
                       capture_output=True, env=env)
        r = subprocess.run(["git", "remote", "add", "origin", REMOTE],
                           capture_output=True, text=True, env=env)
        if r.returncode:
            sys.exit(f"error adding remote: {r.stderr}")
        print(f"remote set: {REMOTE}")

        branch = subprocess.run(["git", "branch", "--show-current"],
                                capture_output=True, text=True).stdout.strip()
        r = subprocess.run(["git", "push", "-u", "origin", branch],
                           env=env, capture_output=True, text=True)
        print(r.stdout.strip())
        if r.returncode:
            sys.stderr.write(r.stderr.strip() + "\n")
            return r.returncode

    print(f"\npublished: https://github.com/{OWNER}/{REPO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
