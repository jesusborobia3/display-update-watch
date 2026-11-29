# Good first issues (to open at launch)

## 1. Add a CSV download

`site/data/brands.json` exists. Write `site/data/brands.csv` with the same columns (one row per
brand and display type) and link it from the ranking pages and from `about.html`.

## 2. Review the brand alias table

Some makers appear under several names (`LUXOR` and `LUXOR (V.UK)`, legal names, different
casing). Look through the brand list for pairs that are the same maker and add them to the alias
table with a source: the maker's site or the EPREL supplier name. Brands that are sold separately
stay apart.

## 3. Flag sheets where every field has the same number

Many budget TVs put the same value (often 2) in software, parts, support and guarantee, which
looks like the guarantee copied into every field. Count those sheets per brand in
`duw/aggregate.py` and show the share on the brand page as "same value in all fields".

## 4. Translate the site (start with German, French or Spanish)

All strings are in `duw/build.py`. Move them into a small dict per language and build
`site/<lang>/`. Keep the "declared in EPREL" wording as it is.

## 5. Filter the search by screen size

`data/models.json` feeds `search.js`. Add the diagonal (`diagonal_in`, already in
`data/snapshot.json`) to that export and a size filter in `search.html`.

## 6. Add a "changed this week" list per model

`data/history/` keeps a weekly summary per brand. Keep the previous week's per-model years too
(only for models whose numbers changed, to stay small) and list them on `index.html`.
