"""Tool Calling karşılaştırması: aynı hesap soruları araçsız ve araçlı sorulur.  python tool_test.py"""
import json
import re
from pathlib import Path

from src.araclar import aracli_cevap
from src.llm import MODEL, generate

SISTEM = ("Kira hesabı yapan bir asistansın. Cevabının son satırı 'SONUC: <tutar>' olsun; "
          "tutarı binlik ayırıcısız, ondalık için nokta kullanarak yaz.")

# (mevcut aylık kira, TÜFE on iki aylık ortalaması %) - oranlar varsayımsal test değerleridir
VAKALAR = [(17350, 34.87), (23475, 41.13), (9860, 28.64), (31240, 37.29), (14725, 52.51),
           (46890, 33.78), (7415, 61.36), (28135, 39.92), (19985, 44.47), (52760, 30.19)]


def sonuc_oku(metin):
    bulunan = re.findall(r"SONUC:\s*\**\s*([\d.,]+)", metin or "")
    if not bulunan:
        return None
    s = bulunan[-1].rstrip(".,")
    if "," in s:                                     # 23.400,50
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s):      # 23.400
        s = s.replace(".", "")
    return float(s)


# Her vaka bittikçe kaydedilir; hata olursa tekrar çalıştırınca kaldığı yerden devam eder.
ARA = Path("results/tool_ara.jsonl")
ARA.parent.mkdir(exist_ok=True)
satirlar = [json.loads(x) for x in ARA.read_text(encoding="utf-8").splitlines()] if ARA.exists() else []
biten = {(s["kira"], s["oran"]) for s in satirlar}

for kira, oran in VAKALAR:
    if (kira, oran) in biten:
        continue
    soru = (f"Aylık kiram {kira} TL. TÜFE on iki aylık ortalaması yüzde {oran}. "
            "Yeni dönemde en fazla kaç TL kira istenebilir? Kuruşuna kadar hesapla.")
    dogru = round(kira * (1 + oran / 100), 2)
    aracsiz = sonuc_oku(generate(soru, system=SISTEM))
    metin, cagrilar = aracli_cevap(soru, system=SISTEM)
    aracli = sonuc_oku(metin)
    satirlar.append({
        "kira": kira, "oran": oran, "dogru": dogru, "aracsiz": aracsiz, "aracli": aracli,
        "arac_cagrildi": bool(cagrilar),
        "aracsiz_dogru": aracsiz is not None and abs(aracsiz - dogru) < 0.011,
        "aracli_dogru": aracli is not None and abs(aracli - dogru) < 0.011,
    })
    with ARA.open("a", encoding="utf-8") as f:
        f.write(json.dumps(satirlar[-1]) + "\n")
    print(f"{kira} x %{oran}: doğru={dogru}  araçsız={aracsiz}  araçlı={aracli}")

ozet = {
    "model": MODEL,
    "aracsiz": f"{sum(s['aracsiz_dogru'] for s in satirlar)}/{len(satirlar)}",
    "aracli": f"{sum(s['aracli_dogru'] for s in satirlar)}/{len(satirlar)}",
    "arac_cagrilan": f"{sum(s['arac_cagrildi'] for s in satirlar)}/{len(satirlar)}",
}
Path("results").mkdir(exist_ok=True)
Path("results/tool_test.json").write_text(
    json.dumps({"ozet": ozet, "satirlar": satirlar}, ensure_ascii=False, indent=1), encoding="utf-8")
print("\nÖZET:", ozet)
