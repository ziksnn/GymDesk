
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox
from pymongo.errors import PyMongoError

from admin_paneli import AdminPaneli
from database import Veritabani
from giris_ekrani import GirisEkrani
from uye_paneli import UyePaneli


class GymDeskUygulamasi:
    def __init__(self, vt):
        self.vt = vt
        self.giris = GirisEkrani(vt)
        self.giris.giris_basarili.connect(self.giris_yapildi)
        self.panel = None  # açık pencereye referans tutmazsak Python onu siler

    def baslat(self):
        self.giris.show()

    def giris_yapildi(self, kisi):
        # Rol neyse onun paneli açılır: yönetici -> admin paneli, üye -> üye paneli.
        if kisi.yonetici_mi():
            self.panel = AdminPaneli(self.vt, kisi)
        else:
            self.panel = UyePaneli(self.vt, kisi)
        self.panel.cikis_istendi.connect(self.giris.show)  # Çıkış -> giriş ekranı
        self.giris.hide()
        self.panel.show()


if __name__ == "__main__":
    qt_uygulamasi = QApplication(sys.argv)
    try:
        vt = Veritabani()
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk",
                             "MongoDB'ye bağlanılamadı.\nMongoDB servisinin çalıştığından emin olun.")
        sys.exit(1)
    program = GymDeskUygulamasi(vt)
    program.baslat()
    sys.exit(qt_uygulamasi.exec())