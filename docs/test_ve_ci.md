# Testler ve sürekli entegrasyon

> Özet: [README](../README.md#testler-ve-ci).

## Ağsız testler

`pytest -q` sonucu: **826 test**, hepsi ağsız (25 Aralık 2026). Yerel klasörde 826'sı geçti; başarısız ya da atlanan test yok (3 dk 19 sn, Windows, Python 3.12.10). GitHub'dan indirilen temiz kopyada (`789ccf2`) 825 geçti, 1 atlandı (aşağıda). Güncel sürüm GitHub CI'da sınanmadı; son doğrulanan CI çalışması 757 testlik `a16ca85` commit'ine aittir. API anahtarı gerektirmezler; model çağrıları sahte istemcilerle taklit edilir. Bu testler kodun davranışını ölçer, **model cevaplarının doğruluğunu ölçmez**.

**Atlanan test:** `tests/test_eval_takma_ad.py::test_asil_ile_yayin_yalniz_etiketleyen_alaninda_farkli`. Yayımlanan takma adlı etiket dosyalarının, asıllarından yalnız `etiketleyen` alanında ayrıldığını denetler. Asıllar gerçek ad içerdiği için repoda yoktur; bu yüzden temiz kopyada ve CI'da atlanır, asılların bulunduğu yerel klasörde geçer. Uygulamanın işlevini sınamaz. Yayımlanan kopyaların özetlerini ve bütünlüğünü denetleyen diğer testler temiz kopyada da çalışır.

| Test dosyası | Test | Kapsam |
|---|---:|---|
| `test_eval_*.py` (8 dosya) | 437 | Eval seti, kanıtların makalede bulunması, puanlama, koşucu, hakem, dondurma |
| `test_compare.py` | 43 | Karşılaştırma tablosu, uyarılar, V6–V8, V5c, token sınırında yeniden deneme |
| `test_app.py` | 42 | Arayüz: onay, yükleme ve kaldırma, sayaç, hata mesajları, oturum yalıtımı |
| `test_arayuz.py` | 92 | Yeni arayüz: metrik kartları, uyarılar, ilerleme çubuğu, LaTeX simgeleri, "makalede yok" ifadeleri, sayı ve birim notları, kaynak kartları, kanıt mesajları, kopyalama ve indirme |
| `test_ingest_chunking.py` | 21 | PDF doğrulama, metin temizleme, parçalama, başlık |
| `test_analysis.py` | 19 | Alan düzeyinde doğrulama, hedefli düzeltme |
| `test_qa.py` | 18 | Kaynaklı cevap, V1–V5, yetersiz kanıt |
| `test_redteam.py` | 37 | Red team saldırıları, şüpheli cevap uyarıları ve ek vaka seti |
| `test_security_tracing.py` | 15 | Gösterim temizliği, metin içermeyen iz kaydı |
| `test_izleme.py` | 20 | Tekil model istekleri, yeniden deneme ve yedek kaydı, tahmini maliyet, eski kayıtlarla uyum |
| `test_gomme_izleme.py` | 21 | Gömme isteklerinin ayrı kaydı, önbellek, bilinmeyen token ve maliyet, gizlilik, oturum hakkı |
| `test_eval_takma_ad.py` | 10 | Takma adlı etiket dosyaları: istisna yalnız iki dosyada, değiştirilen her değer reddedilir |
| `test_ek_analiz.py` | 7 | Analiz özeti değerlendirmesinin formu, etiket denetimi ve uyum hesabı |
| `test_quota.py` | 12 | Günlük sınır, eş zamanlı istekler, yeniden denemeler |
| `test_llm.py`, `test_retrieval_embeddings.py`, `test_schemas.py`, `test_config.py`, `test_maliyet.py` | 32 | Sağlayıcı hataları, getirme, şemalar, ayarlar, maliyet hesabı |

## GitHub Actions

[`ci.yml`](../.github/workflows/ci.yml): her push'ta Ubuntu üzerinde Python 3.12 kurulur ve `pytest -q` çalışır. Sonuçları öğrenci GitHub'da kontrol etti:

| Çalışma | Commit | Sonuç | Süre |
|---|---|---|---|
| CI #1 | `86b10cc` | ✅ Başarılı | 55 sn |
| CI #2 | `2e3a8b3` | ✅ Başarılı | 1 dk 4 sn |
| CI #3 | `700e79a` | ✅ Başarılı | 55 sn |
| CI #4 | `b647e19` | ✅ Başarılı | 1 dk 17 sn |
| CI #12 | `60b2939` | ✅ Başarılı | 1 dk 10 sn |
| CI #13 | `54d74e9` | ✅ Başarılı | 2 dk 56 sn |
| CI #14 | `a16ca85` | ✅ Başarılı | 4 dk 2 sn |
| CI #15 | `c87a290` | ⚠️ Başlatılamadı; testler GitHub'da koşmadı | — |
| CI #16 | `6ca4e36` | ⚠️ Başlatılamadı; "Re-run all jobs" ile yeniden denendi, aynı hata | — |
| CI #17 | `720f8f4` | ⚠️ Başlatılamadı; Annotations'ta aynı mesaj | — |
| CI #19 | `d27c711` | ⚠️ Başlatılamadı; aynı mesaj (öğrenci, 25 Aralık) | — |
| CI #20 | `789ccf2` | ⚠️ Başlatılamadı; Annotations'ta aynı neden (öğrenci, 25 Aralık) | — |

**Başlatılamamak, testin başarısız olması değildir:** CI #15, #16, #17, #19 ve #20'de hiçbir test çalışmadı, bu yüzden geçti ya da kaldı denemez. CI #18'in sonucu bu belgeye işlenmedi. Organizasyonun kısıtı sürdükçe her yeni push aynı biçimde sonuçlanır; sonraki çalışmalar tabloya tek tek eklenmez. GitHub'ın mesajı:

> The job was not started because recent account payments have failed or your spending limit needs to be increased.

Mesaj iki olası neden sayıyor ve 24 Aralık'ta hangisinin geçerli olduğu bilinmiyordu; öğrenci durumu öğretim görevlisine bildirdi. **Neden 25 Aralık 2026'da netleşti:** öğretim görevlisinin sınıf duyurusuna göre GitHub organizasyonunun aylık ücretsiz Actions süresi doldu. İş akışı dosyası değiştirilmedi.

**Yerel koşu ile CI'ın karşılaştırması**

| Konu | CI (`ci.yml`) | Yerel (25 Aralık 2026) |
|---|---|---|
| Komut | `pytest -q` | `python -m pytest -q` (önbellek yazmadan) |
| Kapsam | Tüm testler; başka denetim (lint, tip) yok | Aynı |
| Python | 3.12 | 3.12.10 |
| Paketler | `requirements-dev.txt`, sıfırdan kurulum | Aynı dosyayla uyumlu, önceden kurulu ortam |
| İşletim sistemi | Ubuntu | Windows |
| Dosyalar | Yalnız repodakiler | Yerel klasör (826 geçti) ve temiz kopya (825 geçti, 1 atlandı) |

Yerel koşu, Ubuntu'daki davranışı ve sıfırdan kurulumu kanıtlamaz; bunlar en son CI #14'te sınandı.

CI #5–#11 kayıtları [`docs/PROJECT_STATUS.md`](PROJECT_STATUS.md) dosyasındadır.

## Elle testler

Öğrenci önceki arayüzü yerelde 5 tur, yeni arayüzü 24 Aralık'ta yerelde gerçek Gemini istekleriyle elle test etti (soru-cevap, analiz, karşılaştırma). Bunlar gözlemdir; otomatik test, değerlendirme sonucu ya da canlı ortam testi değildir. Her turun bulguları ve düzeltmeleri [`docs/PROJECT_STATUS.md`](PROJECT_STATUS.md) dosyasında kayıtlı.

## Canlı ortam duman testi (11 Aralık 2026)

Öğrenci, önceki arayüzle, [canlı uygulamada](https://researchpilot-kostu.streamlit.app) denedi. **Sonraki sürümlere ait değildir.**

| Kontrol | Sonuç |
|---|---|
| Gizli pencerede giriş yapmadan erişim | ✅ |
| Gemini ile RAG soru-cevap (makale + sayfa atıflı) | ✅ 3.181 girdi / 424 çıktı token, 1.716 ms |
| Groq ile aynı soru (makale + sayfa atıflı) | ✅ |
| Kota sayaçları: oturum 40 → 38, günlük genel 300 → 297 | ✅ 2 LLM isteği + 1 gömme isteği (aynı soru metninin gömmesi oturumda önbellekten geldi) |
| iPhone'dan erişim | ✅ Tablolar dar ekranda yatay kayıyordu (önceki arayüz) |
| Uykudan uyanma süresi | 56 sn (23 Aralık 2026, tek ölçüm; **13 Aralık tarihli önceki canlı sürüm**). Yeni sürümde ölçülmedi |

## CI'da değerlendirme koşusu

[`eval.yml`](../.github/workflows/eval.yml) gerçek API kullanır ve yalnız elle başlatılır; hakem çalıştırmaz.

**GitHub'daki tek deneme** (öğrenci tetikledi ve kaydı GitHub'da kontrol etti):

| Alan | Değer |
|---|---|
| Çalışma | [Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893) (`main`, `f94f196`) |
| Zaman | 25 Aralık 2026, yaklaşık 01.26 (Türkiye saati) |
| Ayarlar | Varsayılan: Gemini, 3 vaka (SC02, ZR01, GA01), en fazla 10 model isteği |
| GitHub durumu | Failure, 9 saniye |
| Artifact | Oluşmadı |

GitHub'ın mesajı:

> The job was not started because recent account payments have failed or your spending limit needs to be increased. Please check the 'Billing & plans' section in your settings

"Failure" burada değerlendirmenin başarısız olduğu anlamına gelmez: iş başlatılmadı, iş akışının hiçbir adımı çalışmadı. Model isteği gönderilmedi, puan üretilmedi. Mesaj, öğretim görevlisinin organizasyonun ücretsiz Actions süresinin dolduğuna ilişkin duyurusuyla uyumludur. Duyuru `eval.yml` için ayrı bir muafiyet belirtmez.

**Yerel değerlendirme ile CI denemesi ayrı şeylerdir:**

| | Yerel değerlendirme | GitHub Actions, Eval #1 |
|---|---|---|
| Kapsam | 39 vaka, Gemini ve Groq | 3 vaka seçilmişti, hiçbiri çalışmadı |
| Tarih | Gemini 23 Aralık; Groq 23 ve 24 Aralık 2026 | 25 Aralık 2026 |
| Sonuç | [`eval/sonuclar/`](../eval/sonuclar/) altında tarihli dosyalar | Yok |
| Neyi gösterir | İki modelin bu settteki sonuçlarını | Yalnız iş akışının GitHub'da elle tetiklenebildiğini |

Değerlendirmenin CI ortamında uçtan uca çalıştığı bu nedenle **henüz gösterilmedi**; secret'ların GitHub'da doğru okunduğu da sınanmadı. Yayımlanan bütün sonuçlar yereldir.

## İlk elle denemelerin ölçümleri (11 Aralık 2026)

Tekil denemelerdir, ortalama değildir.

| Deneme (2026-12-11) | Sağlayıcı | İstek | Girdi / çıktı token | Süre |
|---|---|---|---|---|
| X1 makalesi analizi (19 s.), öğrenci | Gemini | 5 (2 düzeltme) | 15.522 / 3.249 | 9,2 sn |
| X1 makalesi analizi (19 s.), öğrenci | Groq | 3 | 11.073 / 6.586 | 59,1 sn |
| 3 makalelik karşılaştırma, öğrenci (manuel test 5) | Groq | 13 model çağrısı (0 başarısız)¹ | 36.460 / 7.464 | 179,2 sn |
| Tek soru-cevap (ekran görüntüsündeki) | Gemini | 1 | 3.150 / 311 | 2,4 sn |
| Tek soru-cevap, **canlı ortam** (öğrenci) | Gemini | 1 | 3.181 / 424 | 1,7 sn |

¹ Bu ölçümler alındığında HTTP sayacı gerçek istemcide çalışmıyordu (2026-12-11'de bulunup düzeltildi): "istek" sütunu model çağrısı sayısıdır; SDK'nın kendi yeniden denemeleri ve 429 cevapları ölçülmemiştir.

Bu sayılar farklı makale ve işlerden gelir; iki sağlayıcının hız veya kalite karşılaştırması olarak okunmamalıdır. Eval koşularının ortalama token değerleri [`maliyet.md`](maliyet.md) belgesindedir.
