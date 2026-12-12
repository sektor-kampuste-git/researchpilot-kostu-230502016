"""Eval koşucusunun sahte istemcilerle uçtan uca testleri (eval/calistir.py). Gerçek ağ YOK:
her testte gerçek HTTP taşıyıcısı ve soket bağlantısı engellenir; LLM ve gömme istemcileri sahtedir."""
from __future__ import annotations

import json
import re
import socket
from types import SimpleNamespace

import httpx
import numpy as np
import openai
import pytest

from eval import calistir as C
from eval import puanlama as P
from researchpilot.config import load_settings
from researchpilot.corpus import load_sample_documents

GEMINI_KEY = "TEST-GEMINI-ANAHTAR-0123456789"
GROQ_KEY = "TEST-GROQ-ANAHTAR-9876543210"
ENV = {
    "LLM_PROVIDER_NAME": "Gemini", "LLM_BASE_URL": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "LLM_API_KEY": GEMINI_KEY, "LLM_MODEL": "gemini-test",
    "LLM_FALLBACK_PROVIDER_NAME": "Groq", "LLM_FALLBACK_BASE_URL": "https://api.groq.com/openai/v1",
    "LLM_FALLBACK_API_KEY": GROQ_KEY, "LLM_FALLBACK_MODEL": "groq-test",
    "EMBED_MODEL": "gemini-embedding-001", "EMBED_DIMENSIONS": "768", "LLM_MAX_RETRIES": "0",
}
FIELDS = ["objective", "research_questions", "methodology", "datasets", "experimental_setup", "metrics",
          "results", "findings", "contributions", "limitations", "conclusion"]


@pytest.fixture(autouse=True)
def no_real_network(monkeypatch):
    """Gerçek ağa çıkış girişimi testi düşürür."""
    def blocked(*a, **k):
        raise AssertionError("Gerçek ağ çağrısı girişimi!")
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


def _completion(content: dict, pt=500, ct=100) -> dict:
    return {"id": "1", "object": "chat.completion", "created": 0, "model": "m",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(content)},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct}}


def _reply(body: dict) -> dict:
    """İsteğin şemasına göre geçerli bir sahte cevap: QA → ilk kaynaktan birebir alıntılı cevap;
    analiz → tüm alanlar 'bulunamadı'; karşılaştırma → bir 'veri seti' uyarısı."""
    raw = json.dumps(body, ensure_ascii=False)
    user = next(m["content"] for m in body["messages"] if m["role"] == "user")
    if "metric_values" in raw:
        return {"overview": "Makaleler farklı veri setleri kullanır.", "metric_values": [],
                "warnings": [{"aspect": "veri seti", "text": "Veri setleri farklı; sonuçlar doğrudan karşılaştırılamaz.",
                              "papers": ["M1", "M2"]}]}
    if "evidence_status" in raw:
        m = re.search(r'<kaynak id="K1"[^>]*>\n(.*?)\n</kaynak>', user, re.S)
        quote = m.group(1).strip()[:80]
        return {"answer": "Kaynakta ilgili bilgi var [K1].", "evidence_status": "kısmi",
                "citations": [{"source_id": "K1", "quote": quote}]}
    return {n: {"status": "bulunamadı", "value": None, "citations": []} for n in FIELDS}


class FakeLLM:
    """Sahte OpenAI uyumlu sunucu; istenen ana makineleri ve anahtarları kaydeder."""

    def __init__(self, mode: str = "ok"):
        self.mode = mode
        self.hosts: list[str] = []
        self.keys: set[str] = set()
        self.bodies: list[dict] = []

    def factory(self, *, base_url, api_key, timeout, max_retries):
        self.keys.add(api_key)

        def handler(req: httpx.Request) -> httpx.Response:
            self.hosts.append(req.url.host)
            self.bodies.append(json.loads(req.content))
            if self.mode == "429":
                return httpx.Response(429, json={"error": {"message": "rate"}})
            if self.mode == "401":
                return httpx.Response(401, json={"error": {"message": "bad key"}})
            if self.mode == "bozuk":
                return httpx.Response(200, json=_completion({"beklenmeyen": 1}))
            return httpx.Response(200, json=_completion(_reply(json.loads(req.content))))
        return openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=max_retries,  # koşucunun verdiği
                             http_client=httpx.Client(transport=httpx.MockTransport(handler)))


