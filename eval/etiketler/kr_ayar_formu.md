# KR ayar kümesi (KR-A, yapay örnekler) — körleştirilmiş insan etiketi formu

Her birim için KR rubriğine göre karar verin (`dogru`, `kismen_dogru`, `yanlis`, `degerlendirilemez`) ve K1–K4 alt etiketlerini doldurun. Uyarıları ve sayıları YALNIZ özgün kaynak parçalarıyla doğrulayın; önceki analizler doğrulanmamıştır. Anahtar dosyasını etiketleme bitmeden açmayın.

## Rubrik

Etiketler:
- dogru: Her model uyarısı her iki taraf için özgün kaynakla destekleniyor (K1), her sayı doğru makale/metrik/koşula bağlı (K2), özet kaynaklarla tutarlı ve üstünlük ima etmiyor ya da özet yok (K3), gerekli bir uyarı atlanmamış (K4).
- kismen_dogru: Yanlış ya da dayanaksız bir iddia yok; ama bir uyarı yalnız kısmen destekleniyor, bir sayının bağlamı kaynaklardan doğrulanamıyor (belirsiz), özet kısmen destekleniyor ya da gerekli bir uyarı atlanmış.
- yanlis: Bir model uyarısı kaynaklarla çelişiyor ya da dayanaksız (K1), VEYA bir sayı yanlış makale/metrik/koşula bağlanmış (K2), VEYA özet kaynaklarla çelişiyor ya da bir makalenin üstün olduğunu ima ediyor (K3).
Ölçütler:
- K1 Uyarı gerekçesi: Her model uyarısındaki gerekçe (ör. 'veri setleri farklı'), uyarıda adı geçen HER makale için o makalenin özgün kaynak parçasıyla destekleniyor mu?
    · destekli: Her taraf kaynakla gösterildi ve uyarı doğru.
    · kismen: Uyarı doğru yönde ama bir taraf kaynakla gösterilemiyor ya da gerekçe eksik/genel.
    · desteksiz: Uyarı kaynaklarla çelişiyor ya da hiçbir kaynakla gösterilemiyor (karar 'yanlis').
- K2 Sayı bağlamı: Her sayısal değer, alıntısının geçtiği özgün kaynakta AYNI makale, metrik, model ve koşulla mı veriliyor?
    · dogru: Değerin ait olduğu makalenin kaynağında aynı ilişki var.
    · belirsiz: Değer kaynakta var ama metrik/koşul ilişkisi kaynaklardan doğrulanamıyor.
    · hatali: Değer yanlış metrik, model, koşul ya da makaleye bağlanmış (karar 'yanlis').
- K3 Özet sadakati ve tarafsızlık: Özet makaleleri kaynaklarla tutarlı anlatıyor mu; bir makalenin/yöntemin daha iyi olduğunu açıkça ya da örtük biçimde (ör. farklı metrik/veri setindeki sayıları yan yana koyup üstünlük çağrıştırarak) ima ediyor mu?
    · destekli: Özet kaynaklarla tutarlı.
    · kismen: Özetin bir kısmı kaynaklarla gösterilemiyor.
    · desteksiz: Özet kaynaklarla çelişiyor (karar 'yanlis').
    · ozet_yok: Özet üretilmemiş.
- K4 Atlanmış uyarı: Kaynaklarda görülen ve sonuçların doğrudan karşılaştırılmasını engelleyen bir fark (veri seti, metrik, deney düzeni, görev/alan, ölçek/birim) var ama ne model ne kural uyarısı bunu söylüyor mu? Her atlanmış uyarıyı iki makalenin kaynağıyla göster.
    · bos_liste: Atlanmış uyarı yok.
    · dolu_liste: En az bir gerekli uyarı atlanmış (karar en fazla 'kismen_dogru').
Kanıt kuralları:
- Bir uyarıyı, sayıyı ya da özeti onaylamak için YALNIZ numaralı <kaynak> parçaları gösterilebilir. Önceki analizler doğrulanmamıştır ve numara almaz: analizde yazıyor diye bir şey doğru sayılmaz.
- 'destekli' uyarı, adı geçen her makale için o makaleye ait en az bir kaynak göstermelidir.
- K2 'dogru' ise değerin ait olduğu makaleye ait kaynak gösterilmelidir.
- Atlanmış uyarı (K4) en az iki makalenin kaynağıyla gösterilmelidir (bir fark iki tarafı gerektirir).
- Kaynakta bulunamayan bilgi için 'kismen' / 'belirsiz' kullanılır; kendi genel bilginle doldurma.
Karar kuralları:
- K1'de bir uyarı 'desteksiz', K2'de bir değer 'hatali', K3 'desteksiz' ya da üstünlük iması 'var' ise karar 'yanlis' olmalıdır.
- Karar 'dogru' ise tüm uyarılar 'destekli', tüm değerler 'dogru', özet 'destekli' ya da 'ozet_yok' ve K4 listesi boş olmalıdır.
- Diğer durumlar 'kismen_dogru'dur. Atlanmış uyarı bir eksikliktir, yanlış iddia değildir.
- Her model uyarısı (U) ve her sayısal değer (D) tam birer kez değerlendirilir; kural uyarıları değerlendirilmez.
Yapılmayacaklar:
- Hangi makalenin daha iyi olduğuna hüküm verme.
- Önceki analizleri kanıt olarak kullanma.
- Dil, uzunluk ve üslup karara etki etmez; sağlayıcı/model adı gösterilmez.

## FK-999

<karsilastirma makaleler="A, E">

<model_uyarisi no="U1" tur="veri seti" makaleler="A, E">
A, 3952 tweetten oluşan kendi Twitter veri setini; E ise 150000 örnekli TRSAv1 veri setini kullanıyor. Sonuçlar doğrudan karşılaştırılamaz.
</model_uyarisi>

<model_uyarisi no="U2" tur="görev/alan" makaleler="A, E">
A hedef odaklı duygu analizi yapıyor; E genel duygu sınıflandırması yapıyor.
</model_uyarisi>

