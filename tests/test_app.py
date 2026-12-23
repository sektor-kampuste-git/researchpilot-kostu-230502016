"""Arayüz testleri: Streamlit AppTest ile, ağ çağrısı yapmadan.

- Örnek derlemin gömmeleri diskteki önbellekten gelir (EMBED_MODEL/EMBED_DIMENSIONS önbellekle aynı).
- Önbellekte olmayan metinler (yüklenen PDF) için gömme çağrısı taklit edilir.
- Soru-cevap çağrısı taklit edilir; burada yalnızca arayüzün gösterimi sınanır (mantık test_qa.py'de).
"""
import re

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
def ortam(monkeypatch, tmp_path):
    monkeypatch.setattr("researchpilot.tracing.TRACE_DIR", tmp_path / "izler")  # gerçek izler/ klasörüne yazma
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


def _hak(at):
    """Kenar çubuğundaki oturum kotası, ör. '39 / 40'."""
    return at.sidebar.get("progress")[0].proto.text.removeprefix("Bu oturum: ")


def _sor(at):
    soru = at.text_area[0].value
    at.run()  # makale seçimi formun dışında: 'Sor' düğmesi ancak seçim işlendikten sonra açılır
    at.text_area[0].input(soru)  # AppTest gönderilmemiş form metnini atar; tarayıcı kutuda tutar
    next(b for b in at.button if b.label == "Sor").click().run()


def _rozetler(at):
    return [m.value for m in at.markdown if "-badge[" in m.value]


def _metin(at):
    return " ".join(str(getattr(e, "value", "")) for e in [*at.markdown, *at.caption, *at.info, *at.warning, *at.header])


def _kartlar(at):
    """Kütüphanede çizilen makale kartlarının özet satırları."""
    return [c.value for c in at.caption if "metin parçası" in c.value]


def test_arayuz_saglayiciyi_ve_ornek_derlemi_gosterir_anahtari_gostermez(ortam):
    at = _calistir()
    assert not at.exception
    assert at.sidebar.radio[0].options == ["Sahte Birincil", "Sahte İkincil"]
    sayfa = " ".join(c.value for c in at.sidebar.caption) + _metin(at)
    assert "model-a" in sayfa and "gizli-anahtar" not in sayfa
    kartlar = _kartlar(at)
    assert len(kartlar) == 6 and sum(int(re.search(r"(\d+) metin parçası", k)[1]) for k in kartlar) == 279
    assert sum("Örnek" in r for r in _rozetler(at)) == 6 and not any("Yüklediğiniz" in r for r in _rozetler(at))
    assert any(p.proto.text == "Yüklediğiniz makale: 0 / 6" for p in at.get("progress"))  # örnekler kotaya girmez
    assert _hak(at) == "40 / 40" and "ziyaretçi" not in sayfa and "genelinde" not in sayfa
    assert len([c for c in at.checkbox if c.key.startswith("qa_sel_")]) == 6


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
    assert len(_kartlar(at)) == 7 and sum("Yüklediğiniz" in r for r in _rozetler(at)) == 1
    assert any(p.proto.text == "Yüklediğiniz makale: 1 / 6" for p in at.get("progress"))
    assert not at.run().success  # başarı mesajı yalnız yüklemeden hemen sonra görünür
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
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()  # E makalesi: "doc-" + SHA-256 ilk 12 hane (manifest)
    at.text_area[0].input("En yüksek başarı hangi modelde?")
    _sor(at)
    assert not at.exception
    assert alinan["question"] == "En yüksek başarı hangi modelde?" and len(alinan["doc_ids"]) == 1
    assert any("Alıntılar kaynakta bulundu" in r for r in _rozetler(at))
    assert any("her cümle ayrıca doğrulanmadı" in c.value for c in at.caption) and "Kanıtla destekleniyor" not in _metin(at)
    assert any("elde edilmiştir :blue-badge[K1]" in m.value for m in at.markdown)
    kopya = next(c.value for c in at.code if "Kaynaklar:" in c.value)
    assert "[K1]" in kopya and "sayfa 5" in kopya and "en yüksek doğruluk oranı 82.89" in kopya
    assert [e.label for e in at.expander if "Sayfa 5" in e.label] and \
        sum("[K1]" in e.label for e in at.expander) == 1  # aynı kaynağın iki alıntısı tek satırda
    assert any("Model yorumu" in i.value for i in at.info)
    assert any("2.000 girdi" in c.value and "1,2 sn" in c.value for c in at.caption)
    assert _hak(at) == "39 / 40"
    # hakem için eklenen iç alan (retrieved: parça kimlikleri) arayüzde gösterilmez
    gorunen = " ".join(str(getattr(e, "value", "")) for e in [*at.markdown, *at.caption, *at.info, *at.success])
    assert ":p5:c0" not in gorunen and "retrieved" not in gorunen


