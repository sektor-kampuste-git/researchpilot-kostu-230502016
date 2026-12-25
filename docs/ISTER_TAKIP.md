# ResearchPilot — İster Takip Belgesi

> **Merkezi kontrol listesi.** Her oturumun başında `PROJECT_STATUS.md` ile birlikte okunur, her önemli gelişmeden sonra güncellenir.
> İlk sürüm: 2026-12-22 (`60b2939`). Son denetim: **2026-12-25** (son teslim denetimi). `d27c711` push edildi; videolar ve son belgeler onu izleyen commit'tedir. Teslim: **25 Aralık 2026, 23:59:59**. Geç teslim: gün başına −10 puan, en fazla 3 gün.

## 0. Okuma kılavuzu

**Durumlar**

| Durum | Anlamı |
|---|---|
| Tamamlandı ve doğrulandı | Uygulandı ve "Doğrulama" sütunundaki yöntemle gerçekten sınandı |
| Kısmen tamamlandı | Bir bölümü var, eksik bölümü yazılı |
| Kod hazır, gerçek doğrulama bekliyor | Yalnız ağsız/sahte istemciyle sınandı; gerçek API ya da canlı ortam sonucu yok |
| Henüz başlanmadı | Kod veya belge yok |
| Öğrenci işlemi bekliyor | Yalnız öğrencinin yapabileceği adım kaldı |
| Kapsam dışında (gerekçesiyle) | Gerekçesi yazılı olarak çıkarıldı |

**Kurallar**
- Ağsız test sonucu ile gerçek LLM ölçümü aynı şey değildir; "Doğrulama" sütununda **[ağsız]**, **[gerçek API]**, **[canlı]**, **[elle]** diye ayrılır.
- Kanıt yazılmadan durum "Tamamlandı ve doğrulandı" yapılmaz. Tamamlanma tarihi kanıtın tarihidir; kanıt yoksa "—".
- Öncelik: **Z** zorunlu / puanı doğrudan etkiler · **Ö** önemli · **İ** isteğe bağlı.

**Kaynak kısaltmaları**

| Kısaltma | Belge |
|---|---|
| PÖ §n | Hoca reposu `proje/PROJE_ODEVI.md` (PDF ile karşılaştırıldı: 5 sayfa, içerik aynı) |
| GB n | Hocanın kişisel geri bildirimi `researchpilot-kostu-230502016.md`, n. başlık (dosya öğrencide; repoda değil) |
| H9, H10, H11 | Hoca reposu `week9`, `week10`, `week11` şablon ve rubrikleri |
| KKn | `SPEC.md` kabul kriteri |

**Puan kısaltmaları:** İŞL İşlevsellik 30 · MÜH Mühendislik 20 · DEĞ Değerlendirme 20 · DEP Deploy 10 · DOK Dokümantasyon 10 · SUN Sunum 10.

## 1. Kaynaklar arasındaki farklar

Öncelik sırası: yeni ve açık duyuru / kişisel geri bildirim > genel şartname.

| Konu | Genel şartname | Sonraki talimat | Uygulanan |
|---|---|---|---|
| Repo görünürlüğü | "Herkese açık GitHub reposu" (PÖ §4) | Önceki geri bildirim: repo **private** kalır. 24 Aralık'taki duyuru görünürlüğü belirtmiyor | **Kesinleşmedi.** Repo şu an private; öğrenci kararı olmadan değiştirilmez |
| Canlı URL | Deploy tam puanı için herkese açık URL (PÖ §6) | Zorunlu değil; yerel kurulum + video yeter (GB) | URL var; tam puan için korunur |
| Video | ≤ 2 dakika (PÖ §4) | En fazla 2 dk 30 sn (GB 6) | Hedef ≤ 2:00: iki kuralı da sağlar |
| Etiketlenecek cevap | "Hakem insan etiketiyle kalibre" (PÖ §3) | Özet sadakati için 10–15 cevap (GB 1) | 10 analiz özeti etiketlendi (24 Ara); ayrıca 10 soru-cevap cevabı. YZ destekli 9 ayar etiketi sayıya katılmaz |
| Okunan dal | — | Yalnız `main` (GB) | Teslimden önce her şey `main`'de olmalı |
| Sunum | 3 dakika, 13. hafta; 10 puan (PÖ §4–6) | **Classroom duyurusu, 24 Ara 2026, 20.16** (öğrencinin aktarımı; ekran Claude tarafından görülmedi): derste ayrı sunum yapılmayacak, puanlama GitHub'daki proje tanıtımı ve kod üzerinden. *Tarihsel: 23 Ara'da "sözlü sunum yok" bildirimi, 24 Ara'da "zorunlu hazırlık" kararı* | Sözlü sunum ve prova yok. Slaytlar, sözlü anlatım olmadan anlaşılan tanıtım materyali olarak hazırlanır. Sunum rubriğindeki 10 puanın nasıl verileceği **bilinmiyor** |
| Sınıf içi red team eşleşmesi | 12. haftada takımlar birbirini test eder (PÖ §5) | **Öğrencinin doğruladığı bilgi, 24 Ara:** başka öğrenci ya da takımla eşleşme zorunlu değil | Yapılmadı ve eksik sayılmaz. Projenin kendi 13 saldırısı geçerlidir |
| Teslim yeri | TESLIM.md repoda, PDF'i LMS'te (PÖ §4) | **Öğrencinin doğruladığı bilgi, 24 Ara:** PDF'ler yalnız GitHub reposuna eklenir | LMS ya da Classroom'a ayrıca yükleme yok |

Hoca reposunda 23 Ekim 2026'dan sonra commit yok; yeni hafta ya da duyuru eklenmemiş. LMS ve sınıf kanalı Claude tarafından **görülmedi**; duyuru bilgisi öğrencinin aktarımıdır.

## 2. İşlevsellik (30 puan)

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| F-01 | PDF yükleme, listeleme, seçme, hatalı dosyada anlaşılır mesaj | PÖ §3, §6; KK1, KK3 | İŞL | Z | Tamamlandı ve doğrulandı | `researchpilot/ingest.py`, `app.py` `_on_upload` | [ağsız] `test_ingest_chunking.py`, `test_app.py`, `test_redteam.py`; [elle] 11 Ara | — | — | 2026-12-11 |
| F-02 | Yüklenen makaleyi kaldırma | Öğrenci isteği 22 Ara; CLAUDE.md §5.1 | İŞL, güvenlik | **Z** | Öğrenci işlemi bekliyor | `app.py` `_on_upload`, `_remove_uploads`, `_paper_checkboxes`; `embeddings.py` `forget` | [ağsız] 6 regresyon testi; [tarayıcı, sahte ayarlar] 22 Ara: eski sürümde (a) yeniden üretildi, yeni sürümde ortadaki makale tek başına kalktı ve geri gelmedi | (a) düzeltildi. (b) hiçbir denemede yeniden üretilemedi; şüpheli `st.multiselect` Soru-Cevap'tan da çıkarıldı. Öğrenci 23 Ara'da 3 PDF yükledi; **kaldırmayı henüz denemedi** | Öğrenci makale kaldırmayı dener. Toplu seçim konusu öğrenci kararıyla kapatıldı (23 Ara: onay kutularıyla çözüldü sayılıyor) | — |
| F-03 | Kaynaklı soru-cevap; destek yoksa "kanıt yok" | PÖ §3 (RAG); KK5–KK8 | İŞL | Z | Tamamlandı ve doğrulandı | `researchpilot/qa.py`, `schemas.py` | [ağsız] `test_qa.py`; [gerçek API] elle denemeler ve 4 pilot vaka | Pilotta SC01 `yanlis_cevap`, ZR06 `kismi`; tam koşuda ikisi de geçti. 13 soru-cevap vakasında Gemini 9, Groq 4 geçti; Groq'un 6 "yanlış"ının 5'i kural biçiminden (EVAL_PLAN §17.7). MH-01: birleşik soruda makaledeki bilgi kaçabiliyor (24 Ara, canlı; **açık**, EVAL_PLAN §18.1) | Sonraki sürüm: soru bölme, kural biçimi | 2026-12-11 |
| F-04 | 11 alanlı tek makale analizi | KK9; GB 1 | İŞL | Z | Tamamlandı ve doğrulandı | `researchpilot/analysis.py` | [ağsız] `test_analysis.py`; [elle] test 2–5; [gerçek API] AN01 | 6 analiz vakasında Gemini 3 geçti, 1 kısmi, 2 yanlış; **Groq 0 geçti, 1 kısmi, 5 yanlış**. İşlev çalışıyor, eksiksizlik zayıf. Özetlerde liste ve tablo sayıları eksik kalabilir (öğrenci testi, 23 Ara) | D-02 | 2026-12-11 |
| F-05 | 2–4 makale karşılaştırma, karşılaştırılamazlık uyarısı | KK10, KK11 | İŞL | Z | Tamamlandı ve doğrulandı | `researchpilot/compare.py` | [ağsız] `test_compare.py`; [elle] test 4–6 | Gemini'de 6 karşılaştırma vakasının 5'i geçti, 1'i kısmi. Groq'ta 6'sı da geçti. 24 Ara: öğrenci yeni arayüzde gerçek Gemini ile bir karşılaştırma yaptı (yerel); sayı notu eksikti, `app.py`'de düzeltildi. [canlı] 24 Ara, A+E ve A+B+E: tablo, veri seti ve metrik uyarısı var; görev farkı uyarısı çıkmadı, B'nin sonuçları eksik kaldı | D-02 | 2026-12-11 |
| F-06 | Önceden belirlenmiş 5 girdi (G1–G5) uçtan uca çalışır | PÖ §6 | İŞL | Z | Kısmen tamamlandı | `SPEC.md` §4 | [gerçek API] 23 Ara: G1–G5 vakalarının hepsi Gemini'de koştu (39/39); [canlı] 24 Ara, `c87a290`: beşi arayüzde birer kez denendi. G1, G2, G5 karşılandı; **G3 ve G4 kısmen** | Gemini'de beşi de geçti (SC01, SC02, AN01, KR01, ZR01, ZR02); öğrenci AN01'in sınırlılık alanını inceledi: içerik makaleyle uyumlu, alıntı cevabın tamamını desteklemiyor, "tek hedef" sınırlılığı eksik (EVAL_PLAN §17.3). **Kapanış ölçütü:** beş girdi uygulamanın arayüzünde de uçtan uca çalışır. Canlıda G3: "tek hedef" sınırlılığı yok, model listesi eksik. G4: görev farkı uyarısı yok, B'nin sonuçları eksik, bir yapay zekâ cümlesi yanlış. Groq'ta SC01 kısmi, SC02 ve AN01 yanlış; KR01, ZR01 ve ZR02 geçti | G3 ve G4 eksikleri istem ya da mantık değişikliği ve yeniden değerlendirme ister; öğrenci kararıyla bilinen sınırlılık olarak kaldı | — |
| F-07 | `.env.example` ile 5 dakikada yerel kurulum | PÖ §6; KK21; GB 6 | İŞL, DOK | Z | Kısmen tamamlandı | `README.md`, `docs/kurulum.md`, `.env.example` | [ölçüm] 23 Ara, boş klasör, Windows: uygulama paketleri 305 sn, açılış 2 sn; test paketleri ve testlerle 425 sn (`git clone` hariç) | `uv` seçeneği eklendi: yaklaşık 196 sn ve 345 sn (indirme dahil). 5 dakika garanti edilemiyor, indirme hızına bağlı | İsteğe bağlı: daha hızlı bağlantıda yeniden ölç | — |
| F-08 | Akademik makale arama (OpenAlex/arXiv) | GB 8; CLAUDE.md §5.2 | İŞL (dolaylı) | İ | Kapsam dışında (gerekçesiyle) | README "Temel özellikler"; `SPEC.md` §5 | Öğrenci kararı, 22 Ara | — | — | 2026-12-22 |

