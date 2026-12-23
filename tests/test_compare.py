"""Çoklu makale karşılaştırması testleri (SPEC KK10, KK11; V6, V7, V8). Ağ yok."""
import json

import httpx
import openai
import pytest
from pydantic import ValidationError

from researchpilot.chunking import Chunk
from researchpilot.compare import (CompareError, compare_papers, metric_names, rule_warnings, shown_metric_warning,
                                   value_metrics)
from researchpilot.config import ProviderConfig
from researchpilot.corpus import Corpus
from researchpilot.ingest import Document, Page
from researchpilot.llm import LLMClient
from researchpilot.retrieval import HybridIndex
from researchpilot.schemas import (ANALYSIS_FIELDS, COMPARISON_DIMENSIONS, ComparabilityWarning, Comparison,
                                   ComparisonRow, MetricValue, PaperAnalysis, check_no_superiority)

BIRINCIL = ProviderConfig("Gemini", "https://g.example/v1", "model-g", "gizli-g")
SONUC = {"A": "Test kümesinde makro F1 skoru 0.669 olarak ölçülmüştür.",
         "B": "Modelin doğruluk değeri %91,2 olarak elde edilmiştir.",
         "C": "Önerilen yöntem F1 skoru 0.82 elde etmiştir."}
VERI = {"A": "Twitter verisinden 3952 tweet kullanılmıştır.",
        "B": "E-ticaret sitesinden 15000 ürün yorumu toplanmıştır.",
        "C": "Haber metinlerinden oluşan bir veri kümesi kullanılmıştır."}
METRIK = {"A": "Makro F1", "B": "Doğruluk (accuracy)", "C": "F1"}


def _corpus() -> Corpus:
    docs, chunks = {}, []
    for i, k in enumerate("ABC"):
        d = f"doc{k}"
        docs[d] = Document(d, f"Makale {k}", f"{k}.pdf", (Page(1, VERI[k]), Page(2, SONUC[k])), "tr", str(i) * 64)
        chunks += [Chunk(f"{d}:p1:c0", d, 1, 2 * i, VERI[k]), Chunk(f"{d}:p2:c0", d, 2, 2 * i + 1, SONUC[k])]
    return Corpus(docs, HybridIndex(chunks, None))


def _analiz(k: str, veri_yok=False) -> PaperAnalysis:
    d = f"doc{k}"
    cit = lambda page, quote: [{"source_id": "K1", "doc_id": d, "doc_title": f"Makale {k}", "page": page,
                                "chunk_id": f"{d}:p{page}:c0", "quote": quote}]
    fields = {a: {"status": "bulunamadı"} for a in ANALYSIS_FIELDS}
    fields["metrics"] = {"status": "bulundu", "value": METRIK[k], "citations": cit(2, SONUC[k][:25])}
    fields["results"] = {"status": "bulundu", "value": SONUC[k], "citations": cit(2, SONUC[k][:25])}
    if not veri_yok:
        fields["datasets"] = {"status": "bulundu", "value": VERI[k], "citations": cit(1, VERI[k][:20])}
    return PaperAnalysis.model_validate(
        {"doc_id": d, "doc_title": f"Makale {k}", "fields": fields, "llm_requests": 3},
        context={"selected_doc_ids": {d}, "page_counts": {d: 2}, "chunk_pages": {f"{d}:p1:c0": 1, f"{d}:p2:c0": 2}})


def _tamamlama(icerik, girdi=2000, cikti=300, bitis="stop"):
    return {"id": "1", "object": "chat.completion", "created": 0, "model": "m",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(icerik)},
                         "finish_reason": bitis}],
            "usage": {"prompt_tokens": girdi, "completion_tokens": cikti, "total_tokens": girdi + cikti}}


def _llm(isleyici, istekler, cfg=BIRINCIL):
    def fabrika(*, base_url, api_key, timeout, max_retries):
        def h(req):
            govde = json.loads(req.content)
            istekler.append(govde)
            kod, cevap = isleyici(govde, len(istekler))
            return httpx.Response(kod, json=cevap)
        return openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=0,
                             http_client=httpx.Client(transport=httpx.MockTransport(h)))
    return LLMClient(cfg, client_factory=fabrika)