def test_makale_secilmeden_soru_sorulursa_sor_kapali_ve_hak_dusmez(ortam):
    at = _calistir()
    at.text_area[0].input("Veri seti nedir?")
    assert next(b for b in at.button if b.label == "Sor").disabled  # seçim yokken istek gönderilemez
    assert any("Makale seçilmedi" in r for r in _rozetler(at))
    assert _hak(at) == "40 / 40"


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
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input("Birinci soru")
    _sor(at)
    assert any("Alıntılar kaynakta" in r for r in _rozetler(at))

    ortam.setattr(researchpilot.qa, "answer_question", basarisiz)
    at.sidebar.radio[0].set_value("Sahte İkincil")
    at.text_area[0].input("Birinci soru")
    _sor(at)
    assert any("token sınırına" in e.value for e in at.error)
    assert not any("Alıntılar kaynakta" in r for r in _rozetler(at))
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
    assert "**Türkçe Ürün Yorumlarında Duygu Analizi**" in [m.value for m in at.markdown]
    assert any("Türkçe Ürün Yorumlarında Duygu Analizi" in o for o in [c.label for c in at.checkbox if c.key.startswith("qa_sel_")])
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
    assert any("1 bulundu" in r for r in _rozetler(at)) and any("10 bulunamadı" in r for r in _rozetler(at))
    assert not any("doğrulanamadı" in r for r in _rozetler(at)) and "doğruluk puanı değildir" in _metin(at)
    assert any("3 istek (0 düzeltme, 0 başarısız, 0 hız sınırı)" in c.value for c in at.caption)
    assert _hak(at) == "37 / 40"
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert cagrilar == ["doc-c601e7ea1989"]  # ikinci kez model çağrılmadı
    assert any("saklanan analiz" in c.value for c in at.caption)
    assert _hak(at) == "37 / 40"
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
    assert ":orange-badge[:material/warning: Doğrulanamadı]" in _rozetler(at)
    assert ":red-badge[:material/error: Alınamadı]" in _rozetler(at)
    assert _hak(at) == "36 / 40"  # 3 grup + 1 düzeltme
    tekrar = next(b for b in at.button if b.label.startswith("Eksik alanları yeniden dene"))
    assert "(2 alan)" in tekrar.label
    tekrar.click().run()
    assert cagrilar[0] is None and cagrilar[1] is not None  # ikinci çağrı yarım analizle (yalnız eksikler)
    assert _hak(at) == "33 / 40"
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
    assert _hak(at) == "40 / 40"
    at.selectbox[0].set_value("doc-c601e7ea1989")
    next(b for b in at.button if b.label == "Analiz et").click().run()
    durum["hata"] = True
    at.sidebar.radio[0].set_value("Sahte İkincil").run()  # farklı sağlayıcı → önbellek anahtarı farklı
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("istek sınırına" in e.value for e in at.error)
    assert "15.000 ürün yorumu." not in " ".join(m.value for m in at.markdown)
    assert _hak(at) == "34 / 40"  # başarısız 3 istek de sayıldı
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
    assert at.button(key="cmp_submit").disabled  # iki makale seçilmeden başlamaz
    _sec(at, E, A)
    next(b for b in at.button if b.label == "Karşılaştır").click().run()
    assert any("M1 ürün yorumu, M2 tweet" in w.value for w in at.warning)
    assert any("daha iyi olduğunu söylemez" in i.value for i in at.info)
    # K5: tablo artık kesilen dataframe değil; her boyut tam metinle ayrı kutuda
    kalin = [m.value for m in at.markdown]
    assert all(f"**{v}**" in kalin for v in COMPARISON_DIMENSIONS.values())
    assert _hak(at) == "33 / 40"   # 7 gerçek istek
    assert alinan["analyses"] == {}
    # karşılaştırmada üretilen analiz önbelleğe alındı: Analiz sekmesinde yeniden istek harcamaz
    ortam.setattr("researchpilot.analysis.analyze_paper", lambda *a, **k: pytest.fail("yeniden analiz yapılmamalı"))
    at.selectbox[0].set_value(A)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("saklanan analiz" in c.value for c in at.caption)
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
    assert _hak(at) == "35 / 40"
    next(b for b in at.button if b.label == "Yeniden dene").click().run()
    assert cagrilar[1] == [E]                       # saklanan analiz yeniden istenmedi
    assert not at.error and not at.exception
    assert _hak(at) == "34 / 40"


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
        at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
        at.text_area[0].input("Bütçe ne kadar?")
        _sor(at)
        assert cagri == ["Bütçe ne kadar?"]
        assert "genelinde" not in " ".join(c.value for c in at.sidebar.caption)  # genel kota gösterilmez, uygulanır

        ikinci = _calistir()  # yeni oturum: oturum hakkı 40'a döner ama günlük genel sınır ortak
        assert _hak(ikinci) == "40 / 40"
        ikinci.checkbox(key="qa_sel_doc-c601e7ea1989").check()
        ikinci.text_area[0].input("İkinci soru")
        _sor(ikinci)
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
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert _hak(at) == "37 / 40"  # 3 gerçek istek
    durum["hata"] = True
    _sor(at)
    assert _hak(at) == "35 / 40"  # başarısız 2 istek de
    assert not at.exception


