# ResearchPilot

**RAG tabanlı akademik makale analizi ve karşılaştırma sistemi**

Bulut Bilişim ve Yapay Zekâ Teknolojileri dersi dönem projesi (Güz 2026) · Sude Çakır · 230502016

ResearchPilot, seçilen akademik makaleler (Türkçe ve İngilizce PDF) üzerinde Türkçe soru sormayı, makaleleri analiz etmeyi ve karşılaştırmayı sağlar. Cevaplar yalnızca makalelerden getirilen metin parçalarına dayanır. Her bilgi makale ve sayfa numarasıyla kaynak gösterilir. Kanıt yoksa sistem bunu açıkça söyler ve bilgi uydurmaz.

> Proje geliştirme aşamasındadır. Ayrıntılı durum [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md), değişiklik geçmişi [`CHANGELOG.md`](CHANGELOG.md) dosyasındadır.

## Proje ilerleme durumu

_Son güncelleme: 2026-12-11 · Faz 3 Adım 1 (tek makale analizi) sonu · CI #1 yeşil (son push `86b10cc`)_

| Faz | Kapsam | Durum |
|---|---|---|
| Faz 0 | Gereksinim analizi, izlenebilirlik matrisi ([`docs/ANALIZ.md`](docs/ANALIZ.md)) | ✅ Tamamlandı (2026-12-10) |
| Faz 1 | Mimari ve plan ([`docs/MIMARI.md`](docs/MIMARI.md)), şartname ([`SPEC.md`](SPEC.md)) | ✅ Tamamlandı (2026-12-11) |
| Faz 2a | Proje iskeleti, yapılandırma, LLM istemcisi, CI | ✅ Tamamlandı (2026-12-11) |
| Faz 2b | PDF alma, parçalama, gömme, hibrit getirme, kaynaklı soru-cevap, arayüz | ✅ Tamamlandı (2026-12-11) |
| Faz 3 | Tek makale analizi, çok makaleli karşılaştırma, iz kaydı ve maliyet | 🔄 Devam ediyor (analiz tamamlandı, karşılaştırma başladı) |
| Faz 4 | Değerlendirme seti (≥30 vaka), red-team (≥8 saldırı), ölçümler | ⏳ Bekliyor |
| Faz 5 | Bulut dağıtımı, teslim belgeleri, sunum ve video | ⏳ Bekliyor |

### Özellikler

| Özellik | Durum | Not |
|---|---|---|
| PDF yükleme ve doğrulama (tür, boyut, sayfa, şifreli/metinsiz dosya) | ✅ | Yüklemeler yalnızca oturum belleğinde; harici API öncesi açık onay |
| Örnek derlem (lisansı doğrulanmış 6 makale) | ✅ | Türkçe ve İngilizce |
| Makale başlığı çıkarma ve düzenleme | ✅ | Otomatik bulunamazsa dosya adı + uyarı |
| Hibrit getirme (vektör + BM25) | ✅ | Gömme hizmeti çökerse BM25'e düşer |
| Kaynaklı soru-cevap (Türkçe) | ✅ | Makale + sayfa atıfı, birebir alıntı, ayrı gösterilen yorum |
| Kanıt yoksa "yetersiz kanıt" cevabı | ✅ | |
| Pydantic doğrulayıcıları (V1–V5) | ✅ | Uydurma kaynak/sayfa/alıntıyı reddeder |
| İki LLM sağlayıcısı (Gemini birincil, Groq yedek) | ✅ | Ortam değişkenleriyle değiştirilebilir |
| Belge içi komut enjeksiyonuna karşı ayırma | 🟡 Kısmen | Sistematik red-team testi Faz 4'te |
| Token / süre / sağlayıcı / gerçek istek sayısı gösterimi | 🟡 Kısmen | Düzeltme, başarısız istek ve hız sınırı sayılıyor; tahmini maliyet ve iz kaydı Faz 3'te |
| Tek makale analizi (11 alan) | ✅ | Alan düzeyinde alıntı doğrulama, hedefli düzeltme, eksik alanları yeniden deneme; özetin sadakati Faz 4'te ölçülecek |
| Çok makaleli karşılaştırma tablosu ve karşılaştırılabilirlik uyarıları | ⏳ Faz 3 | |
| Değerlendirme seti ve red-team raporu | ⏳ Faz 4 | |
| Akademik makale arama (OpenAlex / arXiv) | ⏳ Sonra | Çekirdek özelliklerden sonra, isteğe bağlı |
| Bulut dağıtımı (genel erişimli adres) | ⏳ Faz 5 | |

### Test durumu

- 93 ağsız birim/entegrasyon testi geçiyor (`pytest`). Ayrıntılı dağılım `docs/PROJECT_STATUS.md` dosyasında.
- GitHub Actions CI her push'ta testleri çalıştırır; CI #1 (2026-12-11) başarılı.
- Öğrenci manuel testleri ve henüz doğrulanmamış kontroller `docs/PROJECT_STATUS.md` dosyasında kayıtlıdır.

## Teknolojiler

Python 3.12 · Streamlit · OpenAI uyumlu istemci (Google Gemini, Groq) · Instructor + Pydantic · pypdf · Qdrant (bellek içi) + BM25 · Gemini gömme modeli · pytest · GitHub Actions

## Yerel kurulum

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # ardından .env içine kendi API anahtarlarınızı yazın
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\streamlit.exe run app.py
```

API anahtarları yalnızca yerel `.env` dosyasında tutulur; bu dosya repoya eklenmez. Değişkenlerin açıklaması `.env.example` dosyasındadır.

## Belgeler

| Belge | İçerik |
|---|---|
| [`SPEC.md`](SPEC.md) | Şartname ve kabul kriterleri |
| [`docs/ANALIZ.md`](docs/ANALIZ.md) | Gereksinim analizi ve izlenebilirlik matrisi |
| [`docs/MIMARI.md`](docs/MIMARI.md) | Mimari, teknoloji kararları, test ve dağıtım stratejisi |
| [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md) | Güncel durum, manuel testler, yapay zekâ kaynaklı hatalar ve insan denetimi |
| [`CHANGELOG.md`](CHANGELOG.md) | Tarihli değişiklik geçmişi |
| [`AGENTS.md`](AGENTS.md) | Geliştirme asistanı için çalışma kuralları |

## Yapay zekâ desteğiyle geliştirme

Kod, Claude Code geliştirme asistanıyla yazılmaktadır. Öğrenci gereksinimleri ve kararları belirler, değişiklikleri inceler ve uygulamayı elle test eder. Manuel testlerde bulunan hatalar ve düzeltmeleri `docs/PROJECT_STATUS.md` dosyasındaki "Yapay zekâ kaynaklı hatalar ve insan denetimi" bölümünde kayıtlıdır.

## Lisans

Kaynak kod: MIT ([`LICENSE`](LICENSE)). Örnek derlemdeki makaleler kendi lisanslarıyla (CC BY 4.0 / CC BY-SA 4.0) dağıtılır; kaynak bilgileri `data/corpus/manifest.json` dosyasındadır.
