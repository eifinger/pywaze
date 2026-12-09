"""An in-process Waze RT server used through HTTPX's real transport interface."""

import asyncio
import base64
from collections import defaultdict

import httpx

from pywaze import _rt_pb2 as rt
from pywaze.search_client import WazeIdentity

IDENTITY: WazeIdentity = {
    "version": 1,
    "cluster": "world",
    "username": "test-user",
    "password": "test-password",
    "installation_id": "test-installation",
}
MAINZ = "Kaiserstraße 30 55116 Mainz, Germany"
WIESBADEN = "Luisenstraße 30 65185 Wiesbaden, Germany"


class FakeRT:
    """Keep identity/session state and answer framed RT protocol requests."""

    def __init__(self) -> None:
        self.registrations = 0
        self.logins = 0
        self.searches: list[rt.SearchRequest] = []
        self.clients: list[httpx.AsyncClient] = []
        self.results: dict[str, list[tuple[float, float] | None]] = {
            MAINZ: [(50.00341033935547, 8.263179779052734)],
            WIESBADEN: [(50.07912063598633, 8.240204811096191)],
        }
        self.failures: dict[str, list] = defaultdict(list)
        self.reject_login = False
        self.uid: rt.UID | None = None

    def client(self, **kwargs) -> httpx.AsyncClient:
        """Create an HTTP client without opening real network connections."""
        client = httpx.AsyncClient(transport=httpx.MockTransport(self.handle), **kwargs)
        self.clients.append(client)
        return client

    async def handle(self, request: httpx.Request) -> httpx.Response:
        """Decode requests and return protocol responses without mocking client methods."""
        await asyncio.sleep(0)
        commands = rt.Batch()
        for line in request.content.splitlines():
            if line.startswith(b"ProtoBase64,"):
                commands.MergeFromString(base64.b64decode(line.split(b",", 1)[1]))
        result = rt.Batch()
        payloads = commands.element[1:]
        stage = "config"
        if payloads:
            element = payloads[0]
            if element.HasField("register"):
                stage = "register"
                # Fixed wire encoding of an empty Register batch.
                assert b"ProtoBase64,yj4E2ooBAA==\n" in request.content
                self.registrations += 1
            elif element.HasField("login_request"):
                stage = "login"
                self.logins += 1
                credentials = element.login_request.password_credential
                assert credentials.username == IDENTITY["username"]
                assert credentials.password == IDENTITY["password"]
            elif element.HasField("search_v2_request"):
                stage = "search"
                self.searches.append(element.search_v2_request)
                assert self.uid is not None
                assert (
                    rt.UID.FromString(base64.b64decode(request.headers["UID"]))
                    == self.uid
                )
        if self.failures[stage]:
            failure = self.failures[stage].pop(0)
            if isinstance(failure, BaseException):
                raise failure
            if isinstance(failure, httpx.Response):
                return failure
            if isinstance(failure, bytes):
                return httpx.Response(200, content=failure)
            return httpx.Response(200, content=failure.SerializeToString())
        if stage == "config":
            assert b"GetGeoServerConfig," in request.content
            for name, url in (
                (
                    "Web-Service Secured Register Address",
                    "https://rtproxy-row-l7.waze.com/rtserver",
                ),
                ("Web-Service Secured Address", "https://rt-xlb-row.waze.com/rtserver"),
            ):
                result.element.add().old_command = (
                    f"UpdateConfig,preferences,Realtime,{name},{url}"
                )
        elif stage == "register":
            assert request.url.path == "/rtserver/distrib/static"
            credentials = result.element.add().register_successful
            credentials.username = str(IDENTITY["username"])
            credentials.password = str(IDENTITY["password"])
        elif stage == "login":
            assert request.url.path == "/rtserver/distrib/login"
            response = result.element.add().login_response
            if self.reject_login:
                response.login_error.error_type = 1
            else:
                self.uid = rt.UID(
                    id=150 + self.logins, secret_key=f"session-secret-{self.logins}"
                )
                response.login_success.server_session_id = self.uid.id
                response.login_success.secret_key = self.uid.secret_key
        elif stage == "search":
            assert request.url.path == "/rtserver/distrib/command"
            query = self.searches[-1].search_filters[0].query
            response = result.element.add().search_v2_response
            response.SetInParent()
            for point in self.results.get(query, []):
                item = response.result.add()
                if point is not None:
                    item.venue.location.y, item.venue.location.x = point
        return httpx.Response(200, content=result.SerializeToString())


def error_response(code: int, internal_code: str = "", text: str = "") -> rt.Batch:
    """Build an RT error response, including arbitrary server text."""
    response = rt.Batch()
    error = response.element.add().error
    error.code = code
    error.internal_code = internal_code
    error.errorCode = text
    return response