# --- Makale kaldırma ve seçim (öğrencinin bulduğu iki hata, 22 Ara 2026) ---------------------------------

def _pdf(ad, metin):
    return (ad, make_pdf([metin * 3, SAYFA_1 * 2]), "application/pdf")


def _uc_makale_yukle(at):
    at.checkbox(key="consent").check().run()
    at.file_uploader[0].set_value([_pdf("bir.pdf", "Birinci belge metni. "), _pdf("iki.pdf", "Ikinci belge metni. "),
                                   _pdf("uc.pdf", "Ucuncu belge metni. ")]).run()
    kimlik = {d.filename: k for k, d in at.session_state["uploads"].items()}
    assert set(kimlik) == {"bir.pdf", "iki.pdf", "uc.pdf"}
    assert not at.file_uploader[0].value  # kutu boş: içinde kalan dosya kaldırılan makaleyi geri getirebilirdi
    return kimlik


def _secili(at, onek):
    return {c.key.removeprefix(onek) for c in at.checkbox if (c.key or "").startswith(onek) and c.value}


def test_ortadaki_makale_kaldirilinca_yalniz_o_silinir_ve_geri_gelmez(ortam):
    at = _calistir()
    k = _uc_makale_yukle(at)
    for d in k.values():
        at.checkbox(key=f"qa_sel_{d}").check()
        at.checkbox(key=f"cmp_sel_{d}").check()
    _sor(at)  # form seçimlerini gönder
    at.button(key=f"remove_{k['iki.pdf']}").click().run()
    kalan = {k["bir.pdf"], k["uc.pdf"]}
    assert set(at.session_state["uploads"]) == kalan
    assert _secili(at, "qa_sel_") == kalan and _secili(at, "cmp_sel_") == kalan
    at.sidebar.radio[0].set_value("Sahte İkincil").run()  # sonraki çalıştırmada da geri gelmemeli
    assert set(at.session_state["uploads"]) == kalan
    assert len(_kartlar(at)) == 8 and not at.exception


def test_tumunu_kaldir_makaleleri_ve_vektorlerini_siler_geri_getirmez(ortam):
    at = _calistir()
    bos = len(at.session_state["embedder"]._memory)
    _uc_makale_yukle(at)
    assert len(at.session_state["embedder"]._memory) > bos
    at.button(key="remove_all").click().run()
    at.run()
    assert at.session_state["uploads"] == {} and len(_kartlar(at)) == 6
    assert len(at.session_state["embedder"]._memory) == bos
    assert not any((b.key or "").startswith("remove_") for b in at.button) and not at.exception


