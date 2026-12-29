"""GitHub API access through the Sprites connector gateway.

Every request goes to ``gateway_base_url + path`` with NO Authorization
header. The gateway attaches the OAuth credential stored in the
organization. If you are reading this code looking for the token:
there isn't one, and that is the point.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request


class GitHubGatewayError(RuntimeError):
    pass


def build_request(gateway_base_url: str, path: str) -> urllib.request.Request:
    url = gateway_base_url.rstrip("/") + "/" + path.lstrip("/")
    return urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "jaga-hackmas-agent",
            # Deliberately no Authorization header. See module docstring.
        },
        method="GET",
    )


class GitHubClient:
    def __init__(self, gateway_base_url: str, timeout: float = 10.0):
        self.gateway_base_url = gateway_base_url
        self.timeout = timeout

    def get(self, path: str):
        req = build_request(self.gateway_base_url, path)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise GitHubGatewayError(f"GitHub gateway request failed: {path}") from exc

    def snapshot(self) -> dict:
        """The three reads Jaga needs for a morning patrol."""
        user = self.get("/user")
        notifications = self.get("/notifications?all=false&per_page=50")
        repos = self.get("/user/repos?sort=updated&per_page=30")
        return {
            "user": {"login": user.get("login"), "name": user.get("name")},
            "notifications": notifications if isinstance(notifications, list) else [],
            "repos": repos if isinstance(repos, list) else [],
        }
