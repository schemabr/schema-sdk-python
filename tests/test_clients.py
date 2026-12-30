"""Every HTTP library against a local server; the ones not installed are skipped."""

import asyncio
import importlib.util
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from schemabr import CEP, CNPJ, AsyncCEP, AsyncCNPJ, SchemaError

HAS = {name: importlib.util.find_spec(name) is not None for name in ("requests", "httpx", "aiohttp")}


class Api(BaseHTTPRequestHandler):
    def do_GET(self):
        status, body = {
            "/v1/cnpj/33000167000101": (200, {"razao_social": "Petróleo"}),
            "/v1/cnpj/33000167000101/nome": (200, {"nome_fantasia": "Petrobras"}),
            "/v1/cep/01001000": (200, {"uf": "SP"}),
            "/v1/cep/50000000": (500, None),
        }.get(self.path, (404, {"error": "not found"}))
        if self.headers["Authorization"] != "Bearer k":
            status, body = 401, {"error": "invalid or revoked key"}
        data = json.dumps(body, ensure_ascii=False).encode() if body else b"<html>"
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class Clients(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Api)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def options(self, key="k", **more):
        return {"key": key, "base_url": self.url, **more}

    def need(self, name):
        if not HAS[name]:
            self.skipTest(f"{name} is not installed")

    def check(self, **more):
        cnpj, cep = CNPJ(**self.options(**more)), CEP(**self.options(**more))
        self.assertEqual(cnpj.get("33.000.167/0001-01"), {"razao_social": "Petróleo"})
        self.assertEqual(cnpj.nome("33000167000101"), {"nome_fantasia": "Petrobras"})
        self.assertEqual(cep.get("01001-000"), {"uf": "SP"})
        self.assertIsNone(cep.get("99999999"))
        with self.assertRaises(SchemaError) as e:
            cep.get("50000000")
        self.assertEqual((e.exception.status, str(e.exception)), (500, "HTTP 500"))
        with self.assertRaises(SchemaError) as e:
            CEP(**self.options("bad", **more)).get("01001000")
        self.assertEqual((e.exception.status, str(e.exception)), (401, "invalid or revoked key"))

    async def check_async(self, **more):
        async with AsyncCNPJ(**self.options(**more)) as cnpj, AsyncCEP(**self.options(**more)) as cep:
            got = await asyncio.gather(
                cnpj.get("33.000.167/0001-01"), cnpj.nome("33000167000101"), cep.get("01001-000")
            )
            self.assertEqual([list(g) for g in got], [["razao_social"], ["nome_fantasia"], ["uf"]])
            self.assertIsNone(await cep.get("99999999"))
            with self.assertRaises(SchemaError) as e:
                await cep.get("50000000")
            self.assertEqual(e.exception.status, 500)
        async with AsyncCNPJ(**self.options("bad", **more)) as cnpj:
            with self.assertRaises(SchemaError) as e:
                await cnpj.get("33000167000101")
            self.assertEqual(e.exception.status, 401)

    def test_standard_library(self):
        self.check()

    def test_requests(self):
        self.need("requests")
        import requests

        with requests.Session() as client:
            self.check(client=client)

    def test_httpx(self):
        self.need("httpx")
        import httpx

        with httpx.Client() as client:
            self.check(client=client)

    def test_async_httpx(self):
        self.need("httpx")
        import httpx

        async def run():
            await self.check_async()
            async with httpx.AsyncClient() as client:
                await self.check_async(client=client)
                self.assertFalse(client.is_closed)

        asyncio.run(run())

    def test_async_aiohttp(self):
        self.need("aiohttp")
        import aiohttp

        async def run():
            with mock.patch.dict("sys.modules", httpx=None):  # as if only aiohttp were there
                await self.check_async()
            async with aiohttp.ClientSession() as client:
                await self.check_async(client=client)
                self.assertFalse(client.closed)

        asyncio.run(run())

    def test_async_without_a_library(self):
        async def run():
            with mock.patch.dict("sys.modules", httpx=None, aiohttp=None):
                with self.assertRaisesRegex(ImportError, r"schemabr\[httpx\]"):
                    await AsyncCEP(**self.options()).get("01001000")

        asyncio.run(run())

    def test_wrong_client(self):
        with self.assertRaises(TypeError):
            CNPJ(client=object())
        with self.assertRaises(TypeError):
            AsyncCNPJ(client=object())
        if HAS["httpx"]:
            import httpx

            with self.assertRaises(TypeError):
                CNPJ(client=httpx.AsyncClient())
            with httpx.Client() as client, self.assertRaises(TypeError):
                AsyncCNPJ(client=client)

    def test_every_extra_is_there(self):
        if os.environ.get("SCHEMABR_ALL_EXTRAS"):
            self.assertTrue(all(HAS.values()), HAS)


if __name__ == "__main__":
    unittest.main()
