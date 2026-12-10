# Değişiklik Geçmişi

Bu dosya ResearchPilot'un önemli geliştirmelerini kayıt altına alır. Her faz sonunda güncellenir. Tarihler, git commit tarihleri ve proje durum kayıtlarıyla doğrulanmıştır. Biçim [Keep a Changelog](https://keepachangelog.com/tr-TR/1.1.0/) yaklaşımına dayanır.

Ayrıntılı kararlar ve test kayıtları için: [`docs/PROJECT_STATUS.md`](docs/PROJECT_STATUS.md).

## [Yayımlanmadı]

### Faz 3 / Adım 1 — Tek makale analizi (2026-12-11)

#### Eklenenler
- Faz 3 / Adım 1 — tek makale analizi: 11 alan, alan bazında getirme, makale başına 3 model çağrısı, "bulunamadı" / "alınamadı" ayrımı, sayfa numaralı alıntılar, oturum önbelleği; arayüzde Analiz sekmesi; V5a ve V5b doğrulayıcıları; 14 yeni test (2026-12-11).

#### Düzeltilenler (öğrencinin manuel testinde bulunan)
- Analiz: alan düzeyinde doğrulama ve hedefli düzeltme, "doğrulanamadı" durumu, kaynakça filtresi, gerçek istek/429/token muhasebesi, ilerleme göstergesi, eksik alanları yeniden deneme, "incelenen bölümlerde bulunamadı" ifadesi; Instructor düzeltme sayısındaki fazladan deneme hatası (2026-12-11).

#### Belgeler
- README'ye proje ilerleme ve özellik durumu tabloları, bu değişiklik geçmişi dosyası (2026-12-11).

#### Doğrulama
- Öğrenci manuel testi 3 (X1, Gemini + Groq): 11 alanın 9'u bulundu, 0 doğrulanamadı / alınamadı. "Eksik alanları yeniden dene" ve istek sayacı manuel olarak doğrulanmadı (yalnız otomatik testle).
- 93 ağsız test.

## Faz 2b — RAG çekirdeği, soru-cevap ve arayüz (2026-12-11)

Commit'ler: `4fb3a2c`, `8d2e9a1`, `86b10cc` · GitHub'a ilk push 2026-12-11 · CI #1 başarılı

### Eklenenler
- PDF alma ve doğrulama: tür, boyut (20 MB), sayfa (60), şifreli, boş ve metinsiz dosya reddi; Türkçe hata mesajları.
- Sayfa sınırını aşmayan parçalama (≈900 karakter, 150 örtüşme); LaTeX kaynaklı bozuk Türkçe harflerin düzeltilmesi.
- Gemini gömme modeli (`gemini-embedding-001`, 768 boyut) ve diskte gömme önbelleği.
- Hibrit getirme: Qdrant (bellek içi) + BM25 + RRF; makale başına uyarlanabilir getirme sayısı; gömme hizmeti çökerse BM25'e düşme.
- Lisansı doğrulanmış 6 makalelik örnek derlem, SHA-256 denetimli `manifest.json`.
- Kaynaklı soru-cevap (`qa.py`): model yalnızca kaynak kimliği ve alıntı verir, makale ve sayfa sistem tarafından çözülür; kanıt yoksa "yetersiz" cevabı; yorum kanıttan ayrı.
- Pydantic doğrulayıcıları V1–V5: getirilmemiş kaynak, sayfa dışı atıf, seçilmemiş makale, birebir olmayan alıntı ve tutarsız kanıt durumu reddedilir.
- Belge metnindeki sınırlayıcı etiketlerin etkisizleştirilmesi (belge içi komut enjeksiyonuna karşı).
- Streamlit arayüzü: Makaleler ve Soru-Cevap sekmeleri, açık onay olmadan kapalı PDF yükleme, oturum belleğinde yükleme, sayfa numaralı atıflar, sağlayıcı/token/süre bilgisi, oturum başına istek sınırı.
- İlk sayfa yazı düzenine dayalı başlık çıkarma, PDF bilgi alanı ve dosya adı yedeği; yüklenen makalelerde başlık düzenleme.

### Düzeltilenler (öğrencinin manuel testinde bulunan)
- Groq ile soru-cevapta "geçersiz istek" hatası: kök neden, akıl yürütme modelinin çıktı token sınırına ulaşmasıydı. `LLM_MAX_TOKENS` 3000'e çıkarıldı, açıklayıcı hata mesajı eklendi.
- Başarısız istekten sonra önceki cevabın güncel cevap gibi ekranda kalması.
- Yüklenen makalenin başlığına ilk sayfadaki lisans notunun karışması.

### Düzeltilenler (otomatik ve canlı testlerde bulunan)
- Gemini gömme cevabında sıra bilgisinin (`index`) boş gelmesi.
- Birleşik `[K1, K3]` ve `[Makale Adı, K7]` atıf işaretlerinin doğrulamadan kaçması.
- Tek makalede düşük getirme sayısı nedeniyle cevabı içeren parçanın kaçırılması.
- Arayüzde gecikmeli tablo güncellemesi, geride kalan istek sayacı ve yinelenen atıf satırları.

### Test
- 71 ağsız test; GitHub'dan alınan temiz kopyada `.env` olmadan da geçiyor.

## Faz 2a — Proje iskeleti (2026-12-11)

Commit: `d4ffb86`

### Eklenenler
- Tipli yapılandırma (`config.py`): sağlayıcı, model, gömme modeli, zaman aşımı ve yeniden deneme ortam değişkenleriyle; API anahtarı çıktılarda gizli.
- OpenAI uyumlu LLM istemcisi (`llm.py`): Gemini birincil, Groq yedek; hata türleri, yeniden deneme ve yedeğe geçiş.
- `.env.example`, bağımlılık sürümleri sabitlenmiş `requirements.txt` / `requirements-dev.txt`.
- GitHub Actions CI iş akışı (her push'ta `pytest`).
- Canlı sağlayıcı kontrol betiği (`scripts/saglayici_kontrol.py`); iki sağlayıcı ve gömme modeli 2026-12-11'de doğrulandı.

## Faz 1 — Mimari ve plan (2026-12-11)

Commit'ler: `a203de8` (`SPEC.md`, `AGENTS.md`), `d4ffb86` (`docs/MIMARI.md` repoya ilk kez bu commit'le eklendi)

### Eklenenler
- `docs/MIMARI.md`: teknoloji seçimleri, RAG akışı, şemalar, güvenlik tasarımı, test/değerlendirme, maliyet ve dağıtım stratejisi; O1–O7 kararları onaylandı.
- `SPEC.md` (kabul kriterleri) ve `AGENTS.md` (geliştirme kuralları).

## Faz 0 — Gereksinim analizi (2026-12-10)

Analiz 2026-12-10'da yapıldı; `docs/ANALIZ.md` repoya `d4ffb86` (2026-12-11) commit'iyle eklendi.

### Eklenenler
- `docs/ANALIZ.md`: hoca gereksinimlerinin incelenmesi, izlenebilirlik matrisi, riskler ve K1–K8 kararları.

## Başlangıç (2026-11-05)

Commit: `1337088` — Boş repo oluşturuldu.