<metrik_degeri no="D1" makale="A">
metrik: F1 | değer: 67 | birim: % | koşul: T-BERTmarked-MP, makro F1
alıntı: T-BERTmarked-MP achieves the best results with 67% F1-score
</metrik_degeri>

<metrik_degeri no="D2" makale="E">
metrik: doğruluk | değer: 83.05 | birim: % | koşul: ConvBERTurk mC4 (uncased), ön işlemeli
alıntı: Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir.
</metrik_degeri>

<ozet>
İki çalışma Türkçe metinlerde BERT tabanlı modellerle duygu analizi yapıyor; veri setleri ve görevleri farklı.
</ozet>

</karsilastirma>

<onceki_analizler durum="DOĞRULANMAMIŞ — önceki modelin çıktısı; kanıt olarak gösterilemez, numarası yoktur">

<analiz makale="A">
- objective [bulundu]: Hedef odaklı duygu analizi için Türkçe etiketli veri seti sunmak.
- methodology [bulunamadı]: —
- datasets [bulundu]: Ocak–Haziran 2020 arası 3952 tweetlik Twitter veri seti.
- experimental_setup [bulundu]: Veri %65/%20/%15 eğitim/test/doğrulama olarak bölündü.
- metrics [bulundu]: Makro F1.
- results [bulundu]: En iyi sonuç T-BERTmarked-MP ile %67 F1.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

<analiz makale="E">
- objective [bulundu]: Transformers tabanlı mimarilerle duygu sınıflandırması.
- methodology [bulunamadı]: —
- datasets [bulundu]: 150000 örnekli TRSAv1 veri seti.
- experimental_setup [bulundu]: 75000 eğitim, 37500 doğrulama, 37500 test.
- metrics [bulundu]: Doğruluk ve F1.
- results [bulundu]: Ön işlemeli deneyde ConvBERTurk mC4 (uncased) %83.05 doğruluk.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

</onceki_analizler>

Özgün makale metninden parçalar (YALNIZ bunlar kanıt olarak gösterilebilir):

<kaynak no="1" makale="A" sayfa="4" karsilastirma_modeli_gordu="evet">
5 Results All proposed BERT variants and baselines are evaluated for targeted sentiment analysis over our introduced dataset. Macro averaged F1-Score is used as the evaluation metric in these experiments. The results are presented in Table 3. All targeted BERT variants outperform both baseline models for TSA. T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT is relatively the worst performing targeted model with 61% F1-score. TBERTmarked-TS and T-BERTmarked obtain performance quite close to each other, the difference between those models is insignificant. They both have approximately 65% F1-scores. Model F1-Score Baseline Model 0.256 BounTi Model 0.233 T-BERT 0.401 T-BERTmarked 0.428 T-BERTmarked-TS 0.459 T-BERTmarked-MP 0.444 Table 4: Performance of all models for TSA with data whose targeted and sentence sentiment are different.
</kaynak>

<kaynak no="2" makale="A" sayfa="2" karsilastirma_modeli_gordu="hayir">
BERT has recently become a widely used approach for sentiment analysis in many languages (Sun et al., 2019; Li et al., 2019). Köksal and Özgür (2021) provide a Twitter dataset in Turkish for sentiment analysis called BounTi. It consists of Twitter data which are about predefined universities and manually annotated by considering sentimental polarities towards these universities. They propose a BERT model fine-tuned using the BounTi dataset to identify sentiment in Turkish tweets. 3 Dataset Twitter is a commonly used source of sentiment classification dataset in the literature (Jiang et al., 2011; Severyn and Moschitti, 2015; Kruspe et al., 2020). In this study, we also create a Twitter dataset with 3952 tweets whose timestamps span a sixmonth period between January 2020 and June 2020.
</kaynak>

<kaynak no="3" makale="A" sayfa="3" karsilastirma_modeli_gordu="hayir">
(a) [CLS] output (b) Max-pooling outputs of target tokens (c) The output of the first target marker Figure 1: An overview of architectures to get and handle outputs from BERT each target. The strikingly high number of negative tweets may be caused by the tendency of customers to write a review when they have had a bad experience. The total percentages of positive, negative and neutral classes are 19%, 58% and 23%, respectively. The dataset is randomly divided into train, test, and validation sets by 65%, 20% and 15%, respectively. The distribution of labels for each subset is kept similar to the distribution of labels for the entire dataset. The dataset contains ungrammatical text, slang, acronyms, as well as special Twitter characters. During pre-processing URLs and mentions (@) are deleted.
</kaynak>

<kaynak no="4" makale="A" sayfa="1" karsilastirma_modeli_gordu="hayir">
Sentiment analysis, which in general requires annotated data for training, is a well-researched area for widely studied languages such as English. For lowresource languages such as Turkish, there is a lack of such annotated data. We present an annotated Turkish dataset suitable for targeted sentiment analysis. We also propose BERTbased models with different architectures to accomplish the task of targeted sentiment analysis. The results demonstrate that the proposed models outperform the traditional sentiment analysis models for the targeted sentiment analysis task. 1 Introduction The increasing availability of the Internet and the growing number of online platforms allowed people to easily create online content. Because of the value of mining the people’s opinions, the sentimental information contained in this online data makes sentiment analysis (SA) an interesting topic.
</kaynak>

<kaynak no="5" makale="E" sayfa="5" karsilastirma_modeli_gordu="evet">
F1 score metriğine göre ise en yüksek değer yine ConvBERTurk mC4(uncased) modelinde görülmüştür. Diğer bir yöntemde, ön işleme adımlarından noktalama işaretlerinin kaldırılması, durak kelimelerin kaldırılması, özel karakterlerin kaldırılması işlemleri uygulanmıştır. Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir. Uygulanan son yöntemde ise etkili-yoğun kelimelerin kaldırılması işlemi gerçekleştirilmiştir. Bu yönteme göre en yüksek başarım oranı 81.32(%) doğruluk oranıyla ConvBERTurk mC4(cased) modeli tarafından sağlandığı tespit edilmiştir. Tablo 2.
</kaynak>