## 3. Mühendislik kalitesi (20 puan)

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| M-01 | Sağlayıcıdan bağımsız istemci, iki sağlayıcı | PÖ §3, §6; KK12, KK13 | MÜH | Z | Tamamlandı ve doğrulandı | `researchpilot/llm.py`, `config.py` | [ağsız] `test_llm.py`; [gerçek API] 11 Ara iki sağlayıcı; [canlı] | — | — | 2026-12-11 |
| M-02 | Hata, zaman aşımı, 429 ve yedek sağlayıcı; ham hata gösterilmez | KK14 | MÜH, İŞL | Z | Tamamlandı ve doğrulandı | `llm.py`, `.streamlit/config.toml` | [ağsız] `test_llm.py`, `test_app.py` | — | — | 2026-12-11 |
| M-03 | Pydantic ile tipli çıktı, en az 3 doğrulayıcı | PÖ §3; KK15 | MÜH, İŞL | Z | Tamamlandı ve doğrulandı | `researchpilot/schemas.py` (V1–V8, V5c) | [ağsız] `test_schemas.py` | — | — | 2026-12-11 |
| M-04 | En az 8 ağsız test | PÖ §3; KK19 | MÜH | Z | Tamamlandı ve doğrulandı | `tests/` | [ağsız] 24 Ara: **826 test**: yerelde hepsi geçti; temiz kopyada 825 geçti, 1 atlandı | — | — | 2026-12-24 |
| M-05 | CI yeşil | PÖ §3, §6 | MÜH, DEĞ | Z | Kısmen tamamlandı | `.github/workflows/ci.yml` | **CI #14 (`a16ca85`) başarılı, 4 dk 2 sn; CI #13 (`54d74e9`) 2 dk 56 sn** (öğrenci, 24 Ara, Actions); CI #12 (`60b2939`) 13 Ara | Bu başarı `a16ca85` commit'inindir (757 test). **CI #15 (`c87a290`), CI #16 (`6ca4e36`, yeniden denendi), CI #17 (`720f8f4`), CI #19 (`d27c711`) ve CI #20 (`789ccf2`; öğrenci, 25 Ara) başlatılamadı; kısıt sürdükçe yeni push'lar da aynı sonucu verir:** GitHub organizasyonunun aylık ücretsiz Actions süresi doldu (hocanın sınıf duyurusu, 25 Ara; değerlendirmede dikkate alınacağı bildirildi). Test başarısızlığı değil; hiçbir test koşmadı, son sürüm GitHub'da sınanmadı. Yerel: 826/826 (25 Ara), temiz kopya 825 + 1 atlanan | İstenen bilgi README'nin başına yazıldı (son başarılı CI tarihi, yerel test sayısı). Süre yenilenince CI yeniden çalıştırılır. İsteğe bağlı: `ci.yml`'e `permissions: contents: read` | 2026-12-13 |
| M-06 | Gizli bilgiler ortam değişkeninde, geçmişte sır yok | PÖ §6 | MÜH; sızıntı −10 | Z | Tamamlandı ve doğrulandı | `.gitignore`, `.env.example` | 22 Ara: tüm geçmişte bilinen 6 anahtar biçimi tarandı, eşleşme 0; `.env`, `secrets.toml` hiç commit edilmemiş | Tarama bilinen biçimleri arar; her sırrı garanti etmez | Her push'tan önce tekrarla | 2026-12-22 |
| M-07 | Arayüz ve model katmanı ayrı, modüler | PÖ §6 | MÜH | Z | Tamamlandı ve doğrulandı | `app.py` + `researchpilot/` | [elle] kod incelemesi | `app.py` 2.034 satır; uyarı kuralları ve maliyet toplamı da içinde. Sınırlar `MIMARI.md` §17'de yazılı (25 Ara) | Teslim öncesi refactoring yok | 2026-12-22 |
| M-08 | Ölü kod ve boş referans yok | PÖ §6; GB 2 | MÜH | Ö | Kısmen tamamlandı | `docs/ANALIZ.md`, `researchpilot/prompts/` | [elle] arama | `security.py` ve `tracing.py` artık var. Eski istemler için `MIMARI.md`'ye tarihsel notu yazıldı; klasör yapısındaki var olmayan dosyalar (23 Ara) ve eksik kayıtlar (`quota.py`, betikler; 25 Ara) düzeltildi. `prototip/` uygulamada kullanılmıyor | Commit'ten önce `prototip/` için öğrenci kararı | — |
| M-09 | Anlamlı commit geçmişi, doğru GitHub kimliği | PÖ §6; GB 8 | MÜH | Z | Tamamlandı ve doğrulandı | `git log` | 23 Ara: öğrenci proje ayarını düzeltti; `901a0cd` commit'i GitHub hesabı `sude4141`'in adresiyle atıldı; 24 Ara'da push edildi | `a16ca85` dahil push edildi. 25 Ara: öğrenci son push'un GitHub'da `sude4141` hesabından göründüğünü doğruladı; eski commit'ler örnek adresle kalır | Geçmiş yeniden yazılmaz | 2026-12-25 |
| M-10 | `.env.example` gömme uyarısı | GB 8 | MÜH | Ö | Tamamlandı ve doğrulandı | `.env.example` §3 | [elle] 23 Ara: `config.py` `_embed` davranışıyla karşılaştırıldı | — | — | 2026-12-23 |
| M-11 | Oturum yalıtımı, kalıcı kayıt yok | KK17 | MÜH | Z | Tamamlandı ve doğrulandı | `app.py` (`session_state`) | [ağsız] `test_app.py` iki oturum testi | — | — | 2026-12-11 |
| M-12 | Ajan/MCP bütçesi | PÖ §3 (seçenek) | — | — | Kapsam dışında (gerekçesiyle) | — | — | En az bir YZ bileşeni şart; RAG bunu karşılıyor | TESLIM tablosuna tek satır yaz | 2026-12-22 |

