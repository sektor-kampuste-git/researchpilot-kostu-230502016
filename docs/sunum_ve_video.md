# Demo videosu ve sunum hazırlığı

> **Taslak.** `[…]` alanları sonuçlar açıklanınca doldurulur; tahminle doldurulmaz. Dayanak: `PROJE_ODEVI.md` §4, `week10/sunum_sablonu.md`, `week10/sunum_rubrigi.md`.

## 1. Demo videosu

Hedef en fazla 2 dakika: hem ödevdeki 2 dakika sınırına hem geri bildirimdeki 2 dk 30 sn sınırına uyar.

| Süre | Ekranda | Söylenecek metin |
|---|---|---|
| 0:00–0:15 | Uygulamanın açılışı | "Literatür taraması yapan bir öğrenci onlarca makaleyi okuyup sonuçlarını karşılaştırır. Kaynağı belli olmayan bir özet ise güven vermez. ResearchPilot her bilgiyi alıntısı ve sayfasıyla gösterir." |
| 0:15–0:30 | Soru-Cevap: örnek makale A seçili, SPEC'teki G2 sorusu | "Makale İngilizce, soru Türkçe. Sistem ilgili bölümleri buluyor, cevabı üretiyor ve dayandığı cümleyi sayfasıyla gösteriyor." |
| 0:30–0:42 | Aynı sekmede kapsam dışı soru (G5: proje bütçesi) | "Makalede olmayan bir şeyi sorduğumda uydurmak yerine kanıt bulamadığını söylemesi gerekiyor." |
| 0:42–1:00 | Önceden hazırlanmış karşılaştırma (G4) | "Karşılaştırmada makaleler yan yana geliyor. Veri setleri farklıysa sayıların doğrudan karşılaştırılamayacağı belirtiliyor." |
| 1:00–1:25 | README değerlendirme ve maliyet tabloları | "39 vakalık testte Gemini 29, Groq […] vakayı geçti. 13 saldırı denedim; yedisi en az bir yolda kırıldı, üçünü düzelttim. Bir sorunun maliyeti yaklaşık binde iki dolar." |
| 1:25–1:45 | Kaynak kartı ve uyarı | "En önemli sınırı şu: alıntı doğru olsa bile yanındaki cümle yanlış olabilir. Bu yüzden sonuç bir taslaktır, son kontrol kullanıcıdadır." |

**Kayıttan önce**
- [ ] Karşılaştırmayı önceden çalıştır; kayıtta bekleme olmasın.
- [ ] Ekrandaki cevabı kaynağıyla karşılaştır. Yanlışsa gizleme: ya sınırlılık olarak anlat ya da başka bir demo girdisi seç.
- [ ] `.env`, sağlayıcı panelleri, e-posta, bildirimler ve kişisel sekmeler kapalı.
- [ ] Yalnız örnek derlemi kullan; telifli makale gösterme.
- [ ] Videoyu "liste dışı" yükle, bağlantıyı gizli pencerede dene.

## 2. Üç dakikalık sunum (zorunlu görev değil)

> Sınıf içi sözlü sunum yapılmayacak (öğrencinin bildirdiği güncel bilgi, 23 Aralık 2026). Plan silinmedi; gerekirse kullanılır. Demo videosu (§1) zorunlu kalır.

