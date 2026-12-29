"""Tüm prompt sürümleri burada durur. Her sürüm bir öncekine tek bir şey ekler."""

from typing import Literal

from pydantic import BaseModel, Field
from src.rag import ilgili_maddeler

def madde_listesi(maddeler):
    return "\n".join(f"{m['no']}) {m['metin']}" for m in maddeler)


def v0(maddeler):
    """Zero-shot: rol, örnek ve kanun metni yok. (system, prompt) döndürür."""
    prompt = (
        "Aşağıdaki kira sözleşmesi maddeleri geçerli mi geçersiz mi? "
        "Her madde için tek satır yaz: numara) geçerli veya geçersiz - TBK madde numarası\n\n"
        + madde_listesi(maddeler)
    )
    return None, prompt


SISTEM_V1 = """Sen Türkiye'de konut kira hukuku (6098 sayılı TBK, m.299-356) konusunda uzman bir sözleşme inceleme asistanısın.

Karar kuralları:
1. Madde kanuna uygunsa veya kiracıya kanundakinden daha lehe bir durum sağlıyorsa "geçerli" de.
2. Kanundaki bir sınırı aşıyor ya da kiracının kanuni bir hakkını kaldırıyor veya daraltıyorsa "geçersiz" de.
3. Bir hükmü yalnızca kiracıya yükümlülük getirdiği veya sert göründüğü için geçersiz sayma."""


def v1(maddeler):
    """v0 + rol ve karar kuralları (sistem promptu). Kullanıcı promptu aynı."""
    _, prompt = v0(maddeler)
    return SISTEM_V1, prompt


class MaddeSonucu(BaseModel):
    no: int
    gerekce: str = Field(description="Kısa gerekçe. Sayı veya tarih varsa önce yasal sınırı hesapla ve karşılaştır.")
    tbk_madde: int
    karar: Literal["gecerli", "gecersiz"]


class Analiz(BaseModel):
    maddeler: list[MaddeSonucu]


def v2(maddeler):
    """v1 + Structured Output. Gerekçe alanı karardan önce gelir: model önce düşünür, sonra karar verir."""
    prompt = (
        "Aşağıdaki kira sözleşmesi maddelerinin her biri geçerli mi geçersiz mi? "
        "İlgili TBK madde numarasını da belirt.\n\n" + madde_listesi(maddeler)
    )
    return SISTEM_V1, prompt, Analiz


ORNEKLER = """
Çözülmüş örnekler:

Madde: Aylık kira 12.000 TL'dir. Güvence olarak vadeli tasarruf hesabına 36.000 TL yatırılır.
Gerekçe: Sınır 3 x 12.000 = 36.000 TL. Tutar sınırı aşmıyor. TBK 342. Karar: gecerli

Madde: Kiraya veren, süre bitiminden on beş gün önce bildirimde bulunarak sözleşmeyi sona erdirebilir.
Gerekçe: Süre bitiminden on beş gün önce bildirim hakkı yalnızca kiracınındır; kiraya veren süre bitimine dayanamaz. TBK 347. Karar: gecersiz

Madde: TÜFE on iki aylık ortalaması yüzde 40 iken kira yüzde 25 artırılır.
Gerekçe: 25, üst sınır olan 40'ın altında; kiracı lehine. TBK 344. Karar: gecerli

Madde: Kiracı ilk yıl içinde taşınırsa bir yıllık kiranın tamamını ceza olarak öder.
Gerekçe: Erken ayrılan kiracı yalnızca makul yeniden kiralama süresinden sorumludur; ayrıca ceza koşulu getirilemez. TBK 325. Karar: gecersiz

Madde: Konutu satın alan kişi, ihtiyaç halinde sözleşme süresinin bitiminden başlayarak bir ay içinde dava açabilir.
Gerekçe: Kanun yeni malike bu seçeneği açıkça tanır. TBK 351. Karar: gecerli
"""


def v3(maddeler):
    """v2 + Few-shot: sistem promptuna çözülmüş örnekler eklenir."""
    _, prompt, sema = v2(maddeler)
    return SISTEM_V1 + "\n" + ORNEKLER, prompt, sema


def v4(maddeler):
    """v3 + RAG: ilgili TBK maddeleri aranıp prompta eklenir."""
    system, prompt, sema = v3(maddeler)
    kanun = ilgili_maddeler([m["metin"] for m in maddeler])
    prompt = (
        "Kararını aşağıdaki kanun maddelerine dayandır. tbk_madde alanına, "
        "kararının dayanağı olan maddenin numarasını bu metinlerden seç.\n\n"
        f"<kanun>\n{kanun}\n</kanun>\n\n{prompt}"
    )
    return system, prompt, sema


SURUMLER = {"v0": v0, "v1": v1, "v2": v2, "v3": v3, "v4": v4}