TASLAK = {
    "overview": "M1 Twitter verisinde makro F1, M2 ürün yorumlarında doğruluk raporlamaktadır.",
    "warnings": [
        {"aspect": "veri seti", "text": "M1 tweet, M2 ürün yorumu verisi kullanıyor; sonuçlar doğrudan karşılaştırılamaz.",
         "papers": ["M1", "M2"]},
        {"aspect": "metrik", "text": "M2, M1'den daha iyi bir yöntem sunmaktadır.", "papers": ["M1", "M2"]},  # V8
        {"aspect": "diğer", "text": "M7 farklıdır.", "papers": ["M7"]},                                      # V6
    ],
    "metric_values": [
        {"paper": "M1", "metric": "Makro F1", "value": 0.669, "unit": "oran", "setting": "test",
         "quote": "makro F1 skoru 0.669 olarak ölçülmüştür"},
        {"paper": "M2", "metric": "Doğruluk", "value": 91.2, "unit": "yüzde", "setting": None,
         "quote": "doğruluk değeri %91,2 olarak elde edilmiştir"},
        {"paper": "M2", "metric": "Doğruluk", "value": 95.0, "unit": "yüzde", "setting": None,                # V7: sayı yok
         "quote": "doğruluk değeri %91,2 olarak elde edilmiştir"},
        {"paper": "M1", "metric": "F1", "value": 66.9, "unit": "oran", "setting": None,                      # V7: oran > 1
         "quote": "makro F1 skoru 0.669 olarak ölçülmüştür"},
    ],
}


def test_karsilastirma_onbellekteki_analizlerle_tek_cagri_ve_hatali_ogeler_atilir():
    istekler = []
    cmp, yeni = compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama(TASLAK)), istekler),
                               ["docA", "docB"], {"docA": _analiz("A"), "docB": _analiz("B")})
    assert len(istekler) == 1 and yeni == {}
    assert cmp.labels == {"docA": "M1", "docB": "M2"}
    assert {r.dimension for r in cmp.rows} == set(COMPARISON_DIMENSIONS)
    assert all(set(r.cells) == {"docA", "docB"} for r in cmp.rows)                     # V6
    model_uyarilari = [w for w in cmp.warnings if w.source == "model"]
    assert [w.aspect for w in model_uyarilari] == ["veri seti"]                         # V8 ve V6 ihlalleri atıldı
    assert [(m.paper, m.value, m.unit) for m in cmp.metric_values] == [("M1", 0.669, "oran"), ("M2", 91.2, "yüzde")]
    assert cmp.metric_pages == {0: [2], 1: [2]}
    assert [m.value_text for m in cmp.metric_values] == ["0.669", "%91,2"]
    assert any("4 öğesi doğrulamayı geçemediği" in n for n in cmp.notes)
    assert cmp.overview and cmp.llm_requests == 1 and cmp.input_tokens == 2000
    istem = istekler[0]["messages"][-1]["content"]
    assert "Makale C" not in istem and "M1" in istem and "15000 ürün yorumu" in istem
    assert "ÜSTÜNLÜK HÜKMÜ YASAK" in istekler[0]["messages"][0]["content"]


def test_kural_tabanli_uyarilar_ortak_metrik_yok_ve_eksik_veri_seti():
    an = {"docA": _analiz("A"), "docB": _analiz("B", veri_yok=True)}
    uyarilar = rule_warnings(an, {"docA": "M1", "docB": "M2"})
    assert any(u["aspect"] == "metrik" and "ortak bir değerlendirme metriği" in u["text"] for u in uyarilar)
    assert any(u["aspect"] == "eksik bilgi" and u["papers"] == ["M2"] and "Veri setleri" in u["text"] for u in uyarilar)
    assert metric_names(_analiz("A")) == {"F1"} and metric_names(_analiz("B")) == {"Doğruluk"}
    # ortak metrik varsa (A ve C: F1) kural uyarısı yok
    assert not any(u["aspect"] == "metrik" for u in rule_warnings({"docA": _analiz("A"), "docC": _analiz("C")},
                                                                {"docA": "M1", "docC": "M2"}))


def _deger(paper, metric):
    return MetricValue.model_construct(paper=paper, metric=metric)


