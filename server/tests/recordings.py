"""Recorded sound for the call tests: speech, a noisy room, two people at once. Made when the tests run, so no voice is kept in the project.

On a Mac the speech comes from the computer's own voices. Elsewhere it is a buzz with the rhythm of speech.
"""
import array
import functools
import math
import random
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

RATE = 16000


def quiet(seconds: float) -> array.array:
    """An empty room, which is never perfectly silent."""
    r = random.Random(1)
    return array.array("h", (r.randint(-12, 12) for _ in range(int(seconds * RATE))))


@functools.cache
def _said(text: str, voice: str) -> bytes:
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "said.wav"
        if shutil.which("say") and not subprocess.run(["say", "-v", voice, "-o", file, f"--data-format=LEI16@{RATE}", "--", text], capture_output=True).returncode:
            with wave.open(str(file)) as f:
                return f.readframes(f.getnframes())
    pitch = 95 if voice == "Rishi" else 190
    return array.array("h", (int(9000 * math.sin(i * 2 * math.pi * pitch / RATE) ** 3 * abs(math.sin(i * 11 / RATE))) for i in range(int(RATE * 0.065 * len(text))))).tobytes()


def speech(text: str, voice: str = "Rishi", loud: float = 1.0) -> array.array:
    sound = array.array("h", _said(text, voice))
    top = max(map(abs, sound)) or 1
    return array.array("h", (int(s * 14000 * loud / top) for s in sound))


def noise(seconds: float, loud: float = 0.12) -> array.array:
    """A busy street: a low rumble, with bangs."""
    r, out, level = random.Random(2), array.array("h"), 0.0
    for i in range(int(seconds * RATE)):
        level = 0.97 * level + 0.03 * r.uniform(-1, 1)
        bang = 3 if i % (RATE * 2) < RATE * 0.35 else 1
        out.append(int(max(-1, min(1, level * 6 * bang * loud)) * 32000))
    return out


def together(*sounds: array.array) -> array.array:
    """Several sounds at the same time."""
    longest = max(map(len, sounds))
    return array.array("h", (max(-32768, min(32767, sum(s[i] for s in sounds if i < len(s)))) for i in range(longest)))


def after(*parts: array.array) -> array.array:
    out = array.array("h")
    for p in parts:
        out.extend(p)
    return out


def save(sound: array.array, file: Path) -> None:
    with wave.open(str(file), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(sound.tobytes())