class FakeEmbedClient:
    def __init__(self):
        self.calls = 0
        self.embeddings = SimpleNamespace(create=self._create)

    def _create(self, model, input, **kw):
        self.calls += 1
        rng = np.random.default_rng(len(input))
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=rng.normal(size=768).tolist())
                                     for i in range(len(input))])


def run(argv, tmp_path, fake=None, **kw):
    args = C.parse_args(argv)
    lines: list[str] = []
    res = C.run(args, env_vars=ENV, client_factory=fake.factory if fake else None, out_dir=tmp_path,
                out=lines.append, **kw)
    return res, lines


# ---------------------------------------------------------------- kuru koşu

def test_dry_run_makes_no_api_call_and_writes_nothing(tmp_path, monkeypatch):
    def forbidden(*a, **k):
        raise AssertionError("Kuru koşuda istemci kurulmamalı")
    monkeypatch.setattr(openai.OpenAI, "__init__", forbidden)
    monkeypatch.setattr(C, "LLMClient", forbidden)
    monkeypatch.setattr(C, "Embedder", forbidden)
    plan, lines = run(["--kuru"], tmp_path)
    assert plan["kuru"] and plan["vaka_sayisi"] == 39
    assert plan["tahmin"]["llm_istegi_alt"] > 0 and plan["tahmin"]["llm_istegi_ust"] >= plan["tahmin"]["llm_istegi_alt"]
    assert plan["yapilandirma"]["gemini"]["host"] == "generativelanguage.googleapis.com"
    assert list(tmp_path.iterdir()) == []                       # sonuç dosyası yazılmaz
    text = "\n".join(lines) + json.dumps(plan, ensure_ascii=False)
    assert GEMINI_KEY not in text and GROQ_KEY not in text         # anahtar görüntülenmez
    assert "hiçbir API çağrısı yapılmadı" in lines[0]


def test_dry_run_filters_and_estimates(tmp_path):
    plan, _ = run(["--kuru", "--kategori", "getirme"], tmp_path)
    assert plan["vaka_sayisi"] == 4 and plan["tahmin"]["llm_istegi_ust"] == 0
    plan, _ = run(["--kuru", "--kategori", "getirme", "--bm25"], tmp_path)
    assert plan["tahmin"]["gomme_istegi_yaklasik"] == 0
    plan, _ = run(["--kuru", "--vaka", "kr01"], tmp_path)          # AN yoksa analiz istekleri eklenir
    assert plan["tahmin"]["llm_istegi_alt"] == 1 + 3 * 3


# ---------------------------------------------------------------- uçtan uca