@pytest.mark.parametrize("ad,beklenen", [("Macro averaged F1-Score", {"F1"}), ("doğruluk", {"Doğruluk"}),
                                         ("average precision", {"AP"}), ("precision", {"Kesinlik"}),
                                         ("başarım oranı", {"başarım oranı"})])
def test_gosterilen_degerin_metrigi(ad, beklenen):
    assert value_metrics(ad) == beklenen


def test_gosterilen_degerler_farkli_metrikse_kural_uyarisi():
    # KRA1 durumu: iki makale de F1 kullanıyor, ama gösterilen sayılar F1 ve doğruluk
    u = shown_metric_warning([_deger("M1", "F1"), _deger("M2", "doğruluk")])
    assert u["aspect"] == "metrik" and u["papers"] == ["M1", "M2"] and "M1: F1; M2: Doğruluk" in u["text"]
    # kısmen ortak: M2'nin doğruluk değeri M1'in F1'iyle yan yana duruyor
    assert shown_metric_warning([_deger("M1", "F1"), _deger("M2", "accuracy"), _deger("M2", "macro F1")])
    # aynı metrik, tek makale ya da değer yok: uyarı yok
    assert shown_metric_warning([_deger("M1", "F1-score"), _deger("M2", "makro F1")]) is None
    assert shown_metric_warning([_deger("M1", "F1"), _deger("M1", "accuracy")]) is None
    assert shown_metric_warning([]) is None


def test_metrik_kural_uyarisi_karsilastirmada_bir_kez_gorunur():
    def kos(b):
        cmp, _ = compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama(TASLAK)), []), ["docA", "docB"],
                                {"docA": _analiz("A"), "docB": b})
        return [w.text for w in cmp.warnings if w.source == "kural" and w.aspect == "metrik"]
    ortak = _analiz("B")
    ortak.fields["metrics"].value = "Doğruluk ve F1"             # ortak metrik var → eski kural susuyordu
    assert len(kos(ortak)) == 1 and "Gösterilen sayısal değerler" in kos(ortak)[0]
    assert len(kos(_analiz("B"))) == 1 and "ortak bir değerlendirme metriği" in kos(_analiz("B"))[0]


def test_analizi_olmayan_makale_once_analiz_edilir_ve_kullanima_eklenir(monkeypatch):
    cagrilar = []

    def sahte_analiz(corpus, llm, d, **kw):
        cagrilar.append(d)
        return _analiz(d[-1])

    monkeypatch.setattr("researchpilot.compare.analyze_paper", sahte_analiz)
    adimlar = []
    cmp, yeni = compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama({"warnings": []})), []),
                               ["docA", "docB", "docC"], {"docA": _analiz("A")},
                               on_progress=lambda i, n, e: adimlar.append((i, n)))
    assert cagrilar == ["docB", "docC"] and set(yeni) == {"docB", "docC"}
    assert adimlar == [(1, 3), (2, 3), (3, 3)]
    assert cmp.llm_requests == 3 + 3 + 1  # iki yeni analiz + karşılaştırma


def test_model_cagrisi_basarisizsa_tablo_ve_kural_uyarilari_yine_gosterilir():
    cmp, _ = compare_papers(_corpus(), _llm(lambda g, n: (400, {"error": {"message": "x"}}), []),
                            ["docA", "docB"], {"docA": _analiz("A"), "docB": _analiz("B")})
    assert cmp.rows and cmp.failed_calls == 1 and cmp.llm_requests == 1
    assert any(w.source == "kural" for w in cmp.warnings)
    assert any("Model uyarıları alınamadı" in n for n in cmp.notes)
    assert cmp.metric_values == [] and cmp.overview is None


@pytest.mark.parametrize("secim", [["docA"], ["docA", "docA"], ["docA", "docB", "docC", "docA", "docB"]])
def test_gecersiz_secim_reddedilir(secim):
    with pytest.raises(CompareError):
        compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama({})), []), secim, {})


# --- Doğrulayıcılar --------------------------------------------------------------------------------------

BAGLAM = {"labels": {"M1", "M2"}, "paper_passages": {"M1": [SONUC["A"]], "M2": [SONUC["B"]]}}


