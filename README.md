# pywaze

Asynchronous Waze client for calculating routes and travel times.

Based on [WazeRouteCalculator](https://github.com/kovacsbalu/WazeRouteCalculator)

## Installation

```console
uv add pywaze
```

## Usage

```python
#!/usr/bin/env python3

import asyncio
from pywaze import route_calculator


async def get_time(start: str, end: str) -> float:
    """Return the travel time home."""

    async with route_calculator.WazeRouteCalculator() as client:
        results = await client.calc_routes(start, end)
        first_route = results[0]
        return first_route.duration


start = "50.00332659227126,8.262322651915843"
end = "50.08414976707619,8.247836017342934"

travel_time = asyncio.run(get_time(start, end))

print(travel_time)
```

Routing uses a fresh, browser-impersonating `curl_cffi` session for each request.
Address lookup uses Waze's mobile RT search protocol with a reusable anonymous
identity and HTTPX session. Use the asynchronous context manager or
`await client.close()` to close resources.

The `client` constructor argument (an injected `httpx.AsyncClient`) is deprecated and
ignored. Use `search_client=` to share address lookup state.

### Address resolving base coordinates

When one or both endpoints are addresses, `calc_routes()` resolves them directly
via Waze's mobile RT search API. The first result with usable coordinates is
selected in Waze's order; pywaze does not score or reorder results.
You can provide custom base coordinates to bias address results near those coordinates:

```python
await client.calc_routes(start, end, base_coords=(48.137154, 11.576124))
```

If `base_coords` is omitted and exactly one endpoint is already coordinates,
that coordinate endpoint is used automatically as base coordinates for
resolving the address.

### Reusing an address lookup identity

By default, a calculator creates its search client only when it needs an address
lookup, and closes it when the calculator closes. Coordinate-only routes need no
search identity. To share an identity across calculators and application restarts,
manage a `WazeSearchClient` explicitly:

```python
from pywaze.route_calculator import WazeRouteCalculator
from pywaze.search_client import WazeSearchClient


async def get_routes(saved_identity=None):
    async with WazeSearchClient(region="EU", identity=saved_identity) as search:
        await search.initialize()
        # Save search.identity in your application's secure storage here,
        # before login or lookup can fail. It is a JSON-compatible snapshot.
        async with WazeRouteCalculator(region="EU", search_client=search) as client:
            return await client.calc_routes(
                "Kaiserstraße 30 55116 Mainz, Germany",
                "Luisenstraße 30 65185 Wiesbaden, Germany",
                base_coords=(50.0, 8.2),
            )
```

Pass the saved snapshot as `identity=` on the next run. It contains a username
and password: do not log it or store it in public configuration. pywaze writes
no identity files. Without a restored identity, each new search client registers
one when first initialized. An uncertain registration is not retried automatically.
A rejected session triggers one login retry with the same identity, not a new
registration.

Calculators do not close a supplied search client. Share it within one event loop;
lookups are serialized. Its region must use the same Waze cluster as the calculator:
`EU`/`AU`, `US`/`NA`, or `IL`.

---

[<img src="https://raw.githubusercontent.com/eifinger/pywaze/main/docs/images/bmc-button.svg" width=150 height=40 style="margin: 5px"/>](https://www.buymeacoffee.com/eifinger)
[<img src="https://raw.githubusercontent.com/eifinger/pywaze/main/docs/images/paypal-button.svg" width=150 height=40 style="margin: 5px"/>](https://paypal.me/kevinstillhammer)
