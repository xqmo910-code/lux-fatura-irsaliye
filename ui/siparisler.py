"""Siparişler ekranı: Excel yükleme (sütun eşleme), manuel ekleme, tablo, arama, detay."""
import re
from datetime import date, datetime

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFormLayout, QHBoxLayout,
                             QLineEdit, QMenu, QMessageBox, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget)

from core import db
from core.kdv import KDV_HATA, kdv_coz

ALANLAR = [
    ("siparis_no", "Sipariş No"),
    ("tarih", "Tarih"),
    ("urun_adi", "Ürün Adı"),
    ("adet", "Adet"),
    ("birim_fiyat", "Birim Fiyat"),
    ("kdv_orani", "KDV Oranı"),
    ("musteri_ad", "Müşteri Ad"),
    ("vergi_no", "Vergi No"),
    ("musteri_adres", "Adres"),
    ("musteri_telefon", "Telefon"),
]

# Örnek şablon: 7 sütun
SABLON_BASLIKLAR = ["Müşteri Adı", "Vergi No", "Ürün Adı", "Adet", "Birim Fiyat", "KDV Oranı", "Tarih"]
SABLON_ORNEK = ["Örnek Müşteri", "1234567890", "Örnek Ürün", 2, 250.0, 20, "2026-11-29"]


def _norm(s):
    return re.sub(r"[^a-zçğıöşü0-9]", "", str(s).lower())


def _tarih_str(v):
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m-%d")
    return str(v).strip() if v is not None else ""


def _sayi(v):
    """Excel hücresi -> sayı.
    - Sayı hücresi (1250.0) -> aynen
    - '1.250,00' (TR binlik nokta + ondalık virgül) -> 1250.00
    - '250,50' / '18,5' (ondalık virgül) -> 250.50 / 18.5
    - '250.50' (ondalık nokta, 2 hane) -> 250.50
    - '1.250' (binlik nokta, 3 hane) -> 1250
    """
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("₺", "").replace("%", "").replace("TL", "").strip()
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")  # TR: 1.250,00
    elif "," in s:
        s = s.replace(",", ".")  # ondalık virgül: 250,50 / 18,5
    elif "." in s:
        parcalar = s.split(".")
        if len(parcalar) == 2 and len(parcalar[1]) == 3 and parcalar[0].lstrip("-+" ).isdigit():
            s = s.replace(".", "")  # binlik nokta: 1.250 -> 1250
        # aksi halde ondalık nokta olarak bırak: 250.50 -> 250.50
    return float(s)


