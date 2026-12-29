"""KiraKalkan web arayüzü.  Çalıştırma: streamlit run app.py"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st
from pypdf import PdfReader

from evaluate import tahmin_al
from src.araclar import aracli_cevap, guvence_siniri, yasal_kira_artisi
from src.llm import MODEL, generate
from src.prompts import SURUMLER
from src.rag import METIN, ilgili_maddeler, parcala
from src.zincir import VERI_UYARISI, analiz_et, maddelere_ayir, ozet_rapor

st.set_page_config(page_title="KiraKalkan", page_icon="🛡️", layout="wide")

ORNEK = """KONUT KİRA SÖZLEŞMESİ
1. Aylık kira bedeli 18.000 TL olup her ayın beşine kadar banka hesabına yatırılır.
2. Kiracı 72.000 TL depozitoyu kiraya verene elden teslim eder.
3. Kira bedeli her yıl yüzde 90 oranında artırılır.
4. Kira bir gün dahi geç ödenirse kalan tüm aylara ait kiralar muaccel olur.
5. Elektrik, su ve doğalgaz giderleri kiracıya aittir.
6. Kiraya veren, sözleşme süresi bittiğinde gerekçe göstermeden kiracıyı tahliye edebilir.
7. Kiracı, kiraya verenin yazılı rızası olmadan konutu alt kiraya veremez."""

ACIKLAMA = {
    "v0": "Zero-shot: düz istek",
    "v1": "Rol ve karar kuralları (sistem promptu)",
    "v2": "Structured Output + gerekçe alanı",
    "v3": "Few-shot örnekler",
    "v4": "RAG: ilgili kanun maddeleri",
    "v5": "Prompt Chaining: analiz + denetim",
}


@st.cache_data
def kanun():
    return parcala(METIN.read_text(encoding="utf-8"))


def pdf_oku(dosya):
    return "\n".join(s.extract_text() or "" for s in PdfReader(dosya).pages)


with st.sidebar:
    st.header("🛡️ KiraKalkan")
    st.caption(f"Model: `{MODEL}`")
    st.warning("Bu uygulama hukuki danışmanlık değildir. Önemli kararlar için avukata danış.")
    st.info("Ücretsiz API katmanında gönderilen metinler model geliştirmede kullanılabilir. "
            "Gerçek isim, T.C. kimlik no ve adres girme.")

st.title("🛡️ KiraKalkan")
st.caption("Yapay zeka destekli konut kira sözleşmesi analiz asistanı")

analiz_tab, hesap_tab, sohbet_tab, taslak_tab, lab_tab, test_tab = st.tabs(
    ["📄 Sözleşme Analizi", "🧮 Kira Hesaplayıcı", "💬 Soru-Cevap",
     "✉️ Mesaj Taslağı", "🧪 Prompt Laboratuvarı", "📊 Test Sonuçları"])

# ---------------------------------------------------------------- 1. Analiz
with analiz_tab:
    dosya = st.file_uploader("Sözleşme PDF'i yükle (isteğe bağlı)", type="pdf")
    if st.button("Örnek sözleşmeyi doldur"):
        st.session_state.metin = ORNEK
    metin = st.text_area("veya sözleşme metnini yapıştır", key="metin", height=220)
    denetimli = st.toggle("İkinci denetim adımı (v5, daha yavaş)")

    if st.button("Analiz et", type="primary"):
        kaynak = pdf_oku(dosya) if dosya else metin
        if not kaynak.strip():
            st.warning("Önce bir sözleşme yükle veya yapıştır.")
        else:
            try:
                with st.status("Sözleşme inceleniyor...", expanded=True) as durum:
                    st.write("1) Maddelere ayrılıyor")
                    maddeler = maddelere_ayir(kaynak)
                    st.write(f"2) {len(maddeler)} madde, ilgili kanun maddeleriyle analiz ediliyor")
                    sonuclar = analiz_et(maddeler, denetimli)
                    st.write("3) Özet rapor yazılıyor")
                    ozet = ozet_rapor(maddeler, sonuclar)
                    durum.update(label="Analiz tamamlandı", state="complete", expanded=False)
                st.session_state.analiz = (maddeler, sonuclar, ozet)
            except Exception as hata:
                st.error(f"Analiz yapılamadı: {hata}")

    if "analiz" in st.session_state:
        maddeler, sonuclar, ozet = st.session_state.analiz
        sorunlu = [m for m in maddeler if m["no"] in sonuclar and sonuclar[m["no"]].karar == "gecersiz"]
        a, b, c = st.columns(3)
        a.metric("Toplam madde", len(maddeler))
        b.metric("Sorunlu madde", len(sorunlu))
        c.metric("Risk oranı", f"%{round(100 * len(sorunlu) / max(len(maddeler), 1))}")
        st.progress(len(sorunlu) / max(len(maddeler), 1))
        st.markdown(ozet)
        st.subheader("Madde madde inceleme")
        rapor = ["# KiraKalkan Analiz Raporu", "", ozet, ""]
        for m in maddeler:
            s = sonuclar.get(m["no"])
            if not s:
                st.info(f"Madde {m['no']} değerlendirilemedi: {m['metin']}")
                continue
            kotu = s.karar == "gecersiz"
            with st.container(border=True):
                (st.error if kotu else st.success)(
                    f"**Madde {m['no']} · {'Geçersiz olabilir' if kotu else 'Uygun'} · TBK {s.tbk_madde}**")
                st.write(m["metin"])
                st.caption(s.gerekce)
                if s.tbk_madde in kanun():
                    with st.expander(f"TBK {s.tbk_madde} metnini göster"):
                        st.write(kanun()[s.tbk_madde])
            rapor += [f"## Madde {m['no']}: {'GEÇERSİZ OLABİLİR' if kotu else 'Uygun'} (TBK {s.tbk_madde})",
                      m["metin"], "", s.gerekce, ""]
        st.download_button("Raporu indir", "\n".join(rapor), "kirakalkan_rapor.md")

# ---------------------------------------------------------------- 2. Hesaplayıcı
with hesap_tab:
    st.subheader("Kira artışı ve depozito sınırı")
    st.caption("TÜFE on iki aylık ortalamasını TÜİK'in güncel açıklamasından gir.")
    a, b, c = st.columns(3)
    kira = a.number_input("Mevcut aylık kira (TL)", 0.0, value=18000.0, step=500.0)
    oran = b.number_input("TÜFE 12 aylık ortalaması (%)", 0.0, value=35.0, step=0.1)
    talep = c.number_input("İstenen yeni kira (TL)", 0.0, value=0.0, step=500.0)
    h = yasal_kira_artisi(kira, oran, talep)
    x, y = st.columns(2)
    x.metric("En yüksek yeni kira", f"{h['azami_yeni_kira']:,.2f} TL")
    y.metric("En yüksek depozito", f"{guvence_siniri(kira)['azami_guvence']:,.2f} TL")
    if talep:
        if h["talep_sinir_icinde"]:
            st.success("İstenen tutar sınırın içinde.")
        else:
            st.error(f"İstenen tutar sınırı {h['asan_tutar']:,.2f} TL aşıyor.")

    st.divider()
    st.subheader("Kendi cümlenle sor (Tool Calling)")
    soru = st.text_input("Örnek: Kiram 17350 TL, TÜFE ortalaması 34,87. Ev sahibim 25000 istiyor, olur mu?")
    if st.button("Hesapla") and soru:
        try:
            with st.spinner("Model uygun aracı seçiyor..."):
                cevap, cagrilar = aracli_cevap(
                    soru, system="Kira hesaplarını kendin yapma, araçları kullan. Oran verilmediyse "
                                 "uydurma, kullanıcıdan iste. Kısa ve sade Türkçe cevap ver.")
            st.write(cevap)
            with st.expander(f"Çağrılan araçlar ({len(cagrilar)})"):
                st.json(cagrilar)
        except Exception as hata:
            st.error(str(hata))

# ---------------------------------------------------------------- 3. Sohbet
with sohbet_tab:
    st.caption("Cevaplar TBK maddelerine dayanır (RAG). Hesap gerekirse araç çağrılır.")
    gecmis = st.session_state.setdefault("sohbet", [])
    for rol, ileti in gecmis:
        st.chat_message(rol).write(ileti)
    with st.form("soru_formu", clear_on_submit=True):
        yeni = st.text_input("Sorun", placeholder="Ev sahibim sözleşme bitti diye beni çıkarabilir mi?")
        gonder = st.form_submit_button("Gönder")
    if gonder and yeni:
        try:
            with st.spinner("Kanun maddeleri aranıyor..."):
                baglam = ilgili_maddeler([yeni], k=5)
                onceki = "\n".join(f"{r}: {i}" for r, i in gecmis[-6:])
                cevap, _ = aracli_cevap(
                    f"<kanun>\n{baglam}\n</kanun>\n\n<gecmis>\n{onceki}\n</gecmis>\n\nSoru: {yeni}",
                    system="Sen KiraKalkan'ın kira hukuku asistanısın. Yalnızca verilen kanun metnine "
                           "dayanarak sade Türkçe cevap ver ve madde numarasını belirt. Metinde cevap "
                           "yoksa bunu söyle, uydurma. Kira dışı sorularda nazikçe konuya dön. "
                           "Hesaplar için araçları kullan.")
            gecmis += [("user", yeni), ("assistant", cevap)]
            st.rerun()
        except Exception as hata:
            st.error(str(hata))

# ---------------------------------------------------------------- 4. Taslak
with taslak_tab:
    if "analiz" not in st.session_state:
        st.info("Önce 'Sözleşme Analizi' sekmesinde bir sözleşme analiz et.")
    else:
        maddeler, sonuclar, _ = st.session_state.analiz
        sorunlu = {f"Madde {m['no']}: {m['metin']}": sonuclar[m["no"]] for m in maddeler
                   if m["no"] in sonuclar and sonuclar[m["no"]].karar == "gecersiz"}
        secilen = st.multiselect("Mesaja eklenecek maddeler", list(sorunlu), default=list(sorunlu))
        ton = st.radio("Üslup", ["Nazik", "Resmi", "Kararlı"], horizontal=True)
        if st.button("Taslak oluştur") and secilen:
            liste = "\n".join(f"- {k} (TBK {sorunlu[k].tbk_madde}: {sorunlu[k].gerekce})" for k in secilen)
            try:
                st.session_state.taslak = generate(
                    liste, temperature=0.4,
                    system=f"Kiracının ev sahibine göndereceği {ton.lower()} üslupta, en fazla 180 kelimelik "
                           "bir mesaj yaz. Verilen maddelerin düzeltilmesini iste, madde numaralarını an. "
                           "Tehdit etme, listede olmayan iddia ekleme. İsim yerine [Ad Soyad] yaz. "
                           + VERI_UYARISI)
            except Exception as hata:
                st.error(str(hata))
        if "taslak" in st.session_state:
            st.text_area("Taslak (göndermeden önce oku ve düzenle)", st.session_state.taslak, height=280)

# ---------------------------------------------------------------- 5. Laboratuvar
with lab_tab:
    st.caption("Aynı maddeyi farklı prompt sürümleriyle çalıştırıp yan yana karşılaştır.")
    madde = st.text_input("Sözleşme maddesi", "Kiracı 60.000 TL depozito verir. Aylık kira 18.000 TL'dir.")
    surumler = list(SURUMLER) + ["v5"]
    secim = st.multiselect("Sürümler", surumler, default=["v0", "v2", "v4"],
                           format_func=lambda v: f"{v} - {ACIKLAMA[v]}")
    if st.button("Karşılaştır") and secim and madde:
        sutunlar = st.columns(len(secim))
        for sutun, v in zip(sutunlar, secim):
            with sutun:
                st.markdown(f"**{v}**  \n{ACIKLAMA[v]}")
                try:
                    with st.spinner("Çalışıyor..."):
                        girdi = [{"no": 1, "metin": madde}]
                        ham, tahmin = tahmin_al(v, girdi)
                        karar, tbk = tahmin.get(1, (None, None))
                    st.metric("Karar", karar or "okunamadı", f"TBK {tbk}", delta_color="off")
                    with st.expander("Ham cevap"):
                        st.write(ham)
                    if v != "v5":
                        system, prompt, *_ = SURUMLER[v](girdi)
                        with st.expander("Gönderilen prompt"):
                            st.code(f"[SİSTEM]\n{system}\n\n[KULLANICI]\n{prompt}", language=None,
                                    wrap_lines=True)
                except Exception as hata:
                    st.error(str(hata))

# ---------------------------------------------------------------- 6. Sonuçlar
with test_tab:
    kayitlar = {}
    for yol in sorted(Path("results").glob("v*.json")):
        kayitlar[yol.stem] = json.loads(yol.read_text(encoding="utf-8"))
    if not kayitlar:
        st.info("Henüz sonuç yok. Önce evaluate.py çalıştır.")
    else:
        satirlar = []
        for ad, veri in kayitlar.items():
            s = veri["satirlar"]
            satirlar.append({
                "Sürüm": ad.split("_")[0],
                "Set": "Görülmemiş" if ad.endswith("holdout") else "Ana",
                "Teknik": ACIKLAMA.get(ad.split("_")[0], ""),
                "Karar doğruluğu (%)": round(100 * sum(r["karar_dogru"] for r in s) / len(s), 1),
                "Kanun maddesi (%)": round(100 * sum(r["tbk_dogru"] for r in s) / len(s), 1),
                "Madde sayısı": len(s),
            })
        tablo = pd.DataFrame(satirlar).sort_values(["Set", "Sürüm"])
        st.dataframe(tablo, hide_index=True)
        for ad_set in ["Ana", "Görülmemiş"]:
            parca = tablo[tablo["Set"] == ad_set]
            if len(parca):
                st.subheader(f"{ad_set} test seti")
                st.bar_chart(parca.set_index("Sürüm")[["Karar doğruluğu (%)", "Kanun maddesi (%)"]],
                             stack=False)
        secilen = st.selectbox("Hataları incele", list(kayitlar))
        hatalar = [r for r in kayitlar[secilen]["satirlar"] if not (r["karar_dogru"] and r["tbk_dogru"])]
        st.dataframe(pd.DataFrame(hatalar), hide_index=True)
    arac = Path("results/tool_test.json")
    if arac.exists():
        veri = json.loads(arac.read_text(encoding="utf-8"))
        st.subheader("Tool Calling karşılaştırması")
        a, b = st.columns(2)
        a.metric("Araçsız doğru hesap", veri["ozet"]["aracsiz"])
        b.metric("Araçlı doğru hesap", veri["ozet"]["aracli"])
        st.dataframe(pd.DataFrame(veri["satirlar"]), hide_index=True)
