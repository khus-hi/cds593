# What Survives Account Deletion?

CDS 593 project (Astika Tyagi, Khushi Anil Teli): a deletion audit of two open-source
web applications, Ghost and Discourse. We create test users carrying unique canary
tokens, delete them through each app's own deletion feature, scan every storage layer
for what remains, and classify each surviving trace as a reasonable policy decision,
non-compliant retention, or a bug.

| folder | app | owner |
|---|---|---|
| [`ghost/`](ghost/) | Ghost 5 (Node.js + MySQL 8) | Khushi |
| [`discourse/`](discourse/) | Discourse (Rails + PostgreSQL + Redis) | Astika |

The canary-token format is shared across both apps; see
[`ghost/workload/canary.py`](ghost/workload/canary.py) (app code `gh` for Ghost, `dc` for Discourse).

## How to run

Each folder is self-contained, and its README has a step-by-step **Reproducing** section
(requirements, exact commands, run time, and the numbers you should get).

**Ghost** (needs Docker and Python 3):

    cd ghost
    pip install -r requirements.txt
    ./run_audit.sh results/myrun 600              # unmodified Ghost, ~12 min
    PATCHED=1 ./run_audit.sh results/patched 600  # Ghost with our deletion fixes

Results land in `results/<run>/summary.md`. See [`ghost/README.md`](ghost/README.md).

**Discourse** (needs a Discourse dev container and Python 3, standard library only):

    cd discourse
    python3 test_offline.py                       # parser tests, no Docker needed
    python3 experiment.py --tokens tokens.json --target-user <user> --admin-user <admin> \
        --app-container <container>

See [`discourse/README.md`](discourse/README.md) for seeding users and all options.

## Results and report

| what | where |
|---|---|
| Ghost: baseline, 24 h and patched runs | [`ghost/results/`](ghost/results/) |
| Ghost: classification of every surviving trace | [`ghost/CLASSIFICATION.md`](ghost/CLASSIFICATION.md) |
| Ghost: fixes (patch + patched image) | [`ghost/fixes/`](ghost/fixes/) |
| Discourse: runs before and after the fix, anonymize run | [`discourse/results/`](discourse/results/) |
| Discourse: classification | [`discourse/CLASSIFICATION.md`](discourse/CLASSIFICATION.md) |
| Discourse: fix | [`discourse/fixes/purge_search_data.patch`](discourse/fixes/purge_search_data.patch) |

The final report (USENIX format) is submitted separately on Gradescope.
