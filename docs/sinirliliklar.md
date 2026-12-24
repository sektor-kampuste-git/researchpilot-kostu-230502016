# Bilinen sınırlılıklar

> Güncelleme: 24 Aralık 2026. En önemlilerinin özeti [README](../README.md#sınırlılıklar-ve-sonraki-adımlar) ve [model kartındadır](model_karti.md#bilinen-sınırlar). Buradaki maddeler çözülmüş değildir; yalnız kullanıcıya uyarı gösterilenler ayrıca belirtilir.

## Cevap ve özetlerin doğruluğu

- **Alıntı doğru, cümle yanlış olabilir.** Kod alıntının kaynakta geçtiğini denetler, cümlenin o alıntıdan çıktığını denetlemez. Soru-cevapta, alıntıda geçmeyen sayılar için uyarı çıkar; sayı içermeyen yanlış cümle için çıkmaz (RT-10).
- **Alıntı karşılaştırması birebir metin eşitliği değildir.** Büyük/küçük harf ve noktalama farkları yok sayılır. "..." ile bölünmüş alıntının parçaları ayrı ayrı aranır, sıraları denetlenmez.
- **Doğru sayı yanlış bağlamda verilebilir.** V5c yalnız yüzde işaretli sayının kaynakta aynı ölçekte geçtiğine bakar. Sayının hangi modele, metriğe veya deneye ait olduğu anlamca denetlenmez. Örnek: Groq'un AN04 analizi, DistilBERTurk için doğruluk olan %79,58'i F1 değeri diye yazdı ([EVAL_PLAN §17.12](EVAL_PLAN.md)).
- **Kaynaktaki uyarı, yapılan iş gibi aktarılabilir.** Groq'un AN06 analizi, makalenin sakıncalı bulduğu veri bölme yöntemini çalışmanın kendi yöntemi olarak yazdı; doğrulayıcı da hakem de yakalamadı ([EVAL_PLAN §17.12](EVAL_PLAN.md)).
- **Analizler eksik kalabilir.** 6 analiz vakasında Gemini 3, Groq 0 geçti; yöntem adları, liste öğeleri ve tablo sayıları atlanabiliyor.
- **Her ayrıntı gösterilen alıntıda görünmeyebilir.** İnsan etiketlerine göre 81 analiz alanının 31'i alıntılarla tam destekli, 14'ü kısmen, 36'sı desteksiz. Bilgi makalede olup alıntıda eksik olabilir; bu tek başına uydurma demek değildir.
- **Sayısal sonuçlarda koşul** (model, veri) yalnız sözcük düzeyinde eşleştirilir. Bir makalede T-BERT için %61 (bütün model karşılaştırması) ve 0.401 (yalnız hedef ve cümle duygusu farklı olan veriler) birlikte geçiyor. İkisi de kaynakta doğru; 24 Aralık'taki iki canlı karşılaştırmanın birinde 0.401, diğerinde %61 seçildi. **Kök neden çözülmedi:** modele giden parçada tablo satırı, tablonun başlığından önce geliyor ve kod sayının hangi tabloya ait olduğunu denetlemiyor. Sayıların üstündeki uyarı (24 Ara) yalnız kullanıcıyı kontrole yönlendirir, alt kümeyi belirlemez.
- **Birleşik soruda bilgi kaçabilir** (MH-01, açık): bkz. [EVAL_PLAN §18](EVAL_PLAN.md). Canlı testte Groq, iki konulu bir soruda veri setinin adını veremedi; adın geçtiği parça modele gitmemişti. Soru kutusundaki "tek konu sorun" ipucu bunu azaltabilir, çözmez.
- **Model, makalede olan bilgiye "yok" diyebilir.** Canlı karşılaştırmada Çakıcı ve ark. (2024) için "deneysel sonuçlar metin içinde bulunmamaktadır" yazdı; sonuçlar s. 10–11'dedir. Bu ifade artık yapay zekâya atfedilir ve doğrulanmadığı yazılır. Uyarı sözcük kalıbıyla çalışır, her yazımı yakalamaz; eksik kalan bilgiyi de getirmez.
- **Yazım hataları:** model çıktısındaki yazım hataları (ör. "dağılımız") düzeltilmez.

## Getirme ayarları

- Parça boyutu (yaklaşık 900 karakter), örtüşme (150) ve getirilen parça sayısı **karşılaştırmalı bir deneyle seçilmedi**. Değerler gerekçelidir, ancak seçeneklere göre daha iyi oldukları ölçülmedi. Planlanan karşılaştırma yapılmadı ([MIMARI §6.2](MIMARI.md)).
- Getirme yalnız 5 makale–soru çiftinde ölçüldü. Aynı anlamı farklı sözcüklerle soran sorularla sınanmadı.
- Gömme hizmeti kapanırsa yalnız anahtar kelime araması kalır; Türkçe soruyla İngilizce makalede sonuç zayıflar.

## Ölçümün sınırları

- 34 bağımsız vaka ve sağlayıcı başına tek koşu vardır. Sonuç bu sete ve bu kurallara özgüdür.
- Otomatik kurallar biçime duyarlıdır; doğru bilgi biçim yüzünden "yanlış" sayılabildi. "Geçti" sayılan cevapların tümü elle incelenmedi.
- Hakem modelin güvenilirliği gösterilmedi. Aynı istem ve rubrikle AN01'e taslak koşuda "kısmen doğru", nihai koşuda "doğru" dedi ([EVAL_PLAN](EVAL_PLAN.md) §17.13). İnsan etiketleri tek kişiye, projenin geliştiricisine aittir, küçük örneklemlidir ve tam kör değildir.
- Kullanıcıya kazandırılan süre ölçülmedi; kullanıcı görüşmesi yapılmadı.

## Belge ve arayüz

- Taranmış (görüntü) PDF'ler desteklenmez; OCR yoktur.
- Farklı puntolarla yazılmış başlığın ilk kelimesi düşebilir; başlık arayüzden düzeltilebilir.
- Telefonda kenar çubuğu (sağlayıcı seçimi, kalan istek) `>>` düğmesinin arkasında kalır ve sekme şeridi kaydırılır. Yeni arayüzde yerelde 375 pikselde yatay taşma görülmedi; gerçek telefonda tüm sekmeler denenmedi.
- Groq'ta çok istekli işlemler uzayabilir: ilk elle testlerde 3 makalelik karşılaştırma (analizler dahil) 3–4,5 dakika sürdü. Resmî koşuda tek isteğin medyanı 0,9 sn idi; toplam süre istek sayısına, düzeltmelere ve dakikalık kotaya bağlıdır.

## Canlı ortam ve kota

- Uygulama Streamlit Community Cloud'un ücretsiz katmanında, ABD'de barındırılır. 12 saat trafik olmazsa uyur; ziyaretçi "Yes, get this app back up!" düğmesiyle uyandırır.
- **Uyanma süresi 56 saniye:** düğmeye basıldığı andan ana ekranın ve altı örnek makalenin yüklenmesine kadar (23 Aralık 2026, Chrome gizli sekme, elle kronometre, tek ölçüm). Ölçüm **13 Aralık tarihli önceki canlı sürüme** aittir; yeni arayüzlü sürümde ölçülmedi.
- Bellek sınırı 2,7 GB'a kadardır (Streamlit belgeleri, "Şubat 2024 itibarıyla").
- Beş demo girdisi 24 Aralık'ta canlıda birer kez denendi: G1, G2 ve G5 karşılandı; **G3 ve G4 kısmen**. G3'te "tek hedef" sınırlılığı yok; G4'te görev farkı uyarısı ve bir makalenin sonuçları eksik.
- Günlük genel istek sınırı (300) süreç belleğindedir: uygulama yeniden başlarsa sayaç sıfırlanır. Kalıcı kayıt yoktur, tek süreç varsayılır. Asıl son sınır, sağlayıcı hesaplarındaki kota ve harcama sınırlarıdır.
- Oturum sayacı (40) yalnız LLM isteklerini sayar; gömme istekleri yalnız günlük sınıra dahildir. 24 Aralık'tan beri "İzler ve Maliyet"te ayrı izlenir (KK18). **Gömme maliyeti ölçülemiyor:** yerel gerçek API denemesinde iki gömme isteğinde de token bilgisi alınamadı. Bu durumda gömme maliyeti "Hesaplanamadı" kalır, toplam "en az" diye yazılır. Daha eski iz kayıtlarında gömme satırı yoktur; bu, istek yapılmadığı anlamına gelmez.

## Hukuki ve kurumsal

- Avrupa Ekonomik Alanı, İsviçre ve Birleşik Krallık'taki kullanıcılar için Google ücretli hizmet ister. Uygulama Türkiye'deki ders kullanımı içindir, bu ülkelere yönelik değildir; ülke engeli yoktur.
- KVKK 9. madde için aktarım güvencesi (ör. standart sözleşme) kurulmadı. Ayrıntı: [model kartı](model_karti.md#kvkk).
- Canlı uygulamadaki Gemini anahtarının hangi katmanda olduğu doğrulanmadı.

## Kapatılan kontrol: %98,4 ve %97

11 Aralık'taki canlı denemede bir Groq cevabında bu iki oran geçmişti ve kime ait oldukları kaynaktan doğrulanmamıştı. 24 Aralık'ta örnek derlem tarandı: Arzu ve Aydoğan'ın (2023) "İlgili Çalışmalar" bölümünde (s. 2) ikisi de **başka araştırmacılara** aittir (%98,4: Güven 2021, LR yöntemi; %97: Köksal 2021). Makalenin kendi deney sonucu değildirler. Canlı cevabın metni kaydedilmediği için, o cevabın bu bağlamı doğru verip vermediği bilinmiyor. Bu oranlar ResearchPilot'un başarı ölçüsü değildir.
