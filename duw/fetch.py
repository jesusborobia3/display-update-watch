"""Descarga las fichas de pantallas (Reglamento (UE) 2019/2013) de EPREL.

Guarda una instantánea normalizada en data/snapshot.json, SIN datos de contacto:
solo los campos que usa el ranking.
"""
import json
import sys
import time
import urllib.request

from .normalize import RAW_FIELDS, normalize

GROUP = "electronicdisplays"
LIST_URL = f"https://eprel.ec.europa.eu/api/products/{GROUP}?_page={{page}}&_limit=100"
HEADERS = {
    # El listado público devuelve 403 sin Referer: es la cabecera que envía la web.
    "Referer": f"https://eprel.ec.europa.eu/screen/product/{GROUP}",
    "Accept": "application/json",
    "User-Agent": "display-update-watch/0.1 (+open data ranking)",
}


def fetch_all(pause=1.0, max_pages=600, opener=urllib.request.urlopen):
    hits, size = [], None
    for page in range(1, max_pages + 1):
        req = urllib.request.Request(LIST_URL.format(page=page), headers=HEADERS)
        with opener(req, timeout=60) as r:
            data = json.load(r)
        size = data.get("size")
        if not data.get("hits"):
            break
        # Solo los campos que usa el ranking: así no se guardan datos de contacto
        # y la memoria no se dispara con las ~38.000 fichas.
        hits.extend({k: h.get(k) for k in RAW_FIELDS} for h in data["hits"])
        time.sleep(pause)
    return size, hits


def main(out="data/snapshot.json"):
    size, hits = fetch_all()
    records = normalize(hits)
    snap = {
        "source": "EPREL, https://eprel.ec.europa.eu/",
        "regulation": "EU 2019/2013",
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "reported_size": size,
        "raw_hits": len(hits),
        "records": records,
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print(f"{len(hits)} fichas bajadas de {size}; {len(records)} modelos tras deduplicar -> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
