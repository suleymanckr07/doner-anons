"""Ana pencere ve sayfalar."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QSlider, QSpinBox, QStackedWidget,
    QVBoxLayout, QWidget,
)

from . import config, engines, templates
from .announcer import Announcer


def resource(name: str) -> str:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for p in (base / "assets" / name, Path(__file__).resolve().parent.parent.parent / "assets" / name):
        if p.exists():
            return str(p)
    return ""


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    return lb


def button(text: str, name: str = "", slot=None, tip: str = "") -> QPushButton:
    b = QPushButton(text)
    if name:
        b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    if slot:
        b.clicked.connect(slot)
    if tip:
        b.setToolTip(tip)
    return b


def card() -> tuple[QFrame, QVBoxLayout]:
    f = QFrame()
    f.setObjectName("card")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(18, 16, 18, 16)
    lay.setSpacing(10)
    return f, lay


def page() -> tuple[QWidget, QVBoxLayout]:
    w = QWidget()
    w.setObjectName("page")
    lay = QVBoxLayout(w)
    lay.setContentsMargins(28, 24, 28, 20)
    lay.setSpacing(14)
    return w, lay


# ====================================================================== Anons sayfası
class AnnouncePage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self.cfg = win.cfg
        self.slots: list[QLineEdit] = []
        self.focus_slot: QLineEdit | None = None
        self.tpl_group = QButtonGroup(self)
        self.tpl_group.setExclusive(True)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        left, lay = page()
        lay.addWidget(label("Sipariş Anonsu", "h1"))
        lay.addWidget(label("Şablonu seçin, numarayı yazın, Enter'a basın. Kısayollar: F1–F9 şablon, Esc durdur.",
                            "muted", True))

        tcard, tlay = card()
        tlay.addWidget(label("Şablon", "h2"))
        self.tpl_grid = QGridLayout()
        self.tpl_grid.setSpacing(8)
        tlay.addLayout(self.tpl_grid)
        lay.addWidget(tcard)

        scard, slay = card()
        self.slot_title = label("Numara / metin", "h2")
        slay.addWidget(self.slot_title)
        self.slot_box = QVBoxLayout()
        self.slot_box.setSpacing(8)
        slay.addLayout(self.slot_box)
        self.preview = label("", "preview", True)
        slay.addWidget(self.preview)
        row = QHBoxLayout()
        self.btn_go = button("🔊  Anons Et", "primary", self.announce, "Enter")
        self.btn_again = button("↻  Tekrar Oku", "big", self.repeat_last, "Son anonsu tekrar okur")
        self.btn_stop = button("■  Durdur", "big", self.win.announcer.stop, "Esc")
        row.addWidget(self.btn_go, 3)
        row.addWidget(self.btn_again, 1)
        row.addWidget(self.btn_stop, 1)
        slay.addLayout(row)
        lay.addWidget(scard)
        lay.addStretch(1)

        right = QFrame()
        right.setObjectName("sidebar")
        right.setFixedWidth(300)
        rl = QVBoxLayout(right)
        rl.setContentsMargins(16, 24, 16, 16)
        rl.setSpacing(10)
        rl.addWidget(label("Tuş takımı", "h2"))
        keys = QGridLayout()
        keys.setSpacing(6)
        for i, k in enumerate(["7", "8", "9", "4", "5", "6", "1", "2", "3", "⌫", "0", "C"]):
            b = button(k, "key", lambda _=False, k=k: self.key(k))
            b.setFocusPolicy(Qt.NoFocus)
            keys.addWidget(b, i // 3, i % 3)
        rl.addLayout(keys)
        rl.addSpacing(8)
        rl.addWidget(label("Son anonslar", "h2"))
        rl.addWidget(label("Çift tıklayınca yeniden okunur.", "muted"))
        self.history = QListWidget()
        self.history.itemDoubleClicked.connect(lambda it: self.win.announcer.announce(it.text()))
        rl.addWidget(self.history, 1)

        root.addWidget(left, 1)
        root.addWidget(right)

        self.win.announcer.announced.connect(self.add_history)
        self.win.announcer.busy.connect(lambda b: self.btn_stop.setEnabled(True))
        self.reload_templates()

    # -------------------------------------------------------------- şablonlar
    def reload_templates(self):
        for b in self.tpl_group.buttons():
            self.tpl_group.removeButton(b)
            b.deleteLater()
        tpls = self.cfg.get("templates", [])
        for i, t in enumerate(tpls):
            short = t["text"] if len(t["text"]) <= 60 else t["text"][:58] + "…"
            b = button(f"{t['name']}\n{short}", "tpl")
            b.setCheckable(True)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            if i < 9:
                b.setToolTip(f"F{i + 1}")
            self.tpl_group.addButton(b, i)
            self.tpl_grid.addWidget(b, i // 2, i % 2)
        self.tpl_group.idClicked.connect(self.select_template, Qt.UniqueConnection)
        idx = min(int(self.cfg.get("last_template", 0)), max(0, len(tpls) - 1))
        if tpls:
            self.select_template(idx)
        else:
            self.build_slots("")

    def select_template(self, idx: int):
        tpls = self.cfg.get("templates", [])
        if not (0 <= idx < len(tpls)):
            return
        b = self.tpl_group.button(idx)
        if b:
            b.setChecked(True)
        self.cfg["last_template"] = idx
        self.win.save_soon()
        self.build_slots(tpls[idx]["text"])

    def current_text(self) -> str:
        tpls = self.cfg.get("templates", [])
        idx = self.tpl_group.checkedId()
        return tpls[idx]["text"] if 0 <= idx < len(tpls) else ""

    def build_slots(self, text: str):
        old = [s.text() for s in self.slots]
        while self.slot_box.count():
            w = self.slot_box.takeAt(0).widget()
            if w:
                w.deleteLater()
        self.slots = []
        n = templates.slot_count(text)
        self.slot_title.setText("Numara / metin" if n <= 1 else f"{n} boşluk doldurulacak")
        for i in range(n):
            e = QLineEdit()
            e.setObjectName("slot")
            e.setPlaceholderText("Örn. 45" if i == 0 else f"{i + 1}. boşluk")
            if i < len(old):
                e.setText(old[i])
            e.textChanged.connect(self.update_preview)
            e.returnPressed.connect(lambda i=i: self.on_return(i))
            e.installEventFilter(self)
            self.slot_box.addWidget(e)
            self.slots.append(e)
        if not n:
            self.slot_box.addWidget(label("Bu şablonda * yok; olduğu gibi okunur.", "muted"))
        self.update_preview()
        if self.slots:
            self.focus_slot = self.slots[0]
            QTimer.singleShot(0, lambda: (self.slots[0].setFocus(), self.slots[0].selectAll()) if self.slots else None)

    def eventFilter(self, obj, ev):
        if ev.type() == ev.Type.FocusIn and obj in self.slots:
            self.focus_slot = obj
        return super().eventFilter(obj, ev)

    def values(self) -> list[str]:
        return [s.text() for s in self.slots]

    def update_preview(self):
        text = self.current_text()
        ok = templates.is_complete(text, self.values())
        shown = [v if v.strip() else "___" for v in self.values()]
        filled = templates.fill(text, shown)
        self.preview.setText(f"Okunacak:  {filled}" if text else "Önce Şablonlar sayfasından bir şablon ekleyin.")
        self.btn_go.setEnabled(bool(text) and ok)

    def on_return(self, i: int):
        if i + 1 < len(self.slots) and not self.slots[i + 1].text().strip():
            self.slots[i + 1].setFocus()
        else:
            self.announce()

    def announce(self):
        text = self.current_text()
        if not text or not templates.is_complete(text, self.values()):
            return
        self.win.announcer.announce(templates.fill(text, self.values()))
        if self.slots:
            self.slots[0].setFocus()
            self.slots[0].selectAll()

    def repeat_last(self):
        if self.win.announcer.last_text:
            self.win.announcer.announce(self.win.announcer.last_text)

    def key(self, k: str):
        e = self.focus_slot or (self.slots[0] if self.slots else None)
        if not e:
            return
        if k == "⌫":
            e.backspace()
        elif k == "C":
            e.clear()
        else:
            if e.hasSelectedText():
                e.del_()
            e.insert(k)
        e.setFocus()

    def add_history(self, text: str):
        if self.history.count() and self.history.item(0).text() == text:
            return
        self.history.insertItem(0, QListWidgetItem(text))
        while self.history.count() > 30:
            self.history.takeItem(self.history.count() - 1)


# ====================================================================== Serbest metin
class TextPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        w, lay = page()
        outer.addWidget(w)
        lay.addWidget(label("Serbest Metin", "h1"))
        lay.addWidget(label("İstediğiniz metni yazın, kadın sesiyle okunsun. Uzun metinler de olur.", "muted", True))
        self.edit = QPlainTextEdit()
        self.edit.setPlaceholderText("Örn. Değerli misafirlerimiz, mutfağımız saat 23.00'te kapanacaktır.")
        self.edit.setStyleSheet("font-size: 17px;")
        lay.addWidget(self.edit, 1)
        self.as_ann = QCheckBox("Anons gibi oku (ding-dong ve tekrar ayarları uygulanır)")
        lay.addWidget(self.as_ann)
        row = QHBoxLayout()
        row.addWidget(button("🔊  Seslendir", "primary", self.speak, "Ctrl+Enter"), 3)
        row.addWidget(button("■  Durdur", "big", self.win.announcer.stop), 1)
        row.addWidget(button("💾  WAV kaydet", "big", self.export), 1)
        lay.addLayout(row)
        QShortcut(QKeySequence("Ctrl+Return"), self.edit, self.speak)

    def speak(self):
        self.win.announcer.announce(self.edit.toPlainText(), as_announcement=self.as_ann.isChecked())

    def export(self):
        text = " ".join(self.edit.toPlainText().split())
        if not text:
            return
        path, _ = QFileDialog.getSaveFileName(self, "WAV olarak kaydet", "anons.wav", "WAV ses (*.wav)")
        if not path:
            return
        try:
            self.win.announcer.export_wav(text, path, self.as_ann.isChecked())
            self.win.statusBar().showMessage(f"Kaydedildi: {path}", 6000)
        except Exception as e:
            QMessageBox.warning(self, "Kaydedilemedi", str(e))


# ====================================================================== Şablonlar
class TemplatesPage(QWidget):
    changed = Signal()

    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self.cfg = win.cfg
        self._loading = False
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        w, lay = page()
        outer.addWidget(w)
        lay.addWidget(label("Şablonlar", "h1"))
        lay.addWidget(label("Metinde * işaretinin olduğu yere anons sırasında numara ya da metin yazılır. "
                            "Birden çok * kullanabilirsiniz. Gerçek yıldız okunsun isterseniz \\* yazın. "
                            "Değişiklikler kendiliğinden kaydedilir.", "muted", True))
        body = QHBoxLayout()
        body.setSpacing(14)
        lay.addLayout(body, 1)

        lc, ll = card()
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.model().rowsMoved.connect(self.on_reorder)
        self.list.currentRowChanged.connect(self.show_row)
        ll.addWidget(self.list, 1)
        r = QHBoxLayout()
        r.addWidget(button("+ Yeni", "accent", self.add))
        r.addWidget(button("Kopyala", "", self.duplicate))
        r.addWidget(button("Sil", "danger", self.remove))
        ll.addLayout(r)
        lc.setFixedWidth(330)
        body.addWidget(lc)

        ec, el = card()
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Örn. Sipariş hazır")
        self.text = QPlainTextEdit()
        self.text.setPlaceholderText("Örn. * nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi.")
        self.text.setFixedHeight(110)
        self.text.setStyleSheet("font-size: 16px;")
        form.addRow("Adı", self.name)
        form.addRow("Metin", self.text)
        el.addLayout(form)
        self.slot_info = label("", "muted")
        el.addWidget(self.slot_info)
        tr = QHBoxLayout()
        self.sample = QLineEdit("45")
        self.sample.setFixedWidth(120)
        tr.addWidget(label("Deneme değeri:"))
        tr.addWidget(self.sample)
        tr.addWidget(button("▶  Dene", "accent", self.try_it))
        tr.addStretch(1)
        el.addLayout(tr)

        el.addSpacing(10)
        el.addWidget(label("Önden hazırla (internetsiz ve beklemesiz anons)", "h2"))
        el.addWidget(label("Bu şablonun seçtiğiniz numaralardaki hâllerini şimdiden indirir ve saklar. "
                           "Sonra bu numaralar internet olmasa da anında, aynı kadın sesiyle okunur.", "muted", True))
        pr = QHBoxLayout()
        self.p_from = QSpinBox()
        self.p_from.setRange(0, 9999)
        self.p_from.setValue(1)
        self.p_to = QSpinBox()
        self.p_to.setRange(0, 9999)
        self.p_to.setValue(int(self.cfg.get("prepare_max", 100)))
        pr.addWidget(label("Şuradan:"))
        pr.addWidget(self.p_from)
        pr.addWidget(label("şuraya:"))
        pr.addWidget(self.p_to)
        self.btn_prep = button("Hazırla", "accent", self.prepare)
        self.btn_prep_stop = button("Durdur", "", self.win.announcer.cancel_prepare)
        pr.addWidget(self.btn_prep)
        pr.addWidget(self.btn_prep_stop)
        pr.addStretch(1)
        el.addLayout(pr)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.prep_msg = label("", "muted", True)
        el.addWidget(self.progress)
        el.addWidget(self.prep_msg)
        el.addStretch(1)
        body.addWidget(ec, 1)

        self.name.textEdited.connect(self.store)
        self.text.textChanged.connect(self.store)
        self.win.announcer.prepare_progress.connect(self.on_progress)
        self.win.announcer.prepare_done.connect(self.on_prep_done)
        self.reload()

    def tpls(self) -> list:
        return self.cfg.setdefault("templates", [])

    def reload(self, select: int = 0):
        self._loading = True
        self.list.clear()
        for t in self.tpls():
            self.list.addItem(t["name"] or "(adsız)")
        self._loading = False
        if self.tpls():
            self.list.setCurrentRow(min(select, len(self.tpls()) - 1))
        else:
            self.show_row(-1)

    def show_row(self, row: int):
        if self._loading:
            return
        self._loading = True
        has = 0 <= row < len(self.tpls())
        for wdg in (self.name, self.text, self.sample):
            wdg.setEnabled(has)
        self.name.setText(self.tpls()[row]["name"] if has else "")
        self.text.setPlainText(self.tpls()[row]["text"] if has else "")
        self._loading = False
        self.update_info()

    def update_info(self):
        n = templates.slot_count(self.text.toPlainText())
        sample = templates.fill(self.text.toPlainText(), [self.sample.text()] * max(1, n))
        self.slot_info.setText(f"{n} boşluk (*). Örnek okuma: {sample}" if n else "Boşluk yok, metin olduğu gibi okunur.")

    def store(self):
        if self._loading:
            return
        row = self.list.currentRow()
        if not (0 <= row < len(self.tpls())):
            return
        self.tpls()[row] = {"name": self.name.text().strip(), "text": self.text.toPlainText().strip()}
        self.list.item(row).setText(self.name.text().strip() or "(adsız)")
        self.update_info()
        self.win.save_soon()
        self.changed.emit()

    def add(self):
        self.tpls().append({"name": "Yeni şablon", "text": "* nolu sipariş hazırdır."})
        self.reload(len(self.tpls()) - 1)
        self.changed.emit()
        self.win.save_soon()
        self.name.setFocus()
        self.name.selectAll()

    def duplicate(self):
        row = self.list.currentRow()
        if 0 <= row < len(self.tpls()):
            t = copy.deepcopy(self.tpls()[row])
            t["name"] += " (kopya)"
            self.tpls().insert(row + 1, t)
            self.reload(row + 1)
            self.changed.emit()
            self.win.save_soon()

    def remove(self):
        row = self.list.currentRow()
        if not (0 <= row < len(self.tpls())):
            return
        name = self.tpls()[row]["name"]
        if QMessageBox.question(self, "Şablonu sil", f"“{name}” silinsin mi?") != QMessageBox.Yes:
            return
        del self.tpls()[row]
        self.reload(max(0, row - 1))
        self.changed.emit()
        self.win.save_soon()

    def on_reorder(self, *_):
        names = [self.list.item(i).text() for i in range(self.list.count())]
        old = list(self.tpls())
        new = []
        for n in names:
            for t in old:
                if (t["name"] or "(adsız)") == n and t not in new:
                    new.append(t)
                    break
        if len(new) == len(old):
            self.cfg["templates"] = new
            self.changed.emit()
            self.win.save_soon()

    def try_it(self):
        text = self.text.toPlainText()
        n = templates.slot_count(text)
        self.win.announcer.announce(templates.fill(text, [self.sample.text()] * max(1, n)))

    def prepare(self):
        text = self.text.toPlainText().strip()
        if not text:
            return
        a, b = self.p_from.value(), self.p_to.value()
        if b < a:
            a, b = b, a
        if b - a > 2000:
            QMessageBox.information(self, "Çok fazla", "Bir seferde en çok 2000 numara hazırlanabilir.")
            return
        self.cfg["prepare_max"] = b
        self.win.save_soon()
        self.progress.setRange(0, b - a + 1)
        self.progress.setValue(0)
        self.prep_msg.setText(f"Hazırlanıyor ({self.win.engine_name()}). Bu sırada anons yapmaya devam edebilirsiniz.")
        self.win.announcer.prepare(text, a, b)

    def on_progress(self, done: int, total: int):
        self.progress.setRange(0, total)
        self.progress.setValue(done)

    def on_prep_done(self, msg: str):
        self.prep_msg.setText(msg)
        self.win.refresh_cache_info()


# ====================================================================== Ayarlar
class SettingsPage(QWidget):
    def __init__(self, win: "MainWindow"):
        super().__init__()
        self.win = win
        self.cfg = win.cfg
        self.voice_boxes: dict[str, QComboBox] = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        w, lay = page()
        scroll.setWidget(w)
        lay.addWidget(label("Ayarlar", "h1"))

        # ---- ses motoru
        ec, el = card()
        el.addWidget(label("Ses motoru", "h2"))
        self.engine = QComboBox()
        for e in engines.ENGINES:
            self.engine.addItem(e.name, e.id)
        el.addWidget(self.engine)
        self.engine_desc = label("", "muted", True)
        el.addWidget(self.engine_desc)
        self.engine_stack = QStackedWidget()
        for e in engines.ENGINES:
            self.engine_stack.addWidget(self.engine_form(e))
        el.addWidget(self.engine_stack)
        lay.addWidget(ec)

        # ---- okuma
        oc, ol = card()
        ol.addWidget(label("Okuma ve anons", "h2"))
        f = QFormLayout()
        f.setSpacing(10)
        self.rate = QSlider(Qt.Horizontal)
        self.rate.setRange(-50, 50)
        self.rate_lbl = label("")
        rr = QHBoxLayout()
        rr.addWidget(self.rate, 1)
        rr.addWidget(self.rate_lbl)
        f.addRow("Konuşma hızı", rr)
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setRange(10, 200)
        self.vol_lbl = label("")
        vr = QHBoxLayout()
        vr.addWidget(self.volume, 1)
        vr.addWidget(self.vol_lbl)
        f.addRow("Ses seviyesi", vr)
        self.chime = QCheckBox("Anonstan önce ding-dong çal")
        f.addRow("", self.chime)
        self.repeat = QSpinBox()
        self.repeat.setRange(1, 5)
        self.repeat.setSuffix(" kez")
        f.addRow("Anons tekrarı", self.repeat)
        self.gap = QDoubleSpinBox()
        self.gap.setRange(0.0, 10.0)
        self.gap.setSingleStep(0.2)
        self.gap.setSuffix(" sn")
        f.addRow("Tekrarlar arası", self.gap)
        self.fallback = QCheckBox("İnternet yoksa Windows sesiyle oku (erkek ses, Tolga)")
        f.addRow("", self.fallback)
        ol.addLayout(f)
        tr = QHBoxLayout()
        tr.addWidget(button("▶  Sesi dene", "accent", self.try_voice))
        tr.addStretch(1)
        ol.addLayout(tr)
        lay.addWidget(oc)

        # ---- önbellek
        cc, cl = card()
        cl.addWidget(label("Önbellek", "h2"))
        cl.addWidget(label("Okunan her anons bilgisayarda saklanır; aynı anons tekrar istendiğinde anında ve "
                           "internetsiz çalar. Ses ya da hız değişince yeni kayıt yapılır.", "muted", True))
        self.cache_lbl = label("")
        cr = QHBoxLayout()
        cr.addWidget(self.cache_lbl, 1)
        cr.addWidget(button("Önbelleği temizle", "danger", self.clear_cache))
        cl.addLayout(cr)
        winv = engines.list_windows_voices()
        if winv:
            cl.addWidget(label("Bu bilgisayardaki Windows sesleri: " + ", ".join(winv), "muted", True))
        lay.addWidget(cc)
        lay.addWidget(label(f"{config.APP_TITLE} {config.APP_VERSION} · Ayarlar: {config.settings_path()}", "muted", True))
        lay.addStretch(1)

        self.load()
        self.engine.currentIndexChanged.connect(self.on_engine)
        self.rate.valueChanged.connect(self.store)
        self.volume.valueChanged.connect(self.store)
        self.chime.toggled.connect(self.store)
        self.repeat.valueChanged.connect(self.store)
        self.gap.valueChanged.connect(self.store)
        self.fallback.toggled.connect(self.store)

    def engine_form(self, e) -> QWidget:
        wdg = QWidget()
        f = QFormLayout(wdg)
        f.setContentsMargins(0, 6, 0, 0)
        f.setSpacing(10)
        opts = self.cfg["engines"].setdefault(e.id, {})
        vb = QComboBox()
        vb.setEditable(True)
        for value, desc in e.voices:
            vb.addItem(f"{value} — {desc}" if value else desc, value)
        cur = opts.get("voice", "")
        idx = vb.findData(cur)
        if idx >= 0:
            vb.setCurrentIndex(idx)
        else:
            vb.setEditText(cur)
        vb.currentTextChanged.connect(lambda _t, e=e, vb=vb: self.set_opt(e.id, "voice", self.voice_value(vb)))
        self.voice_boxes[e.id] = vb
        f.addRow("Ses", vb)
        for key, title, kind in e.fields:
            le = QLineEdit(str(opts.get(key, "")))
            if kind == "secret":
                le.setEchoMode(QLineEdit.Password)
                le.setPlaceholderText("Buraya yapıştırın")
                show = QCheckBox("göster")
                show.toggled.connect(lambda on, le=le: le.setEchoMode(QLineEdit.Normal if on else QLineEdit.Password))
                row = QHBoxLayout()
                row.addWidget(le, 1)
                row.addWidget(show)
                f.addRow(title, row)
            else:
                f.addRow(title, le)
            le.textChanged.connect(lambda t, e=e, key=key: self.set_opt(e.id, key, t.strip()))
        return wdg

    @staticmethod
    def voice_value(vb: QComboBox) -> str:
        text = vb.currentText()
        idx = vb.findText(text)
        if idx >= 0:
            return vb.itemData(idx) or ""
        return text.split(" — ")[0].strip()

    def set_opt(self, eid: str, key: str, value: str):
        self.cfg["engines"].setdefault(eid, {})[key] = value
        self.win.save_soon()
        self.win.refresh_engine_badge()

    def load(self):
        idx = self.engine.findData(self.cfg.get("engine", "edge"))
        self.engine.setCurrentIndex(max(0, idx))
        self.show_engine()
        self.rate.setValue(int(self.cfg.get("rate", 0)))
        self.volume.setValue(int(self.cfg.get("volume", 100)))
        self.chime.setChecked(bool(self.cfg.get("chime", True)))
        self.repeat.setValue(int(self.cfg.get("repeat", 1)))
        self.gap.setValue(float(self.cfg.get("repeat_gap", 1.0)))
        self.fallback.setChecked(bool(self.cfg.get("fallback_offline", True)))
        self.labels()

    def show_engine(self):
        eid = self.engine.currentData()
        cls = engines.BY_ID.get(eid, engines.EdgeEngine)
        self.engine_desc.setText(cls.description)
        self.engine_stack.setCurrentIndex(self.engine.currentIndex())
        for i in range(self.engine_stack.count()):
            pol = QSizePolicy.Preferred if i == self.engine.currentIndex() else QSizePolicy.Ignored
            self.engine_stack.widget(i).setSizePolicy(QSizePolicy.Preferred, pol)
        self.engine_stack.adjustSize()

    def on_engine(self):
        self.cfg["engine"] = self.engine.currentData()
        self.show_engine()
        self.win.save_soon()
        self.win.refresh_engine_badge()

    def labels(self):
        self.rate_lbl.setText(f"{self.rate.value():+d}%")
        self.vol_lbl.setText(f"%{self.volume.value()}")

    def store(self):
        self.cfg["rate"] = self.rate.value()
        self.cfg["volume"] = self.volume.value()
        self.cfg["chime"] = self.chime.isChecked()
        self.cfg["repeat"] = self.repeat.value()
        self.cfg["repeat_gap"] = round(self.gap.value(), 2)
        self.cfg["fallback_offline"] = self.fallback.isChecked()
        self.labels()
        self.win.save_soon()

    def try_voice(self):
        self.win.announcer.announce("12 nolu sipariş hazırdır. Teşekkür ederiz, Döner Köşesi.")

    def clear_cache(self):
        if QMessageBox.question(self, "Önbelleği temizle",
                                "Saklanan tüm anons sesleri silinsin mi? (Önden hazırladıklarınız da silinir.)") \
                == QMessageBox.Yes:
            n = self.win.announcer.synth.clear_cache()
            self.win.statusBar().showMessage(f"{n} kayıt silindi.", 5000)
            self.win.refresh_cache_info()

    def refresh_cache(self):
        n, size = self.win.announcer.synth.cache_size()
        self.cache_lbl.setText(f"{n} kayıt, {size / 1_048_576:.1f} MB")


# ====================================================================== Ana pencere
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = config.load()
        self.announcer = Announcer(self.cfg)
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self.save_now)

        self.setWindowTitle(config.APP_TITLE)
        icon = resource("icon.png")
        if icon:
            self.setWindowIcon(QIcon(icon))
        self.resize(1240, 800)
        self.setMinimumSize(1000, 680)

        root = QWidget()
        root.setObjectName("root")
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(220)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 22, 14, 14)
        sl.setSpacing(4)
        sl.addWidget(label("Döner Köşesi", "brand"))
        sl.addWidget(label("SESLİ ANONS", "brandSub"))
        sl.addSpacing(20)

        self.stack = QStackedWidget()
        self.p_ann = AnnouncePage(self)
        self.p_text = TextPage(self)
        self.p_tpl = TemplatesPage(self)
        self.p_set = SettingsPage(self)
        self.nav = QButtonGroup(self)
        for i, (title, pg) in enumerate([("📢   Anons", self.p_ann), ("✍️   Serbest Metin", self.p_text),
                                         ("🧩   Şablonlar", self.p_tpl), ("⚙️   Ayarlar", self.p_set)]):
            b = button(title, "nav")
            b.setCheckable(True)
            self.nav.addButton(b, i)
            sl.addWidget(b)
            self.stack.addWidget(pg)
        self.nav.idClicked.connect(self.go)
        sl.addStretch(1)
        self.badge = label("", "engineBadge", True)
        sl.addWidget(self.badge)

        h.addWidget(side)
        h.addWidget(self.stack, 1)
        self.setCentralWidget(root)

        self.p_tpl.changed.connect(self.p_ann.reload_templates)
        self.announcer.status.connect(lambda s: self.statusBar().showMessage(s))
        self.announcer.warning.connect(lambda s: self.statusBar().showMessage("⚠ " + s, 10000))
        self.announcer.error.connect(self.show_error)
        self.announcer.announced.connect(lambda _t: QTimer.singleShot(500, self.refresh_cache_info))

        for i in range(9):
            QShortcut(QKeySequence(f"F{i + 1}"), self, lambda i=i: (self.go(0), self.p_ann.select_template(i)))
        QShortcut(QKeySequence("Escape"), self, self.announcer.stop)

        self.go(0)
        self.statusBar().showMessage("Hazır")
        self.refresh_engine_badge()
        self.refresh_cache_info()

    def go(self, i: int):
        self.nav.button(i).setChecked(True)
        self.stack.setCurrentIndex(i)
        if i == 0 and self.p_ann.slots:
            self.p_ann.slots[0].setFocus()

    def engine_name(self) -> str:
        cls = engines.BY_ID.get(self.cfg.get("engine"), engines.EdgeEngine)
        return cls.name

    def refresh_engine_badge(self):
        eng = engines.make(self.cfg.get("engine", "edge"), self.cfg)
        self.badge.setText(f"Ses: {eng.voice or 'otomatik'}\n{self.engine_name()}")

    def refresh_cache_info(self):
        self.p_set.refresh_cache()

    def show_error(self, msg: str):
        self.statusBar().showMessage("Hata: " + msg.splitlines()[0], 12000)
        QMessageBox.warning(self, "Seslendirilemedi", msg)

    def save_soon(self):
        self._save_timer.start()

    def save_now(self):
        try:
            config.save(self.cfg)
        except OSError as e:
            self.statusBar().showMessage(f"Ayarlar kaydedilemedi: {e}", 8000)

    def closeEvent(self, ev):
        self.save_now()
        self.announcer.stop()
        self.announcer.cancel_prepare()
        super().closeEvent(ev)
