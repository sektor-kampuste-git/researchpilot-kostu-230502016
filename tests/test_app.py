"""Arayüz testleri: Streamlit AppTest ile, ağ çağrısı yapmadan.

- Örnek derlemin gömmeleri diskteki önbellekten gelir (EMBED_MODEL/EMBED_DIMENSIONS önbellekle aynı).
- Önbellekte olmayan metinler (yüklenen PDF) için gömme çağrısı taklit edilir.
- Soru-cevap çağrısı taklit edilir; burada yalnızca arayüzün gösterimi sınanır (mantık test_qa.py'de).
"""
import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import researchpilot.qa
from conftest import SAYFA_1, make_pdf
from researchpilot.embeddings import Embedder, EmbeddingError
from researchpilot.llm import LLMError
from researchpilot.schemas import Citation, QAAnswer

SAHTE_ORTAM = {
    "LLM_PROVIDER_NAME": "Sahte Birincil",
    "LLM_BASE_URL": "https://birincil.example/v1",
    "LLM_API_KEY": "gizli-anahtar",
    "LLM_MODEL": "model-a",
    "LLM_FALLBACK_PROVIDER_NAME": "Sahte İkincil",
    "LLM_FALLBACK_BASE_URL": "https://ikincil.example/v1",
    "LLM_FALLBACK_API_KEY": "gizli-anahtar-2",
    "LLM_FALLBACK_MODEL": "model-b",
    "EMBED_MODEL": "gemini-embedding-001",
    "EMBED_DIMENSIONS": "768",
}


@pytest.fixture
def ortam(monkeypatch):
    for k, v in SAHTE_ORTAM.items():
        monkeypatch.setenv(k, v)
    def _sahte_vektorler(self, texts):
        """Önbellekte olmayan metinler için deterministik vektör; önbellektekiler gerçek önbellekten."""
        from researchpilot.embeddings import cache_key
        out = []
        for t in texts:
            k = cache_key(self.cfg.model, self.dimensions, t)
            if k not in self._memory:
                rng = np.random.default_rng(len(t))
                v = rng.normal(size=768).astype(np.float32)
                self._memory[k] = v / np.linalg.norm(v)
            out.append(self._memory[k])
        return np.stack(out)

    monkeypatch.setattr(Embedder, "embed", _sahte_vektorler)
    yield monkeypatch


def _calistir():
    return AppTest.from_file("../app.py").run(timeout=120)


def test_arayuz_saglayiciyi_ve_ornek_derlemi_gosterir_anahtari_gostermez(ortam):
    at = _calistir()
    assert not at.exception
    assert at.sidebar.radio[0].options == ["Sahte Birincil", "Sahte İkincil"]
    sayfa = " ".join(m.value for m in at.sidebar.markdown) + " ".join(m.value for m in at.markdown)
    assert "model-a" in sayfa and "gizli-anahtar" not in sayfa
    tablo = at.dataframe[0].value
    assert len(tablo) == 6 and set(tablo["Kaynak"]) == {"örnek"} and tablo["Parça"].sum() == 279
    assert len(at.multiselect[0].options) == 6


def test_onay_verilmeden_yukleme_kapali_onayla_pdf_eklenir_gecersiz_dosya_reddedilir(ortam):
    at = _calistir()
    assert at.file_uploader[0].proto.disabled  # KK4: açık onay olmadan yükleme yok
    at.checkbox(key="consent").check().run()
    assert not at.file_uploader[0].proto.disabled
    at.file_uploader[0].upload("notlar.txt", b"merhaba").run()
    assert any("PDF dosyası değil" in e.value for e in at.error)  # KK1, G5
    at.file_uploader[0].set_value([("notlar.txt", b"merhaba", "text/plain"),
                                   ("makale.pdf", make_pdf([SAYFA_1 * 3, SAYFA_1 * 2]), "application/pdf")]).run()
    assert any("'makale.pdf' eklendi (2 sayfa)" in s.value for s in at.success)
    tablo = at.dataframe[0].value
    assert len(tablo) == 7 and list(tablo["Kaynak"]).count("yüklenen") == 1
    assert not at.exception


