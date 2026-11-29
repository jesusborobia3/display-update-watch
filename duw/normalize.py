"""Normaliza las fichas de pantallas de EPREL (Reglamento (UE) 2019/2013).

La ficha de información del producto pide cuatro datos de durabilidad:
años mínimos de actualizaciones de software y firmware, de recambios, de
soporte del producto y de garantía. Se comparan con el mínimo del ecodiseño
(Reglamento (UE) 2019/2021, anexo II): 8 años de firmware y parches de
seguridad y 7 de recambios, contados desde la última unidad comercializada.

Aquí solo se describe lo que el fabricante declaró; no se afirma ningún
incumplimiento (un «1» puede ser un error al rellenar la ficha).

El campo de garantía es la garantía comercial que ofrece el fabricante (muchos
ponen 0), no la garantía legal de dos años, que da el vendedor de todos modos.
Por eso no se compara con ningún mínimo.
"""
from .brands import brand_key

YEAR = 365.25 * 86400
SW_MIN = 8
PARTS_MIN = 7

# campo corto -> (campo en años, campo con fecha)
DURATION_FIELDS = {
    "software": ("minAvailabilitySoftwareUpdatesYears", "minAvailabilitySoftwareUpdatesTS"),
    "parts": ("minAvailabilitySparePartsYears", "minAvailabilitySparePartsTS"),
    "support": ("minGuaranteedSupportYears", "minGuaranteedSupportTS"),
    "guarantee": ("minGuaranteedGuarantee", None),
}

# Solo estos campos salen de la ficha original. Nada de contactDetails ni
# organisation (pueden contener nombres, teléfonos y correos de personas).
KEEP = {
    "eprelRegistrationNumber": "eprel_id",
    "productModelCoreId": "core_id",
    "versionNumber": "version",
    "supplierOrTrademark": "brand",
    "modelIdentifier": "model",
    "category": "category",
    "diagonalInch": "diagonal_in",
    "energyClass": "energy_class",
    "onMarketStartDateTS": "on_market_ts",
}

RAW_FIELDS = sorted(set(KEEP) | {f for pair in DURATION_FIELDS.values() for f in pair if f}
                    | {"status", "blocked"})

CATEGORIES = {"TELEVISION": "tv", "MONITOR": "monitor", "SIGNAGE": "signage"}


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f >= 0 else None


def duration(h, years_field, ts_field):
    """Devuelve {"years": float|None, "source": "years"|"date"|None}.

    Si solo hay fecha, los años se calculan desde la fecha de comercialización
    (aproximado: la norma cuenta desde la última unidad)."""
    y = _num(h.get(years_field))
    if y is not None:
        return {"years": y, "source": "years"}
    ts = _num(h.get(ts_field)) if ts_field else None
    start = _num(h.get("onMarketStartDateTS"))
    if ts and start and ts > start:
        return {"years": round((ts - start) / YEAR, 1), "source": "date"}
    return {"years": None, "source": None}


def status(years, minimum):
    if years is None:
        return "missing"
    return "below" if years < minimum else "meets"


def normalize(hits):
    """Una fila por modelo (productModelCoreId), la versión más alta publicada."""
    best = {}
    for h in hits:
        if h.get("status") not in (None, "PUBLISHED") or h.get("blocked"):
            continue
        key = h.get("productModelCoreId") or h.get("eprelRegistrationNumber")
        if key in best and (best[key].get("versionNumber") or 0) >= (h.get("versionNumber") or 0):
            continue
        best[key] = h
    out = []
    for h in best.values():
        rec = {new: h.get(old) for old, new in KEEP.items()}
        rec["eprel_id"] = str(rec["eprel_id"]) if rec["eprel_id"] is not None else None
        rec["brand"] = (rec["brand"] or "").strip()
        rec["brand_key"] = brand_key(rec["brand"])
        rec["kind"] = CATEGORIES.get(rec["category"], "other")
        rec["durations"] = {k: duration(h, *f) for k, f in DURATION_FIELDS.items()}
        d = rec["durations"]
        rec["software_status"] = status(d["software"]["years"], SW_MIN)
        rec["parts_status"] = status(d["parts"]["years"], PARTS_MIN)
        out.append(rec)
    out.sort(key=lambda r: (r["brand_key"], r["model"] or "", r["eprel_id"] or ""))
    return out