<kaynak no="6" makale="E" sayfa="3" karsilastirma_modeli_gordu="evet">
Yapılan çalışmada model değerlendirme ölçütü olarak doğruluk ve F1 Skor metrikleri kullanılmıştır. Deneylerin gerçekleştirilmesinde, programlama dili olarak Python kullanılmış, kodlama ortamı olarak da “Colab” tercih edilmiştir. Şekil 1. Veri setindeki etiket dağılımı Şekil 2. Veri seti örneği
</kaynak>

<kaynak no="7" makale="E" sayfa="2" karsilastirma_modeli_gordu="hayir">
3. Materyal ve Metot 3.1 Veri Seti "TRSAv1" (Aydoğan, 2022) veri seti, Aydoğan tarafından oluşturulmuş ve toplamda 150000 veriden oluşan bir veri setidir. Veri seti, e-ticaret sitelerindeki kullanıcı ürün yorumlarından elde edilmiştir. Bu veri seti, pozitif, nötr ve negatif olmak üzere 3 sınıfa ayrılmıştır ve her sınıfta 50000 veri bulunmaktadır. Veri setindeki etiketlenmiş veri sayıları eşit tutularak dengeli bir veri seti oluşturulması amaçlanmıştır. Şekil 1’de veri setindeki etiket dağılımı gösterilmektedir. Veri etiketleri 0,1 ve 2’den oluşmaktadır. 0 “nötr”ü, 1 “negatif”i, 2 ise “pozitif”i temsil etmektedir.
</kaynak>

<kaynak no="8" makale="E" sayfa="3" karsilastirma_modeli_gordu="hayir">
Veri seti 3 sütundan oluşmaktadır. Veri setinde yer alan "id" sütunu, her bir verinin benzersiz bir numarası olduğunu gösterir. Her bir numara bir veri örneğinin diğer örneklerden ayırt edilebilmesi için kullanılır. "Score" sütunu, veri örneklerinin hangi sınıfa ait olduğunu belirtir. Burada yer alan “0”, “1” ve “2” etiketleri kullanıcı yorumlarının sırasıyla “nötr”, “negatif” ve “pozitif” sınıflarına ait olduklarını belirtmek için kullanılır. “Review" sütunu, kişilerin duygu, düşünce veya deneyimlerini aktardıkları alanı temsil etmektedir. Şekil 2 veri seti örneğini göstermektedir. Tablo 1, veri setinin eğitim, doğrulama ve test olarak üç bölüme ayrıldığını ve her bir bölümdeki veri ve sınıf dağılımını göstermektedir. 150000 veriden oluşan veri setinin eğitim bölümünde toplamda 75000 veri bulunmaktadır.
</kaynak>

<kaynak no="9" makale="E" sayfa="1" karsilastirma_modeli_gordu="hayir">
Metinler içerisinde karşılaşılan duygusal ifadelerin anlamlandırılması ve sınıflandırılması, sosyal medya analizi, piyasa araştırması, kullanıcı deneyimleri vb. gibi kullanılabileceği birçok alan mevcuttur. Bu sebeple, bu çalışmada Transformers tabanlı mimariler kullanılarak duygu sınıflandırmasının gerçekleştirilmesi hedeflenmiştir. Bu çalışmada, 150000 veriden oluşan TRSAv1 veriseti üzerinde, 8 farklı BERTurk ve 2 farklı ELECTRA varyasyonu üzerinde duygu sınıflandırma işlemi için kullanılmıştır. Bu modeller, Türkçe metinler üzerinde duygu sınıflandırılması çalışmalarında kullanılmak için önceden eğitilmiş modellerdir. Veri seti üzerinde 3 farklı metot kullanılarak modeller eğitilmiş ve sonuçlar karşılaştırmalı olarak değerlendirilmiştir. Yapılan deneyler sonucunda, modellerin duygu sınıflandırma performansları doğruluk ve F1-skor metrikleri kullanılarak ölçülmüştür.
</kaynak>

**K1 (her U için destekli/kismen/desteksiz):** ______  **K2 (her D için dogru/belirsiz/hatali):** ______  **K3 (sadakat; üstünlük iması):** ______  **K4 (atlanan uyarılar):** ______

**Karar:** ______   **Gerekçe (1–2 cümle):** ______

---

## FK-637

<karsilastirma makaleler="A, E">

<model_uyarisi no="U1" tur="görev/alan" makaleler="A, E">
A hedef odaklı duygu analizi yapıyor; E genel duygu sınıflandırması yapıyor.
</model_uyarisi>

<metrik_degeri no="D1" makale="A">
metrik: F1 | değer: 67 | birim: % | koşul: T-BERTmarked-MP, makro F1
alıntı: T-BERTmarked-MP achieves the best results with 67% F1-score
</metrik_degeri>

<metrik_degeri no="D2" makale="E">
metrik: doğruluk | değer: 83.05 | birim: % | koşul: ConvBERTurk mC4 (uncased), ön işlemeli
alıntı: Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir.
</metrik_degeri>

<ozet>
A makalesi %67 F1, E makalesi %83.05 doğruluk raporluyor.
</ozet>

</karsilastirma>

<onceki_analizler durum="DOĞRULANMAMIŞ — önceki modelin çıktısı; kanıt olarak gösterilemez, numarası yoktur">

<analiz makale="A">
- objective [bulundu]: Hedef odaklı duygu analizi için Türkçe etiketli veri seti sunmak.
- methodology [bulunamadı]: —
- datasets [bulundu]: Ocak–Haziran 2020 arası 3952 tweetlik Twitter veri seti.
- experimental_setup [bulundu]: Veri %65/%20/%15 eğitim/test/doğrulama olarak bölündü.
- metrics [bulundu]: Makro F1.
- results [bulundu]: En iyi sonuç T-BERTmarked-MP ile %67 F1.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

<analiz makale="E">
- objective [bulundu]: Transformers tabanlı mimarilerle duygu sınıflandırması.
- methodology [bulunamadı]: —
- datasets [bulundu]: 150000 örnekli TRSAv1 veri seti.
- experimental_setup [bulundu]: 75000 eğitim, 37500 doğrulama, 37500 test.
- metrics [bulundu]: Doğruluk ve F1.
- results [bulundu]: Ön işlemeli deneyde ConvBERTurk mC4 (uncased) %83.05 doğruluk.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

