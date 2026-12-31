"""Seçilen üyeye haftalık antrenman programı yazma penceresi.
Arayüz Qt Designer'da çizildi (program_ekrani.ui)."""
import os
import sys

from PyQt6 import uic
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QDialog,
                             QHeaderView, QMessageBox, QTableWidgetItem)
from pymongo.errors import PyMongoError

from api_hareketler import hareketler
from database import Veritabani
from models import GUNLER, AntrenmanPlani, Yonetici

# Bölge seçilince hareket listesi buna göre dolar.
HAREKETLER = {
    "Göğüs": ["Bench Press", "Incline Dumbbell Press", "Dumbbell Fly", "Butterfly", "Push-Up"],
    "Sırt": ["Lat Pulldown", "Barbell Row", "Dumbbell Row", "Seated Cable Row", "Pull-Up"],
    "Omuz": ["Shoulder Press", "Lateral Raise", "Front Raise", "Face Pull"],
    "Kol": ["Barbell Curl", "Hammer Curl", "Triceps Pushdown", "Skull Crusher"],
    "Bacak": ["Squat", "Leg Press", "Leg Extension", "Leg Curl", "Calf Raise"],
    "Karın": ["Plank", "Crunch", "Leg Raise"],
}
UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "program_ekrani.ui")
SUTUNLAR = ["Gün", "Bölge", "Hareket", "Set", "Tekrar"]


