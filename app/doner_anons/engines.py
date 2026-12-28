"""Ses motorları. Hepsi aynı arayüzü sunar: synth(metin, hız) -> ses dosyası baytları.

Yeni bir motor eklemek için Engine sınıfından türetip ENGINES listesine ekleyin.
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from xml.sax.saxutils import escape

from . import audio


class EngineError(Exception):
    """Kullanıcıya gösterilebilecek, Türkçe açıklamalı motor hatası."""


class Engine:
    id = ""
    name = ""
    description = ""
    online = True
    fields: list[tuple[str, str, str]] = []  # (anahtar, etiket, tür: text|secret)
    voices: list[tuple[str, str]] = []       # (değer, açıklama)

    def __init__(self, opts: dict):
        self.opts = opts or {}

    @property
    def voice(self) -> str:
        return (self.opts.get("voice") or "").strip()

    def identity(self) -> str:
        """Önbellek anahtarının parçası: aynı motor + ses + metin = aynı kayıt."""
        return f"{self.id}|{self.voice}"

    def synth(self, text: str, rate: int) -> bytes:
        raise NotImplementedError


def _http(url: str, body: dict | bytes, headers: dict, timeout: float = 30.0) -> bytes:
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    h = {"User-Agent": "DonerAnons/1.0"}
    if not isinstance(body, bytes):
        h["Content-Type"] = "application/json; charset=utf-8"
    h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:400].decode("utf-8", "replace")
        if e.code in (401, 403):
            raise EngineError(f"Anahtar kabul edilmedi ({e.code}). Ayarlar'daki anahtarı kontrol edin. {detail}")
        if e.code == 429:
            raise EngineError("Kullanım sınırı doldu (429). Biraz sonra tekrar deneyin.")
        raise EngineError(f"Sunucu hatası {e.code}: {detail}")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise EngineError(f"Bağlantı kurulamadı: {getattr(e, 'reason', e)}")


# ---------------------------------------------------------------- Microsoft Edge (varsayılan)
class EdgeEngine(Engine):
    id = "edge"
    name = "Microsoft Emel (ücretsiz, internet)"
    description = ("Microsoft'un sinirsel Türkçe sesleri. Anahtar gerekmez, ücretsizdir; internet ister. "
                   "Edge tarayıcısının sesli okuma servisini kullanır (resmî olmayan uç nokta).")
    voices = [("tr-TR-EmelNeural", "Emel (kadın)"), ("tr-TR-AhmetNeural", "Ahmet (erkek)")]

    def synth(self, text: str, rate: int) -> bytes:
        try:
            import edge_tts
        except ImportError as e:  # pragma: no cover
            raise EngineError(f"edge-tts kurulu değil: {e}")

        async def run() -> bytes:
            comm = edge_tts.Communicate(text, self.voice or "tr-TR-EmelNeural", rate=f"{int(rate):+d}%")
            chunks = []
            async for chunk in comm.stream():
                if chunk.get("type") == "audio":
                    chunks.append(chunk["data"])
            return b"".join(chunks)

        try:
            data = asyncio.run(asyncio.wait_for(run(), timeout=40))
        except EngineError:
            raise
        except Exception as e:
            raise EngineError(f"Microsoft ses servisine ulaşılamadı: {e.__class__.__name__}: {e}")
        if not data:
            raise EngineError("Microsoft ses servisi boş yanıt döndü.")
        return data


# ---------------------------------------------------------------- Google Cloud Text-to-Speech
class GoogleEngine(Engine):
    id = "google"
    name = "Google Cloud (API anahtarı)"
    description = ("Google'ın resmî ses servisi. Google Cloud'da 'Text-to-Speech API' açık bir API anahtarı ister. "
                   "Aylık ücretsiz kotası vardır; kotayı aşınca ücretlidir.")
    fields = [("api_key", "API anahtarı", "secret")]
    voices = [
        ("tr-TR-Wavenet-A", "Wavenet A (kadın)"),
        ("tr-TR-Wavenet-C", "Wavenet C (kadın)"),
        ("tr-TR-Wavenet-D", "Wavenet D (kadın)"),
        ("tr-TR-Standard-A", "Standard A (kadın, ucuz)"),
        ("tr-TR-Chirp3-HD-Kore", "Chirp3 HD Kore (kadın)"),
        ("tr-TR-Chirp3-HD-Leda", "Chirp3 HD Leda (kadın)"),
        ("tr-TR-Chirp3-HD-Aoede", "Chirp3 HD Aoede (kadın)"),
    ]

    def synth(self, text: str, rate: int) -> bytes:
        key = (self.opts.get("api_key") or "").strip()
        if not key:
            raise EngineError("Google API anahtarı girilmemiş (Ayarlar).")
        cfg = {"audioEncoding": "LINEAR16", "sampleRateHertz": audio.RATE}
        if rate:
            cfg["speakingRate"] = round(max(0.25, 1 + rate / 100), 2)
        body = {"input": {"text": text},
                "voice": {"languageCode": "tr-TR", "name": self.voice or "tr-TR-Wavenet-A"},
                "audioConfig": cfg}
        raw = _http("https://texttospeech.googleapis.com/v1/text:synthesize", body, {"X-Goog-Api-Key": key})
        try:
            return base64.b64decode(json.loads(raw)["audioContent"])
        except (KeyError, ValueError) as e:
            raise EngineError(f"Google yanıtı anlaşılamadı: {e}")


# ---------------------------------------------------------------- Gemini TTS
class GeminiEngine(Engine):
    id = "gemini"
    name = "Google Gemini (API anahtarı)"
    description = ("Gemini'nin konuşma modeli. Google AI Studio'dan alınan Gemini API anahtarı ister. "
                   "Çok doğal okur ama her anons birkaç saniye sürebilir; ücretsiz katmanın günlük sınırı vardır.")
    fields = [("api_key", "Gemini API anahtarı", "secret"), ("model", "Model", "text"),
              ("style", "Okuma tarzı (isteğe bağlı)", "text")]
    voices = [("Kore", "Kore (kadın, net)"), ("Leda", "Leda (kadın, genç)"), ("Aoede", "Aoede (kadın, ferah)"),
              ("Zephyr", "Zephyr (kadın, parlak)"), ("Callirrhoe", "Callirrhoe (kadın, rahat)"),
              ("Despina", "Despina (kadın, yumuşak)"), ("Sulafat", "Sulafat (kadın, sıcak)")]

    def identity(self) -> str:
        return f"{super().identity()}|{self.opts.get('model')}|{self.opts.get('style')}"

    def synth(self, text: str, rate: int) -> bytes:
        key = (self.opts.get("api_key") or "").strip()
        if not key:
            raise EngineError("Gemini API anahtarı girilmemiş (Ayarlar).")
        model = (self.opts.get("model") or "gemini-2.5-flash-preview-tts").strip()
        style = (self.opts.get("style") or "").strip()
        if rate > 10:
            style = (style + " Speak a little faster.").strip()
        elif rate < -10:
            style = (style + " Speak a little slower.").strip()
        prompt = f"{style}\n{text}" if style else text
        body = {"contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig":
                                                                      {"voiceName": self.voice or "Kore"}}}}}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        raw = _http(url, body, {"x-goog-api-key": key}, timeout=60)
        try:
            part = json.loads(raw)["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            mime = part.get("mimeType", "")
        except (KeyError, IndexError, ValueError) as e:
            raise EngineError(f"Gemini yanıtı anlaşılamadı: {e}")
        rate_hz = 24000
        if "rate=" in mime:
            try:
                rate_hz = int(mime.split("rate=")[1].split(";")[0])
            except ValueError:
                pass
        return audio.pcm16_to_wav_bytes(pcm, rate_hz)


# ---------------------------------------------------------------- Azure Speech
class AzureEngine(Engine):
    id = "azure"
    name = "Microsoft Azure (anahtar)"
    description = ("Emel sesinin resmî, sözleşmeli sürümü. Azure Speech anahtarı ve bölgesi ister; "
                   "aylık ücretsiz kotası vardır.")
    fields = [("key", "Azure Speech anahtarı", "secret"), ("region", "Bölge (ör. westeurope)", "text")]
    voices = [("tr-TR-EmelNeural", "Emel (kadın)"), ("tr-TR-AhmetNeural", "Ahmet (erkek)")]

    def synth(self, text: str, rate: int) -> bytes:
        key = (self.opts.get("key") or "").strip()
        region = (self.opts.get("region") or "westeurope").strip()
        if not key:
            raise EngineError("Azure anahtarı girilmemiş (Ayarlar).")
        ssml = ("<speak version='1.0' xml:lang='tr-TR'>"
                f"<voice name='{escape(self.voice or 'tr-TR-EmelNeural')}'>"
                f"<prosody rate='{int(rate):+d}%'>{escape(text)}</prosody></voice></speak>")
        return _http(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1", ssml.encode("utf-8"),
                     {"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/ssml+xml",
                      "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm"})


# ---------------------------------------------------------------- VoxCPM2 (yerel, NVIDIA)
class VoxCPMEngine(Engine):
    id = "voxcpm"
    name = "VoxCPM2 (yerel, NVIDIA ekran kartı)"
    description = ("alexturkey/voxcpm2-turkce-ses-tasarimi projesinin yerel sunucusuna bağlanır. "
                   "En az 4 GB NVIDIA ekran kartı ister ve o program açık olmalıdır (baslat.bat). "
                   "Bir anons ilk kez 5-15 saniyede hazırlanır; sonra önbellekten anında çalar.")
    online = False
    fields = [("url", "Sunucu adresi", "text")]
    voices = [("hazir/cekici_spiker", "Çekici spiker (kadın)"), ("hazir/belgesel_hanim", "Belgesel hanım (kadın)")]

    def synth(self, text: str, rate: int) -> bytes:
        base = (self.opts.get("url") or "http://127.0.0.1:8765").rstrip("/")
        lines = [s.strip() for s in text.replace("!", ".").split(".") if s.strip()]
        metin = "\n".join(f"{s}." for s in lines) or text
        raw = _http(f"{base}/api/oku", {"ses": self.voice or "hazir/cekici_spiker", "metin": metin}, {}, timeout=15)
        job = json.loads(raw)
        if job.get("hata"):
            raise EngineError(f"VoxCPM2: {job['hata']}")
        is_id = job.get("is")
        deadline = time.time() + 180
        while time.time() < deadline:
            time.sleep(0.7)
            try:
                with urllib.request.urlopen(f"{base}/api/is/{is_id}", timeout=10) as r:
                    st = json.loads(r.read())
            except (urllib.error.URLError, OSError) as e:
                raise EngineError(f"VoxCPM2 sunucusuna ulaşılamadı: {e}")
            if st.get("durum") == "bitti":
                with urllib.request.urlopen(f"{base}/okuma/{is_id}/okuma.wav", timeout=30) as r:
                    return r.read()
            if st.get("durum") == "hata":
                raise EngineError(f"VoxCPM2 hata verdi: {st.get('hata') or st}")
        raise EngineError("VoxCPM2 zamanında yanıt vermedi.")


# ---------------------------------------------------------------- Windows'un kendi sesi (çevrimdışı)
class WindowsEngine(Engine):
    id = "windows"
    name = "Windows sesi (çevrimdışı)"
    description = ("İnternetsiz çalışır. Windows'ta Türkçe olarak yalnız erkek 'Tolga' sesi vardır "
                   "(Ayarlar > Saat ve dil > Konuşma > Ses ekle > Türkçe). İnternet kesilince yedek olarak kullanılır.")
    online = False
    fields = []
    voices = [("", "Otomatik (Türkçe varsa o)"), ("Tolga", "Tolga (erkek)")]

    def synth(self, text: str, rate: int) -> bytes:
        if sys.platform != "win32":
            raise EngineError("Windows sesi yalnız Windows'ta çalışır.")
        errors = []
        try:
            return _winrt_synth(text, self.voice, rate)
        except Exception as e:  # winrt yoksa ya da başarısızsa SAPI'yi dene
            errors.append(f"OneCore: {e}")
        try:
            return _sapi_synth(text, self.voice, rate)
        except Exception as e:
            errors.append(f"SAPI: {e}")
        raise EngineError("Windows sesi çalışmadı. " + " | ".join(errors))


def list_windows_voices() -> list[str]:
    if sys.platform != "win32":
        return []
    try:
        from winrt.windows.media.speechsynthesis import SpeechSynthesizer

        return [f"{v.display_name} ({v.language})" for v in SpeechSynthesizer.all_voices]
    except Exception:
        return []


def _winrt_synth(text: str, voice: str, rate: int) -> bytes:
    from winrt.windows.media.speechsynthesis import SpeechSynthesizer
    from winrt.windows.storage.streams import DataReader

    async def run() -> bytes:
        synth = SpeechSynthesizer()
        chosen = None
        all_voices = list(SpeechSynthesizer.all_voices)
        if voice:
            chosen = next((v for v in all_voices if voice.lower() in v.display_name.lower()), None)
        if chosen is None:
            chosen = next((v for v in all_voices if v.language.lower().startswith("tr")), None)
        if chosen is not None:
            synth.voice = chosen
        if rate:
            synth.options.speaking_rate = max(0.5, min(3.0, 1 + rate / 100))
        stream = await synth.synthesize_text_to_stream_async(text)
        size = stream.size
        reader = DataReader(stream.get_input_stream_at(0))
        await reader.load_async(size)
        buf = bytearray(size)
        reader.read_bytes(buf)
        return bytes(buf)

    data = asyncio.run(run())
    if not data or data[:4] != b"RIFF":
        raise EngineError("OneCore boş ses döndürdü")
    return data


def _sapi_synth(text: str, voice: str, rate: int) -> bytes:
    fd, path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    txt_fd, txt_path = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(txt_fd, "w", encoding="utf-8") as f:
        f.write(text)
    sapi_rate = max(-10, min(10, round(rate / 10)))
    ps = (
        "Add-Type -AssemblyName System.Speech;"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
        "$v = $s.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'tr*' -or "
        "($env:DA_VOICE -and $_.VoiceInfo.Name -like ('*' + $env:DA_VOICE + '*')) } | Select-Object -First 1;"
        "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) };"
        f"$s.Rate = {sapi_rate};"
        "$s.SetOutputToWaveFile($env:DA_OUT);"
        "$s.Speak([IO.File]::ReadAllText($env:DA_TXT, [Text.Encoding]::UTF8));"
        "$s.Dispose()"
    )
    env = dict(os.environ, DA_OUT=path, DA_TXT=txt_path, DA_VOICE=voice or "")
    try:
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                       check=True, capture_output=True, timeout=60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        with open(path, "rb") as f:
            data = f.read()
    finally:
        for p in (path, txt_path):
            try:
                os.remove(p)
            except OSError:
                pass
    if len(data) < 100:
        raise EngineError("SAPI boş ses döndürdü")
    return data


ENGINES = [EdgeEngine, GoogleEngine, GeminiEngine, AzureEngine, VoxCPMEngine, WindowsEngine]
BY_ID = {e.id: e for e in ENGINES}


def make(engine_id: str, cfg: dict) -> Engine:
    cls = BY_ID.get(engine_id, EdgeEngine)
    return cls(cfg.get("engines", {}).get(cls.id, {}))
