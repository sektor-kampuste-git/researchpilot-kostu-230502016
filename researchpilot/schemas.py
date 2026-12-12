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
    http_requests: int = 1  # sağlayıcıya giden gerçek HTTP istekleri (yeniden denemeler, düzeltmeler, yedek dahil)
    # Modele bağlam olarak verilen parçalar (yalnız kimlik + sayfa; metin yok). Arayüz kullanmaz; eval hakemi
    # "kanıt yok" cevabının haklı olup olmadığını modelin gördüğü bağlamla değerlendirir (EVAL_PLAN §16.3).
    retrieved: list[dict] = Field(default_factory=list)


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


# "%67", "67%", "82.89(%)"; harf/rakama bitişik sayılar alınmaz ("M1 %67" içindeki "1 %" yüzde sayılmaz).
_PCT_NUMBER = re.compile(r"%\s?(\d+(?:[.,]\d+)?)|(?<![\w.,])(\d+(?:[.,]\d+)?)\s?\(?%")


def check_percent_numbers(text: str, passages: list[str]) -> None:
    """V5c (manuel test 5): metinde yüzde olarak yazılan her sayı kaynakta da yüzde olarak geçmeli.
    Ör. kaynak tabloda F1 '0.256' (oran) iken analiz metninde '%0.256' yazılması 100 kat ölçek hatasıdır;
    '.92' → '%92' gibi ölçek dönüşümü de kabul edilmez (değerler kaynaktaki gibi yazılır)."""
    for m in _PCT_NUMBER.finditer(text or ""):
        raw = m.group(1) or m.group(2)
        value = float(raw.replace(",", "."))
        if not any(number_in_text(value, p) and source_unit(value, find_number(value, number_sentences(value, p))
                                                             or "", number_sentences(value, p)) == "yüzde"
                   for p in passages):
            raise ValueError(f"'{m.group(0).strip()}' kaynakta yüzde olarak geçmiyor; sayıyı kaynaktaki birimiyle "
                             "(ölçek değiştirmeden) yaz.")


class FieldDraft(BaseModel):
    """Modelin bir analiz alanı için verdiği taslak."""

    status: FieldStatus = Field(description="bulundu: kaynaklarda var; bulunamadı: kaynaklarda yok")
    value: str | None = Field(default=None, max_length=1500, description="Türkçe kısa özet; bulunamadıysa null")
    citations: list[SourceQuote] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def v5a_alan_tutarliligi(self, info: ValidationInfo) -> "FieldDraft":
        _check_field_consistency(self.status, self.value, len(self.citations), self.value or "",
                                 {c.source_id for c in self.citations})
        if self.status == "bulundu" and info.context and "passages" in info.context:
            passages = info.context["passages"]
            check_percent_numbers(self.value or "", [passages[c.source_id] for c in self.citations
                                                     if c.source_id in passages])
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


# --- Çoklu makale karşılaştırması (SPEC KK10, KK11, G4) -------------------------------------------------
#
# | V6 | Her satır seçili her makaleyi kapsar; uyarı/metrik yalnızca seçili makalelere atıf yapar | Makale atlanması |
# | V7 | Sayısal değer birimiyle tutarlı (yüzde 0–100, oran 0–1), değer alıntıda geçiyor, alıntı makalede | Bozuk/uydurma sayı |
# | V8 | Uyarı ve özet metninde kanıtsız üstünlük/sıralama ifadesi yok ("daha iyi", "outperform"...) | Kanıtsız üstünlük iddiası |

COMPARISON_DIMENSIONS: dict[str, str] = {
    "objective": "Amaç",
    "methodology": "Yöntem",
    "datasets": "Veri setleri",
    "experimental_setup": "Deney düzeni",
    "metrics": "Değerlendirme metrikleri",
    "results": "Deneysel sonuçlar",
    "contributions": "Katkılar",
    "limitations": "Sınırlılıklar",
}
MIN_COMPARE, MAX_COMPARE = 2, 4
WarningAspect = Literal["veri seti", "metrik", "deney düzeni", "görev/alan", "eksik bilgi", "diğer"]
MetricUnit = Literal["yüzde", "oran", "belirtilmemiş"]
PAPER_LABEL_PATTERN = r"^M[1-4]$"

