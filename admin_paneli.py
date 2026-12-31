"""GymDesk admin paneli: üye tablosu, arama, filtre, renklendirme, silme.
Arayüz Qt Designer'da çizildi (admin_paneli.ui)."""
import os
import sys

from PyQt6 import uic
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QHeaderView,
                             QMessageBox, QTableWidgetItem, QWidget)
from pymongo.errors import PyMongoError

from database import Veritabani
from istatistik_ekrani import IstatistikEkrani
from models import Yonetici
from program_ekrani import ProgramEkrani
from uye_formu import UyeFormu

UI_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin_paneli.ui")
SUTUNLAR = ["No", "Ad Soyad", "Telefon", "Paket", "Bitiş Tarihi", "Kalan Gün", "Durum"]
FILTRELER = ["Tümü", "Bitişi yaklaşanlar", "Süresi dolanlar", "Aktif"]
FILTRE_DURUMU = {"Bitişi yaklaşanlar": "Bitiyor", "Süresi dolanlar": "Süresi Doldu",
                 "Aktif": "Aktif"}
RENKLER = {"Süresi Doldu": "#f4a9a9", "Bitiyor": "#fff29a", "Aktif": "#bfeaa8"}
ALFABE = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_kucuk(metin):
    """Türkçe harfleri doğru küçültür (İ -> i, I -> ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def tr_siralama(metin):
    """Türkçe alfabe sırası için sıralama anahtarı (Ç, Ş, İ doğru yerde olsun)."""
    return [ALFABE.index(h) if h in ALFABE else len(ALFABE) + ord(h)
            for h in tr_kucuk(metin)]


def uyeleri_filtrele(uyeler, aranan, filtre, bugun=None):
    """Aranan metne (ad veya telefon) ve seçilen duruma göre üyeleri süzer."""
    aranan = tr_kucuk(aranan.strip())
    telefon = aranan.replace(" ", "")
    hedef = FILTRE_DURUMU.get(filtre)
    sonuc = []
    for uye in uyeler:
        if hedef and uye.durum(bugun) != hedef:
            continue
        if aranan and aranan not in tr_kucuk(uye.full_name) \
                and not (telefon and telefon in uye.phone):
            continue
        sonuc.append(uye)
    return sorted(sonuc, key=lambda u: tr_siralama(u.full_name))


class AdminPaneli(QWidget):
    cikis_istendi = pyqtSignal()

    def __init__(self, vt, yonetici):
        super().__init__()
        uic.loadUi(UI_DOSYASI, self)  # bileşenler (tablo, arama_kutusu...) self üzerinde hazır olur
        self.vt = vt
        self.yonetici = yonetici
        self.uyeler = []    # veritabanından gelen tüm üyeler
        self.gorunen = []   # aramaya ve filtreye göre tabloda görünenler

        self.baslik_etiketi.setText("ADMİN PANELİ  -  " + yonetici.username)
        self.filtre_kutusu.addItems(FILTRELER)

        self.tablo.setColumnCount(len(SUTUNLAR))
        self.tablo.setHorizontalHeaderLabels(SUTUNLAR)
        self.tablo.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tablo.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        # Arama kutusu veya filtre değişince tablo hemen güncellenir.
        self.arama_kutusu.textChanged.connect(self.tabloyu_guncelle)
        self.filtre_kutusu.currentIndexChanged.connect(self.tabloyu_guncelle)
        self.sil_dugmesi.clicked.connect(self.uye_sil)
        self.yeni_dugmesi.clicked.connect(self.yeni_uye)
        self.duzenle_dugmesi.clicked.connect(self.uye_duzenle)
        self.program_dugmesi.clicked.connect(self.program_yaz)
        self.istatistik_dugmesi.clicked.connect(self.istatistikleri_goster)
        self.cikis_dugmesi.clicked.connect(self.cikis)

        self.verileri_yenile()

    def verileri_yenile(self):
        """Üyeleri veritabanından yeniden çeker."""
        try:
            self.uyeler = self.vt.uyeleri_getir()
        except PyMongoError:
            QMessageBox.warning(self, "GymDesk", "Üyeler veritabanından okunamadı.")
            return
        self.tabloyu_guncelle()

    def tabloyu_guncelle(self):
        """Tabloyu arama ve filtreye göre doldurur, durumuna göre renklendirir."""
        self.gorunen = uyeleri_filtrele(self.uyeler, self.arama_kutusu.text(),
                                        self.filtre_kutusu.currentText())
        self.tablo.setRowCount(len(self.gorunen))
        for satir, uye in enumerate(self.gorunen):
            kalan = uye.kalan_gun()
            durum = uye.durum()
            degerler = [str(satir + 1), uye.full_name, uye.phone, uye.package_type,
                        uye.end_date.strftime("%d.%m.%Y"),
                        "{} Gün".format(kalan) if kalan >= 0 else "Süresi doldu",
                        durum]
            for sutun, deger in enumerate(degerler):
                hucre = QTableWidgetItem(deger)
                hucre.setBackground(QColor(RENKLER[durum]))
                hucre.setForeground(QColor("black"))
                self.tablo.setItem(satir, sutun, hucre)

        sayilar = {d: 0 for d in RENKLER}
        for uye in self.uyeler:
            sayilar[uye.durum()] += 1
        self.ozet_etiketi.setText(
            "Toplam: {}  |  Aktif: {}  |  Bitiyor: {}  |  Süresi dolmuş: {}".format(
                len(self.uyeler), sayilar["Aktif"], sayilar["Bitiyor"],
                sayilar["Süresi Doldu"]))

    def istatistikleri_goster(self):
        IstatistikEkrani(self.uyeler, parent=self).exec()

    def secili_uye(self):
        """Tabloda seçili üyeyi döndürür, seçim yoksa uyarıp None döndürür."""
        satir = self.tablo.currentRow()
        if satir < 0 or satir >= len(self.gorunen):
            QMessageBox.information(self, "GymDesk", "Önce tablodan bir üye seçin.")
            return None
        return self.gorunen[satir]

    def yeni_uye(self):
        if UyeFormu(self.vt, self.yonetici, parent=self).exec():
            self.verileri_yenile()  # kayıt yapıldıysa tabloyu tazele

    def uye_duzenle(self):
        uye = self.secili_uye()
        if uye is None:
            return
        if UyeFormu(self.vt, self.yonetici, uye=uye, parent=self).exec():
            self.verileri_yenile()

    def program_yaz(self):
        uye = self.secili_uye()
        if uye is None:
            return
        ProgramEkrani(self.vt, self.yonetici, uye, parent=self).exec()

    def uye_sil(self):
        uye = self.secili_uye()
        if uye is None:
            return
        evet, hayir = QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No
        cevap = QMessageBox.question(
            self, "Üyeyi sil",
            "{} silinecek. Hesabı ve antrenman programı da silinir.\nEmin misiniz?".format(
                uye.full_name), evet | hayir, hayir)
        if cevap != evet:
            return
        try:
            self.yonetici.uye_sil(self.vt, uye.member_id)
        except (ValueError, PyMongoError) as hata:
            QMessageBox.warning(self, "GymDesk", "Silinemedi: {}".format(hata))
            return
        self.verileri_yenile()

    def cikis(self):
        self.cikis_istendi.emit()
        self.close()


if __name__ == "__main__":
    # Deneme amaçlı: girişi atlayıp ilk yönetici ile paneli doğrudan açar.
    uygulama = QApplication(sys.argv)
    try:
        vt = Veritabani()
        kayit = vt.users.find_one({"role": "admin"})
    except PyMongoError:
        QMessageBox.critical(None, "GymDesk", "MongoDB'ye bağlanılamadı.")
        sys.exit(1)
    if kayit is None:
        QMessageBox.critical(None, "GymDesk", "Önce kurulum.py ile yönetici oluşturun.")
        sys.exit(1)
    yonetici = Yonetici(kayit["_id"], kayit["username"], kayit["password_hash"])
    panel = AdminPaneli(vt, yonetici)
    panel.show()
    sys.exit(uygulama.exec())