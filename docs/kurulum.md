# Kurulum ayrıntıları

> Kısa kurulum: [README](../README.md#kurulum-ve-çalıştırma). Bu belge `uv` seçeneğini ve ölçülen süreleri içerir.

Gereken: Windows/macOS/Linux, Python 3.12, kendi Google AI Studio (Gemini) ve isteğe bağlı Groq API anahtarı.

## Windows (PowerShell)

```powershell
git clone https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016.git
cd researchpilot-kostu-230502016
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env   # ardından .env içine kendi API anahtarlarınızı yazın
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\streamlit.exe run app.py
```

## macOS / Linux

Bu komutlar yerel bir Mac veya Linux bilgisayarda denenmedi; CI testleri Ubuntu'da çalışır.

```bash
git clone https://github.com/sektor-kampuste-git/researchpilot-kostu-230502016.git
cd researchpilot-kostu-230502016
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
cp .env.example .env   # ardından .env içine kendi API anahtarlarınızı yazın
.venv/bin/python -m pytest -q
.venv/bin/streamlit run app.py
```

## İsteğe bağlı: `uv` ile kurulum

[`uv`](https://docs.astral.sh/uv/), aynı `requirements.txt` dosyasını ve aynı sürümleri kuran alternatif bir araçtır. Yukarıdaki `pip install` satırının yerine (Windows):

```powershell
.venv\Scripts\python.exe -m pip install uv
.venv\Scripts\python.exe -m uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

macOS / Linux'ta yolu `.venv/bin/python` olarak yazın. Bu komutlar yalnız uygulama paketlerini kurar; testler için dosya adını `requirements-dev.txt` yapın.

## Ölçülen kurulum süreleri

23 Aralık 2026, aynı Windows bilgisayar, boş önbellek.

| Yöntem | Paket kurulumu | `uv` indirme | Toplam |
|---|---:|---:|---:|
| `pip` (tek ölçüm) | 305 sn (sanal ortam dahil) | — | 305 sn |
| `uv`, 1. ölçüm | 166 sn (sanal ortam dahil) | yaklaşık 30 sn | yaklaşık 196 sn |
| `uv`, 2. ölçüm | 257 sn | 88 sn (sanal ortam dahil) | 345 sn |

Süreyi asıl belirleyen, yaklaşık 100 MB'lık indirmenin hızıdır; ölçümler farklı anlarda yapıldı. Bu yüzden **`uv` her zaman daha hızlı değildir ve 5 dakikanın altı garanti edilemez.** Paketler önbellekteyken `uv` 2 saniyede, paketler inmişken `pip` 40 saniyede kurdu. Uygulamanın açılması 2 saniye sürer. `git clone` ve API anahtarı alma süresi dahil değildir. `pip` ile test paketleri ve tüm testler birlikte 425 saniye sürdü.

Uygulama tarayıcıda `http://localhost:8501` adresinde açılır. Değişkenlerin açıklaması [`.env.example`](../.env.example) dosyasındadır. API anahtarları yalnızca yerel `.env` dosyasında tutulur ve bu dosya repoya eklenmez.
