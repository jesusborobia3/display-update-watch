"""Agrega por marca y tipo de pantalla.

Por grupo: models, declared_pct (declara años de software), sw_below_pct y
parts_below_pct (% de los modelos por debajo del mínimo, sobre el total),
missing_pct y la mediana de años declarados.
Orden: sw_below_pct (desc), parts_below_pct (desc), models (desc).
"""
from collections import defaultdict
from statistics import median


def _pct(a, n):
    return round(100.0 * a / n, 1) if n else 0.0


def _median(xs):
    xs = [x for x in xs if x is not None]
    return round(median(xs), 1) if xs else None


def same_value_share(recs):
    """Solo años declarados: dos estimaciones redondeadas pueden coincidir."""
    count = 0
    for rec in recs:
        values = [rec["durations"][k] for k in ("software", "parts", "support", "guarantee")]
        if all(v["source"] == "years" for v in values) and len({v["years"] for v in values}) == 1:
            count += 1
    return count, _pct(count, len(recs))


def summarize(recs):
    n = len(recs)
    sw = [r["durations"]["software"]["years"] for r in recs]
    pa = [r["durations"]["parts"]["years"] for r in recs]
    return {
        "models": n,
        "declared_pct": _pct(sum(x is not None for x in sw), n),
        "sw_below_pct": _pct(sum(r["software_status"] == "below" for r in recs), n),
        "sw_missing_pct": _pct(sum(r["software_status"] == "missing" for r in recs), n),
        "parts_below_pct": _pct(sum(r["parts_status"] == "below" for r in recs), n),
        "sw_median": _median(sw),
        "parts_median": _median(pa),
        "guarantee_median": _median([r["durations"]["guarantee"]["years"] for r in recs]),
    }


def by_brand(records, kind=None, min_models=1):
    groups = defaultdict(list)
    names = defaultdict(lambda: defaultdict(int))
    for r in records:
        if kind and r["kind"] != kind:
            continue
        groups[r["brand_key"]].append(r)
        names[r["brand_key"]][r["brand"]] += 1
    rows = []
    for k, recs in groups.items():
        if len(recs) < min_models:
            continue
        row = {"brand_key": k, "brand": max(names[k].items(), key=lambda kv: (kv[1], kv[0]))[0]}
        row.update(summarize(recs))
        rows.append(row)
    rows.sort(key=lambda b: (-b["sw_below_pct"], -b["parts_below_pct"], -b["models"], b["brand_key"]))
    return rows


def totals(records):
    out = {"all": summarize(records)}
    for kind in ("tv", "monitor", "signage", "other"):
        sub = [r for r in records if r["kind"] == kind]
        if sub:
            out[kind] = summarize(sub)
    return out
