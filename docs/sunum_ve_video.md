# Proje tanıtımı: slaytlar ve videolar

> **Durum (25 Aralık 2026):** 6 slaytlık sunum ve QR kodları hazır ([PDF](sunum/ResearchPilot_Sunum.pdf), [PPTX](sunum/ResearchPilot_Sunum.pptx)). Video üretilmedi. Öğrenci kararı: en fazla 2 dakikalık ana video ve ayrıca 45 saniyelik kısa demo hazırlanacak; seslendirme olmayacak, altyazı videoya gömülecek. Barındırma yöntemi daha sonra kararlaştırılacak. Sayılar 23–24 Aralık 2026 sonuçlarıdır.

## 1. Amaç ve dayanak

Ders içinde ayrı bir sunum yapılmayacak; değerlendirme GitHub'daki proje tanıtımı ve kod üzerinden yapılacak (hocanın 24 Aralık 2026 tarihli Classroom duyurusu, öğrencinin aktarımı). Bu yüzden slaytlar **sözlü anlatım olmadan anlaşılacak** biçimde hazırlanır.

| Materyal | Dayanak | Tür |
|---|---|---|
| Tanıtım ve demo videosu, en fazla 2 dakika | `PROJE_ODEVI.md` §4 madde 4 | Resmî |
| 6 slaytlık sunum (PPTX) | `PROJE_ODEVI.md` §4 madde 7, `week10/sunum_sablonu.md`. Ders içi sunum kalktı | Hazırlanacak; dosya biçimi gönüllü |
| Sunumun PDF'i | — | Gönüllü |
| Bağımsız 45 saniyelik demo videosu | Sunum şablonunun demo slaytı için; ayrı dosya olarak istenmiyor | Gönüllü |
| QR kodları | Sunum şablonu: "Repo bağlantısı QR ya da kısa URL" | Şablon önerisi |

