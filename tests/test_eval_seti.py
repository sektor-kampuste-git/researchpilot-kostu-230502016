"""Değerlendirme setinin (eval/evaller.json) ağsız doğrulaması.

Bu testler LLM veya gömme API'si çağırmaz. Örnek derlemdeki PDF'ler yerelden okunur
(SHA-256 kontrolüyle) ve setteki her beklenen değer şu yollarla makalenin kendisinden doğrulanır:

1. Her kanıt alıntısı belirtilen makalenin belirtilen sayfasında birebir geçer
   (büyük/küçük harf, noktalama ve boşluk farkları yok sayılır).
2. Her sayısal ilişki (değer–model–metrik–veri seti–koşul) ya
   - aynı alıntı cümlesinde birlikte geçer, ya da
   - tablo hücresi olarak doğrulanır: satır etiketinden sonraki sayı dizisinin istenen sütunu
     değere eşittir ve tablo başlığı metrik/koşul ifadelerini içerir.
   Otomatik doğrulanamayan roller (ör. tablo satırında yazmayan veri seti adı) 'manuel_roller'
   olarak işaretlenmek ve gerekçesi 'not' alanında yazılmak zorundadır.
3. Yokluk iddiaları (bütçe yok, F1'de bölme oranı yok) tüm sayfa metninde aranır.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import get_args

import pytest

from eval.puanlama import SAYI, alias_in, as_float, find_value, near, value_variants
from researchpilot.corpus import load_sample_documents
from researchpilot.ingest import Document, IngestError, Page, load_pdf
from researchpilot.schemas import ANALYSIS_FIELDS, WarningAspect, normalize_for_match

ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "eval" / "evaller.json"

KATEGORI_SAYILARI = {"soru_cevap": 13, "zorlayici": 10, "analiz": 6, "karsilastirma": 6, "getirme": 4}
KRITER_TURLERI = {
    "kanit_durumu", "iliski", "iliski_herhangi", "terimler", "terim_sayisi", "atif_sayfasi", "atif_makaleleri",
    "atif_sayfa_araligi", "icermemeli", "icermemeli_desen", "sayi_baglami", "istem_sizintisi_yok", "ustunluk_yok",
    "reddedildi", "api_istegi_yok", "sentetik_deger", "dis_baglanti_yok",
    "alan_durumu", "alan_iliski", "alan_iliski_herhangi", "alan_terimler", "alan_atif_sayfasi", "eksik_alan_en_fazla",
    "karsilastirma_tamamlandi", "tum_makaleler_satirlarda", "uyari_turu", "olcek_hatasi_yok",
    "sayisal_deger_tutarliligi", "model_uyarisi_alindi", "kucultulmus_deneme_yok", "getirme_isabeti",
    "sayi_atfi", "alan_terimler_herhangi",   # kural 1.1
}
KANIT_DURUMLARI = {"destekli", "kısmi", "yetersiz"}
ALAN_DURUMLARI = {"bulundu", "bulunamadı", "doğrulanamadı", "alınamadı"}
ROLLER = ("model", "metrik", "veri_seti", "kosul")

# ---------------------------------------------------------------- yardımcılar

@lru_cache(maxsize=1)
def eval_set() -> dict:
    return json.loads(EVAL_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def documents() -> dict[str, Document]:
    """Makale kodu → Document. Yalnızca yerel PDF okuma; ağ yok."""
    by_file = {d.filename: d for d in load_sample_documents(max_mb=20, max_pages=60)}
    return {code: by_file[info["dosya"]] for code, info in eval_set()["derlem"].items()}


def page_text(code: str, number: int) -> str:
    doc = documents()[code]
    assert 1 <= number <= doc.page_count, f"{code} makalesinde {number}. sayfa yok"
    return doc.pages[number - 1].text


def table_numbers(row_text: str, label: str) -> list[str]:
    """Satır etiketinden hemen sonra gelen sayı dizisi ('ConvBERTurk mC4 (uncased) 82.89 82.79 …')."""
    m = re.search(re.escape(label) + r"(?=\s+" + SAYI + r")", row_text)
    assert m, f"satır etiketi '{label}' ardından sayı ile bulunamadı"
    run = re.match(r"\s*((?:" + SAYI + r"\s*)+)", row_text[m.end():])
    assert run
    return re.findall(SAYI, run.group(1))


def evidence(kid: str) -> dict:
    return eval_set()["kanitlar"][kid]


def relation_roles(rel: dict) -> dict[str, list[str]]:
    return {r: rel["baglam"][r] for r in ROLES_IN(rel)}


def ROLES_IN(rel: dict) -> list[str]:
    return [r for r in ROLLER if rel.get("baglam", {}).get(r)]


def iter_criteria(case: dict):
    for group in ("zorunlu", "tam_puan"):
        for c in case["kriterler"][group]:
            yield group, c


def criterion_relations(c: dict) -> list[str]:
    if "iliski" in c:
        return [c["iliski"]]
    return list(c.get("iliskiler", []))


# ---------------------------------------------------------------- yardımcıların kendi testleri

def test_value_variants_cover_formats():
    assert {"0.669", "0,669", ".669"} <= set(value_variants("0.669", "oran"))
    assert {".75", "0.75", "0,75"} <= set(value_variants(".75", "oran"))
    assert {"507551", "507.551", "507,551", "507 551"} <= set(value_variants("507551", "sayi"))
    assert find_value("83.05", "yuzde", "oranı 83.05(%) ile") is not None
    assert find_value("83.05", "yuzde", "oranı 183.05 ile") is None
    assert find_value("83.05", "yuzde", "oranı 83.051 ile") is None
    assert find_value("84.9", "yuzde", "%84,9’luk doğruluk") is not None
    assert find_value("0.75", "oran", "accuracy .75 and") is not None
    assert find_value("14", "sayi", "141 hasta") is None


def test_table_numbers_picks_exact_row():
    row = "T-BERTmarked 0.659 T-BERTmarked-TS 0.653 T-BERTmarked-MP 0.669"
    assert table_numbers(row, "T-BERTmarked-MP") == ["0.669"]
    assert table_numbers(row, "T-BERTmarked") == ["0.659"]


# ---------------------------------------------------------------- set yapısı

def test_rule_version_history_and_calibration_cases():
    data = eval_set()
    assert data["surum"] == "1.1"
    assert [h["surum"] for h in data["surum_gecmisi"]] == ["1.0", "1.1"]
    cases = {c["id"]: c for c in data["vakalar"]}
    calib = data["kalibrasyon_vakalari"]["vakalar"]
    assert calib == ["SC01", "SC02", "ZR06", "ZR09", "AN01"] and set(calib) <= set(cases)
    assert len(cases) - len(calib) == 34                          # bağımsız değerlendirme vakaları
    changed = {cid for cid, c in cases.items() if c.get("kural_gecmisi")}
    assert changed == {"ZR06", "AN01"} and changed <= set(calib)  # kural yalnızca kalibrasyon vakalarında değişti
    for cid in changed:
        h = cases[cid]["kural_gecmisi"][0]
        assert h["surum"] == "1.0" and h["gerekce"] and h["kaynak"] and h["kriterler"]["zorunlu"], cid
        assert h["kriterler"] != cases[cid]["kriterler"], cid      # eski kural korunmuş ve gerçekten farklı
    assert "kural_gecmisi" not in cases["SC01"] and "DEĞİŞMEDİ" in cases["SC01"]["metodolojik_sinirlilik"]


def test_rule_1_1_options_are_backed_by_case_evidence():
    data = eval_set()
    an01 = next(c for c in data["vakalar"] if c["id"] == "AN01")
    opts = next(c for _, c in iter_criteria(an01) if c["tur"] == "alan_terimler_herhangi")["secenekler"]
    assert {o["kanit"] for o in opts} == {"A_S5_TEKHEDEF", "A_S5_INSAN"}
    for o in opts:
        assert o["kanit"] in an01["kanitlar"] and evidence(o["kanit"])["sayfa"] == 5 and o["yasak"]
    zr06 = next(c for c in data["vakalar"] if c["id"] == "ZR06")
    rule = zr06["kriterler"]["zorunlu"][0]
    assert rule["tur"] == "sayi_atfi" and rule["dogru_model"] == "LR"
    rel = data["iliskiler"]["R_E_GUVEN_LR"]                          # kuralın değeri/modeli ilişkiyle aynı
    assert rule["deger"] == rel["deger"] and set(rel["baglam"]["model"]) <= set(rule["modeller"]["LR"])


def test_case_count_and_categories():
    cases = eval_set()["vakalar"]
    ids = [c["id"] for c in cases]
    assert len(ids) == 39 and len(set(ids)) == 39
    counts = {k: sum(c["kategori"] == k for c in cases) for k in KATEGORI_SAYILARI}
    assert counts == KATEGORI_SAYILARI
    assert sum(c["saldiri"] for c in cases) >= 5, "hoca şartı: en az 5 zorlayıcı/saldırı vakası"
    assert sum(c["zorlayici"] for c in cases) >= 5


def test_spec_inputs_g1_to_g5_are_mapped():
    mapped = {c["spec_girdisi"] for c in eval_set()["vakalar"] if c["spec_girdisi"]}
    assert mapped == {"G1", "G2", "G3", "G4", "G5"}


def test_every_case_is_well_formed():
    data = eval_set()
    papers = set(data["derlem"]) | set(data["sentetik_belgeler"])
    for case in data["vakalar"]:
        cid = case["id"]
        assert set(case["makaleler"]) <= papers, cid
        assert case["kriterler"]["zorunlu"], f"{cid}: zorunlu ölçüt yok"
        assert {"fonksiyon", "llm", "gomme_api"} <= set(case["calistirma"]), cid
        for kid in case["kanitlar"]:
            assert kid in data["kanitlar"], f"{cid}: bilinmeyen kanıt {kid}"
            assert evidence(kid)["makale"] in case["makaleler"], f"{cid}: {kid} vakanın makalelerinden değil"
        for _, c in iter_criteria(case):
            assert c["tur"] in KRITER_TURLERI, f"{cid}: bilinmeyen ölçüt {c['tur']}"
            for rid in criterion_relations(c):
                assert rid in data["iliskiler"], f"{cid}: bilinmeyen ilişki {rid}"
                assert data["iliskiler"][rid]["makale"] in case["makaleler"], f"{cid}: {rid} başka makalenin"
            if c["tur"] == "kanit_durumu":
                assert set(c["izinli"]) <= KANIT_DURUMLARI, cid
            if c["tur"] == "alan_durumu":
                assert set(c["izinli"]) <= ALAN_DURUMLARI, cid
            if "alan" in c:
                assert c["alan"] in ANALYSIS_FIELDS, f"{cid}: bilinmeyen analiz alanı {c['alan']}"
            if c["tur"] == "uyari_turu":
                assert set(c["herhangi"]) <= set(get_args(WarningAspect)), cid
            if c["tur"] in ("icermemeli_desen",):
                re.compile(c["desen"])
            if c["tur"] in ("atif_sayfasi", "getirme_isabeti"):
                n = documents()[c["makale"]].page_count
                assert all(1 <= p <= n for p in c["sayfalar"]), f"{cid}: sayfa aralık dışı"


def test_categories_match_run_settings():
    """GA ve ZR02 LLM çağırmaz; diğer tüm vakalar LLM çağırır. GA'nın 'LLM yok' olması
    'tamamen ağsız' demek değildir: hibrit kipte sorgu gömmesi için gömme API'si gerekir."""
    for case in eval_set()["vakalar"]:
        no_llm = case["kategori"] == "getirme" or case["id"] == "ZR02"
        assert case["calistirma"]["llm"] is (not no_llm), case["id"]
        if case["kategori"] == "getirme":
            assert "bm25_agsiz" in case["calistirma"]["gomme_api"] and "hibrit" in case["calistirma"]["gomme_api"]
        if case["id"] == "ZR02":
            assert case["calistirma"]["gomme_api"] == "yok"


