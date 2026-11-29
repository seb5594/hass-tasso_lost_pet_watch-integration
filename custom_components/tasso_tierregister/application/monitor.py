"""Detect new notices only after a complete, successfully persisted search."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from typing import Optional

from aiotasso_tierregister import MissingPetReport, TassoError

from ..domain.ports import Gateway, History
from ..domain.profile import SearchProfile


class IncompleteSearch(TassoError):
    """A partial search must not replace the last complete state."""


@dataclass(frozen=True)
class MonitorState:
    reports: tuple[MissingPetReport, ...]
    new_reports: tuple[MissingPetReport, ...]
    fetched_at: datetime
    source_total: int

    @property
    def by_snr(self) -> dict[str, MissingPetReport]:
        return {report.snr: report for report in self.reports}


class SearchMonitor:
    def __init__(self, gateway: Gateway, history: History, profile: SearchProfile) -> None:
        self.gateway, self.history, self.profile = gateway, history, profile
        self._known: Optional[dict[str, str]] = None
        self._baseline = False

    async def refresh(self, today: date) -> MonitorState:
        if self._known is None:
            stored = await self.history.load()
            self._baseline = stored.get("fingerprint") == self.profile.fingerprint
            known = stored.get("known", {}) if self._baseline else {}
            if not isinstance(known, dict) or not all(
                isinstance(key, str) and isinstance(value, str) for key, value in known.items()
            ):
                known, self._baseline = {}, False
            self._known = known
        snapshot = await self.gateway.search_missing_pets(
            self.profile.filters, max_pages=self.profile.max_pages, today=today
        )
        if not snapshot.complete:
            raise IncompleteSearch(snapshot.incomplete_reason or "incomplete_search")
        new_ids = {r.snr for r in snapshot.reports if r.snr not in self._known}
        if not self._baseline and not self.profile.notify_initial:
            new_ids.clear()
        reports = list(snapshot.reports)
        for index, report in enumerate(reports):
            if index == 0 or report.snr in new_ids:
                # Full details are required for new notifications; a failed enrichment retries
                # the cycle without consuming the baseline or silently losing an event.
                detail = await self.gateway.get_report(report.snr)
                reports[index] = replace(
                    detail,
                    latitude=report.latitude,
                    longitude=report.longitude,
                    distance_km=report.distance_km,
                    image_urls=detail.image_urls or report.image_urls,
                )
        expiry = (today - timedelta(days=180)).isoformat()
        known = {
            key: value
            for key, value in self._known.items()
            if isinstance(key, str) and isinstance(value, str) and value >= expiry
        }
        known.update({r.snr: today.isoformat() for r in reports})
        await self.history.save({"fingerprint": self.profile.fingerprint, "known": known})
        self._known, self._baseline = known, True
        return MonitorState(
            tuple(reports),
            tuple(r for r in reports if r.snr in new_ids),
            snapshot.fetched_at,
            snapshot.total_count,
        )