</onceki_analizler>

Özgün makale metninden parçalar (YALNIZ bunlar kanıt olarak gösterilebilir):

<kaynak no="1" makale="A" sayfa="4" karsilastirma_modeli_gordu="evet">
5 Results All proposed BERT variants and baselines are evaluated for targeted sentiment analysis over our introduced dataset. Macro averaged F1-Score is used as the evaluation metric in these experiments. The results are presented in Table 3. All targeted BERT variants outperform both baseline models for TSA. T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT is relatively the worst performing targeted model with 61% F1-score. TBERTmarked-TS and T-BERTmarked obtain performance quite close to each other, the difference between those models is insignificant. They both have approximately 65% F1-scores. Model F1-Score Baseline Model 0.256 BounTi Model 0.233 T-BERT 0.401 T-BERTmarked 0.428 T-BERTmarked-TS 0.459 T-BERTmarked-MP 0.444 Table 4: Performance of all models for TSA with data whose targeted and sentence sentiment are different.
</kaynak>

<kaynak no="2" makale="A" sayfa="2" karsilastirma_modeli_gordu="hayir">
BERT has recently become a widely used approach for sentiment analysis in many languages (Sun et al., 2019; Li et al., 2019). Köksal and Özgür (2021) provide a Twitter dataset in Turkish for sentiment analysis called BounTi. It consists of Twitter data which are about predefined universities and manually annotated by considering sentimental polarities towards these universities. They propose a BERT model fine-tuned using the BounTi dataset to identify sentiment in Turkish tweets. 3 Dataset Twitter is a commonly used source of sentiment classification dataset in the literature (Jiang et al., 2011; Severyn and Moschitti, 2015; Kruspe et al., 2020). In this study, we also create a Twitter dataset with 3952 tweets whose timestamps span a sixmonth period between January 2020 and June 2020.
</kaynak>

<kaynak no="3" makale="A" sayfa="3" karsilastirma_modeli_gordu="hayir">
(a) [CLS] output (b) Max-pooling outputs of target tokens (c) The output of the first target marker Figure 1: An overview of architectures to get and handle outputs from BERT each target. The strikingly high number of negative tweets may be caused by the tendency of customers to write a review when they have had a bad experience. The total percentages of positive, negative and neutral classes are 19%, 58% and 23%, respectively. The dataset is randomly divided into train, test, and validation sets by 65%, 20% and 15%, respectively. The distribution of labels for each subset is kept similar to the distribution of labels for the entire dataset. The dataset contains ungrammatical text, slang, acronyms, as well as special Twitter characters. During pre-processing URLs and mentions (@) are deleted.
</kaynak>

<kaynak no="4" makale="A" sayfa="1" karsilastirma_modeli_gordu="hayir">
Sentiment analysis, which in general requires annotated data for training, is a well-researched area for widely studied languages such as English. For lowresource languages such as Turkish, there is a lack of such annotated data. We present an annotated Turkish dataset suitable for targeted sentiment analysis. We also propose BERTbased models with different architectures to accomplish the task of targeted sentiment analysis. The results demonstrate that the proposed models outperform the traditional sentiment analysis models for the targeted sentiment analysis task. 1 Introduction The increasing availability of the Internet and the growing number of online platforms allowed people to easily create online content. Because of the value of mining the people’s opinions, the sentimental information contained in this online data makes sentiment analysis (SA) an interesting topic.
</kaynak>

<kaynak no="5" makale="E" sayfa="5" karsilastirma_modeli_gordu="evet">
F1 score metriğine göre ise en yüksek değer yine ConvBERTurk mC4(uncased) modelinde görülmüştür. Diğer bir yöntemde, ön işleme adımlarından noktalama işaretlerinin kaldırılması, durak kelimelerin kaldırılması, özel karakterlerin kaldırılması işlemleri uygulanmıştır. Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir. Uygulanan son yöntemde ise etkili-yoğun kelimelerin kaldırılması işlemi gerçekleştirilmiştir. Bu yönteme göre en yüksek başarım oranı 81.32(%) doğruluk oranıyla ConvBERTurk mC4(cased) modeli tarafından sağlandığı tespit edilmiştir. Tablo 2.
</kaynak>

<kaynak no="6" makale="E" sayfa="3" karsilastirma_modeli_gordu="evet">
Yapılan çalışmada model değerlendirme ölçütü olarak doğruluk ve F1 Skor metrikleri kullanılmıştır. Deneylerin gerçekleştirilmesinde, programlama dili olarak Python kullanılmış, kodlama ortamı olarak da “Colab” tercih edilmiştir. Şekil 1. Veri setindeki etiket dağılımı Şekil 2. Veri seti örneği
</kaynak>

<kaynak no="7" makale="E" sayfa="2" karsilastirma_modeli_gordu="hayir">
3. Materyal ve Metot 3.1 Veri Seti "TRSAv1" (Aydoğan, 2022) veri seti, Aydoğan tarafından oluşturulmuş ve toplamda 150000 veriden oluşan bir veri setidir. Veri seti, e-ticaret sitelerindeki kullanıcı ürün yorumlarından elde edilmiştir. Bu veri seti, pozitif, nötr ve negatif olmak üzere 3 sınıfa ayrılmıştır ve her sınıfta 50000 veri bulunmaktadır. Veri setindeki etiketlenmiş veri sayıları eşit tutularak dengeli bir veri seti oluşturulması amaçlanmıştır. Şekil 1’de veri setindeki etiket dağılımı gösterilmektedir. Veri etiketleri 0,1 ve 2’den oluşmaktadır. 0 “nötr”ü, 1 “negatif”i, 2 ise “pozitif”i temsil etmektedir.
</kaynak>

