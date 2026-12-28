"""Ayarların ve şablonların saklanması.

Ayarlar  : %APPDATA%\\DonerAnons\\ayarlar.json
Önbellek : %LOCALAPPDATA%\\DonerAnons\\onbellek\\
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

APP_NAME = "DonerAnons"
APP_TITLE = "Döner Köşesi Anons"
APP_VERSION = "1.0.0"

DEFAULT_TEMPLATES = [
    {"name": "Sipariş hazır", "text": "* nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi."},
    {"name": "Paket sipariş", "text": "* numaralı paket siparişiniz hazırdır. Afiyet olsun."},
    {"name": "Masa", "text": "* numaralı masa, siparişiniz hazırdır. Afiyet olsun."},
    {"name": "İsimle çağır", "text": "Sayın *, siparişiniz hazırdır. Lütfen kasaya geliniz."},
]

DEFAULTS: dict = {
    "engine": "edge",
    "engines": {
        "edge": {"voice": "tr-TR-EmelNeural"},
        "google": {"api_key": "", "voice": "tr-TR-Wavenet-A"},
        "gemini": {
            "api_key": "",
            "model": "gemini-2.5-flash-preview-tts",
            "voice": "Kore",
            "style": "Read aloud in a warm, clear and friendly Turkish female voice:",
        },
        "azure": {"key": "", "region": "westeurope", "voice": "tr-TR-EmelNeural"},
        "voxcpm": {"url": "http://127.0.0.1:8765", "voice": "hazir/cekici_spiker"},
        "windows": {"voice": ""},
    },
    "rate": 0,            # konuşma hızı, yüzde (-50 .. +50)
    "volume": 100,        # ses seviyesi, yüzde (10 .. 200)
    "chime": True,        # anonstan önce "ding-dong"
    "repeat": 2,          # anons kaç kez okunsun
    "repeat_gap": 1.2,    # tekrarlar arası saniye
    "fallback_offline": True,  # internet yoksa Windows sesine geç
    "prepare_max": 100,   # "önden hazırla" için varsayılan üst sınır
    "templates": DEFAULT_TEMPLATES,
    "last_template": 0,
}


def _base(env: str, fallback: Path) -> Path:
    value = os.environ.get(env)
    return Path(value) if value else fallback


def data_dir() -> Path:
    if sys.platform == "win32":
        p = _base("APPDATA", Path.home() / "AppData" / "Roaming") / APP_NAME
    else:
        p = _base("XDG_CONFIG_HOME", Path.home() / ".config") / APP_NAME
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    if sys.platform == "win32":
        p = _base("LOCALAPPDATA", Path.home() / "AppData" / "Local") / APP_NAME / "onbellek"
    else:
        p = _base("XDG_CACHE_HOME", Path.home() / ".cache") / APP_NAME / "onbellek"
    p.mkdir(parents=True, exist_ok=True)
    return p


def settings_path() -> Path:
    return data_dir() / "ayarlar.json"


def _merge(defaults: dict, stored: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in stored.items():
        if key in out and isinstance(out[key], dict) and isinstance(value, dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load() -> dict:
    path = settings_path()
    if path.exists():
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(stored, dict):
                cfg = _merge(DEFAULTS, stored)
                if not isinstance(cfg.get("templates"), list):
                    cfg["templates"] = copy.deepcopy(DEFAULT_TEMPLATES)
                return cfg
        except (OSError, ValueError):
            # Bozuk dosya: yedeğini al, varsayılanla başla.
            try:
                path.replace(path.with_suffix(".bozuk.json"))
            except OSError:
                pass
    return copy.deepcopy(DEFAULTS)


def save(cfg: dict) -> None:
    path = settings_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
