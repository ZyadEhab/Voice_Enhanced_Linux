"""
Offline Bilingual Wake Word Listener (Arabic + English)
Uses lightweight energy gating (VAD) + the existing shared faster-whisper model.
"""
from __future__ import annotations

import inspect
import os
import queue
import re
import threading
import time
from collections import deque
from typing import Callable, Optional

import numpy as np

from .interface import CHANNELS, DTYPE, SAMPLE_RATE, transcribe
from .recorder import SILENCE_RMS, block_rms, has_speech

WAKE_PHRASES_EN = (
    "hello linux",
    "hey linux",
    "hi linux",
    "linux",
    "lenox",
    "lenux",
    "linox",
    "linx",
)

WAKE_PHRASES_AR = (
    "مرحبا لينكس",
    "اهلا لينكس",
    "يا لينكس",
    "لينكس",
    "لينوكس",
    "لينيكس",
    "لنكس",
)

_AR_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670]")
_PUNCT = re.compile(r"[^\w\s\u0600-\u06FF]")


def _normalize_text(text: str) -> str:
    t = text.strip().lower()
    t = _AR_DIACRITICS.sub("", t)
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ى", "ي").replace("ة", "ه")
    t = _PUNCT.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip()


def detect_wake_language(text: str) -> Optional[str]:
    norm = _normalize_text(text)
    if not norm:
        return None
    for phrase in WAKE_PHRASES_AR:
        if phrase in norm:
            return "ar"
    for phrase in WAKE_PHRASES_EN:
        if re.search(rf"(?:^|\s){re.escape(phrase)}(?:$|\s)", norm):
            return "en"
    return None


def matches_wake_word(text: str) -> bool:
    return detect_wake_language(text) is not None


def _speak_wake_reply(wake_lang: str) -> None:
    reply = "أهلاً" if wake_lang == "ar" else "Hello"
    t0 = time.monotonic()
    try:
        from tts.speaker import speak

        params = inspect.signature(speak).parameters
        kwargs = {}
        if "language" in params:
            kwargs["language"] = wake_lang
        elif "lang" in params:
            kwargs["lang"] = wake_lang
        if "blocking" in params:
            kwargs["blocking"] = True
        elif "wait" in params:
            kwargs["wait"] = True
        speak(reply, **kwargs)
    except Exception as exc:
        print(f"[WakeWord] TTS reply error: {exc}", flush=True)
        return

    elapsed = time.monotonic() - t0
    # Wait briefly if speak() runs asynchronously so the mic does not capture the reply
    if elapsed < 0.35:
        time.sleep(0.85)
    else:
        time.sleep(0.18)


class WakeWordListener:
    def __init__(
        self,
        on_wake: Callable[[Optional[str]], None],
        is_paused: Callable[[], bool],
        get_language: Optional[Callable[[], str]] = None,
        threshold: Optional[float] = None,
    ):
        self._on_wake = on_wake
        self._is_paused = is_paused
        self._get_language = get_language
        default_thr = max(SILENCE_RMS * 0.75, 0.004)
        self._threshold = float(
            threshold if threshold is not None else os.environ.get("VEL_WAKE_THRESHOLD", str(default_thr))
        )
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, name="wake-word", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def _capture_utterance(self) -> Optional[np.ndarray]:
        import sounddevice as sd

        block_s = 0.2
        blocksize = int(SAMPLE_RATE * block_s)
        q: "queue.Queue[np.ndarray]" = queue.Queue()

        def callback(indata, frames, time_info, status):
            q.put(indata.copy())

        pre_roll: deque = deque(maxlen=4)
        recorded: list = []
        triggered = False
        silent_blocks = 0
        max_blocks = int(2.2 / block_s)
        silence_limit = int(0.5 / block_s)

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            blocksize=blocksize,
            latency="high",
            callback=callback,
        ):
            while not self._stop_event.is_set() and not self._is_paused():
                try:
                    block = q.get(timeout=0.2)
                except queue.Empty:
                    continue

                rms = block_rms(block)
                if not triggered:
                    pre_roll.append(block)
                    if rms >= self._threshold:
                        triggered = True
                        recorded.extend(pre_roll)
                        silent_blocks = 0
                else:
                    recorded.append(block)
                    if rms < self._threshold * 0.7:
                        silent_blocks += 1
                    else:
                        silent_blocks = 0

                    if silent_blocks >= silence_limit or len(recorded) >= max_blocks:
                        return np.concatenate(recorded, axis=0)
        return None

    def _loop(self) -> None:
        time.sleep(2.0)
        print(f"[WakeWord] Ready & listening (threshold={self._threshold:.4f})", flush=True)
        was_paused = False
        while not self._stop_event.is_set():
            if self._is_paused():
                was_paused = True
                time.sleep(0.25)
                continue
            if was_paused:
                was_paused = False
                time.sleep(0.8)
                if self._is_paused():
                    continue

            try:
                audio = self._capture_utterance()
            except Exception as exc:
                print(f"[WakeWord] Mic error: {exc}", flush=True)
                time.sleep(2.0)
                continue

            if audio is None or self._stop_event.is_set() or self._is_paused():
                continue

            if not has_speech(audio, threshold=self._threshold * 0.5):
                continue

            print("[WakeWord] Voice detected, checking wake word...", flush=True)
            ui_lang = self._get_language() if self._get_language else None
            try:
                text, lang = transcribe(audio, language=ui_lang)
            except Exception as exc:
                print(f"[WakeWord] Transcribe error: {exc}", flush=True)
                time.sleep(0.5)
                continue

            detected = detect_wake_language(text or "")
            wake_lang = (ui_lang if ui_lang in ("ar", "en") else detected) if detected else None
            status = f"TRIGGERED ({wake_lang})" if wake_lang else "ignored"
            print(f"[WakeWord] Heard ({lang}): {text!r} -> {status}", flush=True)
            if wake_lang and not self._is_paused():
                _speak_wake_reply(wake_lang)
                self._on_wake(wake_lang)
                time.sleep(1.0)