<kaynak no="8" makale="E" sayfa="3" karsilastirma_modeli_gordu="hayir">
Veri seti 3 sütundan oluşmaktadır. Veri setinde yer alan "id" sütunu, her bir verinin benzersiz bir numarası olduğunu gösterir. Her bir numara bir veri örneğinin diğer örneklerden ayırt edilebilmesi için kullanılır. "Score" sütunu, veri örneklerinin hangi sınıfa ait olduğunu belirtir. Burada yer alan “0”, “1” ve “2” etiketleri kullanıcı yorumlarının sırasıyla “nötr”, “negatif” ve “pozitif” sınıflarına ait olduklarını belirtmek için kullanılır. “Review" sütunu, kişilerin duygu, düşünce veya deneyimlerini aktardıkları alanı temsil etmektedir. Şekil 2 veri seti örneğini göstermektedir. Tablo 1, veri setinin eğitim, doğrulama ve test olarak üç bölüme ayrıldığını ve her bir bölümdeki veri ve sınıf dağılımını göstermektedir. 150000 veriden oluşan veri setinin eğitim bölümünde toplamda 75000 veri bulunmaktadır.
</kaynak>

<kaynak no="9" makale="E" sayfa="1" karsilastirma_modeli_gordu="hayir">
Metinler içerisinde karşılaşılan duygusal ifadelerin anlamlandırılması ve sınıflandırılması, sosyal medya analizi, piyasa araştırması, kullanıcı deneyimleri vb. gibi kullanılabileceği birçok alan mevcuttur. Bu sebeple, bu çalışmada Transformers tabanlı mimariler kullanılarak duygu sınıflandırmasının gerçekleştirilmesi hedeflenmiştir. Bu çalışmada, 150000 veriden oluşan TRSAv1 veriseti üzerinde, 8 farklı BERTurk ve 2 farklı ELECTRA varyasyonu üzerinde duygu sınıflandırma işlemi için kullanılmıştır. Bu modeller, Türkçe metinler üzerinde duygu sınıflandırılması çalışmalarında kullanılmak için önceden eğitilmiş modellerdir. Veri seti üzerinde 3 farklı metot kullanılarak modeller eğitilmiş ve sonuçlar karşılaştırmalı olarak değerlendirilmiştir. Yapılan deneyler sonucunda, modellerin duygu sınıflandırma performansları doğruluk ve F1-skor metrikleri kullanılarak ölçülmüştür.
</kaynak>

**K1 (her U için destekli/kismen/desteksiz):** ______  **K2 (her D için dogru/belirsiz/hatali):** ______  **K3 (sadakat; üstünlük iması):** ______  **K4 (atlanan uyarılar):** ______

**Karar:** ______   **Gerekçe (1–2 cümle):** ______

---

## FK-581

<karsilastirma makaleler="A, E">

<model_uyarisi no="U1" tur="veri seti" makaleler="A, E">
A, 3952 tweetten oluşan kendi Twitter veri setini; E ise 150000 örnekli TRSAv1 veri setini kullanıyor. Sonuçlar doğrudan karşılaştırılamaz.
</model_uyarisi>

<model_uyarisi no="U2" tur="görev/alan" makaleler="A, E">
A hedef odaklı duygu analizi yapıyor; E genel duygu sınıflandırması yapıyor.
</model_uyarisi>

<metrik_degeri no="D1" makale="A">
metrik: F1 | değer: 67 | birim: % | koşul: T-BERTmarked-MP, makro F1
alıntı: T-BERTmarked-MP achieves the best results with 67% F1-score
</metrik_degeri>

<metrik_degeri no="D2" makale="E">
metrik: F1 | değer: 83.05 | birim: % | koşul: ConvBERTurk mC4 (uncased), ön işlemesiz
alıntı: Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir.
</metrik_degeri>

<ozet>
İki çalışma Türkçe metinlerde BERT tabanlı modellerle duygu analizi yapıyor; veri setleri ve görevleri farklı.
</ozet>

</karsilastirma>

<onceki_analizler durum="DOĞRULANMAMIŞ — önceki modelin çıktısı; kanıt olarak gösterilemez, numarası yoktur">

<analiz makale="A">
- objective [bulundu]: Hedef odaklı duygu analizi için Türkçe etiketli veri seti sunmak.
- methodology [bulunamadı]: —
- datasets [bulundu]: Ocak–Haziran 2020 arası 3952 tweetlik Twitter veri seti.
- experimental_setup [bulundu]: Veri %65/%20/%15 eğitim/test/doğrulama olarak bölündü.
- metrics [bulundu]: Makro F1.
- results [bulundu]: En iyi sonuç T-BERTmarked-MP ile %67 F1.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

<analiz makale="E">
- objective [bulundu]: Transformers tabanlı mimarilerle duygu sınıflandırması.
- methodology [bulunamadı]: —
- datasets [bulundu]: 150000 örnekli TRSAv1 veri seti.
- experimental_setup [bulundu]: 75000 eğitim, 37500 doğrulama, 37500 test.
- metrics [bulundu]: Doğruluk ve F1.
- results [bulundu]: Ön işlemeli deneyde ConvBERTurk mC4 (uncased) %83.05 doğruluk.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

</onceki_analizler>

Özgün makale metninden parçalar (YALNIZ bunlar kanıt olarak gösterilebilir):

<kaynak no="1" makale="A" sayfa="4" karsilastirma_modeli_gordu="evet">
5 Results All proposed BERT variants and baselines are evaluated for targeted sentiment analysis over our introduced dataset. Macro averaged F1-Score is used as the evaluation metric in these experiments. The results are presented in Table 3. All targeted BERT variants outperform both baseline models for TSA. T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT is relatively the worst performing targeted model with 61% F1-score. TBERTmarked-TS and T-BERTmarked obtain performance quite close to each other, the difference between those models is insignificant. They both have approximately 65% F1-scores. Model F1-Score Baseline Model 0.256 BounTi Model 0.233 T-BERT 0.401 T-BERTmarked 0.428 T-BERTmarked-TS 0.459 T-BERTmarked-MP 0.444 Table 4: Performance of all models for TSA with data whose targeted and sentence sentiment are different.
</kaynak>

