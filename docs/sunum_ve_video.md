# Demo videosu ve sunum hazırlığı

> **Taslak.** Çekim ve prova yapılmadı. `[…]` alanları sonuçlar açıklanınca doldurulur; tahminle doldurulmaz. Dayanak: `PROJE_ODEVI.md` §4, `week10/sunum_sablonu.md`, `week10/sunum_rubrigi.md`.

## 1. Demo videosu

Hedef en fazla 2 dakika: hem ödevdeki 2 dakika sınırına hem geri bildirimdeki 2 dk 30 sn sınırına uyar.

### 1.1 Çekim akışı

Makale A: Mutlu & Özgür (2022), İngilizce. Karşılaştırma: A, Çakıcı (2024) ve Arzu & Aydoğan (2023).

| Süre | Ekran ve hareket | Söylenecek metin |
|---|---|---|
| 0:00–0:14 | **Makaleler:** altı örnek makale | "Literatür tararken onlarca makaleyi okuyup sonuçlarını karşılaştırmak gerekiyor. Kaynağı belli olmayan bir özet güven vermiyor. ResearchPilot bu yüzden her bilgiyi alıntısıyla gösteriyor." |
| 0:14–0:22 | **Soru-Cevap:** makale A işaretli; soru yapıştırılır: *"Hedef tabanlı duygu analizi için oluşturulan veri seti kaç örnek içeriyor ve nasıl etiketlenmiş?"* → Sor | "Makale İngilizce, sorum Türkçe. Veri setinin kaç örnek içerdiğini soruyorum." |
| 0:22–0:40 | Cevap; ilk kaynak kartı açık, alıntı ve sayfa görünür | "Sistem ilgili bölümleri bulup cevabı üretti. Her bilginin yanında kaynak numarası var. Kartta cümlenin aslını ve sayfasını görüyorum. Alıntı makalede birebir geçmiyorsa sistem bunu kabul etmiyor." |
| 0:40–0:52 | Aynı sekme: *"Bu çalışmaların proje bütçesi ne kadardı?"* → "kanıt bulunamadı" | "Makalede olmayan bir şeyi sorduğumda da cevap uydurmuyor, kanıt bulamadığını söylüyor." |
| 0:52–1:14 | **Karşılaştır:** önceden hazırlanmış sonuç; önce uyarılar, sonra tablo | "Üç makaleyi karşılaştırdım. Bu sonucu kayıttan önce hazırladım. Veri setleri farklı olduğu için sayıların doğrudan kıyaslanamayacağını söylüyor ve hangisinin daha iyi olduğuna karar vermiyor." |
| 1:14–1:38 | README: değerlendirme, sonra maliyet tablosu | "Kuralları önceden kilitleyip otuz dokuz vakayla denedim. Gemini bağımsız otuz dört vakanın yirmi dördünü geçti. [Groq sonucu.] Bir sorunun maliyeti yaklaşık binde iki dolar." |
| 1:38–1:55 | Soru-Cevap: cevabın altındaki taslak notu | "En önemli sınırı şu: alıntı doğru olsa bile yanındaki cümle yanlış olabilir. Uzun analizlerde ayrıntı da atlayabiliyor. Bu yüzden sonuç bir taslak; son kontrol kullanıcıda." |

**Groq cümlesi:** sonuç açıklandıysa sayısı okunur. Açıklanmadıysa: "Groq'un ölçümü henüz tamamlanmadı."

**Beklenen cevap (G2):** 3952 tweet, üç etiket, iki etiketleyici, uyum κ = 0,855 (A, sayfa 2). Kayıttaki cevap bundan farklıysa kayıt durdurulup kaynakla karşılaştırılır.

### 1.2 API hata verirse

1. Bir kez daha denenir. Gemini geçici hata verirse uygulama Groq'a geçer ve bunu yazar; bu görüntü kullanılabilir ve "birincil sağlayıcı yanıt vermedi, yedek devreye girdi" denir.
2. Yine olmazsa provada alınmış **gerçek** ekran kaydı kullanılır. Ekrana "Önceden kaydedildi, [tarih]" yazılır.
3. Kayıt da yoksa sonuç ekranının görüntüsü gösterilir ve canlı çalışmadığı açıkça söylenir.
4. Elle yazılmış ya da düzeltilmiş bir cevap sistem çıktısı gibi gösterilmez. Beklemeler kesilebilir; kesildiyse "bekleme kısaltıldı" yazılır.

