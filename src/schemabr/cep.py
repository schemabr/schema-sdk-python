"""The CEP API. The key is secret: use this on a server."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional
from urllib.parse import quote

from .client import AsyncClient, Client

URL = "https://ceps.schema.com.br"


def _path(cep: str) -> str:
    return "/v1/cep/" + quote(re.sub(r"\D", "", cep))


class CEP(Client):
    url = URL

    def get(self, cep: str) -> Optional[Dict[str, Any]]:
        """A CEP's address, with the town's IBGE code and a point; None when there is none."""
        return self._request(_path(cep))


class AsyncCEP(AsyncClient):
    url = URL

    async def get(self, cep: str) -> Optional[Dict[str, Any]]:
        """A CEP's address, with the town's IBGE code and a point; None when there is none."""
        return await self._request(_path(cep))
