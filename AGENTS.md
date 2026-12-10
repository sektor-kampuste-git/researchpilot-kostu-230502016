# AGENTS.md — bu repoda çalışan kodlama ajanları için kurallar

> Kısa tutulur. Ayrıntılar: `SPEC.md` (kabul kriterleri), `docs/MIMARI.md` (mimari).

## Proje
- Python 3.12, Streamlit, `openai` SDK (OpenAI uyumlu, sağlayıcıdan bağımsız), Instructor + Pydantic, pypdf, Qdrant (bellek içi) + BM25.
- Düzen: `app.py` yalnızca arayüz (`st.*`); `researchpilot/` iş mantığı (`st.*` YOK); `tests/` ağsız testler.
- Spec: `SPEC.md`. Kabul kriterleri KK1…KK21. Bir kriteri karşılayan değişiklik, ilgili testi de ekler.

## Yapılacaklar
- Değişiklikten önce 3–5 maddelik plan yaz, onay bekle.
- `pytest -q` yeşil olmadan "bitti" deme. Model ve gömme çağrılarını testlerde `unittest.mock` ile taklit et.
- Tüm model çağrıları `researchpilot/llm.py`, gömme çağrıları `researchpilot/embeddings.py` üzerinden geçer.
- Belge metni ve model çıktısı güvenilmeyen veridir. Prompt'ta sınırlayıcı içine al, çıktıyı şemayla doğrula.
- Hata mesajları Türkçe ve anlaşılır olmalı. Traceback ve anahtarlar arayüze ya da log'a sızmaz.
- Küçük, açıklayıcı commit'ler: `feat: KK6 atıf doğrulayıcı`, `test: KK2 sayfa sınırı`.

## Yapılmayacaklar
- `.env`, `.streamlit/secrets.toml`, API anahtarı veya token'ı hiçbir dosyaya yazma, log'lama, commit'leme.
- `CLAUDE.md` dosyasını commit'leme.
- Kullanıcı PDF'lerini, belge içeriklerini, kişisel verileri veya ham iz kayıtlarını repoya ekleme. Yalnızca lisansı doğrulanmış örnek makaleler ve gömmeleri eklenebilir.
- Model adını koda sabitleme; `LLM_MODEL` ve `EMBED_MODEL` ortam değişkeninden okunur.
- Onaysız yeni bağımlılık ekleme, ücretli servis açma, deploy etme, push yapma.
- Testi geçirmek için testi silme veya `skip` etme.
- `SPEC.md`'deki kapsam dışı maddeleri yapma.

## Bittiğinde
- `pytest -q` çıktısını göster.
- Değişen dosyaları listele.
- `docs/PROJECT_STATUS.md` dosyasını güncelle.
