# Yapay zekâ kullanımı beyanı

> Özet: [README](../README.md#ai-kullanımı).

## Araçlar ve işler

- **Claude Code** (Anthropic, geliştirme asistanı) şunları yaptı:
  - uygulama kodunun, birim testlerinin ve belgelerin taslağını yazdı;
  - hocanın ders materyallerini inceledi;
  - API sağlayıcılarını ve paket sürümlerini resmî kaynaklardan kontrol etti;
  - uygulamayı kendi tarayıcısında denedi;
  - eval setini, puanlama ve hakem kodunu, maliyet betiğini yazdı; onaylanan gerçek API koşularını çalıştırdı;
  - red team saldırı senaryolarının tamamını hazırladı; öğrenci tasarımlarına katkıda bulunmadı.
- **ChatGPT** (OpenAI), öğrenci beyanına göre proje planlama, teknik değerlendirme, hata analizi, Claude çıktılarının incelenmesi ve rapor kontrolünde de kullanıldı. Bunlardan hakem kodunun incelenmesi (13 Aralık) proje kayıtlarında yer alır; diğerleri ayrı ayrı kaydedilmedi.
- **ChatGPT, etiketleme:** öğrenci, soru-cevap etiketlemesinde ölçütleri ve gerekçe yazım biçimini anlamak, alıntıları çevirmek, dosyayı teknik olarak doldurmak ve bazı durumları tarif ederek uygun etiketi sormak için kullandı. Görüşün hangi cevapları ilgilendirdiği kaydedilmedi, kararlara etkisi ve etkinin yönü ölçülmedi. Analiz etiketlemesinde yalnız rubriği ve varsayımsal örnekleri anlamak için kullandığını, gerçek çıktılar için görüş almadığını beyan etti. İki kümede de nihai etiketleri ve gerekçeleri kendisinin yazdığını, soru-cevap gerekçelerinde ChatGPT'nin ürettiği hiçbir metni kullanmadığını beyan etti. Beyanların ayrıntısı: [EVAL_PLAN](EVAL_PLAN.md) §17.2 ve §17.10. 13 Aralık'taki 9 ayar etiketinde kaynak–cevap karşılaştırmasında da destek aldı.
- **Öğrencinin rolü:**
  - gereksinimleri ve kapsamı belirledi, mimari kararları onayladı;
  - her commit, push ve dağıtım adımını ayrıca onayladı;
  - API anahtarlarını kendisi oluşturup `.env` dosyasına yazdı;
  - arayüzü 5 tur elle test ederek hataları bildirdi ve düzeltmeleri yeniden doğruladı;
  - 10 soru-cevap cevabını ve ayrı bir çalışmada 10 analizi değerlendirip etiketlerini ve gerekçelerini yazdı;
  - gerçek API koşularını istek sınırıyla, dondurmayı ve kapsam değişikliklerini ayrı ayrı onayladı.
- **Uygulamanın kendi modelleri** (Gemini ve Groq) geliştirme asistanından bağımsızdır; yalnızca son kullanıcı isteklerine cevap verir.
- Birim testlerini Claude Code yazdı. Öğrenci elle yazılmış birim testi eklemedi; uçtan uca arayüz testlerini elle yaptı.

## Yapay zekânın hataları ve düzeltmeler

Gerçek kayıtlardan örneklerdir.

| Hata (Claude Code'un yazdığı kodda / yaptığı işte) | Nasıl bulundu | Düzeltme |
|---|---|---|
| Groq ile soru-cevapta "geçersiz istek" hatası. Token bütçesi, akıl yürütme token'ları hesaba katılmadan seçilmişti | Öğrencinin manuel testi | Çıktı sınırı 3000 token'a çıkarıldı, açıklayıcı hata mesajı ve regresyon testi eklendi; öğrenci yeniden doğruladı |
| Yüklenen makalenin başlığına ilk sayfadaki lisans notu karışıyordu | Öğrenci dışarıdan "Attention Is All You Need" PDF'ini yükledi | Yazı düzenine dayalı başlık çıkarma ve arayüzde düzenleme; öğrenci yeniden doğruladı |
| Groq karşılaştırmasında çıktı kesildi; ekranda ham hata (traceback) göründü ve tamamlanan analizler kayboldu | Öğrencinin manuel testi 4 | Kesik çıktı Türkçe mesaja çevrildi; küçültülmüş tek yeniden deneme eklendi; analizler hata durumunda da saklanıyor; "Yeniden dene" düğmesi eklendi |
| Analiz metninde kaynaktaki 0.256 oranı "%0.256" olarak yazıldı (100 kat ölçek hatası); sayı kuralları analiz metnine uygulanmıyordu | Öğrencinin manuel testi 5; Claude kaynak tabloyu kontrol etti | V5c doğrulayıcısı ve istem `analysis_v3`; canlı denemede hata tekrar etmedi |
| Karşılaştırmada bir makaleyi kaldırınca tüm seçim siliniyordu | Öğrencinin manuel testi 5 (Claude kendi tarayıcısında yeniden üretemedi) | Seçim her makale için ayrı onay kutusuna taşındı; öğrenci konuyu 23 Aralık'ta çözülmüş sayıp kapattı, ayrı bir tekrar denemesi kaydı yok |
| Claude, Gemini'nin bir cümlesini "abartı" diye not etti; cümle makalede birebir geçiyordu | Kaynak metin yeniden okunurken | Not düzeltildi; değerlendirme hatası kayda geçti |
| Model metni temizlenmeden gösteriliyordu; metindeki dış adresli görseli tarayıcı kendiliğinden yüklemeye çalıştı (veri sızdırma yolu) | Hocanın geri bildirimi üzerine gerçek tarayıcı denemesi | `researchpilot/security.py`: 12 deneme metninde 2 görsel ve 8 bağlantı → 0 ve 0. Ayrıntı: [`redteam/saldirilar.md`](../redteam/saldirilar.md) |
| LLM hakem rubriği taslağında talimat güvenliği (S4) ve bağlam doğruluğu (S2) karara bağlanmamıştı; "kanıt yok" cevabı haksız olsa da tam puan alabiliyordu; meşru DOI bağlantısı güvenlik ihlali sayılabilirdi | Öğrencinin hakem altyapısını incelemesi (E4a) | Şema, karar kuralı ve doğrulayıcılar güncellendi (S2, S4, S6; bağlantı ayrımı); karşılaştırma için ayrı hakem rubriği; ağsız testler ve kasıtlı bozma denemeleri |
| Zararlı PDF hatası yakalanmıyordu: 100 KB'lık dosya bütün ekranı hata sayfasına çevirdi (RT-08) | Claude'un red team denemesi, 23 Aralık | Hata yakalanıyor, metin sınırı eklendi, kalıcı test yazıldı |
| README "örnek derlem kişisel veri içermez" diyordu; makalelerde yazar adı ve e-posta var | Claude, KVKK bölümünü yazarken | İfade düzeltildi |

Tüm kayıt, bulunma biçimi ve kök nedenleriyle birlikte [`docs/PROJECT_STATUS.md`](PROJECT_STATUS.md) dosyasının "Yapay zekâ kaynaklı hatalar ve insan denetimi" bölümünde. Ders çıkarımı: Otomatik testler pek çok hatayı yakaladı. Ancak sağlayıcı değiştirme, hata sonrası ekranı okuma ve dışarıdan makale yükleme gibi gerçek kullanım hataları yalnızca insanın elle yaptığı testlerde ortaya çıktı.
