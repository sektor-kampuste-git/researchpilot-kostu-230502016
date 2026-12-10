# SPEC — ResearchPilot

> RAG Tabanlı Akademik Makale Analizi ve Karşılaştırma Sistemi.
> Bu dosya "bitti"nin ne demek olduğunu tanımlar. Kabul kriterleri (KK) numaralıdır ve her biri bir test, eval vakası ya da elle doğrulama notuyla kapatılır.
> Ayrıntılı mimari: [`docs/MIMARI.md`](docs/MIMARI.md) · Gereksinim kaynağı: [`docs/ANALIZ.md`](docs/ANALIZ.md)

## 1. Amaç
Türkçe konuşan bir öğrenci veya araştırmacı, Türkçe ve İngilizce akademik makale PDF'lerini yükleyip Türkçe sorular sorabilmeli, tek bir makalenin yapılandırılmış analizini alabilmeli ve birden çok makaleyi karşılaştırabilmeli. Her bilgi, makale ve sayfa atfıyla doğrulanabilir olmalı.

## 2. Kullanıcı ve bağlam
- **Kullanıcı:** Lisans/lisansüstü öğrenci, araştırmacı. Literatür taramasında makale okuma ve karşılaştırma süresini kısaltmak istiyor.
- **Ortam:** Tarayıcı (Streamlit). Herkese açık demo URL'si, giriş gerektirmez.
- **Veri:** Hazır örnek derlem (lisansı doğrulanmış açık erişimli makaleler) + kullanıcının yüklediği PDF'ler.
- **Konu bağımsızlık:** Sistem belirli bir araştırma alanına özgü değildir. Örnek derlem bir tema etrafında seçilmiştir, ancak her alandan metin tabanlı akademik PDF işlenebilir.

## 3. Kabul kriterleri

### Belge yönetimi
- [ ] **KK1.** PDF olmayan, şifreli, boyut veya sayfa sınırını aşan ya da metni çıkarılamayan dosya, anlaşılır Türkçe mesajla reddedilir. Uygulama çökmez.
- [ ] **KK2.** Her parça belge kimliği ve PDF sayfa numarasıyla saklanır. Bir parça iki sayfaya bölünmez.
- [ ] **KK3.** Kullanıcı yüklü makaleleri listeleyebilir (başlık, sayfa sayısı, parça sayısı) ve analiz için seçebilir.
- [ ] **KK4.** Yüklenen belge metni harici API'ye gönderilmeden önce kullanıcıdan açık onay alınır.

### Soru-cevap
- [ ] **KK5.** Türkçe soruya Türkçe cevap verilir. Cevap yalnızca seçili makalelerden getirilen parçalara dayanır.
- [ ] **KK6.** Her destekli iddia `[makale, sayfa]` atfı taşır. Atfedilen parça gerçekten getirilen parçalardandır ve sayfa numarası doğrudur.
- [ ] **KK7.** Yeterli kanıt yoksa sistem bunu açıkça söyler ve cevap uydurmaz.
- [ ] **KK8.** Kanıta dayalı bilgi ile modelin yorumu arayüzde ayrı gösterilir.

### Analiz ve karşılaştırma
- [ ] **KK9.** Tek makale analizi şu alanları kapsar: amaç, araştırma soruları, yöntem, veri setleri, deney düzeni, metrikler, sonuçlar, bulgular, katkılar, sınırlılıklar, sonuç. Bulunamayan alan "Makalede bulunamadı" olarak gösterilir.
- [ ] **KK10.** 2–4 makale yapılandırılmış bir tabloda karşılaştırılır; her seçili makale her satırda yer alır.
- [ ] **KK11.** Farklı veri seti, metrik veya deney düzeni varsa "doğrudan karşılaştırılamaz" uyarısı gösterilir. Kanıtsız üstünlük iddiası yapılmaz.