Akademik teslim raporu (`TESLIM.md` ve onun PDF'i) ile sunum PDF'i ayrı belgelerdir.

**Ses ve altyazı:** 45 saniyelik demo için şablon "ses gerekmez, altyazı/ok işareti var" der (`week10/sunum_sablonu.md`); kontrol listesi de "ses gerekmiyor" der (`week11/son_kontrol_listesi.md`). En fazla 2 dakikalık video için ses ya da altyazı şartı **bulunmadı**. Öğrenci kararı (25 Ara): iki video da seslendirmesiz, gömülü Türkçe altyazılı. §3 ve §4 önceki plandır; nihai süre ve metinler ham kayda göre belirlenecek.

## 2. Slaytlar

Aşağıdaki tablo 24 Aralık tarihli plandır. Üretilen sunumda plandan ayrılan noktalar:

- Slaytlar sözlü anlatım olmadan okunacağı için daha fazla açıklama içerir; kaynak dosyalar konuşmacı notlarındadır.
- Öğrencinin 25 Aralık revizyonuyla içerik yeniden düzenlendi; şablondaki 6 slayt sınırı korundu, ek slayt yok. Sıra: problem ve çözüm · mimari ve bulut altyapısı · uygulama çıktıları · değerlendirme, performans ve maliyet · güvenlik, yönetişim ve yazılım kalitesi · sonuçlar ve sınırlılıklar.
- 3. slaytta video yerine gerçek soru-cevap, yetersiz kanıt, makale analizi ve karşılaştırma görüntüleri vardır (`docs/img/`, yalnız kırpıldı). Video hazır olursa eklenebilir.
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

## 3. Video 1: tanıtım ve demo (en fazla 2 dakika)

Hedef 1:58. `PROJE_ODEVI.md` §4 sırası korunur: problem, demo, ölçüm ve maliyet, sınırlar.

| Süre | Ekran | Metin (seslendirme ya da ekran yazısı) |
|---|---|---|
| 0:00–0:15 | Slayt 1 | "Literatür tararken iki sorun var: yapay zekâ özetinin kaynağı belirsiz, farklı veri setlerinden gelen sayılar da yan yana konuyor. ResearchPilot bu ikisine odaklanıyor." |
| 0:15–0:30 | Slayt 2 | "Makale, sayfası belli parçalara ayrılıyor. Model yalnız soruyla ilgili parçaları görüyor. Kod, gösterilen alıntının makalede geçtiğini denetliyor." |
| 0:30–1:15 | **Gerçek demo kaydı** (§4) | "Makale İngilizce, sorum Türkçe. Kaynak kartı cümlenin aslını ve sayfasını gösteriyor. Altında model, süre ve token yazıyor. Makalede olmayan bütçeyi sorunca kanıt bulamadığını söylüyor." |
| 1:15–1:35 | Slayt 4 | "Otuz dört bağımsız vakada Gemini yirmi dört, Groq yirmi geçti. En zayıf yer analiz: üç ve sıfır. Bir soru yaklaşık binde iki dolar." |
| 1:35–1:48 | Slayt 5 | "Alıntı doğruyken cümle yanlış olabilir; uygulama bunu engellemiyor. On üç saldırıdan dördü hâlâ açık." |
| 1:48–1:58 | Slayt 6 | "Sırada cümle ile alıntıyı karşılaştırmak ve gerçek kullanıcıyla ölçmek var. Kod ve uygulama bağlantıda." |

## 4. Video 2: bağımsız demo (45 saniye)

**Ayrı çekim yapılmaz.** Video 1'in 0:30–1:15 arasındaki ekran kaydı tek başına dışa aktarılır. Ses gerekmez; dört kısa yazı ya da ok eklenir.

| Kayıt içi süre | Hareket | Ekran yazısı |
|---|---|---|
| 0–5 sn | Makale A seçili; soru yapıştırılır: *"Hedef tabanlı duygu analizi için oluşturulan veri seti kaç örnek içeriyor ve nasıl etiketlenmiş?"* | İngilizce makale, Türkçe soru |
| 5–22 sn | Cevap; ilk kaynak kartı açılır | Alıntı ve sayfa numarası |
| 22–30 sn | Model, süre ve token satırı | Model, süre, token |
| 30–45 sn | *"Bu çalışmaların proje bütçesi ne kadardı?"* → "kanıt bulunamadı" | Kanıt yoksa bunu söyler |

**Beklenen cevap (G2):** 3952 tweet, üç etiket, iki etiketleyici, uyum κ = 0,855 (Mutlu ve Özgür 2022, s. 2). Kayıttaki cevap farklıysa kaynakla karşılaştırılır.

### 4.1 API hata verirse

1. Bir kez daha denenir. Gemini geçici hata verirse uygulama Groq'a geçer ve bunu yazar; bu görüntü kullanılabilir.
2. Yine olmazsa daha önce alınmış **gerçek** kayıt kullanılır ve ekrana "Önceden kaydedildi, [tarih]" yazılır.
3. Elle yazılmış ya da düzeltilmiş bir cevap sistem çıktısı gibi gösterilmez. Bekleme kesilirse "bekleme kısaltıldı" yazılır.

### 4.2 Kayıttan önce

- [ ] Güncel sürüm push edildi, CI yeşil, canlı uygulama açıldı.
- [ ] İki soru bir kez denendi; cevap kaynağıyla karşılaştırıldı. Yanlışsa gizlenmez: sınırlılık olarak anlatılır ya da başka demo girdisi seçilir.
- [ ] Tarayıcı 1280 piksel genişlikte, yakınlık %100. Sorular metin dosyasından yapıştırılır.
- [ ] `.env`, sağlayıcı panelleri, e-posta, bildirimler ve kişisel sekmeler kapalı.
- [ ] Yalnız örnek derlem kullanılıyor. Kaydın hangi sürümden alındığı not edildi (canlı ya da yerel).

## 5. Dosyalar ve yayın

| Dosya | Önerilen yer |
|---|---|
| Teslim raporu PDF'i | `docs/teslim/ResearchPilot_Teslim.pdf` |
| Sunum | `docs/sunum/ResearchPilot_Sunum.pptx` ve `.pdf` |
| 45 saniyelik demo | `docs/sunum/ResearchPilot_Demo_45sn.mp4` |
| QR kodları | `docs/sunum/qr_repo.png`, `docs/sunum/qr_uygulama.png` |
| Yeni ekran görüntüleri | `docs/img/` (mevcut bağlantılar bozulmaz) |

- **Video 1'in yeri kararlaştırılmadı.** Hocanın son açıklaması (öğrencinin aktarımı) içeriklerin GitHub'da repo altında olmasını istiyor; video sığmazsa ya da sorun çıkarsa bağlantı kabul ediliyor. Dosya küçükse repoya eklenir; değilse bağlantısı README ve TESLIM'e yazılır ve gizli pencerede denenir. *(Önceki plan yalnız "liste dışı" YouTube bağlantısıydı.)*
- **Boyut:** GitHub 100 MB üstü dosyayı kabul etmez, 50 MB üstünde uyarır. Video gömülü PPTX de bu sınıra girer. Hedef: 45 saniyelik kayıt en fazla 15 MB (1280×720, H.264), PPTX en fazla 25 MB.
- PDF'te gömülü video oynamaz; demo slaytındaki görüntü videoya bağlanır.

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
