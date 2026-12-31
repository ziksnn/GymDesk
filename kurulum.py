"""İlk yönetici hesabını oluşturur. Bir kez çalıştırılır."""
from pymongo.errors import PyMongoError

from database import Veritabani

try:
    vt = Veritabani()
    if vt.admin_var_mi():
        print("Yönetici hesabı zaten var.")
    else:
        ad = input("Yönetici kullanıcı adı: ")
        sifre = input("Şifre (en az 6 karakter): ")
        vt.admin_ekle(ad, sifre)
        print("Yönetici hesabı oluşturuldu.")
except ValueError as e:
    print("Hata:", e)
except PyMongoError as e:
    print("Veritabanı hatası:", e)