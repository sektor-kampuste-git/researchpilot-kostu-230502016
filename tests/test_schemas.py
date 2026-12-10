"""Doğrulayıcı testleri: V1–V5 için geçerli ve geçersiz örnekler (SPEC KK6, KK7, KK15)."""
import pytest
from pydantic import ValidationError

from researchpilot.schemas import Citation, QADraft, quote_in_passage

BAGLAM = {"passages": {
    "K1": "Önerilen BERTurk modeli test kümesinde F1 skoru 0,91 elde etmiştir.",
    "K2": "Veri seti, 15.000 ürün yorumundan oluşmaktadır.",
}}


def _taslak(**kw):
    temel = {"answer": "Model F1 skoru 0,91 elde etmiştir [K1].", "evidence_status": "destekli",
             "citations": [{"source_id": "K1", "quote": "BERTurk modeli test kümesinde F1 skoru 0,91"}]}
    return QADraft.model_validate({**temel, **kw}, context=BAGLAM)


def test_gecerli_taslak_kabul_edilir():
    t = _taslak()
    assert t.citations[0].source_id == "K1"


def test_v1_uydurma_kaynak_kimligi_reddedilir():
    with pytest.raises(ValidationError, match="K9 getirilen kaynaklar arasında yok"):
        _taslak(answer="X [K9].", citations=[{"source_id": "K9", "quote": "BERTurk modeli test kümesinde"}])


def test_v4_kaynakta_olmayan_alinti_reddedilir_ama_bicim_farki_kabul():
    with pytest.raises(ValidationError, match="birebir geçmiyor"):
        _taslak(citations=[{"source_id": "K1", "quote": "Model doğruluğu yüzde 95 olarak bulunmuştur"}])
    assert quote_in_passage("berturk MODELİ test kümesinde, F1", BAGLAM["passages"]["K1"])
    assert quote_in_passage("Önerilen BERTurk ... F1 skoru 0,91", BAGLAM["passages"]["K1"])
    assert not quote_in_passage("0,91", BAGLAM["passages"]["K1"])  # çok kısa alıntı kanıt sayılmaz


def test_v5_kanit_durumu_tutarliligi():
    with pytest.raises(ValidationError, match="en az bir atıf"):
        _taslak(citations=[], answer="Model 0,91 F1 elde etti.")
    with pytest.raises(ValidationError, match="olmamalı"):
        _taslak(evidence_status="yetersiz")  # atıf varken 'yetersiz' olamaz
    with pytest.raises(ValidationError, match=r"\['K2'\]"):
        _taslak(answer="F1 0,91 [K1], 15.000 yorum [K2].")  # K2 işareti var ama alıntısı yok
    with pytest.raises(ValidationError, match=r"\['K2'\]"):
        _taslak(answer="F1 0,91 ve 15.000 yorum [K1, K2].")  # birleşik işaret de denetlenir (canlı testte bulundu)
    assert _taslak(answer="F1 0,91 [K1; K1].").evidence_status == "destekli"
    # Canlı testte bulundu: Gemini bazen makale adını parantezin içine yazıyor; K kimliği yine denetlenir.
    assert _taslak(answer="F1 0,91 [Makale A, K1].").evidence_status == "destekli"
    with pytest.raises(ValidationError, match=r"\['K2'\]"):
        _taslak(answer="F1 0,91 [Makale A, K1, K2].")
    with pytest.raises(ValidationError, match="işaretiyle gösterilmeli"):
        _taslak(answer="F1 0,91 [Tablo 2] ve (K1).")  # K içermeyen parantez işaret sayılmaz
    t = _taslak(evidence_status="yetersiz", citations=[], answer="Bu bilgi seçili makalelerde bulunamadı.")
    assert t.evidence_status == "yetersiz"


def test_baglam_yoksa_dogrulama_sessizce_gecmez():
    with pytest.raises(ValidationError, match="bağlamı eksik"):
        QADraft.model_validate({"answer": "x [K1]", "evidence_status": "destekli",
                                "citations": [{"source_id": "K1", "quote": "BERTurk modeli test"}]})


def test_v2_v3_cozulmus_atif_sayfa_ve_belge_kontrolu():
    ctx = {"selected_doc_ids": {"docA"}, "page_counts": {"docA": 5, "docB": 3},
           "chunk_pages": {"docA:p2:c0": 2, "docB:p1:c0": 1}}
    temel = {"source_id": "K1", "doc_id": "docA", "doc_title": "A", "page": 2, "chunk_id": "docA:p2:c0", "quote": "q"}
    assert Citation.model_validate(temel, context=ctx).page == 2
    with pytest.raises(ValidationError, match="seçili belgelerden biri değil"):
        Citation.model_validate({**temel, "doc_id": "docB", "chunk_id": "docB:p1:c0", "page": 1}, context=ctx)
    with pytest.raises(ValidationError, match="sayfa aralığı dışında"):
        Citation.model_validate({**temel, "page": 9}, context=ctx)
    with pytest.raises(ValidationError, match="eşleşmiyor"):
        Citation.model_validate({**temel, "page": 3}, context=ctx)
