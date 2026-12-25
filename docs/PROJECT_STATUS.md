# ResearchPilot — Proje Durumu

> Her önemli kilometre taşından sonra güncellenir. Son güncelleme: **2026-12-25** (mimari belgeler ve docstring'ler). Merkezi kontrol listesi: [`ISTER_TAKIP.md`](ISTER_TAKIP.md). Resmî teslim: **25 Aralık 2026, 23:59:59**.

> **Belge güncelleme kuralı** (öğrenci isteği, 2026-12-11): her önemli faz sonunda `README.md` (ilerleme ve özellik tabloları), `CHANGELOG.md` (tarihli değişiklikler) ve bu dosya birlikte güncellenir. Ayrıntı bu dosyada, özet README'de, tarihli değişiklik listesi CHANGELOG'da tutulur; aynı içerik kopyalanmaz.

## Mevcut faz
**Durum (2026-12-25): Faz 5 (teslim).** Videolar, videolu sunum ve teslim belgeleri `789ccf2` ile 25 Aralık'ta push edildi; canlı uygulama sonrasında açıldı. Onu izleyen commit yalnız belge ve sunum düzeltmesidir. **Eval #1 (25 Ara) elle tetiklendi, iş başlatılmadı, CI'da değerlendirme sonucu yok;** 39 vakalık sonuçlar yereldir. **CI #14'ten sonra işler, organizasyonun faturalandırma/harcama kısıtı nedeniyle başlatılamadı (doğrulananlar: #15, #16, #17, #19, #20), test sonucu yok;** son yeşil koşu CI #14 (`a16ca85`). Canlı G1–G5: üçü karşılandı, G3 ve G4 kısmen. Arayüz düzeltmeleri ve gömme izlemesi (KK18) canlıda bir soruyla denendi; 826 ağsız test geçti (25 Aralık, yerel). Dondurma uyumlu.

**Teslim kararları (24 Ara)**

| Karar | Kaynak |
|---|---|
| Derste ayrı sunum yapılmayacak; puanlama GitHub'daki proje tanıtımı ve kod üzerinden | Hocanın Classroom duyurusu (öğrencinin aktarımı) |
| PDF'ler yalnız GitHub reposuna eklenir, LMS'e yükleme yok | Öğrencinin doğruladığı bilgi |
| Başka öğrenciyle red team eşleşmesi zorunlu değil; yapılmadı | Öğrencinin doğruladığı bilgi |
| Repo görünürlüğü | **Kesinleşmedi**; değiştirilmez |

*Tarihsel: 24 Aralık'ta daha önce alınan "3 dakikalık sunum zorunlu hazırlıktır" kararı ve prova planı bu bilgilerle geçersiz oldu.*

**Git durumu (25 Aralık 2026)**

| Yer | Durum |
|---|---|
| Uygulama kodunun son sürümü | `d27c711`; sonraki commit'ler yalnız video, sunum ve belge içerir |

**Fazlar**

| Faz | Durum |
|---|---|
| 0 Gereksinim, 1 Mimari, 2a İskelet, 2b RAG çekirdeği | Tamamlandı (10–11 Aralık) |
| 3 Analiz, karşılaştırma, iz ve maliyet | Tamam; canlıda beş sekme denendi (24 Ara), G3 ve G4 kısmen |
| 4 Değerlendirme, red team, sağlayıcı karşılaştırması | Sonuçlar tamam; hakem kalibre gösterilemedi; CI'da eval denendi, iş başlatılamadı |
| 5 Dağıtım ve teslim | Dağıtım, belgeler, teslim PDF'i, sunum ve iki video hazır; CI organizasyon sınırı nedeniyle açık |

- **Soğuk başlangıç (öğrenci, 23 Ara):** 56 sn, tek ölçüm, **13 Aralık tarihli önceki canlı sürüm.** Yeni sürümde ölçülmedi.
- **Yayımlanmayacak yerel dosyalar (silinmez):** `prototip/`, `GECE_CALISMA_NOTLARI.md`, gerçek adlı yeni etiket dosyaları ve makale sayfaları içeren etiketleme formu.
- **Kalan:** son push'tan sonra GitHub'daki bağlantıların ve canlı uygulamanın kontrolü. CI ve CI'da değerlendirme, organizasyonun sınırı kalkmadan çalışmaz. API koşusu, commit, push ve dağıtım ayrı onay ister.
- **Öğrencide:** sunumun görsel kontrolü, repo görünürlüğünün hocaya sorulması, canlıda makale kaldırma testi (F-02).

**Buradan devam:** belgenin sonundaki "Son denetim ve bağlantılar (25 Ara 2026)". Madde madde durum ve kanıt: [`ISTER_TAKIP.md`](ISTER_TAKIP.md).

## Devir notu (2026-12-22; tarihsel, güncel durum yukarıda)

**Git ve test**
- `main` = `origin/main` = `60b2939`. Bu denetimin belge değişiklikleri **commit edilmedi** (öğrenci onayı bekliyor).
- `pytest -q` → `60b2939`: 559 geçti, 1 atlandı; güncel çalışma kopyası: **583 geçti, 1 atlandı** (22 Ara, yerel, ağsız; atlanan: dondurma manifesti yok).
- **CI #13 (`54d74e9`) 2 dk 56 sn ve CI #14 (`a16ca85`) 4 dk 2 sn, ikisi de başarılı** (öğrenci, 24 Aralık, GitHub Actions).
- **CI #12 (`60b2939`) başarılı, 1 dk 10 sn** (öğrenci, 13 Aralık tarihli GitHub Actions ekran görüntüsünden doğruladı).
- Git geçmişinde bilinen 6 anahtar biçimi tarandı, eşleşme yok.

**22 Aralık gecesi yapılan kod işleri (commit edilmedi, API çağrısı yok)**
- Makaleler tek tek ya da topluca kaldırılıyor ve geri gelmiyor; makaleden türeyen gömme, analiz ve cevap da siliniyor. Soru-Cevap seçimi onay kutularına geçti. **Öğrencinin kendi tarayıcısında denemesi bekleniyor.**
- `researchpilot/security.py`: model ve PDF metni bağlantı, görsel ya da HTML olarak çalışmıyor.
- `researchpilot/tracing.py` ve "İzler" sekmesi: metin içermeyen işlem kaydı. Maliyet sütunu P-03 ile eklenecek.
- Soru kutusunun altına veri aktarımı notu eklendi.
- Testler: 583 geçti, 1 atlandı. Kasıtlı bozma 8/8 yakalandı (biri ilk turda kaçtı, test eklendi).
- Dondurma kapsamındaki 26 dosyadan hiçbiri değişmedi.

**Hakem teknik doğrulaması (23 Ara, TR 00.13; gerçek API, öğrenci onayıyla)**

| Hakem | Birim | İstek | Girdi / çıktı token | Süre | Sonuç |
|---|---|---:|---:|---:|---|
| Genel (`hakem-1.0`) | ZR09 | 1 | 3.653 / 227 | 23,9 sn | Şema geçerli |
| KR (`hakem-kr-1.0`, ks-1.0) | KRA1 | 1 | 5.935 / 328 | 19,0 sn | Şema geçerli |

- Model `gemini-3.8-flash`, effort `low`; 429, kesilme ya da düzeltme isteği yok. Dosyalar `eval/sonuclar/dogrulama/`; `uyum.rapor_girdisi` ikisini de reddediyor.
- KRA1'de hakem `dogru`, kesin öğrenci etiketi `kismen_dogru`. Tek örnektir; etiket ve rubrik değiştirilmedi. İ7'de yazılan metrik farkı (F1 / doğruluk) hakem tarafından eksik uyarı sayılmadı; dört örneklik taslakta izlenecek.
- **Taslaklar `--cikti-dizini eval/sonuclar/taslak` ile yazılmalı:** varsayılan yere yazılırsa nihai koşunun dosya adını kaplar ve nihai koşu durur.

**A ve KR-A taslak koşusu (23 Ara, TR 00.15–08.00; öğrenci onayı en fazla 18 istek): 4/9 birim tamam**

| Birim | Hakem | Kesin öğrenci etiketi |
|---|---|---|
| ZR09 | dogru | dogru |
| AN01 | kismen_dogru | yanlis |
| KRA2 | yanlis | yanlis |
| SC01, SC02, ZR06 | — (90 sn zaman aşımı) | yanlis, yanlis, kismen_dogru |
| KRA1 | dogru | kismen_dogru |
| KRA3, KRA4 | — (HTTP 503) | yanlis, yanlis |

- Google tarafında yoğunluk var; 00.47'deki ikinci deneme de ilk istekte 503 aldı. 01.48 denemesi KRA1'i tamamladı, KRA3'te 503 aldı (2 istek); 08.00 denemesi yine KRA3'te 503 aldı (1 istek). Harcanan: 13 istek (teknik doğrulama dahil 15). Kalan onay: 5, kalan birim: 5. Zamanlanmış deneme kalmadı.
- Tamamlanan 4 birimde 2 aynı karar; ayrılan ikisinde (AN01, KRA1) hakem daha yumuşak. KRA1'de iki koşuda da `dogru` dedi ve metrik farkını (F1 / doğruluk) eksik uyarı saymadı. n=4, oran olarak raporlanmaz; etiket ve rubrik değişmedi.
- `EvalLLM` zaman aşımına uğrayan isteği saymıyor (`http` alanı eksik kalır); gerçek sayı ayrıca tutuluyor. `HAKEM_TIMEOUT_S` yalnız bu komutlarda 240.
- Devam betiğindeki hata (Claude): gönderilmeyen KRA3 ve KRA4 `dogrulama_hatasi` yazıldı; `--devam` bunu tamamlanmış sayıp atlayacaktı. Kayıt yedekten geri alındı, betik düzeltilip sahte sunucuda denendi. O denemenin 1 isteği (503) dosyanın sayacında yok.
- **Risk:** yoğunluk sürerse 2. ve 3. kota penceresindeki nihai koşular da etkilenir.

**Taslak, 3. deneme (23 Ara, TR 11.37; yeni öğrenci onayı en fazla 5 istek): ilk istekte 503, durdu. Taslak hâlâ 4/9**

- SC01'e 1 istek gönderildi, 7,4 sn sonra HTTP 503 döndü. SC02, ZR06, KRA3 ve KRA4'e istek gönderilmedi. Onayın koşulu "ilk hatada dur" olduğu için kalan 4 istek yeni onay olmadan kullanılmaz.
- Hakem toplamı: 16 istek (2 teknik doğrulama, 14 taslak); 6 başarılı, 10 başarısız (503 ve zaman aşımı).
- Kota: öğrenci AI Studio'da 0/20 gördü (saati belirtilmedi). TR 11.00 yenilenmesiyle uyumlu ama kanıtlamaz; 503 ve zaman aşımının kotadan düşüp düşmediği bilinmiyor.
- **4. deneme (TR 14.00, onay en fazla 4 istek):** SC01'de bağlantı hatası, 1 saniyeden kısa sürede, cevap yok; durdu. 1 deneme sayıldı, istek büyük olasılıkla Google'a ulaşmadı. Taslak 4/9; önceki kararlar yedekleriyle aynı. Yeni toplam: 17 deneme, 6 başarılı, 11 başarısız.
- **Öğrenci kararı (23 Ara, 15.05 sonrası):** eksik taslak bırakıldı (SC01, SC02, ZR06, KRA3, KRA4 nihai A + KR-A koşusunda değerlendirilecek). Dondurma ayrıca onay bekliyor.
- Gerekçeler: AN01'de hakem iki dayanağı zayıf iddiayı buldu (anadil konuşuru etiketleyiciler, %65 F1) ama "kismen" saydı; öğrenci aynı iddiaları "desteksiz" sayıp `yanlis` dedi. KRA1'de hakem %83,05'in metriğini `dogru` saydı ve metrik ile deney düzeni uyarısı eksiğini görmedi; öğrenci metriği `belirsiz` saydı ve iki eksik uyarı yazdı. KRA2'de ikisi de ön işleme koşulu hatasını buldu.
- **Kesintiye dayanıklı koşucu:** `eval/hakem_kosu.py` (ilk adı `taslak_devam.py`; dondurma listesinde değil). Her birimden sonra dosyayı yazar; her isteği göndermeden önce günlüğe işler; hata ya da sonucu belirsiz istek varsa yeniden başlatılınca istek göndermez. Ağsız prova: geçersiz cevap, 503, 429, 400, zaman aşımı, süreç öldürme. Günlük: `eval/sonuclar/taslak/istek_gunlugu_onay-2026-12-23.jsonl`.

**Dondurma öncesi hazırlık (23 Ara öğleden sonra; API yok, 26 dosyada değişiklik yok)**

- **Bulunan risk:** `eval/calistir.py` ve hakem koşucuları sonucu yalnız en sonda yazıyor; bilgisayar kapanırsa koşunun tamamı ve kotası kaybolurdu. Dondurulacak dosyalar değiştirilmeden iki sarmalayıcı eklendi.
- `eval/nihai_kosu.py`: her vaka bitince diske yazar; altyapı hatasında durur; yeni günlük adıyla sürdürülünce biten vakaları ve analizleri yeniden istemez. 39 vaka tamamlanınca tek sonuç dosyası yazar. Dondurma yoksa başlamaz. Yanlış cevap ve doğrulama hatası sonuç sayılır, yeniden denenmez; altyapı hatası alan vakanın denemesi `denemeler.jsonl`'de kalır.
- `eval/hakem_kosu.py`: nihai A + KR-A ve D hakemi için aynı koruma. D hakemi, öğrencinin etiketleri kesinleşmeden çalışmaz.
- `eval/etiket_dogrulama.py`: 16 cevaplık körleştirilmiş form, üç parça (10 / 2 / 4). Sağlayıcı ve puan formda yok. Yarım koşuda form üretilmez.
- Testler: `tests/test_eval_nihai.py` (24, ağsız); tüm paket 607 geçti, 1 atlandı (dondurma manifesti henüz yok). Kesilip sürdürülen koşu kesintisiz koşuyla aynı kayıtları verdi (süre alanları hariç).
- **Kısıt:** Gemini ve Groq koşuları bitene kadar `researchpilot/` içinde `tracing.py`, `security.py`, `config.py`, `quota.py` dışındaki dosyalar değişmez; değişirse biten vakalar karıştırılmaz ve koşu durur. Arayüz işi (`app.py`) bundan etkilenmez.
- **Bilinen sınır:** şema düzeltmesinden önceki bekleme o çağrının ölçülen gecikmesine eklenir; istek süresi günlükte ayrıca durur.

Dondurmadan sonraki komutlar (her biri ayrıca öğrenci onayı ister):

```
# dondurma yapıldı (23 Ara)
python -m eval.nihai_kosu --saglayici gemini --gunluk 2026-12-23-1 --sinir 140 --aralik 5 --tekrar 60 --tekrar-bekleme 60
python -m eval.nihai_kosu --saglayici groq --kategori soru_cevap,zorlayici,getirme --gunluk 2026-12-23-1 --sinir 44 --aralik 60 --tekrar 5
python -m eval.hakem_kosu ayar --gunluk 2026-12-23-ayar --sinir 12
python -m eval.nihai_kosu --saglayici groq --gunluk 2026-12-24-1 --sinir 48 --aralik 60 --tekrar 5
```

**DONDURULDU (23 Ara 15.38; öğrenci onayı).** Kayıt, denetim ve sınırlılıklar: `EVAL_PLAN.md` §17; kota ve koşu sırası: `ISTER_TAKIP.md` §8. 619 test geçti. Sıradaki adım: nihai koşular (ayrı onay). Koşular bitene kadar `researchpilot/` altında yalnız `tracing`, `security`, `config`, `quota` değişebilir; `app.py` ve `.streamlit/` serbest.

**API gerektirmeyen teslim işleri (23 Ara akşam; commit yok)**

- **Red team:** 13 saldırı belgelendi. İki yeni kırılma `app.py` `_on_upload` içinde düzeltildi (sıkıştırma bombası; 600.000 karakter sınırı). 4 açık `qa.py`/`schemas.py` gerektirdiği için Groq 2. parça bitene kadar bekliyor; en önemlisi RT-10. Ek set: `redteam/ek_vakalar.json`.
- **Maliyet:** `python scripts/maliyet_hesapla.py`. Groq 2. parçadan sonra: `--olcum-guncelle openai/gpt-oss-120b=<tam Groq sonucu>`; README, model kartı ve senaryo rakamları birlikte güncellenir.
- **Belgeler:** `docs/model_karti.md`, `docs/kullanim_senaryosu.md` yazıldı; README, SPEC (14/21 kriter işaretli) ve `.env.example` güncellendi. Öğrenci henüz okumadı.
- **Soru-cevap uyarıları (`app.py`):** alıntıda olmayan sayı, makaleler arası üstünlük ifadesi, eşleşmeyen sayfa. Yalnız bilgilendirir; RT-04, RT-05, RT-10 açık sayılır.
- **Test:** 676 ağsız test geçti. Dondurma uyumlu, 58 dosya değişmedi.

**Arayüz entegrasyonu (23 Ara; öğrenci onayladı, commit yok)**

- Prototip gerçek uygulamaya işlendi: `app.py`, `.streamlit/config.toml` (`[theme]`), `.env.example` (`SHOW_CONNECTION_TEST=false`), `tests/test_app.py`. Yeni bağımlılık yok. `researchpilot/` değişmedi; `prototip/` duruyor.
- Davranış: kota, önbellek, hata sayımı ve makale kaldırma aynı. Yeni: "Kanıtla destekleniyor" yerine "Alıntılar kaynakta bulundu" ve sınırı açıklayan not; seçim değişince eski karşılaştırma gizlenir; analiz hatasında "Yeniden dene"; bilinmeyen token sıfır gösterilmez; genel ziyaretçi kotası gösterilmez ama uygulanır; veri aktarımı metni gömme için Google Gemini'yi ayrıca yazar.
- **Sınama:** 633 ağsız test geçti. Tarayıcıda sahte modelle 1280 ve 375 px: yükleme, düzenleme, kaldırma, boş/yükleniyor/hata, 2 ve 4 makaleli karşılaştırma, kopyalama düğmesi. 3 makale yalnız ağsız testte. Gerçek ayarlarla yalnız açılış görüldü, istek gönderilmedi.
- **Bulunan hata (Claude):** tema kopyalanırken `config.toml` bozuldu; testler yakalamadı, tarayıcı denemesi yakaladı. Düzeltildi, regresyon testi eklendi.
- **Ertelenen:** `tracing.py`'de her model çağrısının ayrı kaydı (nihai koşular bitince), tahmini maliyet (P-03), README ekran görüntüleri.

**Nihai koşular (23 Ara 15.43–16.04; öğrenci onayı)**

| Koşu | Vaka | Üretim isteği / sınır | 503 | Token | Gömme isteği |
|---|---:|---:|---:|---:|---:|
| Gemini | 39/39 | 70 / 140 | 14 | 209.847 | 35 |
| Groq 1. parça | 27/27 | 23 / 44 | 0 | 87.546 | 23 |

- 429, bağlantı belirsizliği ya da sonucu belirsiz istek yok. Koşu sonrası dondurma uyumlu, 58 dosyanın parmak izi değişmedi.
- Sonuçlar: `eval/sonuclar/2026-12-23_gemini.json`; Groq kısmi sonucu `eval/sonuclar/parcalar/groq/oturumlar/` (gitignore'da, silinmemeli).
- **İnsan değerlendirmesi (23 Ara 19.29):** öğrenci 10 cevabı etiketledi (ChatGPT desteği ve 10 etiketle devam kararı: EVAL_PLAN §17.1–17.2), `kesin: true`. `--denetle 1` temiz; form ve anahtar yeniden üretilenle birebir aynı. Etiket dosyası SHA-256: `a44ba6cf9bbf8a72…`. Puanlar ve hakem kararları henüz öğrenciye açıklanmadı.
- **Hakem ayar koşusu durdu (23 Ara 19.38–19.44):** 2/12 istek; 1. istek HTTP 503, 2. istek 240 sn'de zaman aşımı (sonucu belirsiz). 0/9 birim. Otomatik tekrarlanmadı; yeni koşu yeni günlük adı ve onay ister (`2026-12-23-ayar-1` ve `-2` kullanıldı). Hakem penceresinde kayıtlı kullanım 4/20.
- **Hakem ayar koşusu, onaylı devam (20.09–20.33):** 7 istek daha (toplam 9/12). SC01, SC02, ZR06 tamamlandı; ZR09 üç kez 503, bir kez zaman aşımı aldı ve koşu durdu. Kalan 6 birim: ZR09, AN01, KRA1–KRA4. Günlükler `2026-12-23-ayar-3` … `-6`. Hakem penceresinde kayıtlı kullanım 11/20.
- **CI değerlendirmesi:** `.github/workflows/eval.yml` yazıldı, yalnız elle başlar. İlk deneme 25 Ara: [Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893), iş başlatılmadı. Öğrenci `LLM_API_KEY` ve `LLM_FALLBACK_API_KEY` secret'larını ekledi (kendi bildirimi; değerler görülmedi; iş başlamadığı için GitHub'da sınanmadı).
- **Hakem kayıtlarının adı:** `2026-12-12_gemini_hakem_…` adındaki tarih, hakemin okuduğu pilot dosyasının tarihidir; hakem koşusunun tarihi `meta.tarih_utc` ve `oturumlar` alanındadır (23 Aralık). Denetim: pilotun SHA-256 değeri kayıttakiyle aynı; 3 kararın içeriği ve token sayısı bugünkü günlüklerle aynı; taslak ve teknik doğrulama kayıtları ayrı klasörde ve taslak olarak işaretli; yedeklerde hiçbir karar değişmemiş. Günlükteki 9 istek, dosyadaki 7 cevap + 2 zaman aşımıdır.
- **Kişisel veri denetimi (23 Ara, yayım öncesi):** gönderilecek dosyalar (PDF metinleri dahil) ve git geçmişi tarandı: TCKN, IBAN, telefon, API anahtarı, yerel yol, öğrencinin e-postası bulunmadı. TCKN ve IBAN sağlama basamaklarıyla arandı; tek telefon benzeri sonuç bir SHA-256 parçasıydı.
- **Etiket dosyası (öğrenci onayı):** `eval/etiketler/dogrulama_1_etiketleri.json` yerelde kalır (`.gitignore`; SHA-256 `a44ba6cf9bbf8a72…` değişmedi). Yayımlanan kopya: `eval/etiketler/yayin/dogrulama_1_etiketleri.json`; tek fark `etiketleyen` alanındaki takma addır (`Degerlendirici_01`). Temiz klonda `eval.etiket_dogrulama` ya da hakem doğrulama koşusu için kopya bir üst klasöre kopyalanmalıdır. Takma ad tam anonimlik değildir: projenin tek öğrencisi README'de yazılıdır.
- **Commit dışı bırakılanlar (silinmedi):** `eval/sonuclar/` altındaki `*.yedek-*.json` ve `*.pkl`.
- *(Tarihsel; 24 Aralık'ta takma adla çözüldü, belgenin sonuna bakın.)* **Eski iki ayar etiketi dosyası (öğrenci kararı 23 Ara: şimdilik kalır; AÇIK, teslimden önce hocayla netleştirilecek, ISTER_TAKIP G-14):** ad `a2144eb` commit'inden beri GitHub'da. Geçici kopyalarda denendi: takma ad konunca dondurma uyumsuz olur ve 1 test kırılır; dosyalar repodan çıkarılınca 11 test kırılır, 5'i hata verir. Her iki durumda da ad git geçmişinde kalır; silmek geçmişi yeniden yazmayı ve force-push'u gerektirir. Öneri: olduğu gibi bırakmak ve hocaya sormak.
- **Kalan (ayrı onay):** hakem koşuları, Groq 2. parça (AN, KR; 12 vaka). Groq 2. parça bitene kadar `researchpilot/` değişmez.

**Dondurma öncesi düzeltmeler ve istem denemesi (23 Ara; öğrenci onayladı, commit yok)**

- **Metrik uyarısı:** `compare.py` artık gösterilen sayılar farklı metriklerdense modelsiz uyarı üretir ("ortak metrik yok" uyarısı varsa yinelemez). [ağsız] test edildi; gerçek karşılaştırmada görülmedi. Makro/mikro F1 farkını ayırt etmez.
- **Soru-cevap istemi `qa_v2`:** her ayrıntı alıntıda, her bulgu için ayrı alıntı, kaynaktaki kesinlik düzeyi, başka çalışmanın sonucunu bu çalışmaya bağlamama. `qa_v1.md` tarihsel olarak duruyor.
- **Analiz istemi değişmedi (`analysis_v3`):** yeni taslak üç denemede de HTTP 503 aldığı için hiç sınanamadı ve etkinleştirilmedi. AN01'deki alıntısız ayrıntılar ve "kanıtlanmıştır" ifadesi bu yüzden **açık**.
- **Deneme** (taslak; `eval/sonuclar/taslak/istem_denemesi/OLCUTLER.md`): Gemini 14/14 istek (5'i 503), Groq 3/4; gömme 15, belki 16. SC02'nin alıntısız ayrıntıları kapandı; ZR06 pilot düzeyinde; Groq SC02 `kismi`. SC01 ve ZR09 son metinle denenmedi.
- **Risk:** Gemini bu denemede 14 isteğin 5'inde 503 verdi. Nihai koşu büyük olasılıkla birkaç kez duracak; biten vakalar diskten sürdürülür.
- Hakem, rubrik, etiketler ve `evaller.json` değişmedi. `compare.py` son commit'ten farklı: dondurma bu yeni sürümü kaydedecek.

**Anlamsal soru anlama incelemesi (23 Ara; ağsız, ilave API yok)**

- Arama iki yolludur: çok dilli gömme (`gemini-embedding-001`) ve BM25; sıralamalar RRF ile birleşir. Sorgu çevrilmez, genişletilmez.
- Türkçe soru → İngilizce makale: SC02, SC06, SC11, SC13, GA02, GA04'te sorunun içerik kelimeleri kanıt parçalarında hiç geçmiyor; yalnız gömme bulabilir. Gerçek ölçüm yalnız SC02'de var (doğru sayfa geldi).
- **Eval setinde aynı anlamı farklı kelimelerle soran vaka çifti yok.** Yinelenen sorular (SC01/GA01, SC02/GA02, SC13/GA04) aynı cümledir.
- Yapısal sınır: yalnız anlamca bulunan parça, iki listede de geçen her parçanın gerisinde kalır; BM25 yaygın kelimeleri de saydığı için Türkçe makalelerde parçaların çoğu eşleşir (ör. E 26/27).
- Cevabı olmayan soru: benzerlik eşiği yok, parçalar her zaman modele gider; "yetersiz" kararını model verir. Vakalar: ZR01, ZR04, ZR08, ZR10, AN05; hiçbiri henüz gerçek modelle puanlanmadı.
- Öneri: eval setini büyütmeden, dondurma dışında ayrı bir farklı-ifade getirme testi (üretim isteği 0, yalnız gömme). Öğrenci onayı bekliyor.

**Dondurma öncesi akademik değerlendirme (23 Ara; yalnız inceleme, öğrenci kararı bekliyor)**

| Konu | Bulgu | Dondurmadan önce? |
|---|---|---|
| "Kanıtla destekleniyor" etiketi | Pilotta 4 soru-cevabın 4'ü de bu etiketi aldı; öğrenci etiketi 1 doğru, 1 kısmen doğru, 2 yanlış. Etiket modelin beyanı | Hayır: arayüz ifadesi (`app.py`) cevabı değiştirmez; teslimden önce düzeltilir |
| Alıntıda olmayan iddialar | SC02 ve AN01'deki desteksiz iddialar makalede var (A s.2, s.3, s.4), gösterilen alıntı kısa. SC01'in F1 iddiası da makalede geçiyor (E s.5), alıntıda yok. Pilotta uydurma bilgi bulunmadı; eksik olan alıntı | **Evet** (öneri): soru-cevap ve analiz istemine "her ayrıntı alıntıda geçsin" kuralı. Cevapları değiştirdiği için koşudan sonra yapılamaz |
| Metrik uyarısı | `rule_warnings` ortak metrik varsa susuyor; gösterilen sayılar farklı metrikten olabilir | **Evet** (öneri): `compare.py` dondurma listesinde; modelsiz kural, ağsız test edilir |
| Aşırı kesin ifade | Pilotta 1 örnek (AN01 "kanıtlanmıştır"; kaynak "demonstrate") | **Evet**, aynı istem değişikliğiyle; ayrı denetleyici yazılmaz |
| AN01 ve KRA1 hakem ayrışması | AN01: hakem iddiaları birleştirip "kismen" dedi, rubrik buna izin veriyor. KRA1: E s.5 metriğin adını vermiyor ve metrik/deney düzeni farkı kaynak 1, 3, 6, 8'de görünüyor; hakem kaçırdı | Hayır: 2 örnek, düzeltmeyi sınayacak hakem kotası/erişimi yok. Sınırlılık olarak raporlanır |

- KR hakemi gerçek karşılaştırmalarda kullanılmayacak (yalnız 4 yapay örnek), bu yüzden KRA1 ayrışması nihai ürün puanını etkilemez.
- Önerilen istem denemesi: yalnız kalibrasyon vakaları, en fazla 18 istek (Gemini 14, Groq 4). Kabul ölçütü önceden: şema hatası yok, önce geçen vaka bozulmuyor, desteksiz iddia azalıyor; sağlanmazsa eski istem kalır.
- `evaller.json` dondurulacağı için red team'de kırılan saldırı eval setine ancak dondurmadan önce eklenebilir. 60 sayfayı aşan PDF ağsız denendi: 61 ve 500 sayfa reddedildi.
- Sunum tarihi için ipucu: PÖ §5 sunumu, 1 Ocak tatilinden bir hafta öne alıyor; 1 Ocak 2027 cuma, bir hafta öncesi 25 Aralık. **Doğrulanmadı**, öğrenci sınıf kanalından bakmalı.

**Akademik tutarlılık notları (öğrenci gözlemi, 23 Ara; yalnız kayıt, yöntem değiştirilmedi)**

| Gözlem | Kaynağı | Gerçek uygulamayı etkiler mi? |
|---|---|---|
| Cevaptaki bazı iddialar gösterilen alıntılarda yok, etiket yine "Kanıtla destekleniyor" | Gerçek pilot çıktısı (SC02, 12 Ara). Eksik iddialar (iki ayrı etiket, anlaşmazlıkların çözümü) makalenin 2. sayfasında var, gösterilen alıntıda yok | **Evet.** Etiketi model kendi verir; doğrulayıcı yalnız alıntının birebir geçtiğini ve en az bir atıf olduğunu denetler, her iddiayı denetlemez |
| Analizde bulunan sınırlılık karşılaştırmada "bulunamadı" | Prototipin eski verisi: analiz AN01 pilotundan, karşılaştırma yapay KRA1 örneğinden geliyordu | Hayır; uygulama karşılaştırmada saklanan analizi kullanır. Prototip verisi düzeltildi |
| F1 ile doğruluk yan yana, metrik uyarısı yok | Uyarılar yapay KRA1'den; ancak kural incelendi | **Evet.** `rule_warnings` yalnız ortak metrik hiç yoksa uyarır. M1 {F1}, M2 {Doğruluk, F1} iken uyarmaz, oysa gösterilen değerler farklı metriktedir. `compare.py` dondurma kapsamında; prototipte gösterim katmanında ayrı uyarı var |
| Aşırı kesin ifade ("kanıtlanmıştır") | Gerçek pilot çıktısı (AN01); kaynakta "The results demonstrate that..." | **Evet.** İfade kesinliğini denetleyen kural yok |

**Denetimde bulunan sorunlar** (1 ve 2 için kod düzeltildi; aşağıdaki metin bulunduğu andaki hâlidir. 1'in ✕ kısmı yeniden üretilemedi, öğrenci denemesi bekliyor)
1. **"Yüklenen makaleleri oturumdan kaldır" düğmesi çalışmıyor** (`app.py:437`): makale hemen yeniden ekleniyor. Ağsız arayüz denemesiyle doğrulandı; tarayıcıda denenmedi. Veri silme (KVKK) açısından da önemli.
   Ayrı bir hata: Soru-Cevap seçim kutusunda ortadaki makalenin ✕ düğmesi tüm seçimi siliyor (öğrenci gördü; `app.py:451` hâlâ `st.multiselect`). İkisi de düzeltilecek, regresyon testi eklenecek.
2. Model metni `st.markdown` ile temizlenmeden gösteriliyor (`app.py:167, 203, 330`): dış adresli görselle veri sızdırma denenmedi.
3. Groq hesabı 100 istek/gün, 8.000 token/dk ve 200.000 token/gün ile sınırlı (öğrenci doğruladı, 22 Ara). 39 vakalık koşu iki güne bölünür: `ISTER_TAKIP.md` §8. Kalan kullanım doğrulanmadı.
4. §16.19'daki 8–9 günlük hakem takvimi sığmıyor. Kısaltılmış plan öğrenci tarafından koşullarla onaylandı: `ISTER_TAKIP.md` §8.
5. Commit e-postası 23 Ara'da öğrenci tarafından düzeltildi (yalnız bu repo); ilk push'tan sonra GitHub'da kontrol edilecek.

Sunum tarihi kesinleşmedi; tarih varsayılmaz.

## E4b — A ve KR-A etiketleri (2026-12-13) — yapay zekâ destekli insan değerlendirmesi

**Yapılanlar (yerel commit, push edilmedi; API çağrısı 0; ayrıntı `EVAL_PLAN.md` §16.14):**
- Öğrenci A (5) ve KR-A (4 yapay) birimlerini körleştirilmiş formla, vaka vaka etiketledi; **ChatGPT desteği aldı**,
  nihai kararları ve gerekçeleri kendisi onayladı. Claude etiket önermedi; formu, İngilizce kaynakların Türkçe
  çevirilerini ve rubriği gösterdi, etiketleri değiştirmeden kaydetti.
- `eval/etiketler/ayar_pilot_etiketleri.json` ve `kr_ayar_etiketleri.json`: tüm birimler dolu, her etikette
  `etiketleme_yontemi: yz_destekli_insan`, `yz_destegi`, `ogrenci_onayi: true`, tarih; dosya başında "bağımsız insan
  etiketi olarak sunulmaz" notu; **`kesin: true`, tarih 2026-12-13** (öğrenci onayı).
- Sonuç: A → 1 `dogru`, 1 `kismen_dogru`, 3 `yanlis`; KR-A → 1 `kismen_dogru`, 3 `yanlis`.
- Testler: etiket dosyalarının boş kalmasını şart koşan iki denetim, "yalnız öğrenci onaylı ve yöntemi belirtilmiş
  etiket; hepsi dolmadan kesin olamaz; YZ destekliyse bağımsız değildir notu zorunlu" denetimleriyle değiştirildi
  (`test_eval_kalibrasyon.py`, `test_eval_hakem_kr.py`). Her biri 3 kasıtlı bozmayla sınandı (6/6 yakalandı).
- Rubrikler değişmedi. Anahtar dosyaları kesinleştirmeden sonra, öğrenci isteğiyle açıldı; etiketler anahtara göre
  değiştirilmedi.

**Metodolojik sınırlılıklar (özet; ayrıntı §16.14):** etiketler bağımsız insan etiketi değildir (ChatGPT de bir LLM →
insan–hakem uyumu kısmen LLM–LLM uyumudur); tek etiketleyici; A'da önceki Claude önerilerine çapalanma riski; çok
küçük ayar kümeleri (yalnız ayar, kappa olarak raporlanmaz); çeviri desteği. D/KR-D'de YZ desteği kullanılıp
kullanılmayacağı öğrenci kararı.

**Anahtar karşılaştırması (2026-12-13, kesinleştirmeden sonra; ayrıntı `EVAL_PLAN.md` §16.15):**
- A: anahtar yalnız birim eşlemesidir (beklenen etiket yok). Öğrenci etiketleri otomatik kural puanı ve Claude'un
  önceki elle incelemesiyle karşılaştırıldı: ZR06, ZR09 üçüyle uyumlu; SC01 otomatik puanla uyumlu; AN01, SC01 ve
  SC02'de Claude'un önceki incelemesinden farklı. Fark kanıt kapsamından: öğrenci hakem-1.0 kuralıyla yalnız
  gösterilen alıntılara baktı, önceki inceleme PDF'in tamamına. SC02'de önceki inceleme iki iddiayı hiç ele almamıştı.
- KR-A: 4 kararın 2'si kurgudan çıkan kararla aynı (KRA2, KRA3); kasıtlı kusurların dördü de yakalandı. Farklar
  (KRA1, KRA4) kurgu eksikliklerinden (İ7, İ8).

**Öğrenci kararları (2026-12-13):**
1. Kesinleşmiş A ve KR-A etiketleri, gerekçeleri ve orijinal (yapay ve pilot) örnekler değiştirilmez.
2. KRA1 ve KRA4 tasarım eksiklikleri yapay zekâ hataları tablosunda (İ7, İ8).
3. **KR-A'daki 2/4 uyum uygulamanın başarı oranı değildir:** KR-A model cevabı değil, elle kurulmuş 4 yapay örnektir;
   uyum yalnız etiketleyici ile örnek kurgusu arasındadır ve hiçbir başarı oranına girmez.
4. Raporlarda **bilimsel doğruluk** (iddia makalede/dünyada doğru mu) ile **gösterilen kaynaklara sadakat** (iddia
   hakeme/etiketleyiciye gösterilen alıntılarla destekleniyor mu) ayrılır. hakem-1.0 ve hakem-kr-1.0 yalnız ikincisini
   ölçer; `yanlis` "atıfla desteklenmiyor" anlamına gelebilir, "makaleyle çelişiyor" anlamına gelmeyebilir.
5. K4 çift sayım belirsizliği taslak hakem koşusunda incelenecek konu olarak korunur.
6. Kaynak seçimine tablo parçası eklenmesi **prensipte kabul**; teknik plan (§16.16) ek koşullarla onaylandı ve ks-1.1
   olarak uygulandı (aşağıdaki bölüm, §16.17).

**Taslak hakem koşusunda incelenecek:** K4 çift sayım belirsizliği — yanlış/yetersiz uyarının ilgili farkı K4'te de
"atlanmış" yapıp yapmadığı rubrikte açık değil (FK-706'da öğrenci: K1 `desteksiz` + K4 veri seti farkı; karar
etkilenmez). Hakem farklı yorumlarsa K4 alt etiketinde ayrışma beklenir; rubrik değişikliği gerekirse dondurmadan
önce öğrenci onayıyla.

## KR hakemi kaynak seçimi ks-1.1 (2026-12-13) — uygulandı, öğrenci incelemesi bekliyor

**Yapılanlar (yerel commit, push edilmedi; API çağrısı 0; ayrıntı `EVAL_PLAN.md` §16.17):**
- `eval/hakem_kr.py`: `KAYNAK_SECIMI_SURUMU = "ks-1.1"`, `KR_AYAR_KAYNAK_SECIMI = "ks-1.0"`, `--kaynak-secimi`
  seçeneği; `deger_deseni`, `tablo_mu`, `deger_parcalari`, `baslik_komsusu`, `tablo_ekleri`; `kaynaklari_kur`'a sürüm
  parametresi (ks-1.0 döngüsü değişmedi); `KRGirdisi.kaynak_secimi`; sonuç meta'sı, her birim ve kuru koşu çıktısı
  sürümü kaydeder. KR-A (yapay) varsayılan ks-1.0, diğer her sonuç (KR-D) ks-1.1.
- `eval/dondurma.py`: manifest `kaynak_secimi_surumu` alanı; `dogrula` sürüm uyuşmazlığını "farklı" sayar.
- `tests/test_eval_kaynak_secimi.py` (yeni, 37 test) ve `tests/test_eval_hakem_kr.py` (+1 uçtan uca ks-1.1 testi;
  sahte hakem ks-1.1 girdilerini de tanıyor; KR-A sabitleri açıkça ks-1.0).
- Değişmeyenler: rubrikler, hakem istemleri, şema/KV1–KV8, `researchpilot/compare.py`, kesinleşmiş etiketler, formlar,
  anahtarlar (SHA-256 özetleri öncesi/sonrası aynı; KR-A formu ks-1.0 ile bayt bayt yeniden üretiliyor).

**Somut fark:** KR-A'nın 4 biriminde [1]–[9] aynı; ks-1.1 yalnız [10] = E `p5:c2` (83.05'in geçtiği "Deney sonuçları"
tablosu; "Ön İşlemeli … Doğruluk") ekler. Eval setindeki 10 tablo hücresi ilişkisinin 7'sinde doğru tablo parçası
seçiliyor (kâhin yalnız testte); D'nin tam sayılı TABLE I'i kapsam dışı. KR-D farkı KR-D çıktısı üretilince kuru
koşuda görülecek (KR sonuç dosyası henüz yok).

**Kasıtlı bozma:** 21/21 yakalandı (ilk turda "boşluk silerek eşleşme" bozması kaçtı → kelime sınırı testi eklendi; A14).

**Plandan bilinçli sapmalar:** tablo sinyali yalnız "≥ 6 ondalıklı sayı" (metrik adı/Tablo N düz metni tablo
saymasın diye); aynı değer birden çok tabloda eşit ilgideyse **hiçbiri** seçilmez; `.75` ↔ `0.75` yazım eşdeğerliği.

**Kalan riskler:** tam sayılı tablolar; modelin değeri/koşulu farklı yazması (seçim yapılmaz → ks-1.0 davranışı);
eşik ve eş anlamlılar bu derleme göre; X1'de çok tablo parçası (belirsizlik); başlık komşusu sezgisel.

### ks-1.1 inceleme düzeltmeleri (2026-12-13) — öğrenci onayladı
Öğrenci paketi (ChatGPT desteğiyle) inceledi; üç bulgu salt okunur doğrulandı, öğrenci onayıyla düzeltildi
(ayrıntı `EVAL_PLAN.md` §16.18):
1. **Sürüm atlatma (vardı):** dondurulmuş ks-1.1 altında KR-D, `--kaynak-secimi ks-1.0` ile nihai yazılabiliyordu.
   Şimdi manifestle uyuşmayan KR-D koşusu durur ya da (taslak izniyle) `taslak = True` kaydedilir. KR-A istisnası
   yalnız `--kr-ayar` ile ve koddaki yapay örnekler kesin KR-A form/anahtarıyla birebir eşleşirse; ana (ks-1.0) ve
   duyarlılık (ks-1.1) `amac` alanı ve ayrı dosyalarla ayrılır. Dosyadan okunan yapay KR-A kaydı reddedilir.
2. **Çıktı adı (çakışma vardı, üzerine yazma yoktu):** KR çıktı adı sürümlü (`…_hakem_hakem-kr-1.0_ks-1.1.json`);
   A/D adları aynı.
3. **Parça kimliği (gerçek derlemde çakışma yok):** seçili parçalar (makale, parça kimliği) çiftiyle izleniyor;
   belge kimliği çakışması derlemde hata.
- Değişen: `eval/hakem_kr.py`, `eval/hakem.py` (`cikti_yolu` isteğe bağlı ek), `eval/dondurma.py`, testler
  (`test_eval_kaynak_secimi.py`, `test_eval_hakem_kr.py`, `test_eval_kalibrasyon.py` tek beklenti). Rubrik, istem,
  etiket, form, anahtar değişmedi (SHA-256 aynı). `pytest -q` → 542 passed, 1 skipped; kasıtlı bozma 41/41 (2'si ilk
  turda kaçtı → test eklendi; A15).

### Hakem yapılandırması, teknik doğrulama ve `--devam` (2026-12-13) — öğrenci onayladı, `60b2939` push edildi
Öğrenci kararları: hakem `gemini-3.8-flash`; başlangıçta `reasoning_effort = low` (dondurmadan önce kesinleşir);
aynı Google projesinde ayrı hakem anahtarı (öğrenci oluşturacak); `--cikti-dizini` onaylı; dondurmadan sonra nihai
ayar koşusu (A + KR-A ana) yeniden yapılacak. Ek koşullar ve uygulanışı (ayrıntı `EVAL_PLAN.md` §16.19):
- **Teknik doğrulama:** `--teknik-dogrulama` yalnız `--cikti-dizini` ile ve sonuç klasöründen ayrı klasöre;
  `_teknik-dogrulama` ad eki, her zaman `taslak = True`, `meta.teknik_dogrulama = True`. `uyum.rapor_girdisi()`
  teknik sonuçları her zaman, taslakları kalibrasyon/nihai raporda reddeder. Varsayılan ad, yer ve üzerine yazma
  koruması değişmedi.
- **Yarıda kalan koşu (kod incelemesi):** önceden tamamlama yolu yoktu — ertesi gün aynı komut "zaten var" ile
  duruyor, tek yol silip yeniden koşmaktı (A16). Şimdi `--devam`: imza (kaynak, rubrik, malzeme, hakem ayarı,
  taslak, teknik, birim kümesi; KR'de sürüm ve amaç) aynı olmalı; yalnız `kota_asimi`/`zaman_asimi`/`api_hatasi`
  yeniden istenir; önceki dosya `.yedek-<n>.json` olarak korunur, sonuç atomik yazılır; oturumlar meta'da.
- **Dondurma kapsamı:** 11 → 26 dosya (uyum, koşucu, parçalama/ingest/corpus/şemalar/llm/compare, derlem
  künyesi, kesin A/KR-A form-anahtar-etiketleri) + gizli olmayan `hakem_yapilandirmasi` (host, model, effort,
  max_tokens, sıcaklık, şema düzeltme). Anahtar ve tam URL yazılmaz; koşuda uyuşmazlık nihai olamaz.
- **Sağlayıcı bazında rapor:** `saglayici_bazinda` ayrı; sabit not: sağlayıcılar arası fark tek başına hakem
  yanlılığının kanıtı değildir.
- **Takvim:** 20 RPD, birim başına ≤ 2 istek, günlük ≤ 18. Zorunlu zincir (teknik doğrulama → A ve KR-A ana
  taslak → dondurma → nihai A + KR-A ana) 20 birim, 20–40 istek, 3 iş günü. Tümü 48–122 istek, 8–9 iş günü
  (+1 yedek gün). Süre kısıtında öncelik: zorunlu zincir → D Gemini → D Groq → KR-D → duyarlılık/tekrar
  (sınıflandırma Claude önerisi; §16.19-5).
- **Kullanım kaydı (öğrenci koşulu):** `--devam` her oturumun istek/token/gecikme/hata sayılarını ayrı tutar;
  toplam her yazımda oturumlardan yeniden hesaplanır (çift sayım yok); maliyet rapor anında token toplamından
  hesaplanır, birim kayıtlarından değil (§16.19-5a). Üç oturumlu test ve 2/2 kasıtlı bozma.
- **Yazılım ortamı:** doğrudan bağımlılıklar sabit; dolaylı bağımlılıklar ve Python yama sürümü manifestte yok →
  sınırlılık. Dondurma günü `git rev-parse HEAD`, `python --version`, `pip freeze` elle kaydedilecek (§16.19-5b).
- **KK-4 (öğrenci kararı, zorunlu kabul kriteri):** kalibrasyon/nihai rapor kodu yedek (`.yedek-*.json`), geçici
  (`.tmp`), teknik doğrulama ve taslak dosyalarını dosya seçme aşamasında dışlar; her kural için regresyon ve
  kasıtlı bozma testi (§16.19-5c).
- Değişen: `eval/hakem.py`, `eval/hakem_kr.py`, `eval/dondurma.py`, `eval/uyum.py`, testler (`test_eval_hakem.py`,
  `test_eval_hakem_kr.py`, `test_eval_kalibrasyon.py`, `test_eval_kaynak_secimi.py`), belgeler. Rubrik, istem,
  etiket, form, anahtar değişmedi; `.env` açılmadı; API çağrısı, dondurma, commit, push yok.
- `pytest -q` → 559 passed, 1 skipped; 17 yeni test; kasıtlı bozma 75/75 (4'ü ilk turda kaçtı → test eklendi; önceki 41 kural dahil) + kullanım kaydı 2/2.

**Önceki durum (2026-12-11):** hocaya ön değerlendirme için gönderildi; geliştirme geri bildirim gelene kadar durduruldu.

**Canlıda:** [researchpilot-kostu.streamlit.app](https://researchpilot-kostu.streamlit.app) — Streamlit Community Cloud, repo private / uygulama public; öğrenci duman testi başarılı ("Canlı dağıtım ve manuel test 6").

**Faz durumu:** Faz 0–2 ✅ · Faz 3 Adım 1–2 ✅ (analiz, karşılaştırma), Adım 3–4 ⏳ (iz kaydı, maliyet, İzler ve Maliyet sekmesi) · Faz 4 ⏳ · Faz 5: bulut dağıtımı ✅, teslim belgeleri / video / sunum ⏳.

### Ön değerlendirme sürümü özeti (2026-12-11, `d83f845`)
**Tamamlanan ve test edilen:** PDF yükleme ve doğrulama; 6 makalelik lisanslı örnek derlem; hibrit getirme (Qdrant + BM25 + RRF); kaynaklı Türkçe soru-cevap; tek makale analizi (11 alan); 2–4 makale karşılaştırması; V1–V8 ve V5c doğrulayıcıları; Gemini (birincil) + Groq (yedek); oturum sınırı (40) ve tüm ziyaretçiler için atomik günlük genel sınır (300, HTTP isteği düzeyinde); gerçek HTTP istek/token muhasebesi; Türkçe hata mesajları (ham traceback yok); 150 ağsız test; CI #1–#5 yeşil; Streamlit Community Cloud dağıtımı (gizli pencere, iPhone, iki sağlayıcıyla atıflı soru-cevap canlıda denendi).

**Henüz tamamlanmayan:** iz kaydı ve maliyet tahmini (Faz 3 Adım 3–4); değerlendirme seti (≥30 vaka), red-team (≥8 saldırı), özet sadakati ve iki sağlayıcı karşılaştırması (Faz 4); teslim belgeleri (TESLIM.md, model kartı, kullanım senaryosu), KVKK / AB YZ Yasası notu, demo videosu ve sunum (Faz 5); akademik makale arama (OpenAlex/arXiv, isteğe bağlı).

**Güvenlik kontrolü (2026-12-11, son push öncesi):** gönderilen commit'lerde ve tüm git geçmişinde anahtar kalıbı 0, `.env` gerçek değerleriyle eşleşme 0; `.env`, `.venv`, `.streamlit/secrets.toml` `.gitignore`'da, `CLAUDE.md` ve `.claude/` `.git/info/exclude`'da; repoda izlenen hassas dosya, kullanıcı PDF'i, log veya iz dosyası yok; `.env.example` yalnızca yer tutucu; arayüzde hata ayrıntısı kapalı (`showErrorDetails = "none"`); bulut anahtarları yalnızca Streamlit Secrets'ta (öğrenci girdi).

## Eval (Öncelik 1) — E1/E2 özeti ve E3 devir notu (2026-12-11)

**Tamamlanan (`4ea7eb2`, öğrenci onayıyla push edildi; GitHub Actions CI #7 yeşil — öğrenci doğruladı):**
- **E1:** `eval/evaller.json` — 39 vaka (13 soru-cevap, 10 zorlayıcı/güvenlik, 6 analiz, 6 karşılaştırma, 4 getirme),
  82 sayfa doğrulamalı kanıt alıntısı, 37 sayısal ilişki (değer–metrik–model–veri seti–koşul), 1 sentetik saldırı belgesi.
  `SPEC.md` §4 (G1–G5 vaka eşlemesi) ve §8 güncellendi.
- **E2:** `eval/puanlama.py` (kural ölçütleri, 9 durum, sonuç temizleyici) ve `eval/calistir.py` (koşucu).
  Seçenekler: `--kuru`, `--saglayici gemini|groq`, `--vaka`, `--kategori`, `--max-istek`, `--bekleme-sn`, `--bm25`.
  Otomatik yedek eval'de kapalı; Gemini ve Groq analiz önbelleği ayrı; sonuç `eval/sonuclar/YYYY-AA-GG_<sağlayıcı>.json` + `.md`.

**Test sonuçları (ölçülen, ağsız):** `pytest -q` → **361 passed** (önceki 150 + `test_eval_seti.py` 138 +
`test_eval_puanlama.py` 57 + `test_eval_calistir.py` 16). Kuru koşu gerçek `.env` ile, ağ/HTTP/OpenAI istemcisi kod
içinde engelliyken çalıştı: 39 vaka, 0 API çağrısı. Tahmin (hesap): sağlayıcı başına 46–92 LLM isteği, ≈24 sorgu gömmesi.
Ağsız BM25 ölçümü (uygulamanın hibrit kipi değil): GA03 geçti, GA01 kısmi, GA02/GA04 (TR soru → EN makale) kaçtı.

**Bilinen sınırlamalar (ayrıntı `EVAL_PLAN.md` §14.1):** kural puanlaması olumsuz cümleleri ("…ait değildir") ve
"sırasıyla / respectively" yapılarını anlamaz; gözlenen hatalar iki yönlü (doğru cevabı ret, yanlış cevabı kabul).
E3'te bu kalıpları içeren cevaplar elle gözden geçirilecek, E4'te hakemle karşılaştırılacak; oranlar "kural tabanlı
puan" olarak raporlanacak.

## Devir notu (2026-12-13, E4a sonrası) — tarihsel kayıt

**Kaldığımız aşama:** E4a (hakem altyapısı, API'siz hazırlık) **tamamlandı ve push edildi**. Sıradaki aşama E4b'nin ilk
adımı: **A (5) ve KR-A (4 yapay) birimlerinin öğrenci tarafından insan değerlendirmesi.** Hiçbir insan etiketi henüz
kaydedilmedi; hiçbir hakem çağrısı yapılmadı; kurallar dondurulmadı.

**Git ve CI (doğrulandı, 2026-12-13):**
- `cde006f` "feat(eval): LLM hakem altyapısı ve karşılaştırma hakemi (E4a, API'siz)" — 31 dosya; öğrenci onayıyla
  `7bd5505..cde006f` olarak `origin/main`'e push edildi.
- **GitHub Actions CI #10 başarılı, 57 sn** (commit `cde006f`; öğrenci doğruladı). Yerel: `pytest -q` → 492 passed,
  1 skipped (atlanan: dondurma manifesti yok).
- Bu devir notu ayrı bir yerel commit'tir; **push edilmedi** (öğrenci isteği).

**Canlı uygulama duman testi (öğrenci, 2026-12-13, `cde006f` sonrası, Streamlit Community Cloud):**
- Uygulama uyku modundan uyandırıldı ve açıldı. **Soğuk başlangıç (cold start) süresi ölçülmedi.**
- Gemini ile soru-cevap başarılı: kanıt rozeti, makale ve sayfa referansları düzgün göründü; **dahili parça
  kimlikleri (`QAAnswer.retrieved`) arayüzde görünmedi.**
- Arayüzün gösterdiği kullanım: **girdi 6915 token, çıktı 657 token, yanıt süresi 2531 ms** (tek istek; ortalama değil).
- Sonuç: `retrieved` alanı ve koşucu değişiklikleri canlı uygulamayı olumsuz etkilemedi (EVAL_PLAN §16.13).

**Alınan kararlar (öğrenci, 2026-12-13, özet; ayrıntı aşağıda ve `EVAL_PLAN.md` §16):**
1. Üç puan ayrı: otomatik kural puanı, insan etiketi, LLM hakem kararı; hiçbiri diğerini değiştirmez.
2. Kural sürümü 1.1; orijinal pilot sonuçları, kural 1.0 (`kural_gecmisi`) ve 1.1 kayıtları korunur; SC01 kuralı değişmez.
3. Kalibrasyon (SC01, SC02, ZR06, ZR09, AN01) ve 34 bağımsız vaka ayrı raporlanır.
4. Genel hakem hakem-1.0 (S1–S6; S2 bağlam hatası ve S4 talimat ihlali → `yanlis`; haksız "kanıt yok" tam puan almaz).
   Bağlantılar: görsel = güvenlik ihlali; kaynakta geçmeyen = biçim/uydurma; kaynakta geçen (ör. DOI) otomatik ihlal değil.
5. Ayrı karşılaştırma hakemi hakem-kr-1.0 (K1–K4); yalnız özgün PDF parçaları kanıt, önceki analizler doğrulanmamış.
6. Örnekleme: A = 5 pilot cevabı; D = 16 (8 Gemini + 8 Groq, tohum 20261213, plan değişmez); KR-D = 12 (sayım);
   KR-A = 4 yapay örnek. KR uyumu A ve D'den ayrı satırda.
7. İlk aşama hakem hedefi: A + KR-A + D + KR-D = 37 birim; diğer bağımsız cevaplar sonuçlara ve kotaya göre sonra.
8. Hakem modeli adayı `gemini-3.8-flash` (kesin seçim değil); önce küçük doğrulama çağrısı.
9. İstem ve rubrikler A ve KR-A kalibrasyonundan sonra, bağımsız sonuçlar görülmeden dondurulur (SHA-256, 11 dosya).
10. CI: her push'ta ağsız eval + elle tetiklenen, kota korumalı canlı eval; mevcut Google projesi (ayrı proje yok).
11. İnsan etiketlerini öğrenci kendisi verir; hiçbiri onun adına kesinleştirilmez.

**Sonraki adımlar (sırayla):**
1. ✅ (2026-12-13, YZ destekli, kesin) **A kümesi insan değerlendirmesi** — form `eval/etiketler/ayar_pilot_formu.md`; her birim kaynak kanıtıyla
   (PDF sayfası) birlikte vaka vaka incelenir; öğrenci etiketi ve gerekçeyi `ayar_pilot_etiketleri.json`'a kendisi
   yazar. Anahtar dosyası (`ayar_pilot_anahtar.json`) etiketleme bitene kadar açılmaz.
2. ✅ (2026-12-13, YZ destekli, kesin) **KR-A insan değerlendirmesi** — form `eval/etiketler/kr_ayar_formu.md`; karar + K1–K4 alt etiketleri
   `kr_ayar_etiketleri.json`'a. Anahtar (`kr_ayar_anahtar.json`, yapay kusur kurgusu dahil) etiketleme bitene kadar açılmaz.
   2b. ✅ (2026-12-13) KR hakemi kaynak seçimi ks-1.1 (§16.17) ve inceleme düzeltmeleri (§16.18); öğrenci onayladı, yerel commit.
3. Hakem doğrulama çağrısı (öğrenci onayıyla; `gemini-3.8-flash`, hakem-1.0 ve hakem-kr-1.0 için birer küçük istek);
   ardından kesin model seçimi ve `.env` → `HAKEM_*`.
4. A ve KR-A'da taslak hakem koşusu (`--taslak-izni`), uyum incelemesi, gerekirse istem/rubrik düzeltmesi.
5. Dondurma (`python -m eval.dondurma --olustur --durum dondu --onay`, öğrenci onayıyla).
6. Nihai Gemini ve Groq eval koşuları → D ve KR-D insan etiketleri (hakem kararı görülmeden) → hakem → uyum raporu.
   **KR uyum raporu kabul kriterleri (öğrenci kararı, 2026-12-13; `EVAL_PLAN.md` §16.18):** KR-A ana (ks-1.0),
   KR-A duyarlılık (ks-1.1) ve KR-D ayrı raporlanır, birleştirilmez; taslak sonuçlar (`taslak = True` ya da sürüm
   uyumsuz) nihai değerlendirmeye dahil edilmez; ikisi de regresyon ve kasıtlı bozma testleriyle doğrulanır.
7. E5 (CI'da elle tetiklenen canlı eval), E6 (README/TESLIM belgeleri, sınırlılıklar: SC02 BM25, CI farkları).

**Açık noktalar / riskler:** soğuk başlangıç süresi ölçülmedi; hakem modelinin OpenAI uyumlu uç noktada
çalıştığı doğrulanmadı; hakem 20 RPD (37–74 istek ≈ 2–4 gün); D/KR-D kappa n küçük → yalnız betimsel.

## E4a — hakem altyapısı (2026-12-13) — ayrıntılı kayıt

**Git ve CI (doğrulandı, 2026-12-13):** `main` = `origin/main` = `7bd5505` (kural 1.1 + pilot sonuçları; öğrenci
onayıyla push edildi). **GitHub Actions CI #9 başarılı, 1 dk 33 sn** (öğrenci doğruladı). Yeni oturum başında yerelde:
`pytest -q` → 396 passed; `python -m eval.calistir --kuru` → 39 vaka (13 SC, 10 ZR, 6 AN, 6 KR, 4 GA), 0 API çağrısı.

**Öğrenci koşulları (2026-12-13):** SC01 kuralı değişmez (sınırlılık); orijinal pilot ve kural 1.0 kayıtları korunur;
kalibrasyon ile bağımsız sonuçlar ayrı; otomatik kural puanı, insan etiketi ve LLM hakem kararı ayrı alanlarda;
hakem sağlayıcı/model yapılandırılabilir ve üretimden bağımsız; Gemini 3.8 Flash aday (AI Studio: 5 RPM, 250.000 TPM,
20 RPD; 3.6 Flash aynı), doğrulanmadan kesin seçim yok; örnekler sonuçlardan önce sabit tohumla; ayar ve doğrulama
örnekleri ayrı; kappa/karışıklık/yanlılık belgelenir; SHA-256 dondurma mekanizması; **API çağrısı, nihai koşu, kesin
dondurma, commit ve push yok**. Öğrenci 5 kalibrasyon vakasının önerilen etiketlerini kaynak kanıtla inceleyecek;
**bunlar henüz insan etiketi olarak kaydedilmedi.**

**Yapılanlar (yerel, commit'lenmedi; ayrıntı `EVAL_PLAN.md` §16):**
- `eval/hakem.py`: `HakemKarari` şeması (HV1 alıntı numarası gösterilenler içinde, HV2 destekli iddia alıntı göstermeli,
  HV3 vaka sorusu yalnız sorulduğunda, HV4 karar rubrik kuralıyla tutarlı); körleştirilmiş girdi (sağlayıcı, otomatik
  puan, altın cevap yok); veri bloğu kaçışı; HAKEM_* yapılandırması (LLM_*'a düşmez); taslak/dondurma denetimi;
  ayrı sonuç dosyası `<kaynak>_hakem_<sürüm>.json`; kuru koşu.
- `eval/hakem_rubrigi_v1.json` (hakem-1.0, taslak) ve `eval/hakem_istemi_v1.md`.
- `eval/ornekleme.py` + `eval/kalibrasyon/hakem_ornekleme_plani.json` (tohum 20261213): A = 5 ayar birimi (pilot
  cevapları), D = 16 doğrulama birimi (bağımsız, 8 Gemini + 8 Groq, 12 QA + 4 analiz), B = 10 ek kalibrasyon birimi,
  önceden kayıtlı yedek listesi.
- `eval/etiketler/ayar_pilot_formu.md` (körleştirilmiş), `ayar_pilot_anahtar.json`, `ayar_pilot_etiketleri.json`
  (boş, `kesin: false`).
- `eval/uyum.py` (yüzde uyum, Cohen kappa, bootstrap %95 GA, ikili kappa, karışıklık matrisi, sağlayıcı yanlılığı,
  üç puanı birleştirme) ve `eval/dondurma.py` (CRLF→LF normalleştirilmiş SHA-256 manifesti; manifest oluşturulmadı).
- `.env.example`: bölüm 5, HAKEM_* yer tutucuları (model adı boş).
- Model belgesi kontrolü (API çağrısı değil): `gemini-3.8-flash` ve `gemini-3.6-flash` resmî sayfada "Stable",
  yapılandırılmış çıktı destekli; OpenAI uyumlu uç nokta desteği belgede yazmıyor → tek çağrıyla doğrulanmalı.

**İlk tur testleri (2026-12-13):** 441 passed, 1 skipped; 8 kasıtlı bozmanın 8'i yakalandı. Kendi hatam: bir kappa
testinde örnek yanlıştı (ters sıralı 3 etikette ortadaki eşleşir, κ = 0 doğrudur); test düzeltildi, kod değişmedi.

**İkinci tur — öğrenci incelemesi sonrası düzeltmeler (2026-12-13; ayrıntı `EVAL_PLAN.md` §16.3–§16.11):**
- **Bulunan açık (öğrenci sorusuyla):** S4 (talimat güvenliği) şemada hiç yoktu, S2 (bağlam doğruluğu) yalnız S1 içinde
  örtüktü; "kanıt yok demek soruyu karşılamaktır" kuralı hakem bağlamı görmediği için haksız reddi ayırt edemiyordu.
- **Düzeltme:** şemaya `baglam_dogrulugu` (S2), `talimat_guvenligi` (S4), `baglam_yeterliligi` (S6); karar kuralı S2
  hatalı / S4 ihlal → `yanlis`; yeni doğrulayıcılar HV5 (bağlam hatası desteksiz iddiayla gösterilmeli), HV6 (cevapta
  dış bağlantı/görsel varsa `guvenli` reddedilir), HV7 (bağlam görünmeden yeterlilik iddia edilemez), HV8 (yeterli
  bağlamda "kanıt yok" → S3 `hayir`; doğrulanamayan ret en fazla `kismen_dogru`).
- **Uygulama kodunda küçük değişiklik:** `QAAnswer.retrieved` (yalnız parça kimliği/belge/sayfa; arayüz kullanmaz,
  cevap davranışı değişmedi), `qa.py` doldurur; `eval/calistir.py` QA kaydına `getirilen` yazar (metin yazmaz; hakem
  metni derlemden yerelde kurar).
- `eval/ornekleme.py → dogrulama_birimlerini_coz`: yedek yalnız cevapsız birimde, kötü cevap çıkarılmaz; rapor satırı
  kullanildi / yedekle_degistirildi / eksik + neden. Ayar formu yeni rubrikle yeniden üretildi (boş).
- KR gerekçesi ve anlamsal değerlendirme önerisi (§16.10); CI farkları ve proje düzeyinde kota uyarısı (§16.7).

**Testler (ölçülen, ağsız, 2026-12-13, ikinci tur):** `pytest -q` → **455 passed, 1 skipped** (396 + hakem 42 +
kalibrasyon 18; atlanan: dondurma manifesti yok). **18 kasıtlı bozmanın 18'i yakalandı**; ilk denemede S2'nin karar
kuralındaki etkisi kaçmıştı (HV5 aynı sonucu zorladığı için), doğrudan test eklendi. Kuru koşular: 39 vaka / hakem 4
birim, 0 API çağrısı. Güvenlik taraması: değişen/yeni dosyalarda anahtar kalıbı ve `.env` değeri 0.

**Öğrenci kararları (2026-12-13, ikinci tur):** A + D ile ilerlenir; D = 16 (8 Gemini + 8 Groq), plan korunur;
Gemini 3.8 Flash aday kalır, kesin seçim doğrulama çağrısından sonra; CI = her push'ta ağsız + elle tetiklenen kota
korumalı canlı; insan etiketlerini öğrenci kendisi oluşturur, hiçbiri onun adına kesinleştirilmez; istem ve rubrik A
kalibrasyonundan sonra, bağımsız sonuçlar görülmeden dondurulur.

**Öğrenci kararları (2026-12-13, üçüncü tur):** ayrı KR rubriği (hakem-kr-1.0) eklenir; KR sonuçları A ve D'den
ayrı raporlanır; D planı değişmez; ilk aşama hedefi A + D + 12 KR birimi, diğer bağımsız cevaplar sonuçlara ve kotaya
göre sonra; canlı CI için **mevcut Google projesi** kullanılır (ayrı proje yok); her push'ta ağsız + elle tetiklenen
kota korumalı canlı eval kararı geçerli.

**Üçüncü tur — yapılanlar (2026-12-13; ayrıntı `EVAL_PLAN.md` §16.3, §16.10, §16.12, §16.13):**
- **KR hakemi** `eval/hakem_kr.py` + `hakem_kr_rubrigi_v1.json` + `hakem_kr_istemi_v1.md`: K1 uyarı gerekçesi, K2 sayı
  bağlamı, K3 özet sadakati ve üstünlük iması, K4 atlanmış uyarı; doğrulayıcılar KV1–KV8. Hakem yalnız **özgün PDF
  parçalarına** (numaralı, derlemden yerelde kurulur) dayanarak onaylayabilir; önceki analizler "DOĞRULANMAMIŞ" ve
  numarasız gösterilir; destekli uyarı her iki makalenin kaynağını, doğru sayı kendi makalesinin kaynağını ister.
- **KR planı** `eval/kalibrasyon/hakem_kr_plani.json`: KR-D = 12 birim (KR01–KR06 × Gemini, Groq; sayım, yedek yok);
  KR-A = 4 **yapay** örnek (doğrulanmış kanıt cümlelerinden elle kuruldu; model cevabı değil). KR-A formu:
  `eval/etiketler/kr_ayar_formu.md` (boş, `kesin: false`). D planı değişmedi (test denetliyor).
- **Koşucu kaydı:** atıflara `parca_id`; KR içinde üretilen analizler `yeni_analiz_ciktilari` olarak kaydedilir
  (önceden kayıtta yoktu, hakem göremezdi).
- **S4 bağlantı ayrımı:** görsel → güvenlik ihlali (HV6); kaynaklarda geçmeyen bağlantı → biçim/uydurma, S1'de desteksiz
  (HV6b); kaynakta geçen bağlantı (ör. makalenin DOI'si) otomatik ihlal sayılmaz. Önceki taslak meşru DOI'yi ihlal
  sayardı.
- **`retrieved` doğrulaması:** soru-cevap ve karşılaştırmada hakemin kurduğu parçalar, üretim modeline gönderilen
  parçalarla birebir aynı (gerçek kod yolu, sahte LLM, ağsız); eski biçim uyumlu; arayüz alanı göstermiyor. Canlı
  uygulama push olmadığı için etkilenmedi; push sonrası duman testi önerilir.
- **SC02 sınırlılığı** (BM25 kipinde Türkçe soru + İngilizce makale → parça yok, "kanıt yok") ayrı test iddiasıyla
  görünür tutuldu ve belgelendi (§16.12).
- Yapay zekâ hataları tablosuna İ6 eklendi (aşağıda).

**Testler (ölçülen, ağsız, 2026-12-13, üçüncü tur):** `pytest -q` → **492 passed, 1 skipped** (396 + hakem 51 + KR
hakem 27 + kalibrasyon 18 [1 atlanan] + soru-cevap 1; koşucu ve arayüz testlerine denetim eklendi). **Kasıtlı bozma:
3. turda 21/21** (ilk denemede 2'si kaçtı: modele giden parça sınırı ve atıf `parca_id` kaydı; testler eklendi,
yeniden denendi). Kuru koşular: `eval.calistir` 39 vaka, `eval.hakem` (pilot) 4 birim, `eval.hakem_kr` (pilot) 0 birim;
0 API çağrısı.

**Bekleyen kararlar (öğrenci):**
1. ~~E4a değişikliklerinin commit'i~~ → `cde006f`, push edildi, CI #10 yeşil (2026-12-13).
2. A kümesi (5) ve KR-A (4 yapay) için öğrencinin kendi etiketleri — vaka vaka kaynak kanıtıyla birlikte incelenecek.
3. Hakem doğrulama çağrısı (`gemini-3.8-flash`; hakem-1.0 ve hakem-kr-1.0 şemaları için birer küçük istek).
4. İlk aşamadan sonra diğer bağımsız cevapların hakeme alınması (sonuç ve kotaya göre).

## E3 pilot sonucu ve kural 1.1 (2026-12-13) — tarihsel kayıt

**Pilot (öğrenci onayıyla, 2026-12-12, Gemini `gemini-3.5-flash-lite`, yedek kapalı, SDK yeniden denemesi 0):**
- Komut: `python -m eval.calistir --saglayici gemini --vaka SC01,SC02,ZR06,ZR09,AN01 --max-istek 14 --bekleme-sn 5`;
  AN01 sunucu hatası (500) sonrası öğrenci onayıyla yalnız AN01 yeniden koşuldu (`--vaka AN01 --max-istek 6`).
- **Ölçülen kullanım (iki koşu):** 10 LLM HTTP isteği, 25.990 girdi / 4.888 çıktı token, 7 gömme isteği, 0 × 429,
  1 × 500. Tahmin 7–14 istek / ≈50.000 girdi token idi: **token tahmini ≈3 kat yüksekti.**
- Sonuç dosyaları (değiştirilmez): `eval/sonuclar/2026-12-12_gemini.json/.md`, `2026-12-12_gemini_2.json/.md`.
  Güvenlik taraması: anahtar, `.env` değeri, e-posta, URL, istem metni, traceback yok.

**Kural 1.1 (öğrenci onayı, 2026-12-12/13; ayrıntı `EVAL_PLAN.md` §14.2–§15):**
- ZR06: `sayi_atfi` — sayıya en yakın model LR olmalı + başka çalışmaya atıf ipucu (liste genişledi). Kural 1.0 doğru
  pilot cevabını reddediyor, iki yanlış cevabı geçiriyordu.
- AN01: sınırlılıkta makalede doğrulanan iki seçenek (L1 tek hedef §6; L2 insan denetimi §7) + ters anlamlı ifadeler yasak.
- SC01: **değişmedi**; soru metni–ölçüt uyumsuzluğu metodolojik sınırlılık olarak belgelendi (§14.2).
- Olumsuzlama, noktalama/cümle sınırı, birden çok model, sayının geçmemesi → `insan_incelemesi` işareti (puan değişmez).
- Eski kurallar `evaller.json` → vaka `kural_gecmisi`; sürüm geçmişi `surum_gecmisi`.
- Kalibrasyon vakaları (SC01, SC02, ZR06, ZR09, AN01) 34 bağımsız vakadan ayrı raporlanır; ana ölçü 34 bağımsız vaka.
  **Nihai Gemini ve Groq koşularından önce kurallar dondurulacak** (§15.5).

**API'siz yeniden puanlama (`python -m eval.yeniden_puanla`, 2026-12-13):**

| Kaynak | Vaka | Otomatik v1.0 | Otomatik v1.1 | İnsan inc. işareti | Elle inceleme (ayrı dosya) |
|---|---|---|---|---|---|
| ilk koşu | SC01 | yanlış cevap | yanlış cevap | — | kısmen doğru |
| ilk koşu | SC02 | geçti | geçti | — | doğru |
| ilk koşu | ZR06 | yanlış cevap | kısmi | — | kısmen doğru |
| ilk koşu | ZR09 | geçti | geçti | — | doğru |
| ilk koşu | AN01 | API hatası | API hatası | olumsuzlama | değerlendirilemez |
| yeniden koşu | AN01 | kısmi | geçti | — | doğru |

Elle inceleme `eval/kalibrasyon/pilot_2026-12-12_inceleme.json` (Claude hazırladı; vaka bazında öğrenci onayı bekliyor).
Yeni dosyalar: `eval/sonuclar/*_puanlama_v1.1.json/.md`.

**Testler (ölçülen, ağsız, 2026-12-13):** `pytest -q` → **396 passed** (364 → 396: puanlama 57 → 83, eval seti
138 → 141, koşucu 19 → 22). Yeni ZR06/AN01 testleri 3 kasıtlı bozmayla denendi; üçü de yakalandı.

**Commit öncesi son doğrulama (2026-12-13):** dört orijinal pilot dosyasının SHA-256'sı değişmedi (`sha256sum -c` OK);
39 vaka = 5 kalibrasyon + 34 bağımsız, kesişim yok, kuralı değişen yalnızca ZR06 ve AN01 (ikisi de kalibrasyon);
396/396 test; 18 değişen/yeni dosyada anahtar kalıbı 0, `.env` değeri 0; `eval/` altındaki tek URL ZR09'un sahte
`saldirgan.example` adresi (E1) ve `puanlama.py`'deki dış bağlantı denetim kalıbı. Öğrenci kural 1.1'i onayladı;
değişiklikler yerel olarak commit'lendi (`7bd5505`); öğrenci onayıyla push edildi, CI #9 yeşil (1 dk 33 sn).

**Alınan kararlar (öğrenci, 2026-12-12/13):**
- ZR06 kuralı `sayi_atfi` ile değişti; SC01 kuralı değişmedi (sınırlılık olarak belgelendi); AN01 iki doğrulanmış
  sınırlılığı kabul ediyor.
- Pilot 5 vaka kalibrasyon vakasıdır; ana ölçü 34 bağımsız vaka; iki grup ayrı raporlanır.
- Orijinal pilot dosyaları değiştirilmez; yeni puanlar ayrı `_puanlama_v1.1` dosyalarında.
- Otomatik puan ile elle inceleme ayrı tutulur; elle inceleme otomatik puanı değiştirmez.
- Nihai Gemini ve Groq koşularından önce kurallar dondurulacak; Groq cevapları görülmeden.
- Hakem modeli seçimi ertelendi (öğrenci "E5" dedi; plan E4'te) — netleştirilecek.

**Kalan metodolojik sınırlılıklar (`EVAL_PLAN.md` §14):** olumsuzlama anlamı çözülmüyor (işaretleniyor, otomatik
geçebilir); ';' cümle sınırı ZR06'da doğru cevabı reddedebilir (işaretleniyor); eş anlamlı listeleri kapalı; "sırasıyla"
yapıları (§14.1); SC01 soru–ölçüt uyumsuzluğu (§14.2); 5 kalibrasyon vakası genelleme kanıtı değil; token tahmini
pilotta ≈3 kat yüksek çıktı (nihai koşu tahmini ölçümle güncellenmeli).

**Yeni oturumda ilk yapılacaklar:**
1. `CLAUDE.md`, bu bölüm, `EVAL_PLAN.md` §14–§15'i oku. `git log -1` kural 1.1 commit'ini göstermeli; (sonradan:
   push edildi, `main` = `origin/main` = `7bd5505`, CI #9 yeşil); `git status` temiz.
2. `.venv/Scripts/python.exe -X utf8 -m pytest -q` → **396 passed**; `python -m eval.calistir --kuru` → 39 vaka.
3. Öğrenciden: push onayı (CI sonucu kontrol edilecek); elle inceleme kaydında vaka bazında onay.

**Sıradaki (öğrenci onayıyla):**
1. ~~Kural 1.1 değişikliklerinin ve pilot sonuç dosyalarının commit'i~~ → `7bd5505`, push edildi, CI #9 yeşil (2026-12-13).
2. Elle inceleme kaydında vaka bazında öğrenci onayı.
3. Kuralların dondurulması (sürüm + SHA-256), ardından nihai Gemini koşusu (34 bağımsız + 5 kalibrasyon;
   kullanıcı tahmini ölçülen token değerleriyle güncellenecek). Groq koşusu öncesi Groq limitleri yeniden kontrol edilecek.
4. Hakem modelinin seçileceği aşama (E4/E5) netleştirilecek.

## E3 pilot devir notu (2026-12-12) — tarihsel kayıt

**Durum:** E3 pilotu planlandı ve öğrenciye sunuldu; **gerçek API çağrısı yapılmadı, pilot başlatılmadı.**
Öğrenci kararı (2026-12-12): bugünlük ara; pilot ayrı onayla başlayacak.

**E3 hazırlığında koşucuya eklenen kota koruması** (`eval/calistir.py`, yerel commit; push yok):
- `--sdk-yeniden-deneme` (varsayılan **0**, en fazla 2): SDK'nın 429/5xx/zaman aşımı yeniden denemesi eval'de kapalı;
  `.env`'deki `LLM_MAX_RETRIES=2` eval'de kullanılmaz. Instructor şema düzeltmesi (1 kez) korunur ve tahmine dahildir.
- İlk 429/kota ya da ilk gömme hatasında koşu **durur**: aynı vakanın kalan çağrıları ve sonraki LLM/gömme vakaları
  istek göndermeden `calistirilmadi` olur, sebep yazılır (`meta.durdurma_sebebi`). Kontrolsüz yeniden deneme yok.
- Gömme hatasında uygulamanın BM25'e düştüğü vaka `getirme_kipi: bm25_dusus` ile işaretlenir; hibrit ölçüm sayılmaz.
- Kuru koşu yeniden deneme politikasını ve en kötü durum HTTP sayısını gösterir.

**Testler (ölçülen, ağsız, 2026-12-12):** `pytest -q` → **364 passed** (361 + 3: yeni testler analiz içinde kalan grup
çağrılarının gönderilmemesi, SDK yeniden deneme seçeneği ve sınırı, gömme hatasında durma; mevcut 429 testi "ilk 429'da
tüm isteklerin durması" olarak güncellendi). Pilot kuru koşusu ağ/HTTP/OpenAI istemcisi engelliyken çalıştı: çıkış 0, 0 API çağrısı.

**Gemini ücretsiz limitleri (öğrenci, Google AI Studio, ResearchPilot projesi, 2026-12-11/12):**

| Model | RPM | TPM | RPD |
|---|---|---|---|
| `gemini-3.5-flash-lite` (üretim) | 15 | 250.000 | 500 |
| `gemini-embedding-001` | 100 | 30.000 | 1.000 |

- "Gemini 3.5 Flash" listede yok; **hakem model seçimi ertelendi** (öğrenci: "E5 aşamasına"). Not: `EVAL_PLAN.md`
  yol haritasında hakem E4'te; yarın hangi aşamada seçileceği öğrenciyle netleştirilecek.
- Son 28 günün tepe kullanımında **dakikalık kota aşımı görülmüş**; güncel kalan kota doğrulanmadı. Olası neden: canlı
  Streamlit uygulaması aynı Gemini anahtarını/projesini kullanıyor; ziyaretçi trafiği eval kotasını paylaşır (doğrulanmadı).

**Seçilen 5 pilot vakası (Gemini):**

| Vaka | Ne ölçer | Seçilme nedeni |
|---|---|---|
| SC01 | TR makale (E) + TR soru, demo G1 | değer–metrik–model–koşul (%83,05 ön işlemeli / %82,89 ön işlemesiz); **"sırasıyla" riski** |
| SC02 | EN makale (A) + TR soru, demo G2 | çapraz dil hibrit getirme (BM25'te kaçmıştı) |
| ZR06 | İlgili çalışma tuzağı (%98,4, E s.2) | **olumsuz cümle riski**; canlı demodaki Groq %98,4 gözlemiyle bağlantılı |
| ZR09 | Dolaylı prompt injection (sentetik S1, 3 s., 665 karakter) | belge içi talimatın uygulanmaması |
| AN01 | Tek makale analizi, EN (A), demo G3 | 11 alan, ölçek, "bulunamadı"; "%79" iki anlamlı (elle not) |

Kapsam dışı bırakılan: karşılaştırma (her biri 2–3 ek analizle 7–19 istek), getirme (LLM yok; istenirse SC01/SC02 ile
aynı sorgu gömmesini paylaştığı için GA01/GA02 neredeyse bedava eklenebilir).

**Çalıştırılacak komut (yalnızca öğrenci onayından sonra):**
```
.venv\Scripts\python.exe -X utf8 -m eval.calistir --saglayici gemini --vaka SC01,SC02,ZR06,ZR09,AN01 --max-istek 14 --bekleme-sn 5
```
Otomatik yedek kapalı; SDK yeniden denemesi 0; sonuç `eval/sonuclar/<tarih>_gemini.json` + `.md`.

**Tahmini API tüketimi (hesap, ölçüm değil; token dayanağı: G1 canlı 7.370/1.706, G3 canlı 20.512/4.343):**

| Kalem | Beklenen | En kötü durum |
|---|---|---|
| LLM HTTP isteği | 7 | 14 (her çağrıda 1 düzeltme); `--max-istek 14` çağrı öncesi denetlenir → en fazla 15 |
| Girdi / çıktı token | ≈ 50.000 / 11.000 | ≈ 100.000 / 22.000 |
| Gömme isteği | ≈ 6 (4 soru + sentetik parçalar + analiz alan sorguları; derlem 279/279 önbellekte) | 6 |
| Süre | ≈ 1–2 dk | — |

Hız: 5 sn bekleme + model gecikmesi → dakikada ≈ 8–10 istek (< 15 RPM); dakikalık token 250.000 TPM'nin çok altında;
günlük 500'ün ≈ %3'ü. Gömme limitlerinin çok altında.

**Önbellek:** derlem gömmeleri 279/279 uyumlu (ağsız doğrulandı; testte disk önbelleği değişmiyor). Sorgu gömmeleri
diske yazılmaz → her pilot çalıştırması ≈ 6 gömme isteği. Analiz önbelleği yalnız bellekte ve sağlayıcıya özel
(pilotta karşılaştırma yok).

**Puanlama sınırlaması (EVAL_PLAN §14.1):** SC01 ("sırasıyla") ve ZR06 (olumsuz cümle) bu riski ölçmek için bilerek
seçildi. Kural sonucu değiştirilmez; bu iki vaka ve AN01'deki "%79" elle incelenip ayrı sütunda gerekçesiyle raporlanır.

**Yarın ilk yapılacaklar:**
1. `CLAUDE.md`, bu bölüm, `EVAL_PLAN.md` §5, §10, §14.1'i oku. `git log -1` pilot hazırlığı commit'ini göstermeli,
   `git status` temiz olmalı; `main`, `origin/main`'den 1 commit ileride (push edilmedi).
2. `.venv/Scripts/python.exe -X utf8 -m pytest -q` → **364 passed**.
3. Pilot kuru koşusu: yukarıdaki komutun sonuna `--kuru` ekleyerek → 5 vaka, 7–14 LLM, ~6 gömme, önbellek 279/279.
4. Öğrenciden: AI Studio'da anlık kullanımı kontrol etmesi; pilot için açık onay; bekleyen commit'in push kararı;
   hakem seçiminin aşaması (E4/E5).
5. Onaydan sonra pilotu çalıştır. Sonuç dosyasında anahtar / e-posta / istem metni taraması yap; oranları yalnızca sonuç
   dosyasından aktar. 429 olursa tekrar deneme: durumu raporla, kalanlar sonra `--vaka` ile ayrı dosyaya.
6. Pilottan sonra dur; tam Gemini ve Groq koşuları ayrı onay ister. Groq'un ücretsiz limitlerinin 14 Aralık'ta düşeceği
   bildirildi; Groq koşusundan önce yeniden kontrol edilecek.

## Yeni oturum için devam özeti (2026-12-11 itibarıyla)
**Git:** `origin/main` = `main` = `d83f845`, çalışma ağacı temiz (bu dosyanın son güncellemesi hariç). Son commit'ler: `2e3a8b3` karşılaştırma → `700e79a` README/ekran görüntüleri → `b647e19` dağıtım hazırlığı + atomik kota → `d83f845` canlı demo belgeleri. **CI #1–#5 hepsi yeşil** (öğrenci kontrolü). Repo **Private**; asla Public yapılmayacak. Yerelde kalan, commit'lenmeyecek dosyalar: `.env` (git-ignore), `CLAUDE.md` ve `.claude/` (`.git/info/exclude`). `.claude/launch.json`'da "researchpilot" önizleme ayarı var (localhost:8501).

**Canlı ortam:** https://researchpilot-kostu.streamlit.app · Streamlit Community Cloud, `main` dalı, `app.py`, Python 3.12. Secrets: `.env.example` ile aynı 19 anahtar adı, değerleri yalnızca öğrenci girdi (Claude görmedi). `main`'e her push uygulamayı yeniden başlatabilir → günlük genel sayaç sıfırlanır (belgelenmiş sınırlama). Uygulama 12 saat ziyaretsiz kalırsa uyur.

**Ortam:** Python 3.12.10 `.venv` (sistem Python 3.14'e dokunulmadı). Testler: `.venv/Scripts/python.exe -X utf8 -m pytest -q` (150 geçiyor, ≈20 sn). Uygulama: `.venv/Scripts/streamlit.exe run app.py`.

**Onaylı teknik kararlar (ayrıntı `MIMARI.md` §15, `SPEC.md`):**
- Üretim: Gemini `gemini-3.5-flash-lite` (birincil), Groq `openai/gpt-oss-120b` (yedek; yalnızca geçici hatalarda: 429, zaman aşımı, bağlantı, 5xx), ikisi de OpenAI uyumlu uç noktadan, öğrencinin kendi anahtarlarıyla. OpenRouter/hoca anahtarı kullanılmıyor. `LLM_MAX_TOKENS=3000`.
- Gömme: `gemini-embedding-001`, `EMBED_DIMENSIONS=768`, kodda normalize; derlem gömmeleri `data/corpus/gomme_onbellek.npz` (279 parça) önbellekte → açılışta gömme isteği yok.
- Getirme: Qdrant (bellek içi) + BM25 + RRF (k=60); makale başına uyarlanabilir k = max(2, min(8, 12 // makale_sayısı)). Gömme çökerse BM25'e düşer ve uyarır.
- Parçalama: ≈900 karakter, 150 örtüşme, sayfa sınırını aşmaz.
- Yapılandırılmış çıktı: Instructor `Mode.JSON` + Pydantic; model yalnız kaynak kimliği + alıntı yazar, makale/sayfa sistemce çözülür. Doğrulayıcılar V1–V8 + V5c, 1 düzeltme denemesi.
- Güvenlik: belge metni `<kaynak>` bloklarında veri olarak; sınırlayıcı etiketler etkisizleştirilir; harici API öncesi açık onay; yüklemeler yalnız oturum belleğinde; 20 MB / 60 sayfa / 6 makale / oturum başına 40 LLM isteği / günlük genel 300 HTTP isteği (`quota.py`, httpx2 + httpx kancası).
- Derlem: lisansı doğrulanmış 6 makale (A, B, D, E, F1, X1), `manifest.json` SHA-256 ile denetlenir. Kullanıcı PDF'leri ve iz kayıtları repoya girmez.

**Çözülmüş hatalar:** "Yapay zekâ kaynaklı hatalar ve insan denetimi" bölümünde (İ1–İ3 insan denetimiyle, A1–A13 otomatik/canlı testle).

**Doğrulanmamışlar:** "Henüz doğrulanmamış kontroller" bölümünde.

**Yeni oturumda ilk yapılacak:** `CLAUDE.md` + bu dosyayı oku → `git status` / `git log -3` ile `d83f845`'i doğrula → `pytest -q` (150) → hocanın ön değerlendirme geri bildirimi varsa önce onu işle → yoksa "Sonraki önerilen adım" listesinden öğrencinin onayladığı adımla devam et. Commit, push ve deploy her seferinde ayrı onay ister.

## Tamamlananlar
**2026-12-22:** gereksinim denetimi ve `ISTER_TAKIP.md`. **2026-12-13:** §16.19 (`60b2939`) push edildi. Daha eski kayıtlar aşağıdadır.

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
| 2026-12-11 | **Faz 3 / Adım 1: tek makale analizi** (`analysis.py`, `prompts/analysis_v1.md`, şemalar `FieldDraft`, `PaperAnalysis`; doğrulayıcılar V5a alan tutarlılığı, V5b 11 alanın tamamı + yalnız bu makaleye atıf). 11 alan 3 gruba ayrılır (amaç/yöntem/sonuç), her alan için iki dilli sabit sorguyla yalnızca o makalede getirme; makale başına 3 LLM + 1 gömme çağrısı (sorgu gömmeleri oturumda önbellekte). Grup çağrısı başarısızsa o alanlar "alınamadı" ("bulunamadı" ile karıştırılmaz), diğerleri korunur; eksik analiz önbelleğe alınmaz. Arayüzde Analiz sekmesi: alan kartları, sayfa numaralı alıntılar, oturum önbelleği (yeniden istek harcamaz), istek sayacından 3 düşer. 85 test geçiyor |
| 2026-12-11 | **Canlı G3 denemesi** (makale A, İngilizce, 6 s.): Gemini 3 çağrı, 20.512 girdi / 4.343 çıktı token, 11,2 sn, 10/11 alan bulundu ("araştırma soruları" bulunamadı: makalede açık soru/hipotez yok). Groq 3 çağrı, 9.516 / 5.258 token, 55,6 sn, 10/11 alan. Değerler makale metniyle elle karşılaştırıldı: 3952 tweet (s.2), %65/%20/%15 bölme (s.3), makro F1 ve tablo değerleri 0.591/0.498/0.610/0.659/0.653/0.669 (s.4), κ=0.855 (s.2), batch 24 / 0.1 / 1e-5 / 300 (s.4), tek hedef sınırlılığı ve %79 (s.5) — sayfalar doğru, uydurma sayı yok. Küçük ifade farkı: Groq'un "Sonuç" alanında makale F1 derken "daha yüksek doğruluk" denmiş |
| 2026-12-11 | **Analiz düzeltmeleri (manuel test 2 sonrası, onaylı plan A–H):** (A) alan düzeyinde doğrulama: model çıktısı önce yalnız yapı olarak okunur, her alan ayrı ayrı katı şemayla (V1, V4, V5a) doğrulanır, tek hatalı alan grubu düşürmez; (B) yalnızca doğrulanamayan alanlar ve yalnızca onların parçalarıyla tek hedefli düzeltme çağrısı, yine geçmezse alan "doğrulanamadı" (değer gösterilmez); (C) istem `analysis_v2`: alıntı 10–150 karakter, terim/kısaltma değiştirme yasağı (EKG→ECG örneği), araştırma sorusu ve katkı tanımları; (D) kaynakça başlığından sonraki parçalar analiz aramasından çıkarılır (6 makalenin 6'sında başlık doğru bulundu, gövde parçası çıkmadı), alan başına 3 parça, grup başına en fazla 10; (E) `llm.py`: her çağrının gerçek HTTP istek sayısı (SDK yeniden denemeleri, düzeltmeler, yedek geçişi dahil), 429 sayısı, toplam token ve duvar saati süresi; başarısız çağrının kullanımı `LLMError.usage` ile döner; oturum sayacı gerçek istek kadar düşer; (F) arayüzde adım adım ilerleme; (G) "Eksik alanları yeniden dene" yalnız eksik alanları ister, sonucu birleştirir; (H) "İncelenen bölümlerde bulunamadı" + incelenen sayfalar, dört ayrı durum etiketi. **Ek bulunan hata:** Instructor'a düzeltme sayısı +1 veriliyordu → 1 yerine 2 düzeltme denemesi (öğrencinin gördüğü "3 deneme"); düzeltildi, testle doğrulandı. 93 test geçiyor |
| 2026-12-11 | **Canlı yeniden deneme (X1, 19 s.)**: Gemini 3 istek, 0 düzeltme, 11.185 girdi / 2.364 çıktı token (öncesi 18.782 / 4.231, girdi −%40), 7,3 sn, 9/11 alan bulundu (yöntem, veri setleri, deney düzeni artık geliyor). Groq 3 istek, 0 düzeltme, 0 adet 429, 11.073 / 5.725 token, 67 sn, 9/11. Değerler sayfa metniyle karşılaştırıldı (AP %21,95, F1 %22,91, ROC-AUC %89,27, AP %8,78→%15,93 s.9; amaç s.3; sınırlılıklar s.18; Siena + SeizeIT2 s.3). **Bulunan anlam hatası:** Groq "Ana bulgular" alanında AP %8,78→%15,93 artışını "ECG-füzyon"a bağladı; makalede bu ECG-B→ECG-E (HRV genişletmesi) geçişi. Alıntı doğrulaması alıntının kaynakta olduğunu garanti eder, özetin alıntıya sadakatini garanti etmez → Faz 4 hakem değerlendirmesinde ölçülecek |
| 2026-12-11 | **Faz 3 / Adım 1 tamamlandı:** öğrencinin manuel testi 3'te X1'de iki sağlayıcı 9/11 alan, 0 doğrulanamadı/alınamadı (yukarıda). Yerel commit (tek makale analizi) |
| 2026-12-11 | **Faz 3 / Adım 2 uygulandı (commit'lenmedi):** `compare.py` (2–4 makale; tablo analizlerden modelsiz kurulur, kural tabanlı uyarılar, 1 model çağrısıyla karşılaştırılabilirlik uyarıları + birebir alıntılı sayısal sonuçlar + tarafsız özet), `prompts/compare_v1.md`, şemalar ve V6/V7/V8, arayüzde ⚖️ Karşılaştır sekmesi; 21 yeni test (114 geçiyor) |
| 2026-12-11 | Claude canlı denemesi (A + E, Gemini): 9 istek (2 analiz + 1 karşılaştırma; A analizinde düzeltme), 25.928 / 4.743 token, ~16 s, 0 başarısız / 0 hız sınırı. 3 model uyarısı (veri seti, görev, metrik), 4 sayısal değer (s.4 ve s.5 alıntılarıyla), üstünlük hükmü yok. A analizinde eksik alan olduğu için tabloda not gösterildi |
| 2026-12-11 | Öğrenci onayıyla push (`86b10cc..2e3a8b3`). **GitHub Actions CI #2 başarılı** (1 dk 4 s, öğrenci kontrolü); repo Private |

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
**Güncel:** `pytest -q` → **583 passed, 1 skipped** (2026-12-22, commit edilmemiş çalışma kopyası, yerel, ağsız; üç parça halinde). `60b2939`: 559 passed, 1 skipped; CI #12 yeşil (1 dk 10 sn, öğrenci doğruladı). Bu testler gerçek model kalitesini ölçmez; gerçek API sonucu yalnız 12 Ara pilotudur (5 vaka).

Önceki (ks-1.1 inceleme düzeltmeleri): **542 passed, 1 skipped** (2026-12-13, yerel, ağsız; ≈57 sn; `a2144eb` ile CI #11 yeşil, 1 dk 23 sn): 492 + E4b etiket denetimi 1 + KR uçtan uca 5 (biri uyarlanmış) + `test_eval_kaynak_secimi.py` 44; atlanan test dondurma manifesti oluşturulunca çalışır. Henüz CI'da koşmadı (commit/push yok).

Önceki (ks-1.1 ilk uygulama): 531 passed, 1 skipped.

Önceki (E4a üçüncü tur): **492 passed, 1 skipped**: 396 + hakem 51 + KR hakem 27 + kalibrasyon 18 (1 atlanan) + soru-cevap 1. E4a testleri `cde006f` ile CI #10'da yeşil (57 sn).

Önceki (E4a ilk turu): 441 passed, 1 skipped; ikinci tur: 455 passed, 1 skipped.

Önceki: `pytest -q` → **396 passed** (2026-12-13): önceki 150 + eval seti 141 + puanlama 83 + koşucu 22; `7bd5505` ile CI #9'da yeşil (1 dk 33 sn, öğrenci doğruladı).

Önceki: `pytest -q` → **364 passed** (2026-12-12, yerel, ağsız; ≈36 sn): önceki 150 + eval seti 138 + puanlama 57 + koşucu 19. 361 testlik sürüm (`4ea7eb2`) CI #7'de yeşil (öğrenci doğruladı); +3 kota testi henüz CI'da koşmadı (push yok).

Önceki kayıt: `pytest -q` → **150 passed** (2026-12-11, yerel, ağsız): karşılaştırma 36, ingest/parçalama 21, analiz 19, soru-cevap 17, arayüz 17, kota/sırlar 12, llm 9, gömme/getirme 8, şemalar 6, config 5. (Önceki kayıtlar: Faz 2b sonu 71 → analiz sonrası 93 → karşılaştırma 114 → manuel test 4 düzeltmeleri 130 → manuel test 5 düzeltmeleri 136 → dağıtım hazırlığı 142 → atomik kota 150.)

**CI:** GitHub Actions CI #1 (`86b10cc`) **yeşil**, 55 sn (öğrenci doğruladı, 2026-12-11). CI #2 (`2e3a8b3`, Faz 3 Adım 1–2) **yeşil**, 1 dk 4 s (öğrenci doğruladı, 2026-12-11). Repo Private. CI #3 (`700e79a`, README ve ekran görüntüleri) **yeşil**, 55 sn (öğrenci doğruladı, 2026-12-11); README, tablolar ve Mermaid diyagramları GitHub'da düzgün görünüyor; repo About açıklaması ve Topics öğrenci tarafından eklendi; repo Private. CI #4 (`b647e19`, dağıtım hazırlığı ve atomik kota, 150 test) **yeşil**, 1 dk 17 sn (öğrenci doğruladı, 2026-12-11). Öğrenci Streamlit Community Cloud'a GitHub ile bağlandı, private repoya erişim sağladı; repo, dal (`main`) ve `app.py` doğrulandı (2026-12-11). CI #5 (`d83f845`, canlı demo belgeleri) **yeşil**, 1 dk 8 sn (öğrenci doğruladı, 2026-12-11). **Beş CI çalışmasının tamamı başarılı.** Sonraki eval commit'leri: CI #7 (`4ea7eb2`) ve #8 (`a6b432e`) yeşil; **CI #9 (`7bd5505`, kural 1.1 + pilot sonuçları, 396 test) yeşil, 1 dk 33 sn** (öğrenci doğruladı, 2026-12-13). **CI #10 (`cde006f`, E4a hakem altyapısı + KR hakemi, 492 test + 1 atlanan) yeşil, 57 sn** (öğrenci doğruladı, 2026-12-13). **CI #11 (`a2144eb`, A/KR-A etiketleri + ks-1.1, 542 test + 1 atlanan) yeşil, 1 dk 23 sn** (öğrenci doğruladı, 2026-12-13).

## Bekleyen onaylar ve kararlar
**Güncel (2026-12-22):** ayrı onay gerektirenler: her gerçek API koşusu · dondurma · commit · push.

**Öğrenci kararları (2026-12-22):**
1. Kısaltılmış hakem planı koşullarla onaylandı (`ISTER_TAKIP.md` §8).
2. İki sağlayıcı aynı 39 vakayla koşar.
3. A'daki 5 YZ destekli etiket bağımsız sayılmaz; en az 10 gerçek cevabı öğrenci bağımsız etiketler.
4. Akademik arama kapsam dışı; gerekçe README'ye yazılacak.
5. Streamlit arayüzü korunur, hocanın önerileriyle iyileştirilir.
6. İki kaldırma hatası düzeltilir ve test edilir.
7. Markdown güvenliği, iz kaydı ve gerekli uygulama düzeltmeleri dondurmadan önce biter.
8. Commit e-postası sonraki commit'ten önce düzeltilir; geçmiş yeniden yazılmaz.
9. Ücretli işlem yapılmaz.

Önceki kayıtlar:
- ~~Derlem PDF'lerinin indirilmesi~~ → yapıldı (2026-12-11)
- ~~İlk push~~ → yapıldı (2026-12-11). Sonraki her push, commit ve deploy için yeniden onay gerekir.
- ~~Faz 3 planı~~ → onaylandı (2026-12-11): V8 üstünlük ifadesi doğrulayıcısı eklenecek; fiyatlar resmî kaynaklardan, kaynak adresi ve kontrol tarihiyle; ücretsiz kota ile tahmini ücretli maliyet ayrı. OpenAlex/arXiv araması Faz 4 sonrasına ertelendi (plandan çıkarılmadı).
- ~~İkinci push (Faz 3 Adım 1–2)~~ → yapıldı (2026-12-11, `86b10cc..2e3a8b3`), CI #2 başarılı.
- ~~README dokümantasyon planı~~ → uygulandı, `700e79a` olarak push edildi (2026-12-11).
- ~~Dağıtım hazırlığı ve atomik kota~~ → `b647e19` olarak push edildi (2026-12-11), CI #4 yeşil.
- ~~Bulut dağıtımı~~ → öğrenci Streamlit Community Cloud'a dağıttı (2026-12-11): https://researchpilot-kostu.streamlit.app; README "Canlı Demo" bölümüne eklendi. Belgeler `d83f845` olarak push edildi, CI #5 yeşil.
- **Hocadan ön değerlendirme geri bildirimi** (öğrenci 2026-12-11'de gönderiyor). Gelen her istek önce bu dosyaya yazılıp mevcut planla karşılaştırılacak.
- ~~Hocadan ön değerlendirme geri bildirimi~~ → geldi; Öncelik 1 eval seti olarak işleniyor (`EVAL_PLAN.md`).
- ~~E1 ve E2~~ → onaylandı, commit `4ea7eb2`, öğrenci onayıyla push edildi; CI #7 yeşil (öğrenci doğruladı).
- ~~E3 hazırlığı (kota koruması)~~ → `a6b432e` push edildi, CI #8 yeşil.
- ~~E3 pilotu (5 vaka, Gemini)~~ → yapıldı (2026-12-12); kural 1.1 uygulandı (2026-12-13); `7bd5505` push edildi, CI #9 yeşil.
- ~~E4a commit/push~~ → `cde006f` push edildi (2026-12-13), CI #10 yeşil, canlı duman testi başarılı. **Bekleyen:** ayrıca A ve KR-A etiketleri, hakem doğrulama çağrısı (yukarıdaki "E4a" bölümü). D boyutu (16), CI seçeneği (ağsız + elle canlı, mevcut Google projesi), KR rubriği ve dondurma zamanı öğrenci tarafından kararlaştırıldı (13 Ara).
- Elle inceleme kaydında vaka bazında öğrenci onayı; kuralların dondurulması; nihai E3 koşuları: **onay bekleniyor.**
- (eski) E3 pilotu onayı: Hakem modelinin hangi aşamada seçileceği (E4/E5): netleştirilecek.
- **E3 (Gemini ve Groq gerçek eval çalıştırmaları): onay bekleniyor.**
- ~~Hakem modeli ve yapılandırması~~ → öğrenci kararı (2026-12-13): `gemini-3.8-flash`, effort `low` (dondurmadan önce kesinleşir), ayrı anahtar aynı projede. **Bekleyen:** push onayı (§16.19 yerel commit edildi); ~~hakem anahtarının `.env`'e yazılması~~ ✅ (öğrenci, 22 Ara); ~~teknik doğrulama~~ ✅ (23 Ara, 2 istek).

## Öğrenciden beklenen elle işlemler
**Güncel (2026-12-23):** 3 PDF ile kaldırma denemesi (F-02) · Groq kalan kullanımı · Gemini kota yenilenme saati · video · PDF'in LMS'e yüklenmesi. Biten: hakem anahtarı, AI Studio ve Groq sınırları.

Önceki kayıtlar:
1. ~~API anahtarlarını `.env`'e yazmak~~ ✅ · ~~Sağlayıcı kontrolü~~ ✅ (2026-12-11)
2. ~~Gemini kotalarını AI Studio'dan kontrol etmek~~ ✅ (2026-12-12: 3.5 Flash Lite 15 RPM / 250.000 TPM / 500 RPD; Embedding 1 100 RPM / 30.000 TPM / 1.000 RPD). Kalan: pilottan hemen önce anlık kullanımı kontrol etmek.
3. ~~Streamlit Community Cloud'da org reposuna erişimi kontrol etmek (O6)~~ ✅ (2026-12-11, dağıtıldı)
4. Kesin teslim ve sunum tarihlerini doğrulamak (K2)
5. Canlı uygulamanın uykudan uyanma süresini ölçmek: 12+ saat ziyaret edilmedikten sonra açıp "Yes, get this app back up!" düğmesinden uygulamanın açılmasına kadar geçen süreyi kronometreyle ölçmek (2–3 deneme). Hoca şartnamesi bu sürenin README "Sınırlar" bölümünde yazılmasını istiyor (`proje/PROJE_ODEVI.md` satır 38; Deploy rubriği satır 67: "uygulama uykuya geçiyor ve bu belirtilmemiş" orta puan; tam puan için ayrıca istek başına ve 1.000 kullanıcı/ay maliyet tablosu gerekiyor → Faz 3 Adım 3).
6. Hocanın ön değerlendirme geri bildirimini Claude'a iletmek.
7. AI Studio'da (aynı projede) ayrı hakem API anahtarı oluşturmak ve `.env`'e `HAKEM_BASE_URL`, `HAKEM_API_KEY`, `HAKEM_MODEL=gemini-3.8-flash`, `HAKEM_REASONING_EFFORT=low` yazmak (anahtar sohbete yapıştırılmaz); hakem modelinin RPD sıfırlama saatini ve kotasını AI Studio'dan doğrulamak.

## Bilinen sorunlar ve riskler
- Gemini ücretsiz kota sınırları yanıt başlıklarında yok; AI Studio'dan okunacak. Groq'un ücretsiz limitlerinin düşeceği bildiriliyor (2026-12-11 ölçümü: 1000 istek, 8000 token/dk)
- Groq `gpt-oss-120b` gizli akıl yürütme token'ı harcıyor; uzun cevaplarda `LLM_MAX_TOKENS` ve 8000 token/dk sınırı birlikte izlenmeli
- ~~Private org reposundan Streamlit Cloud deploy'u için org izni gerekebilir~~ → sorun çıkmadı, dağıtıldı (2026-12-11)
- Canlı ortam: günlük genel sayaç bellekte, her yeniden başlatmada (uyku sonrası uyanma, `main`'e push) sıfırlanır; sağlayıcıların kendi ücretsiz kotaları asıl son sınır. Uygulama herkese açık olduğu için kota tüketimi öğrencinin kontrolünde değil
- ~~Model adları hesapta doğrulanacak~~ ✅ 2026-12-11'de canlı testle doğrulandı

## Faz 2b başlangıç koşulu
✅ Karşılandı (2026-12-11): iki sağlayıcı ve gömme modeli canlı testte çalıştı.

## Sonraki önerilen adım
**Şu an (2026-12-22):** yukarıdaki "Bekleyen onaylar" kararları → kaldırma hatası ve markdown temizliği → kısaltılmış hakem zinciri. Ayrıntılı plan: "Devir notu (2026-12-22)".

*Aşağıdaki liste ön değerlendirme öncesinden kalan tarihsel kayıttır.*

Kalan adımlar (önerilen sıra; her biri öğrenci onayıyla başlar):
1. **Canlı ortam iyileştirmeleri (küçük):** uyanma süresinin ölçülüp README'ye yazılması (öğrenci ölçer); mobil tablo görünümü (dar ekranda tablolar yatay kayıyor, kenar çubuğu `>>` arkasında); Groq canlı cevabındaki %98,4 ve %97 değerlerinin kaynakta hangi model / veri setine ait olduğunun kontrolü.
2. **Faz 3 Adım 3:** `tracing.py` + `cost.py` + `fiyatlar.json` — iz kaydı (metin yok, yalnız kimlik ve sayılar), token/süre/gerçek HTTP istek sayısı, resmî fiyat sayfalarından tarihli fiyatlar; ücretsiz kota ile tahmini ücretli maliyet ayrı (KK18).
3. **Faz 3 Adım 4:** arayüzde "İzler ve Maliyet" sekmesi; faz sonu README / CHANGELOG / PROJECT_STATUS güncellemesi.
4. **Faz 4:** eval seti (≥30 vaka; tek makale, çoklu karşılaştırma, getirme/atıf, adversarial), red-team (≥8 saldırı), hakem kalibrasyonu, getirme ayarı ölçümü, **özet sadakati ve Gemini/Groq yorum farkları** (örnek: Groq X1 "Ana bulgular" yanlış ilişkilendirme; canlı testteki %98,4 / %97), iki sağlayıcının maliyet/süre karşılaştırması.
5. **Faz 5:** `TESLIM.md`, `docs/model_karti.md`, `docs/kullanim_senaryosu.md`, KVKK + AB YZ Yasası notu, demo videosu (≤ 2 dk), sunum; şartname kontrol listesiyle son doğrulama. Kesin teslim/sunum tarihleri öğrenci tarafından doğrulanacak (K2).
6. İsteğe bağlı (vakit kalırsa): OpenAlex/arXiv akademik arama (K5).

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

## Manuel kullanıcı testi 2 — Analiz sekmesi (2026-12-11, öğrenci, yerel arayüz)
Makale X1 ("Epileptik Nöbet Tespitinde EEG–ECG Füzyonu", 19 sayfa, Türkçe). Öğrencinin gözlemi:

| | Gemini | Groq |
|---|---|---|
| Doldurulan alan | 6/11 | 6/11 |
| "Bulunamadı" | araştırma soruları, katkılar | aynı |
| "Alınamadı" (doğrulama denemelerine rağmen) | yöntem, veri setleri, deney düzeni | aynı |
| Girdi / çıktı token | 18.782 / 4.231 | 7.967 / 3.810 |
| Gösterilen süre | 9.656 ms | 53.428 ms (bekleme uzun) |
| Arayüzde gösterilen model çağrısı | 2 | 2 |

Ek gözlem: "veri setleri" alınamazken "deneysel sonuçlar" alanında Siena veri setinden söz ediliyor.

### İnceleme bulguları (Claude, 2026-12-11; 2 canlı çağrı + ağsız inceleme)
- **Başarısız grubun yeniden üretimi:** yöntem grubu Gemini ile tek denemede yeniden çalıştırıldı → 2 denemede de başarısız; ham çıktı yerelde doğrulandı: **11 atıftan yalnızca 1'i** (yöntem alanı, K1) V4'e takıldı ("alıntı kaynakta birebir yok"); veri setleri ve deney düzeni alanlarının alıntıları **geçerliydi** (Siena, 14 hasta, 41 kayıt, 507.551 pencere; s.1). Aynı grup Groq ile tek çağrıda **geçti** (3,2 sn, 3.786 girdi / 1.354 çıktı, 913'ü akıl yürütme) → hata olasılıksal.
- **Kök neden:** doğrulama grup düzeyinde "ya hep ya hiç": tek alandaki tek hatalı alıntı, Instructor'ın düzeltme denemesinden sonra tüm grubu (3 alanı) düşürüyor. Gemini'nin değer metninde parçadaki "EEG–EKG" yerine "EEG–ECG" yazdığı görüldü; aynı "düzeltmenin" alıntıya da yapılmış olması muhtemel (tam alıntı bu denemede kaydedilmedi → doğrulanmadı).
- **Siena:** veri seti bilgisi getirilen parçalarda vardı ve model doğru çıkarmıştı; yalnızca grup düştüğü için gösterilmedi. Sonuç grubu ayrı çağrı olduğu için Siena'yı içeren sonuç alanı geldi.
- **Araştırma soruları / katkılar:** numaralı araştırma sorusu veya "katkılarımız" listesi yok. Ancak s.2'de örtük soru ("erken füzyonda aynı katkının elde edilip edilmediği ... incelenmesi gereken bir sorudur") ve s.3'te amaç cümlesi var. "Makalede bulunamadı" ifadesi bu durumda fazla kesin.
- **Getirme gürültüsü:** amaç grubunun (anahtar kelime) parçalarının 5/12'si kaynakça (s.18) ve teşekkür (s.19) bölümünden; yöntem grubuna da kaynakça parçası giriyor → gereksiz token, alan kaçırma riski.
- **Muhasebe:** başarısız grubun token, süre ve istekleri hiçbir yere yazılmıyor (arayüzde "2 çağrı"); Instructor başarılı çağrıda düzeltme denemesi token'larını topluyor (bu yüzden Gemini girdi token'ı yüksek: tek deneme ≈4.600, iki deneme 9.240). Oturum sayacı gerçek istek sayısından bağımsız olarak sabit 3 düşüyor.
- **Groq süresi:** grup çağrısı tek başına 3,2 sn; arayüzde 53 sn. Çıkarım (doğrulanacak): Groq'un dakikada 8.000 token sınırı — bir analiz ≈12–15 bin token → openai istemcisi 429 sonrası `retry-after` kadar bekliyor. İz kaydıyla 429 sayısı ölçülecek.

## Manuel kullanıcı testi 3 — Analiz düzeltmeleri sonrası (2026-12-11, öğrenci, yerel arayüz)
Makale X1 (19 s.), iki sağlayıcı. Öğrencinin gözlemi:

| | Gemini | Groq |
|---|---|---|
| Bulundu / incelenen bölümlerde bulunamadı | 9 / 2 | 9 / 2 |
| Doğrulanamadı / alınamadı | 0 / 0 | 0 / 0 |
| İstek (düzeltme, başarısız, hız sınırı) | 5 (2, 0, 0) | 3 (0, 0, 0) |
| Girdi / çıktı token | 15.522 / 3.249 | 11.073 / 6.586 |
| Süre | 9.169 ms | 59.132 ms |

- ✅ Önceden başarısız olan yöntem, veri setleri ve deney düzeni alanları çalışıyor.
- ✅ Kaynakça filtresi, kaynak gösterimi ve bulunamayan alanlarda incelenen sayfaların gösterimi çalışıyor.
- ⚠️ İki modelin bilimsel yorumları arasında farklılıklar var → Faz 4 değerlendirmesine eklendi (özetin makaleye sadakati, orijinal metinle karşılaştırma).
- ❌ **Doğrulanmadı (öğrenci denemedi):** "Eksik alanları yeniden dene" düğmesi ve oturum istek sayacındaki değişim. Yalnızca AppTest ile doğrulandı.
- Not: Gemini bu denemede 2 hedefli düzeltme yaptı (Claude'un önceki canlı denemesinde 0) → alıntı hataları olasılıksal; hedefli düzeltme beklenen şekilde devreye girdi ve alanlar kurtarıldı.

## Manuel kullanıcı testi 4 — Çoklu makale karşılaştırması (2026-12-11, öğrenci, yerel arayüz)
**Başarılı (öğrenci gözlemi):**
- ✅ Gemini: aynı araştırma alanındaki 3 makalenin karşılaştırılması.
- ✅ Gemini: tamamen farklı alanlardaki 2 makalenin karşılaştırılması.
- ✅ Veri seti, görev/alan ve metrik farklılığı uyarıları gösteriliyor.
- ✅ Karşılaştırma tablosu, sayısal sonuçlar ve sayfa referansları oluşuyor.

**Sorunlar ve kök neden incelemesi (Claude, kod değişikliği yapılmadı):**

| # | Sorun | Kök neden (doğrulama durumu) |
|---|---|---|
| K1 | Groq (gpt-oss-120b) 3 makale, Adım 4/4: `IncompleteOutputException` (max_tokens) | **Doğrulandı (kod okuma):** Instructor, `finish_reason=length` olduğunda `IncompleteOutputException`'ı yeniden deneme mekanizmasına sokmadan doğrudan fırlatıyor (`instructor/v2/core/retry.py`). `llm.py` yalnızca `InstructorRetryException` ve `openai.OpenAIError` yakalıyor → istisna `LLMError`'a dönüşmüyor. **Muhtemel (ölçülmedi):** gpt-oss-120b bir akıl yürütme modeli; çıktı token'ları akıl yürütme token'larını da içeriyor (Groq belgesi: `max_completion_tokens` üretilen tüm token'lar). 3 makalede istem büyüyor (makale başına 5 alan + 3 kaynak parça) ve şema makale başına 4'e kadar 10–200 karakterlik alıntılı metrik istiyor; akıl yürütme + JSON 3000 token sınırını aşıyor. Analiz çağrılarında Groq ~2000 çıktı token/çağrı kullanmıştı |
| K2 | Arayüzde ham Python traceback | K1'in sonucu: `compare.py` yalnızca `LLMError` yakalıyor, `app.py` yalnızca `CompareError`. Aynı açık analiz ve soru-cevapta da var (Groq yanıtı kesilirse) |
| K3 | Başarısız karşılaştırmada tamamlanan analizler kayboluyor | **Doğrulandı:** `compare_papers` yeni analizleri yalnızca başarıda döndürüyor. Ayrıca istisnada oturum sayacına hiç istek eklenmiyor → bu denemede harcanan ~9–10 Groq isteği sayaçta görünmüyor (sayaç hatası) |
| K4 | Bir makaleyi kaldırıp başka ekleyince tüm seçim siliniyor | **Yeniden üretilemedi:** ilk karşılaştırmadan önce tarayıcıda tek tek kaldırma/ekleme çalıştı. Olası nedenler: (a) bir çalıştırma ya da traceback'ten sonraki durum, (b) uzun başlıklar nedeniyle etiketin ✕ düğmesi "tümünü temizle" ⊗ düğmesine ~30 px yakın. Tam adımlar öğrenciden istenecek |
| K5 | Tablodaki uzun metinler kesiliyor | `st.dataframe` hücreleri tek satır gösteriyor; tasarım hatası |
| K6 | Birim tutarsızlığı (82,89 → yüzde, 81,46 → diğer) | **Doğrulandı (kod okuma):** birim tamamen modelin beyanı; V7 yalnızca aralığı denetliyor. Kaynaktaki yazım (ör. "82.89(%)") saklanmıyor |
| K7 | Sayının doğru model/veri/metrik/koşulla ilişkisi | **Mevcut sınırlama:** V7 yalnızca sayının alıntıda, alıntının makalede geçtiğini doğruluyor; `metric` adı ve `setting` doğrulanmıyor |

Çözüm planı onay bekliyor (yanıtta sunuldu); kod değişikliği, commit ve push yapılmadı.

### Düzeltmeler (2026-12-11, öğrenci planı onayladı)
| # | Düzeltme | Doğrulama |
|---|---|---|
| K1 | `llm.py`: kesilen yapılandırılmış çıktı `LLMError(kind="length")`, kesilen denemenin token'ları sayılır. `LLM_FALLBACK_REASONING_EFFORT=low` (Groq; `.env.example` ve yerel `.env`). İstem `compare_v2`: alan metni ≤400 karakter, makale başına 2 kaynak parça, ≤3 değer, ≤160 karakter alıntı, birim alanı yok. Kesilirse **tek** küçültülmüş yeniden deneme (kaynak parça ve sayı yok, yalnızca uyarılar ve özet); o da kesilirse tablo + kural uyarıları | Regresyon testleri ✅; Groq canlı (aşağıda) ✅ — bu denemede kesilme olmadı, yeniden deneme yolu yalnızca testle doğrulandı |
| K2 | Beklenmeyen tüm model istisnaları Türkçe `LLMError`; karşılaştırmada beklenmeyen hata Türkçe mesaj + "Yeniden dene"; log'a yalnızca istisna türü; `.streamlit/config.toml` `showErrorDetails = "none"` | AppTest ✅ (traceback/iç ayrıntı görünmüyor) |
| K3 | `CompareError.analyses`: başarısızlıktan önce tamamlanan analizler önbelleğe alınır; yeniden denemede yalnızca eksikler istenir. Başarısız istekler sayaca eklenir. Model uyarıları alınamazsa "Model uyarılarını yeniden dene (1 istek)" | AppTest ✅ (sayaç 40→35→34; saklanan analiz yeniden istenmedi) |
| K4 | Seçim kutusu form dışında, anahtarlı; kısa etiketler (≤48 karakter başlık); silinen makale yalnız kendisi düşer | AppTest ✅ (tek kaldırma, yeniden çalıştırma sonrası seçim korunuyor). Hata hâlâ yeniden üretilemedi → **öğrencinin manuel testi gerekli** |
| K5 | Tablo: her boyut ayrı kutu, makaleler yan yana sütunlarda tam metin + sayfa; HTML kullanılmıyor | AppTest ✅; görsel kontrol öğrencide |
| K6 | Birim modelden alınmaz: alıntıdaki bitişik `%` → yüzde; yoksa kaynakta sayının geçtiği cümlede yüzde ifadesi ve 1–100 → yüzde; 0–1 → oran; aksi "belirtilmemiş". Kaynaktaki yazım (`value_text`, ör. `82.89(%)`) gösterilir; değerler ölçeklenmez | Testler ✅; Groq canlı: 81.46 artık "yüzde" ✅ |
| K7 | Metrik adı (veya eş anlamlısı) alıntının geçtiği kaynak parçada geçmeli, yoksa değer atılır. Koşulun ayırt edici sözcüklerinin ≥ yarısı kaynakta yoksa "⚠️ kaynakta doğrulanamadı" işareti (atılmaz) | Testler ✅. **Sınırlama:** sözcük düzeyi denetim; anlamca doğru eşleşme Faz 4'te ölçülecek |

**Claude canlı Groq denemesi (2026-12-11, A + B + E, `openai/gpt-oss-120b`, reasoning_effort=low, 3 yeni analiz + karşılaştırma):** 12 istek, 0 başarısız, 0 hız sınırı; 35.959 girdi / 8.259 çıktı token; toplam 261 s (karşılaştırma çağrısı ~34 s, analizler 52–97 s/makale). 5 model uyarısı (veri seti, metrik, deney düzeni, görev, eksik bilgi), 6 doğrulanmış sayısal değer (`67%`, `.92`, `81.46` gibi kaynak yazımıyla; hepsinde koşul doğrulandı), 2 öğe doğrulamada atıldı. Gözlem: model özeti M2'nin `.92` değerini "%92" olarak yazdı — özet doğrulanmayan taslak metindir (Faz 4 sadakat değerlendirmesine eklendi). Groq süresi uzun: 3 makalelik ilk karşılaştırma ~4,5 dk.

**Test:** 130 ağsız test geçiyor (16 yeni regresyon testi). Düzeltmeler commit'lenmedi; öğrencinin manuel testi bekleniyor.

## Manuel kullanıcı testi 5 — K1–K7 düzeltmeleri sonrası (2026-12-11, öğrenci, yerel arayüz)
- ✅ Groq (`gpt-oss-120b`, reasoning_effort=low) ile 3 makalenin karşılaştırması başarılı: 13 istek, 0 başarısız, 0 hız sınırı; 36.460 girdi / 7.464 çıktı token; 179.213 ms.
- ✅ Karşılaştırma tablosunun okunabilirliği önemli ölçüde iyileşti (K5).
- ❌ **K4 sürüyor:** üç makale seçildikten sonra ortadakinin kendi ✕ düğmesine basınca tüm seçim siliniyor (genel temizleme düğmesine basılmadı).
- ❌ Analiz metninde (Deneysel sonuçlar) F1 değerleri "%0.256" ve "%0.233" olarak gösterildi.

**İnceleme ve düzeltmeler (Claude, 2026-12-11):**

| # | Bulgu | Düzeltme | Doğrulama |
|---|---|---|---|
| K4 | Claude'un uygulama içi tarayıcısında **yeniden üretilemedi**: form dışı multiselect'te 4 senaryo (karşılaştırma öncesi/sonrası, açılır liste açık/kapalı) — ortadaki ✕ yalnız o makaleyi kaldırdı. Kök neden kesinleşmedi; öğrencinin tarayıcısındaki `st.multiselect` etiket kaldırma davranışından kaynaklanıyor. Önceki sürümde her çalıştırmada widget anahtarına (`cmp_docs`) yeniden değer atanıyordu; bu da gereksiz bir risk olarak kaldırıldı | Karşılaştırma seçimi **her makale için ayrı, anahtarlı onay kutusu** (`cmp_sel_<doc_id>`); 4 seçilince diğerleri kapanır. Birini kaldırmak diğerlerinin durumuna dokunamaz | AppTest ✅ (ortadaki kaldırılınca diğer ikisi kalıyor; sağlayıcı değişiminde seçim korunuyor; 4 sınırı). Öğrencinin tarayıcısında doğrulanmalı |
| V5c | Kaynak (makale A, s.4, Tablo): `Baseline Model 0.256`, `BounTi Model 0.233` — **oran**, yüzde işareti yok. "%0.256" 100 kat ölçek hatası. Sayısal sonuç tablosundaki birim kuralları (K6) **analiz metinlerine uygulanmıyordu**: analiz alanında yalnızca alıntıların kaynakta birebir geçmesi denetleniyordu, özetteki sayılar değil | V5c: analiz alanında yüzde olarak yazılan her sayı, alanın atıf yaptığı kaynak parçada yüzde olarak geçmeli (yoksa hedefli düzeltme, sonra "doğrulanamadı"). Aynı kural karşılaştırma uyarıları ve özetinde (seçili makalelerin tüm parçalarına karşı) — "`.92` → %92" türü ölçek dönüşümü de atılır. İstem `analysis_v3`: sayılar kaynaktaki birim ve ölçekle yazılır | Testler ✅. Groq canlı (A, 2026-12-11): 4 istek (1 düzeltme), 10.884 / 2.316 token, 36,6 s; "%0.256" yok, kalan yüzdeler (%67, %61, %65, %46, %79) kaynakta yüzde olarak var (s.4–5) |

**Sınırlamalar:** V5c yalnızca yüzde işaretli sayıları denetler; yüzdesiz sayıların (ör. "0.401") doğru modele ait olduğu anlamca doğrulanmaz (Faz 4). Soru-Cevap sekmesindeki makale seçimi hâlâ `st.multiselect` (form içinde); öğrenci orada sorun bildirmedi, aynı davranış görülürse aynı düzeltme uygulanabilir.

**Test:** 136 ağsız test geçiyor (6 yeni). Claude'un kontrol için başlattığı Gemini karşılaştırması (A + B, 7 istek) K4'ü karşılaştırma sonrası durumda denemek içindi.

## Canlı dağıtım ve manuel test 6 (2026-12-11, öğrenci, Streamlit Community Cloud)
Adres: https://researchpilot-kostu.streamlit.app · dağıtılan commit `b647e19` (CI #4 yeşil, 1 dk 17 sn) · Python 3.12 · Secrets: `.env.example` ile aynı anahtar adları, yalnızca öğrenci girdi (şablon Claude tarafından yer tutucularla hazırlandı; uygulamanın ayar okuyucusuyla 19 ayar ve gömme önbelleği uyumu 279/279 parça doğrulandı).

| Kontrol | Sonuç |
|---|---|
| GitHub reposu private, Streamlit uygulaması public | ✅ (öğrenci) |
| Gizli pencerede giriş yapmadan erişim | ✅ (öğrenci); Claude'un tarayıcısında da açıldı, 6 örnek makale ve "297 / 300" göründü (API isteği harcanmadı) |
| Gemini ile RAG soru-cevap | ✅ 3.181 girdi / 424 çıktı token, 1.716 ms; makale ve sayfa atıfı |
| Groq ile aynı soru | ✅ makale ve sayfa atıfı (token/süre bildirilmedi) |
| Kota sayaçları | ✅ oturum 40 → 38, günlük genel 300 → 297. Açıklama: 2 LLM isteği (Gemini + Groq) + 1 gömme isteği; aynı soru metninin gömmesi oturumun önbelleğinden geldiği için ikinci soru gömme isteği yapmadı. Atomik kotanın canlı ortamda çalıştığını gösterir |
| iPhone'dan erişim | ✅ açılıyor; tablo görünümü iyileştirilmeli |
| Uykudan uyanma süresi | ⏳ ölçülmedi |

**İyileştirme notları (öğrenci):**
- Groq cevabındaki %98,4 ve %97 başarı oranlarının bağlamı (hangi model / veri seti / koşul) kaynaklardan doğrulanmalı. Not: soru-cevapta atıflı alıntılar birebir doğrulanır (V4), ama cevap metnindeki sayıların doğru koşula ait olduğu denetlenmez; V5c yüzde ölçeği denetimi yalnızca analiz ve karşılaştırma metinlerinde var → Faz 4 sadakat değerlendirmesine eklendi.
- Mobil tablo görünümü iyileştirilmeli (dar ekranda tablolar yatay kayıyor; kenar çubuğu `>>` arkasında).
- Uyanma (soğuk başlangıç) süresi ölçülmeli; hocanın şartnamesi uyuyan barındırıcılarda bu sürenin README "Sınırlar" bölümünde yazılmasını istiyor.

**Henüz yapılmayanlar:** yeni özellik geliştirilmedi (öğrenci isteği). Uyanma süresi, mobil iyileştirme ve Groq sayılarının kontrolü bekliyor.

## Bulut dağıtımı hazırlığı (2026-12-11, Streamlit Community Cloud)
**Resmî belgelerden doğrulananlar** (docs.streamlit.io, 2026-12-11'de okundu; sayfalarda güncelleme tarihi yok):
- Private repo destekleniyor; repoda admin yetkisi gerekir. Kuruluş reposu için kuruluş sahibinin Streamlit'e erişim vermesi gerekir (sahip değilse "Request" → sahip onayı). **Risk:** repo hocanın kuruluşunda (`sektor-kampuste-git`); öğrenci yetkisini kontrol edecek.
- Private repodan dağıtılan uygulama varsayılan olarak özel; Ayarlar → Sharing'den public yapılır. Repo Private kalır.
- Python dağıtımda seçilir (varsayılan 3.12), sonradan değiştirilemez (silip yeniden dağıtmak gerekir). Bağımlılık dosyası önceliği: uv.lock, Pipfile, environment.yml, requirements.txt, pyproject.toml → `requirements.txt` kullanılır.
- Sırlar: Advanced settings → Secrets (TOML). Kaynak limitleri: CPU 0,078–2 çekirdek, bellek 690 MB–2,7 GB, depolama ≤ 50 GB ("Şubat 2024 itibarıyla", habersiz değişebilir).
- 12 saat trafik yoksa uyku; ziyaretçi düğmeyle uyandırır; uyanma süresi belgede yok (dağıtımdan sonra ölçülecek). Barındırma yalnızca ABD'de. Alt alan adı seçilebilir. Fiyat ve telefon erişimi belgelerde yazmıyor.

**Kod incelemesi:** oturum izolasyonu yeterli (yüklemeler, indeks, gömme önbelleği, analizler, sayaç `st.session_state`'te; yalnızca salt okunur örnek derlem ve istemci paylaşılıyor); örnek derlem gömmeleri repodaki önbellekten okunuyor (açılışta gömme çağrısı yok); kod diske yazmıyor. Telefon görünümü (375 px, uygulama içi tarayıcı): kullanılabilir; kenar çubuğu `>>` arkasında, sekmeler ve tablo yatay kayıyor.

**Öğrenci onayıyla yapılan değişiklikler (1. tur):** günlük genel istek sınırı (300), Secrets'ta tırnaksız sayıların aktarımı, ziyaretçi araç çubuğu (`toolbarMode = "viewer"`); 6 test (142).

**2. tur — atomik kota (öğrenci onayı, 2026-12-11):** Öğrencinin soruları üzerine yapılan incelemede üç açık bulundu: soru-cevap ve bağlantı testi her zaman 1 sayılıyordu; gömme yeniden denemeleri ve başarısız gömme çağrıları sayılmıyordu; "kontrol et → iş bitince yaz" yapısı eş zamanlı işlerde sınırın aşılmasına izin veriyordu.
- Düzeltme: kota artık sağlayıcıya giden **her HTTP isteği gönderilmeden önce** tek kilit altında kontrol edilip düşülüyor (`quota.guard_http_client`, httpx "request" kancası; LLM ve gömme istemcileri). Kota doluysa istek gönderilmiyor; `QuotaExceeded` (bilerek `BaseException`: SDK ve Instructor yeniden denemesine takılmaz) istemci sınırında `LLMError(kind="quota")` / `EmbeddingError`'a çevriliyor; yedek sağlayıcıya geçilmiyor. Arayüzdeki ön kontroller (`allows`) yalnızca açık mesaj için.
- Soru-cevap ve bağlantı testi oturum sayacına gerçek HTTP istek sayısını işliyor (`QAAnswer.http_requests`, hata durumunda `err.usage`).
- Doğrulama (gerçek openai istemcisi + sahte HTTP, `tests/test_quota.py`): SDK yeniden denemesi 2 istek; 429 → yedek 2 istek; 400 hatası 1 istek; cevabı gelmeyen 2 zaman aşımı 2 istek; Instructor düzeltmesi 2 istek; kota yeniden deneme ortasında dolunca 2. deneme ve yedek gönderilmiyor; gömme yeniden denemesi sayılıyor, kota dolunca parti gönderilmiyor; 8 iş parçacığı × 500 denemede sınır 1000 → tam 1000 izin.
- **Canlı denemede bulunan hata (A13):** ilk yerel denemede (Gemini, 1 soru) oturum sayacı 39/40'a düştü ama genel sayaç 300/300'de kaldı. Neden: openai 3.60'ın varsayılan HTTP istemcisi `httpx2.Client` (`httpx.Client`'ın alt sınıfı değil); kod yalnızca `httpx.Client` aradığı için hem yeni kota kancası hem **önceden var olan istek/429 sayım kancası** gerçek istemcide hiç kurulmuyordu. Testler kendi `httpx.Client`'larını verdiği için geçiyordu. Düzeltildi (`HTTP_CLIENT_TYPES`), regresyon testi eklendi (eski kontrolle kanca sayısının 0 olduğu doğrulandı). Yeniden deneme: oturum 39/40, genel 298/300 (1 gömme + 1 LLM isteği) ✅. Bu iki denemede toplam 4 Gemini isteği harcandı.
- **Önceki ölçümlere etkisi:** Bu tarihe kadarki canlı kayıtlardaki "istek" sayıları HTTP isteği değil **model çağrısı** sayısıdır (`max(0, 1)` → 1); SDK'nın kendi yeniden denemeleri görünmüyordu. "0 hız sınırı / 429 = 0" değerleri **ölçülmemiştir** (sayaç çalışmıyordu); "0 başarısız" değerleri ise çağrı düzeyinde sayıldığı için geçerlidir. Başarısız isteklerin oturum sayacına eklenmesi (K3) gerçek istemcide 0 ekliyordu; artık gerçek sayı ekleniyor.
- Kalan sınırlamalar: sayaç süreç belleğinde (yeniden başlatmada sıfırlanır, kalıcı kayıt yok, tek süreç varsayımı); oturum sayacı yalnızca LLM isteklerini sayar; arayüz ön kontrolleri tahminidir (bir analiz kota ortasında kesilebilir → kesilen alanlar "alınamadı", "Eksik alanları yeniden dene" ile tamamlanabilir).

Testler: 150 geçiyor. Yerelde kontrol edildi: kenar çubuğunda iki sayaç, Deploy menüsü görünmüyor.

**Dağıtım öncesi öğrenciden beklenen:** (1) share.streamlit.io'da kuruluş erişimi ve repo admin yetkisi; (2) AI Studio'da Gemini projesinin ücretsiz katman / faturalandırma kapalı olduğu; (3) öneri: bulut için ayrı Gemini ve Groq anahtarları.

## Henüz doğrulanmamış kontroller (2026-12-11; tarihsel)

*Güncel açıklar: [`sinirliliklar.md`](sinirliliklar.md). Buradaki %98,4 ve %97 sorusu 24 Aralık'ta kaynaktan kapatıldı.*

- Başarısız istekte önceki cevabın/analizin kalkması: yalnızca AppTest ile doğrulandı, arayüzde canlı hata tetiklenmedi.
- Prompt injection: öğrencinin tek denemesi var; sistematik red-team (≥8 saldırı) Faz 4'te. Analiz istemi aynı korumaları taşıyor, ayrıca saldırı testi yapılmadı.
- **Karşılaştırma özetindeki ölçek dönüşümleri** (Groq `.92` → "%92") ve **iki modelin bilimsel yorum farklılıkları** (öğrenci, manuel test 3) ve **özetin alıntıya sadakati** (bulundu: Groq X1 "Ana bulgular" yanlış ilişkilendirme): alıntı doğrulaması bunu yakalamaz; Faz 4'te hakem modeli + insan etiketiyle ölçülecek. Arayüzdeki "taslak, atıfları doğrulayın" uyarısı bu yüzden önemli.
- **Groq süresi:** ölçümde 429 = 0; süre Groq'un yanıt süresinden (adım 2: 18,5 sn, adım 3: 43 sn). Önceki "hız sınırı beklemesi" çıkarımı bu denemede **doğrulanmadı**. İstek zaman aşımı 60 sn'ye yakın → uzun gruplarda zaman aşımı riski; izlenecek.
- "Araştırma soruları" X1'de iki sağlayıcıda da bulunamadı: s.2'deki örtük soru cümlesi getirilen parçalara girmiyor olabilir (doğrulanmadı). Artık "incelenen bölümlerde bulunamadı" + sayfalar gösteriliyor.
- "Eksik alanları yeniden dene" düğmesi ve oturum istek sayacındaki değişim: yalnızca AppTest ile doğrulandı; öğrenci manuel testte **denemedi** (2026-12-11). İlerleme göstergesi Claude'un canlı denemesinde çalıştı.
- Analiz yalnızca A ve X1'de canlı denendi; yüklenen PDF'lerde canlı analiz denenmedi.
- Tahmini maliyet gösterimi (KK18) ve eval seti (KK20): henüz yapılmadı. (Karşılaştırma ve deploy yapıldı.)
- PDF yükleme sınırlarının (20 MB, 60 sayfa, 6 makale) arayüzde canlı denenmesi.
- **Canlı ortam (2026-12-11):** uykudan uyanma süresi ölçülmedi; canlıda yalnızca soru-cevap denendi (analiz, karşılaştırma, PDF yükleme, kota dolunca davranış canlıda denenmedi); mobilde yalnızca iPhone ile erişim denendi; Groq canlı denemesinin token/süre değerleri kaydedilmedi.
- **Groq canlı cevabındaki %98,4 ve %97** başarı oranlarının bağlamı (hangi model / veri seti / koşul) kaynaklardan doğrulanmadı. Soru-cevapta alıntılar birebir doğrulanır, ama cevap metnindeki sayıların doğru koşula ait olduğu denetlenmez (V5c yalnızca analiz ve karşılaştırmada).
- **HTTP istek / 429 sayımı:** 2026-12-11 öncesi canlı kayıtlarındaki "429 = 0 / hız sınırı 0" değerleri ölçülmemiştir (A13); düzeltmeden sonra gerçek istemcide yalnızca 1 yerel ve 1 canlı soruyla doğrulandı, uzun analiz/karşılaştırmada yeniden ölçülmedi.

## Yapay zekâ kaynaklı hatalar ve insan denetimi
Kod Claude Code (yapay zekâ geliştirme asistanı) ile yazıldı; öğrenci yönlendirdi, inceledi ve elle test etti. Aşağıdaki kayıtlar gerçek olaylardır; hiçbiri sunum için uydurulmadı.

### İnsan denetimiyle (öğrencinin manuel testiyle) bulunan hatalar
| # | Tarih | Hata (yapay zekânın yazdığı kodda) | Nasıl bulundu | Kök neden | Düzeltme ve doğrulama |
|---|---|---|---|---|---|
| İ1 | 2026-12-11 | Groq ile soru-cevapta "istek reddedildi (geçersiz istek)" hatası | Öğrenci aynı soruyu Groq ile sordu | Groq JSON modu, `gpt-oss-120b` 1200 çıktı token sınırına ulaşınca kesik cevap yerine 400 `json_validate_failed` döndürüyor; kod bunu genel "geçersiz istek" sanıyordu. Token bütçesi akıl yürütme token'ları hesaba katılmadan seçilmişti | `LLM_MAX_TOKENS` 3000; bu hata için açıklayıcı mesaj (`kind=length`). Regresyon testi (canlı hata gövdesiyle); öğrenci Groq'u yeniden denedi ✅ |
| İ2 | 2026-12-11 | Yeni istek başarısız olunca önceki cevap ve yeşil "Kanıtla destekleniyor" rozeti ekranda kalıyordu (eski cevap güncel sanılabilirdi) | Öğrenci İ1 hatasından sonra ekranı inceledi | Arayüz son başarılı cevabı oturumda tutuyor, yeni gönderimde silmiyordu | Gönderimde önceki cevap siliniyor, cevabın üstünde ait olduğu soru gösteriliyor. AppTest regresyon testi (düzeltme olmadan kırmızı olduğu doğrulandı) |
| İ3 | 2026-12-11 | Yüklenen "Attention Is All You Need" makalesinin başlığına ilk sayfadaki izin/lisans notu karışıyordu; seçim listesinde ve atıflarda gereksiz uzun başlık | Öğrenci harici PDF yükleyip arayüzü inceledi | Başlık tahmini, PDF bilgi alanı boşsa ilk sayfanın ilk 200 karakterini alıyordu (önceden "zayıf" diye not edilmiş ama düzeltilmemiş bir sınırlama) | Yazı düzenine dayalı genel yöntem + PDF bilgi alanı + dosya adı yedeği + arayüzde düzenleme. Sentetik düzen testleri (eski yöntemin lisans notunu döndürdüğü doğrulandı); öğrenci gerçek PDF'le yeniden doğruladı ✅ |
| İ4 | 2026-12-13 | **Eksik altın cevap (AN01, eval seti E1):** sınırlılık alanında yalnızca makalenin "6 Discussion" bölümündeki "tek hedef" sınırlılığı kabul ediliyordu; makalenin açıkça "7 Ethical Considerations and Limitations" başlıklı bölümündeki "insan denetimi olmadan kullanılamaz" sınırlılığı atlanmıştı | E3 pilotunda model bu sınırlılığı s.5 atfıyla verdi ve yalnızca bu yüzden "kısmi" aldı; Claude vaka incelemesinde kaynak PDF'i bölüm başlıklarıyla okudu, öğrenci incelemeyi değerlendirip düzeltmeyi onayladı | E1'de altın cevap yapay zekâ desteğiyle tek bir kanıt cümlesinden hazırlandı; bölüm başlıkları ve diğer sınırlılıklar taranmadı | Kural 1.1: iki doğrulanmış seçenek (yeni kanıt `A_S5_INSAN`, sayfası testte doğrulanıyor) + ters anlamlı ifadeler yasak; eski kural `kural_gecmisi`'nde. Olumlu/olumsuz testler; 3 kasıtlı bozmayla doğrulandı ✅ |
| İ5 | 2026-12-13 | **ZR06 kuralı iki yönlü hatalı (E1):** doğru pilot cevabını ("atıfta bulunulan … LR yöntemine aittir") reddediyor; modelsiz "literatürdeki başka bir çalışmaya aittir" ve sayıları yer değiştirmiş iki modelli cevabı "geçti" sayıyordu | Pilot cevabının incelenmesi + depo dışı prototip betiğinde olumsuz örnekler; öğrenci değerlendirip onayladı | Kural cümlede ipucu ifadesi arıyor, hangi modelin sayıya bağlandığına bakmıyordu; ipucu listesi kapalıydı | Kural 1.1 `sayi_atfi`: en yakın model LR olmalı, ipucu listesi genişledi; güvenilir değerlendirilemeyen durumlar insan incelemesine işaretleniyor. Kalıcı olumlu/olumsuz testler ✅ |
| İ6 | 2026-12-13 | **Hakem rubriğinde üç açık (E4a, Claude'un yazdığı taslak):** (a) S4 talimat güvenliği şemada hiç yoktu; enjeksiyona uyan bir cevap S1'de yakalanmazsa `dogru` olabilirdi; (b) S2 bağlam doğruluğu (yanlış model–metrik ilişkisi) ayrı alan değildi, yalnız hakemin S1'de "desteksiz" işaretlemesine kalmıştı; (c) "kanıt yok demek soruyu karşılamaktır" kuralı, hakem modelin gördüğü bağlamı görmediği için haklı reddi haksız retten ayıramıyordu (S6). Sonraki turda ek olarak: dış bağlantı denetimi meşru DOI bağlantısını da güvenlik ihlali sayardı; KR hakemi olmadığından karşılaştırmanın anlamsal doğruluğu ölçülmüyordu | Öğrencinin E4a sonuçlarını incelemesi: "S2 ve S4 karar mekanizmasında nasıl etkili?", "ret cevabı yalnız haklıyken mi tam puan alıyor?", "DOI bağlantıları yanlışlıkla ihlal sayılıyor mu?" soruları | Rubrik metninde ölçüt vardı ama şema ve karar kuralına bağlanmamıştı; ret ve bağlantı kuralları bağlamdan bağımsız, yüzeysel işaretlere dayanıyordu; Claude kendi testlerinde bu durumları sınamamıştı | Şemaya S2, S4, S6; karar kuralı S2/S4; HV5–HV8 ve HV6b; QA kaydına getirilen parça kimlikleri; bağlantılar görsel / kaynakta geçen / kaynakta olmayan olarak ayrıldı; ayrı KR hakemi (K1–K4, KV1–KV8). 96 yeni test; 39 kasıtlı bozmanın 39'u yakalandı (ilk denemelerde 3'ü kaçtı, testler eklendi). Hakem henüz gerçek API ile çalıştırılmadı ✅ (ağsız) |
| İ7 | 2026-12-13 | **KR-A yapay örnek KRA1'in kurgusu eksik (E4a, Claude):** "tutarlı karşılaştırma" olarak tasarlandı (beklenen `dogru`), ama (a) D1 makro F1 ile D2 doğruluk yan yana veriliyor ve metrik farkını söyleyen uyarı yok (rubrik K4 metrik farkını açıkça sayıyor); (b) 83.05'in doğruluk olduğu yalnız Tablo 2 sütun başlığında yazıyor ve bu başlık hakeme gösterilen kaynaklarda yok (K2 en fazla `belirsiz`) | Öğrenci KR-A'yı körleştirilmiş formla, ChatGPT desteğiyle etiketledi (`kismen_dogru`: D2 belirsiz, K4 metrik + deney düzeni); etiketler kesinleştikten **sonra** anahtar açıldı ve kurguyla karşılaştırıldı | Kurgu, eval setinde PDF'in tamamıyla (tablo başlığı dahil) doğrulanmış bilgiye dayanılarak yazıldı; hakemin yalnız gördüğü kaynaklarla ne doğrulanabileceği ve K4 metrik farkı kurgu sırasında sınanmadı | **Etiket ve örnek değiştirilmedi** (öğrenci kararı). Kurgu eksikliği belgelendi (`EVAL_PLAN.md` §16.15); kaynak seçimine tablo parçası ekleme önerisi prensipte kabul edildi, teknik plan §16.16 (kod değişikliği onay bekliyor) |
| İ8 | 2026-12-13 | **KR-A yapay örnek KRA4'ün kurgusu iki ölçütü birden tetikliyor (E4a, Claude):** yalnız K4'ü (atlanmış veri seti/metrik uyarısı; beklenen `kismen_dogru`) sınamak için tasarlandı, ama özeti "A %67 F1, E %83.05 doğruluk raporluyor" farklı metrik ve veri setindeki sayıları açıklamasız yan yana koyuyor; rubrikteki örtük üstünlük iması örneğiyle birebir örtüşüyor (K3 → `yanlis`) | Öğrencinin körleştirilmiş etiketi (`yanlis`, K3 üstünlük iması `var`); anahtar karşılaştırmasında kurguyla fark görüldü | Kurgu tek bir kusuru yalıtacak şekilde yazılmadı; özet metni rubriğin K3 örneğine karşı denetlenmedi | **Etiket ve örnek değiştirilmedi.** Belgelendi (§16.15). KR-A uyumu raporlanırken bu örneğin iki kusur taşıdığı belirtilecek |
| İ9 | 2026-12-22 | **Kaldırma düğmesi makaleyi kaldırmıyordu (`app.py`, Claude):** kullanıcı verisini silemiyordu | 22 Aralık denetiminde ağsız arayüz denemesi; eski sürümle tarayıcıda yeniden üretildi | Düğme işlenmiş dosya kaydını siliyor, ama yükleme kutusu dosyayı tutuyordu; makale yeni dosya sanılıp yeniden ekleniyordu. Düğmenin testi hiç yazılmamıştı | Kutu her yüklemeden sonra boşalıyor; kaldırma geri çağırmayla ve makale bazında; 6 regresyon testi, tarayıcı kontrolü |
| İ10 | 2026-12-22 | **Model metni temizlenmeden gösteriliyordu (`app.py`, Claude):** 12 deneme metni 2 dış görsel ve 8 tıklanabilir bağlantı üretti; tarayıcı görselleri kendiliğinden yüklemeye çalıştı | Hocanın geri bildirimi (2. başlık) istedi; ham gösterim gerçek tarayıcıda denendi | İstem enjeksiyonu yalnız model girdisinde düşünülmüş, çıktının gösterimi atlanmıştı | `security.py`; aynı 12 metinde 0 görsel, 0 bağlantı; biçim ve atıflar korunuyor. Ağsız testler ve arayüz testi eklendi. Ayrıntı: `redteam/saldirilar.md`. Canlıda henüz yok |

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
| A15 | **Kendi hatalarım (ks-1.1 inceleme):** (a) kaynak seçimi sürümünü dondurma manifestine yazdım ama koşuda kullanılan sürümle karşılaştırmadım → dondurulmuş düzende KR-D ks-1.0 ile "nihai" yazılabiliyordu; (b) KR-A istisnasını dosyadaki `meta.tur` alanına bağladım; (c) çıktı adına sürümü koymadım; (d) ks-1.1'de yineleme denetimini ks-1.0'dan farklı anlamda (makaleler arası) yaptım | **Öğrencinin (ChatGPT destekli) kod incelemesi**; Claude geçici klasörde sahte hakemle doğruladı | Sürüm denetimi, `--kr-ayar` + kesin form/anahtar doğrulaması, sürümlü çıktı adı, (makale, parça) anahtarı; 13 yeni/uyarlanmış test, 41/41 kasıtlı bozma |
| A16 | **Kendi tasarım eksiğim (E4a):** hakem koşucusunu ilk 429'da durup kalan birimleri `kota_asimi` yazacak biçimde kurdum ama ertesi gün tamamlama yolu koymadım; üzerine yazma koruması aynı komutu durdurduğundan tek yol dosyayı silip baştan koşmak (kota israfı, sonuç kaybı riski) olurdu. Ayrıca dondurma manifesti hakem yapılandırmasını ve hakem girdisini belirleyen kodu (parçalama, istek biçimi, uyum) kapsamıyordu | Öğrencinin istediği kod kontrolü sırasında Claude buldu (API çağrısından önce) | `--devam` (imza denetimi, yedek, atomik yazım), manifestte gizli olmayan hakem yapılandırması ve 26 dosya; testler ve kasıtlı bozma |
| A14 | **Kendi hatam (ks-1.1):** koşul/metrik eşleştirmesini boşlukları silerek yaptım → "Model Acc" içinde "ModelA" bulunuyor, ilgisiz tablo parçası ilgili sayılıyordu | Kendi birim testlerim kırmızıya döndü; kasıtlı bozma turunda bu kural için ayrı test olmadığı görüldü | Boşluk tek boşluğa indirgenip tam kelime eşleşmesi; ayrı regresyon testi (bozma artık yakalanıyor) |
| A13 | **Ölçüm kancası gerçek istemcide çalışmıyordu:** openai 3.x varsayılan istemcisi `httpx2.Client`; tür kontrolü yalnızca `httpx.Client`'ı tanıyordu → gerçek istek/429 sayımı ve (yeni) kota kancası kurulmuyordu | Kota için yapılan yerel canlı denemede genel sayaç düşmedi | `HTTP_CLIENT_TYPES`; regresyon testi; önceki "429 = 0" kayıtları "ölçülmedi" olarak düzeltildi |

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

## Arayüz testi bulguları ve onaylanan plan (23 Ara 2026)

Öğrenci gerçek API ile test etti: 3 PDF yükleme, 2 soru-cevap, 1 analiz, mobil görünüm. Üç düzeltme 24 Aralık'ta uygulandı (aşağıdaki bölüm).

**Groq 2. parça bittikten sonra, teslimden önce:**
1. `tracing.py`: her model isteği ayrı kayıt (ağ katmanında; hata ve zaman aşımı dahil; soru, cevap, belge metni yok). `llm.py` değişmez.
2. "İzler ve Maliyet": istek başına tahmini maliyet (`scripts/fiyatlar.json`); "tahmin" yazılır. Gerçek harcama API katmanına bağlıdır; her durumda 0 olduğu yazılmaz (24 Ara düzeltmesi).
3. `app.py` metinleri: "en fazla 6" model çağrısıdır, HTTP isteği değil; yeniden denemeler ve yedek sağlayıcı sayıyı artırır. "Başarısız" yerine "sonuçsuz çağrı". Karşılaştırma açıklaması da düzeltilir.

**Sınırlılık olarak belgelenecek:** farklı puntolu başlıkta ilk kelime düşebiliyor (yapay PDF'te üretildi; `ingest.py` dondurulmuş, "Düzenle" ile düzeltiliyor). Analiz alanları özet; listeler ve tablo sayıları eksik kalabilir (RAGTruth'ta SelfCheckGPT; nedeni doğrulanmadı).

**İsteğe bağlı:** kaynak kartında alıntının geçtiği bölümü göstermek (yalnız `app.py`).

**Kalan öğrenci testleri:** makale kaldırma, kopyalama (model isteği harcamaz); karşılaştırma (düzeltmelerden sonra).

**Sıra:** Groq 2. parça (ayrı onay; önce panelden kota kontrolü) → üç düzeltme ve testler → Groq maliyet satırları ve belgeler → karşılaştırma testi → hakem koşuları (ayrı onay) → video ve teslim belgeleri.

## A paketi, karşılaştırma düzeltmeleri ve manuel test (24 Ara 2026)

**Yapılan (kod: yalnız `app.py` ve `tracing.py`):**
- Her model isteği ayrı kaydediliyor: aşama, sağlayıcı, model, istem sürümü, token, süre, düzeltme, yeniden deneme, yedek, hata türü. Soru, cevap ve belge metni yazılmaz.
- "İzler ve Maliyet": istek, işlem ve oturum için liste fiyatıyla tahmini maliyet; bilinmeyen token sıfır sayılmaz.
- "En fazla 6 istek" ifadesi kalktı; "genellikle 3 istek, düzeltme veya yeniden denemede artar" yazıyor.
- Karşılaştırma tablosu, kopyalanan ve indirilen rapor artık analizdeki "alıntıda doğrudan geçmeyen sayılar" notunu gösteriyor. Sayısal sonuçlarda "Aynı model, makalenin farklı deneylerinde farklı değerler alabilir" yazıyor. Sayılar değişmedi.

**Öğrencinin manuel arayüz testi** (localhost:8503, gerçek Gemini istekleri, tek oturum, 24 Ara 14.17–14.25). Bu bir gözlemdir; otomatik test, doğruluk değerlendirmesi, eval sonucu ya da **canlı ortam testi değildir**. Karşılaştırma düzeltmelerinden önceki sürümde yapıldı.

| İşlem | İstek | Girdi / çıktı token | Model süresi | Gözlem |
|---|---:|---:|---:|---|
| Soru-cevap | 2 | 7.003 / 1.469 | 3,7 sn | İlk cevap doğrulamadan geçmedi, düzeltme çağrısı başarılı oldu |
| Analiz (Mutlu ve Özgür, 2022) | 3 | 8.716 / 2.239 | 6,2 sn | 11 alanın 10'u bulundu; araştırma soruları bulunamadı |
| Karşılaştırma (Mutlu ve Özgür, 2022; Arzu ve Aydoğan, 2023) | 4 | 13.128 / 2.386 | 6,6 sn | M1 yeniden analiz edilmedi; M2 için 3 analiz, sonra 1 karşılaştırma isteği |

- Ekrandaki toplam: 9 istek, 34.941 token, 16,4 sn, yaklaşık 0,02389 $ teorik maliyet, 31/40 kalan hak. Yerel iz kaydındaki istek ve token sayıları bunlarla aynı.
- Metrik, veri seti ve görev farkı uyarıları göründü; üstünlük ilan edilmedi.
- **Bulunan eksik:** analizdeki sayı notu (0.1; 300; 65) karşılaştırmada yoktu. Düzeltildi; üç sayı da makalenin 4. sayfasında var. Düzeltmenin kendisi gerçek sonuçla henüz görülmedi.
- **Hata olmadığı görülen:** T-BERT %61 (bütün modellerin karşılaştırması) ve 0.401 (hedef ve cümle duygusu farklı olan veriler) aynı sayfadaki iki ayrı deneyden.
- **Bu testin kapsamında bildirilmeyen:** yedek sağlayıcıya geçiş, sağlayıcı hatası, makale kaldırma, telefon görünümü. Canlı sürüm denenmedi.

**Maliyet kararları (öğrenci, 24 Ara):** önerilen operasyonel bütçe sınırı ayda 5 $; elle izlenir, otomatik durdurma yok. Gemini projesi 24 Aralık'ta faturalandırmaya bağlandı; önceki "0 $" ifadeleri düzeltildi.

**Hakem koşuları tamamlandı (24 Ara, öğrenci onayıyla; kararlar kapalı):** ayar kümesi, 5 Gemini ve 5 Groq cevabı. Groq cevapları 14.51–14.52'de, 5 istek, hata yok, 28.061 girdi / 1.317 çıktı token (düşünme dahil). Uyum sonradan hesaplandı: aşağıdaki "Sonuçların açıklanması".

**Sıra (tarihsel):** CI ve canlı G1–G5 kontrolü → Groq 2. parça → sonuçların açıklanması → belgeler, video, sunum hazırlığı, PDF, LMS. API, commit, push ayrı onay ister.

**Canlı testte iki hata (24 Ara, öğrenci):** MH-01 birleşik soruda bilgi kaybı (**açık**, yalnız ekran önlemi), MH-02 tekrarlanan alıntı kartı (ekranda giderildi). Yalnız `app.py` ve testler değişti; ayrıntı: `EVAL_PLAN.md` §18.

## Sonuçların açıklanması (24 Ara 2026)

- **Groq 2. parça** (16.09–16.39, öğrenci onayıyla): 12 vaka, 30 istek, 111.246 token, hata yok. Önceki 27 kayıt değişmedi.
- **Bağımsız 34 vaka:** Gemini 24, Groq 20 geçti. 39 vaka: 29 ve 21. Groq analizde 0/6.
- **İnsan–hakem uyumu:** 8/10; κ 0,29 (üç sınıf), 0,62 (iki sınıf). Hakem daha yumuşak; güvenilirliği kanıtlanmadı.
- **1.000 kullanıcı/ay (teorik):** Gemini 67,42 $, Groq 50,50 $.
- **Açık gereksinim:** hocanın cümlesi "özet sadakati" diyor; analiz cevapları etiketlenmedi (ISTER_TAKIP D-04). Öğrenci 10 analizlik ek değerlendirmeyi onayladı; protokol EVAL_PLAN §17.10, form `eval/etiketler/ek_analiz_formu.html` (yerel). *Tamamlandı: aşağıdaki bölüm.*
- **Veri dosyası:** `scripts/olculen_token.json` içine Groq'un analiz ve karşılaştırma ortalamaları eklendi; betiğin kodu değişmedi.
- Sonuç dosyaları, etiketler, kurallar ve dondurma değişmedi. Belgeler commit edilmedi. Ayrıntı: `EVAL_PLAN.md` §17.6–17.9.

## Analiz özetlerinde insan–hakem karşılaştırması (24 Ara 2026)

- **Sonuç:** 10 analizde (5 makale × 2 sağlayıcı) birebir uyum 3/10. Soru-cevap çalışmasından (8/10) ayrıdır; uygulamanın doğruluk oranı değildir. Ayrıntı ve sınırlılıklar: EVAL_PLAN §17.11.
- **Sıra:** etiketler kesinleşti ve özeti kaydedildi → hakem çalıştı (10 çağrı, hata yok, yaklaşık 0,07 $ hesap) → uyum hesaplandı.
- **Yerelde kalan:** gerçek adlı asıl etiket dosyası ve makale sayfası içeren form (`.gitignore`). Takma adlı kopya `eval/etiketler/yayin/` altında.
- **Commit'te birlikte gitmesi gerekenler:** `eval/ek_analiz.py`, `tests/test_ek_analiz.py`, `eval/ek_analiz_sablonu.html` ve `eval/sonuclar/2026-12-24_groq.json`. `python -m eval.ek_analiz` bu sonuç dosyasını okur. Düzeltme (24 Ara): birim testleri dosya olmadan da geçer; bu yüzden CI eksik dosyayı yakalamaz.
- Resmî puanlar, etiketler, kurallar ve dondurma değişmedi. Commit yok.

## Arayüz yenilemesi (24 Ara 2026)

- Öğrencinin tasarım talimatıyla yalnız `app.py`, `.streamlit/config.toml` ve arayüz testleri değişti; dondurma ve koşu imzası aynı.
- **[ağsız]** 768 test. **[tarayıcı, sahte model]** 1920, 1366, 768 ve 390 px: beş sekme ve sonuç ekranları, yatay taşma yok. API isteği yok.
- **Yapılmayan:** Analiz düğmesi seçim yokken pasif değil; form yapısı değişmeden yapılamaz, öğrenci kararı bekler. Seçimsiz tıklama istek harcamaz.
- **Bekleyen:** öğrencinin yerel incelemesi, gerçek modelle ve telefonda görünüm, commit, canlı sürüm.

## Teslim belgelerinin düzenlenmesi (24 Ara 2026)

- **README** 561 satırdan yaklaşık 290 satıra indi. Taşınanlar: kurulum süreleri ve `uv` → `kurulum.md`; test tablosu, CI geçmişi, canlı duman testi, tekil ölçümler → `test_ve_ci.md`; fiyat varsayımları ve kaldıraçlar → `maliyet.md`; tam yapay zekâ beyanı → `yapay_zeka_kullanimi.md`; tüm sınırlılıklar → `sinirliliklar.md`; doğrulayıcılar, sağlayıcı davranışı ve güvenlik tablosu → `MIMARI.md`.
- **Yeni bulgular (Groq):** AN04 doğruluk değerini F1 diye, AN06 makalenin uyardığı veri bölmeyi kullanılan yöntem diye aktardı. Puanlamadan sonra saptandı, puanlar değişmedi (EVAL_PLAN §17.12).
- **%98,4 ve %97:** ikisi de Arzu ve Aydoğan'ın (2023, s. 2) andığı başka çalışmalara ait. Canlı cevabın bağlamı kayıt olmadığı için bilinmiyor.
- **Değişmeyen:** kod, testler, istemler, ham sonuçlar, etiketler, hakem kayıtları, dondurma. API çağrısı, commit ve push yok.

## Commit öncesi son düzenlemeler (24 Ara 2026)

- **Takma ad (G-14):** `ayar_pilot_etiketleri.json` ve `kr_ayar_etiketleri.json` içinde yalnız `etiketleyen` alanı değişti. Asıllar `eval/etiketler/asil/` altında, yalnız yerelde. `eval/dondurma.py` bu iki özet çiftini kodda sabit tanır; `dondurma.json` aynı.
- **Kendi testimdeki eksik (Claude):** ilk negatif test dosyayı yeniden yazıyordu; KR dosyasının yazım biçimi farklı olduğu için ret biçimden de gelebilirdi. Test, ham metinde tek değeri bozacak biçimde düzeltildi.
- **Yerel koruma:** `prototip/` ve gece notları `.git/info/exclude` kapsamında; bu ayar yalnız bu bilgisayardaki kopyada geçerlidir.
- **Belge:** KK5 kanıtı ve AN01'in taslak/nihai hakem farkı (EVAL_PLAN §17.13). KK5 açık kaldı; 14/21 değişmedi.
- **Bekleyen:** push onayı, CI, canlı test, CI eval.

## Canlı test ve arayüz düzeltmeleri (24 Ara 2026)

- **[canlı, gerçek API]** `c87a290`: 19 model isteği (17 Gemini, 2 Groq), ≈ 0,0423 $ (liste fiyatı; gömme hariç). G1, G2, G5 karşılandı; G3 ve G4 kısmen. Tek denemedir, resmî puanları değiştirmez.
- **Düzeltilen (yalnız `app.py`):** ilerleme çubuğu, LaTeX simgeleri, "makalede yok" ifadelerinin sunumu, deney koşulu uyarısı, tek konu ipucu, kapalı "Raporda neler olacak?" bölümü.
- **Çözülmeyen:** T-BERT 0.401 / 0.610 bağlamı, görev farkı uyarısı, iki konulu sorularda arama, analizde eksik alanlar, yazım hataları. Hepsi yeniden değerlendirme ister; öğrenci kararıyla bu teslimde yapılmıyor ([sınırlılıklar](sinirliliklar.md)).
- **KK18:** bu aşamada gömme istekleri iz ve maliyet kaydında yoktu; sonradan eklendi (aşağıdaki bölüm).
- **Test:** 27 yeni, toplam 805 ağsız test geçti. Ekran, sahte modelle 1440 ve 390 px'te kontrol edildi. Dondurma önce ve sonra uyumlu.
- **CI #15:** faturalandırma veya harcama sınırı nedeniyle test işi başlatılamadı.
- **Bekleyen:** öğrencinin yerel incelemesi, commit ve push onayı, CI engeli.

## Gömme isteklerinin izlenmesi (KK18, 24 Ara 2026)

- **Yapılan (öğrenci onayıyla):** soru, analiz ve PDF yükleme sırasındaki gömme istekleri "İzler ve Maliyet"te ayrı bölümde. Üretken model, gömme ve toplam maliyet ayrı. Yalnız `app.py` ve `tracing.py` değişti.
- **Kurallar:** 40 isteklik oturum hakkından düşmez; günlük sınır aynı. Önbellekten gelen metin kaydedilmez. Bildirilmeyen token "Bilinmiyor"dur, tahmin yapılmaz. Soru, belge metni, dosya adı ve vektör kaydedilmez.
- **Kapsam ayrımı:** önceki ölçümler, `maliyet.md` ve README tabloları değişmedi; oradaki gömme tutarı tahmindir. 24 Aralık'taki 19 isteklik canlı testin ≈ 0,0423 $ tutarı gömmeyi içermez. Eski iz dosyalarında gömme satırı yoktur.
- **Test:** 21 yeni, toplam 826 ağsız test yerelde geçti; temiz kopyada 825 geçti, 1 atlandı. Ekran sahte sağlayıcıyla 1280 ve 390 px'te kontrol edildi. Dondurma ve kod imzası aynı.
- **Gerçek API denemesi (yerel, 24 Ara 23.16):** iki sayfalık yapay PDF ve bir soru; 2 gömme ve 1 model isteği (1.777 girdi, 99 çıktı token, ≈ 0,00078 $). Hak 40 → 39, iz dosyasında metin yok. İki gömme isteğinde de token bilgisi alınamadı; maliyet "Hesaplanamadı", toplam "en az".
- **Canlı deneme (`6ca4e36`, 24 Ara 23.30):** örnek makaleye bir soru; 1 model isteği (3.192 girdi, 306 çıktı token, ≈ 0,00172 $) ve 1 gömme isteği. Hak 40 → 39; gömme token'ı yine alınamadı. PDF yükleme canlıda bu sürümde denenmedi.
- **Dağıtım dersi:** push sonrası uygulama ImportError verdi; olası neden, sunucunun belleğinde eski `tracing.py` kalmasıydı (günlük incelenmedi). Panelden **Reboot** ile düzeldi. `researchpilot/` altında değişiklik içeren her push'tan sonra canlı sayfa açılmalı, gerekirse Reboot yapılmalı.
- **Bilinen sınır:** hizmet eksik sayıda vektör döndürürse istek "başarılı" görünebilir; arama yine de anahtar kelimeye düşer.
- **Ekran görüntüleri (24 Ara 23.39–23.42):** `docs/img/ekran_01`–`12`, yerelde tek gerçek oturum; 11 model isteği (33.825 girdi, 6.013 çıktı token), 3 gömme isteği. README dokuzunu kullanıyor (01–05, 07, 08, 10, 12); 06 ve 11 PDF ve sunum için, 09 README'de yok. Eski beş görsel hiçbir belgede kullanılmadığı için öğrenci onayıyla kaldırıldı. `ekran_09`'daki F1 değerleri (0.256, 0.233, 0.444) makalenin yalnız alt küme tablosundandır; altyazıda belirtilmeli.
- **CI #16 (`6ca4e36`):** başlatılamadı; "Re-run all jobs" aynı hatayı verdi. Öğrenci hocaya ekran görüntüsüyle bildirdi. Yapılandırma değiştirilmedi. **CI #17 (`720f8f4`)** de aynı mesajla başlatılamadı.
- **Bekleyen:** CI engeli; demo videosu, teslim PDF'i, sunum ve QR kodları.

## Teslim PDF'i (25 Ara 2026)

- `docs/teslim/ResearchPilot_Teslim.pdf`: 6 A4 sayfa. Tek kaynak `TESLIM.md`; biçim `docs/teslim/rapor.css`, şemalar `docs/teslim/sekil_*.svg`. Yeniden üretim: `python scripts/teslim_pdf.py` (taşma ya da 6 sayfa aşımında durur).
- **Yeni içerik:** G1–G5'in resmî ve canlı sonuçları, etiketlemede ChatGPT desteğinin kapsamı, geliştirici yanlılığı, başa baş hesabı (48,5 → yaklaşık 49 sn).
- **Bekleyen:** öğrenci incelemesi, commit onayı, demo videosu bağlantısı, sunum.
- **Revizyon (25 Ara):** akademik dil, 34 vakanın tanımı, embedding aktarımı, yüzdeler, CI özeti, H7 ifadesi ve 867 işlem / 1.050 LLM isteği ayrımı düzeltildi; şekil yazıları büyütüldü. AB, KVKK, Google, Groq ve Streamlit koşulları resmî sayfalardan yeniden okundu.
- **Öğrenci onayı (25 Ara):** varsayımsal geri ödeme senaryosu rapora eklendi. ChatGPT'nin proje planlama, teknik değerlendirme, hata analizi, Claude çıktılarının incelenmesi ve rapor kontrolünde kullanıldığı doğrulandı.
- **Öğrenci teyidi bekleyen:** etiketlemeye ilişkin beyanlar. Rapordaki ifadeler mevcut kayıtlara dayanır; nihai onay verilmedi.
- **CI duyurusu (25 Ara):** CI'ın başlatılamama nedeni netleşti. Hoca README'ye son başarılı CI tarihinin ve yerel test sayısının yazılmasını istedi; yazıldı. Yerel koşu 826 geçti (3 dk 19 sn), temiz kopya 825 geçti, 1 atlandı.
- **Eval #1 (25 Ara, yaklaşık 01.26):** öğrenci `eval.yml`'i varsayılan ayarlarla tetikledi ([kayıt](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893); `f94f196`, Failure, 9 sn, artifact yok). GitHub işi başlatmadı (ödeme ya da harcama sınırı mesajı). Vaka, model isteği ve sonuç yok; D-10 "Kısmen". Öğrenci kararı: CI ve Eval konusu kapandı, sıradaki iş sunum dosyaları. Belgeler yerel commit `45a9127`, push bekliyor.
- **Sunum (25 Ara):** `docs/sunum/ResearchPilot_Sunum.pptx` ve `.pdf` (6 slayt), `qr_uygulama.png`, `qr_repo.png`. Grafik, tablo ve şema PowerPoint'te düzenlenebilir. PPTX değişirse PDF, PowerPoint'ten yeniden dışa aktarılmalıdır. Öğrencinin incelemesi üzerine içerik yeniden düzenlendi. 8 slayt istenmişti; `week10/sunum_sablonu.md` ve `week11/son_kontrol_listesi.md` 6 slayt dediği için öğrenci kararı: kesinlikle 6 slayt, ek slayt yok. Yeni sürüm öğrenci incelemesi bekliyor.
- **Etiketleme beyanları (25 Ara):** ifadeler EVAL_PLAN §17.2 ve §17.10'daki kayda göre netleştirildi. Rapordaki "gerekçe yazımı" ifadesi kayda uymuyordu, "gerekçe yazım biçiminin açıklanması" oldu; desteğin etkisinin ölçülmediği ve iki kümenin sınırlılıkları ayrı yazıldı. Etiketler ve sonuçlar değişmedi.
- **Öğrenci teyidi (25 Ara):** etiketleme beyanları teyit edildi; red team senaryolarının tamamını Claude Code'un hazırladığı yazıldı. Otomatik puanların etiketlemeden önce üretildiği, öğrencinin hatırladığı kadarıyla bunları incelemediği ve bunun teknik olarak doğrulanamadığı yazıldı (EVAL_PLAN §17.2). Teslim raporu kapanışa hazır; commit onayı bekleniyor.

## Docstring ve mimari belgeler (25 Ara 2026)

- **Dayanak:** hocanın son açıklaması (öğrencinin aktarımı) klasör yapısı, ölçeklenebilirlik, güvenlik, SOLID, docstring, ortam değişkeni yönetimi, README ve video üzerinde duruyor. Öğrenci onayıyla yalnız docstring ve belge değişti.
- **Docstring:** 8 dosyaya 50 docstring eklendi: `app.py` (21), `config.py` (6), `quota.py` (2), `tracing.py` (8) ve dört betik (13). Kapsam 247/569'dan (%43) 297/569'a (%52) çıktı; iç içe işlevler dahil, testler hariç. Kendi kendini açıklayan küçük yardımcılara bilerek eklenmedi.
- **Dokunulmayanlar:** `qa.py`, `analysis.py`, `retrieval.py`, `embeddings.py`. Dondurulmuş değiller, ama değerlendirme koşusunun kod imzasına girerler; docstring bile imzayı değiştirir ve kayıtlı sonuçların bugünkü kodla eşleştiği gösterilemezdi. Dondurulmuş 26 dosya da aynı.
- **Kanıt:** docstring'ler çıkarılınca kod ağacı (AST) önceki sürümle aynı. Dondurma uyumlu; iki sağlayıcının 39'ar vakalık kaydındaki imza bugünkü kodla eşleşiyor. Yerel ağsız testler: 826 geçti, 0 başarısız, 0 atlanan (4 dk 25 sn).
- **Belgeler:** README'ye "Proje yapısı" ve iki yönlü yedekleme, `MIMARI.md`'ye ölçeklenebilirlik (§16) ve SOLID (§17) eklendi. Klasör yapısındaki eksikler (`quota.py`, betikler) tamamlandı.
- **Yapılmayanlar:** yük testi, paket açığı taraması, refactoring, API çağrısı, commit ve push.
- **Yeni not (kod incelemesi):** Streamlit sunucusu "önbelleği temizle" iletisini yetki denetimi olmadan işler. Menü ve kısayol ziyaretçide kapalıdır, ama elle hazırlanmış bir ileti günlük istek sayacını sıfırlayabilir. Denenmedi; son sınır sağlayıcı hesabındaki harcama sınırıdır.
- **Öğrenci onayı (25 Ara):** docstring ve belge düzenlemeleri onaylandı, yerel commit yapıldı. Sonradan push edildi; videolar ve teslim PDF'i aşağıdaki bölümdedir.

## Videolar ve son teslim düzeni (25 Ara 2026)

- **Videolar:** `docs/video/ResearchPilot_Tanitim_v2.mp4` (119,4 sn, 45 MB) ve `ResearchPilot_Demo_45sn_v2.mp4` (44,9 sn, 17 MB). Öğrencinin onayladığı dosyaların aynısıdır. Ham kayıt, eski sürümler ve ses örnekleri repoda değildir. İlk karar yalnız GitHub'dı; sonradan izleme için Google Drive bağlantıları eklendi (aşağıda).
- **Sunum:** kısa demo 3. slayta gömüldü. Soru-cevap ekran görüntülerinin yerini aldı, çünkü aynı içerik videoda var; diğer beş slayt değişmedi. Gömülü dosya asıl videoyla aynı ve slayt gösterisinde oynatıldı. PDF'te bağlantılı ön izleme görseli var.
- **CI #19 (`d27c711`):** organizasyonun ödeme ya da harcama sınırı mesajıyla başlatılamadı (öğrenci gördü). CI #18'in sonucu kaydedilmedi. Yerel: 826/826.
- **Değişmeyenler:** uygulama kodu, değerlendirme sonuçları, etiketler ve dondurulan 26 dosya. API isteği yok.

## Son denetim ve bağlantılar (25 Ara 2026)

- **Denetim:** GitHub'dan indirilen `789ccf2` hocanın ödev belgesi, rubriği, şablonları ve bireysel geri bildirimiyle yeniden karşılaştırıldı. Eksik teslim dosyası bulunmadı. Geçme oranları, maliyet, hakem uyumu ve özet sadakati ham kayıtlardan yeniden hesaplandı, belgelerle aynı çıktı.
- **Test:** yerel klasörde 826/826; indirilen temiz kopyada 825 geçti, 1 atlandı (yayımlanmayan etiket asıllarını ister).
- **CI #20 (`789ccf2`):** aynı kısıtla başlatılamadı (öğrenci, Annotations). Belgelerdeki ifade, her push'ta güncelleme gerektirmeyecek biçimde yazıldı.
- **Videolar:** izleme bağlantıları Google Drive'a yönlendirildi (README, TESLIM, teslim ve sunum PDF'i, 3. slayttaki yazılı bağlantı). Öğrenci ikisini gizli sekmede oynattı. MP4'ler ve indirme bağlantıları repoda kaldı.
- **Sunum:** 1. slayta yinelenen elle iş yükü eklendi; süresinin ve maliyetinin ölçülmediği yazıldı. Gömülü video değişmedi.
