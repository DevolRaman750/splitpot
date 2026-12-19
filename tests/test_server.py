"""End-to-end checks through a real socket."""

import json
import threading
import unittest
import urllib.error
import urllib.request

from splitpot.api import ApiApp
from splitpot.server import make_server

from tests.helpers import make_app


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sp = make_app()
        cls.server = make_server(ApiApp(cls.sp), "127.0.0.1", 0, quiet=True)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.sp.close()

    def fetch(self, path, method="GET", body=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, response.headers, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.headers, error.read()

    def test_index_page(self):
        status, headers, body = self.fetch("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(b"<title>Splitpot</title>", body)

    def test_static_assets(self):
        status, headers, _ = self.fetch("/static/app.js")
        self.assertEqual(status, 200)
        self.assertIn("javascript", headers["Content-Type"])
        status, headers, _ = self.fetch("/static/style.css")
        self.assertEqual(status, 200)
        self.assertIn("text/css", headers["Content-Type"])

    def test_static_cannot_escape_its_folder(self):
        for path in ("/static/../../server.py", "/static/../static/../../db.py",
                     "/static/missing.js"):
            with self.subTest(path=path):
                status, _, _ = self.fetch(path)
                self.assertEqual(status, 404)

    def test_api_round_trip(self):
        status, _, body = self.fetch("/api/groups", "POST", {"name": "Socket test",
                                                              "members": ["Ana", "Ben"]})
        self.assertEqual(status, 201, body)
        group = json.loads(body)
        status, headers, body = self.fetch(f"/api/groups/{group['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        self.assertEqual(json.loads(body)["name"], "Socket test")

    def test_api_errors_are_json(self):
        status, _, body = self.fetch("/api/groups/12345")
        self.assertEqual(status, 404)
        self.assertEqual(json.loads(body)["error"]["code"], "not_found")


if __name__ == "__main__":
    unittest.main()
