
import calendar
import hashlib
import hmac
import os
from datetime import date

PAKETLER = {"1 Aylık": 1, "3 Aylık": 3, "6 Aylık": 6, "1 Yıllık": 12}
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
UYARI_GUNU = 7


def bitis_hesapla(baslangic, paket):
    
    toplam = baslangic.month - 1 + PAKETLER[paket]
    yil, ay = baslangic.year + toplam // 12, toplam % 12 + 1
    gun = min(baslangic.day, calendar.monthrange(yil, ay)[1])
    return date(yil, ay, gun)


def _ozet(sifre, tuz):
    return hashlib.pbkdf2_hmac("sha256", sifre.encode("utf-8"), tuz, 200_000)


def sifre_hashle(sifre):
    if len(sifre) < 6:
        raise ValueError("Şifre en az 6 karakter olmalı.")
    tuz = os.urandom(16)
    return tuz + _ozet(sifre, tuz)


class Kullanici:
    rol = None

    def __init__(self, user_id, username, password_hash):
        self.user_id = user_id
        self.username = username
        self._password_hash = password_hash

    def sifre_dogrula(self, sifre):
        tuz, ozet = self._password_hash[:16], self._password_hash[16:]
        return hmac.compare_digest(_ozet(sifre, tuz), ozet)

    def yonetici_mi(self):
        return False


class Musteri(Kullanici):
    rol = "member"

    def __init__(self, user_id, username, password_hash, member_id,
                 full_name, phone, package_type, start_date, end_date):
        super().__init__(user_id, username, password_hash)
        self.member_id = member_id
        self.full_name = full_name
        self.phone = phone
        self.package_type = package_type
        self.start_date = start_date
        self.end_date = end_date

    def kalan_gun(self, bugun=None):
        return (self.end_date - (bugun or date.today())).days

    def durum(self, bugun=None):
        kalan = self.kalan_gun(bugun)
        if kalan < 0:
            return "Süresi Doldu"
        if kalan <= UYARI_GUNU:
            return "Bitiyor"
        return "Aktif"


class Yonetici(Kullanici):
    
    rol = "admin"

    def yonetici_mi(self):
        return True

    def uye_ekle(self, vt, **bilgiler):
        return vt.uye_ekle(**bilgiler)

    def uye_guncelle(self, vt, member_id, **bilgiler):
        vt.uye_guncelle(member_id, **bilgiler)

    def uye_sil(self, vt, member_id):
        vt.uye_sil(member_id)

    def program_ata(self, vt, plan):
        return vt.plan_ekle(plan)


class AntrenmanPlani:

    def __init__(self, member_id, day_of_week, muscle_group, exercise,
                 sets, reps, plan_id=None):
        if day_of_week not in GUNLER:
            raise ValueError("Geçersiz gün.")
        if not muscle_group.strip() or not exercise.strip():
            raise ValueError("Bölge ve hareket boş olamaz.")
        if not (1 <= sets <= 20 and 1 <= reps <= 100):
            raise ValueError("Set 1-20, tekrar 1-100 arasında olmalı.")
        self.plan_id = plan_id
        self.member_id = member_id
        self.day_of_week = day_of_week
        self.muscle_group = muscle_group.strip()
        self.exercise = exercise.strip()
        self.sets = sets
        self.reps = reps