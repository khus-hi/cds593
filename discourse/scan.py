#!/usr/bin/env python3
"""Canary-token scanner for Discourse.

Looks for the canary tokens in four places:
  1. PostgreSQL  (every table, every column, via a data-only dump)
  2. Redis       (key names AND values, every key type)
  3. Logs        (log folders inside the app container + `docker logs`)
  4. Uploads     (file names and file contents)

Usage:
  python3 scan.py --tokens tokens.json --phase baseline
"""
import argparse
import json
import re
import time
from pathlib import Path

from audit_lib import (add_common_args, finish_args, label_of, load_tokens, sh,
                       snippet, stream_lines, token_regex)

COPY_RE = re.compile(r"^COPY (\S+) \((.*)\) FROM stdin;$")


# ---------------------------------------------------------------- PostgreSQL
def scan_postgres(a, tokens, rx, lines=None):
    """Scan a data-only pg_dump. `lines` lets tests pass fake dump lines."""
    findings = []
    table, cols, in_copy = None, [], False
    it = lines if lines is not None else stream_lines(a.pg_dump_cmd)
    for line in it:
        if not in_copy:
            m = COPY_RE.match(line)
            if m:
                table = m.group(1)
                cols = [c.strip().strip('"') for c in m.group(2).split(",")]
                in_copy = True
            continue
        if line == r"\.":
            in_copy = False
            continue
        if not rx.search(line):
            continue
        fields = line.split("\t")
        row_id = fields[0] if fields else "?"
        for i, f in enumerate(fields):
            for m in set(x.lower() for x in rx.findall(f)):
                col = cols[i] if i < len(cols) else f"col{i}"
                findings.append({
                    "layer": "postgres",
                    "location": f"{table}.{col} (first col = {row_id})",
                    "token": m, "label": label_of(tokens, m),
                    "detail": snippet(f, m)})
    return findings


# ---------------------------------------------------------------- Redis
def _q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _redis(a, stdin=None, scan=False):
    base = f"docker exec -i {a.redis_container} redis-cli {a.redis_args}"
    if scan:
        return sh(base + " --scan")[1]
    return sh(base, input=stdin)[1]


FETCH = {"string": "GET {k}", "list": "LRANGE {k} 0 -1", "set": "SMEMBERS {k}",
         "zset": "ZRANGE {k} 0 -1", "hash": "HGETALL {k}", "stream": "XRANGE {k} - +"}


def parse_redis_segments(output):
    """Split output produced by ECHO markers into {index: text}."""
    segs, cur, buf = {}, None, []
    for line in output.splitlines():
        m = re.match(r"^@@KEY@@ (\d+)$", line)
        if m:
            if cur is not None:
                segs[cur] = "\n".join(buf)
            cur, buf = int(m.group(1)), []
        else:
            buf.append(line)
    if cur is not None:
        segs[cur] = "\n".join(buf)
    return segs


def scan_redis(a, tokens, rx):
    findings = []
    keys = [k for k in _redis(a, scan=True).splitlines() if k.strip()]
    for k in keys:  # token inside the key name itself
        for m in set(x.lower() for x in rx.findall(k)):
            findings.append({"layer": "redis", "location": f"key name: {k}",
                             "token": m, "label": label_of(tokens, m),
                             "detail": k})
    for start in range(0, len(keys), 400):
        batch = keys[start:start + 400]
        cmds = []
        for i, k in enumerate(batch):
            cmds.append(f"ECHO @@KEY@@ {i}\nTYPE {_q(k)}")
        out = _redis(a, "\n".join(cmds) + "\n")
        types = {i: seg.strip() for i, seg in parse_redis_segments(out).items()}
        cmds = []
        for i, k in enumerate(batch):
            t = types.get(i, "")
            if t in FETCH:
                cmds.append(f"ECHO @@KEY@@ {i}\n" + FETCH[t].format(k=_q(k)))
        out = _redis(a, "\n".join(cmds) + "\n")
        for i, text in parse_redis_segments(out).items():
            for m in set(x.lower() for x in rx.findall(text)):
                findings.append({
                    "layer": "redis",
                    "location": f"value of key: {batch[i]} ({types.get(i)})",
                    "token": m, "label": label_of(tokens, m),
                    "detail": snippet(text, m)})
    return findings


# ---------------------------------------------------------------- logs
def scan_logs(a, tokens, rx):
    findings, seen = [], set()
    pat = "|".join(re.escape(t) for t, _ in tokens)
    for d in a.log_dirs:
        cmd = (f"docker exec {a.app_container} grep -rIioE -H '{pat}' {d} 2>/dev/null")
        for line in stream_lines(cmd):
            path, _, m = line.rpartition(":")
            if (path, m.lower()) in seen or not path:
                continue
            seen.add((path, m.lower()))
            findings.append({"layer": "logs", "location": f"file: {path}",
                             "token": m.lower(), "label": label_of(tokens, m),
                             "detail": "match in log file"})
    names = {a.app_container, a.pg_container, a.redis_container}
    for c in names:  # container stdout/stderr
        hits = {}
        for line in stream_lines(f"docker logs {c} 2>&1"):
            for m in set(x.lower() for x in rx.findall(line)):
                hits.setdefault(m, snippet(line, m))
        for m, sn in hits.items():
            findings.append({"layer": "logs", "location": f"docker logs {c}",
                             "token": m, "label": label_of(tokens, m), "detail": sn})
    return findings


# ---------------------------------------------------------------- uploads
def scan_uploads(a, tokens, rx):
    findings = []
    pat = "|".join(re.escape(t) for t, _ in tokens)
    for d in a.upload_dirs:
        # 1) file names / paths
        for path in stream_lines(f"docker exec {a.app_container} find {d} -type f 2>/dev/null"):
            for m in set(x.lower() for x in rx.findall(path)):
                findings.append({"layer": "uploads", "location": f"file name: {path}",
                                 "token": m, "label": label_of(tokens, m),
                                 "detail": "token in file name"})
        # 2) file contents (-a = also search binary files such as PDFs/images)
        files = list(stream_lines(
            f"docker exec {a.app_container} grep -rlaiE '{pat}' {d} 2>/dev/null"))
        for f in files:
            _, out, _ = sh(f"docker exec {a.app_container} grep -aoiE '{pat}' '{f}'")
            for m in set(x.lower() for x in out.split()):
                findings.append({"layer": "uploads", "location": f"file content: {f}",
                                 "token": m, "label": label_of(tokens, m),
                                 "detail": "token inside file"})
    return findings


# ---------------------------------------------------------------- main
def run_scan(a, phase):
    tokens = load_tokens(a.tokens)
    rx = token_regex(tokens)
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    result = {"phase": phase, "started": started, "findings": []}
    for name, fn in (("postgres", scan_postgres), ("redis", scan_redis),
                     ("logs", scan_logs), ("uploads", scan_uploads)):
        print(f"  scanning {name}...", flush=True)
        f = fn(a, tokens, rx)
        for x in f:
            x["phase"] = phase
        result["findings"] += f
        print(f"    {len(f)} hits", flush=True)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{phase}.json").write_text(json.dumps(result, indent=2))
    print(f"[{phase}] total hits: {len(result['findings'])}  -> {out}/{phase}.json")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--phase", default="manual", help="name for this scan, e.g. baseline")
    a = finish_args(p.parse_args())
    run_scan(a, a.phase)
