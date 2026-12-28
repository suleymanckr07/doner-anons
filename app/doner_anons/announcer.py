"""Anons kuyruğu, önbellek ve önden hazırlama.

Her metin bir kez seslendirilir ve önbelleğe yazılır; aynı anons tekrar istendiğinde
internete gitmeden anında çalar. "Önden hazırla" ile şablonun 1..N numaralı hâlleri
önceden indirilir, böylece internet kesilse de anonslar aynı kadın sesiyle çalışır.
"""
from __future__ import annotations

import hashlib
import os
import queue
import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from . import audio, config, engines, templates


def cache_key(engine: engines.Engine, rate: int, text: str) -> str:
    raw = f"{engine.identity()}|{rate}|{' '.join(text.split())}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


class Synthesizer:
    """Önbellekli seslendirme. İş parçacığı güvenlidir."""

    def __init__(self, cfg: dict, cache: Path | None = None):
        self.cfg = cfg
        self.cache = cache or config.cache_dir()

    def engine(self) -> engines.Engine:
        return engines.make(self.cfg.get("engine", "edge"), self.cfg)

    def cached_path(self, text: str, engine: engines.Engine | None = None) -> Path:
        engine = engine or self.engine()
        return self.cache / f"{cache_key(engine, int(self.cfg.get('rate', 0)), text)}.wav"

    def speech(self, text: str, allow_fallback: bool = True) -> tuple:
        """Metnin konuşma örneklerini döndürür. İkinci değer: bilgi notu (yedeğe geçildiyse)."""
        eng = self.engine()
        path = self.cached_path(text, eng)
        if path.exists():
            try:
                return audio.read_wav(str(path)), ""
            except Exception:
                path.unlink(missing_ok=True)
        rate = int(self.cfg.get("rate", 0))
        try:
            data = eng.synth(text, rate)
            samples = audio.decode(data)
        except engines.EngineError as e:
            if not (allow_fallback and self.cfg.get("fallback_offline", True) and eng.id != "windows"):
                raise
            win = engines.make("windows", self.cfg)
            wpath = self.cached_path(text, win)
            if wpath.exists():
                return audio.read_wav(str(wpath)), f"{eng.name} kullanılamadı, Windows sesiyle okundu. ({e})"
            try:
                samples = audio.decode(win.synth(text, rate))
            except engines.EngineError as e2:
                raise engines.EngineError(f"{e}\nYedek Windows sesi de çalışmadı: {e2}")
            audio.write_wav(str(wpath), samples)
            return samples, f"{eng.name} kullanılamadı, Windows sesiyle okundu. ({e})"
        if not samples:
            raise engines.EngineError("Ses motoru boş ses döndürdü.")
        audio.write_wav(str(path), samples)
        return samples, ""

    def clear_cache(self) -> int:
        n = 0
        for p in self.cache.glob("*.wav"):
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
        return n

    def cache_size(self) -> tuple[int, int]:
        files = list(self.cache.glob("*.wav"))
        return len(files), sum(f.stat().st_size for f in files if f.exists())


