"""Tool Calling: hesaplar modele bırakılmaz, model bu Python fonksiyonlarını çağırır."""
from src.llm import generate

CAGRILAR = []   # arayüzde "model hangi aracı çağırdı" göstermek için


def yasal_kira_artisi(mevcut_kira: float, tufe_ortalama: float, talep_edilen_kira: float = 0) -> dict:
    """TBK 344'e göre yenilenen dönemde uygulanabilecek en yüksek kirayı hesaplar.

    Args:
        mevcut_kira: Şu an ödenen aylık kira (TL).
        tufe_ortalama: TÜFE on iki aylık ortalamalara göre değişim oranı (yüzde, örn. 34.5).
        talep_edilen_kira: Kiraya verenin istediği yeni aylık kira (TL). Yoksa 0.
    """
    azami = round(mevcut_kira * (1 + tufe_ortalama / 100), 2)
    sonuc = {"azami_yeni_kira": azami, "azami_artis_tutari": round(azami - mevcut_kira, 2)}
    if talep_edilen_kira:
        sonuc["talep_sinir_icinde"] = talep_edilen_kira <= azami
        sonuc["asan_tutar"] = round(max(0, talep_edilen_kira - azami), 2)
    CAGRILAR.append({"arac": "yasal_kira_artisi",
                     "girdi": {"mevcut_kira": mevcut_kira, "tufe_ortalama": tufe_ortalama,
                               "talep_edilen_kira": talep_edilen_kira}, "sonuc": sonuc})
    return sonuc


def guvence_siniri(aylik_kira: float, istenen_guvence: float = 0) -> dict:
    """TBK 342'ye göre alınabilecek en yüksek güvence (depozito) tutarını hesaplar.

    Args:
        aylik_kira: Aylık kira (TL).
        istenen_guvence: İstenen toplam güvence (TL). Yoksa 0.
    """
    sinir = round(aylik_kira * 3, 2)
    sonuc = {"azami_guvence": sinir}
    if istenen_guvence:
        sonuc["sinir_icinde"] = istenen_guvence <= sinir
        sonuc["asan_tutar"] = round(max(0, istenen_guvence - sinir), 2)
    CAGRILAR.append({"arac": "guvence_siniri",
                     "girdi": {"aylik_kira": aylik_kira, "istenen_guvence": istenen_guvence},
                     "sonuc": sonuc})
    return sonuc


ARACLAR = [yasal_kira_artisi, guvence_siniri]


def aracli_cevap(prompt, system=None):
    """(cevap_metni, çağrılan_araçlar) döndürür."""
    CAGRILAR.clear()
    metin = generate(prompt, system=system, tools=ARACLAR)
    return metin, list(CAGRILAR)
