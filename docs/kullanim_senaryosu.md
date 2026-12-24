# Kullanım senaryosu özeti — Kaynaklı literatür taraması yardımcısı

> Şablon: ders reposu, 9. hafta. Son güncelleme: 24 Aralık 2026.

## 1. Problem
- **Kim:** literatür taraması yapan lisans ve lisansüstü öğrenciler, araştırmacılar.
- **İş:** aynı konudaki makalelerin yöntem, veri seti, metrik ve sonuçlarını bulup yan yana koymak.
- **En büyük acı:** hata ve tutarsızlık. Farklı veri setiyle ölçülmüş iki sayıyı kıyaslamak ya da kaynağı olmayan bir özete güvenmek kolaydır.
- **Süre ve sıklık ölçülmedi.** Kullanıcı görüşmesi yapılmadı; bu yüzden "şu kadar zaman kazandırır" denmiyor.

## 2. Çözüm
Kullanıcı makale seçer ve sorar → sistem alıntı ve sayfa göstererek taslak cevap üretir → **kullanıcı alıntıyı kontrol eder ve kullanıp kullanmamaya karar verir.**

| Modelin yaptığı | Kuralla yapılan (model yok) |
|---|---|
| Cevap, 11 alan özeti, karşılaştırılabilirlik uyarıları | PDF kontrolü, parçalama, sayfa numarası, alıntı ve sayı doğrulama, karşılaştırma tablosunun kurulması |

Çıktılar tiplidir: `QAAnswer`, `PaperAnalysis`, `Comparison` (`researchpilot/schemas.py`).

### Örnek akış

Bir öğrenci Türkçe metinlerde duygu analizi konusunda literatür taraması yapıyor:

1. **Makaleler** sekmesinde lisansı doğrulanmış 6 makalelik örnek derlemi görür. İsterse kendi PDF'ini de yükler. Yüklemeden önce metnin harici yapay zekâ sağlayıcılarına gönderileceğini onaylaması gerekir.
2. **Soru-Cevap** sekmesinde bir makale seçip Türkçe sorar: *"Bu çalışmada hangi veri seti kullanılmış ve kaç örnek içeriyor?"* Cevabı, `[K4]` gibi kaynak işaretleriyle ve makaleden birebir alıntılarla alır. Makalede olmayan bir şey sorarsa (ör. projenin bütçesi) sistem "kanıt bulunamadı" der.
3. **Analiz** sekmesinde makalenin 11 alanını çıkarır: amaç, araştırma soruları, yöntem, veri setleri, deney düzeni, metrikler, sonuçlar, bulgular, katkılar, sınırlılıklar ve sonuç. Her alan sayfa numaralı alıntıyla gelir. Bulunamayan alan "incelenen bölümlerde bulunamadı" olarak gösterilir.
4. **Karşılaştır** sekmesinde 2–4 makale seçer ve yan yana bir tablo alır. Tabloyla birlikte iki çıktı daha gelir:
   - **karşılaştırılabilirlik uyarıları**, örneğin *"M1 makro F1, M2 doğruluk (accuracy) raporluyor"*;
   - kaynakta birebir doğrulanmış **sayısal sonuçlar**.
   Sistem "şu makale daha iyi" gibi bir hüküm vermez.

## 3. Veri
- **Kaynak:** açık lisanslı 6 makale (3 Türkçe, 3 İngilizce) ve kullanıcının yüklediği PDF'ler. Derlem sabittir.
- **Konum:** yüklenen dosya oturum belleğindedir. Metin parçaları Google ve Groq'a gider.
- **Kişisel veri:** yazar adı ve e-posta bulunabilir; 7. bölüme bakın.

## 4. Model ve mimari
- Birincil Gemini 3.5 Flash-Lite, yedek Groq GPT-OSS 120B. İkisi de ortam değişkeniyle değişir.
- RAG: Qdrant vektör araması ve BM25 birlikte. Ajan, araç veya dış eylem yoktur.
- Önbellek: analizler oturumda, örnek derlemin gömmeleri diskte saklanır.

## 5. Maliyet ve getiri
Ölçülen token × 23 Aralık 2026 resmî fiyatı (`scripts/maliyet_hesapla.py`), birincil model Gemini. Aynı varsayımla Groq: 1.000 kullanıcı/ay 50,50 $.

| Kalem | Kullanıcı başına ay | 1.000 kullanıcı/ay |
|---|---:|---:|
| 20 soru, 3 analiz, 1 karşılaştırma, 2 yükleme (varsayım) | 0,0674 $ | 67,42 $ |
| Ücretsiz katmanda istek ücreti (kota yettiği sürece) | 0 $ | kota yetmez |
| Önerilen operasyonel bütçe sınırı (toplam) | — | ayda 5 $ |