# Sıralama/üstünlük ifadeleri. "daha yüksek/düşük" gibi sayısal betimlemeler serbesttir (uyarıda gerekli);
# hangi çalışmanın "daha iyi/başarılı/üstün" olduğuna dair hüküm yasaktır (SPEC KK11).
_SUPERIORITY = re.compile(
    r"(daha\s+(iyi|başarılı|üstün|etkili|güçlü)|en\s+(iyi|başarılı|üstün|etkili)\s+(çalışma|makale|yöntem|yaklaşım)|"
    r"\büstün(dür|tür|lüğü|lük)?\b|geride\s+bırak|kazanan|\boutperform\w*|\bbetter\s+than\b|\bsuperior\b|"
    r"\bbest\s+(paper|study|method|approach)\b)",
    re.IGNORECASE,
)


def check_no_superiority(text: str) -> None:
    m = _SUPERIORITY.search(tr_lower(text or ""))
    if m:
        raise ValueError(f"Kanıtsız üstünlük/sıralama ifadesi kullanılamaz ('{m.group(0)}'); farkı ve "
                         "karşılaştırılabilirliği betimle, hüküm verme.")


def _number_variants(value: float) -> set[str]:
    """Bir sayının metinde yazılabileceği biçimler (0.91 → '0.91', '0,91'; 21.95 → '21,95')."""
    out = set()
    for digits in range(0, 5):
        s = f"{value:.{digits}f}"
        if float(s) == round(value, digits) and abs(float(s) - value) < 1e-9:
            out |= {s, s.replace(".", ",")}
            if s.startswith("0."):
                out |= {s[1:], s[1:].replace(".", ",")}  # .6925 gibi yazımlar
    return out


def find_number(value: float, text: str) -> str | None:
    """Sayının metindeki yazımı, bitişik yüzde işaretiyle birlikte ('%91,2', '82.89(%)', '67%').
    Sayı tek başına geçmiyorsa None ('91', '0.91' içinde sayılmaz; '21,95' = 21.95)."""
    for v in sorted(_number_variants(value), key=len, reverse=True):
        m = re.search(rf"(%\s?)?(?<![\d.,]){re.escape(v)}(?![\d]|[.,]\d)(\s?\(?%\)?)?", text)
        if m:
            return m.group(0).strip()
    return None


def number_in_text(value: float, text: str) -> bool:
    return find_number(value, text) is not None


_PERCENT_WORDS = re.compile(r"%|\byüzde|\bpercent", re.IGNORECASE)


def source_unit(value: float, quote: str, context: str = "") -> str:
    """Birim modelin beyanından değil KAYNAKTAN belirlenir (manuel test 4, K6: aynı cümledeki 82,89 'yüzde',
    81,46 'diğer' gösterilmişti). Sayı değiştirilmez; farklı ölçekler birbirine çevrilmez."""
    token = find_number(value, quote) or ""
    if "%" in token:
        return "yüzde"
    if 1 < value <= 100 and (_PERCENT_WORDS.search(quote) or _PERCENT_WORDS.search(context)):
        return "yüzde"   # aynı alıntıda/kaynak cümlede yüzde bildiren ifade var ("oranı 82.89(%) ... 81.46")
    if 0 <= value <= 1:
        return "oran"
    return "belirtilmemiş"


# Metrik adı → tanıma kalıbı (eş anlamlılar: "Doğruluk" = "accuracy")
METRIC_PATTERNS: dict[str, str] = {
    "F1": r"\bf1\b|f-?score|f-?skor|f ölçüsü",
    "Doğruluk": r"accuracy|doğruluk",
    "Kesinlik": r"precision|kesinlik",
    "Duyarlılık": r"recall|duyarlılık|sensitivity",
    "Özgüllük": r"specificity|özgüllük",
    "ROC-AUC": r"\broc\b|\bauc\b",
    "AP": r"\bap\b|average precision|ortalama kesinlik",
    "BLEU": r"\bbleu\b",
    "MAE/RMSE/MSE": r"\bmae\b|\brmse\b|\bmse\b",
}
_STOP = {"ile", "için", "olan", "olarak", "and", "the", "with", "for", "model", "modeli", "modelinde", "veri",
         "seti", "setinde", "test", "kümesi", "kümesinde", "using", "on", "of", "in", "ve", "bir"}


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ])")


