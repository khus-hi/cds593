# Discourse deletion audit: results

Target user: `bob` | mode: `delete_posts`

## Hits per phase (target user's tokens)

| Phase | PostgreSQL | Redis | Logs | Uploads | Total |
|---|---|---|---|---|---|
| 1_before_deletion | 21 | 0 | 0 | 0 | 21 |
| 2_right_after_deletion | 10 | 0 | 0 | 0 | 10 |
| 3_after_background_jobs | 10 | 0 | 0 | 0 | 10 |
| 4_after_restart | 10 | 0 | 0 | 0 | 10 |

## Control: other users' tokens (should NOT disappear)

| Phase | Hits |
|---|---|
| 1_before_deletion | 42 |
| 2_right_after_deletion | 42 |
| 3_after_background_jobs | 42 |
| 4_after_restart | 42 |

If control hits drop to 0, the scanner is broken or the wrong users were deleted; do not trust the table above.

## Traces of `bob` still found: 2_right_after_deletion

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.uploads.original_filename (first col = 15) | bob/upload |
| postgres | public.posts.raw (first col = 53) | bob/post |
| postgres | public.posts.cooked (first col = 53) | bob/post |
| postgres | public.posts.raw (first col = 54) | bob/reply |
| postgres | public.posts.cooked (first col = 54) | bob/reply |
| postgres | public.posts.raw (first col = 55) | bob/pm |
| postgres | public.posts.cooked (first col = 55) | bob/pm |
| postgres | public.user_histories.details (first col = 54) | bob/post |
| postgres | public.user_histories.details (first col = 55) | bob/reply |
| postgres | public.user_histories.details (first col = 56) | bob/pm |

## Traces of `bob` still found: 3_after_background_jobs

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.uploads.original_filename (first col = 15) | bob/upload |
| postgres | public.posts.raw (first col = 53) | bob/post |
| postgres | public.posts.cooked (first col = 53) | bob/post |
| postgres | public.posts.raw (first col = 54) | bob/reply |
| postgres | public.posts.cooked (first col = 54) | bob/reply |
| postgres | public.posts.raw (first col = 55) | bob/pm |
| postgres | public.posts.cooked (first col = 55) | bob/pm |
| postgres | public.user_histories.details (first col = 54) | bob/post |
| postgres | public.user_histories.details (first col = 55) | bob/reply |
| postgres | public.user_histories.details (first col = 56) | bob/pm |

## Traces of `bob` still found: 4_after_restart

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.uploads.original_filename (first col = 15) | bob/upload |
| postgres | public.posts.raw (first col = 53) | bob/post |
| postgres | public.posts.cooked (first col = 53) | bob/post |
| postgres | public.posts.raw (first col = 54) | bob/reply |
| postgres | public.posts.cooked (first col = 54) | bob/reply |
| postgres | public.posts.raw (first col = 55) | bob/pm |
| postgres | public.posts.cooked (first col = 55) | bob/pm |
| postgres | public.user_histories.details (first col = 54) | bob/post |
| postgres | public.user_histories.details (first col = 55) | bob/reply |
| postgres | public.user_histories.details (first col = 56) | bob/pm |
