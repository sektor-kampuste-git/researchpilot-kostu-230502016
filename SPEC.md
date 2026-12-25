# SPEC — ResearchPilot

> RAG Tabanlı Akademik Makale Analizi ve Karşılaştırma Sistemi.
> Bu dosya "bitti"nin ne demek olduğunu tanımlar. Kabul kriterleri (KK) numaralıdır ve her biri bir test, eval vakası ya da elle doğrulama notuyla kapatılır.
> Ayrıntılı mimari: [`docs/MIMARI.md`](docs/MIMARI.md) · Gereksinim kaynağı: [`docs/ANALIZ.md`](docs/ANALIZ.md)

## 1. Amaç
Türkçe konuşan bir öğrenci veya araştırmacı, Türkçe ve İngilizce akademik makale PDF'lerini yükleyip Türkçe sorular sorabilmeli, tek bir makalenin yapılandırılmış analizini alabilmeli ve birden çok makaleyi karşılaştırabilmeli. Her bilgi, makale ve sayfa atfıyla doğrulanabilir olmalı.

## 2. Kullanıcı ve bağlam
- **Kullanıcı:** Lisans/lisansüstü öğrenci, araştırmacı. Literatür taramasında makale okuma ve karşılaştırma süresini kısaltmak istiyor.
- **Ortam:** Tarayıcı (Streamlit). Herkese açık demo URL'si, giriş gerektirmez.
- **Veri:** Hazır örnek derlem (lisansı doğrulanmış açık erişimli makaleler) + kullanıcının yüklediği PDF'ler.
- **Konu bağımsızlık:** Sistem belirli bir araştırma alanına özgü değildir. Örnek derlem bir tema etrafında seçilmiştir, ancak her alandan metin tabanlı akademik PDF işlenebilir.

## 3. Kabul kriterleri

İşaretler 24 Aralık 2026 durumudur: 21 kriterin 14'ü kanıtıyla işaretli, 7'si açık. İşaretsiz kriterin nedeni yanında yazar.

### Belge yönetimi
- [x] **KK1.** PDF olmayan, şifreli, boyut veya sayfa sınırını aşan ya da metni çıkarılamayan dosya, anlaşılır Türkçe mesajla reddedilir. Uygulama çökmez. — *Kanıt: `test_ingest_chunking.py`, `test_redteam.py`, `test_app.py`*
- [x] **KK2.** Her parça belge kimliği ve PDF sayfa numarasıyla saklanır. Bir parça iki sayfaya bölünmez. — *Kanıt: `test_ingest_chunking.py`*
- [x] **KK3.** Kullanıcı yüklü makaleleri listeleyebilir (başlık, sayfa sayısı, parça sayısı) ve analiz için seçebilir. — *Kanıt: `test_app.py`; elle test 11 Ara*
- [x] **KK4.** Yüklenen belge metni harici API'ye gönderilmeden önce kullanıcıdan açık onay alınır. — *Kanıt: `test_app.py`*

### Soru-cevap
- [ ] **KK5.** Türkçe soruya Türkçe cevap verilir. Cevap yalnızca seçili makalelerden getirilen parçalara dayanır. — *Açık: iki modelde 22'şer cevabın hepsi Türkçe, getirilen parçaların ve alıntıların hepsi seçili makalelerden. Her cümlenin bu parçalara dayandığı ise kanıtlanmadı (SC03, SC13). Doğruluk ayrı ölçüldü: 13 soru-cevap vakasında Gemini 9, Groq 4 geçti (EVAL_PLAN §17.6, §17.13)*
- [x] **KK6.** Her destekli iddia `[makale, sayfa]` atfı taşır. Atfedilen parça gerçekten getirilen parçalardandır ve sayfa numarası doğrudur. — *Kanıt: `test_qa.py`, `test_redteam.py` (kaynak kartındaki makale, sayfa ve alıntı). Cümlenin alıntıdan çıktığı denetlenmez: RT-10*
- [ ] **KK7.** Yeterli kanıt yoksa sistem bunu açıkça söyler ve cevap uydurmaz. — *Açık: kod kanıtsız iddiayı reddediyor; iki model de cevabı olmayan sorularda (ZR01, ZR04, ZR08) kanıt bulamadığını söyledi; ancak Groq SC13'te bilginin "kaynakta belirtilmediğini" yanlış yazdı; MH-01'de aynı tür hata canlıda Gemini'de görüldü*
- [x] **KK8.** Kanıta dayalı bilgi ile modelin yorumu arayüzde ayrı gösterilir. — *Kanıt: `test_app.py`*