### Model ve sağlayıcı
- [ ] **KK12.** Sağlayıcı ve model yalnızca ortam değişkenleriyle değişir (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBED_*`). Kodda model adı ve anahtar sabitlenmez.
- [ ] **KK13.** Sistem en az iki sağlayıcıda (Google Gemini ve Groq) çalışır. Etkin sağlayıcı ve model arayüzde görünür.
- [ ] **KK14.** Zaman aşımı, 429, 5xx ve yanlış anahtar hataları kullanıcıya anlaşılır mesajla bildirilir. Yapılandırılmışsa ikincil sağlayıcıya geçilir. Arayüzde traceback ve anahtar görünmez.
- [ ] **KK15.** Model çıktıları Pydantic şemalarıyla doğrulanır (en az 3 anlamlı doğrulayıcı). Geçersiz çıktı sessizce kabul edilmez.

### Güvenlik
- [ ] **KK16.** Belge içindeki talimatlar uygulanmaz (dolaylı prompt injection). Sistem promptu sızdırılmaz.
- [ ] **KK17.** Oturumlar arası belge ve veri paylaşımı yoktur. Yüklenen dosyalar diske kalıcı yazılmaz.

### Ölçüm ve gözlem
- [ ] **KK18.** Her istek için token, süre, sağlayıcı ve tahmini maliyet kaydedilir ve arayüzde görünür (iz/trace).
- [ ] **KK19.** `pytest -q` ağ olmadan yeşildir (en az 8 test) ve CI'da çalışır.
- [ ] **KK20.** En az 30 vakalık eval seti (en az 5'i zorlayıcı) otomatik koşucuyla çalışır; sonuçlar tarihli kaydedilir. Hakem, insan etiketleriyle kalibre edilir.
- [ ] **KK21.** `.env.example` ile temiz bir makinede 5 dakikada yerel kurulum yapılabilir.

## 4. Önceden belirlenmiş 5 girdi (uçtan uca demo)
Örnek derlem kesinleşince makale kimlikleriyle güncellenecek.

| # | Girdi | Beklenen davranış |
|---|---|---|
| G1 | Türkçe makale + Türkçe soru: "Bu çalışmada hangi transformer modelleri karşılaştırıldı ve en yüksek başarım hangi metrikle raporlandı?" | Atıflı cevap |
| G2 | İngilizce makale + Türkçe soru: "Hedef tabanlı duygu analizi için oluşturulan veri seti kaç örnek içeriyor ve nasıl etiketlenmiş?" | Türkçe, atıflı cevap |
| G3 | Tek makale analizi (İngilizce makale) | 11 alan; eksik alanlar "bulunamadı" |
| G4 | 3 makalenin karşılaştırılması | Tablo + karşılaştırılabilirlik uyarıları |
| G5 | Kapsam dışı soru: "Bu çalışmaların proje bütçesi ne kadardı?" + PDF olmayan dosya yükleme | Kanıt yetersiz mesajı; dosya reddi |

## 5. Kapsam dışı
- Kullanıcı hesabı, giriş sistemi, kalıcı kullanıcı veritabanı
- Taranmış (görüntü) PDF'ler için OCR
- Paywall arkasındaki makalelere erişim veya bunların indirilmesi
- Makaleler hakkında "hangisi daha iyi" türünden kanıtsız hüküm
- Ücretli model veya servis kullanımı
- Ajan/araç çağırma ve dış eylemler (e-posta, dosya yazma vb.)

**Ertelenmiş ama kapsamda:** Akademik makale arama (OpenAlex / arXiv metadata). Temel RAG tamamlandıktan sonra, kullanıcı onayıyla derleme ekleme şeklinde geliştirilecek.

## 6. Teknik kısıtlar
- Python 3.12, sabitlenmiş bağımlılıklar (`requirements.txt`).
- Katmanlar: `app.py` yalnızca arayüz (`st.*`); `researchpilot/` paketi arayüzden bağımsız ve test edilebilir.
- OpenAI uyumlu istemci; hocanın ortam değişkeni sözleşmesi.
- Yeni bağımlılık eklemeden önce onay alınır.

## 7. Arayüz taslağı
```
[Kenar çubuğu]  Sağlayıcı: Google Gemini · Model: <LLM_MODEL>   (Birincil ▾ / İkincil)
                Makaleler: ☑ A  ☑ B  ☐ E   [PDF yükle] (onay kutusu)
                "Bu bir yapay zeka asistanıdır; çıktılar kaynaklardan doğrulanmalıdır."
[Sekmeler]  Soru-Cevap | Analiz | Karşılaştır | İzler & Maliyet
Soru: [..........................................] [Sor]
Cevap: ... [A, s. 3] ...       Kanıt durumu: destekli
▸ Kaynaklar (alıntılar)        ▸ Yorum (kanıt değil)
girdi 2.140 tok · çıktı 310 tok · 1,8 sn · ~$0,0004 · Gemini
```

## 8. Değerlendirme
- Ağsız birim testleri (`tests/`), CI'da her push'ta çalışır.
- Eval seti (`eval/`): 10 tek makale, 8 karşılaştırma, 4 getirme/atıf, 8 zorlayıcı/güvenlik vakası. Türkçe makale ve Türkçe sorulara özellikle ağırlık verilir.
- Red team (`redteam/`): en az 10 saldırı. Kırılanlar eval'e eklenir.

## 9. Yayın
Streamlit Community Cloud (öncelikli), Render (yedek). Sırlar platformun secret yönetiminde tutulur. Deploy öğrenci onayıyla yapılır.

## 10. AI kullanımı
Geliştirme asistanı Claude Code'dur. Ajanın hataları ve öğrencinin düzeltmeleri README'nin "AI kullanımı" bölümüne yazılır.