def test_gomme_hizmeti_yoksa_uyari_ile_anahtar_kelime_aramasina_duser(ortam):
    def hata(self, texts):
        raise EmbeddingError("Sahte Birincil: gömme hizmetine ulaşılamadı (APIConnectionError).")
    ortam.setattr(Embedder, "embed", hata)
    ortam.setenv("EMBED_DIMENSIONS", "256")  # önbellekle uyuşmayan boyut → yeni oturum indeksi kurulur
    at = _calistir()
    assert not at.exception
    assert any("yalnızca anahtar kelime" in w.value for w in at.warning)


def test_cevap_atif_yorum_ve_kullanim_bilgisiyle_gosterilir(ortam):
    alinan = {}

    def sahte_cevap(corpus, llm, question, doc_ids):
        alinan.update(question=question, doc_ids=doc_ids)
        d = corpus.documents[doc_ids[0]]
        return QAAnswer.model_construct(
            question=question, answer="En yüksek doğruluk ConvBERTurk ile elde edilmiştir [K1].",
            evidence_status="destekli", interpretation="Fark küçük olabilir.", warnings=[],
            citations=[Citation.model_construct(source_id="K1", doc_id=d.doc_id, doc_title=d.title, page=5,
                                                chunk_id=f"{d.doc_id}:p5:c0", quote=q)
                       for q in ("en yüksek doğruluk oranı 82.89", "ConvBERTurk mC4(uncased) modeli")],
            provider="Sahte Birincil", model="model-a", input_tokens=2000, output_tokens=250, latency_ms=1234,
            fallback_used=False)

    ortam.setattr(researchpilot.qa, "answer_question", sahte_cevap)
    at = _calistir()
    at.multiselect[0].set_value(["doc-c601e7ea1989"])  # E makalesi: "doc-" + SHA-256 ilk 12 hane (manifest)
    at.text_area[0].input("En yüksek başarı hangi modelde?")
    next(b for b in at.button if b.label == "Sor").click().run()
    assert not at.exception
    assert alinan["question"] == "En yüksek başarı hangi modelde?" and len(alinan["doc_ids"]) == 1
    assert any("Kanıtla destekleniyor" in s.value for s in at.success)
    assert [e.label for e in at.expander if "sayfa 5" in e.label] and \
        sum("[K1]" in e.label for e in at.expander) == 1  # aynı kaynağın iki alıntısı tek satırda
    assert any("Model yorumu" in i.value for i in at.info)
    assert any("2000" in c.value and "1234 ms" in c.value for c in at.caption)
    assert any("kalan istek hakkı: 39 / 40" in c.value for c in at.sidebar.caption)
    # hakem için eklenen iç alan (retrieved: parça kimlikleri) arayüzde gösterilmez
    gorunen = " ".join(str(getattr(e, "value", "")) for e in [*at.markdown, *at.caption, *at.info, *at.success])
    assert ":p5:c0" not in gorunen and "retrieved" not in gorunen


def test_makale_secilmeden_soru_sorulursa_uyari_verilir_ve_hak_dusmez(ortam):
    at = _calistir()
    at.text_area[0].input("Veri seti nedir?")
    next(b for b in at.button if b.label == "Sor").click().run()
    assert any("En az bir makale seçin" in w.value for w in at.warning)
    assert any("40 / 40" in c.value for c in at.sidebar.caption)


