"""Robots.txt-respecting HTTP fetcher for openly licensed Halbi data sources."""

from __future__ import annotations

import time
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path


class RobotsBlockedError(PermissionError):
    """Raised when ``robots.txt`` disallows fetching a target URL."""


class PoliteFetcher:
    """Minimal HTTP fetcher that always checks ``robots.txt`` and rate-limits requests."""

    def __init__(
        self,
        *,
        user_agent: str = "halbi-translate-data-pipeline/0.1 (+https://github.com/halbi-translate)",
        min_delay_seconds: float = 1.5,
        timeout: float = 20.0,
    ) -> None:
        self.user_agent = user_agent
        self.min_delay_seconds = min_delay_seconds
        self.timeout = timeout
        self._robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._last_request_ts = 0.0

    def is_allowed(self, url: str) -> bool:
        """Check whether ``robots.txt`` permits fetching ``url``."""
        parsed = urllib.parse.urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        rp = self._robots_cache.get(origin)
        if rp is None:
            rp = urllib.robotparser.RobotFileParser()
            rp.set_url(f"{origin}/robots.txt")
            try:
                rp.read()
            except Exception:
                # Fail conservatively if robots.txt cannot be reached.
                return False
            self._robots_cache[origin] = rp
        return rp.can_fetch(self.user_agent, url)

    def fetch_to_file(self, url: str, dest: str | Path) -> Path:
        """Fetch ``url`` if allowed by ``robots.txt`` and save to ``dest``."""
        if not self.is_allowed(url):
            raise RobotsBlockedError(f"robots.txt disallows fetching: {url}")

        elapsed = time.monotonic() - self._last_request_ts
        if elapsed < self.min_delay_seconds:
            time.sleep(self.min_delay_seconds - elapsed)

        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
        target = Path(dest)
        target.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = resp.read()
        self._last_request_ts = time.monotonic()
        target.write_bytes(data)
        return target
