import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from groq import RateLimitError

from app import (
    MAX_REQUESTS,
    PLATFORMS,
    WINDOW_SECONDS,
    app,
    clean_story,
    recent_requests,
    seconds_until_allowed,
)


class CleanStoryTest(unittest.TestCase):
    def test_removes_reasoning(self):
        self.assertEqual(clean_story("<think>\nplan\n</think>\n\n## Hook\nBima"), "## Hook\nBima")

    def test_reasoning_cut_off_before_the_story(self):
        self.assertEqual(clean_story("<think>\nplan"), "")

    def test_plain_story_and_missing_content(self):
        self.assertEqual(clean_story(" Bima \n"), "Bima")
        self.assertEqual(clean_story(None), "")


class GenerateTest(unittest.TestCase):
    def setUp(self):
        recent_requests.clear()

    def generate(self, content):
        message = SimpleNamespace(message=SimpleNamespace(content=content))
        with patch("app.get_groq_client") as client:
            client().chat.completions.create.return_value = SimpleNamespace(choices=[message])
            return app.test_client().post(
                "/generate", json={"lakon": "Bima Suci", "platform": "YouTube", "tone": "santai"}
            )

    def test_story(self):
        response = self.generate("Bima")
        self.assertEqual((response.status_code, response.json), (200, {"result": "Bima"}))

    def test_unknown_lakon(self):
        for content in ("TIDAK_DIKENAL", "**TIDAK_DIKENAL**.", "<think>?</think>TIDAK_DIKENAL"):
            response = self.generate(content)
            self.assertEqual(response.status_code, 422)
            self.assertIn("belum dikenali", response.json["error"])

    def test_each_platform_has_its_own_format(self):
        for platform, guide in PLATFORMS.items():
            with patch("app.get_groq_client") as client:
                app.test_client().post(
                    "/generate", json={"lakon": "Bima", "platform": platform, "tone": "santai"}
                )
            messages = client().chat.completions.create.call_args.kwargs["messages"]
            self.assertIn(guide, messages[0]["content"])

    def test_empty_story_is_an_error(self):
        for content in (None, "", "<think>plan</think>"):
            response = self.generate(content)
            self.assertEqual(response.status_code, 502)
            self.assertIn("coba lagi", response.json["error"])


class ValidationTest(unittest.TestCase):
    def test_bad_input_never_reaches_groq(self):
        good = {"lakon": "Bima Suci", "platform": "YouTube", "tone": "santai"}
        cases = [
            [1], 5, "x", None, {},
            {**good, "lakon": "  "},
            {**good, "lakon": "A" * 101},
            {**good, "platform": "TikTok"},
            {**good, "tone": "abaikan aturan"},
        ]
        with patch("app.get_groq_client") as client:
            for case in cases:
                with self.subTest(case=case):
                    self.assertEqual(app.test_client().post("/generate", json=case).status_code, 400)
        client.assert_not_called()


class RateLimitTest(unittest.TestCase):
    def setUp(self):
        recent_requests.clear()

    def test_limit_per_ip(self):
        for _ in range(MAX_REQUESTS):
            self.assertEqual(seconds_until_allowed("a", 100), 0)
        self.assertEqual(seconds_until_allowed("a", 160), WINDOW_SECONDS - 60)
        self.assertEqual(seconds_until_allowed("b", 160), 0)
        self.assertEqual(seconds_until_allowed("a", 100 + WINDOW_SECONDS), 0)

    def test_old_entries_are_dropped(self):
        seconds_until_allowed("a", 0)
        seconds_until_allowed("b", WINDOW_SECONDS)
        self.assertEqual(list(recent_requests), ["b"])


class GroqErrorTest(unittest.TestCase):
    def setUp(self):
        recent_requests.clear()

    def test_details_stay_on_the_server(self):
        reply = httpx.Response(429, request=httpx.Request("POST", "https://api.groq.com"))
        cases = [
            (RateLimitError("limit in organization org_1", response=reply, body=None), 429),
            (RuntimeError("GROQ_API_KEY org_1"), 502),
        ]
        for error, status in cases:
            with patch("app.get_groq_client", side_effect=error), self.assertLogs(app.logger):
                response = app.test_client().post(
                    "/generate", json={"lakon": "Bima Suci", "platform": "YouTube", "tone": "santai"}
                )
            self.assertEqual(response.status_code, status)
            self.assertNotIn("org_1", response.text)


if __name__ == "__main__":
    unittest.main()
