"""Üye ekleme / düzenleme penceresi. Arayüz Qt Designer'da çizildi (uye_formu.ui)."""
import os
import sys

from PyQt6 import uic
from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from pymongo.errors import PyMongoError

from database import Veritabani
from models import PAKETLER, Yonetici

UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uye_formu.ui")


class UyeFormu(QDialog):
    """uye=None ise yeni üye ekler, bir Musteri verilirse onu düzenler."""

    def __init__(self, vt, yonetici, uye=None, parent=None):
        super().__init__(parent)
        uic.loadUi(UI_DOSYASI, self)  # bileşenler (ad_kutusu, paket_kutusu...) self üzerinde hazır olur
        self.vt = vt
        self.yonetici = yonetici
        self.uye = uye
        self.setWindowTitle("Üye Düzenle" if uye else "Yeni Üye")
        self.setFixedWidth(400)

        self.paket_kutusu.addItems(list(PAKETLER))
        self.tarih_kutusu.setDate(QDate.currentDate())

        if uye is not None:
            # Kullanıcı adı ve şifre sadece yeni üye eklerken sorulur.
            for parca in (self.kullanici_etiketi, self.kullanici_kutusu,
                          self.sifre_etiketi, self.sifre_kutusu):
                parca.hide()
            self.ad_kutusu.setText(uye.full_name)
            self.telefon_kutusu.setText(uye.phone)
            self.paket_kutusu.setCurrentText(uye.package_type)
            self.tarih_kutusu.setDate(QDate(uye.start_date.year,
                                            uye.start_date.month,
                                            uye.start_date.day))

        self.kaydet_dugmesi.clicked.connect(self.kaydet)
        self.iptal_dugmesi.clicked.connect(self.reject)

    def kaydet(self):
        bilgiler = dict(full_name=self.ad_kutusu.text(),
                        phone=self.telefon_kutusu.text(),
                        package_type=self.paket_kutusu.currentText(),
                        start_date=self.tarih_kutusu.date().toPyDate())
        try:
            if self.uye is None:
                self.yonetici.uye_ekle(self.vt,
                                       username=self.kullanici_kutusu.text(),
                                       sifre=self.sifre_kutusu.text(), **bilgiler)
            else:
                self.yonetici.uye_guncelle(self.vt, self.uye.member_id, **bilgiler)
        except ValueError as hata:
            # Doğrulama hatası: form açık kalır, kullanıcı düzeltip tekrar dener.
            self.hata_etiketi.setText(str(hata))
            return
        except PyMongoError:
            self.hata_etiketi.setText("Veritabanı hatası, kayıt yapılamadı.")
            return
        self.accept()


if __name__ == "__main__":
    # Deneme amaçlı: formu tek başına "Yeni Üye" modunda açar.
    uygulama = QApplication(sys.argv)
    try:
        vt = Veritabani()
        kayit = vt.users.find_one({"role": "admin"})
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.")
        sys.exit(1)
    yonetici = Yonetici(kayit["_id"], kayit["username"], kayit["password_hash"])
    form = UyeFormu(vt, yonetici)
    print("Kaydedildi." if form.exec() else "İptal edildi.")