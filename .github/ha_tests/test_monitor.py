"""Verify transactional baselines and notification decisions independently of HA APIs."""

from dataclasses import replace
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock

import pytest
from aiotasso_tierregister import MissingPetReport, SearchSnapshot, TassoConnectionError

from custom_components.tasso_tierregister.application.monitor import IncompleteSearch, SearchMonitor
from custom_components.tasso_tierregister.domain.profile import SearchProfile

TODAY = date(2026, 11, 28)
REPORT = MissingPetReport(
    "S1000001",
    "Pet",
    "Katze",
    "https://www.tasso.net/",
    latitude=50.1,
    longitude=8.7,
    image_urls=("https://www.tasso.net/p.png",),
)


def snapshot(*reports, complete=True):
    return SearchSnapshot(
        reports,
        datetime.now(timezone.utc),
        len(reports),
        complete,
        1,
        None if complete else "page_budget",
    )


def monitor(**options):
    profile = SearchProfile.from_mapping({"latitude": 50.1, "longitude": 8.7, **options})
    history, gateway = AsyncMock(), AsyncMock()
    history.load.return_value = {}
    gateway.search_missing_pets.return_value = snapshot(REPORT)
    gateway.get_report.return_value = replace(REPORT, latitude=None, longitude=None, image_urls=())
    return SearchMonitor(gateway, history, profile)


async def test_initial_reload_new_and_expired():
    service = monitor()
    state = await service.refresh(TODAY)
    assert not state.new_reports and state.reports[0].has_coordinates
    assert state.reports[0].image_urls == REPORT.image_urls
    saved = service.history.save.call_args.args[0]
    restarted = monitor()
    restarted.history.load.return_value = saved
    assert not (await restarted.refresh(TODAY)).new_reports
    new = replace(REPORT, snr="S1000002", name="New pet")
    restarted.gateway.search_missing_pets.return_value = snapshot(REPORT, new)
    restarted.gateway.get_report.side_effect = lambda snr: REPORT if snr == REPORT.snr else new
    state = await restarted.refresh(TODAY)
    assert state.new_reports == (new,) and state.by_snr[new.snr] == new
    restarted._known["S9999999"] = "2020-01-01"
    await restarted.refresh(TODAY)
    assert "S9999999" not in restarted._known


@pytest.mark.parametrize("failure", ["partial", "details", "storage"])
async def test_failed_cycle_does_not_consume_baseline(failure):
    service = monitor(notify_initial=True)
    if failure == "partial":
        service.gateway.search_missing_pets.return_value = snapshot(REPORT, complete=False)
        error = IncompleteSearch
    elif failure == "details":
        service.gateway.get_report.side_effect = TassoConnectionError("offline")
        error = TassoConnectionError
    else:
        service.history.save.side_effect = OSError("disk full")
        error = OSError
    with pytest.raises(error):
        await service.refresh(TODAY)
    assert not service._baseline and not service._known
    service.gateway.search_missing_pets.return_value = snapshot(REPORT)
    service.gateway.get_report.side_effect = None
    service.history.save.side_effect = None
    assert len((await service.refresh(TODAY)).new_reports) == 1


@pytest.mark.parametrize("known", [[], {"S1000001": 123}])
async def test_corrupt_storage_and_changed_query_reset_baseline(known):
    service = monitor()
    service.history.load.return_value = {"fingerprint": service.profile.fingerprint, "known": known}
    assert not (await service.refresh(TODAY)).new_reports
    changed = monitor(radius_km=30)
    changed.history.load.return_value = service.history.save.call_args.args[0]
    assert not (await changed.refresh(TODAY)).new_reports


async def test_empty_search_is_a_valid_baseline():
    service = monitor()
    service.gateway.search_missing_pets.return_value = snapshot()
    assert not (await service.refresh(TODAY)).reports
    service.gateway.get_report.assert_not_awaited()


@pytest.mark.parametrize(
    "options",
    [
        {"interval_hours": 0},
        {"max_pages": 0},
        {"max_age_days": -1},
        {"notify_service": "light.turn_on"},
        {"notify_service": "notify.bad.x"},
        {"notify_service": "notify."},
        {"latitude": 99},
    ],
)
def test_profile_rejects_invalid_options(options):
    with pytest.raises(ValueError):
        monitor(**options)


def test_unlimited_date_and_notification_only_changes():
    first = monitor(max_age_days=0).profile
    second = monitor(
        max_age_days=0, persistent_notifications=True, notify_service="notify.phone"
    ).profile
    assert first.filters.max_age_days is None
    assert first.fingerprint == second.fingerprint