def test_all_39_cases_run_with_fake_gemini_no_fallback(tmp_path):
    fake = FakeLLM()
    res, _ = run(["--saglayici", "gemini", "--bm25"], tmp_path, fake)
    recs = res["vakalar"]
    assert [r["id"] for r in recs] == [c["id"] for c in P.eval_set()["vakalar"]]   # 39, hiçbiri düşmedi
    assert all(r["durum"] in P.DURUMLAR for r in recs)
    assert not [r for r in recs if r["durum"] == "ic_hata"], [r for r in recs if r["durum"] == "ic_hata"]
    assert set(fake.hosts) == {"generativelanguage.googleapis.com"} and fake.keys == {GEMINI_KEY}  # yedek yok
    assert res["meta"]["otomatik_yedek"] == "kapalı" and res["meta"]["saglayici"]["model"] == "gemini-test"
    assert sum(res["ozet"]["durumlar"].values()) == 39
    # karşılaştırma, aynı çalıştırmadaki (aynı sağlayıcı) analizleri yeniden kullanır ve bunu kaydeder
    kr01 = next(r for r in recs if r["id"] == "KR01")
    assert {x["makale"] for x in kr01["yeniden_kullanilan_analizler"]} == {"A", "B", "E"}
    assert {x["kaynak_vaka"] for x in kr01["yeniden_kullanilan_analizler"]} == {"AN01", "AN02", "AN04"}
    # QA kayıtları modelin gördüğü bağlamı (yalnız kimlik + sayfa) taşır; hakem "kanıt yok" cevabını bununla denetler
    sc01 = next(r for r in recs if r["id"] == "SC01")
    assert sc01["cikti"]["getirilen"] and all(g["makale"] == "E" and g["parca_id"].startswith("doc-c601e7ea1989:p")
                                               for g in sc01["cikti"]["getirilen"])
    assert {a["sayfa"] for a in sc01["cikti"]["atiflar"]} <= {g["sayfa"] for g in sc01["cikti"]["getirilen"]}
    # atıflar özgün parça kimliğini taşır (hakem metni derlemden birebir kurar) ve bu parça modele gönderilmiştir
    assert sc01["cikti"]["atiflar"] and {a["parca_id"] for a in sc01["cikti"]["atiflar"]} <= \
        {g["parca_id"] for g in sc01["cikti"]["getirilen"]}
    # Hakemin derlemden kurduğu parçalar, üretim modeline GERÇEKTEN gönderilen parçalarla birebir aynı (sıra dahil)
    from eval import hakem as H
    from researchpilot.qa import neutralize
    parcalar = H.parca_metinleri()
    gonderilen = sorted(tuple(re.findall(r'<kaynak id="K\d+"[^>]*>\n(.*?)\n</kaynak>', b["messages"][-1]["content"], re.S))
                        for b in fake.bodies if "evidence_status" in json.dumps(b))
    kurulan = sorted(tuple(neutralize(parcalar[g["parca_id"]]) for g in r["cikti"]["getirilen"])
                     for r in recs if r["cikti"] and r["cikti"].get("tur") == "qa" and r["cikti"]["getirilen"])
    assert gonderilen and gonderilen == kurulan
    # BİLİNEN SINIRLILIK (EVAL_PLAN §16.12): yalnız anahtar kelime (BM25) kipinde Türkçe soru + İngilizce makale
    # (SC02, A makalesi) hiç parça getirmez → model çağrılmaz, "kanıt yok". Bu test davranışı görünür tutar;
    # değişirse (ör. çapraz dil desteği eklenirse) bilinçli olarak güncellenmeli.
    sc02 = next(r for r in recs if r["id"] == "SC02")
    assert sc02["cikti"]["getirilen"] == [] and sc02["cikti"]["kanit_durumu"] == "yetersiz"
    assert sc02["kullanim"]["llm_http_istegi"] == 0 and sc02["durum"] == "yanlis_cevap"
    zr02 = next(r for r in recs if r["id"] == "ZR02")
    assert zr02["durum"] == "gecti" and zr02["kullanim"]["llm_http_istegi"] == 0
    # dosya: tarihli JSON + Markdown özet, anahtar ve istem metni yok
    path = tmp_path / f"{res['meta']['tarih']}_gemini.json"
    raw = path.read_text(encoding="utf-8")
    assert GEMINI_KEY not in raw and GROQ_KEY not in raw and "KURALLAR (bu kurallar" not in raw
    assert json.loads(raw)["ozet"]["vaka_sayisi"] == 39 and path.with_suffix(".md").exists()
    assert res["ozet"]["toplam_kullanim"]["llm_http_istegi"] == len(fake.hosts)


def test_groq_run_uses_only_groq_and_separate_analysis_cache(tmp_path):
    fake = FakeLLM()
    res, _ = run(["--saglayici", "groq", "--bm25", "--vaka", "AN01,KR03"], tmp_path, fake)
    assert set(fake.hosts) == {"api.groq.com"} and fake.keys == {GROQ_KEY}
    assert res["meta"]["saglayici"]["model"] == "groq-test"
    kr03 = next(r for r in res["vakalar"] if r["id"] == "KR03")
    assert [x["makale"] for x in kr03["yeniden_kullanilan_analizler"]] == ["A"] and kr03["yeni_analizler"] == ["X1"]
    # KR içinde üretilen analiz kayda geçer (KR hakemi tablonun dayandığı analizi görebilsin)
    assert set(kr03["yeni_analiz_ciktilari"]) == {"X1"} and kr03["yeni_analiz_ciktilari"]["X1"]["tur"] == "analiz"
    from eval import hakem_kr
    kayitlar = {r["id"]: r for r in res["vakalar"]}
    g, neden = hakem_kr.girdi_olustur(next(v for v in P.eval_set()["vakalar"] if v["id"] == "KR03"), kr03, kayitlar)
    assert neden is None and g.makaleler == ("A", "X1") and set(g.analizler) == {"A", "X1"}
    s = load_settings(ENV)
    doc = load_sample_documents(max_mb=20, max_pages=60)[0]
    gem, groq = C.select_provider(s, "gemini"), C.select_provider(s, "groq")
    assert C.analysis_cache_key(gem, doc, None) != C.analysis_cache_key(groq, doc, None)   # Gemini ≠ Groq
    assert (tmp_path / f"{res['meta']['tarih']}_groq.json").exists()


