"""Yapılandırılmış çıktı şemaları ve doğrulayıcılar (SPEC KK6, KK7, KK15).

İki katman:
1. Modelin ürettiği taslak (QADraft): model yalnızca kaynak kimliği ("K3") ve birebir alıntı verir.
   Belge kimliği ve sayfa numarasını model YAZMAZ; sistem bunları getirilen parçadan çözer.
   Böylece uydurma sayfa numarası yapısal olarak engellenir.
2. Sistemin çözdüğü sonuç (Citation, QAAnswer): savunma amaçlı yeniden doğrulanır (dizin hatası veya
   seçilmemiş belgeden sızıntı olmasın).

Doğrulayıcılar bağlama (`context`) ihtiyaç duyar; bağlam yoksa doğrulama BAŞARISIZ olur, sessizce geçmez.

| Kod | Doğrulayıcı | Engellediği hata |
| V1 | Kaynak kimliği getirilen parçalardan biri | Uydurma atıf |
| V2 | Sayfa, belgenin sayfa aralığında ve parçanın sayfasıyla aynı | Uydurma/yanlış sayfa |
| V3 | Belge, seçili belgelerden biri | Seçilmemiş belgeden sızıntı |
| V4 | Alıntı, parça metninde birebir geçiyor (normalize) | Uydurma alıntı |
| V5 | Kanıt durumu ile atıflar ve metindeki [K#] işaretleri tutarlı | Kanıtsız kesin iddia |
| V5a | Analiz alanı: "bulundu" ise değer + en az bir atıf; "bulunamadı" ise değer ve atıf yok | Kanıtsız alan / uydurulmuş "bulunamadı" doldurma |
| V5b | Analiz: 11 alanın tamamı var ve her atıf analiz edilen makaleden | Eksik alan, başka makaleden sızıntı |
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator

from researchpilot.retrieval import tr_lower

EvidenceStatus = Literal["destekli", "kısmi", "yetersiz"]
SOURCE_ID_PATTERN = r"^K\d{1,3}$"
# Kaynak işareti: içinde K kimliği geçen köşeli parantez grubu. Canlı testlerde görülen biçimler:
# [K1], [K1, K3] ve istemdeki makale-adı kuralından sonra Gemini'nin bazen yazdığı [Makale Adı, K7].
_MARKER = re.compile(r"\[([^\[\]]*?\bK\d{1,3}\b[^\[\]]*)\]")
_MARKER_ID = re.compile(r"\bK\d{1,3}\b")
_NON_WORD = re.compile(r"[^\w]+")
_ELLIPSIS = re.compile(r"\.\.\.|…")
MIN_QUOTE_SEGMENT = 8


def _ctx(info: ValidationInfo, key: str):
    if not info.context or key not in info.context:
        raise ValueError(f"Doğrulama bağlamı eksik: '{key}'.")
    return info.context[key]


def normalize_for_match(text: str) -> str:
    return _NON_WORD.sub(" ", tr_lower(text)).strip()


def quote_in_passage(quote: str, passage: str) -> bool:
    """Alıntı parçada geçiyor mu? Büyük/küçük harf, noktalama ve boşluk farkları yok sayılır;
    '...' ile kısaltılmış alıntıda her parça ayrı ayrı aranır."""
    haystack = normalize_for_match(passage)
    segments = [normalize_for_match(s) for s in _ELLIPSIS.split(quote)]
    segments = [s for s in segments if s]
    if not segments or sum(len(s) for s in segments) < MIN_QUOTE_SEGMENT:
        return False
    return all(s in haystack for s in segments)


class SourceQuote(BaseModel):
    """Modelin verdiği atıf: kaynak kimliği + parçadan birebir kısa alıntı."""

    source_id: str = Field(pattern=SOURCE_ID_PATTERN, description="Bağlamdaki kaynak kimliği, ör. K2")
    quote: str = Field(min_length=1, max_length=300, description="Kaynaktan BİREBİR kısa alıntı")

    @field_validator("source_id")
    @classmethod
    def v1_kaynak_var(cls, v: str, info: ValidationInfo) -> str:
        passages = _ctx(info, "passages")
        if v not in passages:
            raise ValueError(f"{v} getirilen kaynaklar arasında yok; yalnızca verilen K# kimliklerini kullan.")
        return v

    @model_validator(mode="after")
    def v4_alinti_kaynakta(self, info: ValidationInfo) -> "SourceQuote":
        passages = _ctx(info, "passages")
        if not quote_in_passage(self.quote, passages[self.source_id]):
            raise ValueError(f"{self.source_id} için verilen alıntı kaynak metninde birebir geçmiyor; "
                             "alıntıyı kaynaktan aynen kopyala.")
        return self


class QADraft(BaseModel):
    """Soru-cevap için modelden istenen çıktı."""

    answer: str = Field(min_length=1, max_length=4000,
                        description="Türkçe cevap; kaynaklı her bilginin sonunda [K#] işareti")
    evidence_status: EvidenceStatus = Field(
        description="destekli: cevap kaynaklarla tam destekleniyor; kısmi: kısmen; yetersiz: kaynaklarda yok")
    citations: list[SourceQuote] = Field(default_factory=list, max_length=12)
    interpretation: str | None = Field(default=None, max_length=1500,
                                       description="Kaynakta açıkça yazmayan yorum varsa burada, ayrı olarak")

    @model_validator(mode="after")
    def v5_kanit_tutarliligi(self) -> "QADraft":
        cited = {c.source_id for c in self.citations}
        markers = {sid for group in _MARKER.findall(self.answer) for sid in _MARKER_ID.findall(group)}
        if self.evidence_status == "yetersiz":
            if cited or markers:
                raise ValueError("Kanıt 'yetersiz' ise atıf ve [K#] işareti olmamalı.")
            return self
        if not cited:
            raise ValueError(f"Kanıt '{self.evidence_status}' ise en az bir atıf (citations) gerekli.")
        if not markers:
            raise ValueError("Cevap metninde kaynaklı bilgiler [K#] işaretiyle gösterilmeli.")
        if not markers <= cited:
            raise ValueError(f"Cevaptaki {sorted(markers - cited)} işaretleri için citations içinde alıntı yok.")
        return self


class Citation(BaseModel):
    """Sistemin çözdüğü atıf (belge ve sayfa getirilen parçadan gelir)."""

    source_id: str
    doc_id: str
    doc_title: str
    page: int = Field(ge=1)
    chunk_id: str
    quote: str

    @model_validator(mode="after")
    def v2_v3_sayfa_ve_belge(self, info: ValidationInfo) -> "Citation":
        selected = _ctx(info, "selected_doc_ids")
        page_counts = _ctx(info, "page_counts")
        chunk_pages = _ctx(info, "chunk_pages")
        if self.doc_id not in selected:
            raise ValueError(f"{self.doc_id} seçili belgelerden biri değil.")
        if self.page > page_counts.get(self.doc_id, 0):
            raise ValueError(f"Sayfa {self.page}, belgenin sayfa aralığı dışında.")
        if chunk_pages.get(self.chunk_id) != self.page:
            raise ValueError("Atıf sayfası, parçanın sayfasıyla eşleşmiyor.")
        return self


class QAAnswer(BaseModel):
    """Arayüze ve eval koşucusuna dönen doğrulanmış sonuç."""

    question: str
    answer: str
    evidence_status: EvidenceStatus
    citations: list[Citation]
    interpretation: str | None = None
    warnings: list[str] = Field(default_factory=list)
    provider: str | None = None
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    fallback_used: bool = False


# --- Tek makale analizi (SPEC KK9, G3) -----------------------------------------------------------------

FieldStatus = Literal["bulundu", "bulunamadı"]
# "bulunamadı": getirilen (incelenen) bölümlerde bilgi yok — makalenin tamamında olmadığı anlamına gelmez.
# "doğrulanamadı": model bir değer verdi ama alıntısı kaynakta birebir bulunamadı → değer GÖSTERİLMEZ.
# "alınamadı": model çağrısı başarısız oldu (alan hakkında bilgi yok).
FindingStatus = Literal["bulundu", "bulunamadı", "doğrulanamadı", "alınamadı"]
NO_VALUE_STATUSES = ("doğrulanamadı", "alınamadı")
NOT_FOUND_TEXT = "İncelenen bölümlerde bulunamadı."

# Alan anahtarı → arayüzde gösterilen Türkçe ad (sıra, analiz kartlarının sırasıdır)
ANALYSIS_FIELDS: dict[str, str] = {
    "objective": "Araştırma amacı",
    "research_questions": "Araştırma soruları",
    "methodology": "Yöntem",
    "datasets": "Veri setleri",
    "experimental_setup": "Deney düzeni",
    "metrics": "Değerlendirme metrikleri",
    "results": "Deneysel sonuçlar",
    "findings": "Ana bulgular",
    "contributions": "Katkılar",
    "limitations": "Sınırlılıklar",
    "conclusion": "Sonuç",
}


def _check_field_consistency(status: str, value: str | None, n_citations: int, markers_text: str,
                             cited: set[str] | None = None) -> None:
    if status == "bulunamadı":
        if value or n_citations:
            raise ValueError("Alan 'bulunamadı' ise 'value' null ve 'citations' boş olmalı.")
        return
    if status == "bulundu":
        if not value or not value.strip():
            raise ValueError("Alan 'bulundu' ise 'value' dolu olmalı.")
        if n_citations == 0:
            raise ValueError("Alan 'bulundu' ise en az bir atıf (citations) gerekli; kanıt yoksa 'bulunamadı' yaz.")
        if cited is not None:
            markers = {sid for group in _MARKER.findall(markers_text) for sid in _MARKER_ID.findall(group)}
            if not markers <= cited:
                raise ValueError(f"Değerdeki {sorted(markers - cited)} işaretleri için citations içinde alıntı yok.")


class FieldDraft(BaseModel):
    """Modelin bir analiz alanı için verdiği taslak."""

    status: FieldStatus = Field(description="bulundu: kaynaklarda var; bulunamadı: kaynaklarda yok")
    value: str | None = Field(default=None, max_length=1500, description="Türkçe kısa özet; bulunamadıysa null")
    citations: list[SourceQuote] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def v5a_alan_tutarliligi(self) -> "FieldDraft":
        _check_field_consistency(self.status, self.value, len(self.citations), self.value or "",
                                 {c.source_id for c in self.citations})
        return self


# Alan açıklamaları (modelin göreceği JSON şemasına girer)
FIELD_DESCRIPTIONS: dict[str, str] = {
    "objective": "Çalışmanın amacı",
    "research_questions": "Araştırma soruları veya hipotezler (açıkça yazılmış ya da makalenin kendisinin soru olarak ifade ettiği)",
    "methodology": "Kullanılan/önerilen yöntem, model veya mimari",
    "datasets": "Kullanılan veri setleri (ad, boyut, kaynak)",
    "experimental_setup": "Deney düzeni: bölme, doğrulama, eğitim ayarları, karşılaştırılan yöntemler",
    "metrics": "Değerlendirme metrikleri",
    "results": "Sayısal deneysel sonuçlar (birimiyle, kaynaktaki gibi)",
    "findings": "Yazarların vurguladığı ana bulgular",
    "contributions": "Yazarların belirttiği katkılar",
    "limitations": "Yazarların belirttiği sınırlılıklar",
    "conclusion": "Yazarların vardığı sonuç",
}


class SourceQuoteRaw(BaseModel):
    """Modelin ham atıfı: yalnızca yapı denetlenir; kaynak ve alıntı alan alan ayrıca doğrulanır."""

    source_id: str = Field(description="Bağlamdaki kaynak kimliği, ör. K2")
    quote: str = Field(description="Kaynaktan BİREBİR kısa alıntı (10–150 karakter)")


class FieldDraftRaw(BaseModel):
    """Modelin ham alan çıktısı. Doğrulama burada YAPILMAZ: tek alanın hatası tüm grubu düşürmesin diye
    her alan ayrıca katı `FieldDraft` (V1, V4, V5a) ile doğrulanır (manuel testte bulundu)."""

    status: str = Field(description="bulundu veya bulunamadı")
    value: str | None = Field(default=None, description="Türkçe kısa özet; bulunamadıysa null")
    citations: list[SourceQuoteRaw] = Field(default_factory=list)


def group_draft_model(field_names: list[str]) -> type[BaseModel]:
    """Yalnızca istenen alanları içeren ham taslak şeması (grup çağrısı ve hedefli düzeltme için)."""
    from pydantic import create_model
    return create_model("AnalizTaslagi", **{n: (FieldDraftRaw, Field(description=FIELD_DESCRIPTIONS[n]))
                                            for n in field_names})


class FieldFinding(BaseModel):
    """Sistemin çözdüğü alan sonucu (atıflar belge/sayfaya çözülmüş)."""

    status: FindingStatus
    value: str | None = None
    citations: list[Citation] = Field(default_factory=list)
    pages_examined: list[int] = Field(default_factory=list)  # bu alan için incelenen sayfalar

    @model_validator(mode="after")
    def v5a_alan_tutarliligi(self) -> "FieldFinding":
        if self.status in NO_VALUE_STATUSES:
            if self.value or self.citations:
                raise ValueError(f"'{self.status}' alanında değer veya atıf olmamalı.")
            return self
        _check_field_consistency(self.status, self.value, len(self.citations), "")
        return self


class PaperAnalysis(BaseModel):
    """Bir makalenin 11 alanlı analizi (arayüze ve eval koşucusuna döner)."""

    doc_id: str
    doc_title: str
    fields: dict[str, FieldFinding]
    warnings: list[str] = Field(default_factory=list)
    providers: list[str] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    llm_requests: int = 0        # sağlayıcıya giden tüm istekler (düzeltme, başarısız, yeniden deneme dahil)
    correction_calls: int = 0    # hedefli düzeltme çağrıları
    failed_calls: int = 0        # başarısız çağrılar
    rate_limited: int = 0        # 429 (hız sınırı) cevapları
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    fallback_used: bool = False
    prompt_version: str = ""

    @model_validator(mode="after")
    def v5b_alanlar_ve_belge(self, info: ValidationInfo) -> "PaperAnalysis":
        missing = set(ANALYSIS_FIELDS) - set(self.fields)
        extra = set(self.fields) - set(ANALYSIS_FIELDS)
        if missing or extra:
            raise ValueError(f"Analiz alanları eksik/fazla: eksik={sorted(missing)}, fazla={sorted(extra)}")
        selected = _ctx(info, "selected_doc_ids")
        if selected != {self.doc_id}:
            raise ValueError("Analiz bağlamı yalnızca analiz edilen makaleyi içermeli.")
        for name, f in self.fields.items():
            if any(c.doc_id != self.doc_id for c in f.citations):
                raise ValueError(f"'{name}' alanında başka bir makaleye atıf var.")
        return self

    @property
    def complete(self) -> bool:
        """Tüm alanlar alındı ve doğrulandı mı (önbelleğe alınabilir mi)?"""
        return not self.incomplete_fields

    @property
    def incomplete_fields(self) -> list[str]:
        return [n for n, f in self.fields.items() if f.status in NO_VALUE_STATUSES]