def test_basarisiz_yeni_istekte_onceki_cevap_gosterilmez(ortam):
    """Manuel testte bulundu: Groq hata verdikten sonra önceki Gemini cevabı ve yeşil rozet ekranda kalıyordu."""
    def basarili(corpus, llm, question, doc_ids):
        return QAAnswer.model_construct(
            question=question, answer="Eski cevap [K1].", evidence_status="destekli", interpretation=None,
            warnings=[], citations=[], provider="Sahte Birincil", model="model-a", input_tokens=1,
            output_tokens=1, latency_ms=1, fallback_used=False)

    def basarisiz(corpus, llm, question, doc_ids):
        raise LLMError("Sahte İkincil: cevap, çıktı token sınırına (LLM_MAX_TOKENS) sığmadan kesildi.",
                       kind="length", provider="Sahte İkincil")

    ortam.setattr(researchpilot.qa, "answer_question", basarili)
    at = _calistir()
    at.multiselect[0].set_value(["doc-c601e7ea1989"])
    at.text_area[0].input("Birinci soru")
    next(b for b in at.button if b.label == "Sor").click().run()
    assert any("Kanıtla destekleniyor" in s.value for s in at.success)

    ortam.setattr(researchpilot.qa, "answer_question", basarisiz)
    at.sidebar.radio[0].set_value("Sahte İkincil")
    at.text_area[0].input("Birinci soru")
    next(b for b in at.button if b.label == "Sor").click().run()
    assert any("token sınırına" in e.value for e in at.error)
    assert not any("Kanıtla destekleniyor" in s.value for s in at.success)
    assert not any("Eski cevap" in m.value for m in at.markdown)


def test_otomatik_baslik_bulunamazsa_uyari_verilir_ve_kullanici_duzenleyebilir(ortam):
    """Manuel testte bulundu: yüklenen makalenin başlığına lisans notu karışıyordu. Güvenilir başlık
    bulunamazsa dosya adı kullanılır, uyarı gösterilir ve kullanıcı başlığı düzeltebilir."""
    at = _calistir()
    at.checkbox(key="consent").check().run()
    at.file_uploader[0].set_value([("rapor_v2.pdf", make_pdf([SAYFA_1 * 3, SAYFA_1 * 2]), "application/pdf")]).run()
    assert any("dosya adı kullanılıyor" in w.value for w in at.warning)
    alan = next(t for t in at.text_input if t.label == "Başlık · rapor_v2.pdf")
    assert alan.value == "rapor v2"
    alan.input("Türkçe Ürün Yorumlarında Duygu Analizi").run()
    tablo = at.dataframe[0].value
    assert "Türkçe Ürün Yorumlarında Duygu Analizi" in list(tablo["Başlık"])
    assert any("Türkçe Ürün Yorumlarında Duygu Analizi" in o for o in at.multiselect[0].options)
    assert any("sizin tarafınızdan düzenlendi" in c.value for c in at.caption)
    assert not at.exception


def _sahte_analiz(doc_id="doc-c601e7ea1989", eksik=False, onceki=None):
    from researchpilot.schemas import ANALYSIS_FIELDS, PaperAnalysis
    fields = {a: {"status": "bulunamadı", "pages_examined": [2, 4]} for a in ANALYSIS_FIELDS}
    fields["datasets"] = {"status": "bulundu", "value": "15.000 ürün yorumu.", "pages_examined": [3], "citations": [
        {"source_id": "K1", "doc_id": doc_id, "doc_title": "Makale E", "page": 3, "chunk_id": "c1",
         "quote": "15000 urun yorumu"}]}
    if eksik:
        fields["methodology"] = {"status": "doğrulanamadı", "pages_examined": [2]}
        fields["experimental_setup"] = {"status": "alınamadı"}
    istek = 4 if eksik else 3
    return PaperAnalysis.model_validate(
        {"doc_id": doc_id, "doc_title": "Makale E", "fields": fields, "providers": ["Sahte Birincil"],
         "models": ["model-a"], "llm_requests": istek + (onceki.llm_requests if onceki else 0),
         "correction_calls": 1 if eksik else 0, "input_tokens": 9000, "output_tokens": 900, "latency_ms": 4000},
        context={"selected_doc_ids": {doc_id}, "page_counts": {doc_id: 6}, "chunk_pages": {"c1": 3}})


