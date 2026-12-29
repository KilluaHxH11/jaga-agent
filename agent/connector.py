"""Sprites connector discovery.

Jaga never holds a GitHub token. Inside a Sprite it asks the platform
what it may reach:

    sprite-env connectors find github

Output is JSON by default; there is no --json flag (passing one is
treated as a second query argument and fails).

If the match is ``connected``, the response carries a
``gateway_base_url``. Calls to that URL need no Authorization header —
the Sprites gateway identifies the calling Sprite, checks the access
policy, and attaches the stored OAuth credential itself.

Outside a Sprite (local dev, CI, this demo) discovery simply reports
"unavailable" and the agent falls back to clearly-labelled demo data.
No credential is read from the environment, ever. The only override is
``GITHUB_GATEWAY_URL`` — a URL, not a secret.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class ConnectorStatus:
    match: str  # connected | restricted | available | none | unavailable
    gateway_base_url: str | None = None
    next_step: str | None = None
    source: str = "discovery"

    @property
    def usable(self) -> bool:
        return self.match == "connected" and bool(self.gateway_base_url)

    def public(self) -> dict:
        """Status safe to show in the UI (gateway URL kept private)."""
        return {
            "match": self.match,
            "usable": self.usable,
            "next_step": self.next_step,
            "source": self.source,
        }


def parse_discovery(payload: dict) -> ConnectorStatus:
    """Parse `sprite-env connectors find github` output."""
    match = str(payload.get("match") or "none")
    connector = payload.get("connector") or {}
    gateway = connector.get("gateway_base_url") or payload.get("gateway_base_url")
    next_step = payload.get("next_step") or connector.get("next_step")
    if match == "connected" and not gateway:
        # Connected but no URL handed over: treat as not usable rather
        # than guessing a gateway address.
        return ConnectorStatus(
            match="restricted",
            next_step=next_step or "Connector found but no gateway URL was provided.",
        )
    return ConnectorStatus(match=match, gateway_base_url=gateway, next_step=next_step)


def discover_github(timeout: float = 5.0) -> ConnectorStatus:
    override = os.environ.get("GITHUB_GATEWAY_URL", "").strip()
    if override:
        return ConnectorStatus(
            match="connected", gateway_base_url=override.rstrip("/"), source="env-url"
        )

    exe = shutil.which("sprite-env")
    if not exe:
        return ConnectorStatus(
            match="unavailable",
            next_step=(
                "Not running inside a Sprite (no sprite-env). "
                "Showing demo data; on a Sprite, Jaga discovers the "
                "GitHub connector automatically."
            ),
        )
    try:
        proc = subprocess.run(
            [exe, "connectors", "find", "github"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        payload = json.loads(proc.stdout)
    except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
        return ConnectorStatus(
            match="unavailable",
            next_step="Connector discovery failed; showing demo data.",
        )
    return parse_discovery(payload)
