"""Tests for the News Sentinel — cached-news hand-off, dedup, resilience.

The Sentinel must consume the news the periodic poll already fetched (never
trigger a second fetch), must not re-emit the same alert on every scan, and
must keep the calendar/blackout path alive when news is missing or its
provider fails.
"""
from __future__ import annotations

import ast
import inspect
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from services.nexus_news import sentinel as sentinel_mod
from services.nexus_news.sentinel import (
    ALERTS_KEY,
    BLACKOUT_KEY,
    LAST_SCAN_KEY,
    scan_once,
)
from shared.models import NewsItem

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime.now(timezone.utc)


@pytest.fixture(autouse=True)
def _reset_sentinel_state():
    """Isolate the module-level dedup table and blackout transition state."""
    sentinel_mod._alerted.clear()
    sentinel_mod._last_blackout_active = None
    yield
    sentinel_mod._alerted.clear()
    sentinel_mod._last_blackout_active = None


class FakeCalendar:
    """Stand-in for CalendarParser.get_events()."""

    def __init__(self, events: list[dict]) -> None:
        self.events = events

    async def get_events(self, hours_ahead: int = 24) -> list[dict]:
        return list(self.events)


def _news(headline: str, ts: datetime | None = None) -> NewsItem:
    return NewsItem(
        headline=headline,
        source="Reuters",
        timestamp=ts or datetime(2026, 11, 15, 12, 0, tzinfo=timezone.utc),
    )


def _high_event(minutes_ahead: int = 10) -> dict:
    return {
        "name": "US CPI (MoM)",
        "impact": "HIGH",
        "currency": "USD",
        "timestamp": (NOW + timedelta(minutes=minutes_ahead)).isoformat(),
    }


async def _stored_alerts(r) -> list[dict]:
    raw = await r.lrange(ALERTS_KEY, 0, -1)
    return [json.loads(entry) for entry in raw]


# ── 1. A new news item becomes an alert ──────────────────────────────────────

class TestNewsToAlert:
    @pytest.mark.asyncio
    async def test_new_news_is_classified_into_alert(self, fake_redis):
        item = _news("FOMC raises interest rate by 50bps")

        result = await scan_once(fake_redis, news_provider=lambda: [item])

        assert result["alerts_added"] == 1
        alerts = await _stored_alerts(fake_redis)
        assert len(alerts) == 1
        assert alerts[0]["impact"] == "HIGH"
        assert alerts[0]["source"] == "news_feed"
        assert "FOMC" in alerts[0]["title"]
        assert alerts[0]["gold_relevant"] is True

    @pytest.mark.asyncio
    async def test_low_impact_irrelevant_news_is_not_alerted(self, fake_redis):
        item = _news("New municipal library opens next month")

        result = await scan_once(fake_redis, news_provider=lambda: [item])

        assert result["alerts_added"] == 0
        assert await _stored_alerts(fake_redis) == []


# ── 2. Cached news is not re-alerted on later scans ──────────────────────────

class TestAlertDedup:
    @pytest.mark.asyncio
    async def test_cached_news_is_not_alerted_on_later_scans(self, fake_redis):
        news = [_news("Fed announces emergency rate cut")]

        first = await scan_once(fake_redis, news_provider=lambda: news)
        second = await scan_once(fake_redis, news_provider=lambda: news)
        third = await scan_once(fake_redis, news_provider=lambda: news)

        assert first["alerts_added"] == 1
        assert second["alerts_added"] == 0
        assert third["alerts_added"] == 0
        assert len(await _stored_alerts(fake_redis)) == 1

    @pytest.mark.asyncio
    async def test_genuinely_new_item_after_cached_one_still_alerts(self, fake_redis):
        news = [_news("Fed announces emergency rate cut")]
        await scan_once(fake_redis, news_provider=lambda: news)

        news = news + [_news("US CPI beats forecast, inflation cools")]
        result = await scan_once(fake_redis, news_provider=lambda: news)

        assert result["alerts_added"] == 1
        assert len(await _stored_alerts(fake_redis)) == 2

    @pytest.mark.asyncio
    async def test_recurring_calendar_event_alerted_once(self, fake_redis):
        cal = FakeCalendar([_high_event()])

        first = await scan_once(fake_redis, calendar=cal)
        second = await scan_once(fake_redis, calendar=cal)

        assert first["alerts_added"] == 1
        assert second["alerts_added"] == 0
        assert len(await _stored_alerts(fake_redis)) == 1
        # blackout itself is re-evaluated every scan, never deduped away
        assert first["blackout"]["active"] is True
        assert second["blackout"]["active"] is True