def number_sentences(value: float, text: str) -> str:
    """Kaynakta sayının geçtiği cümle(ler) (birim kanıtı için)."""
    return " ".join(c for c in _SENTENCE_END.split(text) if number_in_text(value, c))


def metric_supported(metric: str, text: str) -> bool:
    """Metrik adı (ya da eş anlamlısı) kaynak metinde geçiyor mu?"""
    m, t = tr_lower(metric), tr_lower(text)
    if m in t:
        return True
    if any(re.search(p, m) and re.search(p, t) for p in METRIC_PATTERNS.values()):
        return True
    words = [w for w in re.findall(r"[\w-]{2,}", m) if w not in _STOP]
    return bool(words) and all(w in t for w in words)


def setting_supported(setting: str | None, text: str) -> bool:
    """Koşuldaki ayırt edici sözcüklerin (model/veri adı) en az yarısı kaynak metinde geçiyor mu?"""
    if not setting:
        return False
    t = tr_lower(text)
    words = [w for w in re.findall(r"[\w.-]{3,}", tr_lower(setting)) if w not in _STOP]
    return bool(words) and sum(w in t for w in words) * 2 >= len(words)


class WarningRaw(BaseModel):
    aspect: str = Field(description="veri seti, metrik, deney düzeni, görev/alan, eksik bilgi veya diğer")
    text: str = Field(description="Türkçe kısa uyarı: neden doğrudan karşılaştırılamaz")
    papers: list[str] = Field(default_factory=list, description="İlgili makale etiketleri, ör. ['M1','M3']")


class MetricRaw(BaseModel):
    paper: str = Field(description="Makale etiketi, ör. M2")
    metric: str = Field(description="Metrik adı, kaynakta yazıldığı gibi")
    value: float = Field(description="Kaynakta yazan sayı (ölçek değiştirmeden)")
    setting: str | None = Field(default=None, description="Model/veri/koşul, kaynaktaki adlarla (kısa)")
    quote: str = Field(description="Değerin geçtiği BİREBİR alıntı (en fazla 160 karakter)")


class ComparisonDraftRaw(BaseModel):
    """Modelin ham karşılaştırma çıktısı; her öğe ayrıca katı şemayla doğrulanır (biri hatalıysa
    yalnızca o öğe atılır, tüm karşılaştırma düşmez)."""

    overview: str | None = Field(default=None, description="Farkların tarafsız kısa özeti (hüküm yok)")
    warnings: list[WarningRaw] = Field(default_factory=list)
    metric_values: list[MetricRaw] = Field(default_factory=list)


class WarningsOnlyRaw(BaseModel):
    """Token sınırında kesilen karşılaştırmanın küçültülmüş yeniden denemesi: yalnızca uyarılar ve özet."""

    overview: str | None = Field(default=None, description="Farkların tarafsız kısa özeti (hüküm yok)")
    warnings: list[WarningRaw] = Field(default_factory=list)


class ComparabilityWarning(BaseModel):
    aspect: WarningAspect
    text: str = Field(min_length=5, max_length=600)
    papers: list[str] = Field(min_length=1)
    source: Literal["kural", "model"] = "model"

    @model_validator(mode="after")
    def v6_v8_uyari(self, info: ValidationInfo) -> "ComparabilityWarning":
        labels = _ctx(info, "labels")
        unknown = [p for p in self.papers if p not in labels]
        if unknown:
            raise ValueError(f"Uyarıda seçili olmayan makale etiketi: {unknown}.")
        check_no_superiority(self.text)
        return self


