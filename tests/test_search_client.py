"""Public address-lookup, identity reuse, and ownership contracts."""

import asyncio

import httpx
import pytest

from pywaze import _rt_pb2 as rt
from pywaze.errors import WRCError, WRCTimeoutError
from pywaze.route_calculator import WazeRouteCalculator
from pywaze.search_client import WazeSearchClient
from tests.fake_rt import IDENTITY, MAINZ, WIESBADEN, FakeRT, error_response


async def test_concurrent_calculators_share_identity_and_restored_identity(
    rt_server: FakeRT,
):
    """Borrowing, concurrent use, and restoring credentials never create extra identities."""
    async with WazeSearchClient() as search:
        async with WazeRouteCalculator(search_client=search) as first:
            async with WazeRouteCalculator(search_client=search) as second:
                results = await asyncio.gather(
                    first.address_to_coords(MAINZ), second.address_to_coords(WIESBADEN)
                )
            assert await first.address_to_coords(MAINZ) == results[0]
        assert await search.search(WIESBADEN, base_coords=(50, 8)) == (
            50.07912063598633,
            8.240204811096191,
        )
        identity = search.identity
        assert identity is not None
        assert (rt_server.registrations, rt_server.logins) == (1, 1)
    assert all(client.is_closed for client in rt_server.clients)

    async with WazeSearchClient(identity=identity) as restored:
        assert await restored.search(MAINZ, base_coords=(50, 8)) == (
            50.00341033935547,
            8.263179779052734,
        )
    assert (rt_server.registrations, rt_server.logins) == (1, 2)


async def test_initialize_exposes_identity_before_login_or_search(rt_server: FakeRT):
    """Applications can persist a newly issued identity before later requests fail."""
    async with WazeSearchClient() as search:
        assert search.identity is None
        await search.initialize()
        assert search.identity is not None
        assert (rt_server.registrations, rt_server.logins, rt_server.searches) == (
            1,
            0,
            [],
        )
        snapshot = search.identity
        snapshot["password"] = "changed externally"
        assert search.identity["password"] == "test-password"


@pytest.mark.parametrize("lookup_before_close", (False, True))
async def test_owned_client_closes_with_calculator(
    lookup_before_close: bool, rt_server: FakeRT
):
    """Closure prevents owned lookups even before lazy search initialization."""
    calculator = WazeRouteCalculator()
    if lookup_before_close:
        await calculator.address_to_coords(MAINZ)
    await calculator.close()
    await calculator.close()
    assert all(client.is_closed for client in rt_server.clients)
    with pytest.raises(WRCError, match="closed"):
        await calculator.address_to_coords(MAINZ)
    assert rt_server.registrations == int(lookup_before_close)
    assert len(rt_server.clients) == int(lookup_before_close)


@pytest.mark.parametrize("region", ("EU", "AU"))
async def test_region_aliases_share_cluster(region: str, rt_server: FakeRT):
    """Region aliases can use an identity and client from the same RT cluster."""
    async with (
        WazeSearchClient(region=region, identity=IDENTITY) as search,
        WazeRouteCalculator("EU", search_client=search) as calculator,
    ):
        assert (await calculator.address_to_coords(MAINZ))["lat"] == 50.00341033935547
    assert rt_server.registrations == 0


def test_cross_cluster_identity_and_client_are_rejected():
    """Do not send credentials to a different Waze region."""
    with pytest.raises(ValueError, match="region"):
        WazeSearchClient("US", identity=IDENTITY)
    with pytest.raises(ValueError, match="region"):
        WazeRouteCalculator("US", search_client=WazeSearchClient("EU"))


async def test_query_and_waze_result_order_are_preserved(rt_server: FakeRT):
    """Keep venue prefixes and the first coordinate result, even when it seems unrelated."""
    query = "Venue, 123 Main St, City, CA"
    rt_server.results[query] = [None, (0.0, -73.25), (50.1, 8.2)]
    async with WazeSearchClient(identity=IDENTITY) as search:
        assert await search.search(query, base_coords=(48.25, 11.75)) == (0.0, -73.25)
    assert rt_server.searches[-1].search_filters[0].query == query
    point = rt_server.searches[-1].search_area.coordinate
    assert (point.lat_times_1000000, point.lon_times_1000000) == (48250000, 11750000)