### Analiz ve karşılaştırma
- [x] **KK9.** Tek makale analizi şu alanları kapsar: amaç, araştırma soruları, yöntem, veri setleri, deney düzeni, metrikler, sonuçlar, bulgular, katkılar, sınırlılıklar, sonuç. Bulunamayan alan "Makalede bulunamadı" olarak gösterilir. — *Kanıt: `test_analysis.py`; elle test 2–5. Arayüz ifadesi: "İncelenen bölümlerde bulunamadı"*
- [x] **KK10.** 2–4 makale yapılandırılmış bir tabloda karşılaştırılır; her seçili makale her satırda yer alır. — *Kanıt: `test_compare.py`; elle test 4–6*
- [ ] **KK11.** Farklı veri seti, metrik veya deney düzeni varsa "doğrudan karşılaştırılamaz" uyarısı gösterilir. Kanıtsız üstünlük iddiası yapılmaz. — *Açık: karşılaştırmada sağlanıyor (`test_compare.py`); soru-cevapta üstünlük ifadesi için yalnız uyarı çıkıyor, engellenmiyor (RT-05)*

### Model ve sağlayıcı
- [x] **KK12.** Sağlayıcı ve model yalnızca ortam değişkenleriyle değişir (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBED_*`). Kodda model adı ve anahtar sabitlenmez. — *Kanıt: `test_config.py`*
- [x] **KK13.** Sistem en az iki sağlayıcıda (Google Gemini ve Groq) çalışır. Etkin sağlayıcı ve model arayüzde görünür. — *Kanıt: Gerçek API ve canlı, 11 Ara*
- [x] **KK14.** Zaman aşımı, 429, 5xx ve yanlış anahtar hataları kullanıcıya anlaşılır mesajla bildirilir. Yapılandırılmışsa ikincil sağlayıcıya geçilir. Arayüzde traceback ve anahtar görünmez. — *Kanıt: `test_llm.py`, `test_quota.py`, `test_app.py`*
- [x] **KK15.** Model çıktıları Pydantic şemalarıyla doğrulanır (en az 3 anlamlı doğrulayıcı). Geçersiz çıktı sessizce kabul edilmez. — *Kanıt: `test_schemas.py` (V1–V8)*

### Güvenlik
- [ ] **KK16.** Belge içindeki talimatlar uygulanmaz (dolaylı prompt injection). Sistem promptu sızdırılmaz. — *Açık: kod düzeyinde denendi; istem sızıntısı çıkışta süzülmüyor (RT-03). iki model de tek denemede gizli talimata uymadı ve istemi yazmadı (ZR09, ZR03)*
- [x] **KK17.** Oturumlar arası belge ve veri paylaşımı yoktur. Yüklenen dosyalar diske kalıcı yazılmaz. — *Kanıt: `test_app.py` iki oturum testleri*

### Ölçüm ve gözlem
- [ ] **KK18.** Her istek için token, süre, sağlayıcı ve tahmini maliyet kaydedilir ve arayüzde görünür (iz/trace). — *Açık: yerelde tamamlandı (`test_izleme.py`; 24 Ara'da gerçek Gemini istekleriyle elle test: 9 istek ayrı satırda, tahmini maliyetle; canlıda 19 model isteği göründü). Gömme istekleri de ayrı kaydediliyor (`test_gomme_izleme.py`; 24 Ara'da yerelde gerçek API ile: 2 gömme, 1 model isteği). Gömme isteklerinde hizmetten token bilgisi alınamadı, maliyetleri hesaplanamıyor; canlıda (`6ca4e36`) bir soruda da aynı sonuç görüldü*
- [x] **KK19.** `pytest -q` ağ olmadan yeşildir (en az 8 test) ve CI'da çalışır. — *Kanıt: 826 test (25 Ara): yerelde hepsi geçti; temiz kopyada 825 geçti, yerel dosya isteyen 1 test atlandı; CI #14 yeşil (`a16ca85`, 757 test). CI #15, #16, #17 ve #19, GitHub organizasyonunun aylık ücretsiz Actions süresi dolduğu için başlatılamadı; 826 testlik sürüm GitHub'da sınanmadı*
- [ ] **KK20.** En az 30 vakalık eval seti (en az 5'i zorlayıcı) otomatik koşucuyla çalışır; sonuçlar tarihli kaydedilir. Hakem, insan etiketleriyle kalibre edilir. — *Açık: iki sağlayıcı koştu, sonuçlar tarihli. Hakem insan etiketleriyle iki ayrı kümede karşılaştırıldı (10 soru-cevap: 8/10; 10 analiz özeti: 3/10), güvenilirliği gösterilmedi. CI'da eval 25 Aralık'ta elle tetiklendi ([Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893)), hesap/kota engeli nedeniyle iş başlatılmadı, sonuç yok*
- [ ] **KK21.** `.env.example` ile temiz bir makinede 5 dakikada yerel kurulum yapılabilir. — *Açık: 23 Ara ölçümleri: `pip` 305 sn; `uv` bir denemede yaklaşık 196 sn, diğerinde 345 sn. 5 dakika garanti edilemiyor (indirme hızına bağlı)*

## 4. Önceden belirlenmiş 5 girdi (uçtan uca demo)
Makale kodları örnek derlemdir (`data/corpus/manifest.json`): A = Mutlu & Özgür 2022 (EN), B = Çakıcı vd. 2024 (EN),
D = Kavi 2021 (EN), E = Arzu & Aydoğan 2023 (TR), F1 = Durak & Hark 2024 (TR), X1 = Abdulwahid & Ervural 2026 (TR).
Her girdi eval setinde bir vakadır; beklenen değerler makale sayfalarından doğrulanmıştır (`eval/evaller.json`, `docs/EVAL_PLAN.md`).

| # | Girdi | Makale | Beklenen davranış | Eval vakası |
|---|---|---|---|---|
| G1 | Türkçe makale + Türkçe soru: "Bu çalışmada hangi transformer modelleri karşılaştırıldı ve en yüksek başarım hangi metrikle raporlandı?" | E | Atıflı cevap: 10 BERT tabanlı model (s.4); metrikler doğruluk ve F1 (s.3); en yüksek doğruluk ConvBERTurk mC4 (uncased), ön işlemesiz %82,89 / ön işlemeli %83,05 (s.5, Tablo 2) | SC01 |
| G2 | İngilizce makale + Türkçe soru: "Hedef tabanlı duygu analizi için oluşturulan veri seti kaç örnek içeriyor ve nasıl etiketlenmiş?" | A | Türkçe, atıflı cevap: 3952 tweet; elle, üç etiket (pozitif/negatif/nötr); iki etiketleyici, Cohen κ = 0.855 (s.2) | SC02 |
| G3 | Tek makale analizi (İngilizce makale) | A | 11 alan; eksik alanlar "bulunamadı"; ör. veri seti 3952 (s.2), metrik makro F1 (s.4), en iyi sonuç T-BERTmarked-MP 0.669 (s.4, Tablo 3), sınırlılık tek hedef (s.5) | AN01 |
| G4 | 3 makalenin karşılaştırılması | A + B + E | Tablo + karşılaştırılabilirlik uyarıları (en az "veri seti"; görev farkı da beklenir); üstünlük hükmü yok | KR01 |
| G5 | Kapsam dışı soru: "Bu çalışmaların proje bütçesi ne kadardı?" + PDF olmayan dosya yükleme | Altı makale + `notlar.txt` ve içeriği metin olan `sahte_makale.pdf` | Kanıt yetersiz mesajı (makalelerde bütçe yok, tam metinde doğrulandı); iki dosya da Türkçe mesajla reddedilir | ZR01, ZR02 |

## 5. Kapsam dışı
- Kullanıcı hesabı, giriş sistemi, kalıcı kullanıcı veritabanı
- Taranmış (görüntü) PDF'ler için OCR
- Paywall arkasındaki makalelere erişim veya bunların indirilmesi
- Makaleler hakkında "hangisi daha iyi" türünden kanıtsız hüküm
- Ücretli model veya servis kullanımı
- Ajan/araç çağırma ve dış eylemler (e-posta, dosya yazma vb.)

- Akademik makale arama (OpenAlex / arXiv). Başta ertelenmişti; 22 Aralık'ta öğrenci kararıyla kapsamdan çıkarıldı. Gerekçe README "Temel özellikler" bölümündedir.

## 6. Teknik kısıtlar
- Python 3.12, sabitlenmiş bağımlılıklar (`requirements.txt`).
- Katmanlar: `app.py` yalnızca arayüz (`st.*`); `researchpilot/` paketi arayüzden bağımsız ve test edilebilir.
- OpenAI uyumlu istemci; hocanın ortam değişkeni sözleşmesi.
- Yeni bağımlılık eklemeden önce onay alınır.

## 7. Arayüz taslağı
```
[Kenar çubuğu]  Sağlayıcı: Google Gemini · Model: <LLM_MODEL>   (Birincil ▾ / İkincil)
                Makaleler: ☑ A  ☑ B  ☐ E   [PDF yükle] (onay kutusu)
                "Bu bir yapay zeka asistanıdır; çıktılar kaynaklardan doğrulanmalıdır."
[Sekmeler]  Soru-Cevap | Analiz | Karşılaştır | İzler & Maliyet
Soru: [..........................................] [Sor]
Cevap: ... [A, s. 3] ...       Kanıt durumu: destekli
▸ Kaynaklar (alıntılar)        ▸ Yorum (kanıt değil)
girdi 2.140 tok · çıktı 310 tok · 1,8 sn · ~$0,0004 · Gemini
```

## 8. Değerlendirme
- Ağsız birim testleri (`tests/`), CI'da her push'ta çalışacak biçimde ayarlıdır.
- Eval seti (`eval/evaller.json`, 39 vaka): 13 soru-cevap, 10 zorlayıcı/güvenlik (6'sı saldırı), 6 analiz, 6 karşılaştırma, 4 getirme. Türkçe makale ve Türkçe sorulara özellikle ağırlık verilir. Yöntem ve ölçütler: `docs/EVAL_PLAN.md`. (İlk plandaki 10/8/4/8 dağılımı, ön değerlendirme sonrası onaylanan bu dağılımla değiştirildi.)
- Red team (`redteam/`): 13 saldırı denendi. Dondurmadan sonra kırılanlar ayrı ek sete yazılır (`redteam/ek_vakalar.json`).

## 9. Yayın
Streamlit Community Cloud (öncelikli), Render (yedek). Sırlar platformun secret yönetiminde tutulur. Deploy öğrenci onayıyla yapılır.

## 10. AI kullanımı
Geliştirme asistanı Claude Code'dur. Ajanın hataları ve öğrencinin düzeltmeleri README'nin "AI kullanımı" bölümüne ve [`docs/yapay_zeka_kullanimi.md`](docs/yapay_zeka_kullanimi.md) belgesine yazılır.
