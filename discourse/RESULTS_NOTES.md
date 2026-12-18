# Discourse deletion audit — evidence notes (Astika Tyagi, DS 593)

Setup: Discourse dev environment (d/boot_dev, Docker container `discourse_dev`, DB `discourse_development`), local only.
Method: canary tokens seeded for carol (control), alice, bob; delete bob via app code (UserDestroyer, mode delete_posts, admin=user1);
rescan Postgres / Redis / logs / uploads at phases 1_before_deletion, 2_right_after_deletion, 3_after_background_jobs, 4_after_restart(skipped restart), 5_after_retention_jobs.

## Retention settings found (config/site_settings.yml)
| Setting | Default |
|---|---|
| delete_removed_posts_after | 24 hours |
| clean_orphan_uploads_grace_period_hours | 48 hours |
| purge_deleted_uploads_grace_period_days | 30 days |

## Why no job purges Bob's posts (code reading)
- Jobs::DestroyOldDeletionStubs -> PostDestroyer.destroy_stubs: only posts with deleted_at IS NULL AND user_deleted = true (user self-deleted stubs). Admin/UserDestroyer-deleted posts have deleted_at set, so they are never selected.
- Jobs::DestroyOldHiddenPosts: only if SiteSetting.delete_old_hidden_posts; targets hidden (flagged) posts.
- Jobs::PurgeDeletedUploads: Discourse.store.purge_tombstone (file tombstones in storage, not DB rows).
- Jobs::CleanUpUploads: orphan uploads only (upload still referenced by soft-deleted post).

## Retention experiment (tmp/retention.rb)
Back-dated Bob's posts 41-44 (deleted_at, updated_at) and upload 12 by 60 days, ran DestroyOldDeletionStubs, DestroyOldHiddenPosts, CleanUpUploads, PurgeDeletedUploads.
Result: posts still in DB: 4 ; bob upload still in DB: 1.
Rescan phase 5: 79 hits total (64 postgres, 0 redis, 15 logs, 0 uploads files).

## Bob: before deletion vs after deletion + retention jobs
GONE: user_profiles.bio_raw, user_profiles.bio_cooked (and users row)
STILL THERE:
- posts.raw / posts.cooked for post (41), reply (42), PM (43)  [soft-deleted, user_id NULL]
- post_search_data.raw_data / search_data (41, 42, 43)
- topic_search_data.raw_data / search_data (30, 31)
- topics.excerpt (30, 31)
- uploads.original_filename (12)
- development.log (post, reply, pm, profile, upload tokens)
NEW (created by deletion): user_histories.details rows 46 (post), 47 (reply), 48 (pm)
Control (carol): unchanged (52 hits every phase).

## Classification (draft)
| Leftover | Class |
|---|---|
| posts.raw/cooked (admin-deleted) | Non-compliant retention (kept indefinitely) |
| post_search_data, topic_search_data | Bug (index not cleaned on deletion) |
| topics.excerpt | Bug |
| uploads.original_filename | Non-compliant retention (still referenced by soft-deleted post) |
| user_histories.details | Reasonable policy (staff audit log), but creates NEW copies |
| development.log | Dev-only artifact, excluded |
| bio (user_profiles) | Deleted correctly |

## Caveats
Dev environment; time fast-forwarded by editing timestamps; jobs run manually; single deletion mode (delete_posts) so far; restart phase skipped (--skip-restart).

## Commands used
Seed: d/rails runner tmp/seed_users.rb
Scan: python3 scan.py --tokens tokens.json --phase <PHASE> --app-container discourse_dev --pg-dump-cmd "docker exec -u discourse discourse_dev pg_dump -d discourse_development --data-only" --log-dirs /src/log --upload-dirs /src/public/uploads
Experiment: python3 experiment.py --tokens tokens.json --target-user bob --admin-user user1 --mode delete_posts --app-container discourse_dev --pg-dump-cmd "<same>" --log-dirs /src/log --upload-dirs /src/public/uploads --rails-dir /src --rails-env development --exec-user discourse --job-timeout 300 --skip-restart

## Checking the 60-day timestamp shift (retention.rb, timecheck.rb)
- retention.rb back-dates bob's posts 41-44 (updated_at, deleted_at) and upload 12 by 60 days, then runs the retention jobs by hand.
- timecheck.rb reads the dates back: bob's posts show 8 Oct 2026, 71 days before the check, so the shift took effect.
- Control: two throwaway posts (user_deleted true, deleted_at empty). DestroyOldDeletionStubs processed the one back-dated by 60 days and left the other alone. So the job reacts to the timestamp.
- Bob's posts survive because their deleted_at is set, not because the shift failed.
- Run from ~/discourse with: d/rails runner tmp/timecheck.rb
