"""Şablonlar: metindeki her * işareti bir boşluktur, anons sırasında doldurulur.

Örnek: "* nolu sipariş hazırdır" + ["45"]  ->  "45 nolu sipariş hazırdır"
Metinde gerçek bir yıldız okunsun isterseniz \\* yazın.
"""
from __future__ import annotations

import re

_SLOT = re.compile(r"(?<!\\)\*")


def slot_count(text: str) -> int:
    return len(_SLOT.findall(text or ""))


def fill(text: str, values: list[str]) -> str:
    values = [v.strip() for v in values]
    it = iter(values)

    def repl(_m: re.Match) -> str:
        return next(it, "")

    out = _SLOT.sub(repl, text or "")
    out = out.replace("\\*", "*")
    # Boş kalan boşluklardan doğan çift boşlukları temizle.
    out = re.sub(r"[ \t]{2,}", " ", out).strip()
    return out


def is_complete(text: str, values: list[str]) -> bool:
    n = slot_count(text)
    return len(values) >= n and all(v.strip() for v in values[:n])