# ── 3. Calendar/blackout survive missing or failing news ─────────────────────

class TestCalendarResilience:
    @pytest.mark.asyncio
    async def test_calendar_runs_when_news_is_empty(self, fake_redis):
        cal = FakeCalendar([_high_event()])

        result = await scan_once(fake_redis, news_provider=lambda: [], calendar=cal)

        assert result["alerts_added"] == 1
        assert [a["source"] for a in await _stored_alerts(fake_redis)] == ["calendar"]
        assert result["blackout"]["active"] is True
        assert await fake_redis.get(LAST_SCAN_KEY) is not None

    @pytest.mark.asyncio
    async def test_calendar_runs_when_news_provider_fails(self, fake_redis):
        def broken_provider():
            raise RuntimeError("news source down")

        cal = FakeCalendar([_high_event()])

        result = await scan_once(
            fake_redis, news_provider=broken_provider, calendar=cal
        )

        assert result["alerts_added"] == 1
        assert result["blackout"]["active"] is True
        assert await fake_redis.get(LAST_SCAN_KEY) is not None

    @pytest.mark.asyncio
    async def test_blackout_clear_when_calendar_is_empty(self, fake_redis):
        result = await scan_once(
            fake_redis, news_provider=lambda: [], calendar=FakeCalendar([])
        )

        assert result["blackout"]["active"] is False
        stored = json.loads(await fake_redis.get(BLACKOUT_KEY))
        assert stored["active"] is False


# ── 4. The periodic fetch path is untouched ──────────────────────────────────

class TestPeriodicFetchPath:
    @pytest.mark.asyncio
    async def test_fetch_all_still_aggregates_and_deduplicates(self):
        from services.nexus_news.news_fetcher import NewsFetcher

        fetcher = NewsFetcher(newsapi_key="k", gnews_key="k")
        calls: list[str] = []

        def stub(name: str, headlines: list[str]):
            async def _fetch(query: str) -> list[NewsItem]:
                calls.append(name)
                return [_news(h) for h in headlines]

            return _fetch

        # Only stub the sources that exist on this branch: fetch_newsdata()
        # is present in the working tree but not necessarily in HEAD.
        has_newsdata = hasattr(type(fetcher), "fetch_newsdata")
        fetcher.fetch_newsapi = stub("newsapi", ["Shared headline"])
        fetcher.fetch_gnews = stub("gnews", ["Shared headline", "Only from gnews"])
        if has_newsdata:
            fetcher.fetch_newsdata = stub("newsdata", ["Shared headline"])

        try:
            items = await fetcher.fetch_all(["XAUUSD"])
        finally:
            await fetcher.close()

        assert "newsapi" in calls
        assert "gnews" in calls
        if has_newsdata:
            assert "newsdata" in calls

        headlines = [i.headline for i in items]
        assert headlines.count("Shared headline") == 1  # cross-source dedup
        assert "Only from gnews" in headlines


# ── 5. Contract: Sentinel consumes cached news, never fetches ────────────────

class TestNoSecondFetch:
    def test_scan_once_receives_news_provider_not_fetcher(self):
        params = inspect.signature(scan_once).parameters
        assert "news_provider" in params
        assert "fetcher" not in params

    def test_sentinel_makes_no_fetch_calls(self):
        source = Path(sentinel_mod.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        called = {
            node.func.attr
            for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        }
        assert "fetch" not in called
        assert "fetch_all" not in called

    def test_main_passes_cached_news_to_sentinel(self):
        # main.py is intentionally not imported here: it configures structlog
        # and a file logger at import time, which the unit suite must not run.
        src = (ROOT / "services" / "nexus_news" / "main.py").read_text(
            encoding="utf-8"
        )
        assert "news_provider=_cached_news" in src
        assert "fetcher=_fetcher" not in src