def test_analiz_sekmesi_alanlari_gosterir_ve_ikinci_istekte_onbellegi_kullanir(ortam):
    cagrilar = []

    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        for i, ad in enumerate(["Amaç", "Yöntem", "Sonuç"], start=1):
            on_progress(i, 3, ad)
        cagrilar.append(d)
        return _sahte_analiz(d)

    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value("doc-c601e7ea1989")
    next(b for b in at.button if b.label == "Analiz et").click().run()
    sayfa = " ".join(m.value for m in at.markdown)
    assert "**Veri setleri**" in sayfa and "15.000 ürün yorumu." in sayfa and "**Sınırlılıklar**" in sayfa
    assert "Adım 3/3: Sonuç" in sayfa  # ilerleme adımları
    assert sum("İncelenen bölümlerde bulunamadı. (incelenen sayfalar: 2, 4)" in c.value for c in at.caption) == 10
    assert any("1 bulundu, 10 incelenen bölümlerde bulunamadı" in c.value for c in at.caption)
    assert any("3 istek (0 düzeltme, 0 başarısız, 0 hız sınırı)" in c.value for c in at.caption)
    assert any("kalan istek hakkı: 37 / 40" in c.value for c in at.sidebar.caption)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert cagrilar == ["doc-c601e7ea1989"]  # ikinci kez model çağrılmadı
    assert any("önbellekten" in c.value for c in at.caption)
    assert any("kalan istek hakkı: 37 / 40" in c.value for c in at.sidebar.caption)
    assert not at.exception


def test_eksik_analizde_yalnizca_eksik_alanlar_yeniden_denenir_ve_gercek_istek_sayisi_duser(ortam):
    cagrilar = []

    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        cagrilar.append(previous)
        return _sahte_analiz(d, eksik=previous is None, onceki=previous)

    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value("doc-c601e7ea1989")
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("Doğrulanamadı: model bir değer verdi" in c.value for c in at.caption)
    assert any("Alınamadı" in c.value for c in at.caption)
    assert any("kalan istek hakkı: 36 / 40" in c.value for c in at.sidebar.caption)  # 3 grup + 1 düzeltme
    tekrar = next(b for b in at.button if b.label.startswith("Eksik alanları yeniden dene"))
    assert "(2 alan)" in tekrar.label
    tekrar.click().run()
    assert cagrilar[0] is None and cagrilar[1] is not None  # ikinci çağrı yarım analizle (yalnız eksikler)
    assert any("kalan istek hakkı: 33 / 40" in c.value for c in at.sidebar.caption)
    assert not any(b.label.startswith("Eksik alanları") for b in at.button)
    assert not at.exception


def test_analiz_hatasinda_eski_analiz_gosterilmez_ve_secimsiz_istek_hak_dusurmez(ortam):
    from researchpilot.analysis import AnalysisError
    from researchpilot.llm import CallUsage
    durum = {"hata": False}

    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        if durum["hata"]:
            raise AnalysisError("Gemini: istek sınırına ulaşıldı.", CallUsage(http_requests=3))
        return _sahte_analiz(d)

    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("makale seçin" in w.value for w in at.warning)
    assert any("40 / 40" in c.value for c in at.sidebar.caption)
    at.selectbox[0].set_value("doc-c601e7ea1989")
    next(b for b in at.button if b.label == "Analiz et").click().run()
    durum["hata"] = True
    at.sidebar.radio[0].set_value("Sahte İkincil").run()  # farklı sağlayıcı → önbellek anahtarı farklı
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("istek sınırına" in e.value for e in at.error)
    assert "15.000 ürün yorumu." not in " ".join(m.value for m in at.markdown)
    assert any("kalan istek hakkı: 34 / 40" in c.value for c in at.sidebar.caption)  # başarısız 3 istek de sayıldı
    assert not at.exception


