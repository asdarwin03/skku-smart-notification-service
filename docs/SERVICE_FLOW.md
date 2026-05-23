# Service Flow

This document describes the runtime flow from crawling to frontend display.

## 1. Backend Startup

1. `scripts/run-backend.ps1` loads `.env`.
2. FastAPI starts `app.main`.
3. `repository.initialize_state()` loads existing JSON data or creates the public sample user.
4. The app lifespan calls `crawl_runner.start_scheduler()`.
5. If crawling is enabled, a daemon thread starts the background crawl loop.

## 2. Scheduled Crawling

1. `crawl_runner.run_crawl_once()` reads configured sources from `repository.list_sources()`.
2. `CrawlerService` fetches each source list page.
3. The crawler extracts notice links and opens detail pages.
4. Detail pages are parsed into `CrawledNotice` objects.
5. Parsed notices are passed to `repository.upsert_crawled_notices()`.

The frontend does not trigger crawling when the user changes screens. It only requests the backend's current stored state.

## 3. Notice Insert or Update

For each crawled notice:

1. The repository converts `CrawledNotice` into `Notice`.
2. AI summary and tags are generated.
3. Exact duplicates are detected by source URL or dedup hash.
4. Similar duplicate checks are limited to the same source.
5. New or updated notices are written to `backend/storage/notices.json`.
6. Matching new-notice notifications are generated.

Cross-source duplicates are kept in storage so source-specific filters remain accurate.

## 4. Feed Display

1. The frontend calls `GET /api/notices`.
2. `notice_service.list_feed()` filters notices by selected feed mode.
3. Expired notices are hidden unless the user setting allows them.
4. Posted-date filtering is applied when provided.
5. Notices are converted into `NoticeView`.
6. The result is sorted by posted date.
7. `dedupe_view.dedupe_notice_views()` removes duplicates inside the current result.
8. The frontend renders the final list.

## 5. Search Display

1. The frontend calls `GET /api/search?q=...`.
2. `search_service.search()` normalizes the query.
3. Search checks title, content, tags, and source name.
4. Optional source, deadline, and posted-date filters are applied.
5. Results are scored and sorted.
6. View-level deduplication removes repeated notices without changing storage.

## 6. Saved Notices

1. The user toggles a bookmark through `POST /api/notices/{notice_id}/bookmark`.
2. Bookmarks are saved to `backend/storage/bookmarks.json`.
3. `GET /api/bookmarks` returns saved notices.
4. Posted-date filtering and view-level deduplication are applied before display.

## 7. Notifications

1. New notice notifications are created when stored notices match notification tags.
2. Deadline reminders are created for bookmarked notices with deadlines in the near-deadline window.
3. The frontend calls `GET /api/notifications`.
4. The user can mark, delete one, delete read notifications, or delete all notifications.
5. Notification state is persisted to `backend/storage/notifications.json`.

## 8. Profile and Preferences

1. The user chooses subscribed sources and interested tags.
2. The frontend calls profile/settings endpoints.
3. `user_service` updates the local `User`.
4. The user file is persisted to `backend/storage/user.json`.
5. Feed filters and notification generation use the updated preferences.

## 9. Reset and Rebuild

Use `POST /api/crawl/rebuild` when local notice state should be regenerated.

This clears:

- notices
- bookmarks
- notifications
- read state

Then it immediately runs a fresh crawl using configured sources.
