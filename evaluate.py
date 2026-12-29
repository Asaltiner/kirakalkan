"""Bir prompt sürümünü bir test setinde çalıştırır ve puanlar.
Kullanım: python evaluate.py v0            (ana test seti)
          python evaluate.py v0 holdout    (görülmemiş maddeler)"""
import json
import re
import sys
from pathlib import Path

from src.llm import MODEL, generate
from src.prompts import SURUMLER
from src.zincir import zincirli_analiz

SATIR_BASI = re.compile(r"^[\s*#|>\-]*(?:madde\s*)?(\d{1,2})\s*[\).:|\-]", re.I | re.M)
TBK_NO = re.compile(r"\b(29\d|3[0-7]\d)\b")


def coz(metin):
    """Serbest metin cevabı {madde_no: (karar, tbk)} sözlüğüne çevirir."""
    sonuc = {}
    baslar = list(SATIR_BASI.finditer(metin))
    for i, bas in enumerate(baslar):
        son = baslar[i + 1].start() if i + 1 < len(baslar) else len(metin)
        blok = metin[bas.end():son].replace("İ", "i").lower()
        karar = "gecersiz" if "geçersiz" in blok else "gecerli" if "geçerli" in blok else None
        tbk = TBK_NO.search(blok)
        sonuc[int(bas.group(1))] = (karar, int(tbk.group(1)) if tbk else None)
    return sonuc


def tahmin_al(surum, maddeler):
    """Modeli çağırır; (ham_cevap, tahminler) döndürür."""
    if surum == "v5":   # Prompt Chaining: v4 analizi + ikinci çağrıda denetim
        cevap = zincirli_analiz(maddeler)
        return cevap.model_dump(), {m.no: (m.karar, m.tbk_madde) for m in cevap.maddeler}
    system, prompt, *sema = SURUMLER[surum](maddeler)
    if sema:   # Structured Output: cevap doğrudan nesne olarak gelir
        cevap = generate(prompt, system=system, schema=sema[0])
        if not cevap:
            return None, {}
        return cevap.model_dump(), {m.no: (m.karar, m.tbk_madde) for m in cevap.maddeler}
    cevap = generate(prompt, system=system)   # serbest metin: kendimiz ayrıştırırız
    return cevap, coz(cevap)


def calistir(surum, set_adi="test_seti"):
    test_seti = json.loads(Path(f"data/{set_adi}.json").read_text(encoding="utf-8"))
    satirlar, ham = [], {}
    for sozlesme in test_seti:
        ham[sozlesme["id"]], tahminler = tahmin_al(surum, sozlesme["maddeler"])
        for m in sozlesme["maddeler"]:
            karar, tbk = tahminler.get(m["no"], (None, None))
            satirlar.append({
                "id": f"{sozlesme['id']}-{m['no']}", "metin": m["metin"], "zor": m["zor"],
                "beklenen": m["beklenen"], "tahmin": karar,
                "beklenen_tbk": m["tbk"], "tahmin_tbk": tbk,
                "karar_dogru": karar == m["beklenen"], "tbk_dogru": tbk in m["tbk"],
            })
        print(sozlesme["id"], "tamam")

    zorlar = [s for s in satirlar if s["zor"]]
    ozet = {
        "surum": surum, "set": set_adi, "model": MODEL,
        "karar": f"{sum(s['karar_dogru'] for s in satirlar)}/{len(satirlar)}",
        "zor_karar": f"{sum(s['karar_dogru'] for s in zorlar)}/{len(zorlar)}",
        "kanun_maddesi": f"{sum(s['tbk_dogru'] for s in satirlar)}/{len(satirlar)}",
        "okunamayan": sum(s["tahmin"] is None for s in satirlar),
    }
    Path("results").mkdir(exist_ok=True)
    Path(f"results/{surum}_{set_adi}.json").write_text(
        json.dumps({"ozet": ozet, "satirlar": satirlar, "ham_cevaplar": ham},
                   ensure_ascii=False, indent=1), encoding="utf-8")

    print("\nYanlış kararlar:")
    for s in satirlar:
        if not s["karar_dogru"]:
            print(f"  {s['id']}: beklenen {s['beklenen']}, gelen {s['tahmin']} | {s['metin'][:60]}")
    print("\nÖZET:", ozet)


if __name__ == "__main__":
    calistir(*(sys.argv[1:] or ["v0"]))