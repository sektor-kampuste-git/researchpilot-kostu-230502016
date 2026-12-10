# ResearchPilot — Proje Durumu

> Her önemli kilometre taşından sonra güncellenir. Son güncelleme: **2026-12-11** (Faz 2b kapanışı)

> **Belge güncelleme kuralı** (öğrenci isteği, 2026-12-11): her önemli faz sonunda `README.md` (ilerleme ve özellik tabloları), `CHANGELOG.md` (tarihli değişiklikler) ve bu dosya birlikte güncellenir. Ayrıntı bu dosyada, özet README'de, tarihli değişiklik listesi CHANGELOG'da tutulur; aynı içerik kopyalanmaz.

## Mevcut faz
**Faz 2b — RAG çekirdeği, kaynaklı soru-cevap ve arayüz: tamamlandı, push edildi, CI yeşil** (2026-12-11). Sıradaki: **Faz 3 — tek makale analizi ve çok makaleli karşılaştırma** (onay bekliyor; kodlamaya başlanmadı).


## Yeni oturum için devam özeti (2026-12-11 itibarıyla)
**Git:** `main` = `origin/main` = `86b10cc`; çalışma ağacı bu belge dışında temiz. Yerelde kalan, commit'lenmeyecek dosyalar: `.env` (git-ignore), `CLAUDE.md` ve `.claude/` (`.git/info/exclude`). `.claude/launch.json`'da "researchpilot" önizleme ayarı var (localhost:8501).