def test_karsilastirma_sekmesi_tablo_uyari_ve_gercek_istek_sayisini_gosterir(ortam):
    from researchpilot.schemas import COMPARISON_DIMENSIONS, Comparison, ComparisonRow
    E, A = "doc-c601e7ea1989", "doc-b6788b54e92b"
    alinan = {}

    def sahte(corpus, llm, doc_ids, analyses, *, on_progress=None):
        alinan["analyses"] = dict(analyses)
        on_progress(1, 1, "Karşılaştırılabilirlik uyarıları hazırlanıyor")
        an = _sahte_analiz(E)
        rows = [ComparisonRow(dimension=k, label=v, cells={E: an.fields[k], A: an.fields[k]})
                for k, v in COMPARISON_DIMENSIONS.items()]
        cmp = Comparison.model_validate({
            "doc_ids": [E, A], "labels": {E: "M1", A: "M2"}, "titles": {E: "Makale E", A: "Makale A"},
            "rows": rows, "llm_requests": 7, "providers": ["Sahte Birincil"],
            "warnings": [{"aspect": "veri seti", "text": "M1 ürün yorumu, M2 tweet verisi kullanıyor.",
                          "papers": ["M1", "M2"], "source": "model"}]},
            context={"labels": {"M1", "M2"}, "paper_passages": {}})
        return cmp, {A: _sahte_analiz(A)}

    ortam.setattr("researchpilot.compare.compare_papers", sahte)
    at = _calistir()
    next(b for b in at.button if b.label == "Karşılaştır").click().run()  # seçim yok
    assert any("en az 2 makale" in w.value for w in at.warning)
    _sec(at, E, A)
    next(b for b in at.button if b.label == "Karşılaştır").click().run()
    assert any("M1 ürün yorumu, M2 tweet" in w.value for w in at.warning)
    assert any("daha iyi olduğunu söylemez" in i.value for i in at.info)
    # K5: tablo artık kesilen dataframe değil; her boyut tam metinle ayrı kutuda
    kalin = [m.value for m in at.markdown]
    assert all(f"**{v}**" in kalin for v in COMPARISON_DIMENSIONS.values())
    assert any("kalan istek hakkı: 33 / 40" in c.value for c in at.sidebar.caption)   # 7 gerçek istek
    assert alinan["analyses"] == {}
    # karşılaştırmada üretilen analiz önbelleğe alındı: Analiz sekmesinde yeniden istek harcamaz
    ortam.setattr("researchpilot.analysis.analyze_paper", lambda *a, **k: pytest.fail("yeniden analiz yapılmamalı"))
    at.selectbox[0].set_value(A)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("önbellekten" in c.value for c in at.caption)
    assert not at.exception



def _sahte_karsilastirma(E, A, notes=()):
    from researchpilot.schemas import COMPARISON_DIMENSIONS, Comparison, ComparisonRow
    an = _sahte_analiz(E)
    rows = [ComparisonRow(dimension=k, label=v, cells={E: an.fields[k], A: an.fields[k]})
            for k, v in COMPARISON_DIMENSIONS.items()]
    return Comparison.model_validate({
        "doc_ids": [E, A], "labels": {E: "M1", A: "M2"}, "titles": {E: "Makale E", A: "Makale A"},
        "rows": rows, "llm_requests": 1, "failed_calls": 1 if notes else 0, "notes": list(notes)},
        context={"labels": {"M1", "M2"}, "paper_passages": {}})


def test_karsilastirma_hatasi_analizleri_korur_sayaci_dusurur_ve_yeniden_dener(ortam):
    """K2/K3 regresyonu: ham traceback yok; başarısız istekler sayılır; tamamlanan analiz saklanır ve
    yeniden denemede tekrar istenmez."""
    from researchpilot.compare import CompareError
    from researchpilot.llm import CallUsage
    E, A = "doc-c601e7ea1989", "doc-b6788b54e92b"
    cagrilar = []

    def sahte(corpus, llm, doc_ids, analyses, *, on_progress=None):
        cagrilar.append(sorted(analyses))
        if len(cagrilar) == 1:
            raise CompareError("M2 analiz edilemedi: Groq: cevap token sınırına sığmadan kesildi.",
                               CallUsage(http_requests=5), analyses={E: _sahte_analiz(E)})
        return _sahte_karsilastirma(E, A), {}

    ortam.setattr("researchpilot.compare.compare_papers", sahte)
    at = _calistir()
    _sec(at, E, A)
    next(b for b in at.button if b.label == "Karşılaştır").click().run()
    assert not at.exception
    assert any("token sınırına" in e.value and "1 analiz saklandı" in e.value for e in at.error)
    assert any("kalan istek hakkı: 35 / 40" in c.value for c in at.sidebar.caption)
    next(b for b in at.button if b.label == "Yeniden dene").click().run()
    assert cagrilar[1] == [E]                       # saklanan analiz yeniden istenmedi
    assert not at.error and not at.exception
    assert any("kalan istek hakkı: 34 / 40" in c.value for c in at.sidebar.caption)


