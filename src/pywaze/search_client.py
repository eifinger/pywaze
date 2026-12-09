"""Waze-only address lookup with reusable anonymous RT credentials."""

import asyncio
import base64
import math
import time
import uuid
from typing import TypedDict
from urllib.parse import urlsplit

from google.protobuf.message import DecodeError
from httpx import AsyncClient, HTTPError, Request, TimeoutException

from . import _rt_pb2 as rt
from .errors import WRCError, WRCTimeoutError


class WazeIdentity(TypedDict):
    """Secret identity snapshot for caller-owned secure storage, not session storage."""

    version: int
    cluster: str
    username: str
    password: str
    installation_id: str


class _SessionInvalid(WRCError):
    """The RT server no longer accepts the current UID."""


class WazeSearchClient:
    """Share one anonymous identity and session across address lookups.

    No credentials are written to disk. Save ``identity`` securely after
    ``initialize()`` to reuse it across application restarts. A failed or cancelled
    registration is not retried because the server may already have created it.
    """

    CLUSTERS = {"US": "usa", "NA": "usa", "EU": "world", "AU": "world", "IL": "israel"}

    def __init__(
        self,
        region: str = "EU",
        *,
        identity: WazeIdentity | None = None,
        timeout: int = 60,
    ):
        self.cluster = self.CLUSTERS[region]
        if identity is not None:
            self._validate_identity(identity)
        self._identity = identity.copy() if identity is not None else None
        self._installation_id = (
            identity["installation_id"] if identity is not None else str(uuid.uuid4())
        )
        self._session_uuid = str(uuid.uuid4())
        self._timeout = timeout
        self._client: AsyncClient | None = None
        self._lock = asyncio.Lock()
        self._uid: str | None = None
        self._rt_url: str | None = None
        self._registration_attempted = False
        self._register_url = ""
        self._sequence = 0
        self._closed = False
        self._position = (0.0, 0.0)

    def _validate_identity(self, identity: WazeIdentity) -> None:
        """Validate saved credentials and their Waze cluster before using them."""
        if (
            identity.get("version") != 1
            or identity.get("cluster") != self.cluster
            or not all(
                isinstance(identity.get(key), str) and identity.get(key)
                for key in ("username", "password", "installation_id")
            )
        ):
            raise ValueError("Invalid identity or mismatched Waze search region")

    def _validate_url(self, url: str) -> None:
        """Allow only HTTPS endpoints on Waze subdomains."""
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not (parsed.hostname or "").endswith(
            ".waze.com"
        ):
            raise WRCError("Invalid Waze search URL")

    async def _validate_request(self, request: Request) -> None:
        """Check every HTTP request, including each resolved redirect destination."""
        self._validate_url(str(request.url))

    @property
    def identity(self) -> WazeIdentity | None:
        """Return a copy of the secret identity, even if login or search failed."""
        return self._identity.copy() if self._identity is not None else None

    async def initialize(self) -> None:
        """Discover hosts and obtain an identity without logging in or searching.

        Callers can persist ``identity`` before a subsequent login/search fails.
        Restored identities are never registered again.
        """
        async with self._lock:
            await self._initialize()

    async def _discover_servers(self) -> None:
        """Discover and validate Waze's registration and search server URLs."""
        response = await self._post(
            "https://rt.waze.com/rtserver/distrib/login",
            extra=f"GetGeoServerConfig,{self.cluster},T\n".encode(),
        )
        addresses = {}
        for element in response.element:
            parts = element.old_command.strip().split(",", 4)
            if len(parts) == 5 and parts[2] == "Realtime":
                addresses[parts[3]] = parts[4]
        register_url = addresses.get("Web-Service Secured Register Address", "").rstrip(
            "/"
        )
        rt_url = addresses.get("Web-Service Secured Address", "").rstrip("/")
        for url in (register_url, rt_url):
            self._validate_url(url)
        self._register_url, self._rt_url = register_url, rt_url

    async def _initialize(self) -> None:
        if self._closed:
            raise WRCError("Waze search client is closed")
        if self._client is None:
            self._client = AsyncClient(
                follow_redirects=True,
                timeout=self._timeout,
                event_hooks={"request": [self._validate_request]},
            )
        if self._rt_url is None:
            await self._discover_servers()
        if self._identity is None:
            if self._registration_attempted:
                raise WRCError(
                    "Waze registration outcome is uncertain; registration will not be repeated"
                )
            self._registration_attempted = True
            command = rt.Batch()
            command.element.add().register.SetInParent()
            response = await self._post(self._register_url + "/distrib/static", command)
            for element in response.element:
                if element.HasField("register_successful"):
                    credentials = element.register_successful
                    if credentials.username and credentials.password:
                        self._identity = WazeIdentity(
                            version=1,
                            cluster=self.cluster,
                            username=credentials.username,
                            password=credentials.password,
                            installation_id=self._installation_id,
                        )
                        return
            raise WRCError("Invalid Waze registration response")

    async def _login(self) -> None:
        assert self._identity is not None and self._rt_url is not None
        self._uid = None
        command = rt.Batch()
        login = command.element.add().login_request
        login.password_credential.username = self._identity["username"]
        login.password_credential.password = self._identity["password"]
        login.reason = 0
        login.logout_other_devices = False
        login.excluded_login_responses.append(1)
        response = await self._post(self._rt_url + "/distrib/login", command)
        for element in response.element:
            if element.HasField("login_response"):
                result = element.login_response
                if result.HasField("login_error"):
                    raise WRCError("Waze search login rejected")
                success = result.login_success
                if success.server_session_id and success.secret_key:
                    self._uid = base64.b64encode(
                        rt.UID(
                            id=success.server_session_id, secret_key=success.secret_key
                        ).SerializeToString()
                    ).decode()
                    return
        raise WRCError("Invalid Waze login response")

    async def search(
        self, address: str, *, base_coords: tuple[float, float]
    ) -> tuple[float, float]:
        """Return the first coordinate-bearing result in Waze's order, without scoring."""
        async with self._lock:
            self._position = base_coords
            await self._initialize()
            if self._uid is None:
                await self._login()
            assert self._rt_url is not None
            command = rt.Batch()
            query = command.element.add().search_v2_request
            query.search_filters.add().query = address
            query.page_size = 5
            point = query.search_area.coordinate
            point.lat_times_1000000 = round(base_coords[0] * 1_000_000)
            point.lon_times_1000000 = round(base_coords[1] * 1_000_000)
            try:
                response = await self._post(self._rt_url + "/distrib/command", command)
            except _SessionInvalid:
                await self._login()
                response = await self._post(self._rt_url + "/distrib/command", command)
            for element in response.element:
                if element.HasField("search_v2_response"):
                    for result in element.search_v2_response.result:
                        location = result.venue.location
                        if location.HasField("x") and location.HasField("y"):
                            if math.isfinite(location.x) and math.isfinite(location.y):
                                return location.y, location.x
            raise WRCError("Waze returned no address coordinates")

    async def _post(
        self, url: str, command: rt.Batch | None = None, *, extra: bytes = b""
    ) -> rt.Batch:
        assert self._client is not None
        info = rt.Batch()
        client_info = info.element.add().client_info
        client_info.protocol = 234
        client_info.client_version = "5.26.5.0"
        client_info.device_type = 50
        client_info.app_type = 1
        client_info.return_text = False
        client_info.locale = client_info.os_language_id = "en"
        client_info.installation_id = self._installation_id
        client_info.session_uuid = self._session_uuid
        client_info.current_time_millis = int(time.time() * 1000)
        client_info.last_position.lat_times_1000000 = round(
            self._position[0] * 1_000_000
        )
        client_info.last_position.lon_times_1000000 = round(
            self._position[1] * 1_000_000
        )
        batches = [info] if command is None else [info, command]
        body = b"".join(
            b"ProtoBase64," + base64.b64encode(batch.SerializeToString()) + b"\n"
            for batch in batches
        )
        self._sequence += 1
        headers = {
            "Content-Type": "binary/octet-stream",
            "User-Agent": "5.26.5.0",
            "Sequence-Number": str(self._sequence),
            "X-Waze-Network-Version": "3",
            "X-Waze-Wait-Timeout": "35000",
        }
        if self._uid is not None:
            headers["UID"] = self._uid
        try:
            response = await self._client.post(
                url, content=body + extra, headers=headers
            )
            response.raise_for_status()
        except TimeoutException:
            raise WRCTimeoutError("Timeout contacting Waze search") from None
        except HTTPError:
            # Never include a response body or HTTPX exception containing credentials.
            raise WRCError("Error contacting Waze search") from None
        try:
            result = rt.Batch()
            result.ParseFromString(response.content)
        except DecodeError:
            raise WRCError("Invalid Waze search response") from None
        if not result.IsInitialized():
            raise WRCError("Invalid Waze search response")
        for element in result.element:
            if element.HasField("error"):
                error = element.error
                # Observed with both an invalid session ID and an invalid session secret.
                if error.code == 501 and error.internal_code == "516-rt-ul":
                    self._uid = None
                    raise _SessionInvalid("Waze search session is invalid")
                raise WRCError(f"Waze search request failed (code {error.code})")
        return result

    async def close(self) -> None:
        """Close this client; callers retaining its identity can create another one."""
        async with self._lock:
            self._closed = True
            if self._client is not None:
                await self._client.aclose()

    async def __aenter__(self) -> "WazeSearchClient":
        """Enter without contacting Waze until initialization or search."""
        return self

    async def __aexit__(self, exc_type, exc, tb):
        """Close the owned HTTP client."""
        await self.close()
