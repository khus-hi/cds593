# Discourse deletion audit: results

Target user: `bob` | mode: `delete_posts`

## Hits per phase (target user's tokens)

| Phase | PostgreSQL | Redis | Logs | Uploads | Total |
|---|---|---|---|---|---|
| 1_before_deletion | 21 | 0 | 5 | 0 | 26 |
| 2_right_after_deletion | 22 | 0 | 5 | 0 | 27 |
| 3_after_background_jobs | 22 | 0 | 5 | 0 | 27 |
| 4_after_restart | 22 | 0 | 5 | 0 | 27 |

## Control: other users' tokens (should NOT disappear)

| Phase | Hits |
|---|---|
| 1_before_deletion | 52 |
| 2_right_after_deletion | 52 |
| 3_after_background_jobs | 52 |
| 4_after_restart | 52 |

If control hits drop to 0, the scanner is broken or the wrong users were deleted; do not trust the table above.

## Traces of `bob` still found: 2_right_after_deletion

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 31) | bob/pm |
| postgres | public.topics.excerpt (first col = 30) | bob/post |
| postgres | public.uploads.original_filename (first col = 12) | bob/upload |
| postgres | public.posts.raw (first col = 41) | bob/post |
| postgres | public.posts.cooked (first col = 41) | bob/post |
| postgres | public.posts.raw (first col = 42) | bob/reply |
| postgres | public.posts.cooked (first col = 42) | bob/reply |
| postgres | public.posts.raw (first col = 43) | bob/pm |
| postgres | public.posts.cooked (first col = 43) | bob/pm |
| postgres | public.post_search_data.search_data (first col = 41) | bob/post |
| postgres | public.post_search_data.raw_data (first col = 41) | bob/post |
| postgres | public.post_search_data.search_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.raw_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.search_data (first col = 43) | bob/pm |
| postgres | public.post_search_data.raw_data (first col = 43) | bob/pm |
| postgres | public.topic_search_data.raw_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.search_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.raw_data (first col = 31) | bob/pm |
| postgres | public.topic_search_data.search_data (first col = 31) | bob/pm |
| postgres | public.user_histories.details (first col = 46) | bob/post |
| postgres | public.user_histories.details (first col = 47) | bob/reply |
| postgres | public.user_histories.details (first col = 48) | bob/pm |
| logs | file: /src/log/development.log | bob/profile |
| logs | file: /src/log/development.log | bob/post |
| logs | file: /src/log/development.log | bob/reply |
| logs | file: /src/log/development.log | bob/pm |
| logs | file: /src/log/development.log | bob/upload |

## Traces of `bob` still found: 3_after_background_jobs

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 31) | bob/pm |
| postgres | public.topics.excerpt (first col = 30) | bob/post |
| postgres | public.uploads.original_filename (first col = 12) | bob/upload |
| postgres | public.posts.raw (first col = 41) | bob/post |
| postgres | public.posts.cooked (first col = 41) | bob/post |
| postgres | public.posts.raw (first col = 42) | bob/reply |
| postgres | public.posts.cooked (first col = 42) | bob/reply |
| postgres | public.posts.raw (first col = 43) | bob/pm |
| postgres | public.posts.cooked (first col = 43) | bob/pm |
| postgres | public.post_search_data.search_data (first col = 41) | bob/post |
| postgres | public.post_search_data.raw_data (first col = 41) | bob/post |
| postgres | public.post_search_data.search_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.raw_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.search_data (first col = 43) | bob/pm |
| postgres | public.post_search_data.raw_data (first col = 43) | bob/pm |
| postgres | public.topic_search_data.raw_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.search_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.raw_data (first col = 31) | bob/pm |
| postgres | public.topic_search_data.search_data (first col = 31) | bob/pm |
| postgres | public.user_histories.details (first col = 46) | bob/post |
| postgres | public.user_histories.details (first col = 47) | bob/reply |
| postgres | public.user_histories.details (first col = 48) | bob/pm |
| logs | file: /src/log/development.log | bob/profile |
| logs | file: /src/log/development.log | bob/post |
| logs | file: /src/log/development.log | bob/reply |
| logs | file: /src/log/development.log | bob/pm |
| logs | file: /src/log/development.log | bob/upload |

## Traces of `bob` still found: 4_after_restart

| Layer | Location | Data type (token) |
|---|---|---|
| postgres | public.topics.excerpt (first col = 31) | bob/pm |
| postgres | public.topics.excerpt (first col = 30) | bob/post |
| postgres | public.uploads.original_filename (first col = 12) | bob/upload |
| postgres | public.posts.raw (first col = 41) | bob/post |
| postgres | public.posts.cooked (first col = 41) | bob/post |
| postgres | public.posts.raw (first col = 42) | bob/reply |
| postgres | public.posts.cooked (first col = 42) | bob/reply |
| postgres | public.posts.raw (first col = 43) | bob/pm |
| postgres | public.posts.cooked (first col = 43) | bob/pm |
| postgres | public.post_search_data.search_data (first col = 41) | bob/post |
| postgres | public.post_search_data.raw_data (first col = 41) | bob/post |
| postgres | public.post_search_data.search_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.raw_data (first col = 42) | bob/reply |
| postgres | public.post_search_data.search_data (first col = 43) | bob/pm |
| postgres | public.post_search_data.raw_data (first col = 43) | bob/pm |
| postgres | public.topic_search_data.raw_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.search_data (first col = 30) | bob/post |
| postgres | public.topic_search_data.raw_data (first col = 31) | bob/pm |
| postgres | public.topic_search_data.search_data (first col = 31) | bob/pm |
| postgres | public.user_histories.details (first col = 46) | bob/post |
| postgres | public.user_histories.details (first col = 47) | bob/reply |
| postgres | public.user_histories.details (first col = 48) | bob/pm |
| logs | file: /src/log/development.log | bob/profile |
| logs | file: /src/log/development.log | bob/post |
| logs | file: /src/log/development.log | bob/reply |
| logs | file: /src/log/development.log | bob/pm |
| logs | file: /src/log/development.log | bob/upload |
