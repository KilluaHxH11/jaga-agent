"""Deterministic triage: the part of Jaga that never hallucinates.

Every notification gets a score and, more importantly, the reasons
behind it. A personal agent you cannot audit is just a notification
with confidence. Scoring is plain rules over fields GitHub already
gives us: why you were notified, what kind of thread it is, and how
long it has been waiting.
"""

from __future__ import annotations

from datetime import datetime, timezone

REASON_POINTS = {
    "review_requested": 50,  # someone is blocked on you
    "mention": 40,           # a human said your name
    "assign": 35,            # explicitly yours
    "author": 20,            # your thread moved
    "comment": 15,
    "state_change": 10,
    "subscribed": 5,
    "ci_activity": 5,
}

REASON_LABEL = {
    "review_requested": "review requested — someone is blocked on you",
    "mention": "you were mentioned",
    "assign": "assigned to you",
    "author": "your own thread updated",
    "comment": "new comment",
    "state_change": "state changed",
    "subscribed": "you subscribe to this repo",
    "ci_activity": "CI activity",
}


def _age_days(iso: str | None, now: datetime) -> float:
    if not iso:
        return 0.0
    try:
        dt = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
    except ValueError:
        return 0.0
    return max(0.0, (now - dt).total_seconds() / 86400)


def score_notification(n: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    reason = n.get("reason") or "subscribed"
    subject = n.get("subject") or {}
    repo = (n.get("repository") or {}).get("full_name") or "unknown/repo"
    age = _age_days(n.get("updated_at"), now)

    points = REASON_POINTS.get(reason, 5)
    why = [REASON_LABEL.get(reason, reason)]
    if subject.get("type") == "PullRequest":
        points += 10
        why.append("pull request")
    if age >= 3:
        points += 15
        why.append(f"waiting {age:.0f} days")
    elif age >= 1:
        points += 8
        why.append(f"waiting {age:.1f} days")
    elif age < 0.25:
        points += 5
        why.append("fresh today")

    bucket = "now" if points >= 55 else "today" if points >= 30 else "later"
    return {
        "id": str(n.get("id") or ""),
        "title": subject.get("title") or "(untitled)",
        "type": subject.get("type") or "Thread",
        "repo": repo,
        "reason": reason,
        "age_days": round(age, 2),
        "score": points,
        "bucket": bucket,
        "why": why,
    }


def triage(snapshot: dict, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    scored = [score_notification(n, now) for n in snapshot.get("notifications", [])]
    # Dedupe identical threads, keep the highest score.
    best: dict[tuple, dict] = {}
    for item in scored:
        key = (item["repo"], item["title"])
        if key not in best or item["score"] > best[key]["score"]:
            best[key] = item
    return sorted(best.values(), key=lambda i: (-i["score"], i["age_days"]))


def stale_repos(snapshot: dict, days: int = 30, now: datetime | None = None) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    out = []
    for repo in snapshot.get("repos", []):
        age = _age_days(repo.get("pushed_at"), now)
        if age >= days:
            out.append(
                {
                    "full_name": repo.get("full_name"),
                    "days_since_push": round(age),
                    "open_issues": repo.get("open_issues_count", 0),
                }
            )
    return sorted(out, key=lambda r: -r["days_since_push"])


def briefing(snapshot: dict, tasks: list[dict] | None = None, demo: bool = False) -> dict:
    items = triage(snapshot)
    stale = stale_repos(snapshot)
    tasks = tasks or []
    open_tasks = [t for t in tasks if not t.get("done")]
    top = items[0] if items else None

    if top:
        next_move = (
            f"Start with “{top['title']}” in {top['repo']} "
            f"({'; '.join(top['why'])}). One 25-minute block, then re-patrol."
        )
    elif open_tasks:
        next_move = f"GitHub is quiet. Do your own task: “{open_tasks[0]['title']}”."
    else:
        next_move = "GitHub is quiet and no personal tasks are open. Ship something new."

    return {
        "demo": demo,
        "user": snapshot.get("user", {}),
        "counts": {
            "now": sum(1 for i in items if i["bucket"] == "now"),
            "today": sum(1 for i in items if i["bucket"] == "today"),
            "later": sum(1 for i in items if i["bucket"] == "later"),
            "stale_repos": len(stale),
            "open_tasks": len(open_tasks),
        },
        "next_move": next_move,
        "items": items,
        "stale_repos": stale,
        "tasks": tasks,
    }


def answer(question: str, brief: dict) -> str:
    """Rule-based Q&A over the briefing. No model key, no guessing."""
    q = question.lower()
    items = brief["items"]
    if any(w in q for w in ("first", "start", "prioriti", "next", "dulu", "mulai")):
        return brief["next_move"]
    if any(w in q for w in ("stale", "old", "quiet", "lama", "sepi")):
        if not brief["stale_repos"]:
            return "No repo has been quiet for 30+ days. Everything is warm."
        names = ", ".join(
            f"{r['full_name']} ({r['days_since_push']}d)" for r in brief["stale_repos"]
        )
        return f"Quiet repos: {names}. Archive, revive, or let them rest — your call."
    if any(w in q for w in ("review", "blocked", "pr", "pull")):
        reviews = [i for i in items if i["reason"] == "review_requested"]
        if not reviews:
            return "Nobody is waiting on your review right now."
        return "Waiting on your review: " + "; ".join(
            f"“{i['title']}” ({i['repo']})" for i in reviews
        )
    if any(w in q for w in ("task", "todo", "tugas")):
        open_tasks = [t for t in brief["tasks"] if not t.get("done")]
        if not open_tasks:
            return "No open personal tasks. Add one below and Jaga will guard it."
        return "Open tasks: " + "; ".join(t["title"] for t in open_tasks)
    c = brief["counts"]
    return (
        f"Patrol summary: {c['now']} now, {c['today']} today, {c['later']} later, "
        f"{c['stale_repos']} quiet repos, {c['open_tasks']} open tasks. "
        + brief["next_move"]
    )
