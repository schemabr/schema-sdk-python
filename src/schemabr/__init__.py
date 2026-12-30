"""SDK oficial das APIs da Schema: CNPJ e CEP. Sem dependências; Python 3.10+.

    from schemabr import Schema
    schema = Schema(cnpj_key="sk_cnpj_…")
    empresa = schema.cnpj("33.000.167/0001-01")  # None when there is none

In async code, AsyncSchema: pip install "schemabr[httpx]" or "schemabr[aiohttp]".
"""

from .client import AsyncSchema, Schema, SchemaError
from .cnpj import clean_cnpj, is_valid_cnpj, mask_cnpj

__all__ = ["AsyncSchema", "Schema", "SchemaError", "clean_cnpj", "is_valid_cnpj", "mask_cnpj"]
__version__ = "0.3.0"
