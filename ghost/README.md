# Ghost deletion audit (Khushi's part of "What Survives Account Deletion?")

Reproducible audit of what Ghost 5.130 (Node.js + MySQL 8) leaves behind after a staff
user and a member are deleted through Ghost's own delete buttons.

## Reproducing the results

### Requirements

* Docker with Compose v2 (`docker compose ...`): Docker Desktop on macOS, or Docker Engine on Linux.
* Python 3.10 or newer, plus `pip install -r requirements.txt` (`requests`, `mysql-replication>=1.0`, `cryptography`).
* `curl`, and free local ports **2368** (Ghost), **3306** (MySQL) and **8025** (Mailpit).
* About 2 GB of disk for the images and state.
* **Linux only:** MySQL's data directory under `harness/state/mysql` belongs to the container's
  `mysql` user. Run the audit with `sudo -E` (or make that folder readable), otherwise the
  `innodb_raw` layer silently comes back empty. macOS needs nothing extra.

Everything runs from this `ghost/` folder. Each run wipes `harness/state/` and starts a fresh stack.

### 1. Baseline (unmodified Ghost), about 12 minutes

    pip install -r requirements.txt
    ./run_audit.sh results/myrun 600

This starts Ghost 5.130.6 + MySQL 8.0 + Mailpit, creates the owner, staff users A and B and
members M, N and P with canary data, scans (t0), deletes A and M through Ghost's own Admin API
(t1), waits 600 s (t2), restarts MySQL and Ghost (t3), and writes `results/myrun/summary.md`.

### 2. Patched Ghost, about 12 minutes

    PATCHED=1 ./run_audit.sh results/mypatched 600

This builds `fixes/Dockerfile` (our changed files on top of `ghost:5.130.6-alpine`) and runs the
same audit. The patch itself is `fixes/deletion-fixes.patch`.

### 3. The 24-hour scan (optional, needs a day)

`run_audit.sh` leaves the stack running. Do not run it again (that wipes the state). At least
24 hours after the deletion time the run prints:

    python3 scanner/scan.py results/myrun/registry.json t4-24h results/myrun/scan-t4-24h.json
    python3 scanner/report.py results/myrun/registry.json results/myrun/scan-t0-before.json \
        results/myrun/scan-t1-immediate.json results/myrun/scan-t2-after-jobs.json \
        results/myrun/scan-t3-after-restart.json results/myrun/scan-t4-24h.json > results/myrun/summary.md

### 4. Compare with our results

Canary tokens and database ids are random in every run, so the strings differ, but the counts
should match ours:

| run | our summary | application-held tokens after deletion (user A / member M) |
|---|---|---|
| baseline | `results/baseline/summary.md` | A 13/13 (6/13 public), M 7/8 (2/8 public) |
| baseline, 24 h | `results/baseline-24h/summary.md` | same as t3 |
| patched | `results/patched/summary.md` | A 8/13 (4/13 public), M 6/8 (2/8 public) |

Each summary has a per-layer table per user and phase, and lists where every surviving token
was found. `CLASSIFICATION.md` explains each surviving trace.

### Stop and clean up

    cd harness && docker compose down -v && rm -rf state

## Layout

| path | what |
|---|---|
| `harness/docker-compose.yml` | Ghost 5 + MySQL 8 (defaults, binlog on) + Mailpit; all state bind-mounted under `harness/state/` |
| `harness/reset.sh` | wipe state and start a fresh stack |
| `workload/canary.py` | canary-token format (shared design, app code `gh`/`dc`) |
| `workload/run_workload.py` | `populate`: owner + staff A, B + members M, N, P with canary data; `delete`: deletes A and M |
| `scanner/scan.py` | scans 8 layers: db, binlog, innodb_raw, content, stdout, mail, public_web, admin_api |
| `scanner/report.py` | per-user, per-layer, per-phase tables + proposal metrics |
| `results/baseline/` | the reference run on unmodified Ghost (registry, 4 scans, summary) |
| `results/baseline-24h/` | a second baseline run left up for a day, with the 24 h scan (t4) |
| `results/patched/` | the same audit on Ghost with the fixes |
| `CLASSIFICATION.md` | every surviving trace classified as policy / non-compliant / bug |
| `fixes/` | patch for the bugs and non-compliant traces, plus the patched image build |

## Scan phases

t0 before deletion · t1 right after · t2 after 10 min (background jobs, InnoDB purge) ·
t3 after restarting Ghost and MySQL · t4 24 h after deletion.

The 24 h scan was run on a separate baseline stack (deleted Dec 7, 2026 at 4:15 PM ET,
scanned Dec 8 at 5:19 PM ET) with `scanner/scan.py <registry> t4-24h <out>`. It is identical
to t3: user A still has 13/13 tokens held by the app (6/13 public), member M 7/8 (2/8 public),
and M's magic-link tokens are still in the database. See `results/baseline-24h/summary.md`.
The patched build was scanned through t3 only.

## Notes

* `security__staffDeviceVerification=false` and `server__host=0.0.0.0` are the only
  departures from the official image defaults (needed for scripted logins / no IPv6).
* The workload never puts emails into request URLs, so log hits come from Ghost itself.
