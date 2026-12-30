"""The Schema APIs over HTTPS. Secret keys: use this on a server."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote

CNPJ_URL = "https://cnpj.schema.com.br"
CEP_URL = "https://ceps.schema.com.br"


class SchemaError(Exception):
    """An answer other than 200 or 404: 400 (bad input), 401 (the key), 5xx."""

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
    """What both clients share: the keys and the request each call makes."""

    def __init__(
        self,
        cnpj_key: Optional[str] = None,
        cep_key: Optional[str] = None,
        timeout: float = 15.0,
        cnpj_url: str = CNPJ_URL,
        cep_url: str = CEP_URL,
        client: Any = None,
    ):
        self.cnpj_key, self.cep_key, self.timeout = cnpj_key, cep_key, timeout
        self.cnpj_url, self.cep_url = cnpj_url.rstrip("/"), cep_url.rstrip("/")
        self._client = client

    def _cnpj_request(self, cnpj: str, suffix: str = "") -> Tuple[str, Dict[str, str]]:
        bare = quote(re.sub(r"[./\s-]", "", cnpj).upper())
        return f"{self.cnpj_url}/v1/cnpj/{bare}{suffix}", self._headers(self.cnpj_key, "cnpj_key")

    def _cep_request(self, cep: str) -> Tuple[str, Dict[str, str]]:
        digits = quote(re.sub(r"\D", "", cep))
        return f"{self.cep_url}/v1/cep/{digits}", self._headers(self.cep_key, "cep_key")

    @staticmethod
    def _headers(key: Optional[str], name: str) -> Dict[str, str]:
        if not key:
            raise SchemaError(401, f"Schema: set {name}")
        return {"Authorization": f"Bearer {key}", "Accept": "application/json"}


class Schema(_Base):
    """The blocking client. It needs nothing installed; to share an app's connections, pass
    client=requests.Session() or client=httpx.Client(). In async code use AsyncSchema."""

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        if self._client is not None:
            library = _library(self._client)
            if library not in ("requests", "httpx") or hasattr(self._client, "aclose"):
                raise TypeError("client: a requests.Session or an httpx.Client (async: AsyncSchema)")

    def cnpj(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """An establishment's record, or None when the CNPJ is not in the Receita's data."""
        return self._get(*self._cnpj_request(cnpj))

    def cnpj_nome(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """Only the company's names: lighter, to check whose a CNPJ is."""
        return self._get(*self._cnpj_request(cnpj, "/nome"))

    def cep(self, cep: str) -> Optional[Dict[str, Any]]:
        """A CEP's address, with the town's IBGE code and a point; None when there is none."""
        return self._get(*self._cep_request(cep))

    def _get(self, url: str, headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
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


class AsyncSchema(_Base):
    """The client for asyncio (FastAPI, aiohttp…), over httpx or aiohttp:

        pip install "schemabr[httpx]"     # or "schemabr[aiohttp]"

        async with AsyncSchema(cnpj_key="sk_cnpj_…") as schema:
            empresa = await schema.cnpj("33.000.167/0001-01")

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

    async def cnpj(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """An establishment's record, or None when the CNPJ is not in the Receita's data."""
        return await self._get(*self._cnpj_request(cnpj))

    async def cnpj_nome(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """Only the company's names: lighter, to check whose a CNPJ is."""
        return await self._get(*self._cnpj_request(cnpj, "/nome"))

    async def cep(self, cep: str) -> Optional[Dict[str, Any]]:
        """A CEP's address, with the town's IBGE code and a point; None when there is none."""
        return await self._get(*self._cep_request(cep))

    async def aclose(self) -> None:
        """Closes the connections, unless the client came from outside."""
        client = self._client
        if self._own and client is not None:
            self._client = None
            await (client.aclose() if _library(client) == "httpx" else client.close())

    async def __aenter__(self) -> "AsyncSchema":
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.aclose()

    async def _get(self, url: str, headers: Dict[str, str]) -> Optional[Dict[str, Any]]:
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
            'AsyncSchema needs httpx or aiohttp: pip install "schemabr[httpx]" or "schemabr[aiohttp]"'
        ) from None