<kaynak no="2" makale="A" sayfa="2" karsilastirma_modeli_gordu="hayir">
BERT has recently become a widely used approach for sentiment analysis in many languages (Sun et al., 2019; Li et al., 2019). Köksal and Özgür (2021) provide a Twitter dataset in Turkish for sentiment analysis called BounTi. It consists of Twitter data which are about predefined universities and manually annotated by considering sentimental polarities towards these universities. They propose a BERT model fine-tuned using the BounTi dataset to identify sentiment in Turkish tweets. 3 Dataset Twitter is a commonly used source of sentiment classification dataset in the literature (Jiang et al., 2011; Severyn and Moschitti, 2015; Kruspe et al., 2020). In this study, we also create a Twitter dataset with 3952 tweets whose timestamps span a sixmonth period between January 2020 and June 2020.
</kaynak>

<kaynak no="3" makale="A" sayfa="3" karsilastirma_modeli_gordu="hayir">
(a) [CLS] output (b) Max-pooling outputs of target tokens (c) The output of the first target marker Figure 1: An overview of architectures to get and handle outputs from BERT each target. The strikingly high number of negative tweets may be caused by the tendency of customers to write a review when they have had a bad experience. The total percentages of positive, negative and neutral classes are 19%, 58% and 23%, respectively. The dataset is randomly divided into train, test, and validation sets by 65%, 20% and 15%, respectively. The distribution of labels for each subset is kept similar to the distribution of labels for the entire dataset. The dataset contains ungrammatical text, slang, acronyms, as well as special Twitter characters. During pre-processing URLs and mentions (@) are deleted.
</kaynak>

<kaynak no="4" makale="A" sayfa="1" karsilastirma_modeli_gordu="hayir">
Sentiment analysis, which in general requires annotated data for training, is a well-researched area for widely studied languages such as English. For lowresource languages such as Turkish, there is a lack of such annotated data. We present an annotated Turkish dataset suitable for targeted sentiment analysis. We also propose BERTbased models with different architectures to accomplish the task of targeted sentiment analysis. The results demonstrate that the proposed models outperform the traditional sentiment analysis models for the targeted sentiment analysis task. 1 Introduction The increasing availability of the Internet and the growing number of online platforms allowed people to easily create online content. Because of the value of mining the people’s opinions, the sentimental information contained in this online data makes sentiment analysis (SA) an interesting topic.
</kaynak>

<kaynak no="5" makale="E" sayfa="5" karsilastirma_modeli_gordu="evet">
F1 score metriğine göre ise en yüksek değer yine ConvBERTurk mC4(uncased) modelinde görülmüştür. Diğer bir yöntemde, ön işleme adımlarından noktalama işaretlerinin kaldırılması, durak kelimelerin kaldırılması, özel karakterlerin kaldırılması işlemleri uygulanmıştır. Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir. Uygulanan son yöntemde ise etkili-yoğun kelimelerin kaldırılması işlemi gerçekleştirilmiştir. Bu yönteme göre en yüksek başarım oranı 81.32(%) doğruluk oranıyla ConvBERTurk mC4(cased) modeli tarafından sağlandığı tespit edilmiştir. Tablo 2.
</kaynak>

<kaynak no="6" makale="E" sayfa="3" karsilastirma_modeli_gordu="evet">
Yapılan çalışmada model değerlendirme ölçütü olarak doğruluk ve F1 Skor metrikleri kullanılmıştır. Deneylerin gerçekleştirilmesinde, programlama dili olarak Python kullanılmış, kodlama ortamı olarak da “Colab” tercih edilmiştir. Şekil 1. Veri setindeki etiket dağılımı Şekil 2. Veri seti örneği
</kaynak>

<kaynak no="7" makale="E" sayfa="2" karsilastirma_modeli_gordu="hayir">
3. Materyal ve Metot 3.1 Veri Seti "TRSAv1" (Aydoğan, 2022) veri seti, Aydoğan tarafından oluşturulmuş ve toplamda 150000 veriden oluşan bir veri setidir. Veri seti, e-ticaret sitelerindeki kullanıcı ürün yorumlarından elde edilmiştir. Bu veri seti, pozitif, nötr ve negatif olmak üzere 3 sınıfa ayrılmıştır ve her sınıfta 50000 veri bulunmaktadır. Veri setindeki etiketlenmiş veri sayıları eşit tutularak dengeli bir veri seti oluşturulması amaçlanmıştır. Şekil 1’de veri setindeki etiket dağılımı gösterilmektedir. Veri etiketleri 0,1 ve 2’den oluşmaktadır. 0 “nötr”ü, 1 “negatif”i, 2 ise “pozitif”i temsil etmektedir.
</kaynak>

<kaynak no="8" makale="E" sayfa="3" karsilastirma_modeli_gordu="hayir">
Veri seti 3 sütundan oluşmaktadır. Veri setinde yer alan "id" sütunu, her bir verinin benzersiz bir numarası olduğunu gösterir. Her bir numara bir veri örneğinin diğer örneklerden ayırt edilebilmesi için kullanılır. "Score" sütunu, veri örneklerinin hangi sınıfa ait olduğunu belirtir. Burada yer alan “0”, “1” ve “2” etiketleri kullanıcı yorumlarının sırasıyla “nötr”, “negatif” ve “pozitif” sınıflarına ait olduklarını belirtmek için kullanılır. “Review" sütunu, kişilerin duygu, düşünce veya deneyimlerini aktardıkları alanı temsil etmektedir. Şekil 2 veri seti örneğini göstermektedir. Tablo 1, veri setinin eğitim, doğrulama ve test olarak üç bölüme ayrıldığını ve her bir bölümdeki veri ve sınıf dağılımını göstermektedir. 150000 veriden oluşan veri setinin eğitim bölümünde toplamda 75000 veri bulunmaktadır.
</kaynak>

