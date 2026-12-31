"""Genera la web estática en site/ a partir de data/snapshot.json.

    python3 -m duw.build [snapshot] [salida] [histórico]

Sin dependencias. Las tablas van en el HTML (se leen sin JavaScript); sort.js
añade la ordenación y search.js el buscador por modelo, que carga
data/models.json solo en search.html.
"""
import csv
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from html import escape

from .aggregate import by_brand, same_value_share, totals
from .history import changes, load_history
from .normalize import PARTS_MIN, SW_MIN

EPREL_SHEET = "https://eprel.ec.europa.eu/screen/product/electronicdisplays/{}"
MIN_MODELS_RANKED = 20
KINDS = (("all", "All displays", "index.html"), ("tv", "TVs", "tv.html"),
         ("monitor", "Monitors", "monitor.html"), ("signage", "Signage", "signage.html"))
KIND_LABEL = {"tv": "TV", "monitor": "monitor", "signage": "signage", "other": "other"}
BRAND_CSV_COLUMNS = ("kind", "brand_key", "brand", "models", "declared_pct", "sw_below_pct",
                     "sw_missing_pct", "parts_below_pct", "sw_median", "parts_median", "guarantee_median")
# tramos de años de software declarados (límite superior incluido)
BUCKETS = (("≤ 2", 0, 2), ("3–4", 2, 4), ("5–7", 4, 7.99), ("8", 7.99, 8), ("9 or more", 8, 1e9))
HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")


def e(x):
    return escape("" if x is None else str(x), quote=True)


def _pct(x):
    return "–" if x is None else f"{x}%"


def _yrs(x):
    if x is None:
        return "–"
    return str(int(x)) if float(x).is_integer() else f"{x}"


def file_key(brand_key):
    return brand_key or "unnamed"


def distribution(records, field="software"):
    """Cuántos modelos caen en cada tramo de años declarados, más los que no declaran."""
    counts = {label: 0 for label, _, _ in BUCKETS}
    missing = 0
    for r in records:
        y = r["durations"][field]["years"]
        if y is None:
            missing += 1
            continue
        for label, lo, hi in BUCKETS:
            if (lo < y <= hi) or (lo == 0 and y <= hi):
                counts[label] += 1
                break
    n = len(records) or 1
    rows = [(label, c, round(100.0 * c / n, 1)) for label, c in counts.items()]
    rows.append(("not declared", missing, round(100.0 * missing / n, 1)))
    return rows


def page(title, body, root="", active=None, extra_js=""):
    tabs = " ".join(f'<a href="{root}{href}"{" class=on" if k == active else ""}>{e(label)}</a>'
                    for k, label, href in KINDS)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · DisplayUpdateWatch</title>
