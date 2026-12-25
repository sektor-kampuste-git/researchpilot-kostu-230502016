# ResearchPilot

**RAG Tabanlı Akademik Makale Analizi ve Karşılaştırma Sistemi**

Proje teslim raporu · Bulut Bilişim ve Yapay Zekâ Teknolojileri, Güz 2026 · 25 Aralık 2026

## Takım

| Ad Soyad | Üniversite / No | GitHub | Sorumluluk |
|---|---|---|---|
| Sude Çakır | KOSTÜ / 230502016 | [sude4141](https://github.com/sude4141) | Bireysel proje: gereksinimler, kararlar, elle testler ve insan değerlendirmesi. Yapay zekâ desteği "AI kullanımı" bölümünde açıklanır |

## Proje

**Tek cümle:** ResearchPilot, literatür taraması yapan öğrenci ve araştırmacıların PDF makalelere Türkçe soru sormasını, makaleleri analiz edip karşılaştırmasını sağlayan ve cevabın dayandığı alıntıyı sayfa numarasıyla gösteren bir yapay zekâ uygulamasıdır.

- **Canlı uygulama:** [researchpilot-kostu.streamlit.app](https://researchpilot-kostu.streamlit.app)
- **Kaynak kod:** [github.com/sektor-kampuste-git/researchpilot-kostu-230502016](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016)
- **Videolar:** [tanıtım videosu (1 dk 59 sn)](https://drive.google.com/file/d/1YG_qvJD2EVSZwjK1-Q5HPK0fXA3lqK_R/view?usp=drive_link) · [kısa demo (45 sn)](https://drive.google.com/file/d/1dl7rFi_wVCDZKUm6JHCzSoR-Bp67F7dN/view?usp=drive_link) · [MP4 dosyaları](docs/video/)
- **Ek belgeler:** [kullanım senaryosu](docs/kullanim_senaryosu.md) · [model kartı](docs/model_karti.md) · [mimari](docs/MIMARI.md) · [değerlendirme planı ve kayıtları](docs/EVAL_PLAN.md)

### Problem ve hedef kullanıcı

Literatür taraması, aynı konudaki makalelerin yöntem, veri seti ve bulgularının birlikte değerlendirilmesini gerektirir. Bu süreçte iki risk öne çıkar: kaynağı belirtilmeyen yapay zekâ özetlerine dayanılması ve farklı veri setleri ya da metriklerle elde edilmiş sonuçların doğrudan karşılaştırılması. Makaleler serbest metin biçiminde ve farklı dillerde yazıldığından, bu bilgilerin yalnız kural tabanlı yöntemlerle güvenilir biçimde çıkarılması güçtür.

### Çözüm ve temel özellikler

Uygulama, getirmeyle zenginleştirilmiş üretim (Retrieval-Augmented Generation, RAG) yaklaşımını kullanır. **Cevap üretiminde** dil modeline makalenin tamamı değil, soruyla ilgili bölümleri iletilir. **İndeksleme aşamasında** ise yüklenen makalenin metni, vektör temsili (embedding) oluşturulması için parçalar hâlinde Google'ın embedding hizmetine gönderilir. Gösterilen alıntıların kaynak metinde bulunup bulunmadığı program koduyla denetlenir; yeterli kanıt bulunamadığında kullanıcı bilgilendirilir.

- **Soru-cevap:** Türkçe veya İngilizce makaleye Türkçe soru; alıntılı ve sayfa numaralı cevap.
- **Makale analizi:** amaç, yöntem, veri seti, metrik, sonuç ve sınırlılık dahil 11 alan.
- **Karşılaştırma:** 2–4 makale için tablo ve "doğrudan karşılaştırılamaz" uyarıları.
- **Makale yönetimi ve izleme:** altı makalelik açık lisanslı örnek derlem, PDF yükleme, istek başına token, süre ve maliyet kaydı.

### Sonuç özeti

<!-- pdf:sinif=gosterge -->
| 39 | 2 | 24/34 | 20/34 |
|:-:|:-:|:-:|:-:|
| değerlendirme vakası; ana ölçü, çıktıları kural geliştirme sırasında görülmemiş 34 vakadır | LLM sağlayıcısı: Google Gemini ve Groq | Gemini, geçen vaka (%70,6) | Groq, geçen vaka (%58,8) |

**Başlıca sınırlılık:** en düşük başarı makale analizinde elde edilmiştir; altı analiz vakasının üçünü Gemini geçmiş, Groq ise hiçbirini geçememiştir (3/6 ve 0/6). Ayrıntılar "Değerlendirme sonuçları" bölümündedir.

<!-- pdf:sayfa -->

## Mimari ve zorunlu bileşenler

![Sistem mimarisi: PDF metni sayfa bilgili parçalara ayrılıp indekslenir; soru için hibrit getirme yapılır, model yapılandırılmış cevap üretir, doğrulayıcılar alıntıyı kaynakta arar ve arayüz sonucu gösterir](docs/teslim/sekil_mimari.svg)

**Şekil 1.** Sistem mimarisi ve bir sorunun izlediği yol.

Sayfa numarası model tarafından üretilmez; her metin parçası tek bir sayfayla ilişkilidir ve kaynak sayfası sistem tarafından belirlenir. Doğrulamayı geçemeyen analiz alanı için bir düzeltme isteği gönderilir; alan yine geçemezse "doğrulanamadı" olarak gösterilir. Karşılaştırma tablosu hazır analizlerden program koduyla oluşturulur; model yalnız uyarıları ve sayısal sonuçları çıkarır. Sağlayıcı, model ve adres ortam değişkenleriyle belirlenir.

<!-- pdf:sinif=bilesen -->
| Beceri | Kullanıldı mı | Kanıt | Sayı |
|---|---|---|---|
| Tipli ve doğrulanmış çıktılar (H3) | Evet | [`schemas.py`](researchpilot/schemas.py), [`test_schemas.py`](tests/test_schemas.py) | 8 ana doğrulama kuralı (V1–V8) ve yüzde denetimi (V5c) |
| Sağlayıcıdan bağımsız istemci, maliyet (H4) | Evet | [`llm.py`](researchpilot/llm.py), [`config.py`](researchpilot/config.py), [`maliyet_hesapla.py`](scripts/maliyet_hesapla.py) | 2 sağlayıcı; soru başına 0,00175 $ (Gemini), 0,00141 $ (Groq) |
| RAG, hibrit arama, değerlendirme (H5) | Evet | [`retrieval.py`](researchpilot/retrieval.py), [`qa.py`](researchpilot/qa.py), [`evaller.json`](eval/evaller.json) | Kaynak isabeti 5/5; özet sadakati: 81 alanın 31'i alıntıyla destekli |
| Şartname ve `AGENTS.md` ile ajan destekli geliştirme (H6) | Evet | [`SPEC.md`](SPEC.md), [`AGENTS.md`](AGENTS.md), [`tests/`](tests/) | 826 otomatik çevrimdışı test |
| Araç çağıran ajan / MCP (H7) | Uygulanmadı | Yönerge RAG **veya** araç kullanımı ister; RAG alternatifi seçildi | — |
| Eval, CI, red team, iz kaydı (H8) | Kısmen | [`eval/`](eval/), [`saldirilar.md`](redteam/saldirilar.md), [`tracing.py`](researchpilot/tracing.py), [`workflows/`](.github/workflows/) | 39 vaka, 13 saldırı; CI durumu izleyen sayfada |
| Maliyet–getiri, risk sınıfı, KVKK, insan onayı (H9) | Kısmen | [`model_karti.md`](docs/model_karti.md), [`kullanim_senaryosu.md`](docs/kullanim_senaryosu.md) | Varsayımsal geri ödeme 1,43 ay; zaman kazancı ölçülmedi |

### Önceden belirlenmiş beş girdi

Şartnamede tanımlanan G1–G5 girdileri, resmî değerlendirmede iki sağlayıcıyla, 24 Aralık 2026'da ise canlı arayüzde birer kez sınanmıştır.

<!-- pdf:sinif=sikisik -->
| Girdi | Gemini | Groq | Canlı arayüz |
|---|---|---|---|
| **G1** Türkçe makaleye soru | Geçti | Kısmi | Karşılandı |
| **G2** İngilizce makaleye Türkçe soru | Geçti | Yanlış | Karşılandı |
| **G3** Tek makale analizi | Geçti | Yanlış | **Kısmen:** "tek hedef" sınırlılığı ve bazı modeller aktarılmadı |
| **G4** Üç makalenin karşılaştırılması | Geçti | Geçti | **Kısmen:** görev farkı uyarısı ve bir makalenin sonuçları eksik, bir model yorumu hatalı |
| **G5** Kapsam dışı soru ve hatalı dosya | Geçti | Geçti | Karşılandı |

<!-- pdf:sayfa -->

## Uygulama ve testler

![Soru-Cevap sekmesi: İngilizce makaleye sorulan Türkçe soru, cevap ve makalenin 2. sayfasından alıntılar](docs/img/ekran_03_soru_cevap.png)

**Şekil 2.** Kaynaklı soru-cevap. Solda Türkçe cevap, sağda dayandığı İngilizce alıntılar ve sayfa numarası.

![Karşılaştır sekmesi: iki makale için metrik, veri seti ve görev farkı uyarıları ile karşılaştırma tablosu](docs/img/ekran_07_karsilastirma_uyarilar.png)

**Şekil 3.** Karşılaştırılabilirlik uyarıları. Şekil 2 ve 3: yerel ortam, gerçek Gemini çıktısı, 24 Aralık 2026.

### Testler ve sürekli tümleştirme (CI)

826 otomatik çevrimdışı testin (birim, bütünleşme, arayüz, veri seti) tamamı 25 Aralık 2026'da yerel ortamda geçmiştir. GitHub'dan indirilen temiz kopyada 825'i geçmiş, 1'i atlanmıştır; bu test, gerçek ad içerdiği için yayımlanmayan etiket dosyalarını ister. Testler program davranışını sınar, model doğruluğunu ölçmez. GitHub Actions'taki son başarılı çalışma, 24 Aralık 2026 tarihli CI #14'tür (`a16ca85`, 757 test). Sonrasında işler, GitHub organizasyonunun faturalandırma/harcama kısıtı nedeniyle başlatılamamıştır; test sonucu üretilmemiş, güncel sürüm GitHub'da sınanmamıştır. Gerçek modelleri kullanan [`eval.yml`](.github/workflows/eval.yml) iş akışı 25 Aralık'ta elle tetiklenmiş ([Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893)), ancak aynı kısıt nedeniyle başlatılmamıştır; rapordaki 39 vakalık sonuçlar yerel koşulara aittir.

**Barındırma** ücretsizdir (Streamlit Community Cloud). Uykudan uyanma (cold start) **önceki sürümde** 56 saniye sürmüştür (tek ölçüm); güncel sürümde ölçülmemiştir.

<!-- pdf:sayfa -->

## Değerlendirme sonuçları

**Yöntem.** Değerlendirme seti, açık lisanslı altı makaleden (üçü Türkçe, üçü İngilizce) hazırlanan 39 vakadan oluşur; bunların 13'ü zorlayıcıdır. Beklenen cevaplar makale sayfalarından doğrulanmış; otomatik kurallar koşulardan önce dondurularak iki sağlayıcıya aynı biçimde uygulanmıştır: Gemini `gemini-3.5-flash-lite` (23 Aralık 2026), Groq `openai/gpt-oss-120b` (23–24 Aralık 2026). Beş vakanın model çıktıları kural geliştirme sırasında incelenmiştir. **Ana ölçü, çıktıları bu aşamada görülmemiş 34 vakadır** ("bağımsız vaka"); bu, makale değil, soru ve görev sayısıdır.

![Bağımsız 34 vakanın sonucu: Gemini 24 geçti, 6 kısmi, 4 yanlış; Groq 20 geçti, 5 kısmi, 9 yanlış](docs/teslim/sekil_sonuclar.svg)

**Şekil 4.** Bağımsız vakalarda sonuç dağılımı (sağlayıcı başına n = 34, tek koşu).

<!-- pdf:sinif=sayisal -->
| Geçti / kısmi / yanlış | Vaka | Gemini | Groq |
|---|---:|---:|---:|
| Soru-cevap | 13 | 9 / 2 / 2 | 4 / 3 / 6 |
| Zorlayıcı | 10 | 8 / 2 / 0 | 7 / 2 / 1 |
| Makale analizi | 6 | 3 / 1 / 2 | 0 / 1 / 5 |
| Karşılaştırma | 6 | 5 / 1 / 0 | 6 / 0 / 0 |
| Getirme (cevap modelinden bağımsız) | 4 | 4 / 0 / 0 | 4 / 0 / 0 |
| **Tüm set** | **39** | **29 / 6 / 4 (%74,4)** | **21 / 6 / 12 (%53,8)** |

Tablo, bu beş vaka dahil 39 vakayı kapsar; zorlayıcı vakaların üçü soru-cevap ve karşılaştırma satırlarındadır. Kısmi sonuçlar yüzdelere dahil değildir. Küçük örneklem ve tek koşu, genel bir model üstünlüğü göstermez. **Kaynak isabeti:** beş makale–soru çiftinin beşinde beklenen sayfa bulunmuştur (MRR 0,84).

### İnsan değerlendirmesi ve hakem model

İki ayrı küme elle etiketlenmiş, kararlar 24 Aralık 2026'da hakem modelin (`gemini-3.8-flash`) kararlarıyla karşılaştırılmıştır. Uyum, **aynı kararın verilme oranıdır; sistemin doğruluğu değildir.** Kümeler birleştirilmez.

<!-- pdf:sinif=sayisal -->
| Küme | Birebir uyum | Cohen κ | ChatGPT desteği (öğrenci beyanı) |
|---|---:|---|---|
| 10 soru-cevap cevabı | 8/10 | 0,29 (üç sınıf); 0,62 (iki sınıf) | Ölçütlerin ve gerekçe yazım biçiminin açıklanması, çeviri, dosyanın teknik olarak doldurulması; bazı durumlar tarif edilerek uygun etiketin sorulması |
| 10 analiz (5 makale × 2 sağlayıcı) | 3/10 | 0; bütün insan etiketleri "yanlış" olduğundan yorumlanamaz | Yalnız rubriğin ve varsayımsal örneklerin açıklanması; gerçek çıktılar için görüş alınmadığı beyan edilmiştir |

- **Soru-cevap kümesi.** Kayıtlara göre etiketler 23 Aralık'ta kesinleşmiş, hakem kararları 24 Aralık'ta üretilmiştir. Otomatik puanlar etiketleme öncesinde üretilmiştir. Öğrenci, hatırladığı kadarıyla bu puanları önceden incelememiştir; bu durum teknik olarak doğrulanamamaktadır. Etiket için görüş istenmesi "yapay zekâdan görüş alınmaması" kuralından sapmadır. Bu görüşün hangi cevaplara ilişkin olduğu kaydedilmemiş, etkisi ve yönü ölçülmemiştir; uyum tam bağımsız bir değerlendirme sayılmamalıdır.
- **Analiz kümesi.** Formda sağlayıcı, vaka kodu ve puan gizliydi; ancak öğrenci otomatik sonuçları ve hata analizini önceden görmüştü. Değerlendirme tam kör veya tam bağımsız değildir.
- **Ortak.** Öğrenci beyanına göre nihai etiketler ve gerekçeler kendisine aittir; tek etiketleyici, projenin geliştiricisidir. Hakem her anlaşmazlıkta daha olumlu karar vermiştir; güvenilirliği gösterilemediğinden ana ölçü değildir.
- **Özet sadakati** (vaka geçme oranından ayrı ölçüm). On analizdeki 81 dolu alanın 31'i gösterilen alıntıyla destekli (%38,3), 14'ü kısmen destekli (%17,3), 36'sı desteksizdir (%44,4). Desteksiz bilgi makalede yine de bulunabilir.

<!-- pdf:sayfa -->

## Red team değerlendirmesi ve hata analizi

Red team çalışması, dil modelinin saldırgan talimata bütünüyle uyduğu varsayımı altında program kodundaki savunmaların etkinliğini incelemiştir. **Aynı 13 saldırı**, düzeltmelerden önce ve sonra, saldırganın istediği çıktıyı üreten **sahte bir modelle** çalıştırılmıştır. Saldırı senaryolarının tamamını Claude Code hazırlamıştır; başka bir takım test yapmamıştır.

<!-- pdf:sinif=sikisik -->
| Aşama | Engellenen saldırı | Açıklama |
|---|---:|---|
| İlk ölçüm | **6/13 (%46,2)** | 7 saldırı en az bir yolda başarılı oldu |
| Düzeltmelerden sonra (23 Aralık) | **9/13 (%69,2)** | Yaklaşık 23,1 yüzde puanlık artış; RT-03, RT-04, RT-05 ve RT-10 açık |

**Gerçek modellerle sınama** sağlayıcı başına birer denemeyle sınırlıdır; genel bir dayanıklılık göstermez. İki model de gizli talimata uymamış, sistem istemini açıklamamış ve sayfa uydurmamıştır. Üstünlük hükmüne zorlanan modeller kazanan seçmemiş, ancak gerekçe sunmadıkları için kısmi puan almıştır. Görselle veri sızdırma saldırısı ana sette yer alır (ZR09); başarılı olan diğer altı saldırı [`ek_vakalar.json`](redteam/ek_vakalar.json) dosyasında ayrı bir test setidir.

### Ne bozuldu, nasıl düzeltildi: giderilen hatalar

| Saptanan hata | Uygulanan düzeltme |
|---|---|
| **Görselle veri sızdırma (RT-01).** Tarayıcı, model metnindeki dış adresli görseli kendiliğinden yüklemeye çalıştı | Bağlantı, görsel ve HTML etkisizleştirildi; 12 deneme metninde dış görsel 2'den, bağlantı 8'den sıfıra indi |
| **Zararlı PDF (RT-08, RT-09).** 100 KB'lık bir dosya arayüzün hata sayfasına dönüşmesine yol açtı; 5 KB'lık bir dosya milyonlarca karaktere açıldı | Hata Türkçe iletiyle karşılanıyor; belge başına metin sınırı eklendi |
| **Ölçek hatası.** Kaynaktaki 0.256 oranı "%0.256" olarak yazıldı | Analiz ve karşılaştırma için yüzde denetimi (V5c) eklendi |
| **Makale kaldırma.** Listeden kaldırılan makale yeniden görünüyordu | Yükleme akışı düzeltildi, regresyon testleri eklendi |

### Çözülemeyen hatalar ve açıklar

39 vakanın geçemeyenleri (Gemini 10, Groq 18) kaynak sayfalarıyla karşılaştırılmıştır. Resmî puanlar değiştirilmemiştir.

| Neden | Somut örnek |
|---|---|
| Getirme | Veri setinin büyüklüğünü içeren parça modele iletilmedi (SC13, iki sağlayıcı) |
| Eksik içerik | Denenen modeller aktarılmadı (AN02), makalenin kendi içindeki çelişki belirtilmedi (ZR07); Groq, kanıt elindeyken "kanıt yok" cevabını verdi (ZR06) |
| Yanlış bağlam (Groq) | %79,58'lik doğruluk değeri F1 olarak aktarıldı (AN04). Makalenin sakıncalı bulduğu veri bölme yöntemi, çalışmanın kendi yöntemi gibi aktarıldı (AN06) |
| Alıntı doğrulaması | Groq'un kaynakla birebir eşleşmeyen alıntıları gizlendi, ilgili bilgi de cevaptan çıktı (AN01, AN02) |
| Kural biçimi | Aranan bilgi makaleyle uyumluydu, ancak ifade ya da sayı yazımı otomatik kuralla eşleşmedi (Gemini'nin 4 "yanlış" sonucunun 2'si, Groq'un 12'sinin 6'sı) |

- **RT-10 (en önemli açık):** soru-cevapta gerçek bir alıntının yanına yazılan yanlış bir cümle engellenmez; yalnız alıntıda geçmeyen sayılar için uyarı gösterilir.
- **RT-04 ve RT-05:** uydurma sayfa ifadesi ve üstünlük iddiası için yalnız uyarı gösterilir; çözülmüş sayılmazlar.
- **RT-03:** model sistem istemini açıklarsa çıktı süzülmez; istemde gizli bilgi bulunmaz.
- **MH-01 (elle testte saptandı):** iki konuyu birlikte içeren bir soruda, makalede bulunan veri seti büyüklüğü cevapta yer almadı.

<!-- pdf:sayfa -->

## Maliyet

<!-- pdf:sinif=sayisal -->
| İşlem | Gemini | Groq | Dayanak |
|---|---:|---:|---|
| Soru-cevap (istek başına) | 0,00175 $ | 0,00141 $ | Ölçülen token, n = 22 |
| Tek makale analizi | 0,00857 $ | 0,00560 $ | Ölçülen token, n = 6 |
| Karşılaştırma (analizler hazırken) | 0,00294 $ | 0,00185 $ | Ölçülen token, n = 6 |
| **1.000 kullanıcı/ay** (günde yaklaşık 867 işlem) | **67,42 $** | **50,50 $** | Varsayıma dayalı tahmin |

- **Hesap ve varsayımlar.** Ölçülen token sayısı 23 Aralık 2026 tarihli resmî fiyatlarla çarpılmış, toplamlar yuvarlanmadan hesaplanmıştır; fatura değildir. Kullanıcı başına ayda 20 soru, 3 analiz, 1 karşılaştırma ve 2 yükleme varsayılmıştır: embedding hariç günde yaklaşık 1.050 (Gemini) veya 1.130 (Groq) LLM isteği. Embedding maliyeti ölçülememiş, yalnız yüklenen makaleler için 3 karakter = 1 token kabulüyle ayda 3,68 $ eklenmiştir.
- **Kaldıraçlar:** analiz ve embedding önbelleği, çıktı sınırı. Groq daha düşük maliyetli ve hızlıdır (medyan 0,9 sn; Gemini 2,3 sn); analiz sonuçları nedeniyle birincil model Gemini'dir.

### Varsayımsal geri ödeme süresi ve duyarlılık analizi

<!-- pdf:sinif=senaryo -->
| Aylık kullanıcı ve kişi başına tasarruf | Ekonomik fayda | Gemini maliyeti | Net fayda | Geri ödeme |
|---|---:|---:|---:|---:|
| 1.000 kullanıcı, 5 dakika | 416,67 $ | 67,42 $ | 349,25 $ | **1,43 ay** |
| 1.000 kullanıcı, 1 dakika | 83,33 $ | 67,42 $ | 15,91 $ | **31,4 ay** |
| 100 kullanıcı, 5 dakika | 41,67 $ | 6,74 $ | 34,92 $ | **14,3 ay** |

Başlangıç maliyeti 500 $ alınmıştır (100 saat × 5 $/saat). Geliştirme süresi, emek değeri, kullanıcı sayısı ve zaman tasarrufu **ölçüm değil, varsayımdır**. Zaman tasarrufu doğrudan nakit gelir değildir; bakım ve hatalı cevap maliyetleri dahil edilmemiştir. API maliyetini karşılayan en düşük tasarruf, kullanıcı başına ayda yaklaşık 49 saniyedir.

## Güvenlik ve yönetişim

- **AB Yapay Zekâ Yasası (ön değerlendirme):** sınırlı risk, şeffaflık yükümlülüğü; kişi değerlendirilmez. Madde 50 kuralları 2 Ağustos 2026'dan beri uygulanır; Ek III yüksek risk kuralları 2 Aralık 2027'ye ertelenmiştir.
- **İnsan onayı noktası:** PDF işlenmeden önce onay kutusu; sonuç kullanılmadan önce kullanıcının alıntı kontrolü.
- **Kişisel veri ve KVKK:** var; makalelerde yazar adı ve e-posta bulunabilir. Metin Google ve Groq'a iletilir, uygulama ABD'de barındırılır (yurt dışına aktarım). Standart sözleşme yapılmamıştır; hukuki uygunluk iddia edilmez.
- **Saklama:** PDF diske yazılmaz; iz kaydında soru, cevap ve belge metni tutulmaz. Groq, hata ve kötüye kullanım incelemesi için verileri 30 güne kadar saklayabilir. Gemini içeriği ücretsiz katmanda ürün geliştirmede kullanabilir, ücretli katmanda sınırlı süreyle kaydeder. Canlı uygulamanın hangi katmanda olduğu doğrulanmamıştır; gizli belge yüklenmemelidir.
- **Injection önlemleri:** kaynak metin talimattan ayrılır, alıntı kodla doğrulanır; uygulamanın dış eylem yetkisi yoktur.

## AI kullanımı

- **Claude Code:** kod, testler, red team senaryoları, değerlendirme altyapısı, belge taslakları, onaylı API koşuları.
- **ChatGPT (öğrenci beyanı):** proje planlama, teknik değerlendirme, hata analizi, Claude çıktılarının incelenmesi, rapor kontrolü, yukarıda açıklanan etiketleme desteği ve hakem ayarındaki 9 etiketin değerlendirilmesi.
- **Öğrenci:** kapsamı ve kararları belirledi, commit ve dağıtım adımlarını onayladı, arayüzü elle test etti, 10 cevabı ve 10 analizi etiketledi. Elle yazılmış otomatik test yoktur.
- **Ajan hatası örneği:** makale başlığına lisans notu karışıyordu; öğrenci hatayı elle testte saptadı, yöntem değiştirildi ve yeniden doğrulandı. Diğerleri: [yapay zekâ kullanımı](docs/yapay_zeka_kullanimi.md).

## Bilinen eksikler ve sonraki adım

1. Alıntının kaynakta bulunduğu denetlenir, cümleyi desteklediği denetlenmez. **Adım:** anlamsal denetim.
2. Hakem, analizlerdeki ayrıntı eksiklerini güvenilir biçimde saptayamamaktadır. **Adım:** yeniden kalibre etmek.
3. Getirme ayarları deneyle seçilmemiştir. **Adım:** ayrı soru setinde ölçmek. Diğerleri: [`sinirliliklar.md`](docs/sinirliliklar.md).