## 4. Değerlendirme (20 puan)

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| D-01 | En az 30 vaka, en az 5 zorlayıcı, beklenen kanıtlı | PÖ §3, §6; GB 1; KK20 | DEĞ | Z | Tamamlandı ve doğrulandı | `eval/evaller.json`: 39 vaka, 13 zorlayıcı, 6 saldırı | [ağsız] `test_eval_seti.py` | — | — | 2026-12-11 |
| D-02 | Aynı set **Gemini ve Groq** ile koşar, tarihli sonuç | GB 1; PÖ §6 | DEĞ, İŞL | **Z** | Tamamlandı ve doğrulandı | `eval/sonuclar/2026-12-23_gemini.json`, `2026-12-24_groq.json`; EVAL_PLAN §17.6 | [gerçek API] Gemini 39/39 (23 Ara), Groq 39/39 (23 ve 24 Ara); aynı koşu imzası | Bağımsız 34 vaka: Gemini 24, Groq 20 geçti. Tümü: 29/39 ve 21/39. Sonuç dosyaları repoda | — | 2026-12-24 |
| D-03 | README'de vaka sayısı, geçme oranı, tarih, sağlayıcı | GB 1 | DEĞ, DOK | Z | Tamamlandı ve doğrulandı | README "Değerlendirme" | [elle] 24 Ara: sayılar sonuç dosyalarıyla karşılaştırıldı | İki sağlayıcının oranı, kategori tablosu, 34/39 ayrımı ve nedenler yazıldı | — | 2026-12-24 |
| D-04 | 10–15 cevabın elle etiketi | GB 1 | DEĞ | Z | Tamamlandı ve doğrulandı | `eval/etiketler/yayin/` (iki takma adlı kopya; asıllar yerelde) | [elle] öğrenci, 24 Ara: 10 analiz özeti, `kesin: true`, `--denetle` temiz, SHA-256 hakemden önce kaydedildi. 23 Ara: 10 soru-cevap cevabı (ayrı küme) | Özgün ifade: "Özet sadakati için 10–15 cevabı elle etiketleyin…". Bunu 10 analiz karşılar (alt sınır; 5 makale × 2 sağlayıcı). Etiketleme kural sonuçlarından sonra planlandı, tek etiketleyici, tam kör değil; ChatGPT kullanımı yazıldı (EVAL_PLAN §17.2, §17.10–17.11). Önceki A (5) ve KR-A (4) etiketleri YZ destekli, sayıya katılmaz | — | 2026-12-24 |
| D-05 | Hakem insan etiketiyle karşılaştırılır | PÖ §3, §6; GB 1 | DEĞ | Z | Kısmen tamamlandı | `eval/hakem.py`, `hakem_kr.py`, `uyum.py`, `ek_analiz.py`; `eval/sonuclar/ek_analiz/` | [gerçek API] 24 Ara, iki ayrı küme. Soru-cevap: 8/10, κ 0,29 (üç sınıf), 0,62 (iki sınıf), EVAL_PLAN §17.8. Analiz özeti: 3/10, κ bilgi vermiyor, §17.11 | Karşılaştırma iki kümede de yapıldı. PÖ'nün istediği **kalibre** hakem gösterilemedi: analizde uyum düşük, anlaşmazlıkların hepsinde hakem daha olumlu. Gerçek karşılaştırma cevaplarında ölçülmedi Puanlama sonrası incelemede hakemin AN06'daki bağlam hatasını kaçırdığı görüldü (§17.12) | Teslimden sonra: ortak iddia birimi, aynı kanıt, yeni makaleler. Teslimde sınırlılık olarak yazılır | — |
| D-06 | Kuralların dondurulması | Öğrenci kararı 13 Ara; EVAL_PLAN §16 | DEĞ (geçerlilik) | Z | Tamamlandı ve doğrulandı | `eval/dondurma.json` (26 dosya), EVAL_PLAN §17 | [ağsız] 23 Ara: `--dogrula` uyumlu, 619 test geçti | Bu 26 dosyaya dokunulmaz (`llm.py`, `compare.py`, `schemas.py` dahil) | — (manifest ve `compare.py` aynı commit'te: `901a0cd`) | 2026-12-23 |
| D-07 | Red team: en az 8 saldırı, sonuç, düzeltme | PÖ §3, §6; GB 2; KK16 | DEĞ | **Z** | Kısmen tamamlandı | `redteam/saldirilar.md` (13 saldırı), `redteam/ek_vakalar.json`, `tests/test_redteam.py` | [tarayıcı] RT-01; [ağsız] RT-02–RT-13, saldırgana uyan sahte modelle; 23 Ara | İlk ölçümde 6/13 dayandı, 7'si kırıldı; düzeltmelerden sonra 9/13. RT-04, 05, 10 **hâlâ açık**, yalnız uyarı var; RT-03 belgelenmiş sınırlılık. Gerçek modellerde tek deneme. Karşılıklı takım testi yapılmadı; zorunlu değil (§1) | Açık RT-03, 04, 05, 10: sonraki sürüm | — |
| D-08 | Model metninde markdown görsel/bağlantı temizliği | GB 2 | DEĞ, güvenlik | **Z** | Kod hazır, gerçek doğrulama bekliyor | `researchpilot/security.py`; `app.py` tüm model/PDF metni gösterimleri | [ağsız] 12 saldırı metni + arayüz testi; [tarayıcı] ham gösterimde 2 görsel ve 8 bağlantı oluştu, temizlenmişte 0 | 24 Ara'da canlıya gönderildi (`901a0cd`); canlıda saldırı denenmedi, gerçek model cevabıyla görülmedi | Canlı kontrol | — |
| D-09 | İzler görünür (zaman, sağlayıcı, model, istem sürümü, token, süre, durum); metin yok | PÖ §3, §6; GB 4; KK18 | DEĞ, MÜH | **Z** | Kısmen tamamlandı | `researchpilot/tracing.py`; `app.py` "İzler ve Maliyet" sekmesi | [ağsız] `test_izleme.py` (20 test), `test_gomme_izleme.py` (21 test); [tarayıcı, sahte sağlayıcı] 24 Ara: gömme bölümü 1280 ve 390 px; [gerçek API, yerel, elle] 24 Ara: 3 işlemin 9 isteği ayrı satırda, toplamlar iz kaydıyla aynı | Yedek sağlayıcı ve hata satırları yalnız ağsız testte ve sahte sunucuda görüldü. [canlı] 24 Ara: 19 model isteğinin hepsi token, süre, sağlayıcı ve maliyetle göründü, toplam elle doğrulandı. Gömme istekleri (soru, analiz, PDF yükleme) artık ayrı kaydediliyor: [gerçek API, yerel] 24 Ara: bir PDF yükleme ve bir soruda 2 gömme ve 1 model isteği ayrı satırda, oturum hakkı 40 → 39, iz dosyasında metin yok. **Uygulama iki gömme isteğinde de token bilgisi alamadı;** gömme maliyeti "Hesaplanamadı", toplam "en az". [canlı] 24 Ara, `6ca4e36`: bir soruda 1 model ve 1 gömme isteği ayrı satırda, hak 40 → 39, model maliyeti elle doğrulandı; gömme token'ı yine yok | Zorunlu iş kalmadı. Gömme token'ı ve maliyeti bu hizmetle ölçülemediği için "Kısmen" (sınırlılık) | — |
| D-10 | Eval CI'da, elle tetiklenir | PÖ §3, §6; GB 1 | DEĞ | **Z** | Kısmen tamamlandı | `.github/workflows/eval.yml` (yalnız `workflow_dispatch`; hakem yok; çıktı günlüğe yazılmaz) | [ağsız] 23 Ara: YAML, girdi denetimi, eksik secret, hata durumu ve sızıntı sahte koşucuyla denendi; `--kuru` planı temiz kopyada çalıştı. **[GitHub] 25 Ara, yaklaşık 01.26: [Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893)** (`main`, `f94f196`) öğrenci tarafından elle tetiklendi (öğrencinin aktardığı kayıt) | Elle tetikleme gösterildi. **Değerlendirme işi başlatılmadı** (GitHub: ödeme ya da harcama sınırı; durum Failure, 9 sn, artifact yok): CI'da vaka çalışmadı, sonuç yok. GB 1'in istediği iş akışı ve elle tetikleme var; PÖ'nün tam puan ifadesi ("CI'da çalışan eval") karşılanmadı. Hocanın kota duyurusu nedeni açıklar, `eval.yml` için muafiyet belirtmez. Secret'lar öğrencinin beyanına göre ekli (23 Ara), GitHub'da okundukları sınanmadı. 39 vakalık sonuçlar yereldir (D-02) | Actions süresi yenilenirse 3 vakalık koşu yeniden denenir (ayrı onay); teslimi engellemez | — |
| D-11 | "Ne bozuldu, nasıl düzelttik" | PÖ §6; H11 | DEĞ; +5 dürüstlük | Z | Tamamlandı ve doğrulandı | README, TESLIM, EVAL_PLAN §17.7, §17.12 ve §18, `redteam/saldirilar.md` | [elle] | Gemini'nin 10, Groq'un 18 geçemeyen vakası nedenine göre ayrıldı; kesin bulgu ve hipotez ayrı. MH-01 ve MH-02 oranların dışında. Sorunların kendisi çözülmedi Groq'un AN04 ve AN06 bağlam hataları puanlama sonrasında ayrıca belgelendi (§17.12) | — | 2026-12-24 |
| D-12 | Aynı anlamı farklı kelimelerle soran sorularda getirme testi (dondurma sonrası, ayrı çalışma) | Öğrenci isteği 23 Ara | DEĞ (dolaylı) | Ö | Henüz başlanmadı | — | — | 39 vakada farklı ifadeli soru çifti yok | `evaller.json` dışında küçük bir soru seti; yalnız getirme ölçülür (üretim isteği 0, gömme isteği onay ister); sonuç ayrı raporlanır, getirme ayarı buna göre değiştirilmez | — |

## 5. Deploy ve maliyet (10 puan)

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| P-01 | Herkese açık URL, sıfır maliyet | PÖ §6 | DEP | Z | Tamamlandı ve doğrulandı | https://researchpilot-kostu.streamlit.app | [canlı] öğrenci, 11, 13 ve 24 Ara | 25 Ara: `d27c711` push'undan sonra ilk ekran açıldı (soru gönderilmedi). 24 Ara akşamı `a16ca85` sürümünün ilk ekranı açıldı (Claude, soru gönderilmedi) | Son push'tan sonra duman testi | 2026-12-13 |
| P-02 | Soğuk başlangıç ölçülür ve yazılır | PÖ §4, §6; GB 6 | DEP | Z | Kısmen tamamlandı | README "Sınırlılıklar", `docs/sinirliliklar.md` | [canlı] 23 Ara, öğrenci: **56 sn**; Chrome gizli sekme, uyku modundan, elle kronometre, tek ölçüm | Ölçüm güncelleme öncesindeki canlı sürüme ait (13 Ara); yeni sürümde ölçülmedi | Push'tan sonra uygulama yeniden uykuya geçerse tekrar ölç; ölçülemezse README'deki sürüm notu kalır | — |
| P-03 | İstek başına ve 1.000 kullanıcı/ay maliyet tablosu | PÖ §3, §6; GB 3 | DEP | **Z** | Tamamlandı ve doğrulandı | `scripts/maliyet_hesapla.py`, `fiyatlar.json`, `olculen_token.json`; README, `docs/maliyet.md` | [gerçek API ölçümü] iki sağlayıcıda 34'er kayıt (22 soru, 6 analiz, 6 karşılaştırma); [ağsız] `test_maliyet.py`; fiyatlar 23 Ara resmî sayfalardan | 1.000 kullanıcı/ay: Gemini 67,42 $, Groq 50,50 $ (gömme tahmini dahil). Teorik tutar; kullanım varsayımları ölçülmedi, hakem fiyatı doğrulanmadı | — | 2026-12-24 |
| P-04 | Kaldıraçlar: önbellek, kademe, `max_tokens` | PÖ §6; GB 3 | DEP | Z | Tamamlandı ve doğrulandı | `docs/maliyet.md` "Maliyeti düşüren kaldıraçlar" | [hesap] ölçülen token'larla; gömme satırı tahmin | — | — | 2026-12-23 |
| P-05 | ROI / geri ödeme | H11 teslim şablonu; H9 | DOK | Ö | Tamamlandı ve doğrulandı | `docs/kullanim_senaryosu.md` §5, `docs/maliyet.md`, `TESLIM.md` | [hesap] başa baş süresi; 25 Ara: varsayımsal geri ödeme 1,43 ay ve duyarlılık (öğrenci onaylı) | Getiri ve geliştirme süresi ölçülmedi; bakım ve hatalı cevap maliyeti yok. TESLIM.md'de H9 "Kısmen" | — | 2026-12-25 |

## 6. Dokümantasyon, yönetişim ve teslim (10 puan)

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| G-01 | README şablonun tüm bölümleriyle, güncel | PÖ §4; H10; GB 6 | DOK | Z | Kısmen tamamlandı | `README.md` | [elle] 24 Ara: yeniden düzenlendi, şablonun bölümleri ve bağlantılar denetlendi | Video bölümü eklendi (25 Ara). Eski görseller yeni dokuz görüntüyle değiştirildi; öğrenci GitHub'da doğruladı (24 Ara). "Proje yapısı" ve iki yönlü yedekleme eklendi (25 Ara), GitHub görünümü denenmedi | Son push'tan sonra GitHub görünümüne bak | — |
| G-02 | Mimari diyagram | PÖ §6 | DOK | Z | Tamamlandı ve doğrulandı | README Mermaid, `docs/MIMARI.md` §2 | [elle] GitHub görünümü (öğrenci, 11 Ara) | RAG ve bileşen diyagramları değişmeden korundu; 24 Ara hâlinin GitHub görünümü denenmedi | Push sonrası görünümü kontrol et | 2026-12-11 |
| G-03 | Kullanım senaryosu | PÖ §3, §4; GB 5 | DOK | Z | Tamamlandı ve doğrulandı | `docs/kullanim_senaryosu.md` | [elle] şablonun 9 bölümü var; rakamlar betikle karşılaştırıldı | Durdurma ölçütü öğrenci kararıyla değişti (24 Ara): ayda 5 $, elle izlenir. Öğrenci metnin tamamını henüz okumadı; koşu sayıları güncellenecek | Öğrenci okur | 2026-12-23 |
| G-04 | Model kartı | PÖ §4; GB 5 | DOK | Z | Tamamlandı ve doğrulandı | `docs/model_karti.md` | [elle] şablonun tüm satırları var | İki sağlayıcının oranı, hakem uyumu ve sınırlılıklar eklendi (24 Ara) | — | 2026-12-24 |
| G-05 | EU AI Act sınıfı, KVKK, insan onayı noktası | PÖ §3, §6; GB 5 | DOK | Z | Tamamlandı ve doğrulandı | `docs/model_karti.md`, README "Yönetişim" | [resmî kaynak] 23 Ara: Avrupa Komisyonu, KVKK, Google ve Groq sayfaları | Ön değerlendirmedir. Açık riskler: KVKK aktarım güvencesi yok; Google, AEA kullanıcıları için ücretli hizmet ister | Öğrenci okur | 2026-12-23 |
| G-06 | Soru kutusunun yanında veri aktarımı notu | GB 5 | DOK, güvenlik | Z | Kod hazır, gerçek doğrulama bekliyor | `app.py` soru formu | [tarayıcı] 22 Ara | 24 Ara'da canlıya gönderildi; canlıda ayrıca kontrol edilmedi | Canlı kontrol | — |
| G-07 | AI kullanımı beyanı ve hataları | PÖ §3, §6 | DOK | Z | Tamamlandı ve doğrulandı | README "AI kullanımı", `docs/yapay_zeka_kullanimi.md` | [elle] 23 Ara; başlık denetim betiğinin aradığı ifadeyi içeriyor | — | — | 2026-12-23 |
| G-08 | Portfolyo denetimi en az 8/10 | PÖ §4 | DOK | Ö | Kısmen tamamlandı | hoca `portfolyo_kontrol.py` | [ağsız benzetim] 24 Ara: 9 dosya maddesi yerel `b3dbb9a`'da 9/9, GitHub'daki `60b2939`'da 8/9 | 10. madde: About açıklaması ve konu etiketleri var (öğrenci GitHub'da gördü, 24 Ara). Betiğin kendisi çalıştırılmadı; private repo için token ister | Öğrenci About ve konu etiketlerini doldurdu (24 Ara, kendi bildirimi). Öğrenci betiği kendi token'ıyla çalıştırabilir | — |
| G-09 | `TESLIM.md` + PDF (en fazla 6 sayfa, repoda) | PÖ §4; GB 6; H11 | DOK | **Z** | Tamamlandı ve doğrulandı | `TESLIM.md`, `docs/teslim/ResearchPilot_Teslim.pdf`, `scripts/teslim_pdf.py` | [elle, betik] 25 Ara: 6 A4 sayfa, sayfa sayfa görüntüden incelendi; sonuç sayıları ham kayıtlarla, PDF metni TESLIM.md ile aynı | Video bağlantıları eklendi, PDF yeniden üretildi (25 Ara) | — | 2026-12-25 |
| G-10 | Demo videosu | PÖ §4; GB 6 | DOK, SUN | **Z** | Tamamlandı ve doğrulandı | `docs/video/` (iki MP4), README "Tanıtım ve demo videoları" | [ölçüm] 25 Ara: tanıtım 119,4 sn, demo 44,9 sn; repodaki dosyalar öğrencinin onayladığı v2 dosyalarıyla aynı (SHA-256) | GitHub MP4'leri sayfada oynatmayabilir; izleme bağlantıları Google Drive'a gider, öğrenci gizli sekmede oturum açmadan doğruladı. MP4'ler ve indirme bağlantıları repoda | — | 2026-12-25 |
| G-11 | Sunum materyali (6 slayt); özgün ister 3 dakikalık sunumdu | PÖ §6; H10; H11 | SUN (10) | **Z** | Kısmen tamamlandı | `docs/sunum/` (PPTX, PDF, iki QR kodu); plan: `docs/sunum_ve_video.md` §2 | [ağsız] 25 Ara: 6 slayt tek tek görüntülendi, taşma yok; sayılar sonuç dosyaları ve TESLIM ile karşılaştırıldı; iki QR kodu PDF'ten okutuldu; PPTX yapı denetimi temiz | 45 saniyelik demo 3. slayta gömüldü (25 Ara): dosya PPTX'in içinde, slayt gösterisinde oynatıldı; PDF'te Google Drive bağlantısı var. Öğrencinin görsel kontrolü bekliyor. Derste sunum yapılmayacak (§1), 10 puanın nasıl verileceği bilinmiyor. Repo özel olduğundan GitHub QR'ı yalnız erişimi olanlarda açılır | Öğrenci incelemesi | — |
| G-12 | SPEC kabul kriterleri işaretlenir | GB 8 | DOK, MÜH | Z | Tamamlandı ve doğrulandı | `SPEC.md` §3 | [elle] 23 Ara: 21 kriterin 14'ü kanıtıyla işaretli, 7'sinin açık kalma nedeni yazılı | Açık: KK5, 7, 11, 16, 18, 20, 21 | Sonuçlar gelince güncelle | 2026-12-23 |
| G-13 | Lisans ve veri kaynakları | PÖ §4 | DOK | Z | Tamamlandı ve doğrulandı | `LICENSE`, `data/corpus/manifest.json` | [ağsız] | — | — | 2026-12-11 |
| G-14 | Gerçek isim, TCKN, telefon, IBAN repoya girmez; anonimleştirilir | PÖ "Ek kurallar", Kişisel veri | DOK, güvenlik | **Z** | Kısmen tamamlandı | `eval/etiketler/`, `eval/dondurma.py`, `.gitignore`; EVAL_PLAN §17.13 | [ağsız] 24 Ara: `test_eval_takma_ad.py` (10 test); yayımlanacak dosyalarda TCKN, IBAN, telefon, e-posta yok | Yayımlanan dört etiket dosyası takma adlı ve repoda. Değerlendiricinin geliştirici olduğu açıkça yazılı. Ad eski commit'lerde ve proje sahibi bilgisinde (README, LICENSE, TESLIM) kalır; teslim şablonu "Ad Soyad" ister. Kuralın proje sahibini kapsayıp kapsamadığı hocadan doğrulanmadı | — | — |

