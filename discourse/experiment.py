#!/usr/bin/env python3
"""Deletion experiment for Discourse.

  1. scan BEFORE deletion        (baseline: tokens should be everywhere)
  2. delete one test user with Discourse's own deletion code
  3. scan RIGHT AFTER deletion
  4. wait until Sidekiq (background jobs) is idle, scan AFTER BACKGROUND JOBS
  5. restart the containers, scan AFTER RESTART
  6. write results/summary.md comparing all phases

Usage:
  python3 experiment.py --tokens tokens.json --target-user alice --admin-user admin
"""
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from audit_lib import add_common_args, finish_args, load_tokens, sh
from scan import _redis, run_scan

PHASES = ["1_before_deletion", "2_right_after_deletion",
          "3_after_background_jobs", "4_after_restart"]


def delete_user(a):
    """Copy delete_user.rb into the app container and run it with rails runner."""
    here = Path(__file__).parent / "delete_user.rb"
    c = a.app_container
    rc, _, err = sh(f"docker cp '{here}' {c}:/tmp/delete_user.rb")
    if rc:
        raise SystemExit(f"docker cp failed: {err}")
    cmd = (f"docker exec {('-u ' + a.exec_user) if a.exec_user else ''} -w {a.rails_dir} -e RAILS_ENV={a.rails_env} {c} "
           f"bundle exec rails runner /tmp/delete_user.rb "
           f"'{a.target_user}' '{a.admin_user}' '{a.mode}'")
    print("  running:", cmd)
    rc, out, err = sh(cmd, timeout=1800)
    print("  rails output:", (out or err).strip()[-600:])
    if rc or "ERROR" in out:
        raise SystemExit("Deletion failed. Fix the Rails error above, then rerun "
                         "(re-create the test users first if they were partly deleted).")


def sidekiq_pending(a):
    """Queued + scheduled + retrying jobs, read straight from Redis."""
    out = _redis(a, "KEYS queue:*\n")
    queues = [k for k in out.splitlines() if k.startswith("queue:")]
    total = 0
    cmds = "".join(f"LLEN {q}\n" for q in queues) + "ZCARD schedule\nZCARD retry\n"
    for line in _redis(a, cmds).splitlines():
        if line.strip().isdigit():
            total += int(line.strip())
    return total


def wait_for_jobs(a, quiet_polls=3, interval=10):
    print("  waiting for Sidekiq to be idle...", flush=True)
    quiet, deadline = 0, time.time() + a.job_timeout
    while time.time() < deadline:
        n = sidekiq_pending(a)
        quiet = quiet + 1 if n == 0 else 0
        print(f"    pending jobs: {n} (idle polls {quiet}/{quiet_polls})", flush=True)
        if quiet >= quiet_polls:
            return True
        time.sleep(interval)
    print("  [warn] timed out waiting for jobs; scanning anyway")
    return False


def restart(a):
    names = sorted({a.app_container, a.pg_container, a.redis_container})
    print("  restarting:", ", ".join(names))
    sh("docker restart " + " ".join(names))
    deadline = time.time() + a.restart_wait
    while time.time() < deadline:   # wait until the redis answers again
        if "PONG" in _redis(a, "PING\n"):
            break
        time.sleep(5)
    time.sleep(a.settle_seconds)    # give Rails/Sidekiq time to boot


def summarize(a, results):
    tokens = load_tokens(a.tokens)
    target = a.target_user.lower()
    is_target = lambda label: label.split("/")[0].lower() == target
    lines = [f"# Discourse deletion audit: results\n",
             f"Target user: `{a.target_user}` | mode: `{a.mode}`\n",
             "## Hits per phase (target user's tokens)\n",
             "| Phase | PostgreSQL | Redis | Logs | Uploads | Total |",
             "|---|---|---|---|---|---|"]
    for ph in PHASES:
        c = defaultdict(int)
        for f in results[ph]["findings"]:
            if is_target(f["label"]):
                c[f["layer"]] += 1
        tot = sum(c.values())
        lines.append(f"| {ph} | {c['postgres']} | {c['redis']} | {c['logs']} | "
                     f"{c['uploads']} | {tot} |")
    lines += ["", "## Control: other users' tokens (should NOT disappear)\n",
              "| Phase | Hits |", "|---|---|"]
    for ph in PHASES:
        n = sum(1 for f in results[ph]["findings"] if not is_target(f["label"]))
        lines.append(f"| {ph} | {n} |")
    lines += ["", "If control hits drop to 0, the scanner is broken or the wrong users "
              "were deleted; do not trust the table above.", ""]
    for ph in PHASES[1:]:
        lines += [f"## Traces of `{a.target_user}` still found: {ph}\n",
                  "| Layer | Location | Data type (token) |", "|---|---|---|"]
        seen = set()
        for f in results[ph]["findings"]:
            if is_target(f["label"]):
                key = (f["layer"], f["location"], f["label"])
                if key not in seen:
                    seen.add(key)
                    lines.append(f"| {f['layer']} | {f['location']} | {f['label']} |")
        if not seen:
            lines.append("| (none) | | |")
        lines.append("")
    Path(a.out, "summary.md").write_text("\n".join(lines))
    print("\n".join(lines[:16]))
    print(f"\nFull summary written to {a.out}/summary.md")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(p)
    p.add_argument("--target-user", required=True, help="test user to delete (username)")
    p.add_argument("--admin-user", default="admin", help="admin that performs the deletion")
    p.add_argument("--mode", default="delete_posts",
                   choices=["delete_posts", "keep_posts", "anonymize"])
    p.add_argument("--rails-dir", default="/var/www/discourse")
    p.add_argument("--rails-env", default="development")
    p.add_argument("--exec-user", default="")
    p.add_argument("--job-timeout", type=int, default=900, help="seconds to wait for Sidekiq")
    p.add_argument("--restart-wait", type=int, default=180)
    p.add_argument("--settle-seconds", type=int, default=45)
    p.add_argument("--skip-restart", action="store_true")
    a = finish_args(p.parse_args())

    results = {}
    print("== 1. Baseline scan (before deletion)")
    results[PHASES[0]] = run_scan(a, PHASES[0])
    if not results[PHASES[0]]["findings"]:
        raise SystemExit("Baseline found no tokens. Fix the scanner config first "
                         "(container names, --pg-dump-cmd, tokens.json).")
    print("== 2. Deleting user via Discourse's own code")
    delete_user(a)
    print("== 3. Scan right after deletion")
    results[PHASES[1]] = run_scan(a, PHASES[1])
    print("== 4. Wait for background jobs, then scan")
    wait_for_jobs(a)
    results[PHASES[2]] = run_scan(a, PHASES[2])
    print("== 5. Restart, then scan")
    if not a.skip_restart:
        restart(a)
    results[PHASES[3]] = run_scan(a, PHASES[3])
    summarize(a, results)
