# Ghost fixes

These fix the four traces we classified as bugs or non-compliant (rows 1-4 in `../CLASSIFICATION.md`).
`deletion-fixes.patch` is the diff against Ghost 5.130.6, `src/` has the changed files, and the
`Dockerfile` copies them on top of the official `ghost:5.130.6-alpine` image.

| fix | problem | where |
|---|---|---|
| delete sessions | `sessions` rows stayed after the user was deleted | `services/Users.js`, `destroyUserSessions()` |
| delete unused images | profile/cover images were still served | `services/Users.js`, `deleteOrphanedImages()` |
| remove the backup | the backup made before deletion was never removed | `services/Users.js`, `pruneDeletionBackups()`, setting `privacy:deletionBackupRetentionDays` (default 0) |
| clean the history log | name/email stayed in `actions` | `services/Users.js`, `api/endpoints/members.js`, `models/base/plugins/actions.js`, `scrubActions()` |

In total it's 33 changed lines in 3 Ghost files plus one new file of 157 lines
(`services/privacy/deletion-cleanup.js`).

To run the audit on the patched build:

    PATCHED=1 ./run_audit.sh results/patched 600
