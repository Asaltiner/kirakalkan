"""Tüm prompt sürümleri burada durur. Her sürüm bir öncekine tek bir şey ekler."""

from typing import Literal

from pydantic import BaseModel, Field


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


SURUMLER = {"v0": v0, "v1": v1, "v2": v2}