@pytest.mark.parametrize("deger, hata", [
    ({"paper": "M2", "metric": "Doğruluk", "value": 191.2, "unit": "yüzde", "quote": "%91,2"}, "0–100"),
    ({"paper": "M1", "metric": "F1", "value": 1.669, "unit": "oran", "quote": "0.669"}, "0–1"),
    ({"paper": "M1", "metric": "F1", "value": 0.67, "unit": "oran", "quote": "makro F1 skoru 0.669 olarak"}, "geçmiyor"),
    ({"paper": "M1", "metric": "F1", "value": 0.669, "unit": "oran", "quote": "F1 skoru 0.669 bulunmuştur"}, "birebir"),
    ({"paper": "M3", "metric": "F1", "value": 0.669, "unit": "oran", "quote": "makro F1 skoru 0.669"}, "M3"),
])
def test_v7_sayisal_deger_dogrulamasi(deger, hata):
    with pytest.raises(ValidationError, match=hata):
        MetricValue.model_validate(deger, context=BAGLAM)


def test_v7_gecerli_deger_ve_virgullu_yazim():
    m = MetricValue.model_validate({"paper": "M2", "metric": "Doğruluk", "value": 91.2, "unit": "yüzde",
                                    "quote": "doğruluk değeri %91,2 olarak"}, context=BAGLAM)
    assert m.value == 91.2


@pytest.mark.parametrize("metin, yasak", [
    ("M1, M2'den daha iyi sonuç vermiştir.", True),
    ("M2 daha başarılıdır.", True),
    ("LightGBM outperforms the baseline.", True),
    ("Önerilen yöntem üstündür.", True),
    ("M1 daha yüksek F1 raporluyor; ancak veri setleri farklı olduğundan doğrudan karşılaştırılamaz.", False),
    ("M2 doğruluk, M1 makro F1 kullanıyor.", False),
])
def test_v8_ustunluk_ifadesi(metin, yasak):
    if yasak:
        with pytest.raises(ValueError, match="üstünlük"):
            check_no_superiority(metin)
    else:
        check_no_superiority(metin)


def test_v6_her_satir_her_makaleyi_kapsamali():
    a, b = _analiz("A"), _analiz("B")
    satirlar = [ComparisonRow(dimension=k, label=v, cells={"docA": a.fields[k], "docB": b.fields[k]})
                for k, v in COMPARISON_DIMENSIONS.items()]
    temel = {"doc_ids": ["docA", "docB"], "labels": {"docA": "M1", "docB": "M2"},
             "titles": {"docA": "A", "docB": "B"}}
    bag = {"labels": {"M1", "M2"}, "paper_passages": {}}
    assert Comparison.model_validate({**temel, "rows": satirlar}, context=bag)
    eksik = satirlar[:1] + [ComparisonRow(dimension=satirlar[1].dimension, label="Yöntem", cells={"docA": a.fields["methodology"]})] + satirlar[2:]
    with pytest.raises(ValidationError, match="her seçili makaleyi kapsamıyor"):
        Comparison.model_validate({**temel, "rows": eksik}, context=bag)
    with pytest.raises(ValidationError, match="satırları eksik"):
        Comparison.model_validate({**temel, "rows": satirlar[:-1]}, context=bag)
    with pytest.raises(ValidationError, match="üstünlük"):
        Comparison.model_validate({**temel, "rows": satirlar, "overview": "M1 daha başarılı bir çalışmadır."},
                                  context=bag)
    with pytest.raises(ValidationError, match="seçili olmayan"):
        ComparabilityWarning.model_validate({"aspect": "metrik", "text": "M3 farklı.", "papers": ["M3"]},
                                            context={"labels": {"M1", "M2"}})



# --- Manuel test 4 regresyonları (K1, K3, K6, K7) ---------------------------------------------------------

