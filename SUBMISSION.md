# Hack-mas submission pack — Jaga

Deadline: **before midnight PST, Friday Jan 1, 2027**
(= Saturday Jan 2, 2027, 15:00 WIB). Submit: link to code + demo +
short description. Share the demo on X/Bluesky/LinkedIn/Reddit and tag
@flydotio.

## Short description (paste into the submission form)

Jaga is a personal GitHub ronda (patrol) agent that lives on a Fly.io
Sprite. It discovers the GitHub connector with
`sprite-env connectors find github`, then reads notifications and repos
through the Sprites gateway — it never holds a token. Each patrol it
triages every thread into Now / Today / Later with auditable reasons,
flags repos quiet for 30+ days, guards your personal tasks on the
Sprite's persistent disk, and ends with one concrete next move.
Ask it "who is blocked on me?" and it answers from the briefing.
Zero dependencies, Python stdlib only, honest badged demo mode when no
connector is reachable.

## X post (copy-ready, fits non-Premium)

Built Jaga for @flydotio Hack-mas 🎄 A personal agent on a Sprite that patrols my GitHub via the GitHub connector — no token in the Sprite, ever. It triages notifications into Now/Today/Later and gives me one next move. Demo + code below 👇

## 60-second demo script

1. **(0:00)** "This is Jaga, my personal agent. It lives on a Fly.io
   Sprite and patrols my GitHub so I don't doomscroll notifications."
2. **(0:10)** Show the briefing: one **Next move** at the top —
   "review requested, someone is blocked on you." Point at the reasons
   under each thread: every score explains itself.
3. **(0:25)** Scroll Now / Today / Later, then the quiet-repo radar:
   "this repo has slept 74 days — archive or revive?"
4. **(0:35)** Add a personal task live; ask Jaga *"Who is blocked on
   me?"* and show the answer.
5. **(0:45)** The connector shot: run
   `sprite-env connectors find github` in the Sprite, show
   `match: connected`, then show the code — gateway URL, **no
   Authorization header, no token anywhere**. "Revoke the Sprite in
   the dashboard and Jaga is blind instantly."
6. **(0:55)** "Jaga. Built for Hack-mas. May your reviews be
   unblocked." 🎄

## Pre-submit checklist

- [ ] Repo pushed to GitHub (public), README renders, no secrets in history
- [ ] Sprite created, GitHub connector granted to it (prefix `jaga`)
- [ ] Live run shows real data (no DEMO DATA badge) — screenshot it
- [ ] Demo video recorded (script above) or live URL ready
- [ ] X post published tagging @flydotio with code + demo links
- [ ] Submission form sent before midnight PST Jan 1 (15:00 WIB Jan 2)