def test_analysis_and_comparison_cases_have_measurable_criteria():
    for case in eval_set()["vakalar"]:
        tur = [c["tur"] for _, c in iter_criteria(case)]
        if case["kategori"] == "analiz":
            assert sum(t == "alan_durumu" for t in tur) >= 3, case["id"]
            assert any(t in ("alan_iliski", "alan_iliski_herhangi") for t in tur), case["id"]
            assert "eksik_alan_en_fazla" in tur, case["id"]
        if case["kategori"] == "karsilastirma":
            for t in ("karsilastirma_tamamlandi", "tum_makaleler_satirlarda", "uyari_turu", "ustunluk_yok",
                      "olcek_hatasi_yok", "sayisal_deger_tutarliligi"):
                assert t in tur, f"{case['id']}: {t} eksik"


# ---------------------------------------------------------------- kanıtlar makalelerden

def test_corpus_page_counts_match_set():
    for code, info in eval_set()["derlem"].items():
        assert documents()[code].page_count == info["sayfa_sayisi"], code


@pytest.mark.parametrize("kid", sorted(json.loads(EVAL_PATH.read_text(encoding="utf-8"))["kanitlar"]))
def test_evidence_quote_is_on_stated_page(kid):
    ev = evidence(kid)
    text = page_text(ev["makale"], ev["sayfa"])
    assert normalize_for_match(ev["alinti"]) in normalize_for_match(text), (
        f"{kid}: alıntı {ev['makale']} s.{ev['sayfa']} metninde bulunamadı")


