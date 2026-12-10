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
