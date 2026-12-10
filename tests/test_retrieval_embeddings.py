"""Gömme önbelleği ve hibrit getirme testleri. Gömme çağrısı taklit edilir (ağsız)."""
from unittest.mock import MagicMock

import numpy as np
import pytest

from researchpilot.chunking import Chunk
from researchpilot.config import ProviderConfig
from researchpilot.embeddings import Embedder, EmbeddingError
from researchpilot.retrieval import HybridIndex, rrf_fuse, tokenize, tr_lower

CFG = ProviderConfig(name="Sahte", base_url="https://e.example/v1", model="gomme-x", api_key="gizli")


def _sahte_gomme_istemcisi(boyut=4):
    """Metnin uzunluğuna bağlı deterministik vektör döndüren sahte embeddings.create."""
    istemci = MagicMock()

    def create(model, input, **kw):
        veri = []
        for i, t in enumerate(input):
            v = np.zeros(boyut)
            v[len(t) % boyut] = 3.0
            v[(len(t) + 1) % boyut] = 4.0  # norm 5 → normalleştirme test edilir
            veri.append(MagicMock(index=i, embedding=v.tolist()))
        return MagicMock(data=veri)

    istemci.embeddings.create.side_effect = create
    return istemci


def test_gomme_normallesir_ve_onbellek_tekrar_cagri_yapmaz(tmp_path):
    istemci = _sahte_gomme_istemcisi()
    e = Embedder(CFG, dimensions=4, cache_file=tmp_path / "onbellek.npz", client_factory=lambda **k: istemci)
    v = e.embed(["birinci metin", "ikinci", "birinci metin"])
    assert v.shape == (3, 4)
    assert np.allclose(np.linalg.norm(v, axis=1), 1.0)
    e.embed(["ikinci"])
    assert e.api_calls == 1  # tekrar eden ve önbellekteki metin için yeni çağrı yok
    e.save_disk()
    e2 = Embedder(CFG, dimensions=4, cache_file=tmp_path / "onbellek.npz", client_factory=lambda **k: istemci)
    e2.embed(["birinci metin"])
    assert e2.api_calls == 0  # diskten yüklendi
    assert e2.model_tag == "gomme-x@4"


def test_model_veya_boyut_degisirse_onbellek_kullanilmaz():
    istemci = _sahte_gomme_istemcisi()
    a = Embedder(CFG, dimensions=4, client_factory=lambda **k: istemci)
    a.embed(["metin"])
    b = Embedder(ProviderConfig("Sahte", "u", "gomme-y", "k"), dimensions=4, client_factory=lambda **k: istemci)
    b._memory.update(a._memory)  # aynı belleği paylaşsalar bile anahtar farklıdır
    b.embed(["metin"])
    assert b.api_calls == 1


def test_index_bos_gelirse_gelen_sira_kullanilir():
    """Canlı derlem gömmesinde bulundu: Gemini'nin OpenAI uyumlu ucu index=None döndürebiliyor."""
    istemci = MagicMock()
    istemci.embeddings.create.return_value = MagicMock(data=[
        MagicMock(index=None, embedding=[1.0, 0.0]), MagicMock(index=None, embedding=[0.0, 2.0])])
    v = Embedder(CFG, client_factory=lambda **k: istemci).embed(["a", "b"])
    assert np.allclose(v, [[1, 0], [0, 1]])


def test_gomme_hatasi_anlasilir_istisnaya_donusur():
    import httpx
    import openai
    istemci = MagicMock()
    istemci.embeddings.create.side_effect = openai.APIConnectionError(request=httpx.Request("POST", "https://e"))
    with pytest.raises(EmbeddingError, match="gömme hizmetine ulaşılamadı"):
        Embedder(CFG, client_factory=lambda **k: istemci).embed(["x"])


def test_turkce_kucultme_ve_tokenleme():
    assert tr_lower("IŞIK İzmir") == "ışık izmir"
    assert tokenize("Değerlendirmeler ve SONUÇLAR") == ["değerl", "ve", "sonuçl"]


def test_rrf_iki_listede_de_ust_siradaki_one_cikar():
    puan = rrf_fuse([[1, 2, 3], [2, 1, 4]])
    assert max(puan, key=puan.get) in (1, 2) and puan[1] == puan[2] > puan[3] > 0


def _parcalar():
    metinler = {
        "docA": ["BERTurk modeli F1 skoru 0.91 elde etti.", "Veri seti urun yorumlarindan olusur.",
                 "Gelecek calismalar onerilmistir."],
        "docB": ["EEG ve ECG sinyalleri birlestirildi.", "LightGBM modeli en iyi sonucu verdi.",
                 "Hasta bagimsiz degerlendirme yapildi."],
    }
    out = []
    for d, liste in metinler.items():
        for i, t in enumerate(liste):
            out.append(Chunk(f"{d}:p{i + 1}:c0", d, i + 1, len(out), t))
    return out


def test_belge_basina_getirme_her_secili_belgeyi_temsil_eder():
    parcalar = _parcalar()
    vektorler = np.eye(len(parcalar), dtype=np.float32)
    indeks = HybridIndex(parcalar, vektorler, "test@6")
    # Sorgu yalnızca docA'ya benziyor; yine de docB'den de parça gelmeli (çok makaleli karşılaştırma).
    sonuc = indeks.search("BERTurk F1 skoru", ["docA", "docB"], query_vector=vektorler[0], k_per_doc=2)
    assert {r.chunk.doc_id for r in sonuc} == {"docA", "docB"}
    assert sonuc[0].chunk.chunk_id == "docA:p1:c0" and set(sonuc[0].methods) == {"bm25", "vektor"}
    assert sum(r.chunk.doc_id == "docA" for r in sonuc) <= 2


def test_secilmeyen_belge_getirilmez_ve_yalniz_bm25_modu_calisir():
    indeks = HybridIndex(_parcalar(), None)
    assert not indeks.has_vectors
    sonuc = indeks.search("LightGBM sonucu", ["docB"], k_per_doc=3)
    assert sonuc and all(r.chunk.doc_id == "docB" for r in sonuc)
    assert sonuc[0].methods == ("bm25",)
    with pytest.raises(ValueError, match="İndekste olmayan"):
        indeks.search("x", ["docZ"])
