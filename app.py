#!/usr/bin/env python3
"""Jaga — your personal GitHub ronda agent, living on a Fly.io Sprite.

Run it:
    python3 app.py                 # web UI on :8080
    python3 app.py --briefing      # print the patrol briefing and exit
    python3 app.py --demo          # force demo data

On a Sprite, Jaga discovers the GitHub connector by itself
(`sprite-env connectors find github`) and calls GitHub through the
gateway. It never sees, stores, or asks for a token.
"""

from __future__ import annotations

import argparse
import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent import store
from agent.connector import discover_github
from agent.demo_data import demo_snapshot
from agent.github_client import GitHubClient, GitHubGatewayError
from agent.triage import answer, briefing

FORCE_DEMO = False


def get_briefing() -> tuple[dict, dict]:
    """Return (briefing, connector_status_public)."""
    status = discover_github()
    if not FORCE_DEMO and status.usable:
        try:
            snapshot = GitHubClient(status.gateway_base_url).snapshot()
            return briefing(snapshot, store.list_tasks(), demo=False), status.public()
        except GitHubGatewayError:
            status.next_step = (
                "GitHub connector found but the gateway call failed; "
                "showing demo data. Check the connector's allowed paths."
            )
    return briefing(demo_snapshot(), store.list_tasks(), demo=True), status.public()


def briefing_text(brief: dict, status: dict) -> str:
    lines = [
        "🛡️  JAGA — GitHub patrol briefing" + ("  [DEMO DATA]" if brief["demo"] else ""),
        f"Connector: {status['match']}"
        + (f" — {status['next_step']}" if status.get("next_step") else ""),
        "",
        f"Next move: {brief['next_move']}",
        "",
    ]
    for bucket, label in (("now", "🔴 NOW"), ("today", "🟡 TODAY"), ("later", "⚪ LATER")):
        rows = [i for i in brief["items"] if i["bucket"] == bucket]
        if rows:
            lines.append(label)
            for i in rows:
                lines.append(
                    f"  [{i['score']}] {i['title']} — {i['repo']} "
                    f"({'; '.join(i['why'])})"
                )
            lines.append("")
    if brief["stale_repos"]:
        lines.append("🌙 Quiet repos (30+ days):")
        for r in brief["stale_repos"]:
            lines.append(f"  {r['full_name']} — {r['days_since_push']}d, {r['open_issues']} open issues")
        lines.append("")
    open_tasks = [t for t in brief["tasks"] if not t["done"]]
    if open_tasks:
        lines.append("📌 Your tasks:")
        lines += [f"  - {t['title']}" for t in open_tasks]
    return "\n".join(lines)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Jaga — GitHub patrol agent</title>
