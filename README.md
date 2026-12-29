# 🛡️ KiraKalkan

Yapay zeka destekli konut kira sözleşmesi analiz asistanı. Prompt Engineering dersi dönem sonu projesi.

**Hazırlayan:** Ahmet Sadık Altıner · 1306210044

## Problem
Kiracılar ve ev sahipleri, sözleşmedeki hangi hükmün 6098 sayılı Türk Borçlar Kanunu'na aykırı olabileceğini ve yasal kira artış sınırını çoğu zaman bilmiyor. KiraKalkan sözleşmeyi madde madde inceler, dayanak kanun maddesini gösterir ve sade Türkçeyle özetler.

> Bu uygulama hukuki danışmanlık değildir.

## Özellikler
| Sekme | İşlev |
|---|---|
| Sözleşme Analizi | PDF veya metin yükleme, risk oranı, madde kartları, kanun metni, rapor indirme |
| Kira Hesaplayıcı | Artış ve depozito sınırı; doğal dille soru (Tool Calling) |
| Soru-Cevap | Kanun maddelerine dayalı sohbet (RAG) |
| Mesaj Taslağı | Sorunlu maddeler için ev sahibine mesaj |
| Prompt Laboratuvarı | v0-v5 sürümlerini yan yana karşılaştırma |
| Test Sonuçları | Sürüm tabloları, grafikler, hata inceleme |

## Kullanılan teknikler
Zero-shot, Role Prompting, Structured Output, Few-shot, RAG, Prompt Chaining, Tool Calling.

## Model
`gemini-3.1-flash-lite` (analiz), `gemini-embedding-001` (RAG). Prompt etkisi görülebilsin diye küçük bir model seçildi; temperature 0.

## Kurulum (Windows)
```powershell
git clone https://github.com/Asaltiner/kirakalkan.git
cd kirakalkan
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env    # dosyanın içine kendi GEMINI_API_KEY anahtarını yaz
.venv\Scripts\python -m streamlit run app.py
```

## Testleri tekrarlama
```powershell
.venv\Scripts\python evaluate.py v4            # ana test seti (80 madde)
.venv\Scripts\python evaluate.py v4 holdout    # ayrı set (20 madde)
.venv\Scripts\python tool_test.py              # araçlı / araçsız hesap
```
`tool_test.py` kaydettiği hesapları atlar; baştan çalıştırmak için `results/tool_ara.jsonl` dosyasını silin. Ücretsiz API katmanında istek limitleri nedeniyle beklemeler olabilir.

## Sonuç özeti
| Sürüm | Teknik | Karar (80) | Kanun maddesi (80) | Ayrı set karar (20) | Ayrı set madde (20) |
|---|---|---|---|---|---|
| v0 | Zero-shot | 73 | 67 | 17 | 14 |
| v1 | Rol + kurallar | 69 | 67 | 18 | 14 |
| v2 | Structured Output | 77 | 69 | 20 | 13 |
| v3 | Few-shot | 80 | 70 | 20 | 13 |
| **v4** | **RAG** | **79** | **78** | **20** | **19** |
| v5 | Zincir (denetim) | 79 | 78 | 20 | 19 |

Ayrıntılar: [KiraKalkan_Rapor.pdf](KiraKalkan_Rapor.pdf) · Promptlar: [PROMPTLAR.md](PROMPTLAR.md)

## Proje yapısı
```
app.py             web arayüzü
evaluate.py        prompt sürümlerini puanlar
tool_test.py       Tool Calling karşılaştırması
kanun_hazirla.py   TBK PDF'inden kira maddelerini çıkarır
src/llm.py         model çağrıları
src/prompts.py     v0-v4 promptları
src/zincir.py      Prompt Chaining
src/rag.py         RAG
src/araclar.py     araçlar (Tool Calling)
data/              test setleri ve kanun metni
results/           test çıktıları
```
