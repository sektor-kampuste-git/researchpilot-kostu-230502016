# ResearchPilot — Faz 0 Gereksinim Analizi

- **Hazırlanma tarihi:** 2026-12-10
- **Hazırlayan:** Claude Code (geliştirme asistanı); inceleme ve kararlar: Sude Çakır
- **İncelenen kaynak:** Hocanın ders reposu (`sektor-kampuste-git`, dal `claude/modest-fermat-14wqlj`, son commit `b4a83dc`). `proje/PROJE_ODEVI.md` ve PDF'i, `README.md`, `.env.example`, `araclar/`, `week1`–`week11`.

Etiketler:
- **[RESMİ]** Hocanın belgelerinde yazan gereksinim.
- **[ÖNERİ]** Asistanın önerisi.
- **[VARSAYIM]** Doğrulanması gereken çıkarım.
- **[KARAR]** Öğrencinin onayladığı karar.

---

## 1. Kaynak önceliği

**[RESMİ]** `proje/PROJE_ODEVI.md` kendini "projenin **tek kaynağı**" olarak tanımlıyor.
- `week11/degerlendirme_rubrigi.md` rubriğin birebir kopyası; iki dosya ayrışırsa proje belgesi geçerli.
- `week11/proje_teslim_sablonu.md` teslim dosyasının şablonu.
- PDF sürümü Markdown ile aynı içerikte. Tek fark: PDF'te "en az 15 8 vakalık" diye bir dizgi hatası var; Markdown'da "en az 15 vaka" yazıyor.

## 2. Zorunlu bileşenler [RESMİ — PROJE_ODEVI.md §3]