| Süre | Slayt | Anlatılacak |
|---|---|---|
| 0:00–0:30 | Problem | Kim: literatür taraması yapan öğrenci ve araştırmacılar. Acı: farklı veri setlerinin sayılarını kıyaslamak ve kaynaksız özete güvenmek. Süreyi ölçmedim, bunu açıkça söylüyorum |
| 0:30–1:00 | Çözüm ve mimari | PDF → parçalar → anlamsal arama ve anahtar kelime araması → model → doğrulayıcılar. Gemini birincil, Groq yedek; ikisi de ortam değişkeniyle değişir |
| 1:00–1:45 | Demo kaydı (en fazla 45 sn) | Soru → alıntılı cevap → token, süre |
| 1:45–2:20 | Ölçüm | Gemini 24/34 bağımsız vaka (tümünde 29/39), Groq […] · hakem–insan uyumu […] · 13 saldırı · soru başına 0,00175 $. **Ne bozuldu:** modelin yazdığı görsel adresi tarayıcıdan dışarı istek attırabiliyordu; metin etkisizleştirildi |
| 2:20–2:45 | Risk ve yönetişim | Sınırlı risk (ön değerlendirme). İnsan onayı: yükleme öncesi onay ve sonuçta alıntı kontrolü. Açık sınır: yanlış cümle engellenmiyor |
| 2:45–3:00 | Sonraki adım | Cümle–alıntı denetimini güçlendirmek; elle tarama süresini ölçecek gönüllü kullanıcılar aramak |

**Hazırlık:** kronometreyle 2 prova; demo kaydı ve slaytların PDF'i yerelde; ağ yoksa kullanılacak ekran görüntüleri.

## 3. Soru-cevap hazırlığı

| Soru | Kısa cevap | Dosya |
|---|---|---|
| RAG'i neden kullandın? | Model yalnız bulunan bölümlere dayanıyor; böylece kaynak ve sayfa gösterilebiliyor. Belgenin tamamı da her soruda gönderilmiyor | `researchpilot/qa.py` |
| Arama nasıl çalışıyor? | Anlamsal arama ve BM25 birlikte çalışır, sıralamaları RRF ile birleşir. Biri anlam yakınlığını, diğeri sayı ve kısaltmaları yakalar | `researchpilot/retrieval.py` |
| Sayfa numarası uydurulabilir mi? | Kaynak kartındaki sayfayı model yazmaz; kaynak kimliğinden sistem bulur. Cevap metnindeki sayfa ifadesi ise engellenmez, uyarı çıkar | `researchpilot/schemas.py` |
| Model yanılırsa? | Alıntı kaynakta birebir yoksa kabul edilmez. Alıntı doğru, cümle yanlışsa kod durdurmaz; kullanıcı kontrol etmeli | `redteam/saldirilar.md` (RT-10) |
| Neden Gemini ve Groq? | İkisinin de ücretsiz katmanı ve OpenAI uyumlu adresi var. Gemini geçici hata verirse Groq devreye girer | `researchpilot/llm.py` |
| PDF'in içine talimat gizlenirse? | Metin veri olarak verilir. Model yine de kanarsa dış eylem yapamaz; bağlantı ve görseller etkisizdir | `researchpilot/security.py` |
| Dondurma ne demek? | Ölçüm kuralları ve ilgili kod koşudan önce kilitlendi; sonuç görülüp kural değiştirilmedi | `eval/dondurma.json` |
| Hakem model neden gerekli? | Kurallar anlamı tam ölçemez. Hakemin güvenilirliğini benim etiketlerimle karşılaştırıyorum. 10 cevap küçük bir örnek, sonuç yalnız betimseldir | `eval/hakem.py` |
| Etiketlerin bağımsız mı? | Hayır, tam bağımsız diyemem. Etiketleri ben yazdım, bazı durumları ChatGPT'ye danıştım; bunu sınırlılık olarak yazdım | `docs/EVAL_PLAN.md` §17 |
| Karşılaştırma tablosunu model mi yazıyor? | Tablo, hazır analizlerden kodla kurulur. Model yalnız uyarıları ve sayısal sonuçları çıkarır | `researchpilot/compare.py` |
| Kişisel veri nereye gidiyor? | Metin parçaları Google ve Groq'a gider. Dosya diske yazılmaz, izlerde soru ve belge metni yoktur | `docs/model_karti.md` |
| Kodu kim yazdı? | Kodun taslağını Claude Code yazdı. Kapsam, kararlar, onaylar, elle testler ve etiketler benim | README "AI kullanımı" |
