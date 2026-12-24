# Maliyet ayrıntıları

> Özet: [README](../README.md#maliyet).


Ölçülen ortalama token × resmî fiyat. Komut: `python scripts/maliyet_hesapla.py`. Fiyat kaynakları: [Gemini](https://ai.google.dev/gemini-api/docs/pricing), [Groq](https://console.groq.com/docs/model/openai/gpt-oss-120b).

Fiyat kontrol tarihi: 2026-12-23 (24 Aralık'ta resmî sayfalardan yeniden okundu, değişmedi). Tutarlar ölçülen token'ın ücretli liste fiyatıyla çarpımıdır; **fatura değildir**.

## Ücretsiz katman ve faturalandırma

- **Ücretsiz katman:** istek başına ücret 0 $'dır. Google Gemini projesi 24 Aralık 2026'da faturalandırmaya bağlandı (öğrencinin konsol kaydı, Türkiye saati). Bu tablodaki Gemini ölçümleri ondan önce, 23 Aralık'ta yapıldı; tutarlar bu yüzden teorik maliyettir.
- **Ücretli dönem:** bağlantıdan sonraki Gemini istekleri ücretlendirilebilir. Uygulamadaki ve tablodaki tutar yalnız tahmindir; vergi, kur ve gömme farkı olabilir. Kesin tutar yalnız sağlayıcının faturasında yazar.
- **Bilinmeyen:** canlı uygulamadaki anahtarın hangi katmanda olduğu doğrulanmadı. Uygulama da bunu bilmez.
- **Bütçe:** önerilen işletme sınırı ayda 5 $'dır; elle izlenir, otomatik durdurma yoktur ([`docs/kullanim_senaryosu.md`](kullanim_senaryosu.md) §8).
- Barındırma (Streamlit Community Cloud) ayrı bir hizmettir ve ücretsizdir.

## İşlem başına ve 1.000 kullanıcı için tahmin

| İşlem | Model | Ölçüm (n) | Ort. girdi / çıktı token | İstek başına | Kullanıcı başına ay | 1000 kullanıcı/ay |
|---|---|---:|---:|---:|---:|---:|
| Soru-cevap | `gemini-3.5-flash-lite` | 22 | 3514 / 280 | 0,00175 $ | 0,0351 $ | 35,08 $ |
| Tek makale analizi (11 alan) | `gemini-3.5-flash-lite` | 6 | 10758 / 2138 | 0,00857 $ | 0,0257 $ | 25,72 $ |
| Karşılaştırma (analizler hazırken) | `gemini-3.5-flash-lite` | 6 | 3456 / 760 | 0,00294 $ | 0,0029 $ | 2,94 $ |
| Soru-cevap | `openai/gpt-oss-120b` | 22 | 3727 / 252 | 0,00141 $ | 0,0282 $ | 28,18 $ |
| Tek makale analizi (11 alan) | `openai/gpt-oss-120b` | 6 | 11784 / 2408 | 0,00560 $ | 0,0168 $ | 16,80 $ |
| Karşılaştırma (analizler hazırken) | `openai/gpt-oss-120b` | 6 | 3255 / 1094 | 0,00185 $ | 0,0019 $ | 1,85 $ |
| Yüklenen makalenin gömülmesi (tahmin) | `gemini-embedding-001` | — | ~12267 / 0 | 0,00184 $ | 0,0037 $ | 3,68 $ |
| **Toplam** | `gemini-3.5-flash-lite` + gömme | | | | **0,0674 $** | **67,42 $** |
| **Toplam** | `openai/gpt-oss-120b` + gömme | | | | **0,0505 $** | **50,50 $** |

**Varsayımlar (ölçüm değil):** kullanıcı başına ayda 20 soru, 3 analiz, 1 karşılaştırma, 2 yükleme. Gömme token'ı 3 karakter = 1 token kabulüyle hesaplandı; soru metninin gömülmesi ihmal edildi.

- Başa baş (`gemini-3.5-flash-lite`): saatlik emek 5 $ varsayılırsa, aracın kullanıcı başına ayda 49 saniye kazandırması model maliyetini karşılar. Kazandırılan süre ölçülmedi; bu bir getiri iddiası değildir.
- Başa baş (`openai/gpt-oss-120b`): saatlik emek 5 $ varsayılırsa, aracın kullanıcı başına ayda 36 saniye kazandırması model maliyetini karşılar. Kazandırılan süre ölçülmedi; bu bir getiri iddiası değildir.
- Soru-cevap satırı, modeli çağıran 22 kaydın ortalamasıdır: 13 soru-cevap ve 9 zorlayıcı soru.
- **Yuvarlama:** toplamlar yuvarlanmamış birim maliyetlerle hesaplanır. Tablodaki beş basamağa yuvarlanmış birim maliyetler elle toplanırsa Gemini için 67,33 $, Groq için 50,53 $ bulunur; 0,09 $ ve 0,03 $'lık farklar yalnız yuvarlamadandır. Gömme maliyeti (3,68 $) iki sonuçta da vardır.
- **Gömmenin kapsamı:** yalnız yüklenen makaleler. Soruların ve analiz sorgularının gömülmesi tutara dahil değildir.
- **Cevap süresi (istek başına medyan):** Gemini 2,3 sn, Groq 0,9 sn.
- **Tabloda olmayanlar:** hakem modelin bedeli (yalnız değerlendirmede kullanılır), vergi ve kur. Görev türüne göre ayrıntı ve hakem token'ları: [`docs/EVAL_PLAN.md`](EVAL_PLAN.md) §17.9 ve §17.11.

Ücretsiz API katmanı bu ölçeği taşımaz: 1.000 kullanıcı günde yaklaşık 867 işlem yapar (kullanıcı başına ayda 26 işlem: 20 soru, 3 analiz, 1 karşılaştırma, 2 yükleme). Gemini'de bu, yaklaşık 1.050 LLM isteğidir: (20 × 1 + 3 × 3,5 + 1 × 1) × 1.000 ÷ 30. 3,5, düzeltme istekleri dahil ölçülen ortalamadır; embedding istekleri hariçtir. Groq'ta aynı hesap yaklaşık 1.130 istek verir: soru başına 1,05, analiz başına 4 istek ölçüldü. Gemini'nin ücretsiz sınırı günde 500'dür (22 Aralık'ta okundu). Canlı uygulamanın kendi sınırı günde toplam 300 istektir.

## Varsayımsal geri ödeme süresi ve duyarlılık analizi

Aşağıdaki değerlerin hiçbiri ölçüm değildir (API maliyeti de tahmindir). Geliştirme süresinin kaydı tutulmadı; 100 saat ve 5 $/saat birer varsayımdır. Başlangıç maliyeti: 100 × 5 = 500 $.

- Ekonomik fayda = kullanıcı × dakika ÷ 60 × 5 $
- Geri ödeme (ay) = 500 $ ÷ (ekonomik fayda − aylık Gemini maliyeti)

| Aylık kullanıcı ve kişi başına tasarruf | Ekonomik fayda | Gemini maliyeti | Net fayda | Geri ödeme |
|---|---:|---:|---:|---:|
| 1.000 kullanıcı, 5 dakika | 416,67 $ | 67,42 $ | 349,25 $ | 1,43 ay |
| 1.000 kullanıcı, 1 dakika | 83,33 $ | 67,42 $ | 15,91 $ | 31,4 ay |
| 100 kullanıcı, 5 dakika | 41,67 $ | 6,74 $ | 34,92 $ | 14,3 ay |

- Zaman tasarrufu doğrudan nakit gelir değildir ve gerçek kullanıcılarla ölçülmedi.
- Bakım ve hatalı cevap maliyetleri dahil değildir; eklenirse geri ödeme süresi uzar.
- Kullanıcı başına tasarruf ayda yaklaşık 49 saniyenin altında kalırsa API maliyeti bile karşılanmaz ve geri ödeme oluşmaz.

## Maliyeti düşüren kaldıraçlar (`gemini-3.5-flash-lite`)

| Kaldıraç | Hesaplanan etki | Durum |
|---|---|---|
| Oturum içi analiz önbelleği | 3 makaleli karşılaştırma 0,02865 $ yerine 0,00294 $ (%90 az) | Uygulanıyor |
| Örnek derlemin gömme önbelleği | Her yeni oturumda yaklaşık 0,01101 $ tasarruf (tahmin) | Uygulanıyor |
| Çıktı sınırı (`LLM_MAX_TOKENS`) | Tek istekte çıktı en fazla 3000 token, yani 0,00750 $; ortalama soru-cevabın çıktı bedeli 0,00070 $ | Uygulanıyor |
| Model kademesi | Aynı token'larla soru-cevap `openai/gpt-oss-120b` ile 0,00136 $, `gemini-3.5-flash-lite` ile 0,00175 $. Her model farklı token üretir; kalite farkı bu hesapta yok | Yedek sağlayıcı olarak var; maliyete göre yönlendirme yok |
| Sağlayıcının istem önbelleği | Hesaplanmadı: kaynak parçaları her soruda değişiyor, yalnız sistem istemi ortak | Uygulanmıyor |