| # | Gereksinim | Hafta | Kanıt |
|---|---|---|---|
| 1 | Tipli ve doğrulanmış çıktılar (Pydantic / Instructor / `response_format`) | 3 | Şema dosyası + **en az 3 doğrulayıcı** |
| 2 | **Türkçe bir derlem üzerinde RAG** *veya* araçlar/MCP | 5 / 7 | Getirme kodu + **kaynak atıfı** |
| 3 | Sıfır maliyetli yığına deploy, sırlar ortam değişkenlerinde | 4 / 6 | Gizli pencereden açılan herkese açık URL |
| 4 | İzlenmiş ve değerlendirilmiş sistem | 8 | En az 15 vakalık eval (en az 5'i zorlayıcı), otomatik koşucu, sayı ve tarihli sonuç; red team en az 8 saldırı; izler görünür. Tam puan için CI'da eval ve yeşil rozet |
| 5 | Maliyet ölçümü | 4 | İstek başına ve aylık tahmin, gerekçeli model kademesi, önbellek ve kademe kaldıraçları |
| 6 | Güvenlik ve yönetişim | 8 / 9 | EU AI Act risk seviyesi (**Omnibus sonrası tarihlerle**), KVKK, injection savunması, yetki kısıtı, insan onayı noktası, AI kullanım beyanı |
| 7 | Sağlayıcıdan bağımsız kod | hepsi | `base_url`, `api_key` ve `model` ortam değişkeninden; **en az iki sağlayıcıda** çalışma |
| 8 | README "AI kullanımı" bölümü | 6 | Araçlar, işler, ajanın en az bir hatası ve öğrencinin düzeltmesi |

## 3. Teslim edilecekler [RESMİ — §4]

1. GitHub reposu. README, `week10/proje_readme_sablonu.md` yapısında olmalı: demo URL, video, kurulum, mimari diyagramı, eval tablosu (N, geçme oranı, hakem, **tarih**), maliyet, güvenlik/yönetişim, AI kullanımı, sınırlar, lisans.
2. Kök dizinde `TESLIM.md`; LMS'e PDF'i (en fazla 6 sayfa).
3. Canlı URL. Uyuyan bir barındırıcıdaysa soğuk başlangıç süresi "Sınırlar" bölümünde yazılı olmalı.
4. En fazla 2 dakikalık demo videosu.
5. `docs/kullanim_senaryosu.md` (Hafta 9 şablonu).
6. `docs/model_karti.md` (Hafta 9 şablonu).
7. 3 dakikalık sunum ve 2 dakika soru-cevap.

**[RESMİ — §5] Ara teslim (Hafta 12, notlandırılmaz ama zorunlu):** yayında URL, en az 10 eval vakası, README iskeleti, `.env.example`.

## 4. Rubrik ve tam puan koşulları [RESMİ — §6]

| Ölçüt | Puan | Tam puan koşulu |
|---|---:|---|
| İşlevsellik | 30 | Önceden belirlenmiş 5 girdide uçtan uca çözüm; tipli çıktılar; kaynak gösteren RAG; hatalı girdide anlaşılır mesaj; `.env.example` ile 5 dakikada yerel kurulum |
| Mühendislik kalitesi | 20 | İki sağlayıcıda çalışan bağımsız istemci; arayüz/model katmanı ayrımı; en az 8 ağsız test ve yeşil CI; gizli bilgiler ortam değişkeninde; spec ile başlayan anlamlı commit geçmişi; ölü kod yok |
| Değerlendirme | 20 | En az 30 vaka (en az 5'i zorlayıcı); insan etiketleriyle kalibre edilmiş hakem; tarihli ve CI'da sonuçlar; red team en az 8 saldırı, kırılan saldırı eval'e eklenmiş; izler görünür; "ne bozuldu, nasıl düzelttik" |
| Deploy | 10 | Herkese açık URL; sıfır maliyet; sorunsuz soğuk başlangıç; istek başına ve 1.000 kullanıcı/ay maliyet tablosu; önbellek, kademe ve `max_tokens` kaldıraçları |
| Dokümantasyon | 10 | Şablonun tüm bölümleri, mimari diyagramı, gerekçeli EU AI Act sınıfı, KVKK, insan onayı, kullanım senaryosu, model kartı, dürüst AI kullanımı |
| Sunum | 10 | 3 dakikada problem, demo, eval sayıları, maliyet ve sınırlar; iyi cevaplar (`week10/sunum_rubrigi.md`) |

**Ek kurallar:**
- Geç teslim gün başına −10 puan.
- Dürüstlük bonusu +5.
- Sır sızıntısı −10 puan.
- Beyan edilmemiş kopya 0 puan.
- Gerçek kişisel veri repoya girmez.
- Yüksek riskli alanlarda "öneri üretir, insan karar verir" tasarımı zorunlu.

## 5. Ders materyallerinden yararlanılacaklar

| Hafta | Materyal | ResearchPilot'ta kullanımı |
|---|---|---|
| 3 | `extract.py` (Instructor + Pydantic, `field_validator`, `Mode.JSON`) | Analiz, soru-cevap ve karşılaştırma şemaları ile doğrulayıcılar |
| 4 | `maliyet_hesapla.py`, `fiyatlar.json`, senaryo JSON'ları | Maliyet tablosu (güncel ve tarihli fiyatlarla) |
| 5 | `rag.py` (parçalama, Qdrant bellek içi, BM25, RRF), `degerlendir.py` (kaynak isabeti, sadakat, ilgililik, doğruluk) | RAG çekirdeği ve RAG metrikleri. Sayfa metadata'sı ve belge başına getirme eklenecek |
| 6 | `SPEC_SABLONU.md`, `AGENTS.md`, `baslangic/` (`app.py`/`llm.py` ayrımı, mock testler), `deploy.md` | Proje iskeleti; ilk commit SPEC + AGENTS |
| 7 | Ajan bütçesi, MCP | Kullanılmayacak (RAG yolu seçildi). Yetki kısıtı fikri alınacak |
| 8 | `eval_calistir.py`, `ci/eval.yml`, `izleme/yerel_iz.py`, `guvenlik/*` (OWASP, red team, dolaylı injection) | Eval koşucusu, CI, iz, red team |
| 9 | Kullanım senaryosu ve model kartı şablonları, yönetişim kontrol listesi, `roi_hesapla.py` | Yönetişim belgeleri |
| 10–11 | README şablonu, `portfolyo_kontrol.py`, sunum ve teslim şablonları, son kontrol listesi | Teslim aşaması |
| araclar | `sahte_llm_sunucu.py` | Ağsız deneme ve demo yedeği |

Ders reposu MIT lisanslı. Uyarlanan parçalarda kaynak gösterilecek.

## 6. Kararlar [KARAR — 2026-12-10]

| # | Karar |
|---|---|
| K1 | GitHub reposu **özel (Private)** kalacak. Gerekçe: hocanın güncel duyurusu. Bu, `PROJE_ODEVI.md` §4.1'deki "herkese açık repo" ifadesinin yerine geçer. |
| K2 | Teslim ve sunum tarihleri öğrenci tarafından doğrulanacak. Tarih varsayımı yapılmayacak. |
| K3 | Python 3.12 kullanılacak. Mevcut Python 3.14 korunacak; proje için ayrı `.venv` oluşturulacak. |
| K4 | Türkçe ve İngilizce, açık erişimli 4–6 makale birlikte seçilecek. |
| K5 | Akademik arama ertelendi ama **kapsamdan çıkarılmadı**. Temel RAG tamamlandıktan sonra geliştirilecek. |
| K6 | PDF işleme için **pypdf** kullanılacak. Gerekçe: PyMuPDF'in AGPL lisansı. |
| K7 | Hocanın OpenRouter anahtarı **kullanılmayacak**. Yalnızca öğrencinin kendi Gemini ve Groq anahtarları kullanılacak. Hakem modeli alternatifleri ayrıca değerlendirilecek. |
| K8 | `CLAUDE.md` yerelde kalacak, commit edilmeyecek. Yerel `.git/info/exclude` dosyasıyla hariç tutuldu. |

### Özel reponun sonuçları (K1)

- `week10/portfolyo_kontrol.py` private repoda "Repo bulunamadı ya da private" hatası verir. `GITHUB_TOKEN` ile çalıştırılırsa repo okunabilir; hocanın değerlendirmeyi nasıl yapacağı öğrenciyle teyit edilmeli.
- Private repodaki CI rozeti yalnızca repoya erişimi olanlara görünür.
- Streamlit Community Cloud'un private org reposuna erişmesi için org izni gerekebilir. Deploy fazında kontrol edilecek.
- Canlı **uygulama URL'si** yine herkese açık olmalı (§3 #3). Kaynak kodun özel olması, uygulamanın erişilebilir olmasıyla çelişmez.

## 7. Belgeler arası farklar

| Konu | Belge A | Belge B | Durum |
|---|---|---|---|
| Repo görünürlüğü | PROJE_ODEVI §4.1, teslim şablonu ve son kontrol listesi: public | week3 lab: Private; güncel hoca duyurusu: private | K1 ile private seçildi (10 Aralık). *25 Aralık notu: kesin kural hocadan doğrulanmadı; güncel durum [`ISTER_TAKIP.md`](ISTER_TAKIP.md) §1'de* |
| Takvim | PROJE_ODEVI §5 (yeni commit `6597225`): red team Hafta 12, sunum Hafta 13 | week11/README: red team Hafta 13, sunum Hafta 14 | Kural gereği PROJE_ODEVI geçerli. Kesin tarihler doğrulanacak (K2) |
| "15 vaka" | Markdown: "en az 15" | PDF: "en az 15 8" (dizgi hatası) | Markdown esas alındı |
| Repo adı kalıbı | week3: `<ad>_<üniversite>_<no>` | Mevcut repo: `researchpilot-kostu-230502016` | Mevcut adla devam (CLAUDE.md). Gerekirse hocaya sorulabilir |

## 8. Sağlayıcı değerlendirmesi (2026-12-10 itibarıyla)

**[RESMİ]** Gemini ve Groq, §3 #7 ve §7'de kabul edilen sağlayıcılar arasında. "En az iki sağlayıcı" şartı Gemini + Groq ile sağlanıyor; OpenRouter zorunlu değil.

| Konu | Google Gemini | Groq |
|---|---|---|
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/openai/` (OpenAI uyumlu) | `https://api.groq.com/openai/v1` (OpenAI uyumlu) |
| Ücretsiz modeller | Yalnızca Flash / Flash-Lite ailesi (week1). Pro modeller ücretli | gpt-oss-120b / 20b, Qwen ailesi (üçüncü taraf kaynaklar) |
| Ücretsiz limitler [VARSAYIM] | Resmi sayfa çoğu modeli AI Studio'ya yönlendiriyor. Üçüncü taraf kaynaklara göre Flash ≈ 20 istek/gün, Flash-Lite ≈ 500 istek/gün. Proje bazında, gece yarısı (Pasifik saati) sıfırlanıyor | Şu an ≈ 30 istek/dk ve 1.000 istek/gün, 8K token/dk. Bir kaynağa göre **14 Aralık 2026'dan itibaren 10 istek/dk ve 100 istek/gün**'e düşüyor |
| Gömme | `gemini-embedding-001` (resmi Türkçe önerisi). Ücretsiz limit topluluk bildirimine göre ≈ 100 istek/dk, 1.000 istek/gün | Embeddings uç noktası belirsiz; kaynaklar çelişkili. **Güvenilmeyecek** |
| Veri koşulu | Ücretsiz katmanda girdiler ürün geliştirmede kullanılabilir. Kullanıcı bilgilendirilecek | Anahtar alındığında koşullar okunacak |

**Sonuç [ÖNERİ]:**
- Kota, ücretsiz katmanın en dar boğazı. Mimari kotayı korumak üzerine kurulmalı: gömme önbelleği, deterministik kontroller önce, eval çağrılarının kaydedilmesi.
- Gerçek limitler, API anahtarları alındıktan sonra AI Studio ve Groq Console ekranlarından ve canlı deneme çağrısıyla doğrulanacak.

Kaynaklar (erişim 2026-12-10): [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits), [infro.io özet (26 Kas 2026)](https://infro.io/blog/gemini-api-rate-limits-and-free-tier-by-model-read-26-nov-2026), [imisofts](https://imisofts.com/blog/gemini-api-free-tier-limits/), [Gemini embedding forum](https://discuss.ai.google.dev/t/gemini-embedding-free-tier-documentation/112553), [Groq limit özeti](https://tokenmix.ai/blog/groq-free-tier-limits-2026), [Groq ücretsiz katman](https://klymentiev.com/blog/groq-api-free-tier), [Groq embeddings tartışması](https://community.groq.com/t/will-you-add-embedding-models-any-time-soon/187). Üçüncü taraf kaynaklar doğrulanmamıştır.

## 9. Riskler

| Risk | Etki | Önlem |
|---|---|---|
| Ücretsiz kota (özellikle Groq'ta 100 istek/gün olasılığı) | Eval ve demo yarıda kalabilir | Birincil model Flash-Lite; eval cevaplarını kaydetme/tekrar oynatma; deterministik kontroller önce; Groq'u sağlayıcı doğrulaması ve yedek için kullanmak |
| Süre (tarihler belirsiz) | Kapsam kayması | Zorunlu bileşenler önce; akademik arama sonra |
| Private repo: deploy ve portfolyo kontrolü | Puan kaybı riski | Org izni kontrolü; yedek deploy (Render); hocaya teyit |
| Makale lisansları | Telif riski | Yalnızca lisansı doğrulanmış PDF'ler repoya girer; diğerleri indirme bağlantısıyla |
| PDF metin kalitesi (tablo, çok sütun) | Yanlış sayılar | Bilinen sınır olarak yazılır; sayısal iddialar atıfsız gösterilmez |
| PDF içine gizlenmiş injection | Güvenlik | Belge metni veri olarak sınırlandırılır, çıktı doğrulama, red team vakaları |
| Hakem önyargısı | Eval güvenilirliği | Deterministik kontroller önce; insan etiketiyle kalibrasyon |
| Python ve paket uyumu | Kurulum hatası | 3.12 venv, sabitlenmiş sürümler |

## 10. Gereksinim izlenebilirlik matrisi

**Tür:** Z = zorunlu, TP = tam puan için gerekli, Ö = öğrencinin kapsamı / öneri.

| ID | Gereksinim | Kaynak | Tür | Bileşen | Test / Eval | Kanıt | Durum |
|---|---|---|---|---|---|---|---|
| R1 | Tipli çıktı + en az 3 doğrulayıcı | §3 #1 | Z | `schemas.py` | Doğrulayıcı başına birim testi | TESLIM tablosu | Planlandı |
| R2 | Türkçe derlemde RAG + atıf | §3 #2 | Z | `ingest`, `retrieval`, `qa` | Getirme ve atıf eval'leri | Eval raporu | Planlandı |
| R3 | Sıfır maliyet deploy, gizli pencereden açılan URL | §3 #3 | Z | Streamlit Cloud (yedek Render) | Gizli pencere testi | README URL | Planlandı |
| R4 | En az 15 eval (en az 5 zorlayıcı) + koşucu | §3 #4 | Z | `eval/` | Eval koşucusu | Tarihli JSON | Planlandı |
| R5 | En az 30 vaka + kalibre hakem + CI | §6 | TP | `eval/`, workflow | Kalibrasyon seti | CI kaydı + rapor | Planlandı |
| R6 | Red team en az 8, kırılanlar eval'e | §3 #4, §6 | Z/TP | `redteam/` | Red team koşucusu | Red team tablosu | Planlandı |
| R7 | Görünür izler | §3 #4 | Z | `tracing.py`, İz sekmesi | Birim testi | Ekran görüntüsü | Planlandı |
| R8 | Maliyet: istek başı, aylık, 1.000 kullanıcı + kaldıraçlar | §3 #5, §6 | Z/TP | `cost.py`, `fiyatlar.json` | Ölçülen token sayıları | README tablosu | Planlandı |
| R9 | EU AI Act (Omnibus), KVKK, injection, yetki, insan onayı | §3 #6 | Z | `security.py`, docs | Güvenlik eval'leri | README + docs | Planlandı |
| R10 | Sağlayıcı bağımsız, iki sağlayıcı | §3 #7 | Z | `config.py`, `llm.py` | Mock testi + iki gerçek koşu | `.env.example` | Planlandı |
| R11 | AI kullanım beyanı | §3 #8 | Z | README | – | README | Planlandı |
| R12 | En az 8 ağsız test + yeşil CI | §6 | TP | `tests/`, `ci.yml` | pytest | CI | Planlandı |
| R13 | Katman ayrımı, ölü kod yok, SPEC ile başlayan commit geçmişi | §6 | TP | Yapı | İnceleme | Git log | Planlandı |
| R14 | 5 önceden belirlenmiş girdi, hata mesajları, 5 dk kurulum | §6 | TP | `app.py`, SPEC | Uçtan uca liste | SPEC/README | Planlandı |
| R15 | README şablonu + mimari diyagram | §4.1 | Z | README | Portfolyo kontrolü (token ile) | README | Planlandı |
| R16 | TESLIM.md + PDF (en fazla 6 sayfa) | §4.2 | Z | `TESLIM.md` | – | LMS | Planlandı |
| R17 | Kullanım senaryosu + model kartı | §4.5–6 | Z | `docs/` | – | `docs/` | Planlandı |
| R18 | Video + sunum | §4.4/7 | Z | – | Prova | Bağlantı | Planlandı |
| R19 | Sır ve kişisel veri yok | §6 | Z | `.gitignore`, kontrol | Commit öncesi tarama | – | Sürekli |
| R20 | Çok makaleli karşılaştırma ve uyarılar | CLAUDE.md §5.5 | Ö | `compare.py` | Karşılaştırma eval'leri | Demo | Planlandı |
| R21 | Akademik arama | CLAUDE.md §5.2, K5 | Ö | `search.py` | Arama birim testleri | Demo | Ertelendi (kapsamda) |
| R22 | Ara teslim: URL, en az 10 eval, README iskeleti, `.env.example` | §5 | Z | – | – | Sınıf kanalı | Planlandı |
