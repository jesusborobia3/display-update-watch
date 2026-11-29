"""Histórico semanal: un resumen pequeño por semana ISO en data/history/.

    python3 -m duw.history [snapshot] [carpeta]

Cada archivo se llama AAAA-Www.json (semana ISO de la fecha de la instantánea) y
guarda los totales por tipo de pantalla y unas pocas cifras de cada marca con
MIN_MODELS_RANKED modelos o más. Si se vuelve a ejecutar en la misma semana, se
sobrescribe. Unos 15 kB por semana.
"""
import json
import os
import re
import sys
from datetime import datetime

from .aggregate import by_brand, totals

MIN_MODELS_RANKED = 20
FIELDS = ("models", "sw_below_pct", "sw_missing_pct", "parts_below_pct", "sw_median", "parts_median")
WEEK_RE = re.compile(r"^(\d{4})-W(\d{2})\.json$")


def iso_week(ts):
    """'2026-11-29T…' → '2026-W48'."""
    d = datetime.fromisoformat(ts.replace("Z", "+00:00")[:25]).date()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def summarize(records, fetched_at):
    t = totals(records)
    brands = {b["brand_key"]: {k: b[k] for k in FIELDS}
              for b in by_brand(records, min_models=MIN_MODELS_RANKED)}
    return {"week": iso_week(fetched_at), "fetched_at": fetched_at,
            "totals": {kind: {k: v[k] for k in FIELDS} for kind, v in t.items()}, "brands": brands}


def record(snapshot_path, history_dir):
    with open(snapshot_path, encoding="utf-8") as f:
        snap = json.load(f)
    s = summarize(snap["records"], snap["fetched_at"])
    os.makedirs(history_dir, exist_ok=True)
    path = os.path.join(history_dir, s["week"] + ".json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, path)
    return path


def load_history(history_dir):
    """Lista de resúmenes ordenada por semana; ignora archivos con otro nombre."""
    if not history_dir or not os.path.isdir(history_dir):
        return []
    out = []
    for n in sorted(n for n in os.listdir(history_dir) if WEEK_RE.match(n)):
        with open(os.path.join(history_dir, n), encoding="utf-8") as f:
            out.append(json.load(f))
    return out


def changes(history, field="sw_below_pct", min_change=1.0):
    """Marcas cuyo valor cambió al menos min_change puntos entre las dos últimas semanas.

    Devuelve [(brand_key, antes, ahora)], de la que más baja (mejora) a la que más sube.
    Las marcas que aparecen o desaparecen no cuentan: no hay con qué comparar.
    """
    if len(history) < 2:
        return []
    prev, cur = history[-2].get("brands", {}), history[-1].get("brands", {})
    out = []
    for k, v in cur.items():
        a, b = (prev.get(k) or {}).get(field), v.get(field)
        if a is not None and b is not None and abs(b - a) >= min_change:
            out.append((k, a, b))
    out.sort(key=lambda x: (x[2] - x[1], x[0]))
    return out


if __name__ == "__main__":
    snap = sys.argv[1] if len(sys.argv) > 1 else "data/snapshot.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "data/history"
    print("history:", record(snap, out))