def test_k1_token_sinirinda_kesilince_tek_kucultulmus_yeniden_deneme():
    istekler = []

    def isleyici(govde, n):
        if n == 1:   # Groq gpt-oss: akıl yürütme + JSON çıktı sınırını aştı (finish_reason=length)
            return 200, _tamamlama({"warnings": [{"aspect": "metr"}]}, girdi=5000, cikti=3000, bitis="length")
        return 200, _tamamlama({"overview": "M1 tweet, M2 ürün yorumu kullanıyor.",
                                "warnings": [{"aspect": "veri seti", "text": "Veri setleri farklıdır.",
                                              "papers": ["M1", "M2"]}]}, girdi=1500, cikti=400)

    cmp, _ = compare_papers(_corpus(), _llm(isleyici, istekler), ["docA", "docB"],
                            {"docA": _analiz("A"), "docB": _analiz("B")})
    assert len(istekler) == 2
    ikinci = istekler[1]["messages"][-1]["content"]
    assert "<kaynak " not in ikinci and "sayısal sonuç çıkarma" in ikinci
    assert "<kaynak " in istekler[0]["messages"][-1]["content"]
    assert cmp.llm_requests == 2 and cmp.failed_calls == 1
    assert cmp.input_tokens == 6500 and cmp.output_tokens == 3400     # kesilen denemenin token'ları da sayıldı
    assert [w.text for w in cmp.warnings if w.source == "model"] == ["Veri setleri farklıdır."]
    assert cmp.metric_values == [] and any("küçültülmüş tek bir yeniden deneme" in n for n in cmp.notes)


def test_k1_ikinci_deneme_de_kesilirse_tablo_ve_kural_uyarilari_kalir():
    istekler = []
    kesik = lambda g, n: (200, _tamamlama({}, girdi=100, cikti=50, bitis="length"))
    cmp, _ = compare_papers(_corpus(), _llm(kesik, istekler), ["docA", "docB"],
                            {"docA": _analiz("A"), "docB": _analiz("B")})
    assert len(istekler) == 2 and cmp.failed_calls == 2 and cmp.llm_requests == 2
    assert any("çıktı token sınırına" in n for n in cmp.notes) and cmp.rows
    assert any(w.source == "kural" for w in cmp.warnings)


def test_k1_istem_kucultuldu_ve_akil_yurutme_duzeyi_gonderilir():
    from researchpilot.compare import MAX_FIELD_CHARS, build_messages
    uzun = _analiz("A")
    uzun.fields["objective"].value = "Amaç " * 300
    istem = build_messages({"docA": uzun}, {"docA": "M1"}, {"M1": [("p" * 50, 1)] * 2})[-1]["content"]
    assert ("Amaç " * 300) not in istem and len(istem) < 2500 and MAX_FIELD_CHARS == 400
    istekler = []
    groq = ProviderConfig("Groq", "https://q.example/v1", "gpt-oss", "gizli-q", reasoning_effort="low")
    compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama({})), istekler, groq), ["docA", "docB"],
                   {"docA": _analiz("A"), "docB": _analiz("B")})
    assert istekler[0]["reasoning_effort"] == "low"
    birincil = []
    compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama({})), birincil), ["docA", "docB"],
                   {"docA": _analiz("A"), "docB": _analiz("B")})
    assert "reasoning_effort" not in birincil[0]   # ayarlanmamışsa gönderilmez (Gemini bozulmaz)


def test_k3_analiz_hatasinda_tamamlanan_analizler_hata_ile_doner(monkeypatch):
    from researchpilot.analysis import AnalysisError
    from researchpilot.llm import CallUsage

    def sahte(corpus, llm, d, **kw):
        if d == "docC":
            raise AnalysisError("alınamadı", CallUsage(http_requests=3))
        return _analiz(d[-1])

    monkeypatch.setattr("researchpilot.compare.analyze_paper", sahte)
    with pytest.raises(CompareError) as hata:
        compare_papers(_corpus(), _llm(lambda g, n: (200, _tamamlama({})), []), ["docA", "docB", "docC"], {})
    assert set(hata.value.analyses) == {"docA", "docB"}
    assert hata.value.usage.http_requests == 3 + 3 + 3


@pytest.mark.parametrize("deger, alinti, birim, yazim", [
    (82.89, "en yüksek doğruluk oranı 82.89(%) ile A, en düşük değer ise 81.46 ile B", "yüzde", "82.89(%)"),
    (81.46, "en yüksek doğruluk oranı 82.89(%) ile A, en düşük değer ise 81.46 ile B", "yüzde", "81.46"),
    (91.2, "doğruluk değeri %91,2 olarak", "yüzde", "%91,2"),
    (0.669, "macro F1 0.669 elde edildi", "oran", "0.669"),
    (3.2, "MAE 3.2 olarak ölçüldü", "belirtilmemiş", "3.2"),
])
def test_k6_birim_kaynaktan_belirlenir_ve_yazim_korunur(deger, alinti, birim, yazim):
    from researchpilot.schemas import find_number, source_unit
    assert source_unit(deger, alinti) == birim and find_number(deger, alinti) == yazim