**Ortam:** Python 3.12.10 `.venv` (sistem Python 3.14'e dokunulmadı). Testler: `.venv/Scripts/python.exe -X utf8 -m pytest -q`. Uygulama: `.venv/Scripts/streamlit.exe run app.py`.

**Onaylı teknik kararlar (ayrıntı `MIMARI.md` §15, `SPEC.md`):**
- Üretim: Gemini `gemini-3.5-flash-lite` (birincil), Groq `openai/gpt-oss-120b` (yedek; gizli akıl yürütme token'ı harcar), ikisi de OpenAI uyumlu uç noktadan, öğrencinin kendi anahtarlarıyla. OpenRouter/hoca anahtarı kullanılmıyor. `LLM_MAX_TOKENS=3000`.
- Gömme: `gemini-embedding-001`, `EMBED_DIMENSIONS=768`, kodda normalize; derlem gömmeleri `data/corpus/gomme_onbellek.npz` (279 parça) önbellekte.
- Getirme: Qdrant (bellek içi) + BM25 + RRF (k=60); makale başına uyarlanabilir k = max(2, min(8, 12 // makale_sayısı)). Gömme çökerse BM25'e düşer ve uyarır.
- Parçalama: ≈900 karakter, 150 örtüşme, sayfa sınırını aşmaz.
- Yapılandırılmış çıktı: Instructor `Mode.JSON` + Pydantic; model yalnız kaynak kimliği + alıntı yazar, makale/sayfa sistemce çözülür. Doğrulayıcılar V1–V5 (kaynak getirilmiş mi, sayfa aralıkta mı, makale seçili mi, alıntı birebir mi, kanıt durumu atıflarla tutarlı mı), 1 düzeltme denemesi.
- Güvenlik: belge metni `<kaynak>` bloklarında veri olarak; sınırlayıcı etiketler etkisizleştirilir; harici API öncesi açık onay; yüklemeler yalnız oturum belleğinde; 20 MB / 60 sayfa / 6 makale / oturum başına 40 istek.
- Derlem: lisansı doğrulanmış 6 makale (A, B, D, E, F1, X1), `manifest.json` SHA-256 ile denetlenir. Kullanıcı PDF'leri ve iz kayıtları repoya girmez.
- Başlık: ilk sayfa yazı düzeni → PDF bilgi alanı → dosya adı; `title_source` saklanır, yüklemelerde kullanıcı düzenler.

**Çözülmüş hatalar:** "Yapay zekâ kaynaklı hatalar ve insan denetimi" bölümünde (İ1–İ3 insan denetimiyle, A1–A12 otomatik/canlı testle).

**Doğrulanmamışlar:** "Henüz doğrulanmamış kontroller" bölümünde.

**Kalan görevler:** Faz 3 (analiz, karşılaştırma, iz kaydı + maliyet, arayüz sekmeleri) → Faz 4 (eval ≥30 vaka, red-team ≥8, hakem kalibrasyonu, getirme ayarı ölçümü, iki sağlayıcı karşılaştırması) → Faz 5 (deploy onayı, README/TESLIM/model kartı/kullanım senaryosu/savunma belgeleri, KVKK + AB YZ Yasası notu, video ve sunum). Öğrenciden beklenen elle işlemler yukarıdaki listede.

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
| 2026-12-11 | Yerel commit'ler: `a203de8` (SPEC + AGENTS), `d4ffb86` (Faz 2a iskeleti). Push yok |
| 2026-12-11 | Derlem kararı: A, B, D, E, F1, X1. F1 ve X1 için yayıncının CC BY 4.0 beyanı makale sayfasında ve dergi politikasında doğrulandı; PDF ilk sayfası indirmede kontrol edilecek (`MIMARI.md` §14) |
| 2026-12-11 | **Canlı sağlayıcı testi başarılı** (aşağıda). Bulunan hata düzeltildi: boş model cevabı "başarılı" sayılıyordu |
| 2026-12-11 | **Faz 2b başladı.** Yazılan modüller: `ingest.py` (PDF doğrulama ve sayfa metni), `chunking.py` (sayfa içi parçalama), `embeddings.py` (normalleştirme ve önbellek), `retrieval.py` (Qdrant + BM25 + RRF, belge başına top-k), `schemas.py` (V1–V5 doğrulayıcıları). 36 ağsız test geçiyor |
| 2026-12-11 | Karar: `EMBED_DIMENSIONS=768`. Gemini canlı testte destekledi; vektörler normalleştirilmemiş geldi, kodda normalleştiriliyor. TR/EN eş anlamlı cümle kosinüsü 0,897 |
| 2026-12-11 | **Derlem indirildi** (onaylı): 6 PDF, ≈5,0 MB, `data/corpus/` + `manifest.json` (künye, lisans, SHA-256). F1/X1 ilk ve son sayfalarında çelişen lisans notu yok. A'nın ilk sayfasında '©2022 ACL' satırı var; ACL Anthology CC BY 4.0 ile yayımlıyor (§14) |
| 2026-12-11 | Gerçek PDF testi: A 6 s/35 parça, B 16/81, D 4/25, E 6/27, F1 9/40, X1 19/71; hiçbir sayfa boş değil, dil tespiti 6/6 doğru. Bulunan 2 hata düzeltildi: (1) örtüşme+uzun cümle 1046 krk parça üretiyordu → sınır korunuyor; (2) LaTeX PDF'lerinde bozuk Türkçe harfler (Bo˘gaziçi, S¸evval, ﬁ) → düzeltiliyor. 38 test geçiyor |
| 2026-12-11 | Yerel commit `4fb3a2c` (RAG çekirdeği + derlem). Push yok |
| 2026-12-11 | **Soru-cevap çalışıyor** (`qa.py`, `corpus.py`, `prompts/qa_v1.md`, `LLMClient.structured()` = Instructor Mode.JSON + yedek sağlayıcı). Derlem gömme önbelleği: 279 parça, 18 API çağrısı, 779 KB (`scripts/derlem_onbellek.py`). 50 ağsız test geçiyor |
| 2026-12-11 | Canlı soru-cevapta bulunan ve düzeltilen hatalar: (1) Gemini gömme cevabında `index=None` → gelen sıra kullanılıyor, 3 parçada yeniden gömmeyle doğrulandı (kosinüs 1,0000); (2) Gemini birleşik `[K1, K3]` işareti kullanıyor → V5 bunu da denetliyor; (3) `QAAnswer` atıfları bağlamsız yeniden doğruluyordu → sonuç tek seferde bağlamla doğrulanıyor; (4) Instructor API hatalarını kendi istisnasına sarıyor → asıl neden açılıp yedek sağlayıcı mantığı korunuyor |
| 2026-12-11 | Yerel commit `8d2e9a1` (kaynaklı soru-cevap). Push yok |
| 2026-12-11 | **Arayüz bağlandı** (`app.py`): Makaleler sekmesi (tablo: kaynak/dil/sayfa/parça/başlık; KK3), onay kutusu olmadan kapalı PDF yükleme (KK4), yüklemeler yalnızca oturum belleğinde (KK17), Soru-Cevap sekmesi (kanıt rozeti, kaynak başına atıf ve sayfa, ayrı model yorumu (KK8), token/süre/sağlayıcı, taslak uyarısı), oturum istek sınırı. `.streamlit/config.toml`: yükleme sınırı 20 MB. 58 ağsız test geçiyor |
| 2026-12-11 | Tarayıcı denemesinde bulunan ve düzeltilen sorunlar: (1) yüklenen makale tabloya bir etkileşim gecikmeyle geliyordu → yükleme sonrası yeniden çizim; (2) istek sayacı bir adım geriden geliyordu; (3) aynı kaynağın iki alıntısı iki satırdı; (4) tabloda uzun başlık diğer sütunları gizliyordu; (5) **getirme**: tek makalede k=4, G1 cevabını içeren parçayı (5. sıra) dışarıda bıraktı → makale başına k uyarlanabilir (1→8, 2→6, 3→4, 6→2; toplam ≤12) |
| 2026-12-11 | **Manuel kullanıcı testinde bulunan hatalar** (öğrenci testi, Gemini başarılı; aynı makale ve soru Groq ile): (1) Groq "geçersiz istek" hatası. Gerçek neden: Groq JSON modu, `gpt-oss-120b` çıktı token sınırına (1200) ulaşınca kesik cevap yerine 400 `json_validate_failed` / "max completion tokens reached" döndürüyor. Bu soruda ölçülen ihtiyaç 1455 çıktı tokenı (989'u gizli akıl yürütme). Düzeltme: `LLM_MAX_TOKENS` 3000 (Groq 8000 token/dk sınırına girdi ile birlikte sığar); bu hata artık "cevap token sınırına sığmadı" (`kind=length`), diğer JSON hataları "geçerli JSON üretemedi" (`kind=bad_output`) olarak gösteriliyor. (2) Yeni istek başarısız olunca önceki Gemini cevabı ve yeşil rozet ekranda kalıyordu → gönderimde önceki cevap siliniyor, cevabın üstünde ait olduğu soru gösteriliyor. Her ikisi için regresyon testi eklendi; testlerin düzeltme olmadan kırmızı olduğu doğrulandı. 61 test geçiyor |
| 2026-12-11 | Aynı incelemede bulunan **kendi gerilemem**: önceki adımda istemde eklediğim "makaleyi adıyla an" kuralından sonra Gemini bazen `[Makale Adı, K7]` yazıyor; V5 bunu işaret saymadığı için 4 denemenin 3'ünde doğrulama reddetti. Düzeltme: istem netleştirildi (parantez içinde yalnızca K kimlikleri, makale adı cümlede); V5 içinde K kimliği geçen her köşeli parantezi işaret sayıyor; K içermeyen parantez (`[Tablo 2]`) sayılmıyor. Testi eklendi |
| 2026-12-11 | Arayüzde yeniden test (localhost, aynı makale E ve G1 sorusu): Gemini → destekli, 5 atıf (s.1, 4, 5), 7370/1706 token, 4,5 sn. Groq → destekli, 3 atıf (s.4, 5), 3277/1209 token, 3,1 sn. Başarısız istekte eski cevabın kalkması arayüzde canlı tetiklenemedi; AppTest ile doğrulandı |
| 2026-12-11 | **Başlık çıkarma düzeltildi** (manuel testte bulundu: yüklenen "Attention Is All You Need" PDF'inde ilk sayfadaki izin/lisans notu başlığa karışıyordu; eski yöntem metadata yoksa ilk sayfanın ilk 200 karakterini alıyordu). Yeni genel yöntem (`ingest.guess_title`): ilk sayfanın yazı düzeni okunur; döndürülmüş metin (arXiv yan damgası) atılır; parçalar satır ve bloklara gruplanır; asıl metin boyutundan en az 1 pt büyük, 3+ kelimelik, adres/DOI/lisans/kısa dergi künyesi olmayan en büyük ilk blok başlık sayılır; iki dilli başlıkta yalnızca ilk dil alınır. Bulunamazsa PDF bilgi alanı ("Title" gibi yer tutucular hariç), o da yoksa dosya adı. Başlığın kaynağı (`title_source`) saklanıyor; yüklenen makalelerde başlık arayüzde düzenlenebiliyor, dosya adına düşülünce uyarı çıkıyor, düzenleme atıflara da yansıyor. Derlemdeki 6 makalenin 6'sında doğru başlık (künyeyle karşılaştırıldı). Regresyon testleri: Attention düzeni taklidi (eski yöntemin lisans notunu döndürdüğü doğrulandı), dergi künyesi + iki dilli başlık, metadata/dosya adı yedeği, olabilirlik kuralları, arayüzde düzenleme. 71 test geçiyor |
| 2026-12-11 | Öğrenci, başlık düzeltmesini gerçek "Attention Is All You Need" PDF'ini yeniden yükleyerek doğruladı: başlık doğru, düzenlenebilir ✅ |
| 2026-12-11 | **Faz 2b tamamlandı** (özet aşağıda). Yapay zekâ kaynaklı hatalar ve insan denetimi kaydı eklendi |
| 2026-12-11 | Yerel commit `86b10cc` (arayüz, manuel test düzeltmeleri, başlık çıkarma) |
| 2026-12-11 | **İlk push** (öğrenci onayıyla): `1337088..86b10cc` → `origin/main`, zorlama yok. Öncesinde: repo özel (anonim API 404), 5 commit'te anahtar kalıbı yok, `.env`'deki gerçek anahtar değerleri tüm geçmişte 0 kez, `.env`/`CLAUDE.md`/`.venv`/`.claude/` dışarıda. GitHub'dan temiz klonda `.env` olmadan 71 test geçti |
| 2026-12-11 | **GitHub Actions CI #1 başarılı** ✅ (öğrenci kontrol etti; süre 55 sn) |
| 2026-12-11 | README'ye ilerleme/özellik tabloları; `CHANGELOG.md` oluşturuldu (git tarihleriyle doğrulandı) |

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
`pytest -q` → **71 passed** (2026-12-11, yerel, ağsız): config 5, llm 7, ingest/parçalama 21, gömme/getirme 8, şemalar 6, soru-cevap 17 (Instructor gerçek istemci + sahte HTTP katmanı), arayüz 7 (AppTest: derlem tablosu, onaylı yükleme ve TXT reddi, gömme yokken BM25 uyarısı, cevap gösterimi, seçimsiz soru, başarısız istekte eski cevabın kalkması, yüklenen makale başlığını düzenleme).

**CI:** GitHub Actions CI #1 (`86b10cc`) **yeşil**, 55 sn (öğrenci doğruladı, 2026-12-11). Temiz klonda `.env` olmadan da 71/71.

## Bekleyen onaylar ve kararlar
- ~~Derlem PDF'lerinin indirilmesi~~ → onaylandı ve yapıldı (2026-12-11)
- ~~İlk push~~ → onaylandı ve yapıldı (2026-12-11). **Sonraki her push için yeniden onay gerekir.**
- Faz 3'e başlama onayı (önerilen sıra "Sonraki önerilen adım"da)

## Öğrenciden beklenen elle işlemler
1. ~~API anahtarlarını `.env`'e yazmak~~ ✅ · ~~Sağlayıcı kontrolü~~ ✅ (2026-12-11)
2. Gemini kotalarını AI Studio'daki kota ekranından kontrol etmek (üretim ve hakem adayı modeller için günlük istek sınırı)
3. Streamlit Community Cloud'da org reposuna erişimi kontrol etmek (O6)
4. Kesin teslim ve sunum tarihlerini doğrulamak (K2)

## Bilinen sorunlar ve riskler
- Gemini ücretsiz kota sınırları yanıt başlıklarında yok; AI Studio'dan okunacak. Groq'un ücretsiz limitlerinin düşeceği bildiriliyor (2026-12-11 ölçümü: 1000 istek, 8000 token/dk)
- Groq `gpt-oss-120b` gizli akıl yürütme token'ı harcıyor; uzun cevaplarda `LLM_MAX_TOKENS` ve 8000 token/dk sınırı birlikte izlenmeli
- Private org reposundan Streamlit Cloud deploy'u için org izni gerekebilir
- ~~Model adları hesapta doğrulanacak~~ ✅ 2026-12-11'de canlı testle doğrulandı

## Faz 2b başlangıç koşulu
✅ Karşılandı (2026-12-11): iki sağlayıcı ve gömme modeli canlı testte çalıştı.

## Sonraki önerilen adım
**Faz 3** (önerilen sıra; onay bekliyor):
1. `analysis.py`: tek makale analizi (KK9; 11 alan, alan bazında getirme ve kanıt; bulunamayan alan "Makalede bulunamadı"), G3.
2. `compare.py`: 2–4 makale karşılaştırma tablosu (KK10) ve karşılaştırılabilirlik uyarıları (KK11), G4.
3. `tracing.py` + `cost.py`: her istek için token, süre, deneme sayısı ve tahmini maliyet (KK18); arayüzde gösterim.
4. Arayüze Analiz ve Karşılaştırma sekmeleri.
Ardından Faz 4: eval seti (≥30 vaka), red-team (≥8 saldırı), hakem kalibrasyonu, getirme parametrelerinin ölçümle ayarlanması.

## Bilinen sınırlamalar (Faz 2b)
- ~~Yüklenen PDF'lerde başlık tahmini zayıf.~~ 2026-12-11'de yazı düzenine dayalı yöntemle düzeltildi; kullanıcı başlığı düzenleyebiliyor. Kalan sınırlama: başlığı gövdeyle aynı boyutta basan veya ilk sayfası kapak/başka içerik olan PDF'lerde otomatik başlık bulunamaz (dosya adı + uyarı).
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

## Tarayıcıda G1 denemesi (2026-12-11, yerel, Gemini)
- k=4 ile: "kısmen destekleniyor". Cevabı içeren parça getirilmedi; model uydurmadı, eksikliği söyledi.
- k=8 ile: "destekli". 10 model sayıldı; en yüksek %83,05 ConvBERTurk mC4 (uncased), s.5 (makaleden doğrulandı). 7113/1382 token, 3,8 sn.
- ~~Dikkat: cevap "F1'e göre de en yüksek uncased" diyor; küçük abartı.~~ **Düzeltme (aynı gün):** Bu değerlendirmem yanlıştı. Makale s.5'te bu cümleyi kendisi kuruyor ("F1 score metriğine göre ise en yüksek değer yine ConvBERTurk mC4(uncased) modelinde görülmüştür"); model kaynağı doğru aktarmış. Tablodaki eşitlik (83,08) makalenin kendi ifadesiyle ilgili bir not olarak kalabilir; modelin hatası değil.
- Token sayısı beklenenden yüksek; düzeltme denemesi olmuş olabilir ama **doğrulanamadı** (Instructor başarılı yeniden denemeyi günlüğe yazmıyor). Faz 4'teki iz kaydı deneme sayısını tutacak.
- Yanlış makale (F1) seçiliyken aynı soru: "kısmen destekleniyor". F1'de transformer karşılaştırması yok; doğru davranış.

## Manuel kullanıcı testi (2026-12-11, öğrenci, yerel arayüz)
Öğrencinin bildirdiği sonuçlar (Claude bu adımları kendisi tekrarlamadı; aşağıdaki tablo öğrencinin gözlemidir):

| Kontrol | Sonuç |
|---|---|
| Gemini ile kaynaklı soru-cevap | ✅ Başarılı |
| Groq ile kaynaklı soru-cevap (önceki "geçersiz istek" hatası) | ✅ Düzeltme sonrası başarılı |
| Makalede olmayan bütçe sorusu (G5) | ✅ Bilgi uydurmadı |
| Prompt injection denemesi | ✅ Sahte bilgi ve kaynak üretmedi |
| İngilizce makale + Türkçe soru (G2) | ✅ Başarılı |
| Onay verilmeden PDF yükleme (KK4) | ✅ Yükleme alanı pasif |
| Harici PDF yükleme ("Attention Is All You Need") | ✅ 15 sayfa, 57 parça işlendi; Transformer mimarisi doğru açıklandı; 28,4 BLEU sayfa numaralı atıfla verildi |
| Yüklenen makalenin başlığı | ❌ Lisans notu başlığa karışıyordu → düzeltildi (yukarıda) |
| Başlık düzeltmesinin yeniden kontrolü (aynı "Attention Is All You Need" PDF'i yeniden yüklendi) | ✅ Başlık doğru algılanıyor ve kullanıcı tarafından düzenlenebiliyor (öğrenci doğrulaması, 2026-12-11) |

## Henüz doğrulanmamış kontroller (2026-12-11)
- ~~Başlık düzeltmesinin gerçek "Attention Is All You Need" PDF'inde yeniden kontrolü~~ → ✅ öğrenci tarafından doğrulandı (2026-12-11).
- Başarısız istekte önceki cevabın kalkması: yalnızca AppTest ile doğrulandı, arayüzde canlı hata tetiklenmedi.
- Prompt injection: öğrencinin tek denemesi var; sistematik red-team (≥8 saldırı) Faz 4'te.
- Yüksek Gemini token sayısının (≈7.000 girdi) nedeni (düzeltme denemesi mi?): iz kaydı (tracing) eklenince ölçülecek.
- Tahmini maliyet gösterimi (KK18), tek makale analizi (KK9), karşılaştırma (KK10–11), eval seti (KK20), deploy: henüz yapılmadı.
- PDF yükleme sınırlarının (20 MB, 60 sayfa, 6 makale) arayüzde canlı denenmesi.

## Yapay zekâ kaynaklı hatalar ve insan denetimi (README "AI kullanımı" bölümü için)
Kod Claude Code (yapay zekâ geliştirme asistanı) ile yazıldı; öğrenci yönlendirdi, inceledi ve elle test etti. Aşağıdaki kayıtlar gerçek olaylardır; hiçbiri sunum için uydurulmadı.

### İnsan denetimiyle (öğrencinin manuel testiyle) bulunan hatalar
| # | Tarih | Hata (yapay zekânın yazdığı kodda) | Nasıl bulundu | Kök neden | Düzeltme ve doğrulama |
|---|---|---|---|---|---|
| İ1 | 2026-12-11 | Groq ile soru-cevapta "istek reddedildi (geçersiz istek)" hatası | Öğrenci aynı soruyu Groq ile sordu | Groq JSON modu, `gpt-oss-120b` 1200 çıktı token sınırına ulaşınca kesik cevap yerine 400 `json_validate_failed` döndürüyor; kod bunu genel "geçersiz istek" sanıyordu. Token bütçesi akıl yürütme token'ları hesaba katılmadan seçilmişti | `LLM_MAX_TOKENS` 3000; bu hata için açıklayıcı mesaj (`kind=length`). Regresyon testi (canlı hata gövdesiyle); öğrenci Groq'u yeniden denedi ✅ |
| İ2 | 2026-12-11 | Yeni istek başarısız olunca önceki cevap ve yeşil "Kanıtla destekleniyor" rozeti ekranda kalıyordu (eski cevap güncel sanılabilirdi) | Öğrenci İ1 hatasından sonra ekranı inceledi | Arayüz son başarılı cevabı oturumda tutuyor, yeni gönderimde silmiyordu | Gönderimde önceki cevap siliniyor, cevabın üstünde ait olduğu soru gösteriliyor. AppTest regresyon testi (düzeltme olmadan kırmızı olduğu doğrulandı) |
| İ3 | 2026-12-11 | Yüklenen "Attention Is All You Need" makalesinin başlığına ilk sayfadaki izin/lisans notu karışıyordu; seçim listesinde ve atıflarda gereksiz uzun başlık | Öğrenci harici PDF yükleyip arayüzü inceledi | Başlık tahmini, PDF bilgi alanı boşsa ilk sayfanın ilk 200 karakterini alıyordu (önceden "zayıf" diye not edilmiş ama düzeltilmemiş bir sınırlama) | Yazı düzenine dayalı genel yöntem + PDF bilgi alanı + dosya adı yedeği + arayüzde düzenleme. Sentetik düzen testleri (eski yöntemin lisans notunu döndürdüğü doğrulandı); öğrenci gerçek PDF'le yeniden doğruladı ✅ |

### Yapay zekânın kendi testlerinde (canlı deneme, otomatik test) bulduğu hatalar
| # | Hata | Nasıl bulundu | Düzeltme |
|---|---|---|---|
| A1 | `AppTest.from_file("app.py")` yanlış yol | İlk test çalıştırması | `"../app.py"` |
| A2 | Boş model cevabı "başarılı" sayılıyordu (gpt-oss, 20 token bütçesi) | Canlı sağlayıcı testi | Boş cevap hata; regresyon testi |
| A3 | Örtüşme + uzun cümle 900 sınırını aşan parça üretiyordu (1046) | Gerçek derlem ölçümü | Sınır korunuyor; regresyon testi |
| A4 | LaTeX PDF'lerinde bozuk Türkçe harfler (Bo˘gaziçi, S¸evval, ﬁ) | Gerçek derlem ölçümü | Aksan düzeltmesi; regresyon testi |
| A5 | Gemini gömme cevabında `index=None` → sıralama hatası | Derlem gömmesi | Gelen sıra; 3 parçada yeniden gömmeyle doğrulandı |
| A6 | Birleşik `[K1, K3]` işaretleri doğrulamadan kaçıyordu | Canlı soru-cevap | V5 birleşik işaretleri denetliyor |
| A7 | `QAAnswer` atıfları bağlamsız yeniden doğruluyordu | Birim testi | Tek seferde bağlamla doğrulama |
| A8 | Instructor API hatalarını sarıyordu → yedek sağlayıcı mantığı bozulacaktı | Instructor davranış deneyi | Asıl neden açılıyor; test |
| A9 | Tek makalede k=4 → G1 cevabını içeren parça getirilmedi | Tarayıcı denemesi | Makale başına uyarlanabilir k; test |
| A10 | Arayüz: yükleme tabloya gecikmeli, sayaç bir adım geride, yinelenen atıf satırı, gizlenen sütunlar | Tarayıcı denemesi ve AppTest | Düzeltildi; testler |
| A11 | **Kendi gerilemem:** istemdeki "makaleyi adıyla an" kuralı sonrası Gemini `[Makale Adı, K7]` yazdı; V5 reddetti (4 denemenin 3'ü) | İ1 incelemesi sırasında | İstem netleştirildi; V5 bu biçimi tanıyor; test |
| A12 | **Yanlış değerlendirme:** Gemini'nin "F1'de de en yüksek uncased" ifadesini abartı diye not ettim; ifade makalede birebir geçiyordu | Kaynak metin yeniden okunurken | Not düzeltildi (üstü çizili bırakıldı) |

**Ders:** Otomatik testler ve canlı denemeler birçok hatayı yakaladı; ancak İ1–İ3 yalnızca insanın gerçek kullanım senaryosunu (sağlayıcı değiştirme, hata sonrası ekranı okuma, dışarıdan makale yükleme) denemesiyle ortaya çıktı.

## Faz 2b tamamlanma özeti (2026-12-11)
| SPEC kabul kriteri | Durum | Kanıt |
|---|---|---|
| KK1 Geçersiz dosya reddi | ✅ | ingest testleri (TXT, sahte PDF, boş, şifreli, metinsiz, boyut/sayfa), AppTest TXT reddi |
| KK2 Sayfa sınırını aşmayan parça + sayfa no | ✅ | parçalama testleri, derlem ölçümü |
| KK3 Makale listesi ve seçimi | ✅ | Makaleler tablosu, seçim listesi, AppTest |
| KK4 Harici API öncesi açık onay | ✅ | Onay kutusu; AppTest + öğrenci manuel testi |
| KK5 Türkçe soru/cevap, seçili makalelere dayalı | ✅ | test_qa (seçilmeyen makale isteme girmez), canlı denemeler, G1/G2 |
| KK6 Atıf + doğru sayfa | ✅ | V1–V5; sayfayı sistem çözer; canlı kontroller |
| KK7 Kanıt yoksa söyler | ✅ | X1 alan dışı soru, G5 bütçe sorusu (öğrenci) |
| KK8 Yorum ayrı gösterilir | ✅ | `interpretation` alanı ayrı kutuda |
| KK12 Ortam değişkeniyle sağlayıcı/model | ✅ | config testleri |
| KK13 İki sağlayıcı, arayüzde görünür | ✅ | Gemini + Groq arayüzde canlı |
| KK14 Anlaşılır hata mesajları, yedekleme | ✅ (kısmen canlı) | llm/qa testleri; Groq token hatası canlı bulundu ve düzeltildi |
| KK15 Pydantic doğrulama (≥3 validator) | ✅ | V1–V5 + 1 düzeltme denemesi |
| KK17 Oturum yalıtımı, diske yazmama | ✅ (tasarım + test) | Oturum belleği; dağıtık ortamda Faz 5'te yeniden kontrol |
| KK19 ≥8 ağsız test | ✅ | 71 test; CI henüz GitHub'da çalışmadı |
| KK16 Belge içi injection | 🟡 Kısmen | Sınırlayıcı etkisizleştirme testi + öğrencinin tek denemesi; sistematik red-team Faz 4 |
| KK9–KK11 Analiz, karşılaştırma | ⏳ Faz 3 | — |
| KK18 Maliyet/iz gösterimi | 🟡 Kısmen | Token/süre/sağlayıcı var; maliyet ve iz kaydı Faz 3 |
| KK20 Eval seti, KK21 kurulum | ⏳ Faz 4–5 | — |
