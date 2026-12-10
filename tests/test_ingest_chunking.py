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


# --- Başlık çıkarma (manuel testte bulundu: lisans notu başlığa karışıyordu) -------------------------
from conftest import GOVDE, make_layout_pdf  # noqa: E402


def _govde_satirlari(y0=600, n=12):
    return [(GOVDE[:95], 10, 72, y0 - 13 * i, False) for i in range(n)]


def test_lisans_notu_basliga_karismaz_arxiv_damgasi_yok_sayilir():
    """'Attention Is All You Need' (arXiv) ilk sayfa düzeninin taklidi: üstte küçük yazılı izin/lisans notu,
    büyük başlık, yan kenarda dikey arXiv damgası, yazarlar ve gövde metni."""
    pdf = make_layout_pdf([
        ("Provided proper attribution is provided, Google hereby grants permission to", 9, 72, 760, False),
        ("reproduce the tables and figures in this paper solely for use in scholarly works.", 9, 72, 749, False),
        ("arXiv:1706.03762v7 [cs.CL] 2 Aug 2023", 20, 30, 300, True),
        ("Attention Is All You Need", 17, 200, 700, False),
        ("Ashish Vaswani Noam Shazeer Niki Parmar Jakob Uszkoreit", 10, 72, 670, False),
        *_govde_satirlari(),
    ], extra_pages=[GOVDE * 4])
    doc = load_pdf(pdf, "1706.03762v7.pdf", max_mb=5, max_pages=10)
    assert doc.title == "Attention Is All You Need"
    assert doc.title_source == "pdf-düzen"


def test_dergi_kunyesi_logo_ve_iki_dilli_baslik():
    """DergiPark düzeni: büyük dergi adı, logo yazısı, Türkçe + İngilizce başlık aynı blokta."""
    pdf = make_layout_pdf([
        ("Journal of Computer Science", 20, 72, 780, False),
        ("Anatolian Science", 14, 400, 780, False),
        ("Türkçe Ürün Yorumu için Derin Modeller", 12, 72, 720, False),
        ("ve Bir Öneri Modeli", 12, 72, 706, False),  # test PDF yazı tipi: ğ/ş/ı/Ç kodlanamıyor
        ("Transformer Models for Turkish Product Reviews", 12, 72, 692, False),
        ("and an Evaluation", 12, 72, 678, False),
        *_govde_satirlari(),
    ])
    doc = load_pdf(pdf, "makale.pdf", max_mb=5, max_pages=10)
    assert doc.title == "Türkçe Ürün Yorumu için Derin Modeller ve Bir Öneri Modeli"


def test_guvenilir_baslik_yoksa_bilgi_alani_sonra_dosya_adi():
    tek_boyut = [("Bu bir paragraf ve basligi olmayan bir belge.", 10, 72, 700, False), *_govde_satirlari()]
    # Yer tutucu metadata ("Title") kabul edilmez → dosya adı
    doc = load_pdf(make_layout_pdf(tek_boyut, title_meta="Title"), "rapor_2024.pdf", max_mb=5, max_pages=10)
    assert (doc.title, doc.title_source) == ("rapor 2024", "dosya-adı")
    # Anlamlı metadata varsa o kullanılır
    doc = load_pdf(make_layout_pdf(tek_boyut, title_meta="Deep Models for Review Analysis"), "x.pdf",
                   max_mb=5, max_pages=10)
    assert (doc.title, doc.title_source) == ("Deep Models for Review Analysis", "pdf-bilgi")
    # Künye başlığı verilirse otomatik tahmin yapılmaz
    doc = load_pdf(make_layout_pdf(tek_boyut), "x.pdf", max_mb=5, max_pages=10, title="Künye Başlığı")
    assert (doc.title, doc.title_source) == ("Künye Başlığı", "künye")


@pytest.mark.parametrize("metin, beklenen", [
    ("Attention Is All You Need", True),
    ("Journal of Computer Science", False),        # kısa dergi künyesi
    ("Anatolian Science", False),                  # 3 kelimeden kısa (logo)
    ("Provided proper attribution is provided, Google hereby grants permission", False),
    ("https://doi.org/10.53070/bbd.1350405", False),
    ("A Study of Conference Paper Reviewing with Large Language Models", True),  # uzun başlıkta 'conference' sorun değil
])
def test_baslik_olabilirlik_kurallari(metin, beklenen):
    from researchpilot.ingest import is_plausible_title
    assert is_plausible_title(metin) is beklenen