def test_first_rate_limit_stops_all_further_requests(tmp_path):
    """İlk 429'dan sonra hiçbir istek gönderilmez (kontrolsüz yeniden deneme yok); hiçbir vaka düşmez."""
    fake = FakeLLM("429")
    res, _ = run(["--saglayici", "gemini", "--bm25"], tmp_path, fake)
    by = {r["id"]: r for r in res["vakalar"]}
    assert len(by) == 39 and len(fake.hosts) == 1                 # tek HTTP isteği; SDK yeniden denemesi 0
    first = next(r for r in res["vakalar"] if r.get("hata_turu") == "rate_limit")
    assert first["durum"] == "kota_asimi" and first["kullanim"]["llm_http_istegi"] == 1
    assert by["ZR02"]["durum"] == "gecti"                       # LLM gerektirmeyen vakalar yine puanlanır
    assert all(by[c]["durum"] in ("gecti", "kismi", "yanlis_cevap") for c in ("GA01", "GA02", "GA03", "GA04"))
    skipped = [r for r in res["vakalar"] if r["durum"] == "calistirilmadi"]
    assert skipped and all("kota/hız sınırı" in r["sebep"] for r in skipped)
    assert res["meta"]["durdurma_sebebi"].startswith("sağlayıcı kota") and res["meta"]["yeniden_deneme"]["sdk"] == 0


def test_rate_limit_inside_analysis_stops_remaining_groups(tmp_path):
    fake = FakeLLM("429")
    res, _ = run(["--saglayici", "gemini", "--bm25", "--vaka", "AN01,KR03"], tmp_path, fake)
    by = {r["id"]: r for r in res["vakalar"]}
    assert len(fake.hosts) == 1                                   # AN01'in 3 grup çağrısından yalnızca ilki gitti
    assert by["AN01"]["durum"] == "kota_asimi"
    assert by["KR03"]["durum"] == "calistirilmadi"


def test_sdk_retry_option_is_used_and_bounded(tmp_path):
    fake = FakeLLM("429")
    run(["--saglayici", "gemini", "--bm25", "--vaka", "SC01", "--sdk-yeniden-deneme", "1"], tmp_path, fake)
    assert len(fake.hosts) == 2                                   # 1 + 1 yeniden deneme, sonra dur
    with pytest.raises(SystemExit):
        C.parse_args(["--sdk-yeniden-deneme", "5"])


def test_auth_error_is_api_error(tmp_path):
    res, _ = run(["--saglayici", "gemini", "--bm25", "--vaka", "SC01,AN03"], tmp_path, FakeLLM("401"))
    assert {r["durum"] for r in res["vakalar"]} == {"api_hatasi"}
    assert {r["hata_turu"] for r in res["vakalar"]} == {"auth"}


def test_malformed_output_is_validation_error_not_wrong_answer(tmp_path):
    res, _ = run(["--saglayici", "gemini", "--bm25", "--vaka", "SC01"], tmp_path, FakeLLM("bozuk"))
    assert res["vakalar"][0]["durum"] == "dogrulama_hatasi"


def test_request_budget_stops_and_marks_remaining_cases(tmp_path):
    fake = FakeLLM()
    res, _ = run(["--saglayici", "gemini", "--bm25", "--vaka", "SC01,SC03,SC04,SC05", "--max-istek", "2"],
                 tmp_path, fake)
    by = {r["id"]: r for r in res["vakalar"]}
    assert len(fake.hosts) == 2                                   # bütçe aşılmadı
    assert by["SC04"]["durum"] == "kota_asimi" and by["SC04"]["sebep"] == "eval_butcesi"
    assert by["SC05"]["durum"] == "calistirilmadi" and "max-istek" in by["SC05"]["sebep"]
    assert len(res["vakalar"]) == 4                               # çalışmayan vakalar da sonuçta


