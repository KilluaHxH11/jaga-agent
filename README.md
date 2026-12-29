# 🛡️ Jaga — your personal GitHub ronda agent

> *Ronda* (Indonesian): the neighbourhood night patrol. Jaga does that
> for your GitHub, so your morning starts with one clear move instead
> of a notification doomscroll.

Built for **Fly.io Hack-mas 2026** (Dec 26, 2026 – Jan 1, 2027).
Jaga is a personal agent that **lives on a Fly.io Sprite** and uses the
**GitHub connector** — without ever holding a GitHub token.

## What it does

Every patrol, Jaga reads your GitHub notifications and repos and gives you:

- **One next move** — the single thing to do first, with the reason.
- **Now / Today / Later triage** — every thread scored by *why* you were
  notified (review requested > mention > assigned > …), thread type, and
  how long it has been waiting. Every score shows its reasons; nothing
  is a black box.
- **Quiet-repo radar** — repos untouched for 30+ days, with open-issue
  counts, so old projects get archived, revived, or consciously rested.
- **Personal tasks** — your own to-dos, stored on the Sprite's persistent
  disk and folded into the briefing when GitHub is quiet.
- **Ask Jaga** — plain questions ("What should I do first?", "Who is
  blocked on me?", "Any stale repos?") answered deterministically from
  the briefing. No model key required, no hallucinated priorities.

## The connector (the Hack-mas requirement)

Jaga contains **no credential** and reads none from the environment —
there is a unit test that enforces this. Instead, inside the Sprite it
discovers what the platform allows it to reach:

```bash
sprite-env connectors find github
```

- `match: connected` → Jaga calls `connector.gateway_base_url + path`
  (`/user`, `/notifications`, `/user/repos`) with **no Authorization
  header**. The Sprites gateway identifies the calling Sprite, checks
  the access policy, and attaches the OAuth credential stored in your
  organization. The token never enters the Sprite.
- `match: restricted / available / none` → the UI shows the discovery
  `next_step` (who must grant what) instead of failing silently.
- Outside a Sprite → clearly badged **demo data**, so judges and local
  runs see the full experience without any account.

Grant access in the Fly.io dashboard: organization → **Connectors** →
GitHub → set **Sprite access** (name prefix `jaga` works), then Save.

## Run it

Zero dependencies — Python 3.10+ standard library only.

```bash
python3 app.py --demo        # web UI at http://localhost:8080 (demo data)
python3 app.py --briefing    # print the patrol briefing in your terminal
python3 app.py               # on a Sprite: real GitHub via the connector
python3 -m unittest discover -s tests   # 9 tests
```

## Run it on a Sprite

```bash
# 1. Create the Sprite (from your machine, flyctl installed)
fly sprites create -o YOUR_ORG jaga-agent

# 2. Inside the Sprite: clone this repo, then
python3 app.py --port 8080
```

Then grant the GitHub connector to Sprites whose name starts with
`jaga` (dashboard → Connectors → GitHub → Sprite access) and refresh —
the DEMO DATA badge disappears and the patrol is yours.

## API

| Route | What |
|---|---|
| `GET /` | Patrol UI |
| `GET /api/briefing` | Briefing + connector status (gateway URL never exposed) |
| `GET /api/health` | Liveness, connector match, demo flag |
| `POST /api/tasks` | Add a personal task `{"title": "…"}` |
| `POST /api/tasks/<id>/toggle` | Complete / reopen a task |
| `POST /api/ask` | Ask Jaga `{"question": "…"}` |

## Design choices

- **Deterministic first.** Triage is auditable rules over fields GitHub
  already provides. An agent that invents your priorities is worse than
  the notification list it replaces.
- **No token, ever.** The connector model is the security story: revoke
  the Sprite's access in the dashboard and Jaga is blind instantly.
- **Honest demo mode.** Fixture data is always badged; Jaga never
  presents demo numbers as your real GitHub.
- **Stdlib only.** It runs anywhere a Sprite runs, with nothing to
  install and nothing to break at 3 a.m.

## Layout

```
app.py                  web UI + API + CLI briefing
agent/connector.py      sprite-env discovery (no credentials)
agent/github_client.py  gateway calls, no Authorization header
agent/triage.py         scoring, briefing, rule-based Q&A
agent/store.py          personal tasks on the Sprite's disk
agent/demo_data.py      badged fixture snapshot
tests/test_jaga.py      triage, discovery, no-token guarantees
SUBMISSION.md           demo script + submission copy
```

MIT licensed. Built during Hack-mas; may your reviews be unblocked. 🎄