@pytest.mark.parametrize("stage", ("config", "login", "search"))
@pytest.mark.parametrize(
    ("target", "allowed"),
    (
        ("https://destination.waze.com{path}", True),
        ("{path}?redirected=1", True),
        ("https://redirect.invalid{path}", False),
        ("http://destination.waze.com{path}", False),
        ("https://destination.waze.com.redirect.invalid{path}", False),
        ("https://destination.waze.com@redirect.invalid{path}", False),
    ),
)
async def test_redirects_require_https_waze_hosts_on_every_hop(
    stage: str, target: str, allowed: bool, rt_server: FakeRT, monkeypatch
):
    """Follow safe redirects but never forward a request to an unsafe destination."""
    path = (
        "/rtserver/distrib/command" if stage == "search" else "/rtserver/distrib/login"
    )
    host = "rt.waze.com" if stage == "config" else "rt-xlb-row.waze.com"
    source = f"https://{host}{path}"
    intermediate = f"https://redirect-hop.waze.com{path}"
    requests: list[httpx.Request] = []
    original_handler = rt_server.handle

    async def redirect(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if str(request.url) == source:
            return httpx.Response(307, headers={"Location": intermediate})
        if str(request.url) == intermediate:
            return httpx.Response(307, headers={"Location": target.format(path=path)})
        return await original_handler(request)

    monkeypatch.setattr(rt_server, "handle", redirect)
    async with WazeSearchClient(identity=IDENTITY) as search:
        if allowed:
            assert await search.search(MAINZ, base_coords=(50, 8)) == (
                50.00341033935547,
                8.263179779052734,
            )
        else:
            with pytest.raises(WRCError, match="Invalid Waze search URL"):
                await search.search(MAINZ, base_coords=(50, 8))
    assert any(str(request.url) == intermediate for request in requests)
    assert all(
        request.url.scheme == "https" and request.url.host.endswith(".waze.com")
        for request in requests
    )
    assert rt_server.registrations == 0


@pytest.mark.parametrize("results", ([], [None]))
async def test_no_coordinate_result_raises_public_error(results, rt_server: FakeRT):
    """Do not turn missing coordinates into a route to 0,0."""
    rt_server.results[MAINZ] = results
    async with WazeSearchClient(identity=IDENTITY) as search:
        with pytest.raises(WRCError, match="no address coordinates"):
            await search.search(MAINZ, base_coords=(50, 8))


@pytest.mark.parametrize("invalid_responses", (1, 2))
async def test_invalid_session_relogs_in_once_without_registering(
    invalid_responses: int, rt_server: FakeRT
):
    """Retry a read-only search once, only for the observed invalid-session error."""
    rt_server.failures["search"] = [
        error_response(501, "516-rt-ul")
    ] * invalid_responses
    async with WazeSearchClient(identity=IDENTITY) as search:
        if invalid_responses == 1:
            assert await search.search(MAINZ, base_coords=(50, 8)) == (
                50.00341033935547,
                8.263179779052734,
            )
        else:
            with pytest.raises(WRCError, match="session is invalid"):
                await search.search(MAINZ, base_coords=(50, 8))
    assert rt_server.registrations == 0
    assert rt_server.logins == 2
    assert len(rt_server.searches) == 2


@pytest.mark.parametrize(
    ("failure", "expected_error"),
    (
        (error_response(520, text="secret-server-detail"), WRCError),
        (error_response(501, "different-error", "secret-server-detail"), WRCError),
        (httpx.Response(403, text="secret-server-detail"), WRCError),
        (httpx.ReadTimeout("secret-server-detail"), WRCTimeoutError),
        (httpx.ConnectError("secret-server-detail"), WRCError),
        (b"not protobuf secret-server-detail", WRCError),
    ),
)
async def test_search_failures_never_create_identity_or_leak_details(
    failure, expected_error, rt_server: FakeRT
):
    """Quotas, network errors and malformed replies do not renew accounts or sessions."""
    rt_server.failures["search"] = [failure]
    async with WazeSearchClient(identity=IDENTITY) as search:
        with pytest.raises(expected_error) as caught:
            await search.search(MAINZ, base_coords=(50, 8))
        assert "secret" not in str(caught.value)
        assert "test-password" not in str(caught.value)
        assert await search.search(MAINZ, base_coords=(50, 8)) == (
            50.00341033935547,
            8.263179779052734,
        )
    assert (rt_server.registrations, rt_server.logins) == (0, 1)


@pytest.mark.parametrize(
    "failure", (httpx.ReadTimeout("uncertain"), asyncio.CancelledError(), rt.Batch())
)
async def test_uncertain_registration_is_never_repeated(failure, rt_server: FakeRT):
    """A failed, cancelled or missing registration reply may hide a created identity."""
    rt_server.failures["register"] = [failure]
    async with WazeSearchClient() as search:
        with pytest.raises((WRCError, asyncio.CancelledError)):
            await search.initialize()
        with pytest.raises(WRCError, match="will not be repeated"):
            await search.initialize()
        assert search.identity is None
    assert rt_server.registrations == 1


async def test_rejected_login_retains_identity(rt_server: FakeRT):
    """A rejected login is not a reason to replace an anonymous identity."""
    rt_server.reject_login = True
    async with WazeSearchClient() as search:
        with pytest.raises(WRCError, match="login rejected"):
            await search.search(MAINZ, base_coords=(50, 8))
        identity = search.identity
        assert identity is not None
        rt_server.reject_login = False
        assert await search.search(MAINZ, base_coords=(50, 8)) == (
            50.00341033935547,
            8.263179779052734,
        )
    assert (rt_server.registrations, rt_server.logins) == (1, 2)