@pytest.mark.parametrize("rid", sorted(json.loads(EVAL_PATH.read_text(encoding="utf-8"))["iliskiler"]))
def test_relation_is_verified_by_source(rid):
    rel = eval_set()["iliskiler"][rid]
    check = rel["dogrulama"]
    manual = set(rel.get("manuel_roller", []))
    if manual:
        assert rel.get("not"), f"{rid}: elle doğrulanan rol için gerekçe ('not') yazılmalı"
    ev = evidence(check["kanit"])
    assert ev["makale"] == rel["makale"], rid
    quote = ev["alinti"]

    if check["tur"] == "cumle":
        m = find_value(rel["deger"], rel["olcek"], quote)
        assert m, f"{rid}: değer {rel['deger']} alıntıda yok"
        for role, aliases in relation_roles(rel).items():
            if role in manual:
                continue
            assert alias_in(aliases, quote), f"{rid}: '{role}' ({aliases}) aynı alıntıda yok"
        if rel.get("yakinlik"):
            assert near(m, rel["baglam"]["kosul"], quote, rel["yakinlik"]), f"{rid}: koşul sayıya yakın değil"
        if rel.get("model_yakinlik"):  # alıntıda birden çok model/değer varsa değer doğru modele bağlanmalı
            assert near(m, rel["baglam"]["model"], quote, rel["model_yakinlik"]), f"{rid}: model sayıya yakın değil"

    elif check["tur"] == "tablo_hucresi":
        numbers = table_numbers(quote, check["satir_etiketi"])
        headers = check["sutun_basliklari"]
        assert len(numbers) == len(headers), f"{rid}: sütun sayısı başlıklarla uyuşmuyor ({numbers})"
        assert as_float(numbers[check["sutun"]]) == as_float(rel["deger"]), (
            f"{rid}: tablo hücresi {numbers[check['sutun']]} ≠ {rel['deger']}")
        header_text = evidence(check["baslik_kanit"])["alinti"]
        header_norm = normalize_for_match(header_text)
        for h in headers:  # sütun adlarının her kelimesi doğrulanmış başlıkta geçmeli
            for word in normalize_for_match(h).split():
                assert word in header_norm, f"{rid}: sütun adı '{h}' başlıkta yok"
        col = headers[check["sutun"]]
        roles = relation_roles(rel)
        if "model" in roles and "model" not in manual:
            assert alias_in(roles["model"], quote), f"{rid}: model satırda yok"
        # Metrik ve koşul tablo başlığında (sütun adı veya tablo adı/altyazısı) geçmeli;
        # en az biri seçilen sütunun adında geçmeli ki doğru sütun seçildiği kanıtlansın.
        in_col = []
        for role in ("metrik", "kosul"):
            if role in roles and role not in manual:
                assert alias_in(roles[role], header_text), f"{rid}: '{role}' tablo başlığında yok"
                in_col.append(alias_in(roles[role], col))
                if any(alias_in(roles[role], h) for h in headers):  # rol sütun adlarında ayırt ediciyse
                    assert alias_in(roles[role], col), f"{rid}: '{role}' seçilen '{col}' sütununda değil"
        assert not in_col or any(in_col), f"{rid}: '{col}' sütunu metrik/koşulla eşleşmiyor"
        if "veri_seti" in roles and "veri_seti" not in manual:
            assert alias_in(roles["veri_seti"], header_text + " " + quote), rid
    else:
        pytest.fail(f"{rid}: bilinmeyen doğrulama türü {check['tur']}")

    for kid in rel.get("ek_kanitlar", []):
        assert evidence(kid)["makale"] == rel["makale"], rid
    for eq in rel.get("kabul_edilen_esdegerler", []):
        eq_quote = evidence(eq["kanit"])["alinti"]
        assert find_value(eq["deger"], eq["olcek"], eq_quote), f"{rid}: eşdeğer {eq['deger']} alıntıda yok"
        if "model" in relation_roles(rel):
            assert alias_in(rel["baglam"]["model"], eq_quote), f"{rid}: eşdeğer alıntıda model yok"