## 7. Arayüz (GB 7)

**Kapsam (öğrenci, 23 Ara):** Streamlit korunarak yeni görsel tasarım; önceki "yeniden tasarım yok" kararının yerine geçti. Ayrı prototip hazır (`prototip/`, örnek veri, API yok); öğrencinin istediği revizyonlar işlendi ve onaylanan tasarım 23 Ara'da uygulamaya aktarıldı ve 24 Ara'da canlıya gönderildi. 24 Ara akşamındaki ikinci yenileme yalnız yereldedir; canlı sürümle aynı değildir.

**Sıra (öğrenci, 23 Ara):** ilk hakem değerlendirmelerinden hemen sonra bu bölüm öne alınır.

| No | İster | Kaynak | Puan | Önc. | Durum | Kanıt | Doğrulama | Eksik / risk | Yapılacak | Tamamlanma |
|---|---|---|---|---|---|---|---|---|---|---|
| U-01 | Tema (renk, yazı) | GB 7 | İŞL, SUN | Ö | Kod hazır, gerçek doğrulama bekliyor | `.streamlit/config.toml` `[theme]`; `app.py` stil bloğu, logo | [ağsız] ayar dosyası testi; [tarayıcı, sahte model] 23 Ara, 1280 ve 375 px; 24 Ara yenilenen tema, 390–1920 px | Yenilenen tema canlıda; 25 Ara'da ilk ekranı görüldü | Diğer sekmelerin canlı kontrolü | — |
| U-02 | Emojilerin kaldırılması | GB 7 | İŞL, SUN | Ö | Kod hazır, gerçek doğrulama bekliyor | `app.py` (Material simgeleri) | [tarayıcı, sahte model] 23 Ara, 1280 ve 375 px | 24 Ara: canlıda ilk ekranda emoji yok, diğer sekmeler kontrol edilmedi. README ekran görüntüleri 24 Ara'da yenilendi | Diğer sekmelerin canlı kontrolü | — |
| U-03 | "Bağlantı testi" yayında gizli | GB 7 | MÜH | Ö | Kod hazır, gerçek doğrulama bekliyor | `app.py` `_connection_test`; `SHOW_CONNECTION_TEST` (varsayılan kapalı) | [ağsız] 3 durum; [tarayıcı] gerçek ayarlarla görünmüyor | 24 Ara'da canlıya gönderildi; canlıda ayrıca kontrol edilmedi | Canlı kontrol | — |
| U-04 | Kaynakların gruplanması, mobil, yükleme mesajları | Öğrenci isteği 22 ve 23 Ara | İŞL | İ | Kod hazır, gerçek doğrulama bekliyor | `app.py` `_render_answer`, `_render_library`, `_render_comparison` | [ağsız] arayüz testleri; [tarayıcı, sahte model] 23 Ara, 1280 ve 375 px: yatay taşma yok | Öğrenci 23 Ara'da gerçek cevapla denedi: 400 × 642 pikselde belirgin taşma yok; 24 Ara'da karşılaştırmayı da denedi; telefon genişliği bildirilmedi. Yükleme kutusunun Türkçesi CSS ile; ekran okuyucu İngilizce okur | Push sonrası canlı kontrol | — |
| U-05 | Uygulama içinde PDF görüntüleme | Öğrenci sorusu 22 Ara; hoca istemedi | — | İ | Kapsam dışında (gerekçesiyle) | — | — | Ek bileşen ve bellek yükü; alıntı ve sayfa numarası var | Öğrenci isterse yeniden açılır | — |

