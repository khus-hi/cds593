# Discourse: classification of surviving traces

Every trace found after deleting a user, with where it lives, which code path leaves it behind, what kind of data it is, and a class:

- **Policy**: reasonable and intended (for example an audit trail)
- **Non-compliant retention**: kept longer than a user would expect, with no cleanup that ever removes it
- **Bug**: a derived copy that the deletion code simply forgets

Data types follow the proposal: identifier, content, relationship, operational.

## Bob (delete user and posts), after background jobs

| Trace (location) | Data type | Code path that leaves it | Class | Status |
|---|---|---|---|---|
| `posts.raw`, `posts.cooked` (post, reply, private message) | content (the private message also shows a relationship) | `PostDestroyer#perform_delete` only soft-deletes (`trash!`). `Jobs::DestroyOldDeletionStubs` selects posts with `deleted_at` NIL and `user_deleted` true, so these never match | Non-compliant retention | Open |
| `uploads.original_filename` (upload record) | content | Upload stays until orphan and tombstone purge jobs run (48 h and 30 d settings), and was still present in the 60-day test | Non-compliant retention | Open |
| `post_search_data` (raw_data, search_data) | content (derived copy) | `PostDestroyer` never touched the search tables | Bug | **Fixed** by `fixes/purge_search_data.patch` |
| `topic_search_data` (raw_data, search_data) | content (derived copy) | Same | Bug | **Fixed** |
| `topics.excerpt` | content (derived copy) | Same | Bug | **Fixed** |
| `user_histories.details` (staff action log) | operational (contains a copy of the content) | `StaffActionLogger` records every deletion | Policy | Intended audit trail, but it creates 3 new copies of the deleted text |
| `log/development.log` | operational | Request and SQL logging in the development setup | Policy (dev-only) | Not present in production setups |
| `user_profiles.bio_raw`, `bio_cooked` | content | Cleared by the deletion | Compliant | Removed |

## Alice (anonymize)

| Trace | Data type | Class | Note |
|---|---|---|---|
| Posts, reply, private message (live under the anonymous user) | content, relationship | Non-compliant retention | Anonymize keeps posts visible by design, but the text can still identify the author |
| Search tables and topic excerpts | content (derived) | Bug | The fix does **not** cover this path: anonymize does not go through `PostDestroyer` |
| Upload record | content | Non-compliant retention | Same as Bob |
| Bio | content | Compliant | Removed |

## Metrics

**Data types fully removed.** Seeded types: bio, post, reply, private message, upload (5).

| | Before fix | After fix |
|---|---|---|
| Bob: types with no trace left | 1 of 5 (20%, the bio) | 1 of 5 (20%) |
| Alice: types with no trace left | 1 of 5 (20%) | 1 of 5 (20%, fix does not apply) |

**Database traces for Bob** (22 before, 10 after the fix):

| Class | Before fix | After fix |
|---|---|---|
| Non-compliant retention | 7 | 7 |
| Bug | 12 | 0 |
| Policy (staff log) | 3 | 3 |
| **Total** | **22** | **10** |

The fix removed 12 of 22 traces (55%). The control user kept 42 hits at every phase, so the scan itself is sound.

**Time to delete surviving traces.** No trace in the table above disappeared on its own. After back-dating the clock by 60 days and running the four cleanup jobs, 4 of 4 deleted posts and the upload record were still in the database. For these traces the answer is "never, within 60 days."

**Effect of the fix on the app.** Not yet tested.

## Notes on method

- The restart phase was skipped (`--skip-restart`); the "24 hours after" check was done by back-dating timestamps, not by waiting.
- The after-fix run used a placeholder admin name for the deleting actor. Stored data matched the earlier run.
- Results: `results/bob_delete_posts` (before fix), `results/bob_after_fix` (after fix), `results/alice_anonymize`.
