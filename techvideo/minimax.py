from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
import os
import random
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .config import VoiceConfig
from .errors import ProviderError


class MiniMaxClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        *,
        timeout: float = 90.0,
        max_attempts: int = 4,
    ) -> None:
        self.api_key = api_key or os.environ.get("MINIMAX_API_KEY", "")
        self.base_url = (
            base_url or os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com")
        ).rstrip("/")
        self.timeout = timeout
        self.max_attempts = max_attempts
        if not self.api_key:
            raise ProviderError("MINIMAX_API_KEY is not set")

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        last_error: Exception | None = None
        for attempt in range(1, self.max_attempts + 1):
            request = Request(
                f"{self.base_url}{path}",
                data=body,
                method="POST",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    result = json.loads(response.read().decode("utf-8"))
                base_resp = result.get("base_resp") or {}
                status_code = base_resp.get("status_code", 0)
                if status_code not in {0, "0", None}:
                    message = base_resp.get("status_msg", "provider rejected request")
                    raise ProviderError(f"MiniMax error {status_code}: {message}")
                return result
            except HTTPError as exc:
                last_error = exc
                retryable = exc.code == 429 or 500 <= exc.code < 600
                if not retryable or attempt == self.max_attempts:
                    raise ProviderError(f"MiniMax HTTP {exc.code}; response body redacted") from exc
            except (URLError, TimeoutError) as exc:
                last_error = exc
                if attempt == self.max_attempts:
                    raise ProviderError(f"MiniMax network error: {exc.reason if isinstance(exc, URLError) else exc}") from exc
            except json.JSONDecodeError as exc:
                raise ProviderError("MiniMax returned invalid JSON") from exc

            delay = min(8.0, (2 ** (attempt - 1)) + random.random() * 0.25)
            time.sleep(delay)
        raise ProviderError(f"MiniMax request failed: {type(last_error).__name__}")

    def list_voices(self) -> tuple[set[str], dict[str, Any]]:
        response = self._post("/v1/get_voice", {"voice_type": "all"})
        found: set[str] = set()

        def walk(value: Any) -> None:
            if isinstance(value, dict):
                for key, item in value.items():
                    if key == "voice_id" and isinstance(item, str):
                        found.add(item)
                    else:
                        walk(item)
            elif isinstance(value, list):
                for item in value:
                    walk(item)

        walk(response)
        return found, response

    def synthesize(
        self,
        text: str,
        voice: VoiceConfig,
        pronunciation_tones: list[str] | None = None,
    ) -> tuple[bytes, dict[str, Any]]:
        payload: dict[str, Any] = {
            "model": voice.model,
            "text": text,
            "stream": False,
            "voice_setting": {
                "voice_id": voice.voice_id,
                "speed": voice.speed,
                "vol": voice.volume,
                "pitch": voice.pitch,
            },
            "audio_setting": {
                "sample_rate": voice.sample_rate,
                "bitrate": voice.bitrate,
                "format": voice.audio_format,
                "channel": voice.channel,
            },
            "subtitle_enable": True,
            "subtitle_type": "word",
            "output_format": "hex",
            "language_boost": "Chinese",
        }
        if pronunciation_tones:
            payload["pronunciation_dict"] = {"tone": pronunciation_tones}
        response = self._post("/v1/t2a_v2", payload)
        audio_hex = (response.get("data") or {}).get("audio")
        if not isinstance(audio_hex, str) or not audio_hex:
            raise ProviderError("MiniMax response did not contain hex audio")
        try:
            audio = bytes.fromhex(audio_hex)
        except ValueError as exc:
            raise ProviderError("MiniMax returned malformed hex audio") from exc
        if len(audio) < 44:
            raise ProviderError("MiniMax audio payload is unexpectedly short")

        extra = response.get("extra_info") or {}
        metadata = {
            "trace_id": response.get("trace_id"),
            "service_audio_length_ms": extra.get("audio_length"),
            "audio_size": len(audio),
        }
        return audio, metadata


def synthesis_cache_key(
    text: str, voice: VoiceConfig, pronunciation_tones: list[str] | None = None
) -> str:
    payload = {
        "text": text,
        "voice": asdict(voice),
        "pronunciation_tones": pronunciation_tones or [],
        "provider": "minimax-t2a-v2",
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