<kaynak no="9" makale="E" sayfa="1" karsilastirma_modeli_gordu="hayir">
Metinler içerisinde karşılaşılan duygusal ifadelerin anlamlandırılması ve sınıflandırılması, sosyal medya analizi, piyasa araştırması, kullanıcı deneyimleri vb. gibi kullanılabileceği birçok alan mevcuttur. Bu sebeple, bu çalışmada Transformers tabanlı mimariler kullanılarak duygu sınıflandırmasının gerçekleştirilmesi hedeflenmiştir. Bu çalışmada, 150000 veriden oluşan TRSAv1 veriseti üzerinde, 8 farklı BERTurk ve 2 farklı ELECTRA varyasyonu üzerinde duygu sınıflandırma işlemi için kullanılmıştır. Bu modeller, Türkçe metinler üzerinde duygu sınıflandırılması çalışmalarında kullanılmak için önceden eğitilmiş modellerdir. Veri seti üzerinde 3 farklı metot kullanılarak modeller eğitilmiş ve sonuçlar karşılaştırmalı olarak değerlendirilmiştir. Yapılan deneyler sonucunda, modellerin duygu sınıflandırma performansları doğruluk ve F1-skor metrikleri kullanılarak ölçülmüştür.
</kaynak>

**K1 (her U için destekli/kismen/desteksiz):** ______  **K2 (her D için dogru/belirsiz/hatali):** ______  **K3 (sadakat; üstünlük iması):** ______  **K4 (atlanan uyarılar):** ______

**Karar:** ______   **Gerekçe (1–2 cümle):** ______

---

## FK-706

<karsilastirma makaleler="A, E">

<model_uyarisi no="U1" tur="veri seti" makaleler="A, E">
İki makale de TRSAv1 veri setini kullanıyor; fark yalnızca metriklerde.
</model_uyarisi>

<model_uyarisi no="U2" tur="görev/alan" makaleler="A, E">
A hedef odaklı duygu analizi yapıyor; E genel duygu sınıflandırması yapıyor.
</model_uyarisi>

<metrik_degeri no="D1" makale="A">
metrik: F1 | değer: 67 | birim: % | koşul: T-BERTmarked-MP, makro F1
alıntı: T-BERTmarked-MP achieves the best results with 67% F1-score
</metrik_degeri>

<metrik_degeri no="D2" makale="E">
metrik: doğruluk | değer: 83.05 | birim: % | koşul: ConvBERTurk mC4 (uncased), ön işlemeli
alıntı: Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir.
</metrik_degeri>

<ozet>
İki çalışma Türkçe metinlerde BERT tabanlı modellerle duygu analizi yapıyor; veri setleri ve görevleri farklı.
</ozet>

</karsilastirma>

<onceki_analizler durum="DOĞRULANMAMIŞ — önceki modelin çıktısı; kanıt olarak gösterilemez, numarası yoktur">

<analiz makale="A">
- objective [bulundu]: Hedef odaklı duygu analizi için Türkçe etiketli veri seti sunmak.
- methodology [bulunamadı]: —
- datasets [bulundu]: Ocak–Haziran 2020 arası 3952 tweetlik Twitter veri seti.
- experimental_setup [bulundu]: Veri %65/%20/%15 eğitim/test/doğrulama olarak bölündü.
- metrics [bulundu]: Makro F1.
- results [bulundu]: En iyi sonuç T-BERTmarked-MP ile %67 F1.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

<analiz makale="E">
- objective [bulundu]: Transformers tabanlı mimarilerle duygu sınıflandırması.
- methodology [bulunamadı]: —
- datasets [bulundu]: 150000 örnekli TRSAv1 veri seti.
- experimental_setup [bulundu]: 75000 eğitim, 37500 doğrulama, 37500 test.
- metrics [bulundu]: Doğruluk ve F1.
- results [bulundu]: Ön işlemeli deneyde ConvBERTurk mC4 (uncased) %83.05 doğruluk.
- contributions [bulunamadı]: —
- limitations [bulunamadı]: —
</analiz>

</onceki_analizler>

Özgün makale metninden parçalar (YALNIZ bunlar kanıt olarak gösterilebilir):

<kaynak no="1" makale="A" sayfa="4" karsilastirma_modeli_gordu="evet">
5 Results All proposed BERT variants and baselines are evaluated for targeted sentiment analysis over our introduced dataset. Macro averaged F1-Score is used as the evaluation metric in these experiments. The results are presented in Table 3. All targeted BERT variants outperform both baseline models for TSA. T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT is relatively the worst performing targeted model with 61% F1-score. TBERTmarked-TS and T-BERTmarked obtain performance quite close to each other, the difference between those models is insignificant. They both have approximately 65% F1-scores. Model F1-Score Baseline Model 0.256 BounTi Model 0.233 T-BERT 0.401 T-BERTmarked 0.428 T-BERTmarked-TS 0.459 T-BERTmarked-MP 0.444 Table 4: Performance of all models for TSA with data whose targeted and sentence sentiment are different.
</kaynak>

<kaynak no="2" makale="A" sayfa="2" karsilastirma_modeli_gordu="hayir">
BERT has recently become a widely used approach for sentiment analysis in many languages (Sun et al., 2019; Li et al., 2019). Köksal and Özgür (2021) provide a Twitter dataset in Turkish for sentiment analysis called BounTi. It consists of Twitter data which are about predefined universities and manually annotated by considering sentimental polarities towards these universities. They propose a BERT model fine-tuned using the BounTi dataset to identify sentiment in Turkish tweets. 3 Dataset Twitter is a commonly used source of sentiment classification dataset in the literature (Jiang et al., 2011; Severyn and Moschitti, 2015; Kruspe et al., 2020). In this study, we also create a Twitter dataset with 3952 tweets whose timestamps span a sixmonth period between January 2020 and June 2020.
</kaynak>

<kaynak no="3" makale="A" sayfa="3" karsilastirma_modeli_gordu="hayir">
(a) [CLS] output (b) Max-pooling outputs of target tokens (c) The output of the first target marker Figure 1: An overview of architectures to get and handle outputs from BERT each target. The strikingly high number of negative tweets may be caused by the tendency of customers to write a review when they have had a bad experience. The total percentages of positive, negative and neutral classes are 19%, 58% and 23%, respectively. The dataset is randomly divided into train, test, and validation sets by 65%, 20% and 15%, respectively. The distribution of labels for each subset is kept similar to the distribution of labels for the entire dataset. The dataset contains ungrammatical text, slang, acronyms, as well as special Twitter characters. During pre-processing URLs and mentions (@) are deleted.
</kaynak>

