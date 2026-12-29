"""data/tbk.pdf içinden kira maddelerini (299-356) çıkarıp data/tbk_kira.txt dosyasına yazar."""
import re
from pathlib import Path

from pypdf import PdfReader

from src.rag import parcala

metin = "\n".join(sayfa.extract_text() for sayfa in PdfReader("data/tbk.pdf").pages)

bas = re.search(r"MADDE\s*299\b", metin)
if not bas:
    raise SystemExit("PDF içinde 'MADDE 299' bulunamadı.")
son = re.search(r"MADDE\s*357\b", metin[bas.start():])
if not son:
    raise SystemExit("PDF içinde 'MADDE 357' bulunamadı.")

kira = metin[bas.start(): bas.start() + son.start()]
Path("data/tbk_kira.txt").write_text(kira, encoding="utf-8")
print(len(parcala(kira)), "madde yazıldı (beklenen: 58)")