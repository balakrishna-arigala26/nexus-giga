import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.api.main import app, sse


class DiagnosticEndpointTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_post_streams_with_the_description_from_the_body(self):
        async def fake_stream(query, request):
            self.assertEqual(query, "V-101 stopped working")
            self.assertEqual(str(request.url), "http://testserver/api/diagnose")
            yield sse("chunk", text="Diagnostic report")
            yield sse("complete", message="Done")

        with patch("backend.api.main.a2a_stream_generator", side_effect=fake_stream):
            with self.client.stream("POST", "/api/diagnose", json={"query": " V-101 stopped working "}) as response:
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["content-type"].split(";")[0], "text/event-stream")
                events = [json.loads(line[6:]) for line in response.iter_lines() if line.startswith("data: ")]

        self.assertEqual(events, [
            {"status": "chunk", "text": "Diagnostic report"},
            {"status": "complete", "message": "Done"},
        ])

    def test_rejects_invalid_descriptions_and_the_old_get_route_before_diagnosis(self):
        with patch("backend.api.main.a2a_stream_generator") as stream:
            for payload in ({}, {"query": ""}, {"query": " \t\n "}, {"query": "x" * 4001}):
                with self.subTest(length=len(payload.get("query", ""))):
                    self.assertEqual(self.client.post("/api/diagnose", json=payload).status_code, 422)
            self.assertEqual(self.client.get("/api/diagnose", params={"query": "sample"}).status_code, 405)
            stream.assert_not_called()
