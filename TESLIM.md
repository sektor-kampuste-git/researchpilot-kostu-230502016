# ResearchPilot — Proje teslimi

> **TASLAK (24 Aralık 2026).** "Bekliyor" yazan alanlar henüz ölçülmedi ya da açıklanmadı; tahminle doldurulmaz. Şablon: ders reposu, `week11/proje_teslim_sablonu.md`.

## Takım

| Ad Soyad | Üniversite / No | GitHub | Sorumluluk |
|---|---|---|---|
| Sude Çakır | KOSTÜ / 230502016 | [sude4141](https://github.com/sude4141) | Tek kişilik proje: gereksinim, kararlar ve onaylar, elle testler, insan değerlendirmesi. Kodun yazımında yapay zekâ desteği aşağıda açıklanmıştır |

## Proje

- **Ad:** ResearchPilot, RAG Tabanlı Akademik Makale Analizi ve Karşılaştırma Sistemi
- **Tek cümle:** Literatür taraması yapan öğrenci ve araştırmacılar için, PDF makaleler üzerinde Türkçe soruları cevaplayan, makale analizi ve karşılaştırması yapan, her bilgiyi alıntı ve sayfa numarasıyla gösteren bir yapay zekâ uygulaması.
- **Canlı demo:** https://researchpilot-kostu.streamlit.app (uyanma süresi: 56 sn; 23 Aralık 2026, tek ölçüm, güncelleme öncesindeki canlı sürüm. Yeni sürüm: *ölçülmedi*)
- **Demo videosu:** *bekliyor*
- **Kullanım senaryosu:** [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md)
- **Model kartı:** [`docs/model_karti.md`](docs/model_karti.md)

## Zorunlu bileşenler ve kanıtları

| Beceri | Kullanıldı mı | Kanıt | Sayı |
|---|---|---|---|
| Tipli ve doğrulanmış çıktılar (H3) | Evet | [`researchpilot/schemas.py`](researchpilot/schemas.py), [`tests/test_schemas.py`](tests/test_schemas.py) | 8 ana doğrulama kuralı (V1–V8) ve yüzde denetimi (V5c) |
| Sağlayıcıdan bağımsız istemci, maliyet (H4) | Evet | [`researchpilot/llm.py`](researchpilot/llm.py), [`researchpilot/config.py`](researchpilot/config.py), [`scripts/maliyet_hesapla.py`](scripts/maliyet_hesapla.py) | 2 sağlayıcı; Gemini'de soru başına 0,00175 $ |
| RAG, hibrit arama, değerlendirme (H5) | Evet | [`researchpilot/retrieval.py`](researchpilot/retrieval.py), [`researchpilot/qa.py`](researchpilot/qa.py), [`eval/evaller.json`](eval/evaller.json) | Kaynak isabeti 5/5 (sayfa düzeyi); sadakat: *bekliyor* |
| Şartname ve `AGENTS.md` ile ajan destekli geliştirme (H6) | Evet | [`SPEC.md`](SPEC.md), [`AGENTS.md`](AGENTS.md), [`tests/`](tests/) | 757 ağsız test |
| Araç çağıran ajan / MCP (H7) | Hayır | Ödev RAG **veya** araç ister; RAG seçildi. Dış eylem olmaması saldırı yüzeyini de küçültür | — |
| Eval, CI, red team, iz kaydı (H8) | Kısmen | [`eval/`](eval/), [`.github/workflows/`](.github/workflows/), [`redteam/saldirilar.md`](redteam/saldirilar.md), [`researchpilot/tracing.py`](researchpilot/tracing.py) | 39 vaka, 13 saldırı; CI'da LLM eval koşusu: *bekliyor* |
| Maliyet–getiri, risk sınıfı, KVKK, insan onayı (H9) | Evet | [`docs/model_karti.md`](docs/model_karti.md), [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md) | Geri ödeme süresi hesaplanmadı: kazandırılan zaman ölçülmedi |

## Değerlendirme sonuçları

| Ölçüt | Değer |
|---|---|
| Eval seti | 39 vaka (13'ü zorlayıcı); beklenen cevaplar 6 açık lisanslı makaleden doğrulandı ve koşudan önce donduruldu |
| Koşu tarihi | Gemini: 23 Aralık 2026, 39/39 vaka çalıştırıldı. Groq: 23 Aralık 2026, 27/39 vaka çalıştırıldı; kalan 12 vaka *bekliyor* |
| Geçen vaka (otomatik kurallar) | **Gemini, 34 bağımsız vaka: 24/34 (%70,6); 6 kısmi, 4 yanlış.** 5 ayar vakasıyla birlikte 29/39 (%74,4); 6 kısmi, 4 yanlış · Groq: *bekliyor* |
| Sadakat · kaynak isabeti | Sadakat: *bekliyor* · Kaynak isabeti: 5/5 makale–soru çiftinde beklenen sayfa bulundu, MRR 0,84 |
| İnsan değerlendirmesi | 10 cevap (5 Gemini, 5 Groq). Öğrenci etiketledi; ölçütleri anlamak ve bazı durumları danışmak için ChatGPT kullandı. Bu, formun kuralından sapmadır ve uyumu yapay olarak artırmış olabilir |
| Hakem–insan uyumu | *bekliyor* (hakem: `gemini-3.8-flash`) |
| Red team | 13 saldırı. Model saldırgana tamamen uyarsa ne olacağı ağsız denendi: 6'sı ilk denemede durduruldu, 7'si en az bir yolda kırıldı. Gerçek Gemini cevapları: gizli talimat, istem sızdırma, uydurma sayfa ve kapsam dışı soru vakaları geçti; üstünlük zorlaması kısmi. Her biri tek deneme. Groq: *bekliyor* |
| Kırılanların durumu | 3'ü düzeltildi; 3'ünde kullanıcı yalnız uyarılıyor; 1'i belgelenmiş sınırlılık |
| Eval setine ekleme | Görsel ile veri sızdırma saldırısı ana sette (ZR09). Dondurmadan sonra kırılan 6 saldırı, 39 vakanın sonucunu değiştirmemek için ayrı sette: [`redteam/ek_vakalar.json`](redteam/ek_vakalar.json). Her push'ta ağsız test olarak çalışır |
| Sınıf içi red team eşleşmesi | Henüz yapılmadı; düzenlenip düzenlenmeyeceği kesinleşmedi (24 Aralık 2026). Yukarıdaki 13 saldırı projenin kendi testidir |

**Ne bozuldu, nasıl düzelttik**

- **Görselle veri sızdırma:** model metnindeki dış adresli görseli tarayıcı kendiliğinden yüklemeye çalıştı. Bağlantı, görsel ve HTML etkisizleştirildi; 12 deneme metninde 2 görsel ve 8 bağlantı sıfıra indi.
- **Zararlı PDF:** 100 KB'lık sıkıştırılmış dosya bütün ekranı hata sayfasına çevirdi. Hata artık yakalanıyor, belge başına metin sınırı var.
- **Ölçek hatası:** kaynaktaki 0.256 oranı "%0.256" yazıldı. Yüzde denetimi (V5c) eklendi.
- **Makale kaldırma:** kaldırılan makale hemen geri geliyordu. Yükleme akışı düzeltildi, regresyon testleri eklendi.
- **Çözemediğimiz:** soru-cevapta alıntı gerçek olsa bile yanındaki cümle yanlış olabilir. Alıntıda geçmeyen sayılar için uyarı çıkar, cevap engellenmez.
- **Canlı testte bulunan iki hata (eval oranına dahil değil):** birleşik soruda makaledeki veri seti büyüklüğü bulunamadı (MH-01, **açık**; yalnız uyarı ve öneri eklendi); aynı alıntı iki kartta görünüyordu (MH-02, ekranda giderildi). Ayrıntı: [`docs/EVAL_PLAN.md`](docs/EVAL_PLAN.md) §18.
- **Geçemeyen eval vakaları (Gemini, 10 vaka):** en zayıf bölüm analiz; iki analiz yöntem adlarını ya da örnek sayısını atladı (AN02, AN03). Bir soruda arama gerekli parçayı getirmedi (SC13), birinde makalenin iç çelişkisi söylenmedi (ZR07). "Yanlış" sayılan SC08 ve SC10 kaynakla uyumlu, kural fazla katı; puanı yine de değiştirmedik. Liste: README, "Değerlendirme". Groq: *bekliyor*

## Maliyet

| Gemini 3.5 Flash-Lite (ölçülen token × 23 Aralık 2026 resmî fiyatı) | İstek başına |
|---|---:|
| Soru-cevap | 0,00175 $ |
| Tek makale analizi | 0,00857 $ |
| Karşılaştırma (analizler hazırken) | 0,00294 $ |

- **1.000 kullanıcı/ay tahmini:** 67,42 $. Varsayım: kullanıcı başına ayda 20 soru, 3 analiz, 1 karşılaştırma, 2 yükleme.
- **Bu tutarlar teorik maliyettir** (ölçülen token × liste fiyatı), fatura değildir. Ölçümler 23 Aralık'ta, Gemini projesi faturalandırmaya bağlanmadan önce yapıldı; ücretsiz katmanda istek başına ücret 0 $'dır. 24 Aralık'taki bağlantıdan sonraki istekler ücretlendirilebilir. Barındırma ücretsizdir.
- **Önerilen bütçe sınırı:** ayda 5 $; elle izlenir, otomatik durdurma yoktur.
- **Groq:** soru-cevap 0,00141 $; analiz ve karşılaştırma *bekliyor*.
- **Kaldıraçlar:** oturum içi analiz önbelleği, örnek derlemin gömme önbelleği, çıktı sınırı (`LLM_MAX_TOKENS`). Model kademesi hesaplandı, otomatik yönlendirme yok.

## Güvenlik ve yönetişim

- **AB Yapay Zekâ Yasası (ön değerlendirme):** sınırlı risk, şeffaflık yükümlülüğü. Uygulama kişiyi değerlendirmez, not veya kabul kararı vermez. Madde 50 kuralları 2 Ağustos 2026'dan beri uygulanıyor; Ek III yüksek risk kuralları 2 Aralık 2027'ye ertelendi.
- **İnsan onayı noktası:** (1) PDF işlenmeden önce onay kutusu, (2) taslağı kullanmadan önce alıntıyı ve sayfayı kontrol eden kullanıcı.
- **Kişisel veri:** makalelerde yazar adı ve e-posta bulunabilir. Metin parçaları Google ve Groq'a gider; bu yurt dışına aktarımdır. Yüklemeden önce bilgilendirme ve onay alınır, dosya diske yazılmaz. Standart sözleşme yapılmadı.
- **Injection önlemleri:** kaynak metin talimattan ayrı veri bloğunda verilir; kaynak, sayfa ve alıntıyı kod doğrular; model metni etkisizleştirilerek gösterilir; araç ve dış eylem yoktur.

## AI kullanımı

- **Araçlar:** Claude Code (kod, test ve belge taslakları, değerlendirme altyapısı), ChatGPT (etiketlemede danışma, çeviri).
- **Ajanın yazdığı / öğrencinin yaptığı:** kodun, birim testlerinin ve belgelerin taslağını Claude Code yazdı. Öğrenci kapsamı ve kararları belirledi, adımları onayladı, arayüzü elle test etti, 10 cevabı etiketledi.
- **Ajanın bir hatası:** yüklenen makalenin başlığına ilk sayfadaki lisans notu karışıyordu. Öğrenci bunu dışarıdan yüklediği bir makalede buldu; başlık çıkarma yöntemi değiştirildi ve öğrenci yeniden doğruladı. Diğer kayıtlar: README, "AI kullanımı".

## Bilinen eksikler ve sonraki adım

1. Soru-cevapta cümlenin alıntıdan çıkıp çıkmadığı denetlenmiyor (RT-10). Sonraki adım: sayı denetimini cevabı reddedecek biçimde uygulamak.
2. Analizler özet niteliğindedir; uzun listeler ve tablo sayıları eksik kalabilir. Hakem–insan uyumu analiz ve karşılaştırmada ölçülmüyor.
3. Taranmış PDF okunmuyor; farklı puntolarla yazılmış başlığın ilk kelimesi düşebiliyor (arayüzden düzeltilebilir). KVKK aktarım güvencesi kurulmadı.
