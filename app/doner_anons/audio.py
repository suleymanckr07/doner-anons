"""Ses çözme, anons birleştirme (ding-dong + tekrar) ve çalma."""
from __future__ import annotations

import array
import io
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import wave

RATE = 24000  # tüm motorların çıktısı bu örnekleme hızına çevrilir (mono, 16 bit)


def decode(data: bytes) -> array.array:
    """MP3 / WAV / FLAC / OGG baytlarını 24 kHz mono 16-bit örneklere çevirir."""
    # Önce düz PCM WAV ise standart kütüphaneyle dene (bağımlılıksız yol).
    if data[:4] == b"RIFF":
        try:
            with wave.open(io.BytesIO(data)) as w:
                if w.getsampwidth() == 2 and w.getnchannels() == 1 and w.getframerate() == RATE:
                    samples = array.array("h")
                    samples.frombytes(w.readframes(w.getnframes()))
                    if sys.byteorder == "big":
                        samples.byteswap()
                    return samples
        except (wave.Error, EOFError):
            pass
    import miniaudio  # MP3 ve diğer biçimler, gerekirse yeniden örnekleme

    decoded = miniaudio.decode(
        data,
        output_format=miniaudio.SampleFormat.SIGNED16,
        nchannels=1,
        sample_rate=RATE,
    )
    return array.array("h", decoded.samples)


def pcm16_to_wav_bytes(pcm: bytes, rate: int = RATE, channels: int = 1) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def write_wav(path: str, samples: array.array) -> None:
    data = samples
    if sys.byteorder == "big":
        data = array.array("h", samples)
        data.byteswap()
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    os.replace(tmp, path)


def read_wav(path: str) -> array.array:
    with open(path, "rb") as f:
        return decode(f.read())


def silence(seconds: float) -> array.array:
    return array.array("h", bytes(2 * int(RATE * max(0.0, seconds))))


def chime() -> array.array:
    """Restoranlarda alışılmış iki tonlu 'ding-dong' sesi (üretilir, dosya gerekmez)."""
    out = array.array("h")
    for freq, dur in ((880.0, 0.55), (659.25, 0.85)):
        n = int(RATE * dur)
        for i in range(n):
            t = i / RATE
            env = math.exp(-3.2 * t) * min(1.0, i / (RATE * 0.005))
            v = (math.sin(2 * math.pi * freq * t)
                 + 0.35 * math.sin(2 * math.pi * freq * 2 * t)
                 + 0.12 * math.sin(2 * math.pi * freq * 3 * t))
            out.append(int(max(-1.0, min(1.0, 0.33 * env * v)) * 32767))
    out.extend(silence(0.25))
    return out


_CHIME_CACHE: array.array | None = None


def build_announcement(speech: array.array, *, use_chime: bool, repeat: int,
                       gap: float, volume: int) -> array.array:
    global _CHIME_CACHE
    out = array.array("h")
    out.extend(silence(0.08))
    if use_chime:
        if _CHIME_CACHE is None:
            _CHIME_CACHE = chime()
        out.extend(_CHIME_CACHE)
    for i in range(max(1, repeat)):
        if i:
            out.extend(silence(gap))
        out.extend(speech)
    out.extend(silence(0.15))
    return scale(out, volume)


def scale(samples: array.array, volume: int) -> array.array:
    if volume == 100:
        return samples
    k = max(0.0, volume) / 100.0
    return array.array("h", (max(-32768, min(32767, int(s * k))) for s in samples))


def duration(samples: array.array) -> float:
    return len(samples) / RATE


class Player:
    """Tek seferde bir ses çalar; stop() ile kesilebilir."""

    def __init__(self) -> None:
        self._stop = threading.Event()
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._tmpdir = tempfile.mkdtemp(prefix="doneranons_")

    def play(self, samples: array.array) -> bool:
        """Sesi çalar ve bitene kadar bekler. Durdurulduysa False döner."""
        self._stop.clear()
        path = os.path.join(self._tmpdir, f"anons_{threading.get_ident()}.wav")
        write_wav(path, samples)
        length = duration(samples)
        if sys.platform == "win32":
            import winsound

            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
            stopped = self._stop.wait(length + 0.1)
            if stopped:
                winsound.PlaySound(None, 0)
            return not stopped
        player = shutil.which("afplay") or shutil.which("aplay") or shutil.which("paplay")
        if not player:
            # Ses aygıtı yok (ör. test ortamı): süre kadar bekle.
            return not self._stop.wait(length)
        with self._lock:
            self._proc = subprocess.Popen([player, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while self._proc.poll() is None:
            if self._stop.wait(0.05):
                self._proc.terminate()
                return False
        return True

    def stop(self) -> None:
        self._stop.set()
        if sys.platform == "win32":
            try:
                import winsound

                winsound.PlaySound(None, 0)
            except Exception:
                pass
        with self._lock:
            if self._proc and self._proc.poll() is None:
                self._proc.terminate()