class ProgramEkrani(QDialog):
    def __init__(self, vt, yonetici, uye, parent=None):
        super().__init__(parent)
        uic.loadUi(UI_DOSYASI, self)  # bileşenler (tablo, gun_kutusu...) self üzerinde hazır olur
        self.vt = vt
        self.yonetici = yonetici
        self.uye = uye
        self.planlar = []  # tabloda görünen hareketler (satır sırasıyla aynı)
        self.setWindowTitle("Antrenman Programı - " + uye.full_name)

        self.baslik_etiketi.setText("YAZILAN PROGRAM:  " + uye.full_name)
        kalan = uye.kalan_gun()
        kalan_metin = "{} Gün".format(kalan) if kalan >= 0 else "Süresi doldu"
        self.bilgi_etiketi.setText(
            "Paket: {}      Kalan Üyelik Süresi: {}".format(uye.package_type, kalan_metin))

        self.gun_kutusu.addItems(GUNLER)
        self.bolge_kutusu.addItems(list(HAREKETLER))

        self.tablo.setColumnCount(len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tablo.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        # Satır seçilince hareketin değerleri üstteki kutulara yazılır.
        self.tablo.itemSelectionChanged.connect(self.secimi_forma_yaz)

        self.bolge_kutusu.currentTextChanged.connect(self.hareketleri_doldur)
        self.hareketleri_doldur()
        self.ekle_dugmesi.clicked.connect(self.hareket_ekle)
        self.guncelle_dugmesi.clicked.connect(self.hareket_guncelle)
        self.sil_dugmesi.clicked.connect(self.hareket_sil)
        self.kapat_dugmesi.clicked.connect(self.accept)

        self.yenile()

    def hareketleri_doldur(self):
        """Seçili bölgeye ait hareketleri hareket kutusuna koyar."""
        bolge = self.bolge_kutusu.currentText()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)  # ilk indirmede bekleme imleci
        try:
            liste, kaynak = hareketler(bolge, HAREKETLER[bolge])
        finally:
            QApplication.restoreOverrideCursor()
        self.hareket_kutusu.clear()
        self.hareket_kutusu.addItems(liste)
        self.kaynak_etiketi.setText("Hareket listesi kaynağı: " + kaynak)

    def yenile(self):
        """Programı veritabanından okuyup günlere göre sıralı gösterir."""
        try:
            planlar = self.vt.planlari_getir(self.uye.member_id)
        except PyMongoError:
            self.hata_etiketi.setText("Program okunamadı.")
            return
        # sorted kararlıdır: aynı günün hareketleri eklenme sırasını korur.
        self.planlar = sorted(planlar, key=lambda p: GUNLER.index(p.day_of_week))
        self.tablo.setRowCount(len(self.planlar))
        for satir, p in enumerate(self.planlar):
            for sutun, deger in enumerate([p.day_of_week, p.muscle_group,
                                           p.exercise, str(p.sets), str(p.reps)]):
                self.tablo.setItem(satir, sutun, QTableWidgetItem(deger))

    def hareket_ekle(self):
        gun = self.gun_kutusu.currentText()
        hareket = self.hareket_kutusu.currentText()
        if any(p.day_of_week == gun and p.exercise == hareket for p in self.planlar):
            self.hata_etiketi.setText("Bu hareket o güne zaten eklenmiş.")
            return
        try:
            plan = AntrenmanPlani(self.uye.member_id, gun, self.bolge_kutusu.currentText(),
                                  hareket, self.set_kutusu.value(), self.tekrar_kutusu.value())
            self.yonetici.program_ata(self.vt, plan)
        except ValueError as hata:
            self.hata_etiketi.setText(str(hata))
            return
        except PyMongoError:
            self.hata_etiketi.setText("Veritabanı hatası, hareket eklenemedi.")
            return
        self.hata_etiketi.setText("")
        self.yenile()

    def secimi_forma_yaz(self):
        satir = self.tablo.currentRow()
        if satir < 0 or satir >= len(self.planlar):
            return
        p = self.planlar[satir]
        self.gun_kutusu.setCurrentText(p.day_of_week)
        self.bolge_kutusu.setCurrentText(p.muscle_group)  # hareket listesini de yeniler
        if self.hareket_kutusu.findText(p.exercise) < 0:
            self.hareket_kutusu.addItem(p.exercise)  # eski kayıt listede yoksa kaybolmasın
        self.hareket_kutusu.setCurrentText(p.exercise)
        self.set_kutusu.setValue(p.sets)
        self.tekrar_kutusu.setValue(p.reps)
        self.hata_etiketi.setText("")

    def hareket_guncelle(self):
        satir = self.tablo.currentRow()
        if satir < 0 or satir >= len(self.planlar):
            self.hata_etiketi.setText("Önce güncellenecek hareketi seçin.")
            return
        eski = self.planlar[satir]
        gun = self.gun_kutusu.currentText()
        hareket = self.hareket_kutusu.currentText()
        if any(p.plan_id != eski.plan_id and p.day_of_week == gun and p.exercise == hareket
               for p in self.planlar):
            self.hata_etiketi.setText("Bu hareket o güne zaten eklenmiş.")
            return
        try:
            yeni = AntrenmanPlani(self.uye.member_id, gun, self.bolge_kutusu.currentText(),
                                  hareket, self.set_kutusu.value(), self.tekrar_kutusu.value())
            self.vt.plan_guncelle(eski.plan_id, yeni)
        except ValueError as hata:
            self.hata_etiketi.setText(str(hata))
            return
        except PyMongoError:
            self.hata_etiketi.setText("Veritabanı hatası, hareket güncellenemedi.")
            return
        self.hata_etiketi.setText("")
        self.yenile()

    def hareket_sil(self):
        satir = self.tablo.currentRow()
        if satir < 0 or satir >= len(self.planlar):
            self.hata_etiketi.setText("Önce silinecek hareketi seçin.")
            return
        try:
            self.vt.plan_sil(self.planlar[satir].plan_id)
        except PyMongoError:
            self.hata_etiketi.setText("Veritabanı hatası, hareket silinemedi.")
            return
        self.hata_etiketi.setText("")
        self.yenile()


if __name__ == "__main__":
    # Deneme amaçlı: listedeki ilk üye için pencereyi tek başına açar.
    uygulama = QApplication(sys.argv)
    try:
        vt = Veritabani()
        kayit = vt.users.find_one({"role": "admin"})
        uyeler = vt.uyeleri_getir()
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.")
        sys.exit(1)
    if kayit is None or not uyeler:
        QMessageBox.critical(None, "GymDesk", "Yönetici veya üye bulunamadı.")
        sys.exit(1)
    yonetici = Yonetici(kayit["_id"], kayit["username"], kayit["password_hash"])
    ProgramEkrani(vt, yonetici, uyeler[0]).exec()