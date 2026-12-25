# Değişiklik Geçmişi

Bu dosya ResearchPilot'un önemli geliştirmelerini kayıt altına alır. Her faz sonunda güncellenir. Tarihler, git commit tarihleri ve proje durum kayıtlarıyla doğrulanmıştır. Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) yaklaşımına dayanır.

Ayrıntılı kararlar ve test kayıtları için: [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md).

## [Yayımlanmadı]

### Son belge düzeltmeleri (2026-12-25)
- CI anlatımı genelleştirildi: CI #14'ten sonra işler, organizasyonun faturalandırma/harcama kısıtı nedeniyle başlatılamıyor (CI #20 dahil). Yerel (826/826) ve temiz kopya (825 geçti, 1 atlandı) sonuçları ayrı yazıldı.
- Video izleme bağlantıları Google Drive'a yönlendirildi; MP4'ler ve indirme bağlantıları repoda kaldı.
- Sunumun 1. slaytına yinelenen elle iş yükü eklendi; süre ve maliyet ölçülmediği belirtildi.

### Videolar ve son teslim düzeni (2026-12-25)
- Tanıtım videosu (1 dk 59 sn) ve kısa demo (45 sn) `docs/video/` altına eklendi; README'ye video bölümü, `TESLIM.md` ve teslim PDF'ine bağlantılar kondu.
- Kısa demo, sunumun 3. slaytına gömüldü; sunum PDF'inde GitHub bağlantısı var. Slayt sayısı 6.
- CI #19 (`d27c711`) da organizasyonun ödeme ya da harcama sınırı nedeniyle başlatılamadı; belgeler güncellendi. Uygulama kodu ve değerlendirme sonuçları değişmedi.

### Docstring ve mimari belgeler (2026-12-25)
- `app.py`, `config.py`, `quota.py`, `tracing.py` ve dört betikte 50 docstring; çalışan kod değişmedi.
- README'ye "Proje yapısı" ile iki yönlü sağlayıcı yedeklemesi, `docs/MIMARI.md`'ye ölçeklenebilirlik ve SOLID bölümleri eklendi. Bugün olan ile öneriler ayrı yazıldı.

### Teslim raporu (2026-12-25)
- `TESLIM.md` yeniden düzenlendi; `scripts/teslim_pdf.py` ondan 6 sayfalık PDF üretir (`docs/teslim/`).
- Eklenenler: G1–G5 canlı sonuçları, etiketlemede alınan yapay zekâ desteğinin kapsamı, başa baş hesabı, mimari şema ve sonuç grafiği.
- Varsayımsal geri ödeme süresi ve duyarlılık analizi eklendi (`TESLIM.md`, `docs/maliyet.md`, `docs/kullanim_senaryosu.md`).

### Sunum (2026-12-25)
- Sunum, öğrenci incelemesi sonrası 6 slaytta kalarak yeniden düzenlendi: makale analizi, karşılaştırma, test, CI, dağıtım ve izlenebilirlik görünür oldu; yarım kalan ekran görüntüsü düzeltildi.
- 6 slaytlık sunum (PPTX ve PDF) ile canlı uygulama ve GitHub için QR kodları eklendi (`docs/sunum/`). Yeni ölçüm yok; sayılar teslim raporundandır.

### Eval iş akışının ilk denemesi (2026-12-25)
- `eval.yml` GitHub'da ilk kez elle tetiklendi ([Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893)). Organizasyonun hesap/kota engeli nedeniyle iş başlatılmadı; sonuç ve artifact yok. Yayımlanan 39 vakalık sonuçlar yerel koşulardan gelir ve değişmedi.

### README görselleri ve CI durumu (2026-12-24)
- Önceki arayüzün beş görseli yerine 24 Aralık'ta gerçek API ile yerelde alınmış dokuz görüntü. Üçü doğrudan, altısı açılır bölümde.
- Hiçbir belgede kullanılmayan eski beş görsel kaldırıldı.
- Red team senaryolarının tamamını Claude Code'un hazırladığı bütün belgelerde düzeltildi. Aylık maliyetin yuvarlama ve gömme kapsamı açıklandı; tutarlar değişmedi.
- Etiketleme beyanları kayıtlara göre netleştirildi: ChatGPT desteğinin kapsamı, etkisinin ölçülmediği ve iki kümenin sınırlılıkları ayrı yazıldı. Temiz kopyada atlanan testin adı ve nedeni belgelendi.
- CI anlatımı güncellendi (25 Aralık): CI #15–#17'nin başlatılamama nedeni, GitHub organizasyonunun aylık ücretsiz Actions süresinin dolmasıdır. README'nin başına son başarılı CI ve güncel yerel test sonucu (826/826) eklendi.
- CI anlatımı düzeltildi: CI #15, #16 ve #17 başlatılamadı (GitHub: hesap ödemesi veya harcama sınırı); bu bir test başarısızlığı değildir. "İzler ve maliyet" açıklamasına embedding istekleri eklendi.