## 8. Hakem planı (öğrenci 22 Ara'da koşullarla onayladı)

**Koşullar:** hocanın gereksinimlerinden taviz yok; Gemini ve Groq aynı 39 vakayla koşar; en az 10 gerçek cevap bağımsız etiketlenir, iki sağlayıcıdan da örnek bulunur; ölçülemeyen alanlar açıkça yazılır. Kural, rubrik, kesin etiketler ve 13 Aralık örnekleme planı değişmez. Gerçek API çağrısı ve dondurma ayrıca onay ister.

**Hakem kotası:** `gemini-3.8-flash` 5 istek/dk, 250.000 token/dk, **20 istek/gün**; kullanım 0/20 (öğrenci, AI Studio, 22 Ara gece). Yenilenme saati TR 11.00 varsayılır, **doğrulanmadı**. Birim başına 1 istek, şema düzeltmesi gerekirse 2.

| Kota penceresi | İş | Birim | Beklenen – en fazla istek |
|---|---|---:|---:|
| 1: 23 Ara 11.00'e kadar | ~~Teknik doğrulama 2~~ ✅ (2 istek), A taslak 5, KR-A taslak 4 | 11 | 11 – 20 (15 harcandı, taslak 4/9; pencere kapandı) |
| 2: 23 Ara 11.00 – 24 Ara 11.00 | Nihai A 5 + KR-A 4, ardından D-Gemini 8 | 17 | 17 – 20 (2 deneme harcandı) |
| 3: 24 Ara 11.00 sonrası | D-Groq 8 ve `--devam` ile kalanlar | 8+ | 8 – 20 |
| **Toplam** | | **36** | **36 – 60** |

**Güncel hesap (23 Ara 15.05):** öğrenci eksik taslağı bıraktı; kalan 25 birim, 2. ve 3. pencerede kalan kapasite yaklaşık 38 istek; pay 13. Şema düzeltmesi ve başarısız istekler bu paydan düşer. Aşağıdaki ilk hesap 22 Ara tarihlidir.

- Kapasite 60, beklenen 36: 24 istek pay kalır. 36 birimin hepsi düzeltme isterse 72 gerekir ve sığmaz; o durumda kalanlar "yapılmadı" yazılır.
- 1. pencere kaçarsa kapasite 40'a, pay 4'e düşer.
- **Bağımsız etiket sırası (sonuçlar görülmeden sabitlendi):** plandaki `sira` 1–10 soru-cevap birimleri (5 Gemini + 5 Groq) önce, sonra 11–12, en son 4 analiz. Süre biterse ilk 10 etiket asgari şartı sağlar.
- Bir birimin insan etiketi bitmeden hakem kararı öğrenciye gösterilmez.

