# Features

## Local Development Login

The login button calls `POST /api/auth/login` and receives a local token. This replaces real SKKU SSO for the current public project scope.

Default sample account:

```json
{
  "student_id": "2026000000",
  "name": "Local Student",
  "college": "소프트웨어융합대학",
  "department": "소프트웨어학과"
}
```

## Notice Crawling

The backend crawls configured SKKU notice sources from `backend/app/seed_data.py`. Crawling runs in the background after the backend starts when `CRAWLER_ENABLED=true`.

Manual crawl endpoints are also available:

```text
GET  /api/crawl/status
POST /api/crawl/run
POST /api/crawl/rebuild
```

`/api/crawl/rebuild` clears local notice-related state and rebuilds notices from configured sources.

## AI Summary and Tags

When a crawled notice is saved, the backend generates:

- structured AI summary
- notice tags
- local duplicate metadata

The summary prompt lives at:

```text
ai/skku_sns_ai/prompts/notice_summary.md
```

The UI displays summaries as structured fields such as `핵심`, `대상`, `신청기간`, `지원방법`, and `유의`. If a date or deadline is not clearly present, the system should avoid inventing one.

## Personalized Feed Filters

The home feed supports these filters:

- `전체`: all notices in the local backend cache
- `구독게시판+관심태그`: notices that match both subscribed board and subscribed tag
- `구독게시판`: notices from subscribed boards
- `관심태그`: notices containing subscribed tags
- `마감 임박`: notices whose deadline is within the near deadline window
- `읽지 않음`: notices not yet opened by the user

Home, search, and saved notice screens also support posted-date range filters.

## View-Level Deduplication

Stored notices remain source-specific. This is important because the same notice can appear in multiple departments, and users may filter by source.

Duplicate removal happens only when building a result view:

- home feed
- search results
- saved notices

If duplicates appear in the current result set, the service keeps one representative. Notices from the user's subscribed sources are preferred.

## Search

Search checks:

- title
- original content
- tags
- source name

It supports plain terms and simple advanced operators:

```text
#AI & !장학금
취업 | 인턴
```

Search results can be filtered by source, deadline existence, and posted-date range.

## Bookmarks and Deadline Alerts

Users can save notices and enable deadline alerts for notices with a clear deadline. Saved notices are stored locally in JSON.

Deadline alert creation is intentionally rejected when a notice has no recognized deadline.

## Notifications

Notifications are generated for:

- new notices matching interest tags
- deadline reminders for saved notices

The notification list supports:

- mark as read
- delete one notification
- delete all read notifications
- delete all notifications

## Notice Detail

The detail screen shows:

- source and posted date
- title
- deadline when available
- AI structured summary
- crawled original content
- original page link
- bookmark and deadline alert actions

When original HTML is available, the UI preserves more of the source page structure than plain text.