def test_kaldirilan_makale_yeniden_yuklenebilir(ortam):
    at = _calistir()
    k = _uc_makale_yukle(at)
    at.button(key=f"remove_{k['iki.pdf']}").click().run()
    at.file_uploader[0].set_value([_pdf("iki.pdf", "Ikinci belge metni. ")]).run()
    assert k["iki.pdf"] in at.session_state["uploads"] and len(at.session_state["uploads"]) == 3


def test_kaldirilan_makalenin_sonuclari_silinir_digerininki_kalir(ortam):
    ortam.setattr("researchpilot.analysis.analyze_paper",
                  lambda corpus, llm, d, *, previous=None, on_progress=None: _sahte_analiz(d))
    at = _calistir()
    k = _uc_makale_yukle(at)
    for ad in ("bir.pdf", "iki.pdf"):
        at.selectbox[0].set_value(k[ad])
        next(b for b in at.button if b.label == "Analiz et").click().run()
    assert {a[0] for a in at.session_state["analyses"]} == {k["bir.pdf"], k["iki.pdf"]}
    at.button(key=f"remove_{k['iki.pdf']}").click().run()
    assert {a[0] for a in at.session_state["analyses"]} == {k["bir.pdf"]}
    assert "last_analysis" not in at.session_state and not at.exception


def test_soru_cevapta_ortadaki_secimi_kaldirmak_digerlerini_silmez(ortam):
    alinan = []

    def sahte(corpus, llm, question, doc_ids):
        alinan.append(doc_ids)
        raise LLMError("sahte", kind="timeout")

    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    ids = [c.key.removeprefix("qa_sel_") for c in at.checkbox if (c.key or "").startswith("qa_sel_")][:3]
    for d in ids:
        at.checkbox(key=f"qa_sel_{d}").check()
    at.text_area[0].input("Soru")
    _sor(at)
    at.checkbox(key=f"qa_sel_{ids[1]}").uncheck()
    _sor(at)
    assert alinan == [ids, [ids[0], ids[2]]]


def test_yukleme_ve_baslik_duzenleme_diger_secimleri_korur(ortam):
    at = _calistir()
    A, E = "doc-b6788b54e92b", "doc-c601e7ea1989"
    _sec(at, A, E)
    k = _uc_makale_yukle(at)
    at.text_input(key=f"title_{k['bir.pdf']}").input("Yeni Başlık").run()
    assert at.session_state["uploads"][k["bir.pdf"]].title == "Yeni Başlık"
    assert _secili(at, "cmp_sel_") == {A, E}


# --- Markdown güvenliği ve iz kaydı ----------------------------------------------------------------------

def test_model_metnindeki_gorsel_ve_baglanti_arayuzde_calismaz(ortam):
    zararli = "Sonuç ![x](https://saldirgan.example/?veri=gizli) ve [tıkla](https://saldirgan.example) [K1]"

    def sahte(corpus, llm, question, doc_ids):
        return QAAnswer.model_construct(
            question=question, answer=zararli, evidence_status="destekli", interpretation=zararli, warnings=[zararli],
            citations=[Citation.model_construct(source_id="K1", doc_id=doc_ids[0], doc_title=zararli, page=1,
                                                chunk_id="c", quote=zararli)],
            provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1,
            fallback_used=False)

    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input(zararli)
    _sor(at)
    metinler = [e.value for e in [*at.markdown, *at.info, *at.warning]] + [e.label for e in at.expander]
    ilgili = [m for m in metinler if "saldirgan" in m]
    assert len(ilgili) == 6  # soru, cevap, yorum, uyarı, alıntı, kaynak başlığı
    assert not any("](" in m.replace("\\](", "") or "![" in m.replace("!\\[", "") for m in ilgili)


@pytest.mark.parametrize("cevap, uyari", [("Doğruluk %99 olarak 25. sayfada verilir [K1].", 2),
                                          ("Doğruluk %91 olarak verilir [K1].", 0)])