def test_wait_between_llm_calls(tmp_path):
    slept: list[float] = []
    run(["--saglayici", "gemini", "--bm25", "--vaka", "SC01,SC03,SC04", "--bekleme-sn", "2.5"], tmp_path,
        FakeLLM(), sleep=slept.append)
    assert slept == [2.5, 2.5]


def test_hybrid_mode_counts_query_embeddings_and_keeps_disk_cache(tmp_path):
    from researchpilot.corpus import EMBED_CACHE
    s = load_settings(ENV)
    status = C.embed_cache_status(s.embed.model, s.embed_dimensions, load_sample_documents(max_mb=20, max_pages=60))
    if not status["uyumlu"]:
        pytest.skip("Yerel gömme önbelleği bu test ayarıyla uyumlu değil")
    before = EMBED_CACHE.stat().st_mtime_ns
    emb = FakeEmbedClient()
    res, _ = run(["--saglayici", "gemini", "--vaka", "GA01,SC01"], tmp_path, FakeLLM(),
                 embed_client_factory=lambda **kw: emb)
    by = {r["id"]: r for r in res["vakalar"]}
    assert by["GA01"]["getirme_kipi"] == "hibrit" and by["GA01"]["kullanim"]["gomme_istegi"] == 1
    assert by["SC01"]["kullanim"]["gomme_istegi"] == 0           # aynı soru: sorgu gömmesi paylaşıldı
    assert emb.calls == 1 and EMBED_CACHE.stat().st_mtime_ns == before   # derlem gömmeleri önbellekten; disk değişmedi


def test_embedding_failure_is_recorded_and_stops_run(tmp_path):
    from researchpilot.corpus import EMBED_CACHE  # noqa: F401
    s = load_settings(ENV)
    if not C.embed_cache_status(s.embed.model, s.embed_dimensions, load_sample_documents(max_mb=20, max_pages=60))["uyumlu"]:
        pytest.skip("Yerel gömme önbelleği bu test ayarıyla uyumlu değil")

    class Failing:
        calls = 0

        def __init__(self):
            self.embeddings = SimpleNamespace(create=self._create)

        def _create(self, **kw):
            Failing.calls += 1
            raise openai.APIConnectionError(request=httpx.Request("POST", "https://x.example"))
    fake = FakeLLM()
    res, _ = run(["--saglayici", "gemini", "--vaka", "GA01,SC01,SC03"], tmp_path, fake,
                 embed_client_factory=lambda **kw: Failing())
    by = {r["id"]: r for r in res["vakalar"]}
    assert Failing.calls == 1 and fake.hosts == []                 # tek gömme denemesi; LLM'e hiç gidilmedi
    assert by["GA01"]["durum"] == "api_hatasi" and by["GA01"]["gomme_hatasi"] == 1
    assert by["SC01"]["durum"] == "calistirilmadi" and by["SC03"]["durum"] == "calistirilmadi"
    assert res["meta"]["durdurma_sebebi"] == "gömme hatası"


def test_offline_bm25_retrieval_needs_no_configuration(tmp_path):
    res, _ = run(["--bm25", "--kategori", "getirme"], tmp_path)
    assert res["meta"]["gomme"]["kip"] == "bm25" and len(res["vakalar"]) == 4
    assert res["ozet"]["toplam_kullanim"]["llm_http_istegi"] == 0 and res["ozet"]["getirme"]["makale_sorgu"] == 5


def test_result_file_is_not_overwritten(tmp_path):
    a, _ = run(["--bm25", "--vaka", "ZR02"], tmp_path)
    b, _ = run(["--bm25", "--vaka", "ZR02"], tmp_path)
    assert a["dosya"] != b["dosya"] and len(list(tmp_path.glob("*.json"))) == 2


@pytest.mark.parametrize("argv,mesaj", [
    (["--vaka", "XX99"], "Bilinmeyen vaka"),
    (["--kategori", "yok"], "Bilinmeyen kategori"),
    (["--vaka", "SC01", "--bm25"], "--saglayici"),
])
def test_invalid_selection_aborts(tmp_path, argv, mesaj):
    with pytest.raises(C.EvalAbort, match=mesaj):
        run(argv, tmp_path)


def test_unknown_provider_aborts():
    env = {k: v for k, v in ENV.items() if not k.startswith("LLM_FALLBACK")}
    with pytest.raises(C.EvalAbort, match="groq"):
        C.select_provider(load_settings(env), "groq")