### 1.3 Kayıttan önce

- [ ] Karşılaştırmayı önceden çalıştır (analizler hazır değilse yaklaşık 10 istek; oturum sınırı 40).
- [ ] Ekrandaki cevabı kaynağıyla karşılaştır. Yanlışsa gizleme: ya sınırlılık olarak anlat ya da başka bir demo girdisi seç.
- [ ] Soruları bir metin dosyasından yapıştır; tarayıcıyı 1280 piksel genişliğe ve %100 yakınlığa ayarla.
- [ ] Yerelde çekiyorsan Streamlit'in sağ alttaki İngilizce bilgi kutusunu kapat.
- [ ] `.env`, sağlayıcı panelleri, e-posta, bildirimler ve kişisel sekmeler kapalı.
- [ ] Yalnız örnek derlemi kullan; telifli makale gösterme.
- [ ] Videonun hangi sürümden çekildiğini not et (canlı ya da yerel).
- [ ] Videoyu "liste dışı" yükle, bağlantıyı gizli pencerede dene.

## 2. Üç dakikalık sunum (zorunlu hazırlık)

> Format: 3 dakika sunum + 2 dakika soru-cevap (`week11/sunum_gunu_akisi.md`). Tarih ve puanlama kesinleşmedi; ayrıntı: [`ISTER_TAKIP.md`](ISTER_TAKIP.md) §1. Rubrikte 3:00'ü aşmak puan kırar, 3:30'da sunum kesilir; bu yüzden hedef 2:50'dir.

| Süre | Slayt | Slaytta yazacak | Konuşma |
|---|---|---|---|
| 0:00–0:25 | **1. Problem** | Kim: literatür tarayan öğrenci ve araştırmacı · Kaynağı belirsiz özet · Kıyaslanamayan sayılar | "Merhaba, ben Sude Çakır. Literatür tararken iki sorun yaşanıyor: yapay zekânın verdiği özetin kaynağı belli değil, farklı veri setlerinden gelen sayılar da yan yana konup kıyaslanıyor. ResearchPilot bu iki soruna odaklanıyor." |
| 0:25–0:55 | **2. Çözüm ve mimari** | PDF → parça → hibrit arama → model → doğrulama · Gemini, yedek Groq · Araç ve dış eylem yok | "Makale, sayfa numarası belli parçalara ayrılıyor. Soru gelince anlam araması ve kelime araması birlikte çalışıyor. Model yalnız bulunan parçaları görüyor. Sonra kod, alıntının gerçekten makalede geçtiğini denetliyor. Birincil model Gemini; geçici hatada Groq devreye giriyor." |
| 0:55–1:40 | **3. Demo** (45 sn kayıt) | Ekran kaydı | "Makale İngilizce, soru Türkçe. Cevaptaki kaynak numarası beni cümlenin aslına ve sayfasına götürüyor. Altında kullanılan model, token ve süre yazıyor. Makalede olmayan bir bilgiyi, proje bütçesini sorduğumda ise kanıt bulunamadığını söylüyor." |
| 1:40–2:15 | **4. Ölçüm** | Gemini 24/34 (%70,6), tümü 29/39 · Groq […] · Hakem–insan uyumu […] · 13 saldırı: 7 kırıldı, 3 düzeldi · Soru başına 0,00175 $ | "Kuralları nihai koşudan önce kilitledim. Gemini bağımsız otuz dört vakanın yirmi dördünü geçti. En zayıf yer analiz: altıda üç. On üç saldırı denedim, yedisi en az bir yolda kırıldı. En ciddisi, model metnindeki bir görselin dışarı istek attırabilmesiydi; bunu kapattım." |
| 2:15–2:35 | **5. Risk ve yönetişim** | Sınırlı risk (ön değerlendirme) · Yüklemede onay, sonuçta alıntı kontrolü · Açık: yanlış cümle engellenmiyor | "Ön değerlendirmem sınırlı risk. İnsan iki yerde devrede: yüklemeden önce onay, kullanmadan önce alıntı kontrolü. Açık kalan risk şu: alıntı doğruyken cümle yanlış olabilir." |
| 2:35–2:50 | **6. Sonraki adım** | Cümle–alıntı denetimi · Gerçek kullanıcıyla süre ölçümü | "Sırada cümle ile alıntı arasındaki denetimi güçlendirmek ve gerçek kullanıcılarla kazandırdığı zamanı ölçmek var. Teşekkür ederim." |

