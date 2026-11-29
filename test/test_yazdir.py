#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yazdırma (kopya sayısı) testleri. Gerçek yazıcıya dokunmaz: ShellExecuteW mock'lanır.
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_yazdir.py
"""
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

PROJE = Path(__file__).resolve().parent.parent
SANDBOX = PROJE / "test" / f"sandbox_{Path(__file__).stem}"
os.environ["LOCALAPPDATA"] = str(SANDBOX / "AppData" / "Local")
os.environ["APPDATA"] = str(SANDBOX / "AppData" / "Roaming")
os.environ["USERPROFILE"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

from PyQt6.QtWidgets import QApplication  # noqa: E402

app = QApplication(sys.argv)
from core.paths import ensure_dirs  # noqa: E402
from ui.belge_bas import BelgeBasWidget, KopyaDialog  # noqa: E402

ensure_dirs()

# 1) Diyalog: varsayılan 1 kopya, toplam metni doğru
dlg = KopyaDialog(5)
assert dlg.kopya.value() == 1, dlg.kopya.value()
assert "5 sayfa" in dlg.toplam.text(), dlg.toplam.text()
dlg.kopya.setValue(3)
assert "15 sayfa" in dlg.toplam.text(), dlg.toplam.text()
print("Diyalog OK (varsayılan 1, 3 kopya -> 15 sayfa)")

# 2) Kopya sayısı kadar yazdırma çağrısı (QPrintDialog akışı mock: _yazdir_qt)
w = BelgeBasWidget()
cagrilar = []
_pdf_a = Path(tempfile.gettempdir()) / "test_a.pdf"
_pdf_b = Path(tempfile.gettempdir()) / "test_b.pdf"
_pdf_a.write_bytes(b"%PDF-test")
_pdf_b.write_bytes(b"%PDF-test")
with patch.object(BelgeBasWidget, "_yazdir_qt", return_value=True) as qt_cagri:
    w._yazdir([str(_pdf_a), str(_pdf_b)], kopya=3)
assert qt_cagri.called and qt_cagri.call_args[0][1] == 3, qt_cagri.call_args
print("Yazdırma OK (QPrintDialog akışı, kopya=3)")

# 3) kopya=0 -> en az 1
with patch.object(BelgeBasWidget, "_yazdir_qt", return_value=True) as qt_cagri:
    w._yazdir([str(_pdf_a)], kopya=0)
assert qt_cagri.call_args[0][1] == 1, qt_cagri.call_args
print("Kopya alt sınırı OK (0 -> 1)")

# 4) Kullanıcı vazgeçti (False) -> sessizce çık, uyarı yok
with patch.object(BelgeBasWidget, "_yazdir_qt", return_value=False), \
     patch("ui.belge_bas.QMessageBox.warning") as uyari:
    w._yazdir([str(_pdf_a)], kopya=1)
assert not uyari.called
print("Vazgeçme OK (uyarı yok)")

# 5) Hata: uyarı göster, çökme
with patch.object(BelgeBasWidget, "_yazdir_qt", side_effect=RuntimeError("yazıcı hatası")), \
     patch("ui.belge_bas.QMessageBox.warning") as uyari:
    w._yazdir([str(_pdf_a)], kopya=1)
assert uyari.called
print("Yazıcı hatası OK (uyarı, çökme yok)")

print("YAZDIRMA TESTLERİ GEÇTİ")