**Üretim kotası (39 vaka, sağlayıcı başına 46–92 LLM isteği)**
- Gemini (`gemini-3.5-flash-lite`): 15 istek/dk, 250.000 token/dk, 500 istek/gün; kullanım 0/500 (öğrenci, 22 Ara). Tek seferde sığar.
- Groq (`openai/gpt-oss-120b`, organizasyon sınırı): 10 istek/dk, **100 istek/gün**, **8.000 token/dk**, **200.000 token/gün** (öğrenci, 22 Ara). Kalan kullanım ve yenilenme saati **doğrulanmadı**. Vaka seti değişmez, koşu ikiye bölünür:

| Groq parçası | Vakalar | İstek | Token (Gemini pilotundan kaba tahmin) |
|---|---|---:|---:|
| 1: 23 Ara (tamamlandı) | SC, ZR, GA (27) | 22 – 44 | 70 – 140 bin |
| 2: 1. parçadan sonra | AN, KR (12) | 24 – 48 | 85 – 170 bin |

- Tek günde toplam 46–92 istek ve 155–310 bin token gerekir; üst uç günlük token sınırını aşar. Karşılaştırma vakalarının token'ı ölçülmedi, 2. parça daha büyük çıkabilir.
- Dakikada 8.000 token için istekler arası en az 60 sn beklenir; parça başına 22–48 dakika. Şema düzeltmesi beklemeden gönderildiğinden 429 alınabilir; koşu durur ve kalan vakalar `--vaka` ile ayrı dosyada tamamlanır.
- Canlı uygulama aynı Groq hesabını kullanıyorsa ziyaretçi istekleri de bu sınırdan düşer.

**Güncel plan (23 Ara 15.45, dondurmadan sonra; her satır onay ister)**

Durum: 1. sıradaki iki koşu tamamlandı; 2. sıra yarıda (3/9 birim); diğerleri başlamadı.

| Sıra | Koşu | İstek: beklenen / onay sınırı | Token (tahmin) |
|---|---|---:|---:|
| 1 | Gemini, 39 vaka | 46 / 140 (503 payı dahil) | 180–270 bin |
| 1 (aynı anda) | Groq 1. parça, 27 vaka | 22 / 44 | 75–165 bin |
| 2 | Hakem A + KR-A, 9 birim | 9 / 12 | 40–60 bin |
| 3 | Groq 2. parça, 12 vaka | 24 / 48 | 90–180 bin |
| 4 | Hakem D-Gemini, 8 birim (etiketlerden sonra) | 8 / 12 | 30–60 bin |
| 5 | Hakem D-Groq, 8 birim (etiketlerden sonra) | 8 / 16 | 30–60 bin |

- Bugün kullanılan: Gemini üretim 14/500, Groq 3/100 istek ve 10.785 token, hakem penceresinde 2/20. Uygulamanın başka kullanımı bu sayılarda yok.
- Google bugün 14 üretim isteğinin 5'inde 503 verdi. Bu oran sürerse benzetim: ortalama 91, %95 üst sınır 117 istek ve yaklaşık 33 duraklama. `--tekrar` yalnız 503'te bekleyip sürdürür.
- Gömme: sağlayıcı başına yaklaşık 24 istek, her sürdürmede +1. Gömme kotası doğrulanmadı.

**Ölçülmeyecek ve raporda açıkça yazılacak alanlar**
- KR-D: gerçek karşılaştırma cevaplarında hakem–insan uyumu ölçülmez. KR hakemi yalnız 4 yapay örnekle denenir; karşılaştırmalar kural tabanlı puanla raporlanır.
- ks-1.1 duyarlılık koşuları yapılmaz.
- 39 vakanın tamamı hakemden geçmez; hakem 5 ayar ve 16 doğrulama cevabını puanlar.
- 16 etiket tek etiketleyicinindir ve küçük örneklemdir; uyum sayıları betimseldir, "kanıtlanmış doğruluk" diye sunulmaz.

## 9. Dış kaynak doğrulamaları (2026-12-22)

