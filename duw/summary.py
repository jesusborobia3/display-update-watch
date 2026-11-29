"""Imprime el resumen del snapshot: totales por tipo y las marcas peores y mejores."""
import json
import sys

from .aggregate import by_brand, totals


def main(path="data/snapshot.json", min_models=20, top=15):
    min_models, top = int(min_models), int(top)
    snap = json.load(open(path, encoding="utf-8"))
    recs = snap["records"]
    print(f"{len(recs)} modelos (de {snap['reported_size']} fichas), {snap['fetched_at']}")
    for k, t in totals(recs).items():
        print(f"{k:8} {t}")
    for kind in (None, "tv", "monitor"):
        rows = by_brand(recs, kind=kind, min_models=min_models)
        print(f"\n== {kind or 'todas'}: {len(rows)} marcas con >= {min_models} modelos")
        for r in rows[:top] + [None] + rows[-5:]:
            if r is None:
                print("   ...")
                continue
            print(f"{r['brand'][:28]:28} n={r['models']:5} sw<8={r['sw_below_pct']:5}% sin={r['sw_missing_pct']:5}% "
                  f"piezas<7={r['parts_below_pct']:5}% med_sw={r['sw_median']} med_piezas={r['parts_median']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
