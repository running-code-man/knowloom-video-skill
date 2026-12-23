"""Voice-provider selection and OpenAI-compatible Qwen TTS checks."""

import io
import json
import os
import threading
import unittest
import wave
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from tools import speak


def wav_bytes(rate=24_000, channels=1, seconds=0.05):
    count = max(1, round(rate * seconds))
    tone = 10_000 * np.sin(2 * np.pi * 220 * np.arange(count) / rate)
    samples = np.rint(tone).astype("<i2")
    if channels > 1:
        samples = np.repeat(samples[:, None], channels, axis=1).reshape(-1)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setparams((channels, 2, rate, len(tone), "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())
    return buffer.getvalue()


@contextmanager
def audio_server(status=200, body=None):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            requests.append(
                {
                    "path": self.path,
                    "headers": dict(self.headers),
                    "json": json.loads(self.rfile.read(length).decode("utf-8")),
                }
            )
            if body is None and status == 200:
                payload = json.dumps(
                    {
                        "output": {
                            "audio": {
                                "data": "",
                                "url": (
                                    f"http://127.0.0.1:{self.server.server_port}"
                                    f"/download/{len(requests)}.wav"
                                ),
                            },
                            "finish_reason": "stop",
                        }
                    }
                ).encode("utf-8")
                content_type = "application/json"
            else:
                payload = wav_bytes() if body is None else body
                content_type = "audio/wav" if status == 200 else "application/json"
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            requests.append({"method": "GET", "path": self.path})
            payload = wav_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/compatible-mode/v1", requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


class FakeAudio:
    sample_rate = 16_000
    samples = np.asarray(
        8_000 * np.sin(2 * np.pi * 180 * np.arange(800) / sample_rate),
        dtype=np.float32,
    )


class FakeKokoro:
    def __init__(self):
        self.calls = []

    def generate(self, text, **kwargs):
        self.calls.append((text, kwargs))
        return FakeAudio()


class VoiceProviders(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.film = self.root / "film.json"
        self.film.write_text(
            json.dumps(
                {"shots": [{"say": "第一句旁白。"}, {"say": "第二句旁白。"}]},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        self.config = self.root / "voice.json"

    def write_config(
        self,
        base_url,
        env_name="KNOWLOOM_TEST_TTS_KEY",
        instruction=None,
    ):
        qwen = {
            "base_url": base_url,
            "api_key_env": env_name,
            "voice": "longanlufeng",
            "speed": 0.96,
            "models": {"tts": "qwen-audio-3.0-tts-plus"},
        }
        if instruction is not None:
            qwen["instruction"] = instruction
        self.config.write_text(
            json.dumps(
                {"provider": "qwen", "qwen": qwen},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    def args(self, **overrides):
        values = {
            "film": self.film,
            "model": None,
            "provider": "auto",
            "config": self.config,
            "sid": 3,
            "speed": None,
            "threads": 1,
            "force": False,
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_config_requires_key_environment(self):
        self.write_config("https://example.test/compatible-mode/v1")
        with patch.dict(os.environ, {"KNOWLOOM_TEST_TTS_KEY": ""}):
            with self.assertRaisesRegex(speak.ProviderUnavailable, "KNOWLOOM_TEST_TTS_KEY"):
                speak.qwen_settings(self.config)
        with patch.dict(os.environ, {"KNOWLOOM_TEST_TTS_KEY": "secret"}):
            settings = speak.qwen_settings(self.config)
        self.assertEqual(
            settings.endpoint,
            "https://example.test/api/v1/services/audio/tts/SpeechSynthesizer",
        )
        self.assertEqual(settings.model, "qwen-audio-3.0-tts-plus")
        self.assertEqual(settings.voice, "longanlufeng")
        self.assertEqual(settings.speed, 0.96)

    def test_auto_prefers_qwen_and_uses_native_http_tts_api(self):
        with audio_server() as (base_url, requests):
            self.write_config(base_url)
            with patch.dict(
                os.environ,
                {"KNOWLOOM_TEST_TTS_KEY": "secret"},
            ):
                speak.render(self.args())
        posts = [request for request in requests if request.get("method", "POST") == "POST"]
        downloads = [request for request in requests if request.get("method") == "GET"]
        self.assertEqual(len(posts), 2)
        self.assertEqual(len(downloads), 2)
        self.assertEqual(
            posts[0]["path"],
            "/api/v1/services/audio/tts/SpeechSynthesizer",
        )
        self.assertEqual(
            posts[0]["headers"]["Authorization"],
            "Bearer secret",
        )
        self.assertEqual(
            posts[0]["json"],
            {
                "model": "qwen-audio-3.0-tts-plus",
                "input": {
                    "text": "第一句旁白。",
                    "voice": "longanlufeng",
                    "format": "wav",
                    "sample_rate": 24_000,
                    "rate": 0.96,
                },
            },
        )
        self.assertEqual(downloads[0]["path"], "/download/1.wav")
        for name in ("01.wav", "02.wav"):
            with wave.open(str(self.root / "voice" / name), "rb") as audio:
                self.assertEqual(audio.getnchannels(), 1)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.getframerate(), 24_000)

    def test_instruction_is_forwarded_in_request(self):
        instruction = "请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。"
        with audio_server() as (base_url, requests):
            self.write_config(base_url, instruction=instruction)
            with patch.dict(
                os.environ,
                {"KNOWLOOM_TEST_TTS_KEY": "secret"},
            ):
                speak.render(self.args())
        posts = [request for request in requests if request.get("method", "POST") == "POST"]
        self.assertEqual(
            posts[0]["json"]["input"]["instruction"],
            instruction,
        )

    def test_shipped_config_embeds_warm_storyteller_default(self):
        config = Path(__file__).resolve().parents[1] / "config" / "voice.json"
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "unused"}):
            settings = speak.qwen_settings(config)
        self.assertEqual(settings.voice, "longanlufeng")
        self.assertEqual(
            settings.instruction,
            "请用温暖柔和的讲故事语气，像老师面对孩子慢慢解释。",
        )
        self.assertIsNone(settings.speed)

    def test_missing_key_uses_existing_kokoro_flow(self):
        self.write_config("https://example.test/compatible-mode/v1")
        fake = FakeKokoro()
        with patch.dict(os.environ, {"KNOWLOOM_TEST_TTS_KEY": ""}), patch.object(
            speak, "engine", return_value=fake
        ) as factory:
            speak.render(self.args(model=Path("unused-kokoro")))
        factory.assert_called_once()
        self.assertEqual(
            [text for text, _ in fake.calls],
            ["第一句旁白。", "第二句旁白。"],
        )
        self.assertTrue((self.root / "voice" / "01.wav").is_file())
        self.assertTrue((self.root / "voice" / "02.wav").is_file())

    def test_rejected_key_falls_back_to_kokoro(self):
        error = json.dumps({"error": {"message": "invalid api key"}}).encode("utf-8")
        with audio_server(status=401, body=error) as (base_url, requests):
            self.write_config(base_url)
            fake = FakeKokoro()
            with patch.dict(
                os.environ,
                {"KNOWLOOM_TEST_TTS_KEY": "wrong"},
            ), patch.object(speak, "engine", return_value=fake):
                speak.render(self.args(model=Path("unused-kokoro")))
        posts = [request for request in requests if request.get("method", "POST") == "POST"]
        self.assertEqual(len(posts), 1)
        self.assertEqual(len(fake.calls), 2)

    def test_failed_remote_batch_preserves_existing_voice_files(self):
        error = json.dumps({"error": {"message": "invalid api key"}}).encode("utf-8")
        output = self.root / "voice"
        output.mkdir()
        (output / "01.wav").write_bytes(b"original one")
        (output / "02.wav").write_bytes(b"original two")
        with audio_server(status=401, body=error) as (base_url, _):
            self.write_config(base_url)
            with patch.dict(
                os.environ,
                {"KNOWLOOM_TEST_TTS_KEY": "wrong"},
            ):
                with self.assertRaisesRegex(speak.ProviderUnavailable, "pass --model"):
                    speak.render(self.args(force=True))
        self.assertEqual((output / "01.wav").read_bytes(), b"original one")
        self.assertEqual((output / "02.wav").read_bytes(), b"original two")

    def test_explicit_qwen_mode_never_falls_back(self):
        self.write_config("https://example.test/compatible-mode/v1")
        fake = FakeKokoro()
        with patch.dict(os.environ, {"KNOWLOOM_TEST_TTS_KEY": ""}), patch.object(
            speak, "engine", return_value=fake
        ):
            with self.assertRaisesRegex(speak.ProviderUnavailable, "not set"):
                speak.render(
                    self.args(provider="qwen", model=Path("unused-kokoro"))
                )
        self.assertEqual(fake.calls, [])

    def test_nonstandard_wav_is_normalized_to_mono_24khz(self):
        source = self.root / "source.wav"
        data = wav_bytes(rate=16_000, channels=2, seconds=0.1)
        source.write_bytes(data)
        target = self.root / "normalized.wav"
        duration = speak._write_wav_any(data, target)
        self.assertAlmostEqual(duration, 0.1, places=2)
        with wave.open(str(target), "rb") as audio:
            self.assertEqual(audio.getnchannels(), 1)
            self.assertEqual(audio.getsampwidth(), 2)
            self.assertEqual(audio.getframerate(), 24_000)
            self.assertAlmostEqual(audio.getnframes() / audio.getframerate(), 0.1, places=2)


if __name__ == "__main__":
    unittest.main()