def test_k6_k7_metrik_birim_ve_kosul_dogrulamasi():
    kaynak = "Ön işlemesiz deneylerde en yüksek doğruluk oranı 82.89(%) ile ConvBERTurk modelinde, en düşük değer ise 81.46 ile DistilBERTurk modelinde gözlenmiştir."
    bag = {"labels": {"M1"}, "paper_passages": {"M1": [kaynak]}}
    temel = {"paper": "M1", "value": 81.46,
             "quote": "en düşük değer ise 81.46 ile DistilBERTurk modelinde"}
    m = MetricValue.model_validate({**temel, "metric": "Doğruluk", "setting": "DistilBERTurk"}, context=bag)
    # alıntıda % yok ama kaynaktaki aynı cümlede "82.89(%)" var → yüzde (manuel testteki 81,46 → "diğer" hatası)
    assert m.unit == "yüzde" and m.value_text == "81.46" and m.setting_verified
    m2 = MetricValue.model_validate({**temel, "metric": "Accuracy", "setting": "LightGBM, CHB-MIT"}, context=bag)
    assert not m2.setting_verified                                  # koşul kaynakta yok → işaretlenir, atılmaz
    with pytest.raises(ValidationError, match="Metrik adı"):
        MetricValue.model_validate({**temel, "metric": "ROC-AUC"}, context=bag)
    with pytest.raises(ValidationError, match="Birim"):
        MetricValue.model_validate({**temel, "metric": "Doğruluk", "unit": "belirtilmemiş"}, context=bag)


# --- Manuel test 5: analiz metninde ölçek hatası ("%0.256") ------------------------------------------------

TABLO = "Model F1-Score Baseline Model 0.256 BounTi Model 0.233 T-BERT 0.401"
METIN = "T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT has 61% F1-score."


@pytest.mark.parametrize("deger, gecerli", [
    ("Baseline modeli %0.256, BounTi modeli %0.233 F1-score elde etmiştir. [K1]", False),  # oran → yüzde yazılmış
    ("Baseline modeli 0.256, BounTi modeli 0.233 F1-score elde etmiştir. [K1]", True),
    ("T-BERTmarked-MP %67 F1-score elde etmiştir. [K2]", True),
    ("T-BERT %40.1 F1-score elde etmiştir. [K1]", False),                                   # 0.401 → %40.1 ölçeklenmiş
])
def test_v5c_analiz_alaninda_yuzde_sayilari_kaynakla_tutarli(deger, gecerli):
    from researchpilot.schemas import FieldDraft
    veri = {"status": "bulundu", "value": deger, "citations": [
        {"source_id": "K1", "quote": "Baseline Model 0.256 BounTi Model 0.233"},
        {"source_id": "K2", "quote": "achieves the best results with 67% F1-score"}]}
    bag = {"passages": {"K1": TABLO, "K2": METIN}}
    if gecerli:
        assert FieldDraft.model_validate(veri, context=bag)
    else:
        with pytest.raises(ValidationError, match="yüzde olarak geçmiyor"):
            FieldDraft.model_validate(veri, context=bag)


def test_v5c_karsilastirma_ozetinde_olcek_donusumu_atilir():
    from researchpilot.compare import _validated_items
    from researchpilot.schemas import ComparisonDraftRaw
    raw = ComparisonDraftRaw.model_validate({
        "overview": "M2 %92 doğruluk raporluyor.",   # kaynakta ".92" (oran)
        "warnings": [{"aspect": "metrik", "text": "M1 %67 F1, M2 doğruluk raporluyor.", "papers": ["M1", "M2"]}]})
    w, m, ozet, atilan = _validated_items(raw, {"M1", "M2"}, {}, [METIN, "accuracy of .92 on Twt"])
    assert ozet is None and atilan == 1 and len(w) == 1


def test_v5c_etiket_rakami_yuzde_sanilmaz():
    from researchpilot.schemas import check_percent_numbers
    check_percent_numbers("M1 %67 F1, M2 doğruluk raporluyor.", [METIN])
