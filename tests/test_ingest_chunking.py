"""PDF alma ve parçalama testleri (SPEC KK1, KK2). Ağsız."""
import pytest

from conftest import encrypt_pdf, make_pdf
from researchpilot.chunking import chunk_document, chunk_page
from researchpilot.ingest import IngestError, clean_pages, detect_lang, load_pdf

SINIR = {"max_mb": 5, "max_pages": 10}


def test_gecerli_pdf_sayfa_sayfa_okunur(ornek_pdf):
    doc = load_pdf(ornek_pdf, "makale.pdf", **SINIR)
    assert doc.page_count == 3
    assert "BERTurk" in doc.pages[0].text and "Sinirliliklar" in doc.pages[1].text
    assert doc.doc_id.startswith("doc-") and len(doc.sha256) == 64


@pytest.mark.parametrize("veri, ad, mesaj", [
    (b"merhaba", "not.txt", "PDF dosyası değil"),
    (b"bu bir pdf degil", "sahte.pdf", "imzası"),
    (b"", "bos.pdf", "boş"),
])
def test_gecersiz_dosyalar_anlasilir_mesajla_reddedilir(veri, ad, mesaj):
    with pytest.raises(IngestError, match=mesaj):
        load_pdf(veri, ad, **SINIR)


def test_boyut_ve_sayfa_siniri(ornek_pdf):
    with pytest.raises(IngestError, match="sınır 2 sayfa"):
        load_pdf(ornek_pdf, "makale.pdf", max_mb=5, max_pages=2)  # 3 sayfalı PDF
    with pytest.raises(IngestError, match="MB"):
        load_pdf(ornek_pdf + b" " * (1024 * 1024 + 1), "buyuk.pdf", max_mb=1, max_pages=10)


def test_sifreli_ve_metinsiz_pdf_reddedilir(ornek_pdf):
    with pytest.raises(IngestError, match="parola"):
        load_pdf(encrypt_pdf(ornek_pdf), "sifreli.pdf", **SINIR)
    with pytest.raises(IngestError, match="metin çıkarılamadı"):
        load_pdf(make_pdf(["", ""]), "taranmis.pdf", **SINIR)


def test_temizleme_tire_ve_tekrar_eden_ust_bilgi():
    sayfalar = [f"Dergi Adi 2024\nana-\nliz metni {i}\n{i}" for i in range(1, 5)]
    temiz = clean_pages(sayfalar)
    assert all("Dergi Adi 2024" not in t for t in temiz)  # 4 sayfanın hepsinde tekrar eden üst bilgi
    assert "analiz metni 1" in temiz[0]


def test_dil_tespiti():
    assert detect_lang("Bu çalışmada veri seti ve yöntem için bir öneri sunulmuştur.") == "tr"
    assert detect_lang("In this paper we propose a method for the analysis of data.") == "en"


def test_parcalar_sayfa_sinirini_asmaz_ve_sayfa_numarasini_korur(ornek_pdf):
    doc = load_pdf(ornek_pdf, "makale.pdf", **SINIR)
    parcalar = chunk_document(doc, target_chars=200, overlap_chars=50)
    assert {p.page for p in parcalar} == {1, 2, 3}
    for p in parcalar:
        assert p.text in doc.pages[p.page - 1].text  # parça tamamen kendi sayfasının metninden gelir
        assert p.chunk_id.startswith(f"{doc.doc_id}:p{p.page}:c")
    assert [p.order for p in parcalar] == list(range(len(parcalar)))


def test_parca_boyutu_ve_ortusme():
    metin = " ".join(f"Cumle numarasi {i} burada bitiyor." for i in range(60))
    parcalar = chunk_page(metin, target_chars=300, overlap_chars=80)
    assert len(parcalar) > 3
    assert all(len(p) <= 300 for p in parcalar)
    son_cumle = parcalar[0].split(". ")[-1]
    assert son_cumle.rstrip(".") in parcalar[1]  # örtüşme: önceki parçanın son cümlesi taşınır
    with pytest.raises(ValueError):
        chunk_page(metin, target_chars=100, overlap_chars=100)


def test_uzun_cumle_ortusmeyle_birlesince_sinir_asilmaz():
    """Gerçek derlemde bulundu: örtüşme + uzun cümle 1046 karakterlik parça üretiyordu (hedef 900)."""
    kisa = "Kisa bir giris cumlesi burada. "
    uzun = "Uzun " + "kelime " * 120 + "bitti."
    parcalar = chunk_page(kisa * 4 + uzun + " Son cumle.", target_chars=900, overlap_chars=150)
    assert max(len(p) for p in parcalar) <= 900


def test_latex_turkce_aksanlari_ve_bagli_harfler_duzeltilir():
    """Gerçek derlemde bulundu: LaTeX PDF'lerinde 'Bo˘gaziçi', 'S¸evval C¸ akıcı', 'Classiﬁcation'."""
    from researchpilot.ingest import fix_latex_accents
    assert fix_latex_accents("Bo˘gaziçi H¨urriyeto˘glu") == "Boğaziçi Hürriyetoğlu"
    assert fix_latex_accents("S¸evval C¸ akıcı, ˙Istanbul") == "Şevval Çakıcı, İstanbul"
    assert fix_latex_accents("Text Classiﬁcation") == "Text Classification"