class Announcer(QObject):
    status = Signal(str)            # durum çubuğu metni
    announced = Signal(str)         # çalınan anons metni (geçmiş listesi için)
    warning = Signal(str)           # yedeğe geçme vb. uyarılar
    error = Signal(str)
    busy = Signal(bool)
    prepare_progress = Signal(int, int)   # yapılan, toplam
    prepare_done = Signal(str)

    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self.synth = Synthesizer(cfg)
        self.player = audio.Player()
        self._q: queue.Queue = queue.Queue()
        self._prepare_cancel = threading.Event()
        self._prepare_thread: threading.Thread | None = None
        self.last_text = ""
        threading.Thread(target=self._worker, daemon=True, name="anons").start()

    # ------------------------------------------------------------ dış arayüz
    def announce(self, text: str, *, as_announcement: bool = True) -> None:
        text = " ".join((text or "").split())
        if text:
            self._q.put((text, as_announcement))

    def stop(self) -> None:
        # Kuyruğu boşalt, çalanı kes.
        try:
            while True:
                self._q.get_nowait()
        except queue.Empty:
            pass
        self.player.stop()

    def export_wav(self, text: str, path: str, as_announcement: bool = False) -> None:
        samples, _note = self.synth.speech(text)
        if as_announcement:
            samples = self._compose(samples)
        audio.write_wav(path, samples)

    def prepare(self, template_text: str, start: int, end: int) -> None:
        self.cancel_prepare()
        self._prepare_cancel = threading.Event()
        cancel = self._prepare_cancel
        self._prepare_thread = threading.Thread(target=self._prepare_worker, args=(template_text, start, end, cancel),
                                                daemon=True, name="hazirla")
        self._prepare_thread.start()

    def cancel_prepare(self) -> None:
        self._prepare_cancel.set()

    # ------------------------------------------------------------ iç işler
    def _compose(self, speech):
        return audio.build_announcement(
            speech,
            use_chime=bool(self.cfg.get("chime", True)),
            repeat=int(self.cfg.get("repeat", 1)),
            gap=float(self.cfg.get("repeat_gap", 1.0)),
            volume=int(self.cfg.get("volume", 100)),
        )

    def _worker(self) -> None:
        while True:
            text, as_announcement = self._q.get()
            self.busy.emit(True)
            try:
                self.status.emit(f"Hazırlanıyor: {text}")
                speech, note = self.synth.speech(text)
                if note:
                    self.warning.emit(note)
                samples = self._compose(speech) if as_announcement else audio.scale(speech, int(self.cfg.get("volume", 100)))
                self.last_text = text
                self.announced.emit(text)
                self.status.emit(f"Çalıyor: {text}")
                finished = self.player.play(samples)
                self.status.emit("Hazır" if finished else "Durduruldu")
            except engines.EngineError as e:
                self.error.emit(str(e))
                self.status.emit("Hata")
            except Exception as e:  # beklenmeyen hata uygulamayı düşürmesin
                self.error.emit(f"Beklenmeyen hata: {e.__class__.__name__}: {e}")
                self.status.emit("Hata")
            finally:
                if self._q.empty():
                    self.busy.emit(False)

    def _prepare_worker(self, template_text: str, start: int, end: int, cancel: threading.Event) -> None:
        total = max(0, end - start + 1)
        done = failed = 0
        last_err = ""
        for n in range(start, end + 1):
            if cancel.is_set():
                self.prepare_done.emit(f"Durduruldu: {done}/{total} hazır.")
                return
            text = templates.fill(template_text, [str(n)] * max(1, templates.slot_count(template_text)))
            try:
                self.synth.speech(text, allow_fallback=False)
            except Exception as e:
                failed += 1
                last_err = str(e)
                if failed >= 3 and done == 0:
                    self.prepare_done.emit(f"Hazırlanamadı: {last_err}")
                    return
            done += 1
            self.prepare_progress.emit(done, total)
        msg = f"Tamamlandı: {done - failed}/{total} anons hazır."
        if failed:
            msg += f" {failed} tanesi hazırlanamadı ({last_err})"
        self.prepare_done.emit(msg)


def self_test(out_dir: str) -> int:
    """Kurulum paketini doğrulamak için: motorları dener, sonuçları yazar. Çıkış kodu 0 = Microsoft sesi çalıştı."""
    cfg = config.load()
    os.makedirs(out_dir, exist_ok=True)
    report = []
    ok_edge = False
    text = templates.fill(config.DEFAULT_TEMPLATES[0]["text"], ["45"])
    for eid in ("edge", "windows"):
        c = dict(cfg, engine=eid, fallback_offline=False)
        s = Synthesizer(c, cache=Path(out_dir))
        try:
            samples, _ = s.speech(text, allow_fallback=False)
            full = audio.build_announcement(samples, use_chime=True, repeat=2, gap=1.2, volume=100)
            audio.write_wav(os.path.join(out_dir, f"ornek_{eid}.wav"), full)
            report.append(f"{eid}: OK {audio.duration(samples):.2f} sn")
            ok_edge = ok_edge or eid == "edge"
        except Exception as e:
            report.append(f"{eid}: HATA {e}")
    report.append("windows sesleri: " + "; ".join(engines.list_windows_voices()))
    Path(out_dir, "rapor.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    return 0 if ok_edge else 1
