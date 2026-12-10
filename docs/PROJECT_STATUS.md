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

| 2026-12-11 | **Canlı sağlayıcı testi başarılı** (aşağıda). Bulunan hata düzeltildi: boş model cevabı "başarılı" sayılıyordu |

| 2026-12-11 | **Faz 2b başladı.** Yazılan modüller: `ingest.py` (PDF doğrulama ve sayfa metni), `chunking.py` (sayfa içi parçalama), `embeddings.py` (normalleştirme ve önbellek), `retrieval.py` (Qdrant + BM25 + RRF, belge başına top-k), `schemas.py` (V1–V5 doğrulayıcıları). 36 ağsız test geçiyor |
| 2026-12-11 | Karar: `EMBED_DIMENSIONS=768`. Gemini canlı testte destekledi; vektörler normalleştirilmemiş geldi, kodda normalleştiriliyor. TR/EN eş anlamlı cümle kosinüsü 0,897 |
| 2026-12-11 | **Derlem indirildi** (onaylı): 6 PDF, ≈5,0 MB, `data/corpus/` + `manifest.json` (künye, lisans, SHA-256). F1/X1 ilk ve son sayfalarında çelişen lisans notu yok. A'nın ilk sayfasında '©2022 ACL' satırı var; ACL Anthology CC BY 4.0 ile yayımlıyor (§14) |
| 2026-12-11 | Gerçek PDF testi: A 6 s/35 parça, B 16/81, D 4/25, E 6/27, F1 9/40, X1 19/71; hiçbir sayfa boş değil, dil tespiti 6/6 doğru. Bulunan 2 hata düzeltildi: (1) örtüşme+uzun cümle 1046 krk parça üretiyordu → sınır korunuyor; (2) LaTeX PDF'lerinde bozuk Türkçe harfler (Bo˘gaziçi, S¸evval, ﬁ) → düzeltiliyor. 38 test geçiyor |
| 2026-12-11 | **Soru-cevap çalışıyor** (`qa.py`, `corpus.py`, `prompts/qa_v1.md`, `LLMClient.structured()` = Instructor Mode.JSON + yedek sağlayıcı). Derlem gömme önbelleği: 279 parça, 18 API çağrısı, 779 KB (`scripts/derlem_onbellek.py`). 50 ağsız test geçiyor |
| 2026-12-11 | Canlı soru-cevapta bulunan ve düzeltilen hatalar: (1) Gemini gömme cevabında `index=None` → gelen sıra kullanılıyor, 3 parçada yeniden gömmeyle doğrulandı (kosinüs 1,0000); (2) Gemini birleşik `[K1, K3]` işareti kullanıyor → V5 bunu da denetliyor; (3) `QAAnswer` atıfları bağlamsız yeniden doğruluyordu → sonuç tek seferde bağlamla doğrulanıyor; (4) Instructor API hatalarını kendi istisnasına sarıyor → asıl neden açılıp yedek sağlayıcı mantığı korunuyor |

