# Kullanılan Promptlar

Kaynak: `src/prompts.py`, `src/zincir.py`, `app.py`. Aşağıda modele giden metinler yer alır.

## v0: Zero-shot

**Kullanıcı**
```text
Aşağıdaki kira sözleşmesi maddeleri geçerli mi geçersiz mi? Her madde için tek satır yaz: numara) geçerli veya geçersiz - TBK madde numarası

1) <sözleşme maddesi>
```

## v1: Role Prompting

**Sistem**
```text
Sen Türkiye'de konut kira hukuku (6098 sayılı TBK, m.299-356) konusunda uzman bir sözleşme inceleme asistanısın.

Karar kuralları:
1. Madde kanuna uygunsa veya kiracıya kanundakinden daha lehe bir durum sağlıyorsa "geçerli" de.
2. Kanundaki bir sınırı aşıyor ya da kiracının kanuni bir hakkını kaldırıyor veya daraltıyorsa "geçersiz" de.
3. Bir hükmü yalnızca kiracıya yükümlülük getirdiği veya sert göründüğü için geçersiz sayma.
```

**Kullanıcı**
```text
Aşağıdaki kira sözleşmesi maddeleri geçerli mi geçersiz mi? Her madde için tek satır yaz: numara) geçerli veya geçersiz - TBK madde numarası

1) <sözleşme maddesi>
```

## v2: Structured Output

Sistem promptu v1 ile aynı.
**Kullanıcı**
```text
Aşağıdaki kira sözleşmesi maddelerinin her biri geçerli mi geçersiz mi? İlgili TBK madde numarasını da belirt.

1) <sözleşme maddesi>
```

**Çıktı şeması**
```python
class MaddeSonucu(BaseModel):
    no: int
    gerekce: str = Field(description="Kısa gerekçe. Sayı veya tarih varsa önce yasal sınırı hesapla ve karşılaştır.")
    tbk_madde: int
    karar: Literal["gecerli", "gecersiz"]

class Analiz(BaseModel):
    maddeler: list[MaddeSonucu]
```

## v3: Few-shot

v2 + sistem promptuna eklenen örnekler:

**Örnekler**
```text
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
```

## v4: RAG

v3 + kullanıcı promptunun başına eklenen bölüm:

**Ek**
```text
Kararını aşağıdaki kanun maddelerine dayandır. tbk_madde alanına, kararının dayanağı olan maddenin numarasını bu metinlerden seç.

<kanun>
{ilgili TBK maddeleri}
</kanun>
```

## v5 ve uygulama promptları

Zincir ve uygulama içi promptların tam metni: [src/zincir.py](src/zincir.py) (maddelere ayırma, denetim, özet) ve [app.py](app.py) (hesaplayıcı, sohbet, mesaj taslağı).
