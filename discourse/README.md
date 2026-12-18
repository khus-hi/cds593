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

## Reproducing our Discourse results (step by step)

These are the exact steps behind `results/bob_delete_posts`, `results/alice_anonymize` and
`results/bob_after_fix`. We used Discourse's official **development** environment.

1. **Start Discourse (dev).** Follow Discourse's Docker dev guide:

       git clone https://github.com/discourse/discourse.git && cd discourse
       d/boot_dev --init        # creates the container `discourse_dev` and DB `discourse_development`
       d/rails s                # in a second terminal: d/ember-cli

   Create an admin account when asked (we used the username `user1`).

2. **Seed the test users** (carol = control, alice, bob). From the Discourse checkout:

       cp <this repo>/discourse/seed_users.rb tmp/
       d/rails runner tmp/seed_users.rb       # writes tmp/tokens.json
       cp tmp/tokens.json <this repo>/discourse/tokens.json

3. **Delete bob with his posts and scan every phase** (from this `discourse/` folder):

       PG="docker exec -u discourse discourse_dev pg_dump -d discourse_development --data-only"
       python3 experiment.py --tokens tokens.json --target-user bob --admin-user user1 \
           --mode delete_posts --app-container discourse_dev --pg-dump-cmd "$PG" \
           --log-dirs /src/log --upload-dirs /src/public/uploads --rails-dir /src \
           --rails-env development --exec-user discourse --job-timeout 300 --skip-restart \
           --out results/bob_delete_posts

4. **Anonymize alice:** same command with `--target-user alice --mode anonymize --out results/alice_anonymize`.

5. **Run with the fix:** in the Discourse checkout, `git apply <this repo>/discourse/fixes/purge_search_data.patch`,
   restart the server, re-seed (step 2) and repeat step 3 with `--out results/bob_after_fix`.

6. **60-day retention check:** set `deleted_at`/`updated_at` of bob's deleted posts and
   `created_at`/`updated_at` of his upload back by 60 days (in `d/rails c`), then run
   `Jobs::DestroyOldDeletionStubs`, `Jobs::DestroyOldHiddenPosts`, `Jobs::CleanUpUploads` and
   `Jobs::PurgeDeletedUploads` with `.new.execute({})`, and scan again with
   `python3 scan.py ... --phase 5_after_retention_jobs`. Details and our output are in `RESULTS_NOTES.md`.

**What to expect:** the control user's hit count stays constant in every phase; bob keeps 22
PostgreSQL traces after deletion and 10 with the fix (`CLASSIFICATION.md` breaks them down).
Token strings are random per run, so compare counts, not strings.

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
