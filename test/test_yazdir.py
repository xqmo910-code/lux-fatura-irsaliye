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
import ui.belge_bas as bb_mod  # noqa: E402

ensure_dirs()

# 1) Diyalog: varsayılan 1 kopya, toplam metni doğru
dlg = KopyaDialog(5)
assert dlg.kopya.value() == 1, dlg.kopya.value()
assert "5 sayfa" in dlg.toplam.text(), dlg.toplam.text()
dlg.kopya.setValue(3)
assert "15 sayfa" in dlg.toplam.text(), dlg.toplam.text()
print("Diyalog OK (varsayılan 1, 3 kopya -> 15 sayfa)")

# 2) Kopya sayısı kadar yazdırma çağrısı (ShellExecuteW mock) - printto öncelikli
w = BelgeBasWidget()
cagrilar = []
_pdf_a = Path(tempfile.gettempdir()) / "test_a.pdf"
_pdf_b = Path(tempfile.gettempdir()) / "test_b.pdf"
_pdf_a.write_bytes(b"%PDF-test")
_pdf_b.write_bytes(b"%PDF-test")
with patch.object(bb_mod, "_varsayilan_yazici", return_value="TestYazici"), \
     patch.object(bb_mod, "_shell_printto", side_effect=lambda yol, yz: cagrilar.append(str(yol)) or 33):
    w._yazdir([str(_pdf_a), str(_pdf_b)], kopya=3)
assert len(cagrilar) == 6, cagrilar
assert cagrilar.count(str(_pdf_a)) == 3 and cagrilar.count(str(_pdf_b)) == 3
print("Yazdırma OK (2 belge x 3 kopya = 6 çağrı)")

# 3) kopya=0 -> en az 1
cagrilar.clear()
with patch.object(bb_mod, "_varsayilan_yazici", return_value="TestYazici"), \
     patch.object(bb_mod, "_shell_printto", side_effect=lambda yol, yz: cagrilar.append(str(yol)) or 33):
    w._yazdir([str(_pdf_a)], kopya=0)
assert len(cagrilar) == 1, cagrilar
print("Kopya alt sınırı OK (0 -> 1)")

# 4) Varsayılan yok ama kurulu yazıcı var -> onu kullan (Microsoft Print to PDF senaryosu)
cagrilar.clear()
with patch.object(bb_mod, "_varsayilan_yazici", return_value=None), \
     patch.object(bb_mod, "_yazicilar", return_value=["Microsoft Print to PDF"]), \
     patch.object(bb_mod, "_shell_printto", side_effect=lambda yol, yz: cagrilar.append(yz) or 33):
    w._yazdir([str(_pdf_a)], kopya=1)
assert cagrilar == ["Microsoft Print to PDF"], cagrilar
print("Kurulu yazıcı yedeği OK (varsayılan yokken Print to PDF)")

# 5) Hata kodu: uyarı göster, çökme
with patch.object(bb_mod, "_varsayilan_yazici", return_value="TestYazici"), \
     patch.object(bb_mod, "_shell_print", return_value=2), \
     patch.object(bb_mod, "_shell_printto", return_value=2), \
     patch("ui.belge_bas.QMessageBox.warning") as uyari:
    w._yazdir([str(_pdf_a)], kopya=1)
assert uyari.called
print("Yazıcı hatası OK (uyarı, çökme yok)")

print("YAZDIRMA TESTLERİ GEÇTİ")