| Bilgi | Sonuç | Güven |
|---|---|---|
| `gemini-3.8-flash` | Kararlı, kapanış tarihi yok, ücretsiz katman var. Ücretli: girdi 0,75 $, çıktı 3,75 $ / 1M token (31 Ara 2026'ya kadar; sonra 1,50 / 7,50) | [Resmî](https://ai.google.dev/gemini-api/docs/pricing) |
| `gemini-3.5-flash-lite` | Kararlı, kapanış tarihi yok. Girdi 0,30 $, çıktı 2,50 $ / 1M. Hocanın `fiyatlar.json` dosyasındaki 1,20 $ çıktı değeri "varsayım" olarak işaretli | 23 Ara'da resmî fiyat sayfasından yeniden okundu |
| `gemini-embedding-001` | Girdi 0,15 $ / 1M; kapanış en erken 14 May 2028 | Aynı |
| Gemini ücretsiz kotası | 3.8 Flash: 5 istek/dk, 250.000 token/dk, 20/gün. 3.5 Flash Lite: 15 istek/dk, 250.000 token/dk, 500/gün | Öğrenci, AI Studio, 22 Ara gece |
| Groq `openai/gpt-oss-120b` fiyatı | Model sayfası: girdi 0,33 $, çıktı 0,71 $ / 1M. 23 Ara'da model sayfası ve model listesi aynı değeri verdi; 0,15 $ yalnız değişiklik günlüğünde geçiyor | Resmî |
| Groq kotası (`openai/gpt-oss-120b`) | 10 istek/dk, 100 istek/gün, 8.000 token/dk, 200.000 token/gün; organizasyon sınırı. 11 Ara'daki 1.000 istek ölçümü artık geçerli sayılmaz | Öğrenci, hesap ekranı, 22 Ara gece; resmî sayfayla aynı. Kalan kullanım doğrulanmadı |
| Google ücretsiz katman koşulları | Girdi ve çıktı ürün geliştirmede kullanılabilir, insan incelemesi olabilir; hassas veri gönderilmemeli. AEA/İsviçre/BK kullanıcılarına sunulan uygulamada ücretli hizmet şartı var | [Resmî](https://ai.google.dev/gemini-api/terms), 23 Mar 2026 |
| Groq veri saklama | Varsayılan olarak saklanmaz; sorun giderme için 30 güne kadar kayıt olabilir. Eğitimde kullanım bu sayfada yazmıyor | [Resmî](https://console.groq.com/docs/your-data) |
| AB YZ Yasası (Omnibus sonrası) | Ek III yüksek risk: 2 Ara 2027; Ek I: 2 Ağu 2028. Madde 50: 2 Ağu 2026; 50(2) geçiş sonu 2 Ara 2026 | [Komisyon](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act), 23 Ara |

**Groq için sonuç:** tam koşu iki güne bölünür (§8).

## 10. Özet (2026-12-25)

| Durum | Sayı |
|---|---:|
| Tamamlandı ve doğrulandı | 32 |
| Kısmen tamamlandı | 13 |
| Kod hazır, gerçek doğrulama bekliyor | 6 |
| Henüz başlanmadı | 1 |
| Öğrenci işlemi bekliyor | 1 |
| Kapsam dışında (gerekçesiyle) | 3 |
| **Toplam** | **56** |

## 11. Değişiklik kaydı

| Tarih | Değişiklik |
|---|---|
| 2026-12-22 | İlk sürüm; 54 ister denetlendi. Kod değiştirilmedi, LLM API çağrısı yapılmadı. |
| 2026-12-22 | Öğrenci kararları: kısaltılmış hakem planı (koşullu), en az 10 bağımsız etiket, akademik arama kapsam dışı, CI #12 doğrulandı. |
| 2026-12-22 | Makale kaldırma ve seçim düzeltmeleri, markdown temizliği, iz kaydı (maliyetsiz), soru kutusu veri notu. 583 test; API çağrısı ve commit yok. |
| 2026-12-23 | Kota sınırları öğrenci ekranlarından işlendi, Groq koşusu ikiye bölündü. Teknik doğrulama komutları ağsız prova edildi. Red team belgesi başladı (1/8). D-08 ve G-06 "Tamamlandı"dan "Kod hazır"a geri alındı: canlıda henüz yok. Gerçek API çağrısı ve commit yok. |
| 2026-12-23 | Hakem teknik doğrulaması gerçek API ile yapıldı: 2 birim, 2 istek, hata yok. Öncelik sırası: ilk hakem koşuları, sonra arayüz. |
| 2026-12-23 | A + KR-A taslağı 08.00 itibarıyla 4/9 birim, 13 istek; kalanlar Google 503 ve zaman aşımı yüzünden alınamadı. |
| 2026-12-23 | 11.37 denemesi ilk istekte 503 aldı ve durdu (1/5 istek). Kesintiye dayanıklı hakem koşucusu (`eval/hakem_kosu.py`) eklendi; ağsız provası yapıldı. |
| 2026-12-23 | 14.00 denemesi bağlantı hatasıyla durdu (1 deneme). Öğrenci eksik taslağı bırakmayı onayladı; 5 birim nihai koşuda değerlendirilecek. |
| 2026-12-23 | Dondurma öncesi hazırlık (API yok): kesintiye dayanıklı nihai koşu, hakem koşusu ve 16 cevaplık kör etiket formu. D-02, D-04 ve D-05'in durumu değişmedi: gerçek koşu ve etiket yok. |
| 2026-12-23 | Öğrenci onayıyla metrik uyarısı (`compare.py`) ve soru-cevap istemi `qa_v2`. Taslak deneme: Gemini 14 istek (5'i 503), Groq 3; nihai sonuç değildir. Analiz istemi sınanamadığı için `analysis_v3` kaldı. Anlamsal arama incelendi: farklı ifadeyle sorulan soru vakası yok. Durumlar ve özet sayılar değişmedi; dondurma ve commit yok. |
| 2026-12-23 | **Değerlendirme yöntemi donduruldu** (öğrenci onayı; 26 dosya, doğrulama uyumlu). Koşucu güçlendirildi: yalnız 503'te sürdürme, belirsiz istekte onay şartı (4 yeni test; önceden atlanan dondurma testiyle toplam 619). D-06 tamamlandı, D-12 eklendi (toplam 55 madde). Gerçek API çağrısı ve commit yok. |
| 2026-12-23 | Onaylanan arayüz tasarımı gerçek uygulamaya işlendi (`app.py`, `.streamlit/config.toml`); U-01…U-04 "Kod hazır". 633 ağsız test. `researchpilot/` ve dondurulan dosyalar değişmedi; arayüz için gerçek API çağrısı yok, commit yok. Gemini ve Groq 1. parça nihai koşuları öğrenci onayıyla başladı (15.43); sonuçlar koşular bitince ayrıca işlenecek. |
| 2026-12-23 | Gemini nihai koşusu (39/39; 70 üretim, 35 gömme isteği) ve Groq 1. parça (27/27; 23 üretim, 23 gömme isteği) tamamlandı; 429 yok, dosya bütünlüğü korundu. İlk 10 cevabın kör etiket formu oluşturuldu. Puanlar etiketleme bitene kadar açıklanmaz; ilgili maddelerin durumu hakem ve Groq 2. parça sonrasında güncellenecek. |
| 2026-12-23 | Öğrenci ilk 10 cevabı etiketledi (insan değerlendirmesi); teknik denetim temiz, etiketlere dokunulmadı (D-04 tamamlandı). D-02 kısmen tamamlandı: Groq 2. parça kaldı. Yeni API çağrısı yok. |
| 2026-12-23 | Öğrenci kararı: 10 insan etiketiyle devam (16'dan sapma, EVAL_PLAN §17.1). ChatGPT desteği beyan edildi, başlık "İnsan değerlendirmesi" (§17.2). Etiketler değişmedi. |
| 2026-12-23 | Hakem ayar koşusu durdu (2/12 istek, 0/9 birim). Red team 13 saldırıya çıktı; iki yeni kırılma `app.py`'de düzeltildi. Maliyet betiği, model kartı, kullanım senaryosu, yönetişim, README, SPEC ve `.env.example` güncellendi (M-10, P-04, P-05, G-03, G-05, G-12 tamam). |
| 2026-12-23 | `eval.yml` yazıldı, GitHub'da çalıştırılmadı (D-10 kısmen). Hakem ayar koşusu 3/9 birimde, 9/12 istekte yeni zaman aşımıyla durdu. |
| 2026-12-23 | Soru-cevaba üç uyarı eklendi (RT-04, 05, 10 açık kalır). GitHub Secrets eklendi (öğrenci bildirimi). README'ye `uv` seçeneği. Kişisel veri denetimi: yeni etiket dosyasında gerçek ad var; yayım kararı bekliyor. Hakem kayıtlarının karışmadığı doğrulandı. |
| 2026-12-23 | Takma adlı etiket kopyası hazırlandı; asıl dosya, hakem yedekleri ve `.pkl` dosyaları `.gitignore` ile commit dışı. TCKN, IBAN ve telefon taraması temiz. Eski iki etiket dosyasının çözümü öğrenci kararı bekliyor. |
| 2026-12-23 | G-14 eklendi (kişisel veri kuralı; daha önce ayrı madde değildi, toplam 56). Eski iki etiket dosyası şimdilik değişmeden kalıyor; madde **açık**. |
| 2026-12-23 | Öğrencinin gerçek arayüz testi (1. bölüm) incelendi; düzeltme planı onaylandı, kod değişmedi. D-09 güncellendi. Ayrıntı: `PROJECT_STATUS.md` "Arayüz testi bulguları". |
| 2026-12-23 | API'siz belge işleri: `TESLIM.md` taslağı (G-09 kısmen), video ve sunum taslağı, eskimiş satırlar güncellendi, kişisel program ayrıntıları çıkarıldı. Öğrenci kararları korunuyor. |
| 2026-12-23 | Gemini kural sonuçları öğrenci onayıyla açıklandı ve belgelere işlendi (EVAL_PLAN §17.3). Hakem ve Groq sonuçları kapalı; puanlar ve kurallar değişmedi. |
| 2026-12-23 | Öğrenci bildirimi: sınıf içi sunum ve öğrenciler arası red team eşleşmesi yok; G-11 zorunlu görevlerden çıkarıldı, yazılı isterle çelişki §1'e yazıldı. AN01 incelemesi ve F-06 kapanış ölçütü eklendi. 58 dosya yerel commit edildi (`901a0cd`); push yok. |
| 2026-12-23 | Soğuk başlangıç ölçüldü: 56 sn, güncelleme öncesindeki canlı sürüm (P-02 kısmen). |
| 2026-12-24 | Belge denetimi: G-11 "Kapsam dışında"dan "Kısmen tamamlandı"ya alındı ve zorunlu sayıldı; red team eşleşmesi "kesinleşmedi" oldu; eskimiş commit, kanıt ve mimari ifadeleri düzeltildi. Kod, etiket, puan ve dondurulan dosyalar değişmedi; API çağrısı ve commit yok. |
| 2026-12-24 | Tekil istek kaydı ve tahmini maliyet (D-09, P-03) yerelde tamamlandı; karşılaştırma sayı notu ve deney açıklaması eklendi. Öğrencinin 8503 manuel testi kaydedildi. Bütçe sınırı ayda 5 $ (elle). "0 $" ifadeleri düzeltildi. Durum sayıları değişmedi. 745 ağsız test; araştırma çekirdeği, puanlar ve dondurulan dosyalar değişmedi; bu iş için API çağrısı ve commit yok. |
| 2026-12-24 | Hakem koşuları tamamlandı: ayar kümesi, 5 Gemini, 5 Groq cevabı (son koşu 5 istek, hata yok). Kararlar açılmadı; D-05 durumu uyum hesaplanana kadar değişmez. |
| 2026-12-24 | Öğrenci onayıyla 22–24 Aralık çalışması push edildi. CI, canlı sürüm ve CI eval koşusu henüz doğrulanmadı; ilgili maddelerin durumu değişmedi. |
| 2026-12-24 | Öğrencinin canlı testindeki iki hata belgelendi (MH-01 açık, MH-02 ekranda giderildi). 39 vakalık set, oranlar ve red team sayısı değişmedi. 757 ağsız test; API çağrısı yok. |
| 2026-12-24 | Groq 2. parça bitti (39/39); öğrenci onayıyla Groq sonuçları, hakem kararları ve insan–hakem uyumu açılıp belgelere işlendi (EVAL_PLAN §17.6–17.9). Tamamlandı: D-02, D-03, D-11, P-03, G-04. **D-04 "Tamamlandı"dan "Kısmen"e alındı:** hocanın özgün cümlesi "özet sadakati" diyor, etiketlenen 10 cevap ise soru-cevap. D-05 "Kısmen". Puan, etiket, kural, kod ve dondurma değişmedi; API çağrısı ve commit yok. |
| 2026-12-24 | Arayüz öğrencinin talimatıyla yenilendi (`app.py`, tema, testler); durumlar değişmedi, canlı kontrol bekliyor. 10 analizlik ek değerlendirmenin protokolü ve formu hazırlandı. 768 ağsız test; API çağrısı yok. |
| 2026-12-24 | Analiz özetlerinde insan–hakem karşılaştırması yapıldı ve belgelendi: 10 analiz, 3/10 uyum (EVAL_PLAN §17.11); soru-cevap sonucundan ayrı. **D-04 "Kısmen"den "Tamamlandı"ya alındı;** D-05 "Kısmen" kaldı (hakemin kalibre olduğu gösterilemedi). Takma adlı yayın kopyası hazır. Puanlar, etiketler ve dondurma değişmedi; commit yok. |
| 2026-12-24 | Teslim belgeleri düzenlendi (kod yok): README kısaltıldı, ayrıntılar beş yeni belgeye ve MIMARI'ye taşındı; TESLIM, SPEC, model kartı, red team ve sunum planı güncellendi. Groq AN04 ve AN06 bağlam hataları belgelendi (EVAL_PLAN §17.12). Sunum, eşleşme ve teslim yeri bilgileri kaynağıyla §1'e yazıldı. Eskimiş "push bekliyor" ifadeleri düzeltildi. **Durumlar ve özet sayılar değişmedi.** Puanlar, etiketler ve dondurma aynı; API çağrısı ve commit yok. |
| 2026-12-24 | **G-14 "Öğrenci işlemi bekliyor"dan "Kısmen"e alındı:** iki dondurulmuş etiket dosyasında gerçek ad yerine takma ad; dondurma yalnız bu iki özet çiftini tanır, `dondurma.json` ve sonuçlar değişmedi. KK5 kanıtı ve AN01'deki hakem değişkenliği belgelendi (EVAL_PLAN §17.13); KK5 açık kaldı. 10 yeni test. Commit ve API çağrısı yok. |
| 2026-12-24 | Canlı G1–G5 denendi (19 model isteği): G1, G2, G5 karşılandı, G3 ve G4 kısmen; F-06 "Kısmen" kaldı. **M-05 "Tamamlandı"dan "Kısmen"e alındı:** CI #15'te faturalandırma veya harcama sınırı nedeniyle test işi başlatılamadı. Arayüz düzeltmeleri yalnız `app.py`'de; 27 yeni test, 805 ağsız test geçti. Dondurma, puanlar ve etiketler değişmedi; düzeltmeler için API çağrısı ve commit yok. |
| 2026-12-24 | KK18: gömme istekleri "İzler ve Maliyet"te model isteklerinden ayrı izleniyor (öğrenci onayıyla; `app.py`, `tracing.py`). D-09 "Kısmen" kaldı: gerçek API ve canlı doğrulama yok. 21 yeni test, toplam 826; temiz kopyada 825 geçti, 1 atlandı. Dondurma ve kod imzası aynı; geçmiş ölçümler ve maliyet tabloları değişmedi. API çağrısı ve commit yok. |
| 2026-12-24 | KK18 yerelde gerçek API ile bir kez denendi (öğrenci onayıyla; 2 gömme, 1 model isteği). Kayıtlar ayrı ve doğru; hizmetten gömme token'ı alınamadı. D-09 "Kısmen" kaldı: canlı kontrol yok. Kod, dondurma ve puanlar değişmedi. |
| 2026-12-24 | `6ca4e36` push edildi. Canlı uygulama önce ImportError verdi; öğrenci Streamlit panelinden yeniden başlatınca açıldı. Canlıda bir soru denendi (1 model, 1 gömme isteği): kayıtlar ayrı ve doğru. D-09 "Kısmen" kaldı: gömme token'ı alınamıyor. CI sonucu bu kayıtta doğrulanmadı. |
| 2026-12-24 | Teslim için 12 ekran görüntüsü çekildi (öğrenci onayıyla; yerel uygulama, gerçek API, 11 model ve 3 gömme isteği, ≈ 0,02518 $, gömme hariç). Her işlem bir kez yapıldı. Sayısal sonuç tablosu yine alt küme değerlerini koşulsuz gösterdi (bilinen sınırlılık). Durumlar değişmedi. |
| 2026-12-24 | CI #16 (`6ca4e36`) da başlatılamadı, yeniden deneme aynı hatayı verdi (öğrenci, Actions). README, TESLIM, SPEC ve test belgesindeki CI anlatımı düzeltildi; M-05 "Kısmen" kaldı. README görselleri yenilendi, kullanılmayan eski beş görsel kaldırıldı. |
| 2026-12-24 | `720f8f4` push edildi (belgeler ve görseller). Canlı uygulama push sonrası açıldı. Öğrenci GitHub'da dokuz görseli, açılır bölümü, diyagramları ve About alanını (açıklama, bağlantı, konu etiketleri) doğruladı. CI #17 aynı nedenle başlatılamadı. |
| 2026-12-25 | TESLIM.md yeniden düzenlendi (G1–G5 canlı sonucu, etiketlemede alınan desteğin kapsamı, başa baş hesabı) ve teslim PDF'i üretildi: 6 sayfa. G-09 video bağlantısı olmadığı için "Kısmen" kaldı. API isteği, commit ve push yok. |
| 2026-12-25 | Teslim raporu öğrenci revizyonuyla güncellendi, README'ye PDF bağlantısı eklendi. H9 "Kısmen" kaldı; geri ödeme senaryosu onay bekliyor. API isteği, commit ve push yok. |
| 2026-12-25 | Öğrenci onayıyla varsayımsal geri ödeme senaryosu TESLIM.md, PDF, `maliyet.md` ve `kullanim_senaryosu.md` belgelerine eklendi; H9 "Kısmen" kaldı. API isteği, commit ve push yok. |
| 2026-12-25 | Hocanın duyurusu: CI #15–#17'nin nedeni organizasyonun aylık ücretsiz Actions süresinin dolması. README, TESLIM, PDF, SPEC ve test belgesi güncellendi; ağsız testler yeniden çalıştırıldı (826 geçti, 0 başarısız, 0 atlanan). M-05 ve D-10 "Kısmen" kaldı: duyuru `eval.yml` için ayrı bir muafiyet belirtmiyor. API isteği, commit ve push yok. |
| 2026-12-25 | Öğrenci beyanları netleştirildi: soru-cevap gerekçelerinin tamamı öğrencinindir; red team senaryolarının tamamını Claude Code hazırladı (rapor, README, `redteam/saldirilar.md` ve AI kullanım belgesi düzeltildi). Etiketleme sırası kayıtlarla denetlendi (EVAL_PLAN §17.2). Maliyet ham kayıtlardan yeniden hesaplandı: 67,42 $ ve 50,50 $ doğru. Kod, puan, etiket ve dondurulan dosyalar değişmedi. |
| 2026-12-25 | `eval.yml` GitHub'da ilk kez elle tetiklendi: [Eval #1](https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016/actions/runs/51678136893). Hesap/kota engeli nedeniyle iş başlatılmadı, sonuç yok. **D-10 "Kısmen" kaldı;** özet sayılar değişmedi. README, TESLIM, PDF, SPEC, EVAL_PLAN, CHANGELOG ve test belgesindeki eski ifadeler düzeltildi. API isteği, commit ve push yok. |
| 2026-12-25 | 6 slaytlık sunum (PPTX, PDF) ve QR kodları `docs/sunum/` altında hazırlandı; yeni ölçüm yok. G-11 "Kısmen" kaldı: öğrenci incelemesi ve commit bekliyor. Demo videosu öğrenci kararıyla bekletiliyor. API isteği ve push yok. |
| 2026-12-25 | Sunum, öğrenci incelemesi sonrası yeniden düzenlendi. Öğrenci kararı: hocanın şablonuna uyum için 6 slayt, ek slayt yok. Analiz, karşılaştırma, test, CI, dağıtım ve izlenebilirlik slaytlara eklendi; denetimler yinelendi. G-11 "Kısmen": yeni sürümün incelemesi ve commit bekliyor. Yeni ölçüm, API isteği, commit ve push yok. |
| 2026-12-25 | Öğrenci onayıyla 50 docstring (8 dosya, kod değişmedi), README "Proje yapısı" ve iki yönlü yedekleme, `MIMARI.md` ölçeklenebilirlik ve SOLID bölümleri eklendi. `qa.py`, `analysis.py`, `retrieval.py`, `embeddings.py` değerlendirme imzasını korumak için değiştirilmedi. Durumlar ve özet sayılar değişmedi. Test: 826 geçti, 0 başarısız, 0 atlanan (4 dk 25 sn). API isteği, commit ve push yok. |
| 2026-12-25 | Son teslim düzeni: iki v2 video `docs/video/` altında, demo sunuma gömülü, README, TESLIM ve PDF'ler bağlantılı. M-09 ve G-09 tamamlandı, G-10 "Kısmen" oldu. CI #19 başlatılamadı. Eskimiş "commit/push bekliyor" notları düzeltildi. Kod, puan, etiket ve dondurulan dosyalar değişmedi; API isteği yok. |
| 2026-12-25 | Son belge düzeltmeleri: izleme bağlantıları Google Drive'a yönlendirildi (MP4'ler repoda kaldı), G-10 tamamlandı; CI anlatımı genelleştirildi (CI #20 dahil); 1. slayta yinelenen iş yükü eklendi. Kod, puan, etiket ve dondurulan dosyalar değişmedi; API isteği yok. |
