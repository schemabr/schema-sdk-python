"""What every API's class shares: the key, the HTTP library and the call."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, TypeVar

Self = TypeVar("Self", bound="AsyncClient")


class SchemaError(Exception):
    """An answer other than 200 or 404: 400 (bad input), 401 (the key),
    403 (the key can't use this API), 429 (out of credits or too fast), 5xx."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def _library(client: Any) -> str:
    """The HTTP library a client object belongs to, subclasses included."""
    for cls in type(client).__mro__:
        name = cls.__module__.split(".")[0]
        if name in ("requests", "httpx", "aiohttp"):
            return name
    return ""


def _answer(status: int, body: bytes) -> Optional[Dict[str, Any]]:
    if status == 404:
        return None
    if status == 200:
        return json.loads(body.decode("utf-8"))
    try:
        message = json.loads(body.decode("utf-8")).get("error", f"HTTP {status}")
    except (ValueError, AttributeError):
        message = f"HTTP {status}"
    raise SchemaError(status, message)


class _Base:
    url = ""  # the API's address, set by its class

    def __init__(
        self,
        key: Optional[str] = None,
        timeout: float = 15.0,
        base_url: Optional[str] = None,
        client: Any = None,
    ):
        self.key, self.timeout = key, timeout
        self.base_url = (base_url or self.url).rstrip("/")
        self._client = client

    def _headers(self) -> Dict[str, str]:
        if not self.key:
            raise SchemaError(401, "Schema: set key")
        return {"Authorization": f"Bearer {self.key}", "Accept": "application/json"}


class Client(_Base):
    """The blocking client. It needs nothing installed; to share an app's connections, pass
    client=requests.Session() or client=httpx.Client(). In async code use the Async classes."""

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        if self._client is not None:
            library = _library(self._client)
            if library not in ("requests", "httpx") or hasattr(self._client, "aclose"):
                raise TypeError("client: a requests.Session or an httpx.Client (async: the Async classes)")

    def _request(self, path: str) -> Optional[Dict[str, Any]]:
        url, headers = self.base_url + path, self._headers()
        if self._client is not None:
            res = self._client.get(url, headers=headers, timeout=self.timeout)
            return _answer(res.status_code, res.content)
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                return _answer(200, res.read())
        except urllib.error.HTTPError as e:
            with e:
                status, body = e.code, e.read()
        return _answer(status, body)


class AsyncClient(_Base):
    """The client for asyncio (FastAPI, aiohttp…), over httpx or aiohttp:

        pip install "schemabr[httpx]"     # or "schemabr[aiohttp]"

        async with AsyncCNPJ(key="sk_…") as cnpj:
            empresa = await cnpj.get("33.000.167/0001-01")

    Keep one for the life of the app: it reuses connections. A client passed in
    (httpx.AsyncClient or aiohttp.ClientSession) stays the caller's to close.
    """

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._own = self._client is None
        if self._client is not None:
            library = _library(self._client)
            if library not in ("httpx", "aiohttp") or (
                library == "httpx" and not hasattr(self._client, "aclose")
            ):
                raise TypeError("client: an httpx.AsyncClient or an aiohttp.ClientSession")

    async def aclose(self) -> None:
        """Closes the connections, unless the client came from outside."""
        client = self._client
        if self._own and client is not None:
            self._client = None
            await (client.aclose() if _library(client) == "httpx" else client.close())

    async def __aenter__(self: Self) -> Self:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.aclose()

    async def _request(self, path: str) -> Optional[Dict[str, Any]]:
        url, headers = self.base_url + path, self._headers()
        # Made on the first call: aiohttp wants its session created inside the running loop.
        if self._client is None:
            self._client = _new_async_client()
        if _library(self._client) == "httpx":
            res = await self._client.get(url, headers=headers, timeout=self.timeout)
            return _answer(res.status_code, res.content)
        import aiohttp

        timeout = aiohttp.ClientTimeout(total=self.timeout)
        async with self._client.get(url, headers=headers, timeout=timeout) as res:
            return _answer(res.status, await res.read())


def _new_async_client() -> Any:
    try:
        import httpx

        return httpx.AsyncClient()
    except ImportError:
        pass
    try:
        import aiohttp

        return aiohttp.ClientSession()
    except ImportError:
        raise ImportError(
            'The Async classes need httpx or aiohttp: pip install "schemabr[httpx]" or "schemabr[aiohttp]"'
        ) from None