# ---------------------------------------------------------------- kalibrasyon / bağımsız ayrımı ve yeniden puanlama

def test_summary_reports_independent_and_calibration_cases_separately():
    recs = [{"id": c["id"], "kategori": c["kategori"], "durum": "gecti" if c["id"] == "SC02" else "yanlis_cevap"}
            for c in P.eval_set()["vakalar"]]
    s = C.summarize(recs)
    assert s["vaka_sayisi"] == 39
    assert s["ayri"]["bagimsiz"]["vaka_sayisi"] == 34 and s["ayri"]["bagimsiz"]["durumlar"].get("gecti", 0) == 0
    assert s["ayri"]["kalibrasyon"]["vaka_sayisi"] == 5 and s["ayri"]["kalibrasyon"]["durumlar"]["gecti"] == 1
    assert "bagimsiz" in C.markdown_summary({"meta": {"tarih": "t", "saglayici": {"ad": "x", "model": "m"}},
                                             "ozet": s, "vakalar": []})


def _old_result(tmp_path):
    """Kural 1.0 ile yazılmış (pilot biçiminde) küçük bir sonuç dosyası."""
    from tests.test_eval_puanlama import AN01_PILOT_L2, ZR06_PILOT, AN01_TAM, analiz
    an = analiz(**AN01_TAM, limitations=(AN01_PILOT_L2, 5))
    zr = {"tur": "qa", "cevap": ZR06_PILOT, "kanit_durumu": "destekli",
          "atiflar": [{"makale": "E", "sayfa": 2, "alinti": ""}]}
    res = {"meta": {"eval_seti": {"surum": "1.0"}, "saglayici": {"ad": "Google Gemini", "model": "m"}},
           "vakalar": [
               {"id": "ZR06", "kategori": "zorlayici", "durum": "yanlis_cevap", "cikti": zr},
               {"id": "AN01", "kategori": "analiz", "durum": "api_hatasi", "hata_turu": "server"},
               {"id": "AN01", "kategori": "analiz", "durum": "kismi", "cikti": an}]}
    path = tmp_path / "2026-12-12_gemini.json"
    path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    return path


def test_rescoring_keeps_source_file_and_old_scores(tmp_path):
    from eval import yeniden_puanla as Y
    path = _old_result(tmp_path)
    before = path.read_bytes()
    assert Y.main([str(path)]) == 0
    assert path.read_bytes() == before                                     # kaynak dosya değişmedi
    out = json.loads((tmp_path / "2026-12-12_gemini_puanlama_v1.1.json").read_text(encoding="utf-8"))
    assert out["meta"]["api_istegi"] == 0 and out["meta"]["kural_surumu"] == "1.1"
    assert out["meta"]["kaynak_kural_surumu"] == "1.0"
    rows = out["vakalar"]
    assert [(r["id"], r["durum_v1.0"], r["durum"]) for r in rows] == [
        ("ZR06", "yanlis_cevap", "kismi"), ("AN01", "api_hatasi", "api_hatasi"), ("AN01", "kismi", "gecti")]
    assert rows[1]["degisti"] is False and "yeniden puanlanmadı" in rows[1]["aciklama"]
    assert Y.main([str(path)]) == 2                                        # üzerine yazmaz


def test_rescoring_keeps_human_review_separate(tmp_path):
    from eval import yeniden_puanla as Y
    path = _old_result(tmp_path)
    review = {"vakalar": [{"kaynak_dosya": path.name, "id": "ZR06", "elle_degerlendirme": "yanlis",
                           "inceleme_durumu": "test"}]}
    rp = tmp_path / "inceleme.json"
    rp.write_text(json.dumps(review), encoding="utf-8")
    assert Y.main([str(path), "--inceleme", str(rp)]) == 0
    out = json.loads((tmp_path / "2026-12-12_gemini_puanlama_v1.1.json").read_text(encoding="utf-8"))
    assert out["vakalar"][0]["durum"] == "kismi"                           # elle 'yanlis' otomatik puanı ezmez
    md = (tmp_path / "2026-12-12_gemini_puanlama_v1.1.md").read_text(encoding="utf-8")
    assert "| ZR06 | yanlis_cevap | kismi | evet |" in md and "yanlis (test)" in md