## Canlı sağlayıcı testi (2026-12-11, `scripts/saglayici_kontrol.py`)
| Kontrol | Sonuç |
|---|---|
| Gemini `gemini-3.5-flash-lite` | Hesapta mevcut (70 model içinde); cevap doğru; 443 ms (ilk soğuk çağrı 11 sn); 13 girdi / 6 çıktı token |
| Groq `openai/gpt-oss-120b` | Hesapta mevcut (11 model içinde); cevap doğru; 495 ms; 84 girdi / 68 çıktı token (53'ü akıl yürütme) |
| Groq limitleri (yanıt başlıkları, **ölçülen**) | 1.000 istek limiti, 8.000 token/dk |
| Gemini limitleri | Yanıt başlıklarında yok. AI Studio kota ekranından okunacak |
| Gömme `gemini-embedding-001` | Çalışıyor; vektör boyutu 3072; 435 ms |

**Bulgu ve düzeltme (AI kullanımı bölümü için):**
- İlk çalıştırmada Groq boş cevap döndürdü ama betik "başarılı" dedi.
- Neden: `gpt-oss-120b` akıl yürüten bir model. Betiğin verdiği 20 token'lık bütçenin tamamı gizli akıl yürütmeye harcandı.
- Düzeltme: test bütçesi 300 token yapıldı. `llm.py` artık boş cevabı `LLMError(kind="empty")` olarak raporluyor. Regresyon testi eklendi.
- Sonuç: 13 test geçiyor.

**Model notları:**
- Hesapta başka adaylar da var: `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.7-flash`, `gemini-3.8-flash`, `gemini-flash-lite-latest` (hakem adayı), `gemini-embedding-2` (önizleme değil; sonra değerlendirilebilir).
- Groq'ta `meta-llama/llama-prompt-guard-2-*` modelleri var. Injection tespiti için opsiyonel bir katman olarak sonra değerlendirilebilir.
- Groq'un ücretsiz limitlerinin 14 Aralık'ta düşeceği bildiriliyor; o tarihten sonra yeniden ölçülecek.

## Test durumu
`pytest -q` → **50 passed** (2026-12-11, yerel, ağsız): config 5, llm 7, arayüz 1, ingest/chunking 12, gömme/getirme 8, şemalar 6, soru-cevap 11 (Instructor gerçek istemci + sahte HTTP katmanı). CI iş akışı yazıldı, henüz GitHub'da çalışmadı (push yok).

| 2026-12-11 | Yerel commit'ler: `a203de8` (SPEC + AGENTS), `d4ffb86` (Faz 2a iskeleti). Push yok |
| 2026-12-11 | Derlem kararı: A, B, D, E, F1, X1. F1 ve X1 için yayıncının CC BY 4.0 beyanı makale sayfasında ve dergi politikasında doğrulandı; PDF ilk sayfası indirmede kontrol edilecek (`MIMARI.md` §14) |

## Bekleyen onaylar ve kararlar
- ~~Derlem PDF'lerinin indirilmesi~~ → onaylandı ve yapıldı (2026-12-11)
- Push için ayrıca onay gerekiyor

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

## Faz 2b başlangıç koşulu
Öğrenci API anahtarlarını oluşturup `scripts/saglayici_kontrol.py` ile iki sağlayıcının ve gömme modelinin bağlantı testlerini tamamlayacak.

## Sonraki önerilen adım
Anahtarlar `.env`'e girildikten sonra `scripts/saglayici_kontrol.py` ile iki sağlayıcı ve gömme modeli doğrulanır. Ardından Faz 2b (PDF alma, parçalama, gömme, hibrit getirme, atıflı soru-cevap).

## Bilinen sınırlamalar (Faz 2b)
- Yüklenen PDF'lerde başlık tahmini zayıf: dergi üst bilgisini başlık sanabiliyor. Örnek derlemde başlık `manifest.json`'dan gelir; yüklemelerde kullanıcı düzeltebilmeli (arayüz adımında).
- Tamamı büyük harfli kelimelerde LaTeX çengel düzeltmesi fazla bir boşluk bırakabilir ('Ç ALIŞMA').
- Makalelerde yazar e-postaları var (yayımlanmış künye bilgisi). KVKK belgesinde not edilecek.

## Canlı soru-cevap denemesi (2026-12-11, örnek derlem, 768 boyutlu gömme)
Ölçülen değerler tek çalıştırmadır; eval değildir. Sistematik ölçüm Faz 4'te yapılacak.

| Soru | Makale | Sağlayıcı | Süre | Token (girdi/çıktı) | Kanıt | Elle kontrol |
|---|---|---|---|---|---|---|
| Hangi transformer modelleri, en iyisi? | E | Gemini | 6,7 sn | 2075/273 | destekli | ConvBERTurk mC4 %82,89, s.5: doğru |
| Aynı soru | E | Groq | 2,1 sn | 2161/863 | destekli | Doğru. İlk cümlede [K#] işareti eksik (V5 yakalamaz; eval'de izlenecek) |
| Hangi veri setleri? | A+F1 | Gemini | 2,9 sn | 3091/353 | destekli | F1 s.4 (76.478 İngilizce cümle) ve A s.2/s.5: doğru. Makale adlarıyla |
| BERTurk F1 skoru? (alan dışı) | X1 | Gemini | 0,5 sn | 2627/51 | yetersiz | Beklenen davranış |
| Aynı soru | X1 | Groq | 1,2 sn | 2528/311 | yetersiz | Beklenen davranış |

- Groq (`gpt-oss-120b`) çıktı token'larının bir kısmı gizli akıl yürütme; maliyet hesabında dikkate alınacak.
- Bilinen sınırlama: V5 her cümlede [K#] olmasını zorlamaz; yalnızca kullanılan işaretlerin alıntıyla desteklenmesini zorlar.