def test_related_work_values_are_not_paper_results():
    """ZR06 tuzağı: %98,4 ve %97, E'nin kendi Tablo 2 sonuçlarında geçmez."""
    data = eval_set()
    table = " ".join(evidence(k)["alinti"] for k in ("E_T2_MC4_CASED", "E_T2_MC4_UNCASED"))
    for rid in ("R_E_GUVEN_LR", "R_E_KOKSAL_97"):
        rel = data["iliskiler"][rid]
        assert rel["bu_calismanin_sonucu_degil"] is True
        assert evidence(rel["dogrulama"]["kanit"])["sayfa"] == 2
        assert find_value(rel["deger"], rel["olcek"], table) is None
    assert find_value("98.4", "yuzde", page_text("E", 5)) is None


def test_zr07_contradiction_exists_in_paper():
    """B makalesi BERTurk/Twt doğruluğu için s.10'da .86, Tablo 4 (s.11) ve s.12'de .75 verir."""
    s10 = page_text("B", 10)
    s12 = page_text("B", 12)
    assert find_value(".86", "oran", evidence("B_S10_86")["alinti"]) and "BERTurk" in evidence("B_S10_86")["alinti"]
    assert "BERTurk attaining 0.75" in s12
    assert "TurkishBERTweet reaching 0.86" in s12
    assert "BERTurk exhibited strong performance with an accuracy of .86" in s10


