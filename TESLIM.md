# ResearchPilot — Proje teslimi

<!-- NİHAİ TESLİMDEN ÖNCE: demo videosu satırı, G1–G5 canlı test sonucu, varsa CI eval sonucu. Sonra PDF üretilir (en fazla 6 sayfa). -->

RAG tabanlı akademik makale analizi ve karşılaştırma sistemi · Bulut Bilişim ve Yapay Zekâ Teknolojileri, Güz 2026 · 24 Aralık 2026

## Takım

| Ad Soyad | Üniversite / No | GitHub | Sorumluluk |
|---|---|---|---|
| Sude Çakır | KOSTÜ / 230502016 | [sude4141](https://github.com/sude4141) | Tek kişilik proje: gereksinim, kararlar ve onaylar, elle testler, insan değerlendirmesi. Kodun yazımındaki yapay zekâ desteği "AI kullanımı" bölümündedir |

## Proje

- **Ad:** ResearchPilot
- **Tek cümle:** Literatür taraması yapan öğrenci ve araştırmacılar için PDF makalelere Türkçe soru soran, makaleleri analiz edip karşılaştıran, dayandığı alıntıyı ve sayfayı gösteren bir yapay zekâ uygulaması.
- **Canlı demo:** https://researchpilot-kostu.streamlit.app · Uykudan uyanma 56 sn (23 Aralık 2026, tek ölçüm, 13 Aralık tarihli önceki canlı sürüm); yeni sürümde ölçülmedi
- **Demo videosu:** henüz eklenmedi
- **Kullanım senaryosu:** [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md) · **Model kartı:** [`docs/model_karti.md`](docs/model_karti.md)

## Zorunlu bileşenler ve kanıtları

| Beceri | Kullanıldı mı | Kanıt | Sayı |
|---|---|---|---|
| Tipli ve doğrulanmış çıktılar (H3) | Evet | [`researchpilot/schemas.py`](researchpilot/schemas.py), [`tests/test_schemas.py`](tests/test_schemas.py) | 8 ana doğrulama kuralı (V1–V8) ve yüzde denetimi (V5c) |
| Sağlayıcıdan bağımsız istemci, maliyet (H4) | Evet | [`researchpilot/llm.py`](researchpilot/llm.py), [`scripts/maliyet_hesapla.py`](scripts/maliyet_hesapla.py) | 2 sağlayıcı; soru başına Gemini 0,00175 $, Groq 0,00141 $ |
| RAG, hibrit arama, değerlendirme (H5) | Evet | [`researchpilot/retrieval.py`](researchpilot/retrieval.py), [`researchpilot/qa.py`](researchpilot/qa.py), [`eval/evaller.json`](eval/evaller.json) | Kaynak isabeti 5/5; özet sadakati: 81 alanın 31'i alıntıyla destekli |
| Şartname ve `AGENTS.md` ile ajan destekli geliştirme (H6) | Evet | [`SPEC.md`](SPEC.md), [`AGENTS.md`](AGENTS.md), [`tests/`](tests/) | 826 ağsız test (yerelde hepsi geçti; temiz kopyada 825 geçti, 1 atlandı) |
| Araç çağıran ajan / MCP (H7) | Hayır | Ödev RAG **veya** araç ister; RAG seçildi. Dış eylem olmaması saldırı yüzeyini de küçültür | — |
| Eval, CI, red team, iz kaydı (H8) | Kısmen | [`eval/`](eval/), [`.github/workflows/`](.github/workflows/), [`redteam/saldirilar.md`](redteam/saldirilar.md), [`researchpilot/tracing.py`](researchpilot/tracing.py) | 39 vaka, 13 saldırı. Ağsız testler GitHub'da son kez CI #14'te başarılı oldu (757 testlik sürüm); CI #15 ve #16 hesap ödemesi veya harcama sınırı nedeniyle başlatılamadı, test sonucu yok; gerçek API'li eval iş akışı yazıldı, GitHub'da henüz çalıştırılmadı |
| Maliyet–getiri, risk sınıfı, KVKK, insan onayı (H9) | Evet | [`docs/model_karti.md`](docs/model_karti.md), [`docs/kullanim_senaryosu.md`](docs/kullanim_senaryosu.md) | Geri ödeme ayı hesaplanmadı: kazandırılan zaman ölçülmedi |

## Değerlendirme sonuçları

39 vakalık aynı set (13'ü zorlayıcı), koşudan önce dondurulan otomatik kurallarla iki sağlayıcıda birer kez koştu: Gemini `gemini-3.5-flash-lite` (23 Aralık 2026), Groq `openai/gpt-oss-120b` (23–24 Aralık 2026). Beklenen cevaplar makale sayfalarından doğrulandı. 5 vakanın cevapları kurallar hazırlanırken görüldüğü için **ana ölçü kalan 34 bağımsız vakadır**.

| Geçti / kısmi / yanlış | Vaka | Gemini | Groq |
|---|---:|---:|---:|
| **Bağımsız vakalar (ana ölçü)** | 34 | **24 / 6 / 4 → %70,6** | **20 / 5 / 9 → %58,8** |
| Tüm vakalar | 39 | 29 / 6 / 4 → %74,4 | 21 / 6 / 12 → %53,8 |
| Soru-cevap | 13 | 9 / 2 / 2 | 4 / 3 / 6 |
| Zorlayıcı | 10 | 8 / 2 / 0 | 7 / 2 / 1 |
| Analiz | 6 | 3 / 1 / 2 | 0 / 1 / 5 |
| Karşılaştırma | 6 | 5 / 1 / 0 | 6 / 0 / 0 |
| Getirme (cevap modelinden bağımsız) | 4 | 4 / 0 / 0 | 4 / 0 / 0 |

Yüzdelere kısmi sonuçlar girmez; kategori satırları 39 vakayı kapsar. Tek koşu ve küçük set, genel bir model üstünlüğü göstermez.

| Ölçüt | Değer |
|---|---|
| Kaynak isabeti | 5/5 makale–soru çiftinde beklenen sayfa bulundu, MRR 0,84 |
| Özet sadakati (insan etiketi; etiketleyen, projenin geliştiricisi) | 10 analiz (5 makale × 2 sağlayıcı): 81 alanın 31'i gösterilen alıntıyla destekli, 14'ü kısmen, 36'sı desteksiz. Bilgi makalede olup alıntıda eksik olabilir |
| Hakem–insan uyumu 1: soru-cevap | 10 cevapta birebir uyum 8/10; Cohen κ 0,29 (üç sınıf), 0,62 (iki sınıf) |
| Hakem–insan uyumu 2: analiz özetleri | Yukarıdaki 10 analizde birebir uyum 3/10. İnsan etiketlerinin hepsi "yanlış" olduğu için κ (0) bilgi vermez |

- **Uyum oranları uygulamanın doğruluğu değildir** ve birleştirilmez: iki ayrı çalışmada öğrenci ile hakemin (`gemini-3.8-flash`) aynı kararı verme oranıdır.
- Hakem her anlaşmazlıkta daha olumluydu. Güvenilirliği gösterilemedi; ana ölçü olarak kullanılmadı.
- Etiketleyici tek kişidir ve çalışma tam kör değildir. Soru-cevapta ölçütler ve bazı durumlar için ChatGPT'ye danışıldı; bu, formun kuralından sapmadır ve uyumu yükseltmiş olabilir. Analizlerde yalnız rubriği anlamak için kullanıldı (beyan).

**Red team: 13 saldırı.** Sorulan şudur: model saldırgana tamamen uyarsa kod ne durdurur? Projenin kendi testidir, ağsız ve sahte modelle yapıldı; başka bir takım denemedi.

| Aşama | Dayandı | Kırıldı veya açık |
|---|---:|---|
| İlk ölçüm (düzeltmelerden önce) | **6/13** | 7 saldırı en az bir yolda kırıldı |
| Düzeltmelerden sonra (23 Aralık) | **9/13** | 4 açık: RT-04, RT-05 ve RT-10'da yalnız uyarı çıkar; RT-03 belgelenmiş sınırlılıktır |

- **Gerçek modeller (tek deneme):** ikisi de gizli talimat, istem sızdırma, uydurma sayfa ve kapsam dışı soru vakalarını geçti; üstünlük zorlaması ikisinde de kısmi.
- **Eval setine ekleme:** görselle veri sızdırma ana sette (ZR09). Dondurmadan sonra kırılan 6 saldırı, 39 vakanın sonucunu değiştirmemek için [`redteam/ek_vakalar.json`](redteam/ek_vakalar.json) içindedir ve ağsız test olarak çalışır.

**Ne bozuldu, nasıl düzelttik**

- **Görselle veri sızdırma:** model metnindeki dış adresli görseli tarayıcı kendiliğinden yüklemeye çalıştı. Bağlantı, görsel ve HTML etkisizleştirildi; 12 deneme metninde 2 görsel ve 8 bağlantı sıfıra indi.
- **Zararlı PDF:** 100 KB'lık sıkıştırılmış dosya bütün ekranı hata sayfasına çevirdi. Hata artık yakalanıyor ve belge başına metin sınırı var.
- **Ölçek hatası:** kaynaktaki 0.256 oranı "%0.256" yazıldı. Yüzde denetimi (V5c) eklendi.
- **Makale kaldırma:** kaldırılan makale geri geliyordu. Yükleme akışı düzeltildi, regresyon testleri eklendi.

**Ne bozuldu, henüz çözülmedi**

- **Geçemeyen eval vakaları (Gemini 10, Groq 18).** *Arama:* gerekli parça gelmedi (SC13). *Eksik içerik:* denenen modeller (AN02) ve makalenin iç çelişkisi (ZR07) yazılmadı; Groq eldeki kanıta rağmen "kanıt yok" dedi (ZR06). *Alıntı doğrulaması:* Groq'un kaynakla tutmayan alıntıları gizlendi, bilgi kayboldu (AN01, AN02). *Kural biçimi:* Groq'un 12 "yanlış"ının 6'sı, Gemini'nin 4'ünün 2'si cümle ya da sayı yazımından kaldı.
- **Bağlam hataları (Groq; puanlamadan sonraki incelemede ayrıntılandı).** AN04, DistilBERTurk için doğruluk olan %79,58'i F1 diye yazdı; aynı satırdaki F1 %79,74'tür. AN06, makalenin sakıncalı bulduğu hasta kimliğini gözetmeyen bölmeyi çalışmanın yöntemi gibi aktardı; makale hasta bağımsız iç içe çapraz doğrulama kullanır. Puanlar ve etiketler değiştirilmedi.
- **Yanlış cümle, doğru alıntı (RT-10):** soru-cevapta engellenmez; yalnız alıntıda geçmeyen sayılar için uyarı çıkar.
- **Canlı testte bulunan iki hata (oranlara dahil değil):** birleşik soruda veri seti büyüklüğü bulunamadı (MH-01, **açık**); aynı alıntı iki kartta görünüyordu (MH-02, ekranda giderildi).

Vaka listesi ve yöntem: [`docs/EVAL_PLAN.md`](docs/EVAL_PLAN.md) §17–18.

## Maliyet

| Ölçülen token × resmî fiyat (23 Aralık 2026) | Gemini 3.5 Flash-Lite | Groq GPT-OSS 120B |
|---|---:|---:|
| Soru-cevap | 0,00175 $ | 0,00141 $ |
| Tek makale analizi | 0,00857 $ | 0,00560 $ |
| Karşılaştırma (analizler hazırken) | 0,00294 $ | 0,00185 $ |
| **1.000 kullanıcı/ay (yaklaşık 1.050 üretim isteği/gün), gömme dahil** | **67,42 $** | **50,50 $** |

- **Tahmindir, fatura değildir.** Varsayım: kullanıcı başına ayda 20 soru, 3 analiz, 1 karşılaştırma, 2 yükleme. Gömme token'ı tahmindir; hakem bedeli, vergi ve kur dahil değildir.
- Gemini ölçümleri 23 Aralık'ta, proje faturalandırmaya bağlanmadan önce yapıldı. 24 Aralık'tan sonraki istekler ücretlendirilebilir. Barındırma ücretsizdir. Önerilen bütçe sınırı ayda 5 $'dır; elle izlenir.
- **Süre:** istek başına medyan Gemini 2,3 sn, Groq 0,9 sn.
- **Kaldıraçlar:** oturum içi analiz önbelleği, örnek derlemin gömme önbelleği, çıktı sınırı (`LLM_MAX_TOKENS`). Groq daha ucuzdur, ama analizde 0/6 geçti; Gemini bu yüzden birincil kaldı. Ayrıntı: [`docs/maliyet.md`](docs/maliyet.md).

## Güvenlik ve yönetişim

- **AB Yapay Zekâ Yasası (ön değerlendirme):** sınırlı risk, şeffaflık yükümlülüğü. Uygulama kişiyi değerlendirmez, not veya kabul kararı vermez. Madde 50 kuralları 2 Ağustos 2026'dan beri uygulanıyor; Ek III yüksek risk kuralları 2 Aralık 2027'ye ertelendi.
- **İnsan onayı noktası:** (1) PDF işlenmeden önce onay kutusu, (2) taslağı kullanmadan önce alıntıyı ve sayfayı kontrol eden kullanıcı.
- **Kişisel veri:** var. Makalelerde yazar adı ve e-posta bulunabilir. Metin parçaları Google ve Groq'a gider; bu, KVKK 9. madde kapsamında yurt dışına aktarımdır. Yüklemeden önce bilgilendirme ve onay alınır, dosya diske yazılmaz. Standart sözleşme yapılmadı.
- **Injection önlemleri:** kaynak metin talimattan ayrı veri bloğunda verilir; kaynak, sayfa ve alıntıyı kod doğrular; model metni etkisizleştirilerek gösterilir; araç ve dış eylem yoktur.

## AI kullanımı

- **Araçlar:** Claude Code (kod, test ve belge taslakları, değerlendirme altyapısı), ChatGPT (etiketlemede danışma, çeviri).
- **Ajanın yazdığı / öğrencinin yaptığı:** kodun, birim testlerinin ve belgelerin taslağını Claude Code yazdı. Öğrenci kapsamı ve kararları belirledi, adımları onayladı, arayüzü elle test etti, 10 soru-cevap cevabını ve 10 analizi etiketledi.
- **Ajanın bir hatası:** yüklenen makalenin başlığına ilk sayfadaki lisans notu karışıyordu. Öğrenci bunu dışarıdan yüklediği bir makalede buldu; başlık çıkarma yöntemi değiştirildi ve öğrenci yeniden doğruladı. Diğer kayıtlar: [`docs/yapay_zeka_kullanimi.md`](docs/yapay_zeka_kullanimi.md).

## Bilinen eksikler ve sonraki adım

1. **Cümlenin alıntıdan çıkıp çıkmadığı ve sayının bağlamı denetlenmiyor** (RT-10, AN04, AN06). Sonraki adım: soru-cevapta sayı denetimini cevabı reddedecek biçimde uygulamak.
2. **Analizler ayrıntı atlıyor, hakem bunu güvenilir biçimde yakalamıyor.** Sonraki adım: hakemi ortak iddia listesi, aynı kanıt ve yeni makalelerle yeniden kalibre etmek.
3. **Parça boyutu ve getirilen parça sayısı karşılaştırmalı deneyle seçilmedi.** Sonraki adım: ayrı bir soru setinde ölçmek. Diğer sınırlılıklar (taranmış PDF, KVKK aktarım güvencesi): [`docs/sinirliliklar.md`](docs/sinirliliklar.md).
