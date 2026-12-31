"""wger API'sinden bölgeye göre hareket listesi çeker (sadece okuma)."""
import json
import os
import time
import urllib.request

TABAN = "https://wger.de/api/v2/"
INGILIZCE = 2  # wger'de İngilizce dil numarası
# Programdaki bölge adı -> wger kategori numarası
BOLGE_KATEGORI = {"Göğüs": 11, "Sırt": 12, "Omuz": 13, "Kol": 8, "Bacak": 9, "Karın": 10}
ONBELLEK_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "hareket_onbellek.json")
_bellek = {}         # bu çalışmada okunmuş listeler
_api_kapali = False  # bir kez bağlanılamazsa tekrar tekrar denemeyiz (donmayı önler)


def _getir(url):
    istek = urllib.request.Request(url, headers={"User-Agent": "GymDesk-ders-projesi"})
    with urllib.request.urlopen(istek, timeout=8) as cevap:
        return json.loads(cevap.read().decode("utf-8"))


def _sayfa(kategori):
    return _getir(TABAN + "exerciseinfo/?language={}&category={}&limit=100&format=json".format(
        INGILIZCE, kategori))


def isimleri_ayikla(veri, kategori):
    """API cevabından o kategoriye ait İngilizce hareket isimlerini sıralı listeler."""
    isimler = set()
    for e in veri["results"]:
        if (e.get("category") or {}).get("id") != kategori:
            continue  # sunucu süzmeyi yapmasa bile yanlış bölge karışmaz
        for ceviri in e.get("translations", []):
            ad = (ceviri.get("name") or "").strip()
            if ceviri.get("language") == INGILIZCE and ad:
                isimler.add(ad)
    return sorted(isimler, key=str.lower)


def bolge_hareketleri(bolge):
    """Bölgenin tüm hareketlerini API'den getirir (sayfa sayfa). Hata olursa istisna fırlatır."""
    kategori = BOLGE_KATEGORI[bolge]
    isimler = set()
    veri = _sayfa(kategori)
    for _ in range(5):  # en fazla 5 sayfa: 500 hareket
        isimler.update(isimleri_ayikla(veri, kategori))
        sonraki = veri.get("next")
        if not sonraki or not sonraki.startswith(TABAN):
            break
        veri = _getir(sonraki)
    return sorted(isimler, key=str.lower)


def _onbellek_oku():
    try:
        with open(ONBELLEK_DOSYASI, encoding="utf-8") as dosya:
            veri = json.load(dosya)
        return veri if isinstance(veri, dict) else {}
    except (OSError, ValueError):
        return {}


def _onbellek_yaz(veri):
    try:
        with open(ONBELLEK_DOSYASI, "w", encoding="utf-8") as dosya:
            json.dump(veri, dosya, ensure_ascii=False)
    except OSError:
        pass  # kaydedilemezse program yine çalışır, sadece bir dahaki sefere yavaş olur


def hareketler(bolge, yedek):
    """(liste, kaynak) döndürür. Sıra: bellek -> dosya önbelleği -> API -> yedek liste."""
    global _api_kapali
    if bolge in _bellek:
        return _bellek[bolge]
    onbellek = _onbellek_oku()
    if onbellek.get(bolge):
        _bellek[bolge] = (onbellek[bolge], "wger API (önbellek)")
        return _bellek[bolge]
    if not _api_kapali:
        try:
            liste = bolge_hareketleri(bolge)
            if liste:
                onbellek[bolge] = liste
                _onbellek_yaz(onbellek)
                _bellek[bolge] = (liste, "wger API")
                return _bellek[bolge]
        except (OSError, ValueError, KeyError):  # internet yok, zaman aşımı, bozuk cevap
            _api_kapali = True
    return list(yedek), "yedek liste (API kullanılamadı)"


if __name__ == "__main__":
    # Deneme: her bölge için kaç hareket geldiğini ve süzmenin çalışıp çalışmadığını gösterir.
    for bolge, kategori in BOLGE_KATEGORI.items():
        try:
            baslangic = time.time()
            veri = _sayfa(kategori)
            sure = time.time() - baslangic
            ham = len(veri["results"])
            digerleri = sum(1 for e in veri["results"]
                            if (e.get("category") or {}).get("id") != kategori)
            isimler = isimleri_ayikla(veri, kategori)
            print("{}: toplam={} gelen={} yanlış_kategori={} isim={} süre={:.1f}sn".format(
                bolge, veri.get("count"), ham, digerleri, len(isimler), sure))
            print("   ", isimler[:5])
        except Exception as hata:  # deneme dosyası: her hatayı göster
            print(bolge, "HATA:", type(hata).__name__, hata)