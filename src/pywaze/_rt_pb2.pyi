from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Batch(_message.Message):
    __slots__ = ("element",)
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    element: _containers.RepeatedCompositeFieldContainer[Element]
    def __init__(self, element: _Optional[_Iterable[_Union[Element, _Mapping]]] = ...) -> None: ...

class Element(_message.Message):
    __slots__ = ("old_command", "error", "client_info", "register", "register_successful", "login_request", "login_response", "search_v2_request", "search_v2_response")
    OLD_COMMAND_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    CLIENT_INFO_FIELD_NUMBER: _ClassVar[int]
    REGISTER_FIELD_NUMBER: _ClassVar[int]
    REGISTER_SUCCESSFUL_FIELD_NUMBER: _ClassVar[int]
    LOGIN_REQUEST_FIELD_NUMBER: _ClassVar[int]
    LOGIN_RESPONSE_FIELD_NUMBER: _ClassVar[int]
    SEARCH_V2_REQUEST_FIELD_NUMBER: _ClassVar[int]
    SEARCH_V2_RESPONSE_FIELD_NUMBER: _ClassVar[int]
    old_command: str
    error: Error
    client_info: ClientInfo
    register: Register
    register_successful: RegisterSuccessful
    login_request: LoginRequest
    login_response: LoginResponse
    search_v2_request: SearchRequest
    search_v2_response: SearchResponse
    def __init__(self, old_command: _Optional[str] = ..., error: _Optional[_Union[Error, _Mapping]] = ..., client_info: _Optional[_Union[ClientInfo, _Mapping]] = ..., register: _Optional[_Union[Register, _Mapping]] = ..., register_successful: _Optional[_Union[RegisterSuccessful, _Mapping]] = ..., login_request: _Optional[_Union[LoginRequest, _Mapping]] = ..., login_response: _Optional[_Union[LoginResponse, _Mapping]] = ..., search_v2_request: _Optional[_Union[SearchRequest, _Mapping]] = ..., search_v2_response: _Optional[_Union[SearchResponse, _Mapping]] = ...) -> None: ...

class Error(_message.Message):
    __slots__ = ("code", "internal_code", "errorCode")
    CODE_FIELD_NUMBER: _ClassVar[int]
    INTERNAL_CODE_FIELD_NUMBER: _ClassVar[int]
    ERRORCODE_FIELD_NUMBER: _ClassVar[int]
    code: int
    internal_code: str
    errorCode: str
    def __init__(self, code: _Optional[int] = ..., internal_code: _Optional[str] = ..., errorCode: _Optional[str] = ...) -> None: ...

class ClientInfo(_message.Message):
    __slots__ = ("protocol", "client_version", "last_position", "return_text", "locale", "installation_id", "device_type", "app_type", "os_language_id", "session_uuid", "current_time_millis")
    PROTOCOL_FIELD_NUMBER: _ClassVar[int]
    CLIENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    LAST_POSITION_FIELD_NUMBER: _ClassVar[int]
    RETURN_TEXT_FIELD_NUMBER: _ClassVar[int]
    LOCALE_FIELD_NUMBER: _ClassVar[int]
    INSTALLATION_ID_FIELD_NUMBER: _ClassVar[int]
    DEVICE_TYPE_FIELD_NUMBER: _ClassVar[int]
    APP_TYPE_FIELD_NUMBER: _ClassVar[int]
    OS_LANGUAGE_ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_UUID_FIELD_NUMBER: _ClassVar[int]
    CURRENT_TIME_MILLIS_FIELD_NUMBER: _ClassVar[int]
    protocol: int
    client_version: str
    last_position: Coordinate
    return_text: bool
    locale: str
    installation_id: str
    device_type: int
    app_type: int
    os_language_id: str
    session_uuid: str
    current_time_millis: int
    def __init__(self, protocol: _Optional[int] = ..., client_version: _Optional[str] = ..., last_position: _Optional[_Union[Coordinate, _Mapping]] = ..., return_text: bool = ..., locale: _Optional[str] = ..., installation_id: _Optional[str] = ..., device_type: _Optional[int] = ..., app_type: _Optional[int] = ..., os_language_id: _Optional[str] = ..., session_uuid: _Optional[str] = ..., current_time_millis: _Optional[int] = ...) -> None: ...

class Coordinate(_message.Message):
    __slots__ = ("lon_times_1000000", "lat_times_1000000")
    LON_TIMES_1000000_FIELD_NUMBER: _ClassVar[int]
    LAT_TIMES_1000000_FIELD_NUMBER: _ClassVar[int]
    lon_times_1000000: int
    lat_times_1000000: int
    def __init__(self, lon_times_1000000: _Optional[int] = ..., lat_times_1000000: _Optional[int] = ...) -> None: ...

