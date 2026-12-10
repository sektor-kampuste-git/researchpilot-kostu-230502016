# ResearchPilot — Proje Durumu

> Her önemli kilometre taşından sonra güncellenir. Son güncelleme: **2026-12-11**

## Mevcut faz
**Faz 2a — Proje iskeleti.** İskelet, bağımlılıklar ve ağsız testler hazır. Canlı sağlayıcı testi, API anahtarlarının `.env`'e girilmesini bekliyor.

## Tamamlananlar
| Tarih | İş |
|---|---|
| 2026-12-10 | Faz 0 analizi → [`ANALIZ.md`](ANALIZ.md); K1–K8 kararları |
| 2026-12-11 | Python 3.12.10 (kullanıcı kapsamı, PATH'e eklenmedi) ve proje `.venv`'i; `CLAUDE.md` yerel olarak git dışı (`.git/info/exclude`) |
| 2026-12-11 | Faz 1 mimarisi → [`MIMARI.md`](MIMARI.md); O1–O7 onaylandı |
| 2026-12-11 | `SPEC.md` (21 kabul kriteri, 5 önceden belirlenmiş girdi) ve `AGENTS.md` |
| 2026-12-11 | Bağımlılıklar sabitlendi ve kuruldu (`pip check` temiz): streamlit 1.67.0, openai 3.60.0, instructor 1.18.0, pydantic 2.14.4, python-dotenv 1.2.4, pypdf 7.2.0, qdrant-client 1.20.0, rank-bm25 0.2.2, numpy 2.5.5, pytest 9.2.0. Kural: PyPI'da en az iki hafta önce yayımlanmış en güncel kararlı sürüm |
| 2026-12-11 | İskelet: `researchpilot/config.py` (tipli ayarlar, anahtar repr'de gizli), `researchpilot/llm.py` (OpenAI uyumlu istemci, Türkçe hata mesajları, geçici hatada ikincil sağlayıcıya geçiş), `app.py` (sağlayıcı seçimi + bağlantı testi), `scripts/saglayici_kontrol.py`, `.env.example`, `.github/workflows/ci.yml`, `LICENSE` (MIT), `.gitignore` ekleri |
| 2026-12-11 | F makalesinin lisansı doğrulanamadı → derleme alınmadı; Türkçe CC BY yedek adaylar `MIMARI.md` §14'te |

## Test durumu
`pytest -q` → **12 passed** (2026-12-11, yerel, ağsız): config 5, llm 6, arayüz duman testi 1. CI iş akışı yazıldı, henüz GitHub'da çalışmadı (push yok).

## Bekleyen onaylar ve kararlar
- F yerine Türkçe makale seçimi (F1/F2/F3) ve farklı alandan 6. makale (X1) eklenip eklenmeyeceği
- İlk commit'ler (SPEC + AGENTS ile başlayan geçmiş). Push için ayrıca onay gerekiyor

## Öğrenciden beklenen elle işlemler
1. Gemini ve Groq API anahtarlarını oluşturup yerel `.env` dosyasına yazmak
2. `scripts/saglayici_kontrol.py` çıktısını paylaşmak (anahtar içermez)
3. Gemini kotalarını AI Studio'daki kota ekranından kontrol etmek
4. Streamlit Community Cloud'da org reposuna erişimi kontrol etmek (O6)
5. Kesin teslim ve sunum tarihlerini doğrulamak (K2)

## Bilinen sorunlar ve riskler
- Ücretsiz kota limitleri henüz kendi hesabımızdan doğrulanmadı. Groq'un 100 istek/güne düşeceği bildiriliyor
- Private org reposundan Streamlit Cloud deploy'u için org izni gerekebilir
- `.env.example`'daki model adları (`gemini-3.5-flash-lite`, `openai/gpt-oss-120b`) ders materyali ve üçüncü taraf kaynaklardan; hesapta doğrulanacak

## Sonraki önerilen adım
Anahtarlar `.env`'e girildikten sonra `scripts/saglayici_kontrol.py` ile iki sağlayıcı ve gömme modeli doğrulanır. Ardından Faz 2b (PDF alma, parçalama, gömme, hibrit getirme, atıflı soru-cevap).
