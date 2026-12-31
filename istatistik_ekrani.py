"""Üye ve paket dağılımı grafikleri (Matplotlib + PyQt6).
Pencere Qt Designer'da çizildi (istatistik_ekrani.ui), grafikler Matplotlib ile koddan çizilir."""
import os
import sys
from collections import Counter

from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox, QVBoxLayout
# Matplotlib'in Qt köprüsü, PyQt6 yüklendikten sonra içe aktarılır.
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from pymongo.errors import PyMongoError

from database import Veritabani
from models import PAKETLER

UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "istatistik_ekrani.ui")
DURUMLAR = ["Aktif", "Bitiyor", "Süresi Doldu"]
DURUM_RENKLERI = {"Aktif": "#5cb85c", "Bitiyor": "#f0c419", "Süresi Doldu": "#d9534f"}


def paket_sayilari(uyeler):
    """Her paketten kaç üye olduğunu (paket, sayı) listesi olarak verir."""
    sayac = Counter(u.package_type for u in uyeler)
    return [(paket, sayac.get(paket, 0)) for paket in PAKETLER]


def durum_sayilari(uyeler):
    """Aktif / Bitiyor / Süresi Doldu üye sayılarını verir."""
    sayac = Counter(u.durum() for u in uyeler)
    return [(durum, sayac.get(durum, 0)) for durum in DURUMLAR]


def grafikleri_ciz(figur, uyeler):
    """Verilen Matplotlib figürüne iki grafik çizer: paket dağılımı ve üyelik durumu."""
    figur.clear()
    sol, sag = figur.subplots(1, 2)

    paketler = paket_sayilari(uyeler)
    cubuklar = sol.bar([p for p, _ in paketler], [n for _, n in paketler], color="#4a78c2")
    sol.bar_label(cubuklar)
    sol.set_title("Paket Dağılımı")
    sol.set_ylabel("Üye sayısı")
    sol.yaxis.set_major_locator(MaxNLocator(integer=True))

    durumlar = [(d, n) for d, n in durum_sayilari(uyeler) if n > 0]
    sag.set_title("Üyelik Durumu")
    if durumlar:
        toplam = sum(n for _, n in durumlar)
        sag.pie([n for _, n in durumlar], labels=[d for d, _ in durumlar],
                colors=[DURUM_RENKLERI[d] for d, _ in durumlar],
                autopct=lambda yuzde: str(round(yuzde * toplam / 100)))
    else:
        sag.text(0.5, 0.5, "Henüz üye yok", ha="center", va="center")
        sag.axis("off")
    figur.tight_layout()


class IstatistikEkrani(QDialog):
    def __init__(self, uyeler, parent=None):
        super().__init__(parent)
        uic.loadUi(UI_DOSYASI, self)  # grafik_kapsayici ve kapat_dugmesi hazır olur

        # Grafik tuvalini Designer'daki boş kapsayıcının içine yerleştiriyoruz.
        figur = Figure(figsize=(9, 4.4))
        self.tuval = FigureCanvasQTAgg(figur)
        duzen = QVBoxLayout(self.grafik_kapsayici)
        duzen.setContentsMargins(0, 0, 0, 0)
        duzen.addWidget(self.tuval)
        grafikleri_ciz(figur, uyeler)

        self.kapat_dugmesi.clicked.connect(self.accept)


if __name__ == "__main__":
    # Deneme amaçlı: üyeleri veritabanından okuyup pencereyi tek başına açar.
    uygulama = QApplication(sys.argv)
    try:
        uyeler = Veritabani().uyeleri_getir()
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.")
        sys.exit(1)
    IstatistikEkrani(uyeler).exec()