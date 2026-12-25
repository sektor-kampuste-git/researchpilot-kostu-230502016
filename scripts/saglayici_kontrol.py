"""Sağlayıcı kontrolü — .env'deki her sağlayıcıyı canlı olarak doğrular.

Ne yapar (anahtarları ASLA yazdırmaz):
  1. Model listesini çeker; .env'deki model adının listede olup olmadığını söyler.
  2. Çok kısa bir sohbet isteği gönderir (≈20 token): token sayısı ve gecikme.
  3. Sağlayıcı yanıt başlıklarında hız/kota bilgisi (x-ratelimit-*) varsa gösterir.
  4. Gömme modelini tek kısa metinle dener: vektör boyutu.

Kullanım (proje kökünde):
  .venv\\Scripts\\python.exe scripts\\saglayici_kontrol.py
  .venv\\Scripts\\python.exe scripts\\saglayici_kontrol.py --modeller   # tüm model adlarını listele
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import openai

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from researchpilot.config import ConfigError, ProviderConfig, load_settings  # noqa: E402


def _client(cfg: ProviderConfig) -> openai.OpenAI:
    return openai.OpenAI(base_url=cfg.base_url, api_key=cfg.api_key, timeout=30, max_retries=0)


def _hata(exc: Exception) -> str:
    """Hatanın yalnız türü ve HTTP kodu; sağlayıcının hata metni yazdırılmaz."""
    status = getattr(exc, "status_code", None)
    return f"{type(exc).__name__}" + (f" (HTTP {status})" if status else "")


def kontrol_sohbet(cfg: ProviderConfig, modelleri_yazdir: bool) -> bool:
    """Model listesini ve kısa bir sohbeti dener (gerçek istek gönderir).

    Yalnız dolu cevap gelirse True döner. Model listesinin alınamaması tek başına başarısızlık sayılmaz.
    """
    print(f"\n== {cfg.name} · sohbet modeli: {cfg.model}")
    istemci = _client(cfg)
    try:
        modeller = sorted(m.id for m in istemci.models.list())
        adlar = {m.removeprefix("models/") for m in modeller}
        durum = "listede VAR" if cfg.model in adlar else "listede YOK — adı kontrol edin"
        print(f"   Model listesi: {len(modeller)} model; '{cfg.model}' {durum}")
        if modelleri_yazdir:
            for m in modeller:
                print(f"     - {m}")
    except openai.OpenAIError as exc:
        print(f"   Model listesi alınamadı: {_hata(exc)}")

    try:
        t0 = time.perf_counter()
        # Akıl yürüten modeller (ör. gpt-oss) önce gizli "reasoning" token'ı üretir; bütçe çok düşükse
        # görünür cevap boş kalır. Bu yüzden 300 token verilir ve boş cevap BAŞARISIZ sayılır.
        ham = istemci.chat.completions.with_raw_response.create(
            model=cfg.model, max_tokens=300, temperature=0,
            messages=[{"role": "user", "content": "Yalnızca 'Bağlantı başarılı.' yaz."}],
        )
        sure = round((time.perf_counter() - t0) * 1000)
        yanit = ham.parse()
        u = yanit.usage
        icerik = (yanit.choices[0].message.content or "").strip()
        detay = getattr(u, "completion_tokens_details", None) if u else None
        akil = getattr(detay, "reasoning_tokens", None)
        print(f"   Sohbet: '{icerik}' · {sure} ms · girdi {u.prompt_tokens if u else '?'} / "
              f"çıktı {u.completion_tokens if u else '?'} token"
              + (f" (akıl yürütme {akil})" if akil else "")
              + f" · bitiş: {yanit.choices[0].finish_reason}")
        limitler = {k: v for k, v in ham.headers.items() if k.lower().startswith("x-ratelimit")}
        if limitler:
            print("   Sağlayıcının bildirdiği limitler (yanıt başlıkları):")
            for k, v in sorted(limitler.items()):
                print(f"     {k}: {v}")
        else:
            print("   Yanıt başlıklarında limit bilgisi yok (Gemini için AI Studio → kota ekranına bakın).")
        if not icerik:
            print("   Sohbet BAŞARISIZ: model boş cevap döndürdü (token bütçesi akıl yürütmeye harcanmış olabilir).")
            return False
        return True
    except openai.OpenAIError as exc:
        print(f"   Sohbet BAŞARISIZ: {_hata(exc)}")
        return False


def kontrol_gomme(cfg: ProviderConfig) -> bool:
    """Gömme modelini tek kısa metinle dener (bir gerçek istek); hizmet hata verirse False döner."""
    print(f"\n== Gömme · {cfg.name} · model: {cfg.model}")
    try:
        t0 = time.perf_counter()
        yanit = _client(cfg).embeddings.create(model=cfg.model, input=["Türkçe akademik metin örneği."])
        print(f"   Vektör boyutu: {len(yanit.data[0].embedding)} · {round((time.perf_counter() - t0) * 1000)} ms")
        return True
    except openai.OpenAIError as exc:
        print(f"   Gömme BAŞARISIZ: {_hata(exc)}")
        return False


def main() -> int:
    p = argparse.ArgumentParser(description="Sağlayıcıları canlı doğrula (anahtar yazdırmaz).")
    p.add_argument("--modeller", action="store_true", help="Her sağlayıcının tüm model adlarını listele")
    a = p.parse_args()
    try:
        s = load_settings()
    except ConfigError as err:
        print(f"Yapılandırma hatası: {err}")
        return 2
    sonuclar = [kontrol_sohbet(s.primary, a.modeller)]
    if s.fallback:
        sonuclar.append(kontrol_sohbet(s.fallback, a.modeller))
    else:
        print("\n(İkincil sağlayıcı tanımlı değil.)")
    sonuclar.append(kontrol_gomme(s.embed))
    print("\nSONUÇ:", "tüm kontroller başarılı ✅" if all(sonuclar) else "bazı kontroller başarısız ❌")
    return 0 if all(sonuclar) else 1


if __name__ == "__main__":
    sys.exit(main())
