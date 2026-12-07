# Discourse deletion audit: results

Target user: `alice` | mode: `anonymize`

## Hits per phase (target user's tokens)

| Phase | PostgreSQL | Redis | Logs | Uploads | Total |
|---|---|---|---|---|---|
| 1_before_deletion | 21 | 0 | 5 | 0 | 26 |
| 2_right_after_deletion | 19 | 0 | 5 | 0 | 24 |
| 3_after_background_jobs | 19 | 0 | 5 | 0 | 24 |
| 4_after_restart | 19 | 0 | 5 | 0 | 24 |

## Control: other users' tokens (should NOT disappear)

| Phase | Hits |
|---|---|
| 1_before_deletion | 53 |
| 2_right_after_deletion | 53 |
| 3_after_background_jobs | 53 |
| 4_after_restart | 53 |

If control hits drop to 0, the scanner is broken or the wrong users were deleted; do not trust the table above.

## Traces of `alice` still found: 2_right_after_deletion

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 29) | alice/pm |
| postgres | public.topics.excerpt (first col = 28) | alice/post |
| postgres | public.uploads.original_filename (first col = 11) | alice/upload |
| postgres | public.posts.raw (first col = 37) | alice/post |
| postgres | public.posts.cooked (first col = 37) | alice/post |
| postgres | public.posts.raw (first col = 38) | alice/reply |
| postgres | public.posts.cooked (first col = 38) | alice/reply |
| postgres | public.posts.raw (first col = 39) | alice/pm |
| postgres | public.posts.cooked (first col = 39) | alice/pm |
| postgres | public.post_search_data.search_data (first col = 37) | alice/post |
| postgres | public.post_search_data.raw_data (first col = 37) | alice/post |
| postgres | public.post_search_data.search_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.raw_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.search_data (first col = 39) | alice/pm |
| postgres | public.post_search_data.raw_data (first col = 39) | alice/pm |
| postgres | public.topic_search_data.raw_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.search_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.raw_data (first col = 29) | alice/pm |
| postgres | public.topic_search_data.search_data (first col = 29) | alice/pm |
| logs | file: /src/log/development.log | alice/profile |
| logs | file: /src/log/development.log | alice/post |
| logs | file: /src/log/development.log | alice/reply |
| logs | file: /src/log/development.log | alice/pm |
| logs | file: /src/log/development.log | alice/upload |

## Traces of `alice` still found: 3_after_background_jobs

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 29) | alice/pm |
| postgres | public.topics.excerpt (first col = 28) | alice/post |
| postgres | public.uploads.original_filename (first col = 11) | alice/upload |
| postgres | public.posts.raw (first col = 37) | alice/post |
| postgres | public.posts.cooked (first col = 37) | alice/post |
| postgres | public.posts.raw (first col = 38) | alice/reply |
| postgres | public.posts.cooked (first col = 38) | alice/reply |
| postgres | public.posts.raw (first col = 39) | alice/pm |
| postgres | public.posts.cooked (first col = 39) | alice/pm |
| postgres | public.post_search_data.search_data (first col = 37) | alice/post |
| postgres | public.post_search_data.raw_data (first col = 37) | alice/post |
| postgres | public.post_search_data.search_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.raw_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.search_data (first col = 39) | alice/pm |
| postgres | public.post_search_data.raw_data (first col = 39) | alice/pm |
| postgres | public.topic_search_data.raw_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.search_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.raw_data (first col = 29) | alice/pm |
| postgres | public.topic_search_data.search_data (first col = 29) | alice/pm |
| logs | file: /src/log/development.log | alice/profile |
| logs | file: /src/log/development.log | alice/post |
| logs | file: /src/log/development.log | alice/reply |
| logs | file: /src/log/development.log | alice/pm |
| logs | file: /src/log/development.log | alice/upload |

## Traces of `alice` still found: 4_after_restart

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 29) | alice/pm |
| postgres | public.topics.excerpt (first col = 28) | alice/post |
| postgres | public.uploads.original_filename (first col = 11) | alice/upload |
| postgres | public.posts.raw (first col = 37) | alice/post |
| postgres | public.posts.cooked (first col = 37) | alice/post |
| postgres | public.posts.raw (first col = 38) | alice/reply |
| postgres | public.posts.cooked (first col = 38) | alice/reply |
| postgres | public.posts.raw (first col = 39) | alice/pm |
| postgres | public.posts.cooked (first col = 39) | alice/pm |
| postgres | public.post_search_data.search_data (first col = 37) | alice/post |
| postgres | public.post_search_data.raw_data (first col = 37) | alice/post |
| postgres | public.post_search_data.search_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.raw_data (first col = 38) | alice/reply |
| postgres | public.post_search_data.search_data (first col = 39) | alice/pm |
| postgres | public.post_search_data.raw_data (first col = 39) | alice/pm |
| postgres | public.topic_search_data.raw_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.search_data (first col = 28) | alice/post |
| postgres | public.topic_search_data.raw_data (first col = 29) | alice/pm |
| postgres | public.topic_search_data.search_data (first col = 29) | alice/pm |
| logs | file: /src/log/development.log | alice/profile |
| logs | file: /src/log/development.log | alice/post |
| logs | file: /src/log/development.log | alice/reply |
| logs | file: /src/log/development.log | alice/pm |
| logs | file: /src/log/development.log | alice/upload |
