"""Clearly-labelled demo snapshot.

Used whenever the GitHub connector is not reachable (local run, CI,
judges without a Sprite). The UI always badges demo mode — Jaga never
passes fixture data off as your real GitHub.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _iso(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


def demo_snapshot() -> dict:
    return {
        "user": {"login": "demo-builder", "name": "Demo Builder"},
        "notifications": [
            {
                "id": "1",
                "reason": "review_requested",
                "unread": True,
                "updated_at": _iso(0.2),
                "subject": {
                    "title": "Fix checkout retry loop",
                    "type": "PullRequest",
                    "url": "https://api.github.com/repos/demo/shop/pulls/42",
                },
                "repository": {"full_name": "demo/shop"},
            },
            {
                "id": "2",
                "reason": "mention",
                "unread": True,
                "updated_at": _iso(1.5),
                "subject": {
                    "title": "Deploy window moved to Friday?",
                    "type": "Issue",
                    "url": "https://api.github.com/repos/demo/infra/issues/7",
                },
                "repository": {"full_name": "demo/infra"},
            },
            {
                "id": "3",
                "reason": "assign",
                "unread": True,
                "updated_at": _iso(4),
                "subject": {
                    "title": "Add rate-limit headers to public API",
                    "type": "Issue",
                    "url": "https://api.github.com/repos/demo/api/issues/19",
                },
                "repository": {"full_name": "demo/api"},
            },
            {
                "id": "4",
                "reason": "comment",
                "unread": True,
                "updated_at": _iso(0.5),
                "subject": {
                    "title": "New landing copy draft",
                    "type": "PullRequest",
                    "url": "https://api.github.com/repos/demo/site/pulls/11",
                },
                "repository": {"full_name": "demo/site"},
            },
            {
                "id": "5",
                "reason": "subscribed",
                "unread": True,
                "updated_at": _iso(9),
                "subject": {
                    "title": "Weekly dependency digest",
                    "type": "Issue",
                    "url": "https://api.github.com/repos/demo/api/issues/3",
                },
                "repository": {"full_name": "demo/api"},
            },
        ],
        "repos": [
            {
                "full_name": "demo/shop",
                "pushed_at": _iso(0.3),
                "open_issues_count": 6,
                "stargazers_count": 12,
            },
            {
                "full_name": "demo/api",
                "pushed_at": _iso(2),
                "open_issues_count": 14,
                "stargazers_count": 40,
            },
            {
                "full_name": "demo/old-experiment",
                "pushed_at": _iso(74),
                "open_issues_count": 2,
                "stargazers_count": 3,
            },
            {
                "full_name": "demo/dotfiles",
                "pushed_at": _iso(45),
                "open_issues_count": 0,
                "stargazers_count": 1,
            },
        ],
    }
