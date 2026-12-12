"""Kaydedilmiş bir eval sonucunu GÜNCEL kurallarla, API çağrısı yapmadan yeniden puanlar (EVAL_PLAN §15).

- Kaynak sonuç dosyası DEĞİŞMEZ; yeni puanlar `<kaynak>_puanlama_v<sürüm>.json` (+ .md) dosyasına yazılır.
- Model cevabı (`cikti`) olduğu gibi kullanılır; yalnızca kurallar değişir. Hata durumları (ör. api_hatasi)
  cevap olmadığı için yeniden puanlanmaz, aynen taşınır.
- Otomatik puan ile insan incelemesi AYRI tutulur: insan incelemesi `--inceleme` dosyasından yalnızca okunur,
  otomatik sonucu hiçbir zaman değiştirmez.

Kullanım:
    python -m eval.yeniden_puanla eval/sonuclar/2026-12-12_gemini.json eval/sonuclar/2026-12-12_gemini_2.json \
        --inceleme eval/kalibrasyon/pilot_2026-12-12_inceleme.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from eval import calistir, puanlama

ROOT = calistir.ROOT


def rescore_file(path: Path, *, docs: dict | None = None, now=lambda: datetime.now(timezone.utc)) -> dict:
    data = puanlama.eval_set()
    cases = {c["id"]: c for c in data["vakalar"]}
    raw = path.read_bytes()
    old = json.loads(raw.decode("utf-8"))
    if docs is None:
        by_file = {d.filename: d for d in calistir.sample_documents()}
        docs = {code: by_file[info["dosya"]] for code, info in data["derlem"].items()}
    baglam = calistir.scoring_context(docs)
    old_ver = old["meta"]["eval_seti"]["surum"]
    rows = []
    for rec in old["vakalar"]:
        row = {"id": rec["id"], "kategori": rec["kategori"], f"durum_v{old_ver}": rec["durum"]}
        if "cikti" in rec:
            b = dict(baglam, girdiler=cases[rec["id"]].get("girdiler", []))
            score = puanlama.score_case(cases[rec["id"]], rec["cikti"], b)
            durum = score["durum"]
            if durum == "yanlis_cevap" and rec.get("kismi_hata_turleri"):
                # koşucuyla aynı ilke: zorunlu ölçüt bir çağrı hatası yüzünden sağlanmadıysa hata durumu korunur
                durum = rec["durum"]
            row.update(durum=durum, puan={"zorunlu": score["zorunlu"], "tam_puan": score["tam_puan"]})
            if score.get("insan_incelemesi"):
                row["insan_incelemesi"] = score["insan_incelemesi"]
        else:
            row.update(durum=rec["durum"], aciklama="Cevap yok (hata durumu); yeniden puanlanmadı.",
                       hata_turu=rec.get("hata_turu"))
        row["degisti"] = row["durum"] != rec["durum"]
        rows.append(row)
    return {
        "meta": {
            "tur": "yeniden_puanlama",
            "tarih_utc": now().isoformat(timespec="seconds"),
            "kaynak_dosya": path.name,
            "kaynak_sha256": hashlib.sha256(raw).hexdigest()[:16],
            "kaynak_kural_surumu": old_ver,
            "kural_surumu": data["surum"],
            "eval_seti_sha256": hashlib.sha256(puanlama.EVAL_PATH.read_bytes()).hexdigest()[:16],
            "git_commit": calistir._git_commit(),
            "api_istegi": 0,
            "saglayici": old["meta"]["saglayici"],
        },
        "ozet": calistir.summarize([{"id": r["id"], "kategori": r["kategori"], "durum": r["durum"],
                                     **({"insan_incelemesi": r["insan_incelemesi"]} if "insan_incelemesi" in r else {})}
                                    for r in rows]),
        "vakalar": rows,
    }


def comparison_table(results: list[dict], review: dict | None) -> str:
    """Eski / yeni otomatik puan ve (ayrı sütunda) insan incelemesi."""
    lines = ["| Kaynak dosya | Vaka | Otomatik v1.0 | Otomatik v1.1 | Değişti | İnsan incelemesi işareti | "
             "Elle inceleme (ayrı) |", "|---|---|---|---|---|---|---|"]
    rv = {(x["kaynak_dosya"], x["id"]): x for x in (review or {}).get("vakalar", [])}
    for res in results:
        old_key = f"durum_v{res['meta']['kaynak_kural_surumu']}"
        for r in res["vakalar"]:
            h = rv.get((res["meta"]["kaynak_dosya"], r["id"]))
            manual = f"{h['elle_degerlendirme']} ({h['inceleme_durumu']})" if h else "—"
            lines.append(f"| {res['meta']['kaynak_dosya']} | {r['id']} | {r[old_key]} | {r['durum']} | "
                         f"{'evet' if r['degisti'] else 'hayır'} | {', '.join(r.get('insan_incelemesi', [])) or '—'} | "
                         f"{manual} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m eval.yeniden_puanla", description=__doc__.splitlines()[0])
    p.add_argument("dosyalar", nargs="+", type=Path)
    p.add_argument("--inceleme", type=Path, help="Ayrı tutulan elle inceleme kaydı (yalnızca okunur)")
    args = p.parse_args(argv)
    ver = puanlama.eval_set()["surum"]
    review = json.loads(args.inceleme.read_text(encoding="utf-8")) if args.inceleme else None
    results = []
    for path in args.dosyalar:
        if "_puanlama_v" in path.stem:
            print(f"Atlandı (zaten yeniden puanlama dosyası): {path}", file=sys.stderr)
            continue
        res = puanlama.sanitize(rescore_file(path))
        out = path.with_name(f"{path.stem}_puanlama_v{ver}.json")
        if out.exists():
            print(f"Durduruldu: {out.name} zaten var; üzerine yazılmaz.", file=sys.stderr)
            return 2
        out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(
            f"# Yeniden puanlama — {res['meta']['kaynak_dosya']} — kural {ver} (API isteği: 0)\n\n"
            + comparison_table([res], review), encoding="utf-8")
        results.append(res)
        print(f"Yazıldı: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    table = comparison_table(results, review)
    print(table)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
