"""Ana pencere: QMainWindow, üstte 3 sekme (Siparişler | Belge Bas | Ayarlar)."""
from PyQt6.QtWidgets import QMainWindow, QTabWidget

from ui.belge_bas import BelgeBasWidget
from ui.siparisler import SiparislerWidget

try:
    from ui.ayarlar import AyarlarWidget
except ImportError:  # Türkçe dosya adı bazı sistemlerde sorun çıkarırsa
    import importlib
    AyarlarWidget = importlib.import_module("ui.ayarlar").AyarlarWidget

STIL = """
QMainWindow, QWidget { background:#FFFFFF; color:#1A1A1A; font-family:'Arial', 'Liberation Sans', sans-serif; font-size:11pt; }
QPushButton { background:#2563EB; color:#FFFFFF; border-radius:6px; padding:8px 16px; }
QPushButton:hover { background:#1D4ED8; }
QTabWidget::pane { border:1px solid #D1D5DB; background:#FFFFFF; }
QTabBar::tab { padding:10px 20px; }
QTabBar::tab:selected { color:#2563EB; font-weight:bold; }
QLineEdit, QTextEdit { border:1px solid #D1D5DB; border-radius:4px; padding:6px; background:#FFFFFF; }
"""


class MainWindow(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Lux Fatura + İrsaliye")
        self.setMinimumSize(1024, 700)
        self.resize(1024, 700)
        self.setStyleSheet(STIL)
        sekmeler = QTabWidget()
        self.siparisler = SiparislerWidget()
        self.belge_bas = BelgeBasWidget()
        self.ayarlar = AyarlarWidget()
        sekmeler.addTab(self.siparisler, "Siparişler")
        sekmeler.addTab(self.belge_bas, "Belge Bas")
        sekmeler.addTab(self.ayarlar, "Ayarlar")
        sekmeler.currentChanged.connect(self._sekme_degisti)
        self.siparisler.bas_istegi.connect(self._tek_siparis_bas)
        self.setCentralWidget(sekmeler)
        self.sekmeler = sekmeler

    def _sekme_degisti(self, index):
        if index == 0:
            self.siparisler.tazele()
        elif index == 1:
            # Her zaman senkronla (boşsa boş) - eski seçim ekranda kalmasın
            self.belge_bas.set_siparisler(self.siparisler.secili_siparisler())
        elif index == 2:
            self.ayarlar.tazele()

    def _tek_siparis_bas(self, siparis):
        if siparis.get("id"):
            self.siparisler.tek_sec(siparis["id"])  # yalnız bu sipariş
        self.belge_bas.set_siparisler([siparis])
        self.sekmeler.setCurrentIndex(1)
