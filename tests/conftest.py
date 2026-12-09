"""Fixtures for pywaze."""

from typing import Any
from unittest.mock import patch

from curl_cffi.requests.exceptions import Timeout as CurlTimeout
import pytest

from pywaze import route_calculator, search_client
from tests.fake_rt import FakeRT
from tests.fake_waze import ROUTING_URL, FakeRoute, FakeWaze


@pytest.fixture
def rt_server(monkeypatch) -> FakeRT:
    """Replace only the RT HTTP transport; keep protobuf encoding and decoding real."""
    server = FakeRT()
    monkeypatch.setattr(search_client, "AsyncClient", server.client)
    return server


@pytest.fixture
def waze():
    """Replace the curl_cffi session used by pywaze with a fake server."""
    server = FakeWaze()
    with patch.object(route_calculator, "AsyncSession", server):
        yield server


@pytest.fixture
def get_route_mock(get_route_response: dict[str, Any], waze: FakeWaze) -> FakeRoute:
    """Return the provided json response when calculating routes."""
    return waze.add(ROUTING_URL, json=get_route_response)


@pytest.fixture
def timeout_mock(waze: FakeWaze) -> FakeRoute:
    """Raise a curl_cffi timeout when calculating routes."""
    return waze.add(ROUTING_URL, error=CurlTimeout("Timeout"))
