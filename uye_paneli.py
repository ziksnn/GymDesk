"""Üye paneli: üye kendi üyelik bilgisini ve haftalık programını görür.
Arayüz Qt Designer'da çizildi (uye_paneli.ui)."""
import os
import sys

from PyQt6 import uic
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QApplication, QGridLayout, QGroupBox, QLabel,
                             QMessageBox, QVBoxLayout, QWidget)
from pymongo.errors import PyMongoError

from database import Veritabani
from models import GUNLER, UYARI_GUNU

UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uye_paneli.ui")


class UyePaneli(QWidget):
    cikis_istendi = pyqtSignal()

    def __init__(self, vt, uye):
        super().__init__()
        uic.loadUi(UI_DOSYASI, self)  # bileşenler (baslik_etiketi, kalan_etiketi...) hazır olur
        self.vt = vt
        self.uye = uye

        self.baslik_etiketi.setText("Hoş Geldiniz, " + uye.full_name)
        self.paket_etiketi.setText("Mevcut Paket: " + uye.package_type)
        self.bitis_etiketi.setText("Bitiş Tarihi: " + uye.end_date.strftime("%d.%m.%Y"))

        # Süre bitmek üzereyse veya bittiyse kırmızı, değilse yeşil gösterilir.
        kalan = uye.kalan_gun()
        kalan_metin = "{} GÜN".format(kalan) if kalan >= 0 else "SÜRESİ DOLDU"
        renk = "#c0392b" if kalan <= UYARI_GUNU else "#2e7d32"
        self.kalan_etiketi.setText("Kalan Üyelik Süreniz: " + kalan_metin)
        self.kalan_etiketi.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: " + renk + ";")

        # Gün kutuları programa göre koddan üretildiği için ızgarayı burada kuruyoruz.
        self.program_alani = QGridLayout(self.program_kapsayici)
        self.cikis_dugmesi.clicked.connect(self.cikis)
        self.programi_doldur()

    def programi_doldur(self):
        """Her gün için bir kutu oluşturur, o günün hareketlerini içine yazar."""
        try:
            planlar = self.vt.planlari_getir(self.uye.member_id)
        except PyMongoError:
            self.program_alani.addWidget(QLabel("Program okunamadı."), 0, 0)
            return
        gunluk = {gun: [] for gun in GUNLER}
        for p in planlar:
            gunluk[p.day_of_week].append(p)
        for sira, gun in enumerate(GUNLER):
            kutu = QGroupBox(gun)
            ic = QVBoxLayout()
            if gunluk[gun]:
                for p in gunluk[gun]:
                    etiket = QLabel("{} ({}x{})".format(p.exercise, p.sets, p.reps))
                    etiket.setWordWrap(True)
                    ic.addWidget(etiket)
            else:
                ic.addWidget(QLabel("Dinlenme"))
            ic.addStretch()
            kutu.setLayout(ic)
            self.program_alani.addWidget(kutu, sira // 4, sira % 4)  # satır başına 4 kutu

    def cikis(self):
        self.cikis_istendi.emit()
        self.close()


if __name__ == "__main__":
    # Deneme amaçlı: girişi atlayıp listedeki ilk üyenin panelini açar.
    uygulama = QApplication(sys.argv)
    try:
        vt = Veritabani()
        uyeler = vt.uyeleri_getir()
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.")
        sys.exit(1)
    if not uyeler:
        QMessageBox.critical(None, "GymDesk", "Hiç üye bulunamadı.")
        sys.exit(1)
    panel = UyePaneli(vt, uyeler[0])
    panel.show()
    sys.exit(uygulama.exec())