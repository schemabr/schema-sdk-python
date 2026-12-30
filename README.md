# schemabr

SDK oficial das APIs da [Schema](https://schema.com.br) para Python: CNPJ (Receita Federal, inclusive o CNPJ alfanumérico) e CEP (com código IBGE e coordenadas). Sem dependências; Python 3.10+.

```bash
pip install schemabr
```

```python
import os
from schemabr import CNPJ, CEP, is_valid_cnpj

cnpj = CNPJ(key=os.environ["SCHEMA_API_KEY"])
cep = CEP(key=os.environ["SCHEMA_API_KEY"])

empresa = cnpj.get("33.000.167/0001-01")  # None quando o CNPJ não existe
print(empresa["razao_social"], empresa["ativa"])

nome = cnpj.nome("33000167000101")  # só os nomes, mais leve

endereco = cep.get("01001-000")
print(endereco["municipio"]["codigo_ibge"], endereco["localizacao"])

is_valid_cnpj("12.ABC.345/01DE-35")  # True: só os dígitos verificadores, sem rede
```

Cada API é uma classe: importe só as que usar. A mesma chave pode valer para todas, ou cada uma ter a sua.

## Async e a sua biblioteca HTTP

`CNPJ` e `CEP` são síncronos e não instalam nada. Em código `asyncio` (FastAPI, aiohttp), use `AsyncCNPJ` e `AsyncCEP`, com a biblioteca que o seu projeto já tem:

| Instale | Para usar |
|---|---|
| `pip install schemabr` | `CNPJ`, só com a biblioteca padrão |
| `pip install "schemabr[requests]"` | `CNPJ(client=requests.Session())` |
| `pip install "schemabr[httpx]"` | `AsyncCNPJ()`, ou `CNPJ(client=httpx.Client())` |
| `pip install "schemabr[aiohttp]"` | `AsyncCNPJ()` |

```python
from schemabr import AsyncCNPJ

async with AsyncCNPJ(key=os.environ["SCHEMA_API_KEY"]) as cnpj:
    empresa = await cnpj.get("33.000.167/0001-01")
```

Num servidor, crie um só e feche com `await cnpj.aclose()` ao desligar: ele reaproveita as conexões. Com as duas instaladas, ele usa o httpx. Para usar um cliente que já existe, passe `client=` (`httpx.AsyncClient` ou `aiohttp.ClientSession`); nesse caso, quem fecha é você.

## Referência

- `CNPJ`: `get(cnpj)` e `nome(cnpj)`. `CEP`: `get(cep)`. Devolvem o recurso (um `dict`), ou `None` quando não existe (404).
- Outros erros (chave inválida ou sem acesso à API, créditos esgotados, formato errado) levantam `SchemaError`, com `status`.
- `is_valid_cnpj`, `clean_cnpj`, `mask_cnpj`: CNPJ numérico e alfanumérico, sem rede.

Crie as suas chaves grátis em [schema.com.br/entrar](https://schema.com.br/entrar). Documentação: [schema.com.br/docs](https://schema.com.br/docs/inicio).

## Publicar uma versão

Mude `version` no `pyproject.toml` (e `__version__` em `src/schemabr/__init__.py`), faça o commit e crie a tag `v<versão>` (`git tag v0.1.1 && git push origin v0.1.1`): o workflow `publish` testa, monta e publica no PyPI.
