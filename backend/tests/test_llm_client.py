import unittest
from unittest.mock import Mock, patch

from app.pipeline.llm_client import (
    GroqLlmClient,
    LlmConfigurationError,
    LlmResponseError,
    parse_json_response,
    strip_reasoning,
)


class GroqLlmClientTests(unittest.TestCase):
    def test_strips_reasoning_and_json_fence(self):
        content = "<think>analyse privée</think>\n```json\n{\"score\": 2}\n```"
        self.assertEqual(strip_reasoning(content), '{"score": 2}')
        self.assertEqual(parse_json_response(content), {"score": 2})

    def test_requires_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(LlmConfigurationError):
                GroqLlmClient()

    def test_retries_http_429_then_succeeds(self):
        first = Mock(status_code=429)
        first.headers = {"Retry-After": "0"}
        success = Mock(status_code=200)
        success.headers = {}
        success.json.return_value = {
            "choices": [{"message": {"content": '{"sections": []}'}}]
        }

        with (
            patch.dict(
                "os.environ",
                {
                    "LLM_BASE_URL": "https://example.test/v1",
                    "LLM_API_KEY": "test-key",
                    "LLM_MODEL": "test-model",
                },
                clear=True,
            ),
            patch("app.pipeline.llm_client.requests.post", side_effect=[first, success]),
        ):
            client = GroqLlmClient(sleep=lambda _: None)
            result = client.chat_json([{"role": "user", "content": "JSON"}])

        self.assertEqual(result, {"sections": []})

    def test_exhausted_quota_is_reported(self):
        responses = [Mock(status_code=429, headers={"Retry-After": "0"}) for _ in range(3)]
        with (
            patch.dict(
                "os.environ",
                {"LLM_API_KEY": "test-key", "LLM_MODEL": "test-model"},
                clear=True,
            ),
            patch("app.pipeline.llm_client.requests.post", side_effect=responses),
        ):
            client = GroqLlmClient(max_retries=2, sleep=lambda _: None)
            with self.assertRaises(LlmResponseError):
                client.chat([{"role": "user", "content": "hello"}])

    def test_rejects_response_without_json_object(self):
        with self.assertRaises(LlmResponseError):
            parse_json_response("No JSON answer is available")

    def test_structure_json_returns_object_matching_response(self):
        success = Mock(status_code=200)
        success.headers = {}
        success.json.return_value = {
            "choices": [{"message": {"content": '{"sections": []}'}}]
        }
        with (
            patch.dict(
                "os.environ",
                {"LLM_API_KEY": "test-key", "LLM_MODEL": "test-model"},
                clear=True,
            ),
            patch("app.pipeline.llm_client.requests.post", return_value=success),
        ):
            client = GroqLlmClient()
            result = client.structure_json(
                "Question 1: 2",
                {"type": "object"},
            )
        self.assertEqual(result, {"sections": []})


if __name__ == "__main__":
    unittest.main()