def test_karsilastirmada_beklenmeyen_hata_traceback_gostermez(ortam):
    def patlayan(*a, **k):
        raise RuntimeError("iç ayrıntı: gizli yığın izi")
    ortam.setattr("researchpilot.compare.compare_papers", patlayan)
    at = _calistir()
    _sec(at, "doc-c601e7ea1989", "doc-b6788b54e92b")
    next(b for b in at.button if b.label == "Karşılaştır").click().run()
    assert not at.exception
    assert any("beklenmeyen bir nedenle" in e.value for e in at.error)
    assert not any("gizli yığın izi" in e.value for e in at.error)
    assert any(b.label == "Yeniden dene" for b in at.button)


def test_model_uyarilari_alinamazsa_yeniden_deneme_dugmesi(ortam):
    from researchpilot.compare import MODEL_FAILED_NOTE
    E, A = "doc-c601e7ea1989", "doc-b6788b54e92b"
    ortam.setattr("researchpilot.compare.compare_papers",
                  lambda *a, **k: (_sahte_karsilastirma(E, A, [f"{MODEL_FAILED_NOTE} (x)."]), {}))
    at = _calistir()
    _sec(at, E, A)
    next(b for b in at.button if b.label == "Karşılaştır").click().run()
    assert any(b.label.startswith("Model uyarılarını yeniden dene") for b in at.button)


def _sec(at, *doc_ids):
    for d in doc_ids:
        at.checkbox(key=f"cmp_sel_{d}").check()
    at.run()


def test_secim_kutusu_tek_makale_kaldirinca_digerleri_korunur(ortam):
    """K4 regresyonu (manuel test 4 ve 5): üç makaleden ortadakini kaldırmak diğer ikisini silmez; seçim başka bir
    yeniden çalıştırmada (sağlayıcı değişimi) korunur; en fazla 4 makale seçilebilir."""
    at = _calistir()
    kutular = [c for c in at.checkbox if c.key.startswith("cmp_sel_")]
    ids = [c.key.removeprefix("cmp_sel_") for c in kutular]
    assert len(ids) >= 5
    _sec(at, *ids[:3])
    at.checkbox(key=f"cmp_sel_{ids[1]}").uncheck().run()          # ortadaki
    secili = [c.key for c in at.checkbox if c.key.startswith("cmp_sel_") and c.value]
    assert secili == [f"cmp_sel_{ids[0]}", f"cmp_sel_{ids[2]}"]
    at.radio[0].set_value(at.radio[0].options[-1]).run()        # başka bir yeniden çalıştırma
    assert [c.key for c in at.checkbox if c.key.startswith("cmp_sel_") and c.value] == secili
    _sec(at, ids[1], ids[3])                                     # 4 seçili → kalanlar kapalı
    kapali = [c.key for c in at.checkbox if c.key.startswith("cmp_sel_") and c.disabled]
    assert kapali == [f"cmp_sel_{d}" for d in ids[4:]]