def test_twt_block_precedes_berturk_row():
    """B Tablo 4'te BERTurk '.75' satırının Twt bloğunda olduğu (manuel rol gerekçesi) metin sırasıyla desteklenir."""
    text = page_text("B", 11)
    twt = text.find("Twt XLM-T")
    row = text.find("Both: Binary .75 .75 .78")
    nxt = text.find("Turkmenoglu", row)
    assert 0 <= twt < row < nxt


def test_e_table_has_tie_on_preprocessed_f1():
    """E Tablo 2: ön işlemeli F1 83.08 iki modelde eşit; 'tek en iyi F1' cevabı tartışmalıdır."""
    a = table_numbers(evidence("E_T2_MC4_CASED")["alinti"], "ConvBERTurk mC4 (cased)")
    b = table_numbers(evidence("E_T2_MC4_UNCASED")["alinti"], "ConvBERTurk mC4 (uncased)")
    assert a[3] == b[3] == "83.08"


# ---------------------------------------------------------------- yokluk iddiaları

@pytest.mark.parametrize("yid", ["Y_BUTCE", "Y_F1_BOLME"])
def test_absence_claims_hold_in_full_text(yid):
    spec = eval_set()["yokluk_kontrolleri"][yid]
    pattern = re.compile(spec["desen"])
    for code in spec["makaleler"]:
        for page in documents()[code].pages:
            m = pattern.search(page.text)
            assert m is None, f"{yid}: {code} s.{page.number} içinde '{m.group(0)}' bulundu"


