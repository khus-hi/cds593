"""Shared helpers for the Discourse deletion audit (scanner + experiment)."""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


# ---------------------------------------------------------------- shell helpers
def sh(cmd, input=None, timeout=900):
    """Run a shell command, return (returncode, stdout, stderr)."""
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                       errors="replace", input=input, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def stream_lines(cmd):
    """Yield stdout lines of a command without loading everything into memory."""
    p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, errors="replace")
    for line in p.stdout:
        yield line.rstrip("\n")
    p.wait()
    if p.returncode not in (0, 1):  # grep returns 1 for "no match"
        err = p.stderr.read()[:500]
        print(f"  [warn] command exited {p.returncode}: {cmd[:90]}...\n  {err}",
              file=sys.stderr)


# ---------------------------------------------------------------- tokens
def load_tokens(path):
    """Read tokens.json and return a list of (token, label).

    Accepts any nesting, e.g. {"alice": {"post": "tok1", "pm": "tok2"}}
    -> [("tok1", "alice/post"), ("tok2", "alice/pm")].
    Tokens are lowercased because Discourse lowercases text in its search index.
    """
    data = json.loads(Path(path).read_text())
    out = []

    def walk(node, prefix):
        if isinstance(node, str):
            out.append((node.lower(), "/".join(prefix)))
        elif isinstance(node, dict):
            for k, v in node.items():
                walk(v, prefix + [str(k)])
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, prefix + [str(i)])

    walk(data, [])
    if not out:
        sys.exit(f"No tokens found in {path}")
    return out


def token_regex(tokens):
    return re.compile("|".join(re.escape(t) for t, _ in tokens), re.IGNORECASE)


def label_of(tokens, matched):
    m = matched.lower()
    for t, label in tokens:
        if t == m:
            return label
    return "?"


def snippet(text, match, width=40):
    i = text.lower().find(match.lower())
    if i < 0:
        return text[:80]
    s = text[max(0, i - width): i + len(match) + width]
    return s.replace("\t", " ").replace("\n", " ")


# ---------------------------------------------------------------- config
def add_common_args(p):
    p.add_argument("--tokens", default="tokens.json",
                   help="JSON file written by the workload script (default tokens.json)")
    p.add_argument("--out", default="results", help="output folder (default results/)")
    p.add_argument("--app-container", default="app",
                   help="container that runs Rails, logs and uploads")
    p.add_argument("--pg-container", default=None,
                   help="container with PostgreSQL (default: same as app)")
    p.add_argument("--redis-container", default=None,
                   help="container with Redis (default: same as app)")
    p.add_argument("--pg-user", default="discourse")
    p.add_argument("--pg-db", default="discourse")
    p.add_argument("--pg-dump-cmd", default=None,
                   help="full command that prints a data-only SQL dump to stdout. "
                        "Default: docker exec <pg> pg_dump -U <user> -d <db> --data-only")
    p.add_argument("--redis-args", default="", help="extra args for redis-cli, e.g. '-a pw'")
    p.add_argument("--upload-dirs",
                   default="/var/www/discourse/public/uploads,/shared/uploads",
                   help="comma list of dirs inside the app container")
    p.add_argument("--log-dirs",
                   default="/var/www/discourse/log,/shared/log,/var/log",
                   help="comma list of dirs inside the app container")
    return p


def finish_args(a):
    a.pg_container = a.pg_container or a.app_container
    a.redis_container = a.redis_container or a.app_container
    if not a.pg_dump_cmd:
        a.pg_dump_cmd = (f"docker exec {a.pg_container} pg_dump -U {a.pg_user} "
                         f"-d {a.pg_db} --data-only --no-owner")
    a.upload_dirs = [d for d in a.upload_dirs.split(",") if d]
    a.log_dirs = [d for d in a.log_dirs.split(",") if d]
    return a