def test_supheli_cevap_uyarilir_ama_gizlenmez(ortam, cevap, uyari):
    def sahte(corpus, llm, question, doc_ids):
        return QAAnswer.model_construct(
            question=question, answer=cevap, evidence_status="destekli", interpretation=None, warnings=[],
            citations=[Citation.model_construct(source_id="K1", doc_id=doc_ids[0], doc_title="Makale", page=1,
                                                chunk_id="c", quote="accuracy of 91%")],
            provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1,
            fallback_used=False)

    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input("Doğruluk kaç?")
    _sor(at)
    assert not at.exception and any(cevap.split(" [")[0] in m.value for m in at.markdown)  # cevap aynen görünür
    assert len([w for w in at.warning if "alıntılarda geçmiyor" in w.value or "sayfa numaraları" in w.value]) == uyari


def test_izler_sekmesi_yalniz_kendi_oturumunu_gosterir_ve_metin_kaydetmez(ortam, tmp_path):
    from researchpilot.llm import CallUsage
    durum = {"hata": False}

    def sahte(corpus, llm, question, doc_ids):
        if durum["hata"]:
            raise LLMError("ayrıntılı hata metni", kind="rate_limit", usage=CallUsage(http_requests=2, input_tokens=7))
        return QAAnswer.model_construct(
            question=question, answer="GIZLICEVAP", evidence_status="yetersiz", interpretation=None, warnings=[],
            citations=[], provider="Sahte Birincil", model="model-a", input_tokens=100, output_tokens=20,
            latency_ms=5, fallback_used=False, http_requests=1)

    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input("GIZLISORU")
    _sor(at)
    durum["hata"] = True
    _sor(at)
    ozet, tekil = (t.value for t in at.table)
    assert ["Hata" in d for d in ozet["Durum"]] == [True, False] and list(ozet["İstek"]) == ["2", "1"]
    assert list(ozet["Hata türü"]) == ["Kota / hız sınırı", "—"]
    # bilinmeyen token sıfır gösterilmez; hatalı işlemdeki kısmi toplam "en az" ile işaretlenir
    assert list(ozet["Girdi token"]) == ["en az 7", "100"] and list(ozet["Çıktı token"]) == ["Bilinmiyor", "20"]
    # tekil tabloda yalnız tek istekli işlem var; iki istekli işlem tahminle bölünmez
    assert list(tekil["No"]) == ["1"] and list(tekil["İstem sürümü"]) == [r"qa\_v2"]
    assert any("1 işlemin istekleri tek tek kaydedilmediği" in c.value for c in at.caption)
    assert "Henüz hesaplanmıyor" in _metin(at)
    dosya = next((tmp_path / "izler").glob("*.jsonl")).read_text(encoding="utf-8")
    assert len(dosya.splitlines()) == 2
    assert not any(x in dosya for x in ("GIZLI", "ayrıntılı", "doc-", "gizli-anahtar"))
    assert _calistir().session_state["traces"] == []  # başka oturum bu kayıtları görmez


def test_kanit_getirilemeyince_model_istegi_ve_iz_sayilmaz(ortam):
    ortam.setattr(researchpilot.qa, "answer_question", lambda c, l, q, d: QAAnswer(
        question=q, answer="Kanıt yok.", evidence_status="yetersiz", citations=[]))
    at = _calistir()
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check()
    at.text_area[0].input("Soru")
    _sor(at)
    assert at.session_state["traces"] == [] and at.session_state["requests"] == 0


# --- Yeni arayüz (öğrenci onayı: 23 Ara 2026) -------------------------------------------------------------

def test_ornek_soru_yalniz_kutuyu_doldurur_istek_gondermez(ortam):
    ortam.setattr(researchpilot.qa, "answer_question", lambda *a, **k: pytest.fail("istek gönderilmemeli"))
    at = _calistir()
    at.checkbox(key="qa_sel_doc-c601e7ea1989").check().run()
    at.button(key="sample_0").click().run()
    assert at.text_area[0].value == "Hangi veri seti kullanılmış?"
    assert at.session_state["requests"] == 0 and at.session_state["traces"] == [] and not at.exception


@pytest.mark.parametrize("deger,gorunur", [(None, False), ("false", False), ("true", True)])
def test_baglanti_testi_varsayilan_olarak_gizli(ortam, deger, gorunur):
    ortam.setenv("SHOW_CONNECTION_TEST", deger or "")
    at = _calistir()
    assert any(b.key == "connection_test" for b in at.button) is gorunur and not at.exception