class Register(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class RegisterSuccessful(_message.Message):
    __slots__ = ("username", "password")
    USERNAME_FIELD_NUMBER: _ClassVar[int]
    PASSWORD_FIELD_NUMBER: _ClassVar[int]
    username: str
    password: str
    def __init__(self, username: _Optional[str] = ..., password: _Optional[str] = ...) -> None: ...

class PasswordCredential(_message.Message):
    __slots__ = ("username", "password")
    USERNAME_FIELD_NUMBER: _ClassVar[int]
    PASSWORD_FIELD_NUMBER: _ClassVar[int]
    username: str
    password: str
    def __init__(self, username: _Optional[str] = ..., password: _Optional[str] = ...) -> None: ...

class LoginRequest(_message.Message):
    __slots__ = ("password_credential", "reason", "logout_other_devices", "excluded_login_responses")
    PASSWORD_CREDENTIAL_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    LOGOUT_OTHER_DEVICES_FIELD_NUMBER: _ClassVar[int]
    EXCLUDED_LOGIN_RESPONSES_FIELD_NUMBER: _ClassVar[int]
    password_credential: PasswordCredential
    reason: int
    logout_other_devices: bool
    excluded_login_responses: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, password_credential: _Optional[_Union[PasswordCredential, _Mapping]] = ..., reason: _Optional[int] = ..., logout_other_devices: bool = ..., excluded_login_responses: _Optional[_Iterable[int]] = ...) -> None: ...

class LoginResponse(_message.Message):
    __slots__ = ("login_success", "login_error")
    LOGIN_SUCCESS_FIELD_NUMBER: _ClassVar[int]
    LOGIN_ERROR_FIELD_NUMBER: _ClassVar[int]
    login_success: LoginSuccess
    login_error: LoginError
    def __init__(self, login_success: _Optional[_Union[LoginSuccess, _Mapping]] = ..., login_error: _Optional[_Union[LoginError, _Mapping]] = ...) -> None: ...

class LoginSuccess(_message.Message):
    __slots__ = ("server_session_id", "secret_key")
    SERVER_SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    SECRET_KEY_FIELD_NUMBER: _ClassVar[int]
    server_session_id: int
    secret_key: str
    def __init__(self, server_session_id: _Optional[int] = ..., secret_key: _Optional[str] = ...) -> None: ...

class LoginError(_message.Message):
    __slots__ = ("error_type",)
    ERROR_TYPE_FIELD_NUMBER: _ClassVar[int]
    error_type: int
    def __init__(self, error_type: _Optional[int] = ...) -> None: ...

class UID(_message.Message):
    __slots__ = ("id", "secret_key")
    ID_FIELD_NUMBER: _ClassVar[int]
    SECRET_KEY_FIELD_NUMBER: _ClassVar[int]
    id: int
    secret_key: str
    def __init__(self, id: _Optional[int] = ..., secret_key: _Optional[str] = ...) -> None: ...

class SearchRequest(_message.Message):
    __slots__ = ("search_area", "search_filters", "page_size")
    SEARCH_AREA_FIELD_NUMBER: _ClassVar[int]
    SEARCH_FILTERS_FIELD_NUMBER: _ClassVar[int]
    PAGE_SIZE_FIELD_NUMBER: _ClassVar[int]
    search_area: SearchArea
    search_filters: _containers.RepeatedCompositeFieldContainer[SearchFilter]
    page_size: int
    def __init__(self, search_area: _Optional[_Union[SearchArea, _Mapping]] = ..., search_filters: _Optional[_Iterable[_Union[SearchFilter, _Mapping]]] = ..., page_size: _Optional[int] = ...) -> None: ...

class SearchArea(_message.Message):
    __slots__ = ("coordinate",)
    COORDINATE_FIELD_NUMBER: _ClassVar[int]
    coordinate: Coordinate
    def __init__(self, coordinate: _Optional[_Union[Coordinate, _Mapping]] = ...) -> None: ...

class SearchFilter(_message.Message):
    __slots__ = ("query",)
    QUERY_FIELD_NUMBER: _ClassVar[int]
    query: str
    def __init__(self, query: _Optional[str] = ...) -> None: ...

class SearchResponse(_message.Message):
    __slots__ = ("result",)
    RESULT_FIELD_NUMBER: _ClassVar[int]
    result: _containers.RepeatedCompositeFieldContainer[SearchResult]
    def __init__(self, result: _Optional[_Iterable[_Union[SearchResult, _Mapping]]] = ...) -> None: ...

class SearchResult(_message.Message):
    __slots__ = ("venue",)
    VENUE_FIELD_NUMBER: _ClassVar[int]
    venue: Venue
    def __init__(self, venue: _Optional[_Union[Venue, _Mapping]] = ...) -> None: ...

class Venue(_message.Message):
    __slots__ = ("location",)
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    location: VenueCoordinate
    def __init__(self, location: _Optional[_Union[VenueCoordinate, _Mapping]] = ...) -> None: ...

class VenueCoordinate(_message.Message):
    __slots__ = ("x", "y")
    X_FIELD_NUMBER: _ClassVar[int]
    Y_FIELD_NUMBER: _ClassVar[int]
    x: float
    y: float
    def __init__(self, x: _Optional[float] = ..., y: _Optional[float] = ...) -> None: ...