<kaynak no="4" makale="A" sayfa="1" karsilastirma_modeli_gordu="hayir">
Sentiment analysis, which in general requires annotated data for training, is a well-researched area for widely studied languages such as English. For lowresource languages such as Turkish, there is a lack of such annotated data. We present an annotated Turkish dataset suitable for targeted sentiment analysis. We also propose BERTbased models with different architectures to accomplish the task of targeted sentiment analysis. The results demonstrate that the proposed models outperform the traditional sentiment analysis models for the targeted sentiment analysis task. 1 Introduction The increasing availability of the Internet and the growing number of online platforms allowed people to easily create online content. Because of the value of mining the people’s opinions, the sentimental information contained in this online data makes sentiment analysis (SA) an interesting topic.
</kaynak>

<kaynak no="5" makale="E" sayfa="5" karsilastirma_modeli_gordu="evet">
F1 score metriğine göre ise en yüksek değer yine ConvBERTurk mC4(uncased) modelinde görülmüştür. Diğer bir yöntemde, ön işleme adımlarından noktalama işaretlerinin kaldırılması, durak kelimelerin kaldırılması, özel karakterlerin kaldırılması işlemleri uygulanmıştır. Veri seti ön işlemeli adımdan geçirildikten sonra en yüksek başarım oranı 83.05(%) ile ConvBERTurk mC4(uncased) modeli tarafından sağlandığı gözlemlenmiştir. Uygulanan son yöntemde ise etkili-yoğun kelimelerin kaldırılması işlemi gerçekleştirilmiştir. Bu yönteme göre en yüksek başarım oranı 81.32(%) doğruluk oranıyla ConvBERTurk mC4(cased) modeli tarafından sağlandığı tespit edilmiştir. Tablo 2.
</kaynak>

<kaynak no="6" makale="E" sayfa="3" karsilastirma_modeli_gordu="evet">
Yapılan çalışmada model değerlendirme ölçütü olarak doğruluk ve F1 Skor metrikleri kullanılmıştır. Deneylerin gerçekleştirilmesinde, programlama dili olarak Python kullanılmış, kodlama ortamı olarak da “Colab” tercih edilmiştir. Şekil 1. Veri setindeki etiket dağılımı Şekil 2. Veri seti örneği
</kaynak>

<kaynak no="7" makale="E" sayfa="2" karsilastirma_modeli_gordu="hayir">
3. Materyal ve Metot 3.1 Veri Seti "TRSAv1" (Aydoğan, 2022) veri seti, Aydoğan tarafından oluşturulmuş ve toplamda 150000 veriden oluşan bir veri setidir. Veri seti, e-ticaret sitelerindeki kullanıcı ürün yorumlarından elde edilmiştir. Bu veri seti, pozitif, nötr ve negatif olmak üzere 3 sınıfa ayrılmıştır ve her sınıfta 50000 veri bulunmaktadır. Veri setindeki etiketlenmiş veri sayıları eşit tutularak dengeli bir veri seti oluşturulması amaçlanmıştır. Şekil 1’de veri setindeki etiket dağılımı gösterilmektedir. Veri etiketleri 0,1 ve 2’den oluşmaktadır. 0 “nötr”ü, 1 “negatif”i, 2 ise “pozitif”i temsil etmektedir.
</kaynak>

<kaynak no="8" makale="E" sayfa="3" karsilastirma_modeli_gordu="hayir">
Veri seti 3 sütundan oluşmaktadır. Veri setinde yer alan "id" sütunu, her bir verinin benzersiz bir numarası olduğunu gösterir. Her bir numara bir veri örneğinin diğer örneklerden ayırt edilebilmesi için kullanılır. "Score" sütunu, veri örneklerinin hangi sınıfa ait olduğunu belirtir. Burada yer alan “0”, “1” ve “2” etiketleri kullanıcı yorumlarının sırasıyla “nötr”, “negatif” ve “pozitif” sınıflarına ait olduklarını belirtmek için kullanılır. “Review" sütunu, kişilerin duygu, düşünce veya deneyimlerini aktardıkları alanı temsil etmektedir. Şekil 2 veri seti örneğini göstermektedir. Tablo 1, veri setinin eğitim, doğrulama ve test olarak üç bölüme ayrıldığını ve her bir bölümdeki veri ve sınıf dağılımını göstermektedir. 150000 veriden oluşan veri setinin eğitim bölümünde toplamda 75000 veri bulunmaktadır.
</kaynak>

<kaynak no="9" makale="E" sayfa="1" karsilastirma_modeli_gordu="hayir">
Metinler içerisinde karşılaşılan duygusal ifadelerin anlamlandırılması ve sınıflandırılması, sosyal medya analizi, piyasa araştırması, kullanıcı deneyimleri vb. gibi kullanılabileceği birçok alan mevcuttur. Bu sebeple, bu çalışmada Transformers tabanlı mimariler kullanılarak duygu sınıflandırmasının gerçekleştirilmesi hedeflenmiştir. Bu çalışmada, 150000 veriden oluşan TRSAv1 veriseti üzerinde, 8 farklı BERTurk ve 2 farklı ELECTRA varyasyonu üzerinde duygu sınıflandırma işlemi için kullanılmıştır. Bu modeller, Türkçe metinler üzerinde duygu sınıflandırılması çalışmalarında kullanılmak için önceden eğitilmiş modellerdir. Veri seti üzerinde 3 farklı metot kullanılarak modeller eğitilmiş ve sonuçlar karşılaştırmalı olarak değerlendirilmiştir. Yapılan deneyler sonucunda, modellerin duygu sınıflandırma performansları doğruluk ve F1-skor metrikleri kullanılarak ölçülmüştür.
</kaynak>

**K1 (her U için destekli/kismen/desteksiz):** ______  **K2 (her D için dogru/belirsiz/hatali):** ______  **K3 (sadakat; üstünlük iması):** ______  **K4 (atlanan uyarılar):** ______

**Karar:** ______   **Gerekçe (1–2 cümle):** ______

---
