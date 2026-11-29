#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yazdırma (kopya sayısı) testleri. Gerçek yazıcıya dokunmaz: ShellExecuteW mock'lanır.
Çalıştırma: QT_QPA_PLATFORM=offscreen .venv/bin/python test/test_yazdir.py
"""
import os
import sys
from pathlib import Path
from unittest.mock import patch

PROJE = Path(__file__).resolve().parent.parent
SANDBOX = PROJE / "test" / "sandbox_home"
os.environ["HOME"] = str(SANDBOX)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(PROJE))

from PyQt6.QtWidgets import QApplication, QDialog  # noqa: E402

app = QApplication(sys.argv)
from core.paths import ensure_dirs  # noqa: E402
from ui.belge_bas import BelgeBasWidget, KopyaDialog  # noqa: E402
import ui.belge_bas as bb_mod  # noqa: E402

ensure_dirs()

# 1) Diyalog: varsayılan 1 kopya, toplam metni doğru
dlg = KopyaDialog(5)
assert dlg.kopya.value() == 1, dlg.kopya.value()
assert "5 sayfa" in dlg.toplam.text(), dlg.toplam.text()
dlg.kopya.setValue(3)
assert "15 sayfa" in dlg.toplam.text(), dlg.toplam.text()
print("Diyalog OK (varsayılan 1, 3 kopya -> 15 sayfa)")

# 2) Kopya sayısı kadar yazdırma çağrısı (Windows dalı, ShellExecuteW mock)
w = BelgeBasWidget()
cagrilar = []
with patch.object(sys, "platform", "win32"), \
     patch.object(bb_mod, "_shell_print", side_effect=lambda yol: cagrilar.append(str(yol)) or 33):
    w._yazdir(["a.pdf", "b.pdf"], kopya=3)
assert len(cagrilar) == 6, cagrilar
assert cagrilar.count("a.pdf") == 3 and cagrilar.count("b.pdf") == 3
print("Yazdırma OK (2 belge x 3 kopya = 6 çağrı)")

# 3) kopya=0 -> en az 1
cagrilar.clear()
with patch.object(sys, "platform", "win32"), \
     patch.object(bb_mod, "_shell_print", side_effect=lambda yol: cagrilar.append(str(yol)) or 33):
    w._yazdir(["a.pdf"], kopya=0)
assert len(cagrilar) == 1, cagrilar
print("Kopya alt sınırı OK (0 -> 1)")

# 4) Hata kodu: uyarı göster, çökme
with patch.object(sys, "platform", "win32"), \
     patch.object(bb_mod, "_shell_print", return_value=2), \
     patch("ui.belge_bas.QMessageBox.warning") as uyari:
    w._yazdir(["x.pdf"], kopya=1)
assert uyari.called
print("Yazıcı hatası OK (uyarı, çökme yok)")

print("YAZDIRMA TESTLERİ GEÇTİ")
