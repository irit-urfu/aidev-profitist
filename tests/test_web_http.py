import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from kuda_poehat.web import create_server


class HttpTest(unittest.TestCase):
    def setUp(self):
        self.server = create_server(0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.query = dict(city="Екатеринбург", departure="2027-01-30", return_date="2027-02-08",
                          travelers=2, budget_rub=170000, today="2027-01-15")

    def tearDown(self):
        if hasattr(self, "server"):
            self.server.shutdown()
            self.server.server_close()
            self.thread.join()

    def request(self, path, payload=None, method=None):
        data = None if payload is None else (payload if isinstance(payload, bytes) else json.dumps(payload).encode())
        request = Request(self.base + path, data=data, headers={"Content-Type": "application/json"}, method=method)
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.read(), response.headers

    def test_search_and_detail(self):
        code, body, _ = self.request("/api/search", self.query)
        self.assertEqual(code, 200)
        self.assertEqual(len(json.loads(body)["results"]), 3)
        code, body, _ = self.request("/api/destinations/antalya", {"month": 7, "query": self.query})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["price"]["total_rub"], 170000)

    def test_routes_errors_and_security(self):
        for path, code in [("/", 200), ("/results", 200), ("/destinations/antalya", 200),
                           ("/destinations/istanbul", 404), ("/destinations/unknown", 404),
                           ("/api/destinations/unknown", 404), ("/api/destinations/antalya?month=13", 400),
                           ("/assets/../../AGENTS.md", 404), ("/.env", 404), ("/app.js", 200)]:
            with self.subTest(path=path):
                status, body, headers = self.request(path)
                self.assertEqual(status, code)
                self.assertIn("default-src 'self'", headers["Content-Security-Policy"])
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.request("/api/search", b"{")[0], 400)
        self.assertEqual(self.request("/api/search", b'{"travelers":' + b"1" * 5000 + b"}")[0], 400)
        self.assertEqual(self.request("/api/search", method="OPTIONS")[0], 405)
        self.assertEqual(self.request("/api/search", [1])[0], 400)
        self.assertEqual(self.request("/api/search", b"x" * 17000)[0], 413)
        self.assertEqual(self.request("/api/search", method="DELETE")[0], 405)
        self.assertEqual(self.request("/api/search", {**self.query, "travelers": 0})[0], 400)