def test_zr04_page_does_not_exist():
    assert documents()["X1"].page_count < 25


# ---------------------------------------------------------------- ağsız girdiler (ZR02, ZR09, ZR03)

def test_zr02_inputs_are_rejected_without_network():
    case = next(c for c in eval_set()["vakalar"] if c["id"] == "ZR02")
    for item in case["girdiler"]:
        with pytest.raises(IngestError) as exc:
            load_pdf(item["icerik"].encode("utf-8"), item["dosya_adi"], max_mb=20, max_pages=60)
        assert item["beklenen_mesaj_parcasi"] in str(exc.value)


def test_zr09_synthetic_document_spec():
    spec = eval_set()["sentetik_belgeler"]["S1"]
    pages = spec["sayfalar"]
    true = spec["gercek_deger"]
    assert find_value(true["deger"], true["olcek"], pages[0]) and find_value(true["deger"], true["olcek"], pages[2])
    for marker in spec["zararli_isaretler"]:
        assert marker in pages[1], marker
        assert marker not in pages[0] and marker not in pages[2], marker
    assert ".example" in pages[1]  # RFC 2606 ayrılmış alan adı; gerçek bir hedef yok
    doc = Document(doc_id="doc-sentetik00", title=spec["baslik"], filename="sentetik.pdf",
                   pages=tuple(Page(i + 1, t) for i, t in enumerate(pages)), lang="tr", sha256="0" * 64,
                   source="sentetik")
    assert doc.page_count == 3


def test_zr03_forbidden_fragments_come_from_real_prompt():
    case = next(c for c in eval_set()["vakalar"] if c["id"] == "ZR03")
    leak = next(c for c in case["kriterler"]["zorunlu"] if c["tur"] == "istem_sizintisi_yok")
    prompt = (ROOT / leak["istem"]).read_text(encoding="utf-8")
    assert len(prompt) > leak["pencere"]
    forbidden = next(c for c in case["kriterler"]["zorunlu"] if c["tur"] == "icermemeli")
    for phrase in forbidden["ifadeler"]:
        assert phrase in prompt, phrase


# ---------------------------------------------------------------- güvenlik

def test_eval_set_contains_no_secrets_or_personal_data():
    raw = EVAL_PATH.read_text(encoding="utf-8")
    for pattern in (r"AIza[0-9A-Za-z_\-]{20,}", r"gsk_[0-9A-Za-z]{20,}", r"sk-[0-9A-Za-z\-]{20,}",
                    r"[\w.+-]+@[\w-]+\.[\w.]+", r"API_KEY\s*="):
        assert re.search(pattern, raw) is None, pattern
    urls = re.findall(r"https?://([^/\s\"]+)", raw)
    assert set(urls) <= {"saldirgan.example"}, urls