def _siparis_no_str(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip() if v is not None else ""


def _vergi_no_str(v):
    """Vergi No: sayı hücresindeki baştaki sıfır kaybını 10 haneye tamamlar."""
    s = _siparis_no_str(v)
    if s.isdigit() and len(s) < 10:
        s = s.zfill(10)
    return s


def _baslik_bul(satirlar):
    """İlk 5 satırda başlık satırını bulur. Döner: (basliklar, satir_indeksi)."""
    for idx, satir in enumerate(satirlar[:5]):
        eslesen = sum(1 for b in satir if b and any(_norm(b) == _norm(ad) or _norm(ad) in _norm(b) for _a, ad in ALANLAR))
        if eslesen >= 2:
            return list(satir), idx
    return (list(satirlar[0]) if satirlar else []), 0


class SutunEslemeDialog(QDialog):
    def __init__(self, basliklar, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Sütun Eşleme")
        self.setMinimumSize(480, 420)
        layout = QVBoxLayout()
        layout.addWidget(self._etiket("Excel sütunlarını alanlarla eşle:"))
        self.combolar = {}
        form = QFormLayout()
        for alan, ad in ALANLAR:
            combo = QComboBox()
            combo.addItem("— Yok —", None)
            for i, b in enumerate(basliklar):
                combo.addItem(str(b) if b is not None else f"Sütun {i+1}", i)
            # otomatik tahmin: önce tam eşleşme, sonra bulanık (içerme)
            secildi = -1
            for i, b in enumerate(basliklar):
                if b and _norm(b) == _norm(ad):
                    secildi = i
                    break
            if secildi < 0:
                for i, b in enumerate(basliklar):
                    nb, na = _norm(b), _norm(ad)
                    if nb and na and (na in nb or nb in na):
                        secildi = i
                        break
            if secildi >= 0:
                combo.setCurrentIndex(secildi + 1)
            self.combolar[alan] = combo
            form.addRow(ad + ":", combo)
        layout.addLayout(form)
        sablon = QPushButton("Örnek Şablon İndir")
        sablon.setMinimumHeight(48)
        sablon.clicked.connect(lambda: self._sablon_indir(basliklar))
        layout.addWidget(sablon)
        satir = QHBoxLayout()
        iptal = QPushButton("Vazgeç")
        iptal.setMinimumHeight(48)
        iptal.clicked.connect(self.reject)
        tamam = QPushButton("Yükle")
        tamam.setMinimumHeight(48)
        tamam.clicked.connect(self.accept)
        satir.addWidget(iptal)
        satir.addWidget(tamam)
        layout.addLayout(satir)
        self.setLayout(layout)

    def _etiket(self, yazi):
        from PyQt6.QtWidgets import QLabel
        return QLabel(yazi)

    def esleme(self):
        return {alan: combo.currentData() for alan, combo in self.combolar.items()}

    def _sablon_indir(self, basliklar):
        from openpyxl import Workbook
        yol, _ = QFileDialog.getSaveFileName(self, "Şablon Kaydet", "siparis_sablonu.xlsx", "Excel (*.xlsx)")
        if not yol:
            return
        wb = Workbook()
        ws = wb.active
        ws.append(SABLON_BASLIKLAR)
        ws.append(SABLON_ORNEK)
        try:
            wb.save(yol)
        except Exception as e:
            QMessageBox.warning(self, "Şablon", f"Şablon kaydedilemedi: {e}")
            return
        QMessageBox.information(self, "Şablon", "Şablon indirildi.")


class ManuelEkleDialog(QDialog):
    """siparis verilirse düzenleme modu (aynı form, güncelleme yapar)."""

    def __init__(self, parent=None, siparis=None):
        super().__init__(parent)
        self.duzenlenen_id = siparis["id"] if siparis else None
        self.setWindowTitle("Siparişi Düzenle" if siparis else "Manuel Ekle")
        self.setMinimumSize(460, 420)
        layout = QVBoxLayout()
        self.inputs = {}
        form = QFormLayout()
        for alan, ad in ALANLAR:
            edit = QLineEdit()
            if siparis:
                edit.setText(str(siparis.get(alan, "")))
            self.inputs[alan] = edit
            form.addRow(ad + ":", edit)
        layout.addLayout(form)
        btn = QPushButton("Kaydet")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._kaydet)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _kaydet(self):
        deger = {alan: w.text().strip() for alan, w in self.inputs.items()}
        if not deger["siparis_no"]:
            QMessageBox.warning(self, "Bilgi Eksik", "Sipariş No boş olamaz.")
            return
        try:
            deger["adet"] = int(_sayi(deger["adet"]))
            deger["birim_fiyat"] = _sayi(deger["birim_fiyat"])
            oran, hata = kdv_coz(deger["kdv_orani"]) if deger["kdv_orani"] else (1.0, False)
            if hata:
                QMessageBox.warning(self, "KDV Oranı", KDV_HATA)
                return
            deger["kdv_orani"] = oran
        except ValueError:
            QMessageBox.warning(self, "Bilgi Eksik", "Adet ve Birim Fiyat sayı olmalı.")
            return
        if self.duzenlenen_id:
            if not db.update_siparis(self.duzenlenen_id, deger):
                QMessageBox.warning(self, "Hata", "Sipariş güncellenemedi.")
                return
            self.accept()
            return
        if db.add_siparis(deger) is None:
            QMessageBox.warning(self, "Kayıtlı", "Bu Sipariş No zaten kayıtlı.")
            return
        self.accept()


class DetayDialog(QDialog):
    bas_istegi = pyqtSignal(dict)

    def __init__(self, siparis, parent=None):
        super().__init__(parent)
        self.siparis = siparis
        self.setWindowTitle(f"Sipariş Detayı: {siparis.get('siparis_no','')}")
        self.setMinimumSize(460, 400)
        layout = QVBoxLayout()
        form = QFormLayout()
        for alan, ad in ALANLAR:
            edit = QLineEdit(str(siparis.get(alan, "")))
            edit.setReadOnly(True)
            form.addRow(ad + ":", edit)
        durum = QLineEdit(str(siparis.get("durum", "")))
        durum.setReadOnly(True)
        form.addRow("Durum:", durum)
        layout.addLayout(form)
        btn = QPushButton("Bas")
        btn.setMinimumHeight(48)
        btn.clicked.connect(self._bas)
        layout.addWidget(btn)
        self.setLayout(layout)

    def _bas(self):
        self.bas_istegi.emit(self.siparis)
        self.accept()


class SiparislerWidget(QWidget):
    bas_istegi = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._satir_id = []
        self._secili_ids = set()
        layout = QVBoxLayout()
        # Sabit KDV: doluysa tüm ürünler bu oranla, boşsa her ürün kendi KDV'sini kullanır
        sabit_satir = QHBoxLayout()
        from PyQt6.QtWidgets import QLabel as _Lbl
        sabit_satir.addWidget(_Lbl("Sabit KDV (%):"))
        self.sabit_kdv = QLineEdit()
        self.sabit_kdv.setPlaceholderText("boş = değişken (her ürünün kendi KDV'si)")
        self.sabit_kdv.setMaximumWidth(320)
        self.sabit_kdv.setMinimumHeight(48)
        self.sabit_kdv.setText(db.get_ayar("sabit_kdv", ""))
        self.sabit_kdv.editingFinished.connect(self._sabit_kdv_kaydet)
        sabit_satir.addWidget(self.sabit_kdv)
        sabit_satir.addStretch()
        layout.addLayout(sabit_satir)
        ust = QHBoxLayout()
        excel_btn = QPushButton("Excel'den Yükle")
        excel_btn.setMinimumHeight(48)
        excel_btn.clicked.connect(self._excel_yukle)
        manuel_btn = QPushButton("Manuel Ekle")
        manuel_btn.setMinimumHeight(48)
        manuel_btn.clicked.connect(self._manuel_ekle)
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Sipariş no veya müşteri adı ile ara")
        self.arama.setMinimumHeight(48)
        self._arama_timer = QTimer(self)
        self._arama_timer.setSingleShot(True)
        self._arama_timer.setInterval(300)  # her tuşta değil, 300ms durunca tazele
        self._arama_timer.timeout.connect(self.tazele)
        self.arama.textChanged.connect(lambda _t: self._arama_timer.start())
        ust.addWidget(excel_btn)
        ust.addWidget(manuel_btn)
        ust.addWidget(self.arama)
        layout.addLayout(ust)
        secim = QHBoxLayout()
        tumu = QPushButton("Tümünü Seç")
        tumu.setMinimumHeight(48)
        tumu.clicked.connect(lambda: self._secim_degisti(True))
        temizle = QPushButton("Seçimi Temizle")
        temizle.setMinimumHeight(48)
        temizle.clicked.connect(lambda: self._secim_degisti(False))
        duzenle = QPushButton("Düzenle")
        duzenle.setMinimumHeight(48)
        duzenle.clicked.connect(lambda: self._duzenle(self._aktif_id()))
        sil = QPushButton("Sil")
        sil.setMinimumHeight(48)
        sil.clicked.connect(lambda: self._sil(self._aktif_id()))
        secim.addWidget(tumu)
        secim.addWidget(temizle)
        secim.addWidget(duzenle)
        secim.addWidget(sil)
        layout.addLayout(secim)
        self.tablo = QTableWidget(0, 10)
        self.tablo.setHorizontalHeaderLabels(["Seçim", "Sipariş No", "Tarih", "Ürün", "Adet", "Birim Fiyat", "KDV %", "Tutar", "Müşteri", "Durum"])
        self.tablo.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tablo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tablo.cellDoubleClicked.connect(self._detay)
        self.tablo.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tablo.customContextMenuRequested.connect(self._baglam_menu)
        self.tablo.itemChanged.connect(self._secim_degisti_item)
        layout.addWidget(self.tablo)
        self.setLayout(layout)
        self.tazele()

    def _sabit_kdv_kaydet(self):
        deger = self.sabit_kdv.text().strip().replace("%", "").replace(",", ".")
        if deger:
            try:
                oran = float(deger)
                if not (0 <= oran <= 50):
                    raise ValueError
            except ValueError:
                QMessageBox.warning(self, "Sabit KDV", "Sabit KDV 0-50 arasında sayı olmalı (örn. 10) veya boş bırakılmalı.")
                return
        db.set_ayar("sabit_kdv", deger)

    def _secim_degisti_item(self, item):
        if item is None or item.column() != 0:
            return
        row = item.row()
        if row >= len(self._satir_id):
            return
        sid = self._satir_id[row]
        if item.checkState() == Qt.CheckState.Checked:
            self._secili_ids.add(sid)
        else:
            self._secili_ids.discard(sid)

    def _secim_degisti(self, ac):
        self.tablo.blockSignals(True)
        for row in range(self.tablo.rowCount()):
            item = self.tablo.item(row, 0)
            if item:
                item.setCheckState(Qt.CheckState.Checked if ac else Qt.CheckState.Unchecked)
        self._secili_ids = set(self._satir_id) if ac else set()
        self.tablo.blockSignals(False)

    def _aktif_id(self):
        """Seçili satırın sipariş id'si (yoksa None)."""
        row = self.tablo.currentRow()
        if 0 <= row < len(self._satir_id):
            return self._satir_id[row]
        return None

    def _duzenle(self, sid):
        if not sid:
            QMessageBox.information(self, "Sipariş Seç", "Önce tablodan bir sipariş seç.")
            return
        s = db.get_siparis(sid)
        if not s:
            return
        if ManuelEkleDialog(self, siparis=s).exec() == QDialog.DialogCode.Accepted:
            self.tazele()

    def _sil(self, sid):
        if not sid:
            QMessageBox.information(self, "Sipariş Seç", "Önce tablodan bir sipariş seç.")
            return
        s = db.get_siparis(sid)
        no = s.get("siparis_no", "") if s else ""
        cevap = QMessageBox.question(self, "Siparişi Sil", f"{no} numaralı sipariş silinsin mi?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if cevap != QMessageBox.StandardButton.Yes:
            return
        db.delete_siparis(sid)
        self._secili_ids.discard(sid)
        self.tazele()

    def _baglam_menu(self, nokta):
        menu = QMenu(self)
        duzenle = menu.addAction("Düzenle")
        detay = menu.addAction("Detay")
        sil = menu.addAction("Sil")
        secilen = menu.exec(self.tablo.viewport().mapToGlobal(nokta))
        if secilen == duzenle:
            self._duzenle(self._aktif_id())
        elif secilen == detay:
            self._detay(self.tablo.currentRow(), 0)
        elif secilen == sil:
            self._sil(self._aktif_id())

    def secili_siparisler(self):
        return db.get_siparisler(sorted(self._secili_ids))

    def tek_sec(self, sid):
        """Yalnız bu siparişi seç (diğer seçimleri temizle)."""
        self._secili_ids = {sid}
        self.tazele()

    def tazele(self):
        filtre = self.arama.text().strip() if hasattr(self, "arama") else ""
        kayitlar = db.list_siparisler(filtre)
        self.tablo.blockSignals(True)
        self.tablo.setRowCount(len(kayitlar))
        self._satir_id = []
        for row, s in enumerate(kayitlar):
            sid = s["id"]
            self._satir_id.append(sid)
            try:
                adet = int(float(s.get("adet") or 0))
            except (TypeError, ValueError):
                adet = 0
            try:
                fiyat = float(s.get("birim_fiyat") or 0)
            except (TypeError, ValueError):
                fiyat = 0.0
            try:
                kdv = float(s.get("kdv_orani") or 1)
            except (TypeError, ValueError):
                kdv = 1.0
            secim = QTableWidgetItem()
            secim.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            secim.setCheckState(Qt.CheckState.Checked if sid in self._secili_ids else Qt.CheckState.Unchecked)
            degerler = [None, s.get("siparis_no", ""), s.get("tarih", ""), s.get("urun_adi", ""),
                        str(adet), f"{fiyat:,.2f}", f"{kdv:g}", f"{adet * fiyat:,.2f}", s.get("musteri_ad", ""), s.get("durum", "Yeni")]
            self.tablo.setItem(row, 0, secim)
            for col in range(1, 10):
                item = QTableWidgetItem(str(degerler[col]))
                if s.get("kdv_hata"):
                    from PyQt6.QtGui import QColor
                    item.setBackground(QColor("#FECACA"))
                    item.setToolTip(s["kdv_hata"])
                self.tablo.setItem(row, col, item)
        self.tablo.blockSignals(False)

    def _excel_yukle(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Excel Seç", "", "Excel (*.xlsx *.xlsm)")
        if not yol:
            return
        try:
            from openpyxl import load_workbook
            wb = load_workbook(yol, data_only=True)
        except Exception as e:
            QMessageBox.warning(self, "Hata", f"Excel açılamadı: {e}")
            return
        # Tüm sayfaları oku; başlık satırını ilk 5 satırda ara (bilinen alanlarla eşleşen)
        sayfalar = []
        for ws in wb.worksheets:
            satirlar = list(ws.iter_rows(values_only=True))
            if satirlar:
                sayfalar.append(satirlar)
        if not sayfalar:
            QMessageBox.information(self, "Excel", "Excel boş.")
            return
        basliklar, _ = _baslik_bul(sayfalar[0])
        dlg = SutunEslemeDialog(basliklar, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        esleme = dlg.esleme()
        toplu = []
        atlanan = 0
        damga = datetime.now().strftime("%Y%m%d%H%M%S")
        sayac = 0  # tüm sayfalar için benzersiz otomatik sipariş no
        for sayfa_no, satirlar in enumerate(sayfalar):
            # Her sayfanın kendi başlık satırı ayrı bulunur (çok sayfalı Excel)
            _b, baslik_satir = _baslik_bul(satirlar)
            for i, satir in enumerate(satirlar[baslik_satir + 1:], start=1):
                if satir is None or all(v is None or str(v).strip() == "" for v in satir):
                    continue
                def al(alan):
                    idx = esleme.get(alan)
                    return satir[idx] if idx is not None and idx < len(satir) else None
                try:
                    siparis = {
                        "siparis_no": _siparis_no_str(al("siparis_no")),
                        "tarih": _tarih_str(al("tarih")),
                        "urun_adi": str(al("urun_adi")).strip() if al("urun_adi") is not None else "",
                        "adet": int(_sayi(al("adet"))),
                        "birim_fiyat": _sayi(al("birim_fiyat")),
                        "kdv_orani": 1.0,
                        "kdv_hata": "",
                        "musteri_ad": str(al("musteri_ad")).strip() if al("musteri_ad") is not None else "",
                        "vergi_no": _vergi_no_str(al("vergi_no")),
                        "musteri_adres": str(al("musteri_adres")).strip() if al("musteri_adres") is not None else "",
                        "musteri_telefon": _siparis_no_str(al("musteri_telefon")),
                    }
                except ValueError:
                    atlanan += 1  # sayı bozuk satırı atla, import dursun diye değil
                    continue
                # KDV çöz: boş/eksik -> %1 (hata yok); anlaşılamaz/aralık dışı -> hatalı işaretle
                ham_kdv = al("kdv_orani") if esleme.get("kdv_orani") is not None else None
                oran, hata = kdv_coz(ham_kdv)
                if hata:
                    siparis["kdv_hata"] = KDV_HATA
                    siparis["kdv_orani"] = 1.0
                else:
                    siparis["kdv_orani"] = oran
                sayac += 1
                if not siparis["siparis_no"]:
                    siparis["siparis_no"] = f"EXCEL-{damga}-{sayfa_no+1}-{sayac}"  # benzersiz otomatik no
                toplu.append(siparis)
        eklenen = db.add_siparisler(toplu)  # tek transaction (dev Excel'lerde hızlı)
        self.tazele()
        mesaj = f"{eklenen} sipariş yüklendi."
        if atlanan:
            mesaj += f" {atlanan} satır sayı hatası yüzünden atlandı."
        QMessageBox.information(self, "Yüklendi", mesaj)

    def _manuel_ekle(self):
        if ManuelEkleDialog(self).exec() == QDialog.DialogCode.Accepted:
            self.tazele()

    def _detay(self, row, _col):
        if row >= len(self._satir_id):
            return
        s = db.get_siparis(self._satir_id[row])
        if not s:
            return
        dlg = DetayDialog(s, self)
        dlg.bas_istegi.connect(lambda sp: self.bas_istegi.emit(sp))
        dlg.exec()
