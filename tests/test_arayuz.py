"""Arayüzün ağsız testleri: künye kartları, dışa aktarma güvenliği, seçimi temizleme, saat dilimi ve kontrast (24 Ara 2026)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import researchpilot.qa
from researchpilot.schemas import Citation, QAAnswer
from test_app import (_calistir, _coklu_karsilastirma, _hak, _metin, _pdf, _sahte_analiz, _sec, _secili,  # noqa: F401
                      _sor, ortam)

KOK = Path(__file__).parent.parent
E, A = "doc-c601e7ea1989", "doc-b6788b54e92b"
ZARARLI = "Sonuç ![x](https://saldirgan.example/a.png) <img src=x> [tıkla](https://saldirgan.example) [K1]"


@pytest.fixture
def indirilen(ortam):
    """`st.download_button` çağrılarını yakalar: dosya adı → (içerik, diğer seçenekler)."""
    import streamlit as st
    alinan, asil = {}, st.download_button

    def yakala(label, data, **k):
        alinan[k["file_name"]] = (data, k)
        return asil(label, data, **k)
    ortam.setattr(st, "download_button", yakala)
    return alinan


def _cevap(metin=ZARARLI, durum="destekli", alinti="ilk satır\n# sahte başlık"):
    def sahte(corpus, llm, question, doc_ids):
        return QAAnswer.model_construct(
            question=question, answer=metin, evidence_status=durum, interpretation="Yorum metni.", warnings=[],
            citations=[Citation.model_construct(source_id="K1", doc_id=d, doc_title=corpus.documents[d].title, page=3,
                                                chunk_id="c", quote=alinti) for d in doc_ids[:1]],
            provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1,
            fallback_used=False, http_requests=1)
    return sahte


def _etkin_baglanti(metin: str) -> bool:
    """Kaçışsız Markdown bağlantısı/görseli ya da kaçışsız HTML etiketi var mı (künye adresleri `<https://...>` hariç)?"""
    metin = re.sub(r"<https://[\w./:-]+>", "", metin)
    return bool(re.search(r"(?<!\\)\]\(", metin) or re.search(r"(?<!\\)<[a-zA-Z/!]", metin))


def test_ornek_kartlari_kunyeyi_kaynak_dosyadan_gosterir(ortam):
    at = _calistir()
    metin = _metin(at)
    for k in json.loads((KOK / "data/corpus/manifest.json").read_text(encoding="utf-8"))["belgeler"]:
        assert k["yazarlar"] in metin and f"Lisans: {k['lisans']} · [Makalenin kaynağı]({k['kaynak']})" in metin
    etiketler = [c.label for c in at.checkbox if (c.key or "").startswith("qa_sel_")]
    assert any("(Mutlu ve Özgür, 2022; İngilizce" in e for e in etiketler)
    assert any("(Çakıcı ve ark., 2024;" in e for e in etiketler) and any("(Kavi, 2021;" in e for e in etiketler)


def test_yuklenen_makaleye_yazar_yil_lisans_uydurulmaz(ortam):
    at = _calistir()
    at.checkbox(key="consent").check().run()
    at.file_uploader[0].set_value([_pdf("bir.pdf", "Birinci belge metni. ")]).run()
    assert any("Yazar ve yıl bilgisi PDF'ten okunmaz" in c.value for c in at.caption)
    assert sum("Lisans:" in c.value for c in at.caption) == 6 and not at.exception  # yalnız 6 örnek


def test_secimi_temizle_yalniz_soru_cevap_secimini_kaldirir(ortam):
    at = _calistir()
    assert at.button(key="qa_clear").disabled
    _sec(at, E, A)
    at.checkbox(key=f"qa_sel_{E}").check().run()
    at.button(key="qa_clear").click().run()
    assert _secili(at, "qa_sel_") == set() and _secili(at, "cmp_sel_") == {E, A} and _hak(at) == "40 / 40"
    assert not at.exception


def test_soru_cevap_indirmesi_kaynakli_taslak_notlu_ve_etkisiz_baglantili(ortam, indirilen):
    ortam.setattr(researchpilot.qa, "answer_question", _cevap())
    at = _calistir()
    assert not indirilen  # sonuç yokken indirme düğmesi de yok
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    icerik, secenek = indirilen["researchpilot-soru-cevap.md"]
    assert "sayfa 3" in icerik and "## Dayandığı alıntılar" in icerik and "Model yorumu" in icerik
    assert "taslak" in icerik.lower() and "Türkçe Duygu Sınıflandırma" in icerik
    assert not _etkin_baglanti(icerik) and "\n# sahte başlık" not in icerik  # alıntı yeni başlık başlatamaz
    assert secenek["on_click"] == "ignore" and _hak(at) == "39 / 40" and not at.exception


def test_baglanti_denetimi_etkin_baglantiyi_gercekten_yakalar():
    assert _etkin_baglanti(ZARARLI) and _etkin_baglanti("[a](https://x.example)") and _etkin_baglanti("<script>")
    assert not _etkin_baglanti(r"\[a\](x) \<img\> <https://aclanthology.org/a.pdf>")


def test_yetersiz_cevap_dogrulanmis_gorunmez_ve_yol_gosterir(ortam, indirilen):
    ortam.setattr(researchpilot.qa, "answer_question", lambda c, l, q, d: QAAnswer.model_construct(
        question=q, answer="Kanıt yok.", evidence_status="yetersiz", interpretation=None, warnings=[], citations=[],
        provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1, fallback_used=False,
        http_requests=1))
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert "Alıntılar kaynakta bulundu" not in _metin(at) and "Dayandığı alıntılar" not in [h.value for h in at.header]
    assert any("Ne yapabilirsiniz" in c.value for c in at.caption)
    assert "Dayandığı alıntılar" not in indirilen["researchpilot-soru-cevap.md"][0] and not at.exception


def test_analiz_indirmesi_on_bir_alani_ve_durumlarini_icerir(ortam, indirilen):
    from researchpilot.schemas import ANALYSIS_FIELDS
    ortam.setattr("researchpilot.analysis.analyze_paper",
                  lambda corpus, llm, d, *, previous=None, on_progress=None: _sahte_analiz(d, eksik=True))
    at = _calistir()
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    icerik = indirilen["researchpilot-analiz.md"][0]
    assert all(f"### {ad}\n" in icerik for ad in ANALYSIS_FIELDS.values())
    assert "sayfa 3" in icerik and "_Doğrulanamadı_" in icerik and "_Alınamadı_" in icerik and "_Bulunamadı_" in icerik
    assert not _etkin_baglanti(icerik) and not at.exception


@pytest.mark.parametrize("n", [2, 4])
def test_karsilastirma_indirmesi_uyariyi_kosulu_ve_ustunluk_notunu_korur(ortam, indirilen, n):
    ortam.setattr("researchpilot.compare.compare_papers",
                  lambda corpus, llm, ids, analyses, *, on_progress=None: (_coklu_karsilastirma(ids), {}))
    at = _calistir()
    ids = [c.key.removeprefix("cmp_sel_") for c in at.checkbox if (c.key or "").startswith("cmp_sel_")][:n]
    _sec(at, *ids)
    at.button(key="cmp_submit").click().run()
    icerik = indirilen["researchpilot-karsilastirma.md"][0]
    assert "daha iyi olduğunu söylemez" in icerik and "Veri setleri farklı." in icerik and "sıralama için" in icerik
    assert "Koşul: test seti" in icerik and "Koşul: belirtilmemiş" in icerik and "Sayfa 4" in icerik
    assert all(f"**M{i}** · Makale M{i}" in icerik for i in range(1, n + 1)) and not at.exception


def test_iz_saati_turkiye_saatiyle_gosterilir_kayit_utc_kalir(ortam):
    from datetime import datetime, timedelta
    ortam.setattr(researchpilot.qa, "answer_question", _cevap("Cevap [K1]."))
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    kayit = datetime.fromisoformat(at.session_state["traces"][0].time_utc)
    assert kayit.utcoffset() == timedelta(0)
    assert at.table[0].value.iloc[0]["Türkiye saati"] == (kayit + timedelta(hours=3)).strftime("%H:%M:%S")


def test_secili_ve_gercekte_kullanilan_model_ayri_gosterilir(ortam):
    at = _calistir()
    assert sum("Seçili model: Sahte Birincil · model-a" in c.value for c in at.caption) == 3  # soru, analiz, karşılaştırma
    assert any("Bu bir yapay zekâ asistanıdır" in c.value for c in at.sidebar.caption)
    at.sidebar.radio[0].set_value("Sahte İkincil").run()
    assert sum("Seçili model: Sahte İkincil · model-b" in c.value for c in at.caption) == 3


def _oran(a: str, b: str) -> float:
    def isik(h):
        k = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        k = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in k]
        return .2126 * k[0] + .7152 * k[1] + .0722 * k[2]
    x, y = sorted((isik(a), isik(b)), reverse=True)
    return (x + .05) / (y + .05)


@pytest.mark.parametrize("tema", [0, 1])
def test_soluk_yazi_her_iki_temada_okunur(tema):
    """İkincil yazı, kart ve sayfa zemininde en az 4,5:1 (WCAG AA)."""
    renk = {ad: (acik, koyu)[tema] for ad, acik, koyu in re.findall(
        r"--rp-([\w-]+):light-dark\((#\w{6}), (#\w{6})\)", (KOK / "app.py").read_text(encoding="utf-8"))}
    assert len(renk) == 7
    assert all(_oran(renk["soluk"], renk[z]) >= 4.5 for z in ("kart", "zemin", "acik"))
    assert _oran(renk["vurgu"], renk["kart"]) >= 4.5


# ---------------------------------------------------------------- sayısal sonuçlar, uyarılar ve dışa aktarma (24 Ara 2026)

KAYNAK_M1 = ("T-BERTmarked-MP achieves the best results with 67% F1-score, while T-BERT is the worst with 61% F1-score. "
             "They both have approximately 65% F1-scores.")
KAYNAK_M2 = "En yüksek doğruluk oranı 82.89(%) ile ConvBERTurk modelinde, en düşük değer ise 81.46 ile DistilBERTurk modelindedir."
KAYNAK_M4 = "Modelin F1 skoru 0.91 olarak ölçüldü."
SAYILAR = [  # kasıtlı olarak makale sırasında değil
    {"paper": "M2", "metric": "doğruluk", "value": 82.89, "setting": "ConvBERTurk", "quote": KAYNAK_M2},
    {"paper": "M1", "metric": "F1-score", "value": 67, "setting": "T-BERTmarked-MP", "quote": KAYNAK_M1[:73]},
    {"paper": "M1", "metric": "F1-scores", "value": 65, "setting": "Uydurma-Koşul", "quote": KAYNAK_M1[-43:]},
    {"paper": "M2", "metric": "doğruluk", "value": 81.46, "setting": None, "quote": KAYNAK_M2},
    {"paper": "M4", "metric": "F1", "value": 0.91, "setting": None, "quote": KAYNAK_M4}]
UYARILAR = [
    {"aspect": "eksik bilgi", "text": "Eksik bilgi uyarısı.", "papers": ["M2"], "source": "kural"},
    {"aspect": "veri seti", "text": "Birinci veri uyarısı.", "papers": ["M1", "M2"], "source": "model"},
    {"aspect": "diğer", "text": "Diğer uyarı.", "papers": ["M1"], "source": "model"},
    {"aspect": "metrik", "text": "Metrik uyarısı.", "papers": ["M1", "M2"], "source": "kural"},
    {"aspect": "deney düzeni", "text": "Düzen uyarısı.", "papers": ["M1", "M2"], "source": "model"},
    {"aspect": "veri seti", "text": "İkinci veri uyarısı.", "papers": ["M1", "M2"], "source": "kural"}]


def _zengin(ids, sayilar=SAYILAR, uyarilar=UYARILAR):
    from researchpilot.schemas import COMPARISON_DIMENSIONS, Comparison, ComparisonRow
    etiket = {d: f"M{i}" for i, d in enumerate(ids, start=1)}
    sayilar = [m for m in sayilar if m["paper"] in etiket.values()]
    hucre = {d: _sahte_analiz(d).fields for d in ids}
    return Comparison.model_validate({
        "doc_ids": ids, "labels": etiket, "titles": {d: f"Makale {etiket[d]}" for d in ids},
        "rows": [ComparisonRow(dimension=k, label=v, cells={d: hucre[d][k] for d in ids})
                 for k, v in COMPARISON_DIMENSIONS.items()],
        "warnings": uyarilar, "metric_values": sayilar, "metric_pages": {i: [i + 3] for i in range(len(sayilar))},
        "notes": ["Bir öğe gösterilmiyor."], "overview": "Özet cümlesi.", "llm_requests": 1},
        context={"labels": set(etiket.values()),
                 "paper_passages": {"M1": [KAYNAK_M1], "M2": [KAYNAK_M2], "M4": [KAYNAK_M4]}})


def _karsilastir(ortam, n, **k):
    ortam.setattr("researchpilot.compare.compare_papers",
                  lambda corpus, llm, ids, analyses, *, on_progress=None: (_zengin(ids, **k), {}))
    at = _calistir()
    _sec(at, *[c.key.removeprefix("cmp_sel_") for c in at.checkbox if (c.key or "").startswith("cmp_sel_")][:n])
    at.button(key="cmp_submit").click().run()
    assert not at.exception
    return at


def _kopya(at) -> str:
    return next(c.value for c in at.code if "makale karşılaştırması" in c.value)


@pytest.mark.parametrize("n", [2, 3, 4])
def test_sayisal_sonuclar_makale_sirasinda_gruplanir_bos_makale_gizlenmez(ortam, n):
    at = _karsilastir(ortam, n)
    metin = [m.value for m in at.markdown]
    sira = [m for m in metin if m in ("**67%**", "**65%**", "**82.89(%)**", "**81.46**", "**0.91**")]
    assert sira == ["**67%**", "**65%**", "**82.89(%)**", "**81.46**"] + (["**0.91**"] if n == 4 else [])
    bos = [c for c in at.caption if c.value.startswith("Gösterilebilecek sayısal değer yok")]
    assert len(bos) == (1 if n > 2 else 0)                      # M3'ün değeri yok ama kartı var
    # her değerin kendi alıntısı ve kendi sayfası durur (gruplama eşleşmeyi bozmaz)
    for sayfa, etiket, alinti in ((3, "M2", KAYNAK_M2), (4, "M1", KAYNAK_M1[:73]), (5, "M1", KAYNAK_M1[-43:])):
        kutu = next(e for e in at.expander if e.label == f"Alıntı · sayfa {sayfa}")  # satırın altında açılır
        assert kutu.caption[0].value == f"Kaynak: {etiket}, sayfa {sayfa}" and kutu.markdown[0].value == f"> {alinti}"


def test_deger_aciklamalari_yalniz_kaynaktaki_kanitla_yazilir(ortam):
    at = _karsilastir(ortam, 4)
    notlar = [c.value for c in at.caption]
    assert notlar.count("Kaynakta yaklaşık değer olarak geçiyor.") == 1            # yalnız 'approximately 65%'
    assert notlar.count("Birim: yüzde (işaret kaynakta sayının yanında).") == 3    # 67%, 65%, 82.89(%)
    assert notlar.count("Birim, sayının yanında açıkça belirtilmemiştir.") == 2    # 81.46 ve 0.91 yüzde sayılmaz
    assert sum("Koşul kaynakta doğrulanamadı" in c for c in notlar) == 1           # yalnız uydurma koşul
    assert any("hangi metriğe ve deney koşuluna ait olduğunu" in c and "en fazla 3 değer" in c for c in notlar)
    assert not any("otomatik doğrulandı" in c and "metrik" in c for c in notlar)


@pytest.mark.parametrize("alinti, deger, beklenen", [
    ("approximately 65% F1", "65%", True), ("yaklaşık olarak %65 F1", "%65", True), ("~0.65 F1", "0.65", True),
    ("F1 65 civarında", "65", True), ("about 65% F1", "65%", False), ("F1 65%", "65%", False),
    ("yaklaşık 3 puan artarak 65", "65", False), ("approximately 65%, exactly 65%", "65%", False),
    ("approximately 65.5 ve 65", "65", False)])
def test_yaklasik_etiketi_sayinin_yanindaki_ifadeyi_arar(ortam, alinti, deger, beklenen):
    import app
    from researchpilot.schemas import MetricValue
    m = MetricValue.model_construct(paper="M1", metric="F1", value=65, value_text=deger, unit=None, quote=alinti)
    assert app._is_approximate(m) is beklenen


def test_uyarilar_gruplanir_hicbiri_ve_kaynagi_kaybolmaz(ortam):
    at = _karsilastir(ortam, 2)
    ana = [w.value for w in at.warning if "Metrik uyarısı." in w.value]
    assert len(ana) == 1 and ana[0].count("**Veri seti**") == 1
    assert all(m in ana[0] for m in ("Birinci veri uyarısı. _(yapay zekâ yorumu)_", "İkinci veri uyarısı. _(otomatik kural)_",
                                     "Düzen uyarısı. _(yapay zekâ yorumu)_", "Metrik uyarısı. _(otomatik kural)_"))
    assert "Eksik bilgi uyarısı." not in ana[0]
    diger = next(e for e in at.expander if e.label.startswith("2 uyarı daha"))
    icerik = " ".join(m.value for m in diger.markdown)
    assert "Eksik bilgi uyarısı. _(otomatik kural)_" in icerik and "Diğer uyarı. _(yapay zekâ yorumu)_" in icerik
    sayi = [w.value for w in at.warning if "Doğrudan karşılaştırmayın" in w.value]
    assert len(sayi) == 1 and "M1: F1; M2: Doğruluk" in sayi[0] and "veri seti, deney düzeni" in sayi[0]


def test_yalniz_eksik_bilgi_uyarisi_varsa_dogrudan_gorunur(ortam):
    at = _karsilastir(ortam, 2, uyarilar=UYARILAR[:1])
    assert any("Eksik bilgi uyarısı." in w.value for w in at.warning)
    assert not any("uyarı daha" in e.label for e in at.expander)


def test_hic_sayisal_deger_yoksa_makaleler_adiyla_aciklanir(ortam, indirilen):
    at = _karsilastir(ortam, 2, sayilar=[])
    assert any(c.value.startswith("M1, M2: Gösterilebilecek sayısal değer yok") for c in at.caption)
    assert _kopya(at).count("Gösterilebilecek sayısal değer yok") == 2
    assert indirilen["researchpilot-karsilastirma.md"][0].count("Gösterilebilecek sayısal değer yok") == 2


def test_kopyalanan_ve_indirilen_karsilastirma_ayni_bilgiyi_tasir(ortam, indirilen):
    at = _karsilastir(ortam, 4)
    kopya, dosya = _kopya(at), indirilen["researchpilot-karsilastirma.md"][0]
    ortak = [u["text"] for u in UYARILAR] + ["otomatik kural", "yapay zekâ", "Bir öğe gösterilmiyor.", "Özet cümlesi.",
             "67%", "65%", "82.89(%)", "81.46", "0.91", "Koşul: T-BERTmarked-MP", "Koşul: belirtilmemiş",
             "Uydurma-Koşul (kaynakta doğrulanamadı)", "Kaynakta yaklaşık değer olarak geçiyor.", "açıkça belirtilmemiştir",
             KAYNAK_M1[:73], KAYNAK_M1[-43:], KAYNAK_M2, KAYNAK_M4, "Doğrudan karşılaştırmayın.", "en fazla 3 değer",
             "Gösterilebilecek sayısal değer yok", "daha iyi olduğunu söylemez", "taslak", "https://aclanthology.org"]
    assert [x for x in ortak if x not in kopya] == [] and [x for x in ortak if x not in dosya] == []
    for i in range(3, 8):
        assert f"Sayfa {i}" in kopya and f"Sayfa {i}" in dosya
    assert kopya.index("67%") < kopya.index("82.89(%)") and not _etkin_baglanti(dosya)


def test_zararli_model_metni_karsilastirmada_etkisiz(ortam, indirilen):
    kotu = "![x](https://saldirgan.example/a.png) <img src=x> [tıkla](https://saldirgan.example)"
    at = _karsilastir(ortam, 2, uyarilar=[{"aspect": "veri seti", "text": kotu + "\n# sahte başlık", "papers": ["M1"],
                                           "source": "model"}],
                      sayilar=[{**SAYILAR[1], "setting": kotu}])
    gorunen = " ".join(e.value for e in [*at.markdown, *at.warning, *at.caption] if "saldirgan" in e.value)
    assert "saldirgan" in gorunen and not _etkin_baglanti(gorunen) and "\n# sahte" not in gorunen
    assert not _etkin_baglanti(indirilen["researchpilot-karsilastirma.md"][0])


def test_analiz_ozeti_sade_kaynakca_bilgisi_uyari_degil_gercek_uyari_kalir(ortam):
    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        return _sahte_analiz(d).model_copy(update={"warnings": ["Kaynakça bölümü (3 parça) analiz aramasına alınmadı.",
                                                               "Anlamsal arama kapalı."]})
    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    uyarilar, notlar = [w.value for w in at.warning], [c.value for c in at.caption]
    assert any("Anlamsal arama kapalı." in w for w in uyarilar) and not any("Kaynakça bölümü" in w for w in uyarilar)
    assert any("Kaynakça bölümü (3 parça)" in c for c in notlar)
    assert sum("Soru-Cevap sekmesinden sorabilirsiniz" in c for c in notlar) == 1   # alan başına tekrarlanmaz
    assert any(e.label == "Alıntılar (1) · sayfa 3" for e in at.expander)
    kopya = next(c.value for c in at.code if "Veri setleri:" in c.value)
    assert "Uyarı: Anlamsal arama kapalı." in kopya and not at.exception


@pytest.mark.parametrize("alinti, deger, metrik, beklenen", [
    ("F1 67% oldu", "67%", "F1", "işaret kaynakta"), ("oran 82.89(%) oldu", "82.89(%)", "doğruluk", "işaret kaynakta"),
    ("doğruluk yüzde 81.46 oldu", "81.46", "doğruluk", "sözcükle"), ("accuracy of 81.46 percent", "81.46", "accuracy", "sözcükle"),
    ("oranı 82.89(%), en düşük 81.46 oldu", "81.46", "doğruluk", "açıkça belirtilmemiştir"),
    ("yüzde 81.46, başka deneyde 81.46", "81.46", "doğruluk", "açıkça belirtilmemiştir"),
    ("F1 0.91", "0.91", "F1", "açıkça belirtilmemiştir"), ("MAE 3.2 cm", "3.2", "MAE", "doğrulanamadı")])
def test_birim_yalniz_sayinin_yanindaki_kanitla_yazilir(ortam, alinti, deger, metrik, beklenen):
    """Şemanın `unit` alanı 'yüzde' dese bile, işaret başka sayıya aitse yüzde yazılmaz."""
    import app
    from researchpilot.schemas import MetricValue
    m = MetricValue.model_construct(paper="M1", metric=metrik, value=1, value_text=deger, unit="yüzde", quote=alinti)
    assert beklenen in app._unit_note(m) and m.value_text == deger
    assert app._unit_note(m).startswith("Birim: yüzde") is (beklenen in ("işaret kaynakta", "sözcükle"))


def _analiz_ac(ortam, **guncelle):
    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        an = _sahte_analiz(d, eksik=True)
        alan = an.fields["datasets"].model_copy(update=guncelle)
        return an.model_copy(update={"fields": {**an.fields, "datasets": alan}})
    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert not at.exception
    return at


def _atif(alinti):
    return [Citation.model_construct(source_id="K1", doc_id=E, doc_title="T", page=4, chunk_id="c", quote=alinti)]


def test_analizde_alintida_gorunmeyen_sayi_hata_denmeden_bildirilir(ortam, indirilen):
    at = _analiz_ac(ortam, value="F1 %67, %61 ve yaklaşık %65.", citations=_atif("67% F1-score, while T-BERT has 61%"))
    notlar = [c.value for c in at.caption if "doğrudan içermiyor" in c.value]
    assert len(notlar) == 1 and "doğrudan içermiyor: 65." in notlar[0] and "yanlış olduğu anlamına gelmez" in notlar[0]
    assert "sayfalar: 4" in notlar[0] and not any("içermiyor" in w.value for w in at.warning)
    kopya = next(c.value for c in at.code if "makale analizi" in c.value)
    assert "doğrudan içermiyor: 65." in kopya and "doğrudan içermiyor: 65." in indirilen["researchpilot-analiz.md"][0]


def test_analizde_butun_sayilar_alintidaysa_not_cikmaz(ortam):
    at = _analiz_ac(ortam, value="F1 %67 ve %61.", citations=_atif("67% F1-score, while T-BERT has 61%"))
    assert not any("doğrudan içermiyor" in c.value for c in at.caption)
    assert sum("Alanlardaki her cümle ayrıca" in c.value for c in at.caption) == 1


def test_analiz_kopyasi_ve_indirmesi_ayni_bilgiyi_tasir(ortam, indirilen):
    from researchpilot.schemas import ANALYSIS_FIELDS
    at = _analiz_ac(ortam, citations=_atif("birebir alıntı metni"))
    kopya, dosya = next(c.value for c in at.code if "makale analizi" in c.value), indirilen["researchpilot-analiz.md"][0]
    ortak = [*ANALYSIS_FIELDS.values(), "birebir alıntı metni", "sayfa 4", "doğruluk puanı değildir", "her cümle ayrıca",
             "Doğrulanamadı", "Alınamadı", "Bulunamadı", "incelenen sayfalar", "taslak", "https://dergipark.org.tr"]
    assert [x for x in ortak if x not in kopya] == [] and [x for x in ortak if x not in dosya] == []


def test_soru_cevap_kopyasi_durumu_ve_butun_uyarilari_tasir(ortam, indirilen):
    def sahte(corpus, llm, q, ids):
        return _cevap("Oran 999 oldu [K1].", "kısmi")(corpus, llm, q, ids).model_copy(update={"warnings": ["Sistem uyarısı."]})
    ortam.setattr(researchpilot.qa, "answer_question", sahte)
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    kopya = next(c.value for c in at.code if c.value.startswith("Soru: "))
    for x in ("Kısmen yanıtlandı", "Sistem uyarısı.", "999", "alıntılarda geçmiyor", "her cümle ayrıca", "sayfa 3", "taslak"):
        assert x in kopya and x in indirilen["researchpilot-soru-cevap.md"][0], x
    assert not at.exception


def test_model_uyarilari_alinamazsa_ve_hic_uyari_yoksa_acikca_yazilir(ortam, indirilen):
    from researchpilot.compare import MODEL_FAILED_NOTE
    not_ = f"{MODEL_FAILED_NOTE} (hata). Tablo ve kural tabanlı uyarılar gösteriliyor."
    ortam.setattr("researchpilot.compare.compare_papers", lambda corpus, llm, ids, analyses, *, on_progress=None: (
        _zengin(ids, uyarilar=[]).model_copy(update={"notes": [not_, "Sıradan not."]}), {}))
    at = _calistir()
    _sec(at, E, A)
    at.button(key="cmp_submit").click().run()
    assert any(MODEL_FAILED_NOTE in w.value for w in at.warning) and not any("Sıradan not." in w.value for w in at.warning)
    assert any("doğrudan karşılaştırılabilir olduğunu göstermez" in i.value for i in at.info)
    for metin in (_kopya(at), indirilen["researchpilot-karsilastirma.md"][0]):
        assert "karşılaştırılabilir olduğunu göstermez" in metin and "Sıradan not." in metin
    assert not at.exception


def test_gizlilik_metni_yedek_hizmeti_secime_gore_adiyla_yazar(ortam):
    at = _calistir()
    gizlilik = lambda: " ".join(c.value for e in at.sidebar.expander if "Gizlilik" in e.label for c in e.caption)
    assert "metni de arama için" in gizlilik() and "seçili hizmete (Sahte Birincil)" in gizlilik()
    assert "yedek hizmete (Sahte İkincil)" in gizlilik()
    assert any("yedek hizmete (Sahte İkincil) gider" in c.value and "Sorunuz" in c.value for c in at.main.caption)
    at.sidebar.radio[0].set_value("Sahte İkincil").run()
    assert "seçili hizmete (Sahte İkincil)" in gizlilik() and "yedek hizmete (Sahte Birincil)" in gizlilik()


@pytest.mark.parametrize("n", [2, 3])
def test_karsilastirma_alintida_gorunmeyen_sayiyi_analizdeki_gibi_bildirir(ortam, indirilen, n):
    metin = "Öğrenme oranı 0.1, ısınma 300 adım, F1 %67."

    def sahte(corpus, llm, ids, analyses, *, on_progress=None):
        cmp = _zengin(ids)
        satir = next(r for r in cmp.rows if r.dimension == "datasets")
        satir.cells[ids[0]] = satir.cells[ids[0]].model_copy(
            update={"value": metin, "citations": _atif("achieves 67% F1-score")})
        return cmp, {}
    at = _karsilastir(ortam, n)                                 # önce: sayıların hepsi alıntıdaysa not yok
    assert not any("doğrudan içermiyor" in c.value for c in at.caption) and "doğrudan içermiyor" not in _kopya(at)
    ortam.setattr("researchpilot.compare.compare_papers", sahte)
    at.button(key="cmp_submit").click().run()
    assert not at.exception
    beklenen = "Gösterilen alıntılar şu sayıları doğrudan içermiyor: 0.1; 300."
    notlar = [c.value for c in at.caption if "doğrudan içermiyor" in c.value]
    assert len(notlar) == 1 and beklenen in notlar[0] and "yanlış olduğu anlamına gelmez" in notlar[0]
    for rapor in (_kopya(at), indirilen["researchpilot-karsilastirma.md"][0]):
        assert rapor.count(f"Not: {beklenen}") == 1 and "sayfalar: 4" in rapor
        assert rapor.index(beklenen) < rapor.index("achieves 67% F1-score")   # not, kendi alıntısının üstünde


def test_ayni_modelin_farkli_deneylerdeki_degerleri_aciklanir(ortam, indirilen):
    at = _karsilastir(ortam, 2)
    aciklama = "Aynı model, makalenin farklı deneylerinde farklı değerler alabilir."
    assert sum(aciklama in w.value for w in at.warning) == 1   # sayıların hemen üstündeki uyarıda
    assert aciklama in _kopya(at) and aciklama in indirilen["researchpilot-karsilastirma.md"][0]


# ---------------------------------------------------------------- manuel hata vakaları MH-01 ve MH-02 (EVAL_PLAN §18)

ORTAK = "In this study, we also create a Twitter dataset with 3952 tweets."


def _alintili(ortam, atiflar, durum="destekli", secim=(A,)):
    """atiflar: (kaynak, makale, sayfa, alıntı). Cevap metni bütün kaynakları işaretler."""
    cevap = "Cevap " + " ".join(dict.fromkeys(f"[{k}]" for k, *_ in atiflar)) + "."
    kayit = [Citation.model_construct(source_id=k, doc_id=d, doc_title="Aynı Başlık", page=s, chunk_id=k, quote=q)
             for k, d, s, q in atiflar]
    ortam.setattr(researchpilot.qa, "answer_question", lambda c, l, q, d: QAAnswer.model_construct(
        question=q, answer=cevap, evidence_status=durum, interpretation=None, warnings=[], citations=kayit,
        provider="Sahte Birincil", model="model-a", input_tokens=1, output_tokens=1, latency_ms=1, fallback_used=False,
        http_requests=1, retrieved=[]))
    at = _calistir()
    for d in secim:
        at.checkbox(key=f"qa_sel_{d}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert not at.exception
    kartlar = [(re.findall(r"badge\[(K\d+)\]", e.label), re.search(r"Sayfa (\d+)", e.label)[1],
                [m.value for m in e.markdown]) for e in at.expander if "badge[K" in e.label]
    return at, kartlar, kayit


def test_ortusen_parcalardaki_ayni_alinti_tek_kartta_butun_kimliklerle(ortam, indirilen):
    at, kartlar, kayit = _alintili(ortam, [("K3", A, 2, ORTAK), ("K5", A, 2, ORTAK.replace("we also", "we  also"))])
    assert [(k, s) for k, s, _ in kartlar] == [(["K3", "K5"], "2")]
    assert sum("3952" in m.value for m in at.markdown) == 1
    assert any(":blue-badge[K3]" in m.value and ":blue-badge[K5]" in m.value for m in at.markdown)   # cevaptaki işaretler
    kopya = next(c.value for c in at.code if c.value.startswith("Soru:"))
    dosya = indirilen["researchpilot-soru-cevap.md"][0]
    for k in ("K3", "K5"):                                      # kopya ve dosyada her kimlik kendi alıntısıyla durur
        assert f"[{k}] Aynı Başlık, sayfa 2" in kopya and f"**{k}**" in dosya
    assert dosya.count("3952") == 2 and [c.source_id for c in kayit] == ["K3", "K5"] and "  also" in kayit[1].quote


@pytest.mark.parametrize("ikinci", [
    ("K5", A, 3, ORTAK), ("K5", E, 2, ORTAK), ("K5", A, 2, ORTAK.replace("3952", "3953")),
    ("K5", A, 2, ORTAK.replace("3952", "3.952")), ("K5", A, 2, ORTAK.replace("3952", "-3952")),
    ("K5", A, 2, ORTAK[:-1] + "?"), ("K5", A, 2, "We create a dataset of 3952 tweets.")],
    ids=["baska-sayfa", "baska-makale", "baska-sayi", "binlik", "eksi", "noktalama", "benzer-anlam"])
def test_farkli_sayfa_makale_ya_da_metin_birlestirilmez(ortam, ikinci):
    _, kartlar, _ = _alintili(ortam, [("K3", A, 2, ORTAK), ikinci], secim=(A, E))
    assert [k for k, _, _ in kartlar] == [["K3"], ["K5"]]


def test_ayni_kaynagin_farkli_alintilari_ve_butun_kimlikler_korunur(ortam):
    atiflar = [("K3", A, 2, ORTAK), ("K3", A, 2, "Second quote with 12 items."), ("K5", A, 2, ORTAK),
               ("K5", A, 2, "Third quote with 13 items."), ("K1", A, 4, "Fourth quote.")]
    at, kartlar, _ = _alintili(ortam, atiflar)
    assert [k for k, _, _ in kartlar] == [["K3", "K5"], ["K3"], ["K5"], ["K1"]]
    metin = "\n".join(m for _, _, ms in kartlar for m in ms)
    assert all(metin.count(q[:-1]) == 1 for q in {q for *_, q in atiflar})


@pytest.mark.parametrize("durum, var, yok", [
    ("kısmi", ("kesinlikle bulunmadığı anlamına gelmez", "ayrı bir soru olarak sormayı"), ("Erişilen makale", "Ne yapabilirsiniz")),
    ("yetersiz", ("Erişilen makale bölümlerinde", "Ne yapabilirsiniz"), ("kesinlikle bulunmadığı", "ayrı bir soru olarak")),
    ("destekli", (), ("Erişilen makale", "kesinlikle bulunmadığı", "ayrı bir soru olarak", "Ne yapabilirsiniz"))])
def test_kanit_mesajlari_yalniz_kendi_durumunda_ve_bir_kez(ortam, durum, var, yok):
    at, kartlar, _ = _alintili(ortam, [] if durum == "yetersiz" else [("K1", A, 2, ORTAK)], durum)
    yazilar = [x.value for x in (*at.caption, *at.warning, *at.info)]
    assert [sum(v in y for y in yazilar) for v in var] == [1] * len(var)
    assert not any(v in y for v in yok for y in yazilar)
    assert any("otomatik olarak doğrulandı" in y for y in yazilar) is (durum != "yetersiz")   # alıntı notu duruyor
    assert any("Cevap" in m.value for m in at.markdown) and len(kartlar) == (durum != "yetersiz")

# ---------------------------------------------------------------- arayüz yenilemesi (24 Ara 2026)

def test_uretici_model_ayrinti_acilmadan_gorunur_ve_secili_modelden_ayridir(ortam):
    """Yedek devreye girince seçili model A iken cevabı B üretir; bu, kapalı bir bölümde kalmamalı."""
    def yedekten(corpus, llm, q, ids):
        return _cevap("Metin [K1].")(corpus, llm, q, ids).model_copy(
            update={"provider": "Sahte İkincil", "model": "model-b", "fallback_used": True})
    ortam.setattr(researchpilot.qa, "answer_question", yedekten)
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    satir = "Bu sonucu üreten model: Sahte İkincil · model-b"
    kapali = [c.value for e in at.expander for c in e.caption]
    assert sum(satir in c.value for c in at.caption) == 1 and not any(satir in c for c in kapali)
    assert any("yedek sağlayıcı kullanıldı" in c.value for c in at.caption) and not at.exception


def test_islem_yokken_gostergeler_uydurma_deger_yazmaz(ortam):
    at = _calistir()
    olcu = {m.label: m.value for m in at.metric}
    assert olcu == {"Model isteği": "0", "Token": "0", "Ortalama model süresi": "—", "Tahmini maliyet": "—"}
    assert not at.table and not any("$" in m.value for m in at.metric)


def test_onay_metni_iki_hizmeti_ve_aktarilan_veriyi_onay_kutusunun_yaninda_yazar(ortam):
    at = _calistir()
    metin = next(m.value for m in at.markdown if "tüm metni" in m.value and "ilgili bölümleri" in m.value)
    assert "Sorunuz" in metin and "Sahte Birincil veya Sahte İkincil" in metin
    kutu = at.checkbox(key="consent")
    assert not kutu.value and "gönderileceğini anlıyorum" in kutu.label and "gizli bilgi" in kutu.label


def test_ilk_ekranda_emoji_yok_ve_on_bilgi_butun_analiz_alanlarini_sayar(ortam):
    from researchpilot.schemas import ANALYSIS_FIELDS
    at = _calistir()
    baslik = " ".join([*(t.label for t in at.tabs), *(x.value for x in (*at.title, *at.header, *at.subheader))])
    assert not re.search("[\U0001F000-\U0001FAFF\u2600-\u27BF]", baslik)
    assert all(any(f"- {ad}" in m.value for m in at.markdown) for ad in ANALYSIS_FIELDS.values())
    assert at.session_state["requests"] == 0 and not at.exception


# ---------------------------------------------------------------- canlı test bulguları (24 Ara 2026, Grup 1)

def _cubuklar(at) -> list[tuple[int, str]]:
    return [(p.proto.value, p.proto.text) for p in at.main.get("progress") if not p.proto.text.startswith("Yüklediğiniz")]


@pytest.mark.parametrize("durum, beklenen", [("tam", (100, "Tamamlandı")), ("eksik", (66, "Adım 3 / 3")),
                                             ("hata", (66, "Adım 3 / 3"))])
def test_analiz_cubugu_yalniz_tam_basarida_dolar(ortam, durum, beklenen):
    from researchpilot.analysis import AnalysisError

    def sahte(corpus, llm, d, *, previous=None, on_progress=None):
        for i in (1, 2, 3):
            on_progress(i, 3, "Aşama")
        if durum == "hata":
            raise AnalysisError("Hizmete ulaşılamadı.")
        return _sahte_analiz(d, eksik=durum == "eksik")
    ortam.setattr("researchpilot.analysis.analyze_paper", sahte)
    at = _calistir()
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert _cubuklar(at) == [beklenen] and not at.exception


@pytest.mark.parametrize("durum", ["tam", "eksik", "hata"])
def test_karsilastirma_cubugu_yalniz_tam_basarida_dolar(ortam, durum):
    from researchpilot.compare import CompareError

    def sahte(corpus, llm, ids, analyses, *, on_progress=None):
        on_progress(1, 1, "Uyarılar hazırlanıyor")
        if durum == "hata":
            raise CompareError("Hizmete ulaşılamadı.")
        return _zengin(ids).model_copy(update={"failed_calls": int(durum == "eksik")}), {}
    ortam.setattr("researchpilot.compare.compare_papers", sahte)
    at = _calistir()
    _sec(at, E, A)
    at.button(key="cmp_submit").click().run()
    assert _cubuklar(at) == [(100, "Tamamlandı") if durum == "tam" else (0, "Adım 1 / 1")]
    etiketler = [s.label for s in at.get("status")]
    assert ("Karşılaştırma tamamlandı" in etiketler) == (durum == "tam") and not at.exception


@pytest.mark.parametrize("ham, beklenen", [
    (r"Cohen $\kappa$ = 0.855", "Cohen κ = 0.855"), (r"$\kappa = 0.855$ bulundu", "κ = 0.855 bulundu"),
    (r"\(\alpha \leq 0.05\)", "α ≤ 0.05"), (r"3 $\times$ 5 $\pm$ 2", "3 × 5 ± 2")])
def test_bilinen_latex_simgeleri_unicode_gorunur_sakli_cevap_degismez(ortam, indirilen, ham, beklenen):
    ortam.setattr(researchpilot.qa, "answer_question", _cevap(ham + " [K1].", alinti=r"PDF'teki $\kappa$ yazımı"))
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert any(beklenen in m.value for m in at.markdown)
    assert beklenen in next(c.value for c in at.code if c.value.startswith("Soru:"))
    assert beklenen in indirilen["researchpilot-soru-cevap.md"][0]
    assert at.session_state["last_answer"].answer == ham + " [K1]."                        # model çıktısı olduğu gibi saklanır
    assert any(r"PDF'teki \$\\kappa\$ yazımı" in m.value for m in at.markdown)             # birebir alıntıya dokunulmaz


@pytest.mark.parametrize("ham", [
    r"$\href{https://saldirgan.example}{x}$", r"$\kappa ![x](https://saldirgan.example/a.png)$",
    r"$\kappa <img src=x>$", r"$\kappa \input{gizli}$", r"$\includegraphics{x}$", "Fiyat $5 ile $6 arasında",
    "\\(\\kappa [t](https://saldirgan.example)\\)"])
def test_simge_cevirisi_guvenlik_suzgecini_zayiflatmaz(ortam, indirilen, ham):
    from researchpilot.security import safe_markdown
    ortam.setattr(researchpilot.qa, "answer_question", _cevap(ham))
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert any(m.value == safe_markdown(ham) for m in at.markdown)                         # listede olmayan içerik aynen süzülür
    assert not _etkin_baglanti(indirilen["researchpilot-soru-cevap.md"][0]) and not at.exception


YOKLUK = "M2 çalışmasında deneysel sonuçlar metin içinde bulunmamaktadır."


def test_modelin_makalede_yok_ifadesi_gizlenmez_ama_dogrulanmadigi_yazilir(ortam, indirilen):
    uyarilar = [UYARILAR[0], {"aspect": "eksik bilgi", "text": YOKLUK, "papers": ["M2"], "source": "model"}]
    at = _karsilastir(ortam, 2, uyarilar=uyarilar)
    ekran = next(w.value for w in at.warning if YOKLUK in w.value)
    for metin in (ekran, _kopya(at), indirilen["researchpilot-karsilastirma.md"][0]):
        assert f"Yapay zekâ şunu yazdı: “{YOKLUK}” Bu ifade doğrulanmadı" in metin        # söz modele atfedilir
        assert "Yapay zekâ şunu yazdı: “Eksik bilgi uyarısı." not in metin                 # kural sonucu ayrı kalır
    assert "Eksik bilgi uyarısı. _(otomatik kural)_" in ekran and "_(yapay zekâ yorumu)_" in ekran
    assert any("Otomatik kural" in c.value and "Yapay zekâ yorumu" in c.value for c in at.caption)
    assert at.session_state["last_comparison"].warnings[1].text == YOKLUK                  # ham çıktı değişmez


@pytest.mark.parametrize("cevap, durum, uyari", [
    ("Veri setinin adı kaynakta belirtilmemiştir [K1].", "destekli", True),
    ("Makalede bütçe bilgisi yer almıyor [K1].", "kısmi", True),
    ("Makalede bütçe bilgisi bulunmamaktadır.", "yetersiz", False),            # durum notu bunu zaten söylüyor
    ("Çalışmada anlamlı fark bulunmamıştır [K1].", "destekli", False),
    ("Makalede gruplar arasında ilişki yoktur [K1].", "destekli", False),      # makalenin bulgusu
    ("Veri seti makalede açıklanmaktadır [K1].", "destekli", False)])
def test_soru_cevapta_yokluk_iddiasi_uyarisi(ortam, cevap, durum, uyari):
    ortam.setattr(researchpilot.qa, "answer_question", _cevap(cevap, durum=durum))
    at = _calistir()
    at.checkbox(key=f"qa_sel_{E}").check()
    at.text_area[0].input("Soru?")
    _sor(at)
    assert any("yer almadığını söylüyor" in w.value for w in at.warning) == uyari and not at.exception


def test_ayni_metrikte_de_deney_kosulu_uyarisi_cikar(ortam, indirilen):
    """Metrikler aynı ve başka uyarı yokken de sayıların üstünde koşul uyarısı durur."""
    at = _karsilastir(ortam, 2, uyarilar=[], sayilar=SAYILAR[1:2])
    uyari = [w.value for w in at.warning if "Doğrudan karşılaştırmayın" in w.value]
    assert len(uyari) == 1 and "deney koşullarından gelebilir" in uyari[0] and "denetlemez" in uyari[0]
    assert "deney koşullarından gelebilir" in _kopya(at)
    assert "deney koşullarından gelebilir" in indirilen["researchpilot-karsilastirma.md"][0]


def test_tek_konu_ipucu_bir_kez_gorunur(ortam):
    at = _calistir()
    assert sum("Her soruda tek konu" in c.value for c in at.caption) == 1


def test_rapor_on_bilgisi_kapali_acilir_bolumde_ve_sonucta_gizli(ortam):
    from researchpilot.schemas import ANALYSIS_FIELDS
    ortam.setattr("researchpilot.analysis.analyze_paper", lambda c, l, d, **k: _sahte_analiz(d))
    at = _calistir()
    kutu = next(e for e in at.expander if e.label == "Raporda neler olacak?")
    icerik = " ".join(m.value for m in kutu.markdown)
    assert not kutu.proto.expanded and all(f"- {ad}" in icerik for ad in ANALYSIS_FIELDS.values())
    assert sum(m.value.startswith("**") for m in kutu.markdown) == 4                       # dört kategori
    assert any("boş bırakılmaz" in c.value for c in kutu.caption) and any("Henüz analiz yok" in m.value for m in at.markdown)
    at.selectbox[0].set_value(E)
    next(b for b in at.button if b.label == "Analiz et").click().run()
    assert not any(e.label == "Raporda neler olacak?" for e in at.expander) and not at.exception
