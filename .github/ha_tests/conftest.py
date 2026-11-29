"""Offline website boundary for genuine Home Assistant integration tests."""

from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest
from aiotasso_tierregister import MissingPetReport, SearchSnapshot


@pytest.fixture
def client():
    report = MissingPetReport(
        "S1000001",
        "Example pet",
        "Katze",
        "https://www.tasso.net/",
        loss_date=date.today(),
        loss_location="Exampletown",
        latitude=50.1,
        longitude=8.7,
    )
    gateway = AsyncMock()
    gateway.search_missing_pets.return_value = SearchSnapshot(
        (report,), datetime.now(timezone.utc), 1, True, 1
    )
    gateway.get_report.return_value = report
    with patch("custom_components.tasso_tierregister.TassoClient", return_value=gateway):
        yield gateway


def pytest_configure(config):
    """HTTP fixture teardown must preserve asyncio's local wake-up sockets."""
    config.option.allow_unix_socket = True