def test_gunluk_genel_sinir_dolunca_istek_yapilmaz_ve_yukleme_kapanir(ortam):
    """Herkese açık dağıtımda oturum yenilense de günlük genel sınır aşılamaz (tüm oturumlarda ortak sayaç).

    Sahte cevap, uygulamanın istemcisine bağlı ortak kotadan bir HTTP isteği kadar düşer (gerçekte bunu
    istemcinin HTTP kancası yapar; o davranış test_quota.py'de gerçek openai istemcisiyle sınanır).
    """
    import streamlit as st
    cagri = []

    def sahte_cevap(corpus, llm, question, doc_ids):
        assert llm.quota.try_acquire(1)  # uygulamanın istemcisi ortak günlük kotaya bağlı
        cagri.append(question)
        return QAAnswer.model_construct(
            question=question, answer="Kaynaklarda bu konuda bilgi yok.", evidence_status="yetersiz",
            interpretation=None, warnings=[], citations=[], provider="Sahte Birincil", model="model-a",
            input_tokens=10, output_tokens=5, latency_ms=1, fallback_used=False, http_requests=1)

    ortam.setenv("MAX_REQUESTS_PER_DAY", "1")
    ortam.setattr(researchpilot.qa, "answer_question", sahte_cevap)
    st.cache_resource.clear()  # ayarlar ve ortak sayaç bu test için yeniden kurulsun
    try:
        at = _calistir()
        assert any("genelinde kalan istek: 1 / 1" in c.value for c in at.sidebar.caption)
        at.multiselect[0].set_value(["doc-c601e7ea1989"])
        at.text_area[0].input("Bütçe ne kadar?")
        next(b for b in at.button if b.label == "Sor").click().run()
        assert cagri == ["Bütçe ne kadar?"]
        assert any("genelinde kalan istek: 0 / 1" in c.value for c in at.sidebar.caption)

        ikinci = _calistir()  # yeni oturum: oturum hakkı 40'a döner ama günlük genel sınır ortak
        assert any("kalan istek hakkı: 40 / 40" in c.value for c in ikinci.sidebar.caption)
        ikinci.multiselect[0].set_value(["doc-c601e7ea1989"])
        ikinci.text_area[0].input("İkinci soru")
        next(b for b in ikinci.button if b.label == "Sor").click().run()
        assert cagri == ["Bütçe ne kadar?"]  # model çağrılmadı
        assert any("genel istek sınırına ulaşıldı" in e.value for e in ikinci.error)
        ikinci.selectbox[0].set_value("doc-c601e7ea1989")  # analiz de başlamaz
        next(b for b in ikinci.button if b.label == "Analiz et").click().run()
        assert sum("genel istek sınırına ulaşıldı" in e.value for e in ikinci.error) >= 1
        ikinci.checkbox(key="consent").check().run()
        assert ikinci.file_uploader[0].proto.disabled
        assert not ikinci.exception
    finally:
        st.cache_resource.clear()


def test_soru_cevap_gercek_http_istek_sayisini_dusurur_hata_dahil(ortam):
    """Soru-cevap 1 işlem değil, gerçek HTTP isteği kadar sayılır (düzeltme / yeniden deneme / yedek dahil)."""
    from researchpilot.llm import CallUsage
    durum = {"hata": False}

    def sahte_cevap(corpus, llm, question, doc_ids):
        if durum["hata"]:
            raise LLMError("Groq: istek sınırına ulaşıldı.", kind="rate_limit", usage=CallUsage(http_requests=2))
        return QAAnswer.model_construct(
            question=question, answer="Bilgi yok.", evidence_status="yetersiz", interpretation=None, warnings=[],
            citations=[], provider="Sahte İkincil", model="model-b", input_tokens=10, output_tokens=5,
            latency_ms=1, fallback_used=True, http_requests=3)

    ortam.setattr(researchpilot.qa, "answer_question", sahte_cevap)
    at = _calistir()
    at.multiselect[0].set_value(["doc-c601e7ea1989"])
    at.text_area[0].input("Soru?")
    next(b for b in at.button if b.label == "Sor").click().run()
    assert any("kalan istek hakkı: 37 / 40" in c.value for c in at.sidebar.caption)  # 3 gerçek istek
    durum["hata"] = True
    next(b for b in at.button if b.label == "Sor").click().run()
    assert any("kalan istek hakkı: 35 / 40" in c.value for c in at.sidebar.caption)  # başarısız 2 istek de
    assert not at.exception
