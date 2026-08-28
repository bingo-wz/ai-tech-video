import json
import unittest
from unittest.mock import patch

from techvideo.config import VoiceConfig
from techvideo.minimax import MiniMaxClient


class FakeResponse:
    def __init__(self, value: dict) -> None:
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self) -> bytes:
        return json.dumps(self.value).encode("utf-8")


class MiniMaxTests(unittest.TestCase):
    def test_voice_query_requests_all_voice_ids(self) -> None:
        response = {
            "system_voice": [{"voice_id": "Podcast_girl", "voice_name": "播客女声"}],
            "base_resp": {"status_code": 0, "status_msg": "success"},
        }
        with patch("techvideo.minimax.urlopen", return_value=FakeResponse(response)) as mocked:
            voices, _ = MiniMaxClient(api_key="secret-test-key").list_voices()
        request = mocked.call_args.args[0]
        self.assertEqual({"voice_type": "all"}, json.loads(request.data.decode("utf-8")))
        self.assertEqual({"Podcast_girl"}, voices)
        self.assertNotIn("secret-test-key", repr(response))

    def test_synthesis_payload_is_one_exact_clause(self) -> None:
        response = {
            "data": {"audio": "00" * 64, "status": 2},
            "extra_info": {"audio_length": 1234},
            "trace_id": "trace",
            "base_resp": {"status_code": 0, "status_msg": "success"},
        }
        with patch("techvideo.minimax.urlopen", return_value=FakeResponse(response)) as mocked:
            audio, metadata = MiniMaxClient(api_key="secret-test-key").synthesize(
                "只合成这一句，", VoiceConfig(), ["处理/(chu3)(li3)"]
            )
        payload = json.loads(mocked.call_args.args[0].data.decode("utf-8"))
        self.assertEqual("只合成这一句，", payload["text"])
        self.assertEqual("speech-2.6-turbo", payload["model"])
        self.assertEqual("Podcast_girl", payload["voice_setting"]["voice_id"])
        self.assertEqual("word", payload["subtitle_type"])
        self.assertEqual("hex", payload["output_format"])
        self.assertEqual("Chinese", payload["language_boost"])
        self.assertEqual(
            {"tone": ["处理/(chu3)(li3)"]}, payload["pronunciation_dict"]
        )
        self.assertEqual(64, len(audio))
        self.assertEqual(1234, metadata["service_audio_length_ms"])


if __name__ == "__main__":
    unittest.main()