`[…]` alanları ölçüm açıklanana kadar slaytta "ölçüm sürüyor" diye yazılır.

**45 saniyelik demo kaydı:** 0–5 sn soru yapıştırılır · 5–22 sn cevap ve açık kaynak kartı · 22–30 sn token ve süre satırı · 30–45 sn bütçe sorusu ve "kanıt bulunamadı". Ses kaydedilmez, sunarken anlatılır. Ağ yoksa aynı dört anın ekran görüntüleri kullanılır.

**Hazırlık**
- [ ] 6 slayt (sade; uzun metin yok) ve PDF kopyası
- [ ] Demo kaydı ve dört ekran görüntüsü yerelde
- [ ] Kronometreyle 2 prova

## 3. Soru-cevap hazırlığı

| Soru | Kısa cevap | Dosya |
|---|---|---|
| RAG'i neden kullandın? | Model yalnız bulunan bölümlere dayanıyor; böylece kaynak ve sayfa gösterilebiliyor. Belgenin tamamı da her soruda gönderilmiyor | `researchpilot/qa.py` |
| Arama nasıl çalışıyor? | Anlamsal arama ve BM25 birlikte çalışır, sıralamaları RRF ile birleşir. Biri anlam yakınlığını, diğeri sayı ve kısaltmaları yakalar | `researchpilot/retrieval.py` |
| Sayfa numarası uydurulabilir mi? | Kaynak kartındaki sayfayı model yazmaz; kaynak kimliğinden sistem bulur. Cevap metnindeki sayfa ifadesi ise engellenmez, uyarı çıkar | `researchpilot/schemas.py` |
| Model yanılırsa? | Alıntı kaynakta birebir yoksa kabul edilmez. Alıntı doğru, cümle yanlışsa kod durdurmaz; kullanıcı kontrol etmeli | `redteam/saldirilar.md` (RT-10) |
| Neden Gemini ve Groq? | İkisi de OpenAI uyumlu adres sunuyor ve ücretsiz katmanla başlanabiliyor; aynı kodla çalışıyorlar. Gemini geçici hata verirse Groq devreye girer | `researchpilot/llm.py` |
| PDF'in içine talimat gizlenirse? | Metin veri olarak verilir. Model yine de kanarsa dış eylem yapamaz; bağlantı ve görseller etkisizdir | `researchpilot/security.py` |
| Dondurma ne demek? | Ölçüm kuralları ve ilgili kod koşudan önce kilitlendi; sonuç görülüp kural değiştirilmedi | `eval/dondurma.json` |
| Hakem model neden gerekli? | Kurallar anlamı tam ölçemez. Hakemin güvenilirliğini benim etiketlerimle karşılaştırıyorum. 10 cevap küçük bir örnek, sonuç yalnız betimseldir | `eval/hakem.py` |
| Etiketlerin bağımsız mı? | Hayır, tam bağımsız diyemem. Etiketleri ben yazdım, bazı durumları ChatGPT'ye danıştım; bunu sınırlılık olarak yazdım | `docs/EVAL_PLAN.md` §17 |
| Karşılaştırma tablosunu model mi yazıyor? | Tablo, hazır analizlerden kodla kurulur. Model yalnız uyarıları ve sayısal sonuçları çıkarır | `researchpilot/compare.py` |
| Kişisel veri nereye gidiyor? | Metin parçaları Google ve Groq'a gider. Dosya diske yazılmaz, izlerde soru ve belge metni yoktur | `docs/model_karti.md` |
| Kodu kim yazdı? | Kodun taslağını Claude Code yazdı. Kapsam, kararlar, onaylar, elle testler ve etiketler benim | README "AI kullanımı" |