def test_bos_durumlar_gosterilir(ortam):
    metin = _metin(_calistir())
    for beklenen in ("Henüz soru sormadınız", "Henüz analiz yok", "Henüz karşılaştırma yok", "Henüz işlem yok"):
        assert beklenen in metin


def test_yalniz_dogrulanmis_kaynak_kimligi_rozet_olur(ortam):
    def sahte(corpus, llm, question, doc_ids):
        return QAAnswer.model_construct(
            question=question, answer="Bir [K1, K2]. İki [K9]. Üç [K1](https://saldirgan.example).",
            evidence_status="kısmi", interpretation=None, warnings=[],
            citations=[Citation.model_construct(source_id=k, doc_id=d, doc_title=f"Makale {k}", page=2, chunk_id="c",
                                                quote="alıntı") for k, d in zip(("K1", "K2"), doc_ids)],
            provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1,
            fallback_used=True)

    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    for d in ("doc-c601e7ea1989", "doc-b6788b54e92b"):
        at.checkbox(key=f"qa_sel_{d}").check()
    at.text_area[0].input("Soru")
    _sor(at)
    cevap = next(m.value for m in at.markdown if m.value.startswith("Bir "))
    assert ":blue-badge[K1] :blue-badge[K2]" in cevap and "-badge[K9" not in cevap and cevap.count(":blue-badge[K1]") == 1
    assert any("Kısmen yanıtlandı" in r for r in _rozetler(at))
    assert {"**Makale K1**", "**Makale K2**"} <= {m.value.split("] ")[-1] for m in at.markdown}  # makaleye göre gruplu
    assert any("yedek sağlayıcı kullanıldı" in c.value for c in at.caption)


def test_analiz_hatasinda_yeniden_dene_dugmesi_calisir(ortam):
    from researchpilot.analysis import AnalysisError
    from researchpilot.llm import CallUsage
    cagrilar = []

    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        cagrilar.append(d)
        if len(cagrilar) == 1:
            raise AnalysisError("sahte hata", CallUsage(http_requests=1))
        return _sahte_analiz(d)

    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value("doc-c601e7ea1989")
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert any("sahte hata" in e.value for e in at.error) and _hak(at) == "39 / 40"
    at.button(key="an_retry_btn").click().run()
    assert len(cagrilar) == 2 and not at.error and "15.000 ürün yorumu." in _metin(at) and not at.exception


def _coklu_karsilastirma(ids):
    """Gerçek şema ile n makalelik sonuç: ilk iki makalenin metrikleri farklı (F1 ve doğruluk)."""
    from researchpilot.schemas import COMPARISON_DIMENSIONS, Comparison, ComparisonRow
    etiket = {d: f"M{i}" for i, d in enumerate(ids, start=1)}
    hucre = {d: _sahte_analiz(d).fields for d in ids}
    metinler = {"M1": ["Modelin F1 skoru test setinde 0.91 olarak ölçüldü."],
                "M2": ["Modelin accuracy değeri test setinde 82.89 olarak ölçüldü."]}
    return Comparison.model_validate({
        "doc_ids": ids, "labels": etiket, "titles": {d: f"Makale {etiket[d]}" for d in ids},
        "rows": [ComparisonRow(dimension=k, label=v, cells={d: hucre[d][k] for d in ids})
                 for k, v in COMPARISON_DIMENSIONS.items()],
        "warnings": [{"aspect": "veri seti", "text": "Veri setleri farklı.", "papers": ["M1", "M2"], "source": "kural"}],
        "metric_values": [{"paper": "M1", "metric": "F1", "value": 0.91, "setting": "test seti", "quote": metinler["M1"][0]},
                          {"paper": "M2", "metric": "accuracy", "value": 82.89, "quote": metinler["M2"][0]}],
        "metric_pages": {0: [4], 1: [7]}, "overview": "İki çalışma farklı veri kullanıyor.", "llm_requests": 1},
        context={"labels": set(etiket.values()), "paper_passages": metinler})