Bu başlıktaki 22–24 Aralık çalışmalarının `a16ca85` commit'ine kadar olan bölümü 24 Aralık'ta push edildi (CI #13 ve #14 başarılı). Canlıda öğrenci iki soru denedi (MH-01, MH-02) ve `a16ca85` sürümünün ilk ekranı görüldü; beş demo girdisi `c87a290` sürümünde denendi: üçü karşılandı, G3 ve G4 kısmen. Aşağıdaki ilk iki başlık `6ca4e36` ile push edildi ve uygulama yeniden başlatıldıktan sonra canlıda bir soruyla denendi; sonraki dördü `c87a290` ile push edildi (CI #15'te faturalandırma veya harcama sınırı nedeniyle test işi başlatılamadı).

### Gömme isteklerinin izlenmesi (2026-12-24)
- "İzler ve Maliyet": makale arama (embedding) istekleri model isteklerinden ayrı bölümde; üretken model, embedding ve toplam maliyet ayrı. Üst karttaki tahmini maliyet artık embedding'i de içerir.
- Embedding 40 isteklik oturum hakkından düşmez; önbellekten gelen aramalar kaydedilmez. Bildirilmeyen token "Bilinmiyor" kalır, toplam "en az" diye yazılır.
- 21 yeni ağsız test (toplam 826). Yerelde gerçek API ile bir kez denendi (2 gömme, 1 model isteği): kayıtlar ayrı ve doğru, ama hizmetten gömme token'ı alınamadı. Geçmiş ölçümler ve maliyet tabloları değişmedi.

### Canlı test bulgularının arayüz düzeltmeleri (2026-12-24)
- İlerleme çubuğu yalnız tam başarıda %100 olur. Model çağrısı eksik kalan karşılaştırma artık "eksik tamamlandı" görünür.
- Modelin LaTeX ile yazdığı bilinen simgeler (ör. κ) ekranda, kopyada ve indirilen dosyada Unicode görünür. Saklanan cevap, alıntılar ve güvenlik süzgeci değişmedi.
- "Makalede bulunmamaktadır" gibi ifadeler gizlenmez; yapay zekâya atfedilir ve doğrulanmadığı yazılır. Otomatik kural ile yapay zekâ yorumu ayrı adlandırılır.
- Sayısal sonuçların üstünde deney koşulu uyarısı var. T-BERT 0.401 / 0.610 karışıklığının kök nedeni **çözülmedi** (`docs/sinirliliklar.md`).
- Soru-Cevap'ta "her soruda tek konu" ipucu; Analiz'de "Raporda neler olacak?" kapalı açılır bölümde.
- 27 yeni ağsız test (toplam 805). Arama, istemler, şemalar, puanlar ve dondurma değişmedi.

### Etiketlerde takma ad (2026-12-24)
- Dondurulmuş iki ayar etiketi dosyasında gerçek ad yerine `Degerlendirici_01`; başka alan değişmedi. Dondurma doğrulaması yalnız bu iki dosyanın sabit özet çiftini tanır; `dondurma.json` aynı. Değerlendirici, projenin geliştiricisidir.
- 10 yeni ağsız test (toplam 778). KK5 kanıtı ve hakemin AN01'deki karar değişikliği belgelendi (`docs/EVAL_PLAN.md` §17.13).

### Teslim belgelerinin düzenlenmesi (2026-12-24)
- README kısaltıldı ve yeniden düzenlendi. Ayrıntılar `docs/kurulum.md`, `docs/test_ve_ci.md`, `docs/maliyet.md`, `docs/yapay_zeka_kullanimi.md`, `docs/sinirliliklar.md` ve `docs/MIMARI.md` belgelerine taşındı.
- `TESLIM.md`: red team sonucu iki aşamaya ayrıldı (ilk ölçüm 6/13, düzeltmelerden sonra 9/13).
- Değerlendirme sonrası nitel hata analizi eklendi: Groq'un AN04 ve AN06 çıktılarındaki bağlam hataları (`docs/EVAL_PLAN.md` §17.12). Puanlar ve etiketler değişmedi.
- Sunum planı, sözlü anlatım olmadan incelenebilecek proje tanıtımına göre düzenlendi.
- %98,4 ve %97 oranlarının kaynağı bulundu: ikisi de derlemdeki bir makalenin andığı başka çalışmalara ait.

### Analiz özetlerinde insan–hakem karşılaştırması (2026-12-24)
- Öğrenci 10 analizi (5 makale × 2 sağlayıcı) etiketledi; hakem etiketler kesinleştikten sonra çalıştı. Birebir uyum 3/10 (%30); uygulamanın doğruluk oranı değildir. Soru-cevap sonucu (8/10) ayrı kalır.
- Hakem yedi anlaşmazlığın hepsinde daha olumluydu; insan değerlendirmesinin yerine kullanılmaz. Ayrıntı ve sınırlılıklar: `docs/EVAL_PLAN.md` §17.11.
- Etiketlerin takma adlı yayın kopyası eklendi; gerçek adlı asıl dosya ve etiketleme formu `.gitignore` ile dışlandı.
- Resmî oranlar, kurallar, istemler ve dondurma değişmedi.

### Arayüz yenilemesi (2026-12-24)
- Tek yazı ailesi, sade sekmeler, düzenli sol menü ve kısa bir karşılama alanı. Harici yazı tipi, paket ya da betik eklenmedi.
- Sonucu gerçekte üreten model artık ayrıntı açılmadan görünüyor (yedek hizmet devreye girse de).
- Veri aktarımı ve onay metni başlıklı kısa maddelere bölündü; onay hâlâ zorunlu.
- Boş Analiz ve Karşılaştır ekranları hangi alanların üretileceğini yazıyor; örnek sonuç gösterilmiyor.
- "İzler ve Maliyet": istek, token, ortalama ve toplam süre, tahmini maliyet üstte. Hesap yöntemi değişmedi.
- Özet sadakati ek değerlendirmesinin protokolü ve formu (`eval/ek_analiz.py`, EVAL_PLAN §17.10).
- 11 yeni ağsız test (toplam 768). Arama, istemler, şemalar ve dondurma değişmedi.

### Gemini ve Groq sonuçları, insan–hakem uyumu (2026-12-24)
- Groq'un kalan 12 vakası çalıştırıldı. Bağımsız 34 vakada Gemini 24, Groq 20 geçti; 39 vakada 29 ve 21. Groq analiz vakalarının hiçbirini geçemedi.
- İnsan–hakem karşılaştırması: 10 cevapta tam uyum 8, Cohen κ 0,29 (üç sınıf). Hakem ana ölçü olarak kullanılmıyor.
- 28 geçemeyen sonuç nedenine göre ayrıldı (arama, üretim, doğrulayıcı, kural). Puanlar ve kurallar değişmedi.
- Maliyet tablosu iki sağlayıcı için tamamlandı: 1.000 kullanıcı/ay teorik 67,42 $ (Gemini), 50,50 $ (Groq).
- **Düzeltilen kayıt:** etiketleme maddesi "tamamlandı"dan "kısmen"e alındı; hoca özet sadakati istiyor, analiz cevapları etiketlenmedi.

### Canlı testte bulunan hatalar (2026-12-24)
- MH-02: aynı makale, sayfa ve alıntı artık tek kaynak kartında, bütün kimlikleriyle gösteriliyor. Kopya ve indirilen dosya değişmedi.
- MH-01 (**açık**): birleşik soruda makaledeki bir bilgi kaçabiliyor. Yetersiz ve kısmi cevap mesajları daha ihtiyatlı; kısmi cevapta eksik kısmı ayrı sorma önerisi eklendi. Arama ve istem değişmedi.
- 12 yeni ağsız test (toplam 757). Vakalar: `docs/EVAL_PLAN.md` §18.

### Tekil istek kaydı, maliyet ve arayüz iyileştirmeleri (2026-12-24)
- `tracing.py`: her model isteği ayrı kayıt (düzeltme, yeniden deneme, yedek, zaman aşımı dahil); eski kayıtlar okunmaya devam ediyor.
- "İzler ve Maliyet": istek tablosu ve liste fiyatıyla tahmini maliyet; fatura olarak sunulmaz.
- Karşılaştırma: makale başına metrik kartları, gruplanmış uyarılar, birim notları. Alıntıda doğrudan geçmeyen sayılar tabloda, kopyada ve indirilen raporda da bildiriliyor.
- **Düzeltilen ifade:** "gerçek harcama 0 $". Gemini projesi 24 Aralık'ta faturalandırmaya bağlandı; ücretsiz katman, teorik liste fiyatı ve fatura ayrı anlatılıyor. Önerilen bütçe sınırı ayda 5 $ (elle izlenir).
- Öğrencinin yerel manuel testi kaydedildi (`docs/PROJECT_STATUS.md`). 69 yeni ağsız test (toplam 745).

### Sonuçların işlenmesi ve belge tutarlılığı (2026-12-23 – 24)
- Gemini kural sonuçları açıklandı: 34 bağımsız vakanın 24'ü, 39 vakanın 29'u geçti. Puanlar ve kurallar değişmedi (`docs/EVAL_PLAN.md` §17.3).
- Uyanma süresi yazıldı: 56 sn, tek elle ölçüm, 13 Aralık tarihli önceki canlı sürüm.
- Sunum yeniden zorunlu hazırlık sayıldı; sınıf içi red team eşleşmesi "kesinleşmedi" olarak düzeltildi.
- `docs/MIMARI.md` kodla eşitlendi: getirme sayısı, ortam değişkenleri, uygulanmayan canary ve anahtar maskeleme.

### Red team, maliyet ve yönetişim belgeleri (2026-12-23, `901a0cd`)
- `.github/workflows/eval.yml`: elle başlatılan LLM değerlendirmesi (istek sınırı, tek koşu, puanlar yalnız sonuç dosyasında). GitHub'daki ilk deneme 25 Aralık'ta yapıldı, iş başlatılamadı (yukarıda).
- **Düzeltilen hata:** sıkıştırma bombası bir PDF bütün ekranı hata sayfasına çeviriyordu; artık Türkçe mesajla reddediliyor.
- Belge başına 600.000 karakter sınırı: küçük bir dosya günlük gömme kotasını tüketemez.
- `redteam/saldirilar.md` 13 saldırıya çıktı; 4 açık belgelendi. `redteam/ek_vakalar.json`: dondurmadan sonra kırılan saldırılar.
- `scripts/maliyet_hesapla.py`: ölçülen token × resmî fiyat; ölçülmeyen değer uydurulmaz.
- `docs/model_karti.md`, `docs/kullanim_senaryosu.md`; README yönetişim, maliyet ve AI kullanımı bölümleri; SPEC kabul kriterleri kanıtlarıyla işaretlendi.
- `.env.example`: `LLM_*` Groq'a çevrilirse gömmenin Gemini'de kalması uyarısı.
- Soru-cevapta üç bilgilendirici uyarı (RT-10, RT-05, RT-04): alıntıda olmayan sayı, makaleler arası üstünlük ifadesi, kaynak kartıyla eşleşmeyen sayfa. Cevap engellenmez; açıklar kapanmış sayılmaz.
- README'ye `uv` ile hızlı kurulum seçeneği.
- İnsan etiketlerinin takma adlı yayım kopyası (`eval/etiketler/yayin/`); asıl dosya, hakem yedekleri ve deneme `.pkl` dosyaları commit dışı.
- `TESLIM.md` taslağı ve `docs/sunum_ve_video.md`; ölçülmeyen alanlar "bekliyor" yazılı. `MIMARI.md` klasör yapısı gerçek dosyalarla eşitlendi.
- 43 yeni ağsız test (toplam 676).

### Arayüz yenileme (2026-12-23, `901a0cd`)
- Onaylanan tasarım beş sekmeye işlendi: tema, logo, makale kartları, kaynak rozetleri, dört bölümlü analiz, M1–M4 karşılaştırma tablosu, sayısal sonuç kartları.
- Kanıt etiketi yalnız denetlenen şeyi söylüyor: "Alıntılar kaynakta bulundu".
- Seçim değişince eski karşılaştırma gizleniyor; "İzler ve Maliyet" bilinmeyen değerleri sıfır göstermiyor.
- Bağlantı testi `SHOW_CONNECTION_TEST` ile açılıyor (varsayılan kapalı).
- 14 yeni ağsız test (toplam 633).

### Dondurma öncesi düzeltmeler (2026-12-23, `901a0cd`)
- Karşılaştırma: gösterilen sayısal değerler farklı metriklerdense modelsiz uyarı.
- Soru-cevap istemi `qa_v2`: her ayrıntı için alıntı, kaynaktaki kesinlik düzeyi, başka çalışmanın sonucunu ayırma. Analiz istemi değişmedi (`analysis_v3`); yeni taslağı sınanamadı.
- Değerlendirme yöntemi donduruldu (`eval/dondurma.json`, 26 dosya).
- `eval/nihai_kosu.py`: 503 sonrası sınırlı sürdürme; sonucu belirsiz istek onaysız tekrarlanmaz.
- 11 yeni ağsız test; önceden atlanan dondurma testiyle toplam 619.

### Uygulama düzeltmeleri ve güvenlik (2026-12-22, `901a0cd`)
- **Düzeltilen hata:** yüklenen makaleyi kaldırma düğmesi makaleyi geri getiriyordu. Makaleler artık tek tek ya da topluca kaldırılıyor; onlardan türeyen gömme, analiz ve cevaplar da siliniyor.
- Soru-Cevap makale seçimi, Karşılaştırma'daki gibi ayrı onay kutularına geçti.
- `researchpilot/security.py`: model ve PDF metnindeki bağlantı, görsel ve HTML arayüzde etkisiz.
- `redteam/saldirilar.md`: ilk kayıt (markdown ile veri sızdırma, önce/sonra).
- `researchpilot/tracing.py` ve "İzler" sekmesi: metin içermeyen işlem kaydı (sağlayıcı, model, istem sürümü, token, süre, durum).
- Soru kutusunun altında veri aktarımı notu.
- 24 yeni ağsız test (toplam 583).

### Değerlendirme (eval) — E1–E4b ilk adım (2026-12-11 … 13)
- **E1–E2** (`4ea7eb2`, `a6b432e`; CI #7, #8 yeşil): 39 vakalık eval seti (`eval/evaller.json`, 82 sayfa doğrulamalı kanıt, 37 sayısal ilişki), kural tabanlı puanlama ve koşucu (`--kuru`, tek sağlayıcı, istek bütçesi, ilk 429'da durma).
- **E3 pilotu ve kural 1.1** (`7bd5505`; CI #9 yeşil, 1 dk 33 sn): Gemini ile 5 vaka; ZR06 ve AN01 kuralları kaynak metne dayanarak düzeltildi, SC01 bilerek değiştirilmedi; 5 kalibrasyon vakası 34 bağımsız vakadan ayrı raporlanıyor; pilot API'siz yeniden puanlandı (orijinal dosyalar korunuyor). 396 ağsız test.
- **E4a — hakem altyapısı** (`cde006f`; CI #10 yeşil, 57 sn; API çağrısı yok): `eval/hakem.py` (yapılandırılmış hakem kararı, 4 doğrulayıcı, körleştirilmiş girdi, üretimden bağımsız `HAKEM_*` ayarları), genel sadakat rubriği `hakem-1.0` ve hakem istemi, tohumlu örnek seçimi (5 ayar / 16 doğrulama / 10 ek kalibrasyon birimi) ve körleştirilmiş etiket formu, uyum ölçüleri (kappa, bootstrap GA, karışıklık matrisi, sağlayıcı yanlılığı), SHA-256 dondurma denetimi. İnceleme sonrası: rubriğe S2 bağlam doğruluğu, S4 talimat güvenliği ve S6 bağlam yeterliliği karar kuralına bağlandı (HV5–HV8; haksız "kanıt yok" cevabı tam puan alamaz); QA kayıtlarına modelin gördüğü parçaların kimlikleri (`getirilen`) eklendi; yedek kuralı ve raporu. Üçüncü tur: ayrı karşılaştırma hakemi `eval/hakem_kr.py` (hakem-kr-1.0; K1 uyarı gerekçesi, K2 sayı bağlamı, K3 özet/üstünlük, K4 atlanmış uyarı; KV1–KV8; yalnız özgün PDF parçaları kanıt, önceki analizler doğrulanmamış ve numarasız), KR planı (KR-D 12 birim, KR-A 4 yapay örnek) ve boş KR-A formu; bağlantı denetimi görsel (güvenlik) / kaynakta geçmeyen (biçim) / kaynakta geçen (ör. DOI, meşru olabilir) olarak ayrıldı; koşucu atıflara parça kimliği ve KR içinde üretilen analizleri kaydeder; hakem parçalarının üretim modeline gidenlerle birebir eşleştiği, `QAAnswer.retrieved` geriye uyumluluğu ve SC02 BM25 sınırlılığı testlerle doğrulandı. 96 yeni test (492 geçti, 1 atlandı); 39 kasıtlı bozmanın 39'u yakalandı. E4a sırasında kurallar dondurulmadı ve insan etiketi kaydedilmedi. Ayrıntı: `docs/EVAL_PLAN.md` §16.
- **E4b ilk adım — A ve KR-A etiketleri (`a2144eb`, push edildi; CI #11 yeşil, 1 dk 23 sn; API çağrısı yok):** öğrenci A (5) ve KR-A (4 yapay) birimlerini körleştirilmiş formla etiketledi ve kesinleştirdi (`kesin: true`). Etiketler **yapay zekâ destekli insan değerlendirmesidir** (öğrenci + ChatGPT, öğrenci onaylı) ve bağımsız insan etiketi olarak sunulmaz; her etikette yöntem, YZ desteği ve öğrenci onayı alanları var. Sonuç: A → 1 doğru, 1 kısmen doğru, 3 yanlış; KR-A → 1 kısmen doğru, 3 yanlış. Etiket testleri "yalnız öğrenci onaylı ve yöntemi belirtilmiş etiket" denetimine çevrildi. Metodolojik sınırlılıklar ve taslak hakem koşusunda incelenecek K4 çift sayım belirsizliği: `docs/EVAL_PLAN.md` §16.14. Kesinleştirmeden sonra anahtarlar açıldı: KR-A'da kasıtlı kusurların dördü de yakalandı, karar uyumu 2/4 (bu bir başarı oranı değildir; yapay örnek kurgusuyla uyumdur). Farklar iki kurgu eksikliğinden (KRA1, KRA4; yapay zekâ hataları İ7, İ8); etiketler ve örnekler değiştirilmedi. Raporlarda bilimsel doğruluk ile gösterilen kaynaklara sadakat ayrımı yapılacak (§16.15). Hakem kaynak seçimine tablo parçası ekleme teknik planı (ks-1.1, §16.16) öğrenci tarafından ek koşullarla onaylandı.
- **KR hakemi kaynak seçimi ks-1.1 (13 Aralık'ta push edildi; API çağrısı yok):** `eval/hakem_kr.py` sayısal değerin geçtiği tablo parçasını (D başına ≤ 1; makale başına tablo + başlık komşusu toplam ≤ 2) ks-1.0 listesinin **sonuna** ekler; sayı sınırlı eşleşme (nokta/virgül eşdeğer, tam sayı yalnız % ile), tablo sinyali (≥ 6 ondalıklı sayı), koşul/metrik ilgi puanı, eşit ilgide hiç seçmeme; eval setinin doğru cevap bilgisi yalnız testte kâhin. ks-1.0 birebir korundu; KR-A (kesin etiketler) ks-1.0, KR-D ks-1.1 (insan formu ve hakem aynı parçalar). Sürüm sonuç meta'sına, her birime, kuru koşuya ve dondurma manifestine (`kaynak_secimi_surumu`) yazılır; `--kaynak-secimi` seçeneği. KR-A'da fark: yalnız [10] = E `p5:c2` eklenir. 38 yeni test (531 geçti, 1 atlandı); 21 kasıtlı bozmanın 21'i yakalandı (biri ilk turda kaçtı, test eklendi; A14). Rubrik, istem, etiket, form ve anahtar değişmedi. Ayrıntı: `docs/EVAL_PLAN.md` §16.17.
- **ks-1.1 inceleme düzeltmeleri (13 Aralık'ta push edildi; API çağrısı yok):** öğrenci incelemesinin üç bulgusu düzeltildi. (1) Dondurulmuş manifestle uyuşmayan kaynak seçimiyle KR-D koşusu artık nihai kaydedilemez (taslak izni yoksa durur, varsa `taslak = True`); KR-A istisnası yalnız yeni `--kr-ayar` moduyla ve koddaki yapay örneklerin kesin KR-A form/anahtarıyla birebir doğrulanmasıyla uygulanır (ana ks-1.0, duyarlılık ks-1.1; `amac` alanı); dosyadan okunan yapay KR-A kaydı reddedilir. (2) KR hakem çıktı adları kaynak seçimi sürümünü taşır (`…_hakem_hakem-kr-1.0_ks-1.1.json`); A/D adları değişmedi; üzerine yazma yine engelli. (3) ks-1.1 seçili parçaları (makale, parça kimliği) çiftiyle izler; derlemde belge kimliği çakışması hata verir (gerçek derlemde çakışma yok). Dondurma doğrulaması manifestteki sürümü döndürür, alan eksikse uyumsuz sayar. 11 yeni test (542 geçti, 1 atlandı); 41 kasıtlı bozmanın 41'i yakalandı (2'si ilk turda kaçtı, test eklendi). Öğrenci onayladı. KR uyum raporu için zorunlu kabul kriterleri eklendi (ana/duyarlılık/KR-D ayrı; taslaklar nihai değerlendirmeye girmez). Ayrıntı: `docs/EVAL_PLAN.md` §16.18.
- **Hakem yapılandırması, teknik doğrulama ve yarıda kalan koşular (`60b2939`, 13 Aralık'ta push edildi; API çağrısı yok):** öğrenci hakem olarak `gemini-3.8-flash`'ı (başlangıç `reasoning_effort = low`, ayrı anahtar) seçti. `--cikti-dizini` ve `--teknik-dogrulama` (ayrı klasör, `_teknik-dogrulama` eki, her zaman taslak, rapora girmez; varsayılan ad/yer ve üzerine yazma koruması aynı). Kota nedeniyle yarıda kalan koşu için önceden yol yoktu; `--devam` eklendi: aynı imzalı koşuda yalnız kota/zaman aşımı/API hatalı birimler yeniden istenir, önceki dosya numaralı yedekle korunur, sonuç atomik yazılır. Dondurma manifesti 26 dosyayı ve gizli olmayan hakem yapılandırmasını (host, model, effort, max_tokens, sıcaklık, şema düzeltme; anahtar yok) kapsar; uyuşmayan koşu nihai olamaz. Uyum raporunda sağlayıcı bazında ayrı satırlar ve "fark tek başına yanlılık kanıtı değildir" notu; rapor girdisi taslak/teknik sonuçları reddeder. `--devam` oturum başına kullanımı ayrı tutar, toplamı oturumlardan yeniden hesaplar (çift sayım yok). 20 RPD için zorunlu / planlanan / isteğe bağlı olarak ayrılmış gün bazlı takvim ve süre kısıtında öncelik sırası. Rapor girdisinden yedek, geçici, teknik doğrulama ve taslak dosyalarının dışlanması zorunlu kabul kriteri (KK-4); Python ve kütüphane sürümleri manifestte yok, dondurma günü elle kaydedilecek (sınırlılık). Öğrenci onayladı. 17 yeni test (559 passed, 1 skipped); kasıtlı bozma 75/75 (4'ü ilk turda kaçtı → test eklendi; önceki 41 kural dahil) + kullanım kaydı 2/2. Ayrıntı: `docs/EVAL_PLAN.md` §16.19.

### Canlı dağıtım (2026-12-11)
- Uygulama Streamlit Community Cloud'da yayında: https://researchpilot-kostu.streamlit.app (öğrenci dağıttı; `b647e19`, CI #4 yeşil). Repo private, uygulama public.
- Öğrenci duman testi: gizli pencere ve iPhone erişimi, Gemini ve Groq ile atıflı soru-cevap, kota sayaçları (oturum 40 → 38, genel 300 → 297) başarılı. Uyanma süresi henüz ölçülmedi.
- README: en üstteki "Canlı Demo" bölümüne gerçek adres, canlı ortam duman testi tablosu, CI #3–#4, sınırlamalar (uyku, mobil tablo, Groq sayılarının bağlamı).

### Bulut dağıtımı hazırlığı (2026-12-11)
- Günlük genel istek sınırı (`researchpilot/quota.py`, `MAX_REQUESTS_PER_DAY`, varsayılan 300): tüm oturumlarda ortak, Türkiye saatiyle gece sıfırlanır. Kota, sağlayıcıya giden her HTTP isteğinden önce atomik olarak düşülür (httpx kancası): LLM, gömme, SDK yeniden denemeleri, Instructor düzeltmeleri, yedek sağlayıcı, başarısız ve zaman aşımı istekleri dahil; kota dolunca istek gönderilmez, yeniden deneme ve yedeğe geçiş yapılmaz (`LLMError(kind="quota")`). Arayüzde soru, analiz, karşılaştırma, bağlantı testi ve PDF yükleme Türkçe mesajla durur; kenar çubuğunda kalan genel hak gösterilir.
- Streamlit Secrets aktarımı: TOML'daki tırnaksız sayılar ve `true/false` değerleri de ortam değişkenine aktarılıyor (önceden sessizce yok sayılıyordu).
- `.streamlit/config.toml`: `toolbarMode = "viewer"` — ziyaretçilere geliştirici menüsü gösterilmez.
- Soru-cevap ve bağlantı testi oturum sayacına artık gerçek HTTP istek sayısını işler (önceden her zaman 1).
- **Düzeltilen hata:** openai 3.x'in varsayılan HTTP istemcisi `httpx2.Client` olduğu için istek/429 sayım kancası gerçek istemcide hiç kurulmuyordu (testler kendi `httpx.Client`'larını verdiği için geçiyordu). Yerel canlı denemede bulundu; kanca artık iki türü de tanıyor, regresyon testi eklendi.
- 14 yeni ağsız test (toplam 150).

### Belgeler — hocaya ön değerlendirme (2026-12-11)
- README yeniden düzenlendi: en üstte "Canlı Demo" bölümü (bağlantı henüz aktif değil), problem ve kullanıcı, kullanım senaryosu, Mermaid ile bileşen ve RAG akışı diyagramları, teknoloji gerekçeleri, Gemini/Groq entegrasyonu ve tekil ölçümler, doğrulayıcı (V1–V8, V5c) ve güvenlik tabloları, dosya bazında test dağılımı (136) ve CI #1–#2 sonuçları, ölçülmemiş değerlendirme/maliyet satırları, yapay zekâ kullanımı ve hata örnekleri, bilinen sınırlamalar.
- `docs/img/`: örnek derlemle alınmış 5 ekran görüntüsü (Makaleler, Soru-Cevap, Analiz, karşılaştırma uyarıları ve tablosu; Gemini, 10 istek).
- PROJECT_STATUS: CI #2 sonucu, güncel test durumu (136) ve bekleyen onaylar; CHANGELOG tarihleri 2026-12-11 olarak düzeltildi.

## Faz 3 / Adım 1–2 — Tek makale analizi ve çoklu makale karşılaştırması (2026-12-11)

Commit'ler: `6ec0590`, `a6d2b6b`, `2e3a8b3` · GitHub'a push 2026-12-11 · CI #2 başarılı (1 dk 4 sn)

### Adım 2 — Çoklu makale karşılaştırması

#### Eklenenler
- 2–4 makale karşılaştırması: tablo tek makale analizlerinden modelsiz kurulur (analizi olmayan makale önce analiz edilir ve önbelleğe alınır); kural tabanlı uyarılar (eksik bilgi, ortak metrik yok); tek model çağrısıyla karşılaştırılabilirlik uyarıları, makaleden birebir alıntılı sayısal sonuçlar ve tarafsız özet; arayüzde ⚖️ Karşılaştır sekmesi.
- V6 (her satırda her makale, yalnızca seçili makalelere atıf), V7 (yüzde 0–100, oran 0–1, sayı alıntıda ve alıntı makalede), V8 (kanıtsız üstünlük ifadesi engeli) doğrulayıcıları; 21 yeni ağsız test (toplam 114).

#### Düzeltilenler (öğrencinin manuel testi 4'te bulunan, 2026-12-11)
- Groq `gpt-oss-120b` 3 makalede çıktı token sınırında kesiliyor ve ham traceback gösteriliyordu: kesilme artık açıklayıcı hata, `LLM_FALLBACK_REASONING_EFFORT=low`, küçültülmüş istem (`compare_v2`) ve tek kontrollü yeniden deneme.
- Başarısız karşılaştırmada tamamlanan analizler korunuyor; başarısız istekler sayaca ekleniyor; Türkçe hata mesajı ve "Yeniden dene" düğmesi; arayüzde hata ayrıntısı gizli.
- Sayısal sonuçlarda birim kaynaktan belirleniyor ve kaynak yazımı gösteriliyor; metrik adı kaynakta geçmeli; koşul kaynakta doğrulanamazsa işaretleniyor.
- Seçim kutusu (kısa etiketler, form dışı) ve satır kaydırmalı karşılaştırma tablosu.
- 16 regresyon testi (toplam 130).

#### Düzeltilenler (öğrencinin manuel testi 5'te bulunan, 2026-12-11)
- Karşılaştırma seçimi onay kutularına taşındı: seçim kutusunda bir makaleyi kaldırmak tüm seçimi siliyordu.
- Analiz ve karşılaştırma metinlerinde yüzde ölçeği denetimi (V5c): kaynakta oran olan "0.256" değerinin "%0.256" yazılması engellendi; analiz istemi `analysis_v3`.
- 6 regresyon testi (toplam 136).

### Adım 1 — Tek makale analizi

#### Eklenenler
- Faz 3 / Adım 1 — tek makale analizi: 11 alan, alan bazında getirme, makale başına 3 model çağrısı, "bulunamadı" / "alınamadı" ayrımı, sayfa numaralı alıntılar, oturum önbelleği; arayüzde Analiz sekmesi; V5a ve V5b doğrulayıcıları; 14 yeni test (2026-12-11).

#### Düzeltilenler (öğrencinin manuel testinde bulunan)
- Analiz: alan düzeyinde doğrulama ve hedefli düzeltme, "doğrulanamadı" durumu, kaynakça filtresi, gerçek istek/429/token muhasebesi, ilerleme göstergesi, eksik alanları yeniden deneme, "incelenen bölümlerde bulunamadı" ifadesi; Instructor düzeltme sayısındaki fazladan deneme hatası (2026-12-11).

#### Belgeler
- README'ye proje ilerleme ve özellik durumu tabloları, bu değişiklik geçmişi dosyası (2026-12-11).

#### Doğrulama
- Öğrenci manuel testi 3 (X1, Gemini + Groq): 11 alanın 9'u bulundu, 0 doğrulanamadı / alınamadı. "Eksik alanları yeniden dene" ve istek sayacı manuel olarak doğrulanmadı (yalnız otomatik testle).
- 93 ağsız test.

## Faz 2b — RAG çekirdeği, soru-cevap ve arayüz (2026-12-11)

Commit'ler: `4fb3a2c`, `8d2e9a1`, `86b10cc` · GitHub'a ilk push 2026-12-11 · CI #1 başarılı

### Eklenenler
- PDF alma ve doğrulama: tür, boyut (20 MB), sayfa (60), şifreli, boş ve metinsiz dosya reddi; Türkçe hata mesajları.
- Sayfa sınırını aşmayan parçalama (≈900 karakter, 150 örtüşme); LaTeX kaynaklı bozuk Türkçe harflerin düzeltilmesi.
- Gemini gömme modeli (`gemini-embedding-001`, 768 boyut) ve diskte gömme önbelleği.
- Hibrit getirme: Qdrant (bellek içi) + BM25 + RRF; makale başına uyarlanabilir getirme sayısı; gömme hizmeti çökerse BM25'e düşme.
- Lisansı doğrulanmış 6 makalelik örnek derlem, SHA-256 denetimli `manifest.json`.
- Kaynaklı soru-cevap (`qa.py`): model yalnızca kaynak kimliği ve alıntı verir, makale ve sayfa sistem tarafından çözülür; kanıt yoksa "yetersiz" cevabı; yorum kanıttan ayrı.
- Pydantic doğrulayıcıları V1–V5: getirilmemiş kaynak, sayfa dışı atıf, seçilmemiş makale, birebir olmayan alıntı ve tutarsız kanıt durumu reddedilir.
- Belge metnindeki sınırlayıcı etiketlerin etkisizleştirilmesi (belge içi komut enjeksiyonuna karşı).
- Streamlit arayüzü: Makaleler ve Soru-Cevap sekmeleri, açık onay olmadan kapalı PDF yükleme, oturum belleğinde yükleme, sayfa numaralı atıflar, sağlayıcı/token/süre bilgisi, oturum başına istek sınırı.
- İlk sayfa yazı düzenine dayalı başlık çıkarma, PDF bilgi alanı ve dosya adı yedeği; yüklenen makalelerde başlık düzenleme.

### Düzeltilenler (öğrencinin manuel testinde bulunan)
- Groq ile soru-cevapta "geçersiz istek" hatası: kök neden, akıl yürütme modelinin çıktı token sınırına ulaşmasıydı. `LLM_MAX_TOKENS` 3000'e çıkarıldı, açıklayıcı hata mesajı eklendi.
- Başarısız istekten sonra önceki cevabın güncel cevap gibi ekranda kalması.
- Yüklenen makalenin başlığına ilk sayfadaki lisans notunun karışması.

### Düzeltilenler (otomatik ve canlı testlerde bulunan)
- Gemini gömme cevabında sıra bilgisinin (`index`) boş gelmesi.
- Birleşik `[K1, K3]` ve `[Makale Adı, K7]` atıf işaretlerinin doğrulamadan kaçması.
- Tek makalede düşük getirme sayısı nedeniyle cevabı içeren parçanın kaçırılması.
- Arayüzde gecikmeli tablo güncellemesi, geride kalan istek sayacı ve yinelenen atıf satırları.

### Test
- 71 ağsız test; GitHub'dan alınan temiz kopyada `.env` olmadan da geçiyor.

## Faz 2a — Proje iskeleti (2026-12-11)

Commit: `d4ffb86`

### Eklenenler
- Tipli yapılandırma (`config.py`): sağlayıcı, model, gömme modeli, zaman aşımı ve yeniden deneme ortam değişkenleriyle; API anahtarı çıktılarda gizli.
- OpenAI uyumlu LLM istemcisi (`llm.py`): Gemini birincil, Groq yedek; hata türleri, yeniden deneme ve yedeğe geçiş.
- `.env.example`, bağımlılık sürümleri sabitlenmiş `requirements.txt` / `requirements-dev.txt`.
- GitHub Actions CI iş akışı (her push'ta `pytest`).
- Canlı sağlayıcı kontrol betiği (`scripts/saglayici_kontrol.py`); iki sağlayıcı ve gömme modeli 2026-12-11'de doğrulandı.

## Faz 1 — Mimari ve plan (2026-12-11)

Commit'ler: `a203de8` (`SPEC.md`, `AGENTS.md`), `d4ffb86` (`docs/MIMARI.md` repoya ilk kez bu commit'le eklendi)

### Eklenenler
- `docs/MIMARI.md`: teknoloji seçimleri, RAG akışı, şemalar, güvenlik tasarımı, test/değerlendirme, maliyet ve dağıtım stratejisi; O1–O7 kararları onaylandı.
- `SPEC.md` (kabul kriterleri) ve `AGENTS.md` (geliştirme kuralları).

## Faz 0 — Gereksinim analizi (2026-12-10)

Analiz 2026-12-10'da yapıldı; `docs/ANALIZ.md` repoya `d4ffb86` (2026-12-11) commit'iyle eklendi.

### Eklenenler
- `docs/ANALIZ.md`: hoca gereksinimlerinin incelenmesi, izlenebilirlik matrisi, riskler ve K1–K8 kararları.

## Başlangıç (2026-11-05)

Commit: `1337088` — Boş repo oluşturuldu.