<style>
 body{font-family:system-ui,sans-serif;background:#0d1117;color:#e6edf3;margin:0;padding:24px}
 main{max-width:820px;margin:auto}
 h1{margin-bottom:4px}.sub{color:#8b949e;margin-top:0}
 .card{background:#161b22;border:1px solid #30363d;border-radius:12px;padding:16px;margin:14px 0}
 .badge{display:inline-block;padding:2px 10px;border-radius:99px;font-size:12px;background:#8957e5;color:#fff}
 .demo{background:#d29922;color:#111}
 .now{border-left:4px solid #f85149}.today{border-left:4px solid #d29922}.later{border-left:4px solid #8b949e}
 .why{color:#8b949e;font-size:13px}.score{float:right;color:#8b949e}
 input,button{padding:10px;border-radius:8px;border:1px solid #30363d;background:#0d1117;color:#e6edf3}
 button{background:#238636;border-color:#238636;cursor:pointer}
 .row{display:flex;gap:8px}.row input{flex:1}
</style></head><body><main>
<h1>🛡️ Jaga</h1>
<p class="sub">Your personal GitHub ronda agent — it patrols so you don't doomscroll notifications.
@@BADGES@@</p>
<div class="card"><strong>Next move</strong><p>@@NEXT_MOVE@@</p>
<p class="why">@@COUNTS@@</p></div>
@@ITEMS@@
<div class="card"><strong>🌙 Quiet repos</strong>@@STALE@@</div>
<div class="card"><strong>📌 Your tasks</strong>@@TASKS@@
<form class="row" onsubmit="return addTask(event)">
<input id="task" placeholder="Add a personal task Jaga should guard…" maxlength="200">
<button>Add</button></form></div>
<div class="card"><strong>Ask Jaga</strong>
<form class="row" onsubmit="return ask(event)">
<input id="q" placeholder="What should I do first? / Any stale repos? / Who is blocked on me?">
<button>Ask</button></form><p id="a" class="why"></p></div>
<p class="why">Connector: @@CONNECTOR@@. Jaga holds no GitHub token — the Sprites
gateway attaches the credential stored in your organization.</p>
<script>
async function addTask(e){{e.preventDefault();
 await fetch('/api/tasks',{{method:'POST',headers:{{'Content-Type':'application/json'}},
 body:JSON.stringify({{title:document.getElementById('task').value}})}});
 location.reload();return false}}
async function toggle(id){{await fetch('/api/tasks/'+id+'/toggle',{{method:'POST'}});location.reload()}}
async function ask(e){{e.preventDefault();
 const r=await fetch('/api/ask',{{method:'POST',headers:{{'Content-Type':'application/json'}},
 body:JSON.stringify({{question:document.getElementById('q').value}})}});
 document.getElementById('a').textContent=(await r.json()).answer;return false}}
</script></main></body></html>"""


def render(brief: dict, status: dict) -> str:
    esc = html.escape
    badges = '<span class="badge">GitHub connector</span> '
    if brief["demo"]:
        badges += '<span class="badge demo">DEMO DATA</span>'
    items = ""
    for i in brief["items"]:
        items += (
            f'<div class="card {i["bucket"]}"><span class="score">{i["score"]}</span>'
            f"<strong>{esc(i['title'])}</strong><br>"
            f'<span class="why">{esc(i["repo"])} · {esc(i["type"])} · '
            f'{esc("; ".join(i["why"]))}</span></div>'
        )
    stale = "".join(
        f"<p>{esc(r['full_name'])} — {r['days_since_push']}d quiet, "
        f"{r['open_issues']} open issues</p>"
        for r in brief["stale_repos"]
    ) or "<p class='why'>None. Everything is warm.</p>"
    tasks = "".join(
        f'<p><label><input type="checkbox" {"checked" if t["done"] else ""} '
        f'onclick="toggle(\'{t["id"]}\')"> {esc(t["title"])}</label></p>'
        for t in brief["tasks"]
    ) or "<p class='why'>No tasks yet.</p>"
    c = brief["counts"]
    page = PAGE
    for key, value in {
        "BADGES": badges,
        "NEXT_MOVE": esc(brief["next_move"]),
        "COUNTS": f"{c['now']} now · {c['today']} today · {c['later']} later · "
        f"{c['stale_repos']} quiet repos · {c['open_tasks']} open tasks",
        "ITEMS": items or '<div class="card">No notifications. Patrol is calm.</div>',
        "STALE": stale,
        "TASKS": tasks,
        "CONNECTOR": esc(status["match"])
        + (f" — {esc(status['next_step'])}" if status.get("next_step") else ""),
    }.items():
        page = page.replace(f"@@{key}@@", value)
    return page


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return {}

    def do_GET(self) -> None:  # noqa: N802
        brief, status = get_briefing()
        if self.path == "/":
            self._send(200, render(brief, status).encode(), "text/html; charset=utf-8")
        elif self.path == "/api/briefing":
            self._json(200, {"briefing": brief, "connector": status})
        elif self.path == "/api/health":
            self._json(200, {"ok": True, "connector": status["match"], "demo": brief["demo"]})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path == "/api/tasks":
            try:
                self._json(201, store.add_task(str(self._body().get("title", ""))))
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
        elif self.path.startswith("/api/tasks/") and self.path.endswith("/toggle"):
            task = store.toggle_task(self.path.split("/")[3])
            self._json(200 if task else 404, task or {"error": "not found"})
        elif self.path == "/api/ask":
            brief, _ = get_briefing()
            self._json(200, {"answer": answer(str(self._body().get("question", "")), brief)})
        else:
            self._json(404, {"error": "not found"})

    def log_message(self, *args) -> None:  # keep the patrol quiet
        pass


def main() -> None:
    global FORCE_DEMO
    parser = argparse.ArgumentParser(description="Jaga — GitHub patrol agent")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--demo", action="store_true", help="force demo data")
    parser.add_argument("--briefing", action="store_true", help="print briefing, exit")
    args = parser.parse_args()
    FORCE_DEMO = args.demo
    if args.briefing:
        brief, status = get_briefing()
        print(briefing_text(brief, status))
        return
    print(f"Jaga patrolling on http://localhost:{args.port}")
    ThreadingHTTPServer(("0.0.0.0", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
