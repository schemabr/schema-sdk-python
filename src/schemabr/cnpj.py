"""The CNPJ API. The key is secret: use this on a server."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional
from urllib.parse import quote

from .client import AsyncClient, Client

URL = "https://cnpj.schema.com.br"


def _path(cnpj: str) -> str:
    return "/v1/cnpj/" + quote(re.sub(r"[./\s-]", "", cnpj).upper())


class CNPJ(Client):
    url = URL

    def get(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """An establishment's record, or None when the CNPJ is not in the Receita's data."""
        return self._request(_path(cnpj))

    def nome(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """Only the company's names: lighter, to check whose a CNPJ is."""
        return self._request(_path(cnpj) + "/nome")


class AsyncCNPJ(AsyncClient):
    url = URL

    async def get(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """An establishment's record, or None when the CNPJ is not in the Receita's data."""
        return await self._request(_path(cnpj))

    async def nome(self, cnpj: str) -> Optional[Dict[str, Any]]:
        """Only the company's names: lighter, to check whose a CNPJ is."""
        return await self._request(_path(cnpj) + "/nome")
