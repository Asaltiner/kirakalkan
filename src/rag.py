"""RAG: TBK kira maddelerini parçalar, vektöre çevirir ve her sözleşme maddesine en yakın olanları getirir."""
import json
import re
import time
from pathlib import Path

import numpy as np
from google.genai import errors, types

from src.llm import get_client

METIN = Path("data/tbk_kira.txt")
ONBELLEK = Path("data/tbk_vektor.json")
EMBED_MODEL = "gemini-embedding-001"


def parcala(metin):
    """Kanun metnini {madde_no: metin} sözlüğüne böler (her parça bir madde)."""
    parcalar = {}
    for parca in re.split(r"(?=MADDE\s*\d{3}\b)", metin):
        bas = re.match(r"MADDE\s*(\d{3})", parca)
        if bas and 299 <= int(bas.group(1)) <= 356:
            parcalar[int(bas.group(1))] = " ".join(parca.split())
    return parcalar


def vektorle(metinler, gorev):
    for deneme in range(5):
        try:
            cevap = get_client().models.embed_content(
                model=EMBED_MODEL, contents=metinler,
                config=types.EmbedContentConfig(task_type=gorev),
            )
            break
        except errors.APIError as hata:
            # Ücretsiz katman: dakikada 100 embedding. Dolunca bekle ve tekrar dene.
            if hata.code != 429 or deneme == 4:
                raise
            print("  Embedding limiti doldu, 30 sn bekleniyor...")
            time.sleep(30)
    v = np.array([e.values for e in cevap.embeddings])
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def indeks():
    """Kanun vektörlerini bir kez hesaplar, dosyada saklar."""
    parcalar = parcala(METIN.read_text(encoding="utf-8"))
    if not parcalar:
        raise RuntimeError("data/tbk_kira.txt içinde 'MADDE 299' biçiminde madde bulunamadı.")
    nolar = sorted(parcalar)
    if ONBELLEK.exists():
        kayit = json.loads(ONBELLEK.read_text(encoding="utf-8"))
        if kayit["nolar"] == nolar:
            return parcalar, nolar, np.array(kayit["vektorler"])
    vektorler = vektorle([parcalar[n] for n in nolar], "RETRIEVAL_DOCUMENT")
    ONBELLEK.write_text(json.dumps({"nolar": nolar, "vektorler": vektorler.tolist()}), encoding="utf-8")
    return parcalar, nolar, vektorler


def ilgili_maddeler(sorgular, k=3):
    """Her sorgu için en yakın k kanun maddesini bulur, birleşimini metin olarak döndürür."""
    parcalar, nolar, vektorler = indeks()
    benzerlik = vektorle(sorgular, "RETRIEVAL_QUERY") @ vektorler.T
    secilen = {nolar[i] for satir in benzerlik for i in np.argsort(satir)[-k:]}
    return "\n\n".join(parcalar[n] for n in sorted(secilen))