class MetricValue(BaseModel):
    paper: str = Field(pattern=PAPER_LABEL_PATTERN)
    metric: str = Field(min_length=1, max_length=80)
    value: float
    unit: MetricUnit | None = None   # verilmezse kaynaktan belirlenir; verilirse kaynakla tutarlı olmalı (K6)
    value_text: str = ""             # kaynaktaki yazım (ör. "82.89(%)"); doğrulayıcı alıntıdan doldurur
    setting: str | None = Field(default=None, max_length=160)
    setting_verified: bool = False   # koşulun ayırt edici sözcükleri kaynakta geçiyor mu (doğrulayıcı doldurur)
    quote: str = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def v7_sayisal_deger(self, info: ValidationInfo) -> "MetricValue":
        labels = _ctx(info, "labels")
        passages = _ctx(info, "paper_passages")
        if self.paper not in labels:
            raise ValueError(f"{self.paper} seçili makalelerden biri değil.")
        if self.unit == "yüzde" and not 0 <= self.value <= 100:
            raise ValueError(f"Yüzde değeri 0–100 aralığında olmalı ({self.value}).")
        if self.unit == "oran" and not 0 <= self.value <= 1:
            raise ValueError(f"Oran değeri 0–1 aralığında olmalı ({self.value}); yüzde ise birimi 'yüzde' yaz.")
        token = find_number(self.value, self.quote)
        if token is None:
            raise ValueError(f"{self.value} değeri alıntıda geçmiyor.")
        sources = [p for p in passages.get(self.paper, []) if quote_in_passage(self.quote, p)]
        if not sources:
            raise ValueError(f"{self.paper} için alıntı makalenin kaynak metninde birebir geçmiyor.")
        evidence = " ".join(sources)
        unit = source_unit(self.value, self.quote, number_sentences(self.value, evidence))
        if self.unit is not None and self.unit != unit:
            raise ValueError(f"Birim '{self.unit}' kaynaktaki yazımla tutarsız ('{token}').")
        self.unit = unit
        if (unit == "yüzde" and not 0 <= self.value <= 100) or (unit == "oran" and not 0 <= self.value <= 1):
            raise ValueError(f"{self.value} değeri '{unit}' birimi için geçerli aralıkta değil.")
        if not metric_supported(self.metric, evidence):
            raise ValueError(f"Metrik adı '{self.metric}' kaynak metinde geçmiyor.")
        self.value_text = token
        self.setting_verified = setting_supported(self.setting, evidence)
        return self


class ComparisonRow(BaseModel):
    dimension: str
    label: str
    cells: dict[str, FieldFinding]   # doc_id → analiz alanı


class Comparison(BaseModel):
    doc_ids: list[str] = Field(min_length=MIN_COMPARE, max_length=MAX_COMPARE)
    labels: dict[str, str]           # doc_id → "M1".."M4"
    titles: dict[str, str]
    rows: list[ComparisonRow]
    warnings: list[ComparabilityWarning] = Field(default_factory=list)
    metric_values: list[MetricValue] = Field(default_factory=list)
    metric_pages: dict[int, list[int]] = Field(default_factory=dict)  # metrik sırası → alıntının sayfaları
    overview: str | None = None
    notes: list[str] = Field(default_factory=list)
    providers: list[str] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    llm_requests: int = 0
    failed_calls: int = 0
    rate_limited: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    fallback_used: bool = False
    prompt_version: str = ""

    @model_validator(mode="after")
    def v6_kapsam(self) -> "Comparison":
        docs = set(self.doc_ids)
        if len(docs) != len(self.doc_ids):
            raise ValueError("Aynı makale birden fazla kez seçilmiş.")
        if set(self.labels) != docs:
            raise ValueError("Makale etiketleri seçili makalelerle eşleşmiyor.")
        missing_dims = set(COMPARISON_DIMENSIONS) - {r.dimension for r in self.rows}
        if missing_dims:
            raise ValueError(f"Karşılaştırma satırları eksik: {sorted(missing_dims)}")
        for r in self.rows:
            if set(r.cells) != docs:
                raise ValueError(f"'{r.label}' satırı her seçili makaleyi kapsamıyor.")
        valid = set(self.labels.values())
        for w in self.warnings:
            if not set(w.papers) <= valid:
                raise ValueError("Uyarı seçili olmayan bir makaleye atıf yapıyor.")
        for mv in self.metric_values:
            if mv.paper not in valid:
                raise ValueError("Metrik seçili olmayan bir makaleye ait.")
        if self.overview:
            check_no_superiority(self.overview)
        return self
