# Discourse deletion audit (Astika)

Scanner + deletion experiment for the DS 593 project "What Survives Account Deletion?".
Python 3 standard library only. Talks to Discourse through `docker exec`.

## Files
| File | What it does |
|---|---|
| `scan.py` | Searches PostgreSQL, Redis, logs and uploads for the canary tokens |
| `delete_user.rb` | Deletes (or anonymizes) one user with Discourse's own `UserDestroyer` / `UserAnonymizer` |
| `experiment.py` | Runs: scan, delete, scan, wait for Sidekiq, scan, restart, scan, summary |
| `audit_lib.py` | Shared helpers and command-line options |
| `tokens.example.json` | Format of `tokens.json` (written by the workload script) |
| `test_offline.py` | Tests the parsers without Discourse running |

## tokens.json
`{ "<username>": { "<data type>": "<token>", ... }, ... }`. Tokens must be lowercase
letters/digits (Discourse lowercases text in its search index). The first key of each
label (the username) is how the summary tells the target user from the control users.

## Run it
```bash
# 0. check the parsers work (no Docker needed)
python3 test_offline.py

# 1. make the test users + tokens (your workload script), then a single scan to check the setup
python3 scan.py --tokens tokens.json --phase baseline --app-container <name>

# 2. full experiment
python3 experiment.py --tokens tokens.json --target-user <alice> --admin-user <admin> \
    --app-container <name>
```
If PostgreSQL / Redis are in separate containers add `--pg-container` / `--redis-container`.
If your setup needs a different dump command use `--pg-dump-cmd "docker exec ... pg_dump ..."`.
Results go to `results/` (`<phase>.json` + `summary.md`). Change `--mode` to
`keep_posts` or `anonymize` to compare deletion policies.

## Before trusting the results
- The baseline scan must find tokens in PostgreSQL and Redis. If it finds none, the
  container names or tokens are wrong. `experiment.py` stops in that case.
- The control table in `summary.md` (other users' tokens) must stay above 0.
- `delete_user.rb` calls Discourse's `UserDestroyer` / `UserAnonymizer`. Check the method
  names against `app/services/user_destroyer.rb` in your Discourse version.

## Note on secret-scanner warnings
GitGuardian flags the files in `results/` as "high entropy secrets". These are not real secrets: they are the synthetic canary tokens (for example `dcbobpost8eb923`) that our scanner plants in fake test users on a local, throwaway Discourse dev instance. No credentials or real user data are included in this repository.

## Layout (compared with the Ghost folder)
| Role | Ghost folder | Discourse file |
|---|---|---|
| Workload (creates test users with canary tokens) | `ghost/workload/` | `seed_users.rb` |
| Scanner (searches storage layers) | `ghost/scanner/` | `scan.py`, `audit_lib.py` |
| Harness (runs deletion and phased scans) | `ghost/harness/` | `experiment.py`, `delete_user.rb` |
| Results | `ghost/results/` | `results/` |

One fix: `fixes/purge_search_data.patch` clears search rows and the topic excerpt when a post is destroyed. Results before and after are in `results/bob_delete_posts` and `results/bob_after_fix`.
