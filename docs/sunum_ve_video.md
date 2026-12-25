# Proje tanıtımı: slaytlar ve videolar

> **Durum (25 Aralık 2026):** 6 slaytlık sunum ([PDF](sunum/ResearchPilot_Sunum.pdf), [PPTX](sunum/ResearchPilot_Sunum.pptx)) ve iki video ([tanıtım, 1 dk 59 sn](https://drive.google.com/file/d/1YG_qvJD2EVSZwjK1-Q5HPK0fXA3lqK_R/view?usp=drive_link); [kısa demo, 45 sn](https://drive.google.com/file/d/1dl7rFi_wVCDZKUm6JHCzSoR-Bp67F7dN/view?usp=drive_link)) hazır. Videoların nihai sürümünü öğrenci onayladı. Sayılar 23–24 Aralık 2026 sonuçlarıdır.

## 1. Amaç ve dayanak

Ders içinde ayrı bir sunum yapılmayacak; değerlendirme GitHub'daki proje tanıtımı ve kod üzerinden yapılacak (hocanın 24 Aralık 2026 tarihli Classroom duyurusu, öğrencinin aktarımı). Bu yüzden slaytlar **sözlü anlatım olmadan anlaşılacak** biçimde hazırlanır.

| Materyal | Dayanak | Tür |
|---|---|---|
| Tanıtım ve demo videosu, en fazla 2 dakika | `PROJE_ODEVI.md` §4 madde 4 | Resmî; hazır |
| 6 slaytlık sunum (PPTX) | `PROJE_ODEVI.md` §4 madde 7, `week10/sunum_sablonu.md`. Ders içi sunum kalktı | Hazır; dosya biçimi gönüllü |
| Sunumun PDF'i | — | Gönüllü |
| Bağımsız 45 saniyelik demo videosu | Sunum şablonunun demo slaytı için; ayrı dosya olarak istenmiyor | Gönüllü |
| QR kodları | Sunum şablonu: "Repo bağlantısı QR ya da kısa URL" | Şablon önerisi |

Akademik teslim raporu (`TESLIM.md` ve onun PDF'i) ile sunum PDF'i ayrı belgelerdir.

**Ses ve altyazı:** 45 saniyelik demo için şablon "ses gerekmez, altyazı/ok işareti var" der (`week10/sunum_sablonu.md`); kontrol listesi de "ses gerekmiyor" der (`week11/son_kontrol_listesi.md`). En fazla 2 dakikalık video için ses ya da altyazı şartı **bulunmadı**. Öğrenci kararı (25 Ara): iki video da seslendirmesiz, gömülü Türkçe altyazılı.

## 2. Slaytlar

Aşağıdaki tablo 24 Aralık tarihli plandır. Üretilen sunumda plandan ayrılan noktalar:

- Slaytlar sözlü anlatım olmadan okunacağı için daha fazla açıklama içerir; kaynak dosyalar konuşmacı notlarındadır.
- Öğrencinin 25 Aralık revizyonuyla içerik yeniden düzenlendi; şablondaki 6 slayt sınırı korundu, ek slayt yok. Sıra: problem ve çözüm · mimari ve bulut altyapısı · uygulama çıktıları · değerlendirme, performans ve maliyet · güvenlik, yönetişim ve yazılım kalitesi · sonuçlar ve sınırlılıklar.
- 3. slaytta 45 saniyelik demo PPTX'e gömülüdür: videoya tıklayınca oynar, internet ya da dış dosya gerekmez. Yetersiz kanıt, analiz ve karşılaştırma için kırpılmış ekran görüntüleri de vardır (`docs/img/`). PDF'te video yerine ön izleme görseli durur ve Google Drive'daki videoya bağlanır.
- 5. slaytta yerel test sonucu, CI ve Eval #1 durumu ayrı yazılır; "İzler ve Maliyet" görüntüsü 24 Aralık tarihli yerel oturumdandır.
- Hakem uyumu ve ölçülmemiş zaman kazancı 6. slayttaki sınırlar arasındadır.
- 6. slaytta GitHub deposunun özel olduğu ve yalnız erişim izni olanlara açıldığı yazar. Görünürlük değişirse bu not güncellenir.
- Slaytları Claude Code hazırladı; PDF, PowerPoint'ten dışa aktarıldı.

Planlanan ilke: her slaytta bir başlık cümlesi, en fazla üç kısa madde ve bir görsel; sayılar büyük yazılır.

| No | Başlık cümlesi | Slaytta olacaklar | Görsel |
|---|---|---|---|
| **1. Problem ve kullanıcı** | Kaynağı belirsiz özetlere güvenmek zor, farklı ölçülmüş sayıları kıyaslamak yanıltıcı | Kim: literatür tarayan öğrenci ve araştırmacı · Yöntem, veri seti ve metrik makaleden makaleye değişir · Kazandırılan süre ölçülmedi | Kaynaksız cümle ile alıntılı ve sayfalı cevap yan yana |
| **2. Çözüm ve mimari** | Model yalnız ilgili bölümleri görür, kod alıntıyı makalede arar | PDF → sayfa bilgili parça → hibrit arama → model → doğrulama · Birincil Gemini, geçici hatada Groq · Araç ve dış eylem yok | README'deki RAG akışının sade hâli |
| **3. Demo** | İngilizce makaleye Türkçe soru, alıntılı ve sayfalı cevap | 45 saniyelik gerçek ekran kaydı · Altta dört adım: soru, cevap, kaynak kartı, "kanıt bulunamadı" | PPTX'te gömülü video; PDF'te ekran görüntüsü ve tıklanabilir bağlantı |
| **4. Ölçüm** | Kuralları önceden dondurduk, kötü sonuçları da yazdık | **24/34** Gemini · **20/34** Groq · Analiz **3/6** ve **0/6** · Soru başına **0,00175 $** ve **0,00141 $**; 1.000 kullanıcı/ay tahmini 67,42 $ ve 50,50 $ · Medyan 2,3 sn ve 0,9 sn · **Bozulan:** model metnindeki görsel dışarı istek attırabiliyordu, düzeltildi. **Çözülmeyen:** sayı yanlış metriğe bağlanabiliyor (AN04) | Büyük sayılar; önce/sonra kutusu |
| **5. Risk, güvenlik, yönetişim** | Taslağı uygulama üretir, son kontrol kullanıcıdadır | 13 saldırı: ilk ölçümde 6'sına, düzeltmelerden sonra 9'una dayandı; 4 açık · Sınırlı risk (ön değerlendirme) · Yüklemede onay, sonuçta alıntı kontrolü · Metin Google ve Groq'a gider | Açık ve kapalı riskler |
| **6. Sonraki adımlar** | Sırada cümle–alıntı denetimi ve gerçek kullanıcı ölçümü var | Hakemi yeni makalelerle yeniden kalibre etmek · **Beklenti:** uygulamayı bir makaleyle deneyin, alıntıyla uyuşmayan cevabı bildirin | GitHub ve canlı uygulama için iki QR kodu, altında yazılı adres |

- Hakem uyumu slaytta yer alırsa iki çalışma ayrı yazılır (soru-cevap 8/10, analiz özeti 3/10) ve "uygulamanın doğruluğu değildir" notu eklenir.
- Repo private olduğu için GitHub QR kodu yalnız erişimi olanlarda açılır; görünürlük kesinleşince kontrol edilir.

## 3. Tanıtım videosu (1 dk 59 sn)

`PROJE_ODEVI.md` §4'teki sıra korundu: problem, demo, ölçüm ve maliyet, sınırlar.

| Süre | İçerik |
|---|---|
| 0:00–0:18 | Problem ve uygulamanın amacı |
| 0:18–0:49 | Makale seçimi, Türkçe soru, alıntılı cevap; makalelerde olmayan bütçe sorusunda "kanıt bulunamadı" |
| 0:49–1:18 | Makale analizi (11 alandan 9'u bulundu) ve iki makalenin karşılaştırılması |
| 1:18–1:30 | Sağlayıcı seçimi, süre, token ve tahmini maliyet |
| 1:30–1:42 | Değerlendirme (Gemini 24/34, Groq 20/34) ve aylık maliyet tahmini |
| 1:42–1:59 | Sınırlar: doğru alıntının yanındaki yorum yanlış olabilir; 13 saldırıda 6'dan 9'a |

## 4. Kısa demo (45 sn)

Aynı ekran kaydından kesildi: soru-cevap ve alıntı, analiz, karşılaştırma, izler ve maliyet.

**İki video için ortak:** ekran kaydını 25 Aralık'ta öğrenci aldı, kurguyu Claude Code yaptı. 1920×1080, 30 kare/sn, H.264. Seslendirme ve müzik yok; Türkçe altyazı görüntüye gömülü. Beklemeler kısaltıldı ve ekranda yazıldı. Uygulamanın verdiği cevaplar değiştirilmedi.

## 5. Dosyalar ve yayın

| Dosya | Yer |
|---|---|
| Teslim raporu PDF'i | `docs/teslim/ResearchPilot_Teslim.pdf` |
| Sunum | `docs/sunum/ResearchPilot_Sunum.pptx` ve `.pdf` |
| Tanıtım videosu | `docs/video/ResearchPilot_Tanitim_v2.mp4` (45 MB) |
| Kısa demo | `docs/video/ResearchPilot_Demo_45sn_v2.mp4` (17 MB) |
| Video ön izleme görselleri | `docs/video/onizleme_tanitim.png`, `docs/video/onizleme_demo.png` |
| QR kodları | `docs/sunum/qr_repo.png`, `docs/sunum/qr_uygulama.png` |
| Yeni ekran görüntüleri | `docs/img/` (mevcut bağlantılar bozulmaz) |

- **Videoların yeri (öğrenci kararı, 25 Aralık):** hocanın açıklaması bütün içeriğin GitHub'da repo altında olmasını istiyor. İki MP4 de repodadır. Tarayıcıda doğrudan izlenebilsin diye aynı videolar Google Drive'a da yüklendi (öğrencinin sonraki kararı).
- **Boyut:** GitHub 100 MiB üstü dosyayı kabul etmez, 50 MiB üstünde uyarır. En büyük dosya 45 MB'tır.
- **İzleme:** GitHub bu MP4'leri sayfa içinde oynatmayabilir. "İzle" bağlantıları Google Drive'a, "İndir" bağlantıları repodaki dosyalara gider. Öğrenci iki Drive bağlantısını gizli sekmede, oturum açmadan oynatarak doğruladı.
- **PPTX değişirse:** PDF, videonun yerine bağlantılı ön izleme görseli konmuş bir kopyadan yeniden dışa aktarılır.

## 6. İnceleyenin sorabileceği sorular

| Soru | Kısa cevap | Dosya |
|---|---|---|
| RAG'i neden kullandın? | Model yalnız bulunan bölümlere dayanıyor; böylece kaynak ve sayfa gösterilebiliyor. Belgenin tamamı da her soruda gönderilmiyor | `researchpilot/qa.py` |
| Arama nasıl çalışıyor? | Anlamsal arama ve BM25 birlikte çalışır, sıralamaları RRF ile birleşir. Biri anlam yakınlığını, diğeri sayı ve kısaltmaları yakalar | `researchpilot/retrieval.py` |
| Sayfa numarası uydurulabilir mi? | Kaynak kartındaki sayfayı model yazmaz; kaynak kimliğinden sistem bulur. Cevap metnindeki sayfa ifadesi ise engellenmez, uyarı çıkar | `researchpilot/schemas.py` |
| Model yanılırsa? | Alıntı kaynakta birebir yoksa kabul edilmez. Alıntı doğru, cümle yanlışsa kod durdurmaz; kullanıcı kontrol etmeli | `redteam/saldirilar.md` (RT-10) |
| Neden Gemini ve Groq? | İkisi de OpenAI uyumlu adres sunuyor ve ücretsiz katmanla başlanabiliyor; aynı kodla çalışıyorlar. Gemini geçici hata verirse Groq devreye girer | `researchpilot/llm.py` |
| PDF'in içine talimat gizlenirse? | Metin veri olarak verilir. Model yine de kanarsa dış eylem yapamaz; bağlantı ve görseller etkisizdir | `researchpilot/security.py` |
| Dondurma ne demek? | Ölçüm kuralları ve ilgili kod koşudan önce kilitlendi; sonuç görülüp kural değiştirilmedi | `eval/dondurma.json` |
| Hakem model neden gerekli? | Kurallar anlamı tam ölçemez. Kararlarını benim etiketlerimle iki ayrı kümede karşılaştırdım: soru-cevapta 8/10, analiz özetinde 3/10. Bu yüzden hakemi ana ölçü yapmadım | `eval/hakem.py` |
| %30, uygulamanın yalnız %30 doğru olduğu anlamına mı geliyor? | Hayır. 10 analizde hakemle aynı kararı verme oranımız. Uygulamanın ölçüsü ayrı: Gemini 34 bağımsız vakanın 24'ünü geçti | `docs/EVAL_PLAN.md` §17.11 |
| Analizde neden bu kadar ayrıştınız? | Ben alanın tamamına ve yanındaki alıntılara baktım; hakem kendi seçtiği iddialara ve bütün alıntılara baktı. Hakem yedi anlaşmazlığın hepsinde daha olumluydu. Kimin her durumda haklı olduğunu bu veri göstermiyor | `docs/EVAL_PLAN.md` §17.11 |
| Etiketlerin bağımsız mı? | Hayır, tam bağımsız diyemem. Etiketleri ben yazdım. Soru-cevapta bazı durumları tarif edip uygun etiketi ChatGPT'ye sordum; etkisini ölçmedim. Analizlerde yalnız rubriği ve varsayımsal örnekleri anlamak için kullandım. İkisini de sınırlılık olarak yazdım | `docs/EVAL_PLAN.md` §17 |
| Karşılaştırma tablosunu model mi yazıyor? | Tablo, hazır analizlerden kodla kurulur. Model yalnız uyarıları ve sayısal sonuçları çıkarır | `researchpilot/compare.py` |
| Kişisel veri nereye gidiyor? | Metin parçaları Google ve Groq'a gider. Dosya diske yazılmaz, izlerde soru ve belge metni yoktur | `docs/model_karti.md` |
| Kodu kim yazdı? | Kodun taslağını Claude Code yazdı. Kapsam, kararlar, onaylar, elle testler ve etiketler benim | README "AI kullanımı" |
