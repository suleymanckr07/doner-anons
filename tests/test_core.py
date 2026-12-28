"""Çekirdek testleri: şablonlar, ses birleştirme, önbellek, yedeğe geçme, kuyruk.

Çalıştırma:  cd app && python -m pytest ../tests -q
"""
import array
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import pytest  # noqa: E402

from doner_anons import audio, config, engines, templates  # noqa: E402
from doner_anons.announcer import Synthesizer  # noqa: E402


def test_templates():
    t = "* nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi."
    assert templates.slot_count(t) == 1
    assert templates.fill(t, ["45"]) == "45 nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi."
    assert templates.fill("Sayın *, * nolu sipariş", ["Ali", "7"]) == "Sayın Ali, 7 nolu sipariş"
    assert templates.fill("Yıldız \\* ve *", ["3"]) == "Yıldız * ve 3"
    assert templates.slot_count("Yıldız \\* ve *") == 1
    assert not templates.is_complete(t, [""])
    assert templates.is_complete(t, ["12A"])
    assert templates.is_complete("Boşluksuz metin", [])


def _wav(seconds=0.5):
    return audio.pcm16_to_wav_bytes(bytes(2 * int(audio.RATE * seconds)))


class FakeEngine(engines.Engine):
    id = "fake"
    name = "Sahte"
    calls = 0

    def synth(self, text, rate):
        FakeEngine.calls += 1
        if "hata" in text:
            raise engines.EngineError("internet yok")
        return _wav(0.25 + len(text) / 100)


class FakeWindows(engines.Engine):
    id = "windows"
    name = "Sahte Windows"

    def synth(self, text, rate):
        return _wav(0.3)


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setitem(engines.BY_ID, "fake", FakeEngine)
    monkeypatch.setitem(engines.BY_ID, "windows", FakeWindows)
    cfg = dict(config.DEFAULTS, engine="fake")
    FakeEngine.calls = 0
    return Synthesizer(cfg, cache=tmp_path)


def test_cache(fake):
    a, note = fake.speech("45 nolu sipariş hazırdır")
    assert note == "" and len(a) > 0
    b, _ = fake.speech("45   nolu sipariş   hazırdır")  # boşluk farkı aynı kayıt
    assert FakeEngine.calls == 1 and a == b
    fake.cfg["rate"] = 10
    fake.speech("45 nolu sipariş hazırdır")
    assert FakeEngine.calls == 2
    assert fake.cache_size()[0] == 2
    assert fake.clear_cache() == 2


def test_fallback(fake):
    s, note = fake.speech("hata 5")
    assert len(s) and "Windows" in note
    fake.cfg["fallback_offline"] = False
    with pytest.raises(engines.EngineError):
        fake.speech("hata 6")


def test_build_announcement():
    sp = array.array("h", [1000] * audio.RATE)
    out = audio.build_announcement(sp, use_chime=True, repeat=2, gap=1.0, volume=50)
    assert audio.duration(out) > 3.0
    assert max(out) <= 32767
    loud = audio.build_announcement(array.array("h", [30000] * 100), use_chime=False, repeat=1, gap=0, volume=200)
    assert max(loud) == 32767


def test_decode_resamples():
    wav16k = audio.pcm16_to_wav_bytes(bytes(2 * 16000), rate=16000)
    out = audio.decode(wav16k)
    assert abs(len(out) - audio.RATE) < 50


def test_config_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    cfg = config.load()
    cfg["templates"].append({"name": "x", "text": "* y"})
    cfg["engines"]["google"]["api_key"] = "abc"
    config.save(cfg)
    again = config.load()
    assert again["templates"][-1]["name"] == "x"
    assert again["engines"]["google"]["api_key"] == "abc"
    assert again["engines"]["edge"]["voice"] == "tr-TR-EmelNeural"


def test_announcer_queue(monkeypatch, tmp_path):
    from PySide6.QtWidgets import QApplication

    from doner_anons import announcer as ann

    QApplication.instance() or QApplication([])
    monkeypatch.setitem(engines.BY_ID, "fake", FakeEngine)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    played = []
    monkeypatch.setattr(audio.Player, "play", lambda self, s: played.append(len(s)) or True)
    cfg = dict(config.DEFAULTS, engine="fake", chime=False, repeat=1)
    a = ann.Announcer(cfg)
    got = []
    a.announced.connect(got.append)
    a.announce("12 nolu sipariş hazırdır")
    deadline = time.time() + 5
    while not played and time.time() < deadline:
        QApplication.processEvents()
        time.sleep(0.02)
    assert played and a.last_text == "12 nolu sipariş hazırdır"


def test_main_window_builds(monkeypatch, tmp_path):
    from PySide6.QtWidgets import QApplication

    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    QApplication.instance() or QApplication([])
    from doner_anons.ui import MainWindow

    w = MainWindow()
    w.p_ann.slots[0].setText("45")
    assert "45 nolu sipariş" in w.p_ann.preview.text()
    w.p_tpl.add()
    assert len(w.cfg["templates"]) == len(config.DEFAULT_TEMPLATES) + 1
    assert len(w.p_ann.tpl_group.buttons()) == len(w.cfg["templates"])
    for i in range(4):
        w.go(i)
    w.close()
