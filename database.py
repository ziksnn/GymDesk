"""MongoDB işlemleri (CRUD)."""
from datetime import date, datetime

from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

from models import (PAKETLER, AntrenmanPlani, Musteri, Yonetici,
                    bitis_hesapla, sifre_hashle)


def _tarih_yaz(d):
    # MongoDB "date" tipini saklayamaz, datetime gerekir.
    return datetime(d.year, d.month, d.day)


def _uye_bilgisi_hazirla(full_name, phone, package_type, start_date):
    full_name = " ".join(full_name.split())
    phone = phone.replace(" ", "")
    if len(full_name) < 3:
        raise ValueError("Ad soyad en az 3 karakter olmalı.")
    if not (phone.isascii() and phone.isdigit() and len(phone) in (10, 11)):
        raise ValueError("Telefon 10 veya 11 rakam olmalı.")
    if package_type not in PAKETLER:
        raise ValueError("Geçersiz paket.")
    if not isinstance(start_date, date):
        raise ValueError("Geçersiz başlangıç tarihi.")
    return {
        "full_name": full_name,
        "phone": phone,
        "package_type": package_type,
        "start_date": _tarih_yaz(start_date),
        "end_date": _tarih_yaz(bitis_hesapla(start_date, package_type)),
    }


def _kullanici_adi_hazirla(username):
    username = username.strip().lower()
    if len(username) < 3 or " " in username:
        raise ValueError("Kullanıcı adı en az 3 karakter olmalı ve boşluk içermemeli.")
    return username


class Veritabani:
    def __init__(self, uri="mongodb://localhost:27017", ad="gymdesk", client=None):
        self.client = client or MongoClient(uri, serverSelectionTimeoutMS=3000)
        self.db = self.client[ad]
        self.users = self.db["users"]
        self.members = self.db["members"]
        self.plans = self.db["workout_plans"]
        self.users.create_index("username", unique=True)
        self.members.create_index("user_id", unique=True)
        self.plans.create_index([("member_id", ASCENDING)])

    def _kullanici_ekle(self, username, sifre, role):
        kayit = {"username": _kullanici_adi_hazirla(username),
                 "password_hash": sifre_hashle(sifre), "role": role}
        try:
            return self.users.insert_one(kayit).inserted_id
        except DuplicateKeyError:
            raise ValueError("Bu kullanıcı adı zaten kayıtlı.")

    def admin_var_mi(self):
        return self.users.count_documents({"role": "admin"}) > 0

    def admin_ekle(self, username, sifre):
        return self._kullanici_ekle(username, sifre, "admin")

    def giris_yap(self, username, sifre):
        """Başarılıysa Yonetici veya Musteri, değilse None döndürür."""
        u = self.users.find_one({"username": username.strip().lower()})
        if not u:
            return None
        if u["role"] == "admin":
            kisi = Yonetici(u["_id"], u["username"], u["password_hash"])
        else:
            m = self.members.find_one({"user_id": u["_id"]})
            if not m:
                return None
            kisi = self._musteri(m, u)
        return kisi if kisi.sifre_dogrula(sifre) else None

    def _musteri(self, m, u):
        return Musteri(u["_id"], u["username"], u["password_hash"], m["_id"],
                       m["full_name"], m["phone"], m["package_type"],
                       m["start_date"].date(), m["end_date"].date())

    def uye_ekle(self, username, sifre, full_name, phone, package_type, start_date):
        bilgi = _uye_bilgisi_hazirla(full_name, phone, package_type, start_date)
        user_id = self._kullanici_ekle(username, sifre, "member")
        try:
            return self.members.insert_one(dict(bilgi, user_id=user_id)).inserted_id
        except Exception:
            self.users.delete_one({"_id": user_id})  # yarım kayıt kalmasın
            raise

    def uyeleri_getir(self):
        kullanicilar = {u["_id"]: u for u in self.users.find({"role": "member"})}
        return [self._musteri(m, kullanicilar[m["user_id"]])
                for m in self.members.find().sort("full_name", ASCENDING)
                if m["user_id"] in kullanicilar]

    def uye_guncelle(self, member_id, full_name, phone, package_type, start_date):
        bilgi = _uye_bilgisi_hazirla(full_name, phone, package_type, start_date)
        sonuc = self.members.update_one({"_id": member_id}, {"$set": bilgi})
        if sonuc.matched_count == 0:
            raise ValueError("Üye bulunamadı.")

    def uye_sil(self, member_id):
        m = self.members.find_one({"_id": member_id})
        if not m:
            raise ValueError("Üye bulunamadı.")
        self.plans.delete_many({"member_id": member_id})
        self.members.delete_one({"_id": member_id})
        self.users.delete_one({"_id": m["user_id"]})

    def plan_ekle(self, plan):
        if not self.members.find_one({"_id": plan.member_id}):
            raise ValueError("Üye bulunamadı.")
        kayit = dict(vars(plan))
        del kayit["plan_id"]
        return self.plans.insert_one(kayit).inserted_id

    def planlari_getir(self, member_id):
        return [AntrenmanPlani(p["member_id"], p["day_of_week"], p["muscle_group"],
                               p["exercise"], p["sets"], p["reps"], p["_id"])
                for p in self.plans.find({"member_id": member_id}).sort("_id", ASCENDING)]

    def plan_guncelle(self, plan_id, plan):
        """Mevcut bir hareketin gün, bölge, hareket, set ve tekrarını değiştirir."""
        kayit = dict(vars(plan))
        del kayit["plan_id"]
        del kayit["member_id"]  # hareketin sahibi değişmez
        sonuc = self.plans.update_one({"_id": plan_id}, {"$set": kayit})
        if sonuc.matched_count == 0:
            raise ValueError("Hareket bulunamadı.")

    def plan_sil(self, plan_id):
        self.plans.delete_one({"_id": plan_id})