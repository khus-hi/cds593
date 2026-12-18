# Ghost deletion audit

This is my (Khushi's) part of the project. It checks what Ghost 5.130 (Node.js + MySQL 8)
still has after a staff user and a member are deleted with Ghost's own delete buttons.

## How to reproduce

### What you need

- Docker with Compose v2 (Docker Desktop on Mac, or Docker Engine on Linux)
- Python 3.10+ and `pip install -r requirements.txt`
- `curl`, and ports 2368 (Ghost), 3306 (MySQL) and 8025 (Mailpit) free
- around 2 GB of disk space

On Linux, the MySQL files in `harness/state/mysql` are owned by the container's mysql
user, so run the audit with `sudo -E` (or make that folder readable). If you don't, the
`innodb_raw` layer just comes back empty without an error. On a Mac this isn't an issue.

Run everything from this `ghost/` folder. Every run deletes `harness/state/` and starts fresh.

### 1. Baseline run (~12 min)

    pip install -r requirements.txt
    ./run_audit.sh results/myrun 600

This starts Ghost 5.130.6, MySQL 8.0 and Mailpit, creates the owner, staff users A and B and
members M, N and P, and fills in their data with tokens. Then it scans (t0), deletes A and M
through the Admin API and scans again (t1), waits 600 s (t2), restarts MySQL and Ghost (t3),
and writes `results/myrun/summary.md`.

### 2. Patched run (~12 min)

    PATCHED=1 ./run_audit.sh results/mypatched 600

Same thing, but it first builds `fixes/Dockerfile`, which copies our changed files on top of
`ghost:5.130.6-alpine`. The actual diff is in `fixes/deletion-fixes.patch`.

### 3. 24 hour scan (optional)

The stack keeps running after `run_audit.sh` finishes, so don't run it again or the state gets
wiped. Wait at least 24 hours after the deletion time it printed, then:

    python3 scanner/scan.py results/myrun/registry.json t4-24h results/myrun/scan-t4-24h.json
    python3 scanner/report.py results/myrun/registry.json results/myrun/scan-t0-before.json \
        results/myrun/scan-t1-immediate.json results/myrun/scan-t2-after-jobs.json \
        results/myrun/scan-t3-after-restart.json results/myrun/scan-t4-24h.json > results/myrun/summary.md

### 4. Checking against our numbers

The tokens and ids are random every run so the actual strings will be different, but the
counts should come out the same:

| run | our summary | tokens still held by the app after deletion (A / M) |
|---|---|---|
| baseline | `results/baseline/summary.md` | A 13/13 (6 public), M 7/8 (2 public) |
| baseline, 24 h | `results/baseline-24h/summary.md` | same as t3 |
| patched | `results/patched/summary.md` | A 8/13 (4 public), M 6/8 (2 public) |

`CLASSIFICATION.md` goes through each thing that survived and why.

### Cleaning up

    cd harness && docker compose down -v && rm -rf state

## Files

| path | what |
|---|---|
| `harness/docker-compose.yml` | Ghost + MySQL (default settings, binlog on) + Mailpit, all data mounted under `harness/state/` |
| `harness/reset.sh` | wipes the state and starts a new stack |
| `workload/canary.py` | the token format |
| `workload/run_workload.py` | `populate` creates the users and their data, `delete` deletes A and M |
| `scanner/scan.py` | searches the 8 layers: db, binlog, innodb_raw, content, stdout, mail, public_web, admin_api |
| `scanner/report.py` | turns the scans into the summary tables |
| `results/baseline/` | our run on normal Ghost |
| `results/baseline-24h/` | a second baseline run that we left up for a day (has the t4 scan) |
| `results/patched/` | our run on the patched build |
| `CLASSIFICATION.md` | what survived and whether it's policy, non-compliant or a bug |
| `fixes/` | the fixes and the patched image |

## Scan phases

t0 before deletion, t1 right after, t2 after 10 minutes (background jobs), t3 after restarting
Ghost and MySQL, t4 after 24 hours.

We did the 24 h scan on a separate baseline run (deleted Dec 7 at 4:15 PM ET, scanned Dec 8
at 5:19 PM ET). Nothing changed from t3: A still had 13/13 tokens held by the app (6 public),
M had 7/8 (2 public), and M's magic-link tokens were still in the database. We only ran the
patched build up to t3.

## Notes

- We only changed two settings from the official image: `security__staffDeviceVerification=false`
  (otherwise Ghost emails a login code and the script can't log in) and `server__host=0.0.0.0`
  (no IPv6 where we ran it).
- The workload never puts email addresses in URLs, so anything found in the logs was written by Ghost.
