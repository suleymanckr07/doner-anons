"""Koyu, modern tema (Windows 11 hissi, Döner Köşesi turuncusu)."""

ACCENT = "#FF7A1A"
ACCENT_HOVER = "#FF8F3D"
ACCENT_DOWN = "#E0640A"
BG = "#121418"
PANEL = "#1A1D23"
CARD = "#222630"
CARD_HOVER = "#2A2F3B"
BORDER = "#2F3542"
TEXT = "#ECEFF4"
MUTED = "#9AA3B2"
DANGER = "#E5484D"

_QSS = f"""
* {{ font-family: "Segoe UI", "Segoe UI Variable", "Inter", Arial; color: {TEXT}; }}
QMainWindow, QWidget#root {{ background: {BG}; }}
QWidget#page {{ background: {BG}; }}
QFrame#sidebar {{ background: {PANEL}; border-right: 1px solid {BORDER}; }}
QLabel#brand {{ font-size: 20px; font-weight: 700; color: {TEXT}; }}
QLabel#brandSub {{ font-size: 12px; color: {ACCENT}; font-weight: 600; letter-spacing: 1px; }}
QLabel#engineBadge {{ color: {MUTED}; font-size: 11px; padding: 8px; background: {CARD}; border-radius: 8px; }}
QPushButton#nav {{
    text-align: left; padding: 11px 16px; border: none; border-radius: 8px;
    background: transparent; font-size: 14px; color: {MUTED};
}}
QPushButton#nav:hover {{ background: {CARD}; color: {TEXT}; }}
QPushButton#nav:checked {{ background: {CARD_HOVER}; color: {TEXT}; border-left: 3px solid {ACCENT}; }}

QLabel#h1 {{ font-size: 26px; font-weight: 700; }}
QLabel#h2 {{ font-size: 15px; font-weight: 600; color: {TEXT}; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#preview {{
    font-size: 17px; padding: 14px 16px; background: {CARD}; border: 1px solid {BORDER};
    border-radius: 10px; color: {TEXT};
}}
QFrame#card {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 12px; }}

QPushButton {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; padding: 8px 14px; font-size: 13px;
}}
QPushButton:hover {{ background: {CARD_HOVER}; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:disabled {{ color: #5c6370; }}
QPushButton#primary {{
    background: {ACCENT}; border: none; color: #1b1004; font-weight: 700; font-size: 18px; padding: 16px 26px;
    border-radius: 10px;
}}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#primary:pressed {{ background: {ACCENT_DOWN}; }}
QPushButton#primary:disabled {{ background: #4A3221; color: #9C7C63; }}
QPushButton#accent {{ background: {ACCENT}; border: none; color: #1b1004; font-weight: 600; }}
QPushButton#accent:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#danger {{ background: transparent; border: 1px solid {DANGER}; color: {DANGER}; }}
QPushButton#danger:hover {{ background: rgba(229,72,77,0.12); }}
QPushButton#big {{ font-size: 15px; padding: 14px 18px; }}
QPushButton#key {{ font-size: 22px; font-weight: 600; min-height: 54px; border-radius: 10px; }}
QPushButton#tpl {{
    text-align: left; padding: 12px 14px; border-radius: 10px; background: {CARD}; font-size: 14px;
}}
QPushButton#tpl:checked {{ background: rgba(255,122,26,0.16); border: 1px solid {ACCENT}; }}

QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; padding: 7px 10px;
    selection-background-color: {ACCENT}; selection-color: #1b1004; font-size: 13px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QLineEdit#slot {{ font-size: 30px; font-weight: 700; padding: 10px 14px; border-radius: 10px; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {BORDER}; selection-background-color: {CARD_HOVER}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ image: url("{{ARROW_DOWN}}"); width: 14px; height: 14px; }}
QSpinBox, QDoubleSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-position: top right; width: 22px; border: none; background: transparent; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-position: bottom right; width: 22px; border: none; background: transparent; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{{ARROW_UP}}"); width: 12px; height: 12px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{{ARROW_DOWN}}"); width: 12px; height: 12px; }}
QListWidget {{
    background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px; padding: 4px; font-size: 13px;
}}
QListWidget::item {{ padding: 8px 10px; border-radius: 6px; }}
QListWidget::item:selected {{ background: {CARD_HOVER}; color: {TEXT}; border-left: 3px solid {ACCENT}; }}
QListWidget::item:hover {{ background: {CARD}; }}
QSlider::groove:horizontal {{ height: 6px; background: {CARD}; border-radius: 3px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 3px; }}
QSlider::handle:horizontal {{ background: {TEXT}; width: 16px; margin: -6px 0; border-radius: 8px; }}
QCheckBox {{ spacing: 8px; font-size: 13px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 5px; border: 1px solid {BORDER}; background: {CARD}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border: 1px solid {ACCENT}; }}
QProgressBar {{ background: {CARD}; border: none; border-radius: 6px; height: 12px; text-align: center; font-size: 11px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 6px; }}
QStatusBar {{ background: {PANEL}; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 6px; }}
QMessageBox {{ background: {PANEL}; }}
"""


def stylesheet(resource) -> str:
    """Ok simgelerinin yolunu yerleştirerek stil sayfasını döndürür."""
    down = (resource("arrow_down.png") or "").replace("\\", "/")
    up = (resource("arrow_up.png") or "").replace("\\", "/")
    return _QSS.replace("{ARROW_DOWN}", down).replace("{ARROW_UP}", up)
