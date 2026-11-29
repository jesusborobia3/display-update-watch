# display-update-watch

How many years of software updates and spare parts do TV and monitor makers promise in the EU? Every TV, monitor and signage display sold in the EU has an entry in **EPREL**, the EU energy label database. Its product information sheet (Regulation (EU) 2019/2013) states the minimum years of:

- software and firmware updates,
- spare parts,
- product support,
- the manufacturer's own guarantee (shown, not compared: the seller's 2-year legal guarantee applies anyway).

The ecodesign rules for displays (Regulation (EU) 2019/2021, Annex II) set a floor of **8 years** of firmware and security updates and **7 years** of spare parts, counted from the last unit placed on the market. This project downloads every display sheet once a week and ranks brands by what they declare.

It only reports what manufacturers declared. It does not say anyone breaks the law: a "1" may be a typo in the sheet, and the legal period runs from the last unit sold, which EPREL does not show.

## Status

Download, normalisation, per-brand ranking and a static site (ranking with TV / monitor / signage tabs, one page per brand with every model, model search, method page, `data/brands.json` and `data/models.json`). Every Monday `weekly.yml` downloads EPREL again, saves a small summary of the week in `data/history/` and republishes; `pages.yml` republishes on every push. A download with fewer than 80% of the previous models does not overwrite the snapshot.

## Use

```sh
python3 -m duw.fetch data/snapshot.json   # ~400 pages, about 10 minutes
python3 -m duw.summary data/snapshot.json
python3 -m duw.history                    # adds this week to data/history/
python3 -m duw.build                      # writes site/ (open site/index.html)
python3 -m unittest
```

No dependencies beyond Python 3.10+. The snapshot keeps only the fields used by the ranking, never contact details.

The generated ranking and method pages link to `site/data/brands.csv` for a
spreadsheet-friendly download. It contains the same brand summaries as
`site/data/brands.json`, with a `kind` column: `all` for combined displays, then
`tv`, `monitor` and `signage` for each category. Missing medians are empty cells;
brand names are UTF-8 and quoted as CSV when needed.

## Data

EPREL, © European Union, reused under the Commission's reuse policy (Decision 2011/833/EU). Code: MIT.