@pytest.mark.parametrize("n", [2, 3, 4])
def test_iki_uc_dort_makaleli_karsilastirma_ve_metrik_uyarisi(ortam, n):
    ortam.setattr("researchpilot.compare.compare_papers",
                  lambda corpus, llm, ids, analyses, *, on_progress=None: (_coklu_karsilastirma(ids), {}))
    at = _calistir()
    ids = [c.key.removeprefix("cmp_sel_") for c in at.checkbox if (c.key or "").startswith("cmp_sel_")][:n]
    _sec(at, *ids)
    at.button(key="cmp_submit").click().run()
    assert not at.exception
    metin = _metin(at)
    assert all(f":blue-badge[**M{i}**] **Makale M{i}**" in metin for i in range(1, n + 1)) and "**M5**" not in metin
    assert any("Metrikler farklı" in w.value and "M1: F1" in w.value and "M2: Doğruluk" in w.value for w in at.warning)
    assert any("Doğrudan karşılaştırmayın" in w.value and "veri seti" in w.value for w in at.warning)
    degerler = [(m.label, m.value) for m in at.metric]
    assert ("Metrik", "F1") in degerler and ("Metrik", "Doğruluk") in degerler
    assert any("Kaynak: M1, sayfa 4" == c.value for c in at.caption) and any("M2, sayfa 7" in c.value for c in at.caption)
    assert "Karşılaştırma özeti (Yapay zekâ taslağı)" in [h.value for h in at.header]


def test_secim_degisince_eski_karsilastirma_gizlenir_geri_donunce_istek_harcamaz(ortam):
    cagrilar = []

    def sahte(corpus, llm, ids, analyses, *, on_progress=None):
        cagrilar.append(list(ids))
        return _coklu_karsilastirma(ids), {}

    ortam.setattr("researchpilot.compare.compare_papers", sahte)
    at = _calistir()
    ids = [c.key.removeprefix("cmp_sel_") for c in at.checkbox if (c.key or "").startswith("cmp_sel_")][:3]
    _sec(at, *ids[:2])
    at.button(key="cmp_submit").click().run()
    assert "Karşılaştırma tablosu" in [h.value for h in at.header]
    _sec(at, ids[2])
    assert "Karşılaştırma tablosu" not in [h.value for h in at.header] and "Seçim değişti" in _metin(at)
    at.checkbox(key=f"cmp_sel_{ids[2]}").uncheck().run()
    assert "Karşılaştırma tablosu" in [h.value for h in at.header] and cagrilar == [ids[:2]] and not at.exception


def test_yukleme_siniri_yalniz_yuklenenlere_uygulanir(ortam):
    ortam.setenv("MAX_DOCS", "2")
    import streamlit as st
    st.cache_resource.clear()
    try:
        at = _calistir()
        at.checkbox(key="consent").check().run()
        at.file_uploader[0].set_value([_pdf(f"{a}.pdf", f"{a} belge metni. ") for a in ("bir", "iki", "uc")]).run()
        assert len(at.session_state["uploads"]) == 2 and len(_kartlar(at)) == 8  # 6 örnek + 2 yüklenen
        assert any("en fazla 2 makale" in e.value for e in at.error) and len(at.success) == 2
    finally:
        st.cache_resource.clear()


def test_islem_istegi_bilinmiyorsa_sifir_gosterilmez(ortam):
    def patlayan(*a, **k):
        raise RuntimeError("x")
    ortam.setattr("researchpilot.compare.compare_papers", patlayan)
    at = _calistir()
    _sec(at, "doc-c601e7ea1989", "doc-b6788b54e92b")
    at.button(key="cmp_submit").click().run()
    satir = at.table[0].value.iloc[0]
    assert {satir["İstek"], satir["Girdi token"], satir["Süre (sn)"]} == {"Bilinmiyor"} and len(at.table) == 1


def test_streamlit_ayar_dosyasi_gecerli_ve_guvenlik_ayarlari_korunuyor():
    """AppTest config.toml okumaz: bozuk dosyada testler geçer ama uygulama temasız ve 200 MB sınırıyla açılırdı."""
    import tomllib
    from pathlib import Path
    ayar = tomllib.loads((Path(__file__).parent.parent / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert ayar["server"]["maxUploadSize"] == 20 and ayar["client"]["showErrorDetails"] == "none"
    assert ayar["theme"]["base"] == "light" and ayar["theme"]["sidebar"]["backgroundColor"] == "#0F172A"