- **Fatura değildir.** Tutarlar teorik liste fiyatıdır. Gemini projesi 24 Aralık 2026'da faturalandırmaya bağlandı; ölçümler bundan önceye aittir, sonraki istekler ücretlendirilebilir. Kesin tutar yalnız sağlayıcının faturasındadır.
- **5 $ neyi karşılar:** bu varsayımlarla ayda yaklaşık 74 kullanıcı (5 ÷ 0,0674). 1.000 kullanıcı için bütçe yeniden onaylanmalıdır.
- **Varsayımsal geri ödeme:** 500 $ başlangıç maliyeti (100 saat × 5 $) ve 1.000 kullanıcıyla, kişi başına ayda 5 dakika tasarrufta yaklaşık 1,43 ay, 1 dakikada 31,4 ay. 100 kullanıcı ve 5 dakikada 14,3 ay. Hiçbiri ölçüm değildir; bakım ve hatalı cevap maliyetleri dahil edilmedi. Hesap: [`maliyet.md`](maliyet.md).
- **Getiri ölçülmedi.** Saatlik emek 5 $ varsayılırsa, kullanıcı başına ayda 49 saniye kazanç model maliyetini karşılar. Alıntı kontrolü, bakım ve barındırma bu hesapta yoktur.
- **Duyarlılık:** soru sayısı iki katına çıkarsa 1.000 kullanıcı maliyeti 102,50 $ olur. Hata iki katına çıkarsa asıl bedel token değil, kullanıcının ek kontrol süresidir; ölçülmedi.
- Ücretsiz katman 1.000 kullanıcıya yetmez: bu kullanım günde yaklaşık 867 kullanıcı işlemi, Gemini'de yaklaşık 1.050 LLM isteğidir (embedding hariç); Gemini sınırı 500'dür.

## 6. Değerlendirme
- **Set:** 39 vaka, 13'ü zorlayıcı; beklenen cevaplar makale sayfalarından doğrulandı.
- **Ölçütler:** kanıt durumu, beklenen bilgi, doğru sayfa, güvenlik davranışı. 10 soru-cevap cevabında insan ve hakem kararı karşılaştırıldı: 8/10 uyum, κ 0,29. Ayrı bir çalışmada 10 analiz özetinde uyum 3/10'dur; iki sonuç birleştirilmez ve hakem ana ölçü değildir ([EVAL_PLAN §17.8, §17.11](EVAL_PLAN.md)).
- **Sonuç (23–24 Aralık 2026):** 34 bağımsız vakada Gemini 24 geçti (%70,6; 6 kısmi, 4 yanlış), Groq 20 geçti (%58,8; 5 kısmi, 9 yanlış). Analizde Gemini 3/6, Groq 0/6; bu, Gemini'nin birincil model kalmasını destekler.
- **Kabul eşiği:** koşudan önce sayısal bir geçme eşiği belirlenmedi. Sonradan eşik koymak yanıltıcı olacağı için sonuçlar eşiksiz raporlanır.
- **Canlıda izleme:** süre, token, hata türü ve yedek sağlayıcı kullanımı.

## 7. Risk, yönetişim ve hukuk
- **AB Yapay Zekâ Yasası:** ön değerlendirme sınırlı risk (şeffaflık). Kişi değerlendirmediği için eğitimdeki yüksek risk alanına girmez.
- **KVKK:** yurt dışına aktarım vardır. Yüklemeden önce bilgilendirme ve onay alınır; hukuki yeterliliği onaylatılmadı.
- **İnsan onayı:** yükleme öncesi onay kutusu ve sonucu kullanmadan önce alıntı kontrolü.
- **Saldırılar:** 13 saldırı denendi; 4 açık belgelidir, üçünde kullanıcı uyarılır ama cevap engellenmez.

Tarihler, gerekçe ve sağlayıcı koşulları: [`model_karti.md`](model_karti.md). Saldırılar: [`redteam/saldirilar.md`](../redteam/saldirilar.md).

## 8. Sahiplik ve yol haritası
- **Sahip:** Sude Çakır. Önerilen operasyonel bütçe sınırı ayda 5 $; ayrı bir bakım bütçesi yoktur, ders sonrası bakım taahhüt edilmez.
- **Pilot önerisi (yapılmadı):** 1. hafta gönüllü öğrencilerle elle tarama süresini ölçmek; 2. hafta aynı işi araçla yapmak; 3. hafta iki sonucu karşılaştırmak.
- **Başarı ölçütü (öneri):** kontrol süresi dahil toplam süre azalır ve hata artmaz.
- **Durdurma ölçütü:** kişisel veri sızıntısı, uydurma kaynağın kullanıcıya ulaşması ya da aylık harcamanın 5 $ sınırını aşması. Sınır aşılırsa kullanım durdurulur ve maliyet gözden geçirilir.
- **Nasıl uygulanır:** proje sahibi harcamayı sağlayıcı panelinden elle izler ve kullanımı elle durdurur. Uygulamada harcamaya bağlı otomatik durdurma **yoktur**; yalnız istek sınırları vardır (oturum başına 40, günde toplam 300).

## 9. Prototip
Canlı: [researchpilot-kostu.streamlit.app](https://researchpilot-kostu.streamlit.app). Beş demo girdisi 24 Aralık'ta canlıda birer kez denendi: üçü karşılandı, analiz (G3) ve karşılaştırma (G4) kısmen ([sınırlılıklar](sinirliliklar.md)).
