from functools import lru_cache
from threading import Lock

import numpy as np
from faster_whisper import WhisperModel

lock = Lock()


@lru_cache
def recognizer():
    return WhisperModel("weights/speech", device="cpu", compute_type="int8",
                        cpu_threads=3, local_files_only=True)


def transcribe(audio):
    samples = np.frombuffer(audio, dtype="<i2").astype(np.float32) / 32768
    if np.max(np.abs(samples)) < 0.01:
        return ""
    with lock:
        segments, _ = recognizer().transcribe(samples, language="en", beam_size=3,
                                             condition_on_previous_text=False)
        return " ".join(s.text for s in segments if s.no_speech_prob < 0.65).strip()
