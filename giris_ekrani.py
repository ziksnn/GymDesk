"""GymDesk giriş ekranı. Arayüz Qt Designer'da çizildi (giris_ekrani.ui)."""
import os
import sys

from PyQt6 import uic
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget
from pymongo.errors import PyMongoError

from database import Veritabani

UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "giris_ekrani.ui")


class GirisEkrani(QWidget):
    # Giriş doğru olunca, giriş yapan kişiyi (Yonetici veya Musteri) taşıyan sinyal.
    giris_basarili = pyqtSignal(object)

    def __init__(self, vt):
        super().__init__()
        # .ui dosyasındaki bileşenler (kullanici_kutusu, sifre_kutusu, hata_etiketi,
        # giris_dugmesi) bu satırdan sonra self üzerinde hazır olur.
        uic.loadUi(UI_DOSYASI, self)
        self.vt = vt

        # Tıklama veya Enter tuşu giriş denemesini başlatır.
        self.giris_dugmesi.clicked.connect(self.giris_dene)
        self.sifre_kutusu.returnPressed.connect(self.giris_dene)
        self.kullanici_kutusu.returnPressed.connect(lambda: self.sifre_kutusu.setFocus())

    def hata_goster(self, mesaj):
        self.hata_etiketi.setText(mesaj)

    def giris_dene(self):
        kullanici = self.kullanici_kutusu.text().strip()
        sifre = self.sifre_kutusu.text()
        if not kullanici or not sifre:
            self.hata_goster("Kullanıcı adı ve şifre boş bırakılamaz.")
            return
        try:
            kisi = self.vt.giris_yap(kullanici, sifre)
        except PyMongoError:
            self.hata_goster("Veritabanına bağlanılamadı.")
            return
        if kisi is None:
            self.hata_goster("Kullanıcı adı veya şifre hatalı.")
            self.sifre_kutusu.clear()
            return
        self.hata_goster("")
        self.sifre_kutusu.clear()
        self.giris_basarili.emit(kisi)


if __name__ == "__main__":
    uygulama = QApplication(sys.argv)
    try:
        vt = Veritabani()
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.\nMongoDB servisinin çalıştığından emin olun.")
        sys.exit(1)

    ekran = GirisEkrani(vt)
    ekran.giris_basarili.connect(
        lambda kisi: QMessageBox.information(
            ekran, "Giriş başarılı", "Hoş geldin, {} ({})".format(kisi.username, kisi.rol)))
    ekran.show()
    sys.exit(uygulama.exec())