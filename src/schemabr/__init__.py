"""SDK oficial das APIs da Schema: CNPJ e CEP. Sem dependências; Python 3.10+.

    from schemabr import CNPJ
    cnpj = CNPJ(key="sk_…")
    empresa = cnpj.get("33.000.167/0001-01")  # None when there is none

One class per API. In async code, AsyncCNPJ and AsyncCEP: pip install "schemabr[httpx]"
or "schemabr[aiohttp]".
"""

from .cep import CEP, AsyncCEP
from .client import SchemaError
from .cnpj import CNPJ, AsyncCNPJ
from .cnpj_digits import clean_cnpj, is_valid_cnpj, mask_cnpj

__all__ = [
    "CEP",
    "CNPJ",
    "AsyncCEP",
    "AsyncCNPJ",
    "SchemaError",
    "clean_cnpj",
    "is_valid_cnpj",
    "mask_cnpj",
]
__version__ = "0.4.0"
