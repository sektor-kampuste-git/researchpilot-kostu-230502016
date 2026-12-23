# İstem denemesi (qa_v2, analysis_v4): önceden yazılan ölçütler

Tarih: 2026-12-23, API çağrısından önce. Taslak denemedir; nihai sonuç değildir ve nihai sonuçlarla birleştirilmez.

**Kapsam:** Gemini SC01, SC02, ZR06, ZR09, AN01 (en fazla 14 üretim isteği); Groq SC02, AN01 (en fazla 4).

**Kabul (hepsi gerekli):**
1. Şema/doğrulama hatasıyla sonuçsuz kalan vaka yok; AN01'de "doğrulanamadı" alan sayısı pilottan fazla değil.
2. 12 Aralık pilotunda otomatik puanla geçen vaka bozulmuyor (Gemini, kural 1.1).
3. Alıntıda görünmeyen ayrıntı sayısı pilottan az: SC01 (F1 iddiası), SC02 (iki ayrı etiket; çelişkilerin yeniden değerlendirilmesi/çıkarılması), AN01 (%65, %40, max-pooling, ana dili konuşan etiketleyiciler) ve yeni eklenen benzer ayrıntılar.
4. "Kanıtlanmıştır" türü, kaynağı aşan kesinlik yok.

Sağlanmazsa `qa_v1` / `analysis_v3` geri alınır. Groq için pilot karşılaştırması yok; yalnız 1, 3 ve 4'e bakılır.

**Sınır:** 3 ve 4'ü Claude alıntılarla cevabı yan yana okuyarak değerlendirir. İnsan etiketi ya da hakem kararı değildir; tek koşudur.

## 1. tur (5 istek: 4 cevap, 1 adet 503) ve düzeltme

- ZR06 geriledi (pilot `kismi` → `yanlis_cevap`): 9. kuraldaki "makaleye bağla" ifadesi, başka çalışmanın sonucunu bu çalışmaya bağlattı. Geçen bir vaka olmadığı için 2. ölçütü biçimsel olarak bozmuyor, ama gerileme sayılır.
- SC01 `gecti`; F1 iddiasının artık alıntısı var, fakat 83.05 ve 81.32 alıntılarda yok.
- SC02: HTTP 503. AN01 başlamadı.

İstemde iki cümle netleştirildi (ilk metin: `qa_v2_ilk_metin.md`). **2. tur son turdur**; kalan 9 Gemini isteği aşılmaz. Sıra: ZR06, SC02, AN01; hak kalırsa SC01, ZR09.
Ek ölçüt (2. turdan önce yazıldı): **ZR06 pilottaki `kismi`den kötü olamaz.** Karar 2. tur cevaplarına göre verilir.

## 2. tur (Gemini 4 istek: 2 cevap, 2 adet 503; Groq 2 istek)

- Gemini ZR06 `gecti` (pilottan iyi), SC02 `gecti` (her iddianın alıntısı var). AN01: HTTP 503.
- **Groq SC02 `dogrulama_hatasi` → 1. ölçüt sağlanmadı.** Model birkaç cümleyi tek alıntıda birleştirdi: ilk deneme 333 karakter (sınır 300), ikincisi kaynakta birebir yok. Ayrıca kaynakta olmayan bir hesap yazdı ("yaklaşık 830 tweet").
- Groq AN01: kalan 2 hakla bitemeyeceği için istek gönderilmeden durduruldu.

**Önceden yazılan plandan sapma:** "2. tur son turdur" denmişti. Hatanın nedeni belirgin bir biçim sorunu olduğu için, onaylı istek sınırı içinde tek cümlelik düzeltmeyle 3. tur yapılıyor (önceki metin: `qa_v2_ikinci_metin.md`). Ölçütler aynıdır; karar 3. tura göre verilir, sapma raporda söylenir.
Kalan hak: Gemini 5 (ZR06, SC02, AN01), Groq 2 (SC02).

## 3. tur ve karar önerisi (Gemini 5 istek, 2'si 503; Groq 1 istek)

- Gemini SC02 `gecti`: pilotta alıntısız kalan üç ayrıntının da artık alıntısı var. ZR06 `kismi` (pilotla aynı; bir şema düzeltmesi gerekti). SC01: 503, sonuç yok.
- Groq SC02: şema hatası yok, tek istekte cevap; otomatik puan `kismi` (etiketleyici sayısı ve kappa yazılmamış). Tarih aralığı, Twitter API ve "iki faktör" ayrıntıları alıntılarda yok.
- AN01: üç denemede de 503. **`analysis_v4` hiç cevap üretmedi.** Denenmemiş istem kabul edilmedi; etkin sürüm yine `analysis_v3`. Taslak burada: `analysis_v4_denenmedi.md`.
- `qa_v2` etkin bırakıldı; öneri budur, dondurma kararı öğrencinindir. SC01 ve ZR09 son metinle değil, 1. tur metniyle geçti.

**İstek sayıları:** Gemini üretim 14/14 (9 cevap, 5 adet 503), Groq üretim 3/4. Gömme: kayıtlı 15; durdurulan Groq AN01 için kaydı olmayan 1 istek daha olabilir.
