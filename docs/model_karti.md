# Model kartı — ResearchPilot

> Hukuki tavsiye değildir ve uyumluluk beyanı içermez. Dış kaynaklar 23 Aralık 2026'da okundu.

| Alan | Değer |
|---|---|
| **Sistem / sürüm** | ResearchPilot, dönem projesi sürümü (Aralık 2026) |
| **Sahip** | Sude Çakır (ürün ve teknik; tek kişilik proje) |
| **Amaç** | Türkçe ve İngilizce akademik makalelerde kaynak göstererek soru-cevap, 11 alanlı analiz ve 2–4 makale karşılaştırması |
| **Tasarlanmadığı işler** | Makaleye veya öğrenciye not verme, hakemlik ve kabul kararı, "hangi makale daha iyi" hükmü, tıbbi, hukuki ya da mali karar, makaleyi okumanın yerine geçme |
| **Kullanıcılar** | 18 yaş ve üstü öğrenci ve araştırmacılar. Giriş yoktur, herkes aynı yetkidedir. Yaş sınırı [Gemini API koşullarından](https://ai.google.dev/gemini-api/terms) gelir; uygulama bunu denetlemez |
| **Üretim modelleri** | Birincil: `gemini-3.5-flash-lite` (Google, kapalı model). Yedek: `openai/gpt-oss-120b` (Groq üzerinde, açık ağırlıklı). [Google model sayfası](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite), [Groq model sayfası](https://console.groq.com/docs/model/openai/gpt-oss-120b) |
| **Gömme modeli** | `gemini-embedding-001`, 768 boyut (Google) |
| **Modelin eğitimi** | Yok. Hazır modeller kullanılır, ince ayar yapılmaz |
| **İstem sürümleri** | `qa_v2`, `analysis_v3`, `compare_v2` (`researchpilot/prompts/`) |
| **Veri** | 6 makalelik örnek derlem: 3 Türkçe, 3 İngilizce, CC BY / CC BY-SA (`data/corpus/manifest.json`). Kullanıcı PDF'leri yalnız oturum belleğinde kalır |

## Değerlendirme

| Konu | Durum (23 Aralık 2026) |
|---|---|
| Eval seti | 39 vaka: 13 soru-cevap, 10 zorlayıcı, 6 analiz, 6 karşılaştırma, 4 getirme. Beklenen cevaplar makalelerden doğrulandı ve koşudan önce donduruldu |
| Gemini koşusu | 39/39 vaka çalıştırıldı |
| Groq koşusu | 27/39 vaka çalıştırıldı; analiz ve karşılaştırma vakaları bekliyor |
| Geçme oranları | Gemini, 34 bağımsız vaka: **24/34 (%70,6); 6 kısmi, 4 yanlış**. 5 ayar vakasıyla 29/39 (%74,4); 6 kısmi, 4 yanlış. Groq: henüz açıklanmadı. Geçemeyen vakalar ve nedenleri: README, "Değerlendirme durumu" |
| İnsan değerlendirmesi | 10 soru-cevap cevabı (5 Gemini, 5 Groq). Etiketleri ve gerekçeleri öğrenci yazdı; ölçütleri anlamak, bazı durumları danışmak ve çeviri için ChatGPT kullandı |
| Hakem model | `gemini-3.8-flash`. İnsan etiketiyle uyumu **henüz ölçülmedi** |
| Red team | 13 saldırı: 7'si ilk denemede en az bir yolda kırıldı. 3'ü düzeltildi; 3'ünde yalnız kullanıcı uyarılıyor, engel yok; 1'i belgelenmiş sınırlılık ([`redteam/saldirilar.md`](../redteam/saldirilar.md)) |

"Çalıştırıldı", "doğru cevaplandı" demek değildir.

## Bilinen sınırlar

- **Alıntı doğru, cümle yanlış olabilir.** Kod alıntının kaynakta geçtiğini denetler; soru-cevapta cümlenin alıntıdan çıkıp çıkmadığını denetlemez. Alıntıda geçmeyen sayılar için yalnız uyarı gösterir (RT-10).
- **Analiz ayrıntı atlıyor.** Gemini'de 6 analiz vakasının 3'ü geçti; model adları, örnek sayısı ve deney düzeni eksik kalabiliyor.
- Makale kendi içinde çelişiyorsa bunu söylemeyebilir (ZR07).
- Kaynaktan daha kesin yazabilir. Pilotta "demonstrate" ifadesini "kanıtlanmıştır" diye aktardı.
- "Alıntılar kaynakta bulundu" etiketi cevabın doğru olduğunu göstermez: alıntının kaynakta geçtiğini kod denetler, cevabın bütünüyle desteklendiği ise modelin kendi beyanıdır.
- "Bulunamadı", yalnız incelenen bölümlerde bulunamadığı anlamına gelir. Model yine de "makalede yok" gibi kesin yazabilir; bu cümle denetlenmez.
- **Birden çok bilgi isteyen soruda makalede olan bir bilgi kaçabilir** (MH-01, açık). Canlı testte birleşik soru 3952 tweet bilgisini bulamadı, aynı bilgi ayrı sorulunca bulundu. Ekran eksik kısmı ayrı sormayı önerir; hata giderilmedi ([EVAL_PLAN §18](EVAL_PLAN.md)).
- Türkçe soru İngilizce makalede yalnız anahtar kelimeyle aranırsa sonuç zayıflar; anlamsal arama kapanınca arayüz uyarır.
- Taranmış PDF okunmaz. Aynı soruya verilen cevap değişebilir.
- Hakem uyumu analiz ve gerçek karşılaştırma cevaplarında ölçülmeyecek.

## Risk sınıfı ve hukuki çerçeve

### AB Yapay Zekâ Yasası

**Ön değerlendirme: şeffaflık yükümlülüğü olan (sınırlı riskli) sistem.**

| Sınıf | ResearchPilot için gerekçe |
|---|---|
| Yasaklı uygulama | Hayır. Makale metni işler. Kişilerin duygusunu tanımaz; örnek makalelerin konusunun duygu analizi olması bunu değiştirmez |
| Yüksek risk (Ek III, eğitim) | Hayır. [Komisyon](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai) eğitimde, eğitime erişimi ve meslek yolunu belirleyebilen sistemleri (ör. sınav puanlama) sayar. Uygulama kişiyi değerlendirmez |
| Şeffaflık (Madde 50) | Evet. Kullanıcı bir yapay zekâ sistemiyle etkileşir ve üretilmiş metin görür |

**Omnibus sonrası tarihler** ([Komisyon sayfası](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai), [uygulama takvimi](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act)):

| Tarih | Ne uygulanır |
|---|---|
| 2 Şubat 2025 | Yasaklar ve yapay zekâ okuryazarlığı |
| 27 Temmuz 2026 | Omnibus değişikliği yürürlüğe girdi |
| 2 Ağustos 2026 | Madde 50 şeffaflık kuralları |
| 2 Aralık 2026 | 2 Ağustos 2026'dan önce piyasada olan üretken sistemler için Madde 50(2) geçiş süresinin sonu |
| 2 Aralık 2027 | Ek III yüksek risk kuralları (2 Ağustos 2026'dan ertelendi) |
| 2 Ağustos 2028 | Ek I ürünlerine gömülü yüksek riskli sistemler |

- **Yapılan:** arayüzde "Bu bir yapay zekâ asistanıdır" ibaresi, etkin model adı ve taslak uyarısı var.
- **Yapılmayan:** çıktıya makinece okunabilir işaret eklenmiyor. Madde 50(2)'nin bu projeye uygulanıp uygulanmadığı incelenmedi.
- **Coğrafi kısıt:** Google, [Avrupa Ekonomik Alanı, İsviçre ve Birleşik Krallık'taki kullanıcılara](https://ai.google.dev/gemini-api/terms) sunulan uygulamalarda ücretli hizmet ister. Proje Türkiye'deki ders kullanımı içindir; bu koşulun karşılandığı iddia edilmiyor. Adres herkese açıktır, ülke engeli yoktur; bu açık bir risktir.

### KVKK

| Konu | Durum |
|---|---|
| Kişisel veri | Makalelerde yazar adı, kurum ve e-posta bulunabilir. Örnek derlem yayımlanmış, açık lisanslı makalelerdir. Kullanıcı PDF'inde başka kişisel veri de olabilir |
| Amaç | Kullanıcının istediği makale analizi. Başka amaçla kullanılmaz |
| Hukuki dayanak | Belirlenip hukukçuya onaylatılmadı. Yükleme kutusu bilgilendirme ve onay alır; bunun geçerli bir açık rıza olduğunu iddia etmiyoruz |
| Veri azaltma | Sorularda bütün belge değil, en fazla 12 parça gider. Gömme için ise PDF'in tüm metni parça parça gider |
| Saklama | PDF diske yazılmaz, oturumla silinir. İz kaydında soru, cevap, belge metni ve dosya adı yoktur |
| Özel nitelikli veri | Yüklenmemesi istenir; otomatik denetim yoktur |

**Yurt dışına aktarım.** Metin parçaları ve sorular Google ve Groq'a, uygulamanın kendisi ABD'deki Streamlit sunucularına gider. [KVKK 9. madde](https://www.kvkk.gov.tr/Icerik/2053/Yurtdisina-Aktarim) aşamalıdır: yeterlilik kararı; yoksa uygun güvence (ör. Kurul'un standart sözleşmesi ve bildirim); o da yoksa yalnız arızi hâllerde, muhtemel riskler anlatılarak alınan açık rıza gibi istisnalar. Bu projede standart sözleşme yapılmadı. Sürekli ve kurumsal kullanımdan önce bu konu çözülmelidir. Kurum'un [üretken yapay zekâ rehberi](https://www.kvkk.gov.tr/Icerik/8547/uretken-yapay-zeka-ve-kisisel-verilerin-korunmasi-rehberi-15-soruda) (Kasım 2025) ayrıca incelenmelidir.

**Sağlayıcıların veri koşulları**

| Sağlayıcı | Veri kullanımı |
|---|---|
| Google Gemini | **Ücretsiz katman:** gönderilen içerik ve cevaplar ürün ve model geliştirmede kullanılabilir, insanlar inceleyebilir. Google hassas, gizli veya kişisel bilgi gönderilmemesini ister ([koşullar](https://ai.google.dev/gemini-api/terms), 23 Mart 2026). **Ücretli katman** (faturalandırması etkin proje): içerik ürün geliştirmede kullanılmaz; ihlal denetimi, güvenlik ve yasal yükümlülükler için sınırlı süre kaydedilir, süre belirtilmemiş. Canlı uygulamadaki anahtarın katmanı doğrulanmadı |
| Groq | Çıkarım verisi varsayılan olarak saklanmaz; hata ve kötüye kullanım incelemesinde 30 güne kadar, ABD'de tutulabilir ([veri sayfası](https://console.groq.com/docs/your-data)). Müşteri izni olmadan eğitimde kullanılamaz ([hizmet sözleşmesi](https://console.groq.com/docs/legal/services-agreement), 22 Haziran 2026) |

## İnsan gözetimi

1. **Yüklemeden önce:** kullanıcı onay kutusunu işaretlemeden dosya işlenmez.
2. **Sonuçtan sonra:** uygulama yalnız taslak üretir. Bilgiyi ödevine ya da makalesine alma kararını, alıntıyı ve sayfayı kontrol eden kullanıcı verir. Uygulama kendiliğinden hiçbir işlem yapmaz.

## Güvenlik, izleme, maliyet

- **Güvenlik:** kaynak metin veri bloğunda verilir; Pydantic doğrulayıcıları (V1–V8) uydurma kaynak ve alıntıyı reddeder; model metnindeki bağlantı ve görseller etkisizleştirilir; dosya, metin ve istek sınırları vardır. Araç veya dış eylem yoktur. Canary kullanılmaz.
- **İzleme:** işlem zamanı, sağlayıcı, model, istem sürümü, token, süre, durum ve hata türü. Kullanıcı yalnız kendi oturumunu görür. Kayıt geçici diskte tutulur ve yeniden başlatmada silinir. Otomatik uyarı yoktur.
- **Maliyet:** Gemini'de soru başına 0,00175 $, analiz başına 0,00857 $, karşılaştırma başına 0,00294 $ (ölçülen token × resmî fiyat). Bu tutarlar teoriktir, fatura değildir: ölçümler 23 Aralık'ta, Gemini projesi faturalandırmaya bağlanmadan (24 Aralık 2026) önce yapıldı. Sonraki istekler ücretlendirilebilir. Önerilen bütçe sınırı ayda 5 $'dır, elle izlenir. Barındırma ücretsizdir. Tavan: oturum başına 40, günde toplam 300 istek. Ayrıntı: README "Değerlendirme ve maliyet".

## Olay yönetimi

1. Yanlış veya zararlı çıktı ders kanalından proje sahibine bildirilir.
2. Uygulama Streamlit Cloud panelinden kapatılır; anahtar şüphesinde sağlayıcı panelinden iptal edilir.
3. Olay red team belgesine ve ek vaka setine yazılır, düzeltilir, testle kapatılır.
4. Model kaldırılırsa `LLM_MODEL` ortam değişkeni değiştirilir ve eval yeniden koşulur.

## Değişiklik günlüğü

| Tarih | Değişiklik | Eval |
|---|---|---|
| 11 Aralık 2026 | İlk canlı sürüm (`qa_v1`, `analysis_v3`, `compare_v2`) | Yalnız elle testler |
| 12 Aralık 2026 | 5 vakalık Gemini pilotu; kurallar 1.1 | Pilot |
| 23 Aralık 2026 | `qa_v2`, gösterim temizliği, iz kaydı, yeni arayüz, dondurma | Gemini 39 vaka, Groq 27 vaka çalıştırıldı; Gemini 24/34 bağımsız vaka, Groq açıklanmadı |