<meta name="description" content="How many years of software updates and spare parts each TV and monitor brand declares in the EU energy label database (EPREL), compared with the ecodesign minimum.">
<link rel="stylesheet" href="{root}style.css">
</head><body>
<header><a class="home" href="{root}index.html">DisplayUpdateWatch</a>
<nav>{tabs} <a href="{root}search.html">Search a model</a> <a href="{root}about.html">Method</a> <a href="{root}data/brands.json">JSON</a> <a href="{root}data/brands.csv" download>CSV</a></nav></header>
<main>
{body}
</main>
<footer>Data: <a href="https://eprel.ec.europa.eu/">EPREL</a>, © European Union. This site only reports what manufacturers declared; it does not say that anyone breaks the law. Code: MIT.</footer>
<script src="{root}sort.js"></script>{extra_js}
<script data-goatcounter="https://jesusbs14.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>
</body></html>
"""


def brand_table(rows, root=""):
    head = ("<tr><th>Brand</th><th data-type=num>Models</th>"
            f"<th data-type=num title=\"Share of models that declare fewer than {SW_MIN} years of software and firmware updates\">Software &lt; {SW_MIN} y</th>"
            "<th data-type=num title=\"Share of models with no software-update period in the sheet\">Software not declared</th>"
            f"<th data-type=num title=\"Share of models that declare fewer than {PARTS_MIN} years of spare parts\">Parts &lt; {PARTS_MIN} y</th>"
            "<th data-type=num title=\"Median years of software updates declared\">Median software</th>"
            "<th data-type=num title=\"Median years of spare parts declared\">Median parts</th>"
            "<th data-type=num title=\"Median years of the manufacturer's own guarantee (the 2-year legal guarantee applies anyway)\">Median own guarantee</th></tr>")
    body = []
    for b in rows:
        cls = ' class="bad"' if b["sw_below_pct"] >= 50 else ""
        body.append(f'<tr{cls}><td><a href="{root}brand/{e(file_key(b["brand_key"]))}.html">{e(b["brand"] or "(no name)")}</a></td>'
                    f'<td>{b["models"]}</td><td>{_pct(b["sw_below_pct"])}</td><td>{_pct(b["sw_missing_pct"])}</td>'
                    f'<td>{_pct(b["parts_below_pct"])}</td>'
                    f'<td>{_yrs(b["sw_median"])}</td><td>{_yrs(b["parts_median"])}</td><td>{_yrs(b["guarantee_median"])}</td></tr>')
    return f'<table class="sortable"><thead>{head}</thead><tbody>{"".join(body)}</tbody></table>'


def dist_table(records):
    rows = "".join(f"<tr><td>{e(l)}</td><td>{c}</td><td>{p}%</td></tr>" for l, c, p in distribution(records))
    return ('<table class="dist"><thead><tr><th>Years of software updates declared</th><th>Models</th><th>Share</th></tr></thead>'
            f"<tbody>{rows}</tbody></table>")


LEAD = (f"<p class=\"lead\">Every TV, monitor and signage display sold in the EU has a product sheet in EPREL, the energy label database. "
        "The sheet states the minimum years of software updates, spare parts, product support and guarantee. "
        f"The ecodesign rules ask for at least <b>{SW_MIN} years</b> of firmware and security updates and <b>{PARTS_MIN} years</b> of spare parts, "
        "counted from the last unit placed on the market. This page ranks brands by what they declare, worst first.</p>")


def kind_page(records, kind, fetched_at):
    sub = records if kind == "all" else [r for r in records if r["kind"] == kind]
    t = totals(sub)["all"] if sub else None
    label = dict((k, l) for k, l, _ in KINDS)[kind]
    rows = by_brand(sub)
    ranked = [b for b in rows if b["models"] >= MIN_MODELS_RANKED]
    small = [b for b in rows if b["models"] < MIN_MODELS_RANKED]
    if not t:
        return page(label, f"<h1>{e(label)}</h1><p>No models.</p>", active=kind), rows
    stats = (f'<p class="stats"><b>{t["models"]}</b> models from <b>{len(rows)}</b> brands · '
             f'<b>{t["sw_below_pct"]}%</b> declare fewer than {SW_MIN} years of software updates · '
             f'<b>{t["sw_missing_pct"]}%</b> declare none · <b>{t["parts_below_pct"]}%</b> fewer than {PARTS_MIN} years of spare parts · snapshot {e(fetched_at[:10])}</p>')
    title = "TVs and monitors: years of updates and spare parts declared in the EU" if kind == "all" else f"{label}: years of updates and spare parts declared"
    body = (f"<h1>{e(title)}</h1>{LEAD if kind == 'all' else ''}{stats}{dist_table(sub)}"
            f"<h2>Brands with {MIN_MODELS_RANKED} or more models</h2>{brand_table(ranked)}"
            f"<details><summary>Brands with fewer than {MIN_MODELS_RANKED} models ({len(small)})</summary>{brand_table(small)}</details>"
            '<p class="note">Rows in red: half or more of the brand\'s models declare fewer than '
            f'{SW_MIN} years of software updates. Hover a column header for its definition. See <a href="about.html">Method</a>.</p>')
    return page(label, body, active=kind), rows


def _year(ts):
    try:
        return datetime.fromtimestamp(int(ts), timezone.utc).year
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _cell(d, minimum=None, status=None):
    y = d["years"]
    approx = "≈" if d.get("source") == "date" else ""
    if status == "missing" or (y is None and minimum is not None):
        return '<td class="miss">not declared</td>'
    cls = ' class="below"' if status == "below" else ""
    return f"<td{cls}>{approx}{_yrs(y)}</td>"


def brand_page(recs):
    b = by_brand(recs)[0]
    same, share = same_value_share(recs)
    rows = []
    for r in sorted(recs, key=lambda r: (r["kind"], r.get("model") or "")):
        d = r["durations"]
        model = e(r.get("model") or "(no model id)")
        link = f'<a href="{EPREL_SHEET.format(e(r["eprel_id"]))}" rel="nofollow noopener">{model}</a>' if r.get("eprel_id") else model
        rows.append(f"<tr><td>{link}</td><td>{e(KIND_LABEL.get(r['kind'], r['kind']))}</td>"
                    f"<td>{e(r.get('diagonal_in') or '–')}</td><td>{e(r.get('energy_class') or '–')}</td>"
                    f"<td>{e(_year(r.get('on_market_ts')) or '–')}</td>"
                    + _cell(d["software"], SW_MIN, r["software_status"]) + _cell(d["parts"], PARTS_MIN, r["parts_status"])
                    + _cell(d["support"]) + _cell(d["guarantee"]) + "</tr>")
    head = ("<tr><th>Model</th><th>Type</th><th data-type=num>Inches</th><th>Energy</th><th data-type=num>On market</th>"
            f"<th data-type=num>Software (min {SW_MIN})</th><th data-type=num>Parts (min {PARTS_MIN})</th>"
            f"<th data-type=num>Support</th><th data-type=num>Own guarantee</th></tr>")
    stats = (f'<p class="stats"><b>{b["models"]}</b> models · software &lt; {SW_MIN} y: {_pct(b["sw_below_pct"])} · '
             f'not declared: {_pct(b["sw_missing_pct"])} · parts &lt; {PARTS_MIN} y: {_pct(b["parts_below_pct"])} · '
             f'median software {_yrs(b["sw_median"])} y, parts {_yrs(b["parts_median"])} y · '
             f'same value in all fields: {_pct(share)} ({same}/{b["models"]})</p>')
    body = (f"<h1>{e(b['brand'] or '(no name)')}</h1>{stats}"
            "<p>The same-value count requires four identical declared durations in years, excluding estimates. Model names link to the official sheet. "
            "“≈” means the sheet gives an end date instead of years; the years are counted from the date the model went on the market.</p>"
            f'<table class="sortable"><thead>{head}</thead><tbody>{"".join(rows)}</tbody></table>')
    return page(b["brand"] or "(no name)", body, root="../")


# Give the size-aware page a fresh URL on clients with the old script cached.
SEARCH_SCRIPT = "search-v2.js"

SEARCH = """<h1>Search a model</h1>
<p>Type part of a model number or a brand (for example <code>55PUS</code> or <code>Techwood</code>), or enter an exact screen size. Up to 200 results.</p>
<p><input id="q" type="search" autocomplete="off" placeholder="Model or brand" aria-label="Model or brand">
<label>Screen size (inches) <input id="size" type="number" min="0" step="any"></label> <span id="n" class="note"></span></p>
<table><thead><tr><th>Brand</th><th>Model</th><th>Type</th><th>Inches</th><th>Software</th><th>Parts</th><th>Support</th><th>Own guarantee</th></tr></thead>
<tbody id="r"></tbody></table>
<noscript><p>The search needs JavaScript. Without it, use the brand pages or download <a href="data/models.json">data/models.json</a>.</p></noscript>"""


ABOUT = f"""<h1>Method</h1>
<p>The script downloads every public EPREL sheet in the product group <code>electronicdisplays</code>
(Regulation (EU) 2019/2013), keeps the latest published version of each model and reads four fields of the product information sheet:
<code>minAvailabilitySoftwareUpdatesYears</code>, <code>minAvailabilitySparePartsYears</code>, <code>minGuaranteedSupportYears</code>
and <code>minGuaranteedGuarantee</code>, plus the brand, model, category, diagonal, energy class and the date it went on the market.</p>
<p>When a sheet gives an end date instead of a number of years, the years are counted from the date the model went on the market
and shown with “≈”. That is about 0.2% of models.</p>
<h2>What it is compared with</h2>
<ul>
<li><b>Software &lt; {SW_MIN} y</b>: Regulation (EU) 2019/2021, Annex II, asks for firmware and security updates for at least eight years
after the last unit of a model is placed on the market.</li>
<li><b>Parts &lt; {PARTS_MIN} y</b>: the same annex asks for certain spare parts for at least seven years after the last unit.</li>
<li><b>Own guarantee</b> is shown but not compared with anything. The field holds the guarantee the manufacturer offers on its own
(thousands of sheets say 0). The seller's two-year legal guarantee (Directive (EU) 2019/771) applies either way.</li>
</ul>
<p>The legal period runs from the <i>last</i> unit placed on the market, which EPREL does not show. A sheet that says “2” may be a typo,
or a manufacturer may count differently. This project reports what was declared and does not say that any company breaks the law.</p>
<p>Brands with fewer than {MIN_MODELS_RANKED} models are listed in a collapsed table. Brand names typed differently in EPREL are merged
with a short reviewed list in <code>duw/brands.py</code>.</p>
<p>EPREL sheets include the contact details of the person who registered them. This project never stores them.</p>
<h2 id="source">Source and reuse</h2>
<p>Data: <a href="https://eprel.ec.europa.eu/">EPREL</a>, the European Product Registry for Energy Labelling, © European Union,
reused under <a href="https://commission.europa.eu/legal-notice_en">the Commission's reuse policy</a> (CC BY 4.0).
Changes made here: only the fields listed above are kept, brand names are merged and the figures are aggregated by brand.</p>
<p>As EPREL's public data disclaimer says, the information for each model “has been provided directly by the suppliers, who are solely responsible for its accuracy”,
and national market surveillance authorities enforce compliance. If you think a sheet is wrong, report it to
<a href="https://ec.europa.eu/docsroom/documents/48955">the competent national authority</a> (sector 23, “Eco-design and energy labelling”).</p>"""


HIST_COLS = (("models", "Models"), ("sw_below_pct", "Software < 8 y"), ("sw_missing_pct", "Software not declared"),
             ("parts_below_pct", "Parts < 7 y"))


def history_section(history, names=None):
    """Tabla semana a semana de los totales y marcas que cambiaron desde la semana anterior."""
    if not history:
        return ""
    names = names or {}
    head = "<tr><th>Week</th>" + "".join(f"<th data-type=num>{e(l)}</th>" for _, l in HIST_COLS) + "</tr>"
    rows = []
    for h in reversed(history):
        t = h.get("totals", {}).get("all", {})
        cells = [f"<td>{e(h['week'])}</td>"]
        for k, _ in HIST_COLS:
            v = t.get(k)
            cells.append(f"<td>{'–' if v is None else (v if k == 'models' else _pct(v))}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    ch = changes(history)
    if len(history) < 2:
        moves = '<p class="note">Changes per brand appear from the second week.</p>'
    elif not ch:
        moves = f'<p class="note">No brand moved by one point or more in “Software &lt; {SW_MIN} y” since last week.</p>'
    else:
        items = "".join(f'<li><a href="brand/{e(file_key(k))}.html">{e(names.get(k, k))}</a>: {_pct(a)} → {_pct(b)}</li>'
                        for k, a, b in ch)
        moves = f"<p>“Software &lt; {SW_MIN} y” moved since last week:</p><ul>{items}</ul>"
    return (f'<h2>Week by week</h2><table class="sortable"><thead>{head}</thead>'
            f'<tbody>{"".join(rows)}</tbody></table>{moves}')


def models_json(records):
    cols = ["brand", "model", "kind", "software", "parts", "support", "guarantee", "eprel_id", "brand_page", "diagonal_in"]
    rows = [[r["brand"], r.get("model"), r["kind"], r["durations"]["software"]["years"], r["durations"]["parts"]["years"],
             r["durations"]["support"]["years"], r["durations"]["guarantee"]["years"], r.get("eprel_id"),
             file_key(r["brand_key"]), r.get("diagonal_in")] for r in records]
    return {"columns": cols, "rows": rows}


def build(snapshot_path, out_dir, history_dir=None):
    with open(snapshot_path, encoding="utf-8") as f:
        snap = json.load(f)
    records = snap["records"]
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(os.path.join(out_dir, "brand"))
    os.makedirs(os.path.join(out_dir, "data"))

    def write(name, text):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            f.write(text)

    history = load_history(history_dir)
    per_kind = {}
    for kind, _, href in KINDS:
        html, rows = kind_page(records, kind, snap["fetched_at"])
        if kind == "all" and history:
            hist = history_section(history, {b["brand_key"]: b["brand"] for b in rows})
            html = html.replace('<p class="note">Rows in red', hist + '\n<p class="note">Rows in red', 1)
        write(href, html)
        per_kind[kind] = rows
    groups = {}
    for r in records:
        groups.setdefault(file_key(r["brand_key"]), []).append(r)
    for key, recs in groups.items():
        write(os.path.join("brand", f"{key}.html"), brand_page(recs))
    write("about.html", page("Method", ABOUT))
    write("search.html", page("Search", SEARCH, extra_js=f'\n<script src="{SEARCH_SCRIPT}"></script>'))
    data = {"fetched_at": snap["fetched_at"], "source": snap["source"], "regulation": snap.get("regulation"),
            "minimums_years": {"software": SW_MIN, "parts": PARTS_MIN},
            "totals": totals(records), "brands": per_kind,
            "history": [{"week": h["week"], "fetched_at": h.get("fetched_at"), "totals": h.get("totals", {})}
                        for h in history]}
    with open(os.path.join(out_dir, "data", "brands.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "data", "brands.csv"), "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=BRAND_CSV_COLUMNS)
        writer.writeheader()
        for kind, rows in per_kind.items():
            writer.writerows({"kind": kind, **row} for row in rows)
    with open(os.path.join(out_dir, "data", "models.json"), "w", encoding="utf-8") as f:
        json.dump(models_json(records), f, ensure_ascii=False, separators=(",", ":"))
    for name in ("style.css", "sort.js", "search.js"):
        shutil.copy(os.path.join(STATIC, name), out_dir)
    # Keep the unversioned URL available for older copies of search.html.
    shutil.copy(os.path.join(STATIC, "search.js"), os.path.join(out_dir, SEARCH_SCRIPT))
    return len(groups)


if __name__ == "__main__":
    snap = sys.argv[1] if len(sys.argv) > 1 else "data/snapshot.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "site"
    hist = sys.argv[3] if len(sys.argv) > 3 else "data/history"
    print(f"site/ built: {build(snap, out, hist)} brand pages")
