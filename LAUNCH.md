# Launch checklist

Target: public repo `display-update-watch` on the project's GitHub account, site on GitHub Pages
(`https://<account>.github.io/display-update-watch/`).

## Before the first push

- [x] `python3 -m duw.history && python3 -m duw.build && python3 -m unittest` green.
- [x] `data/snapshot.json` keeps no contact fields (`tests/` checks it).
- [x] No second pass needed: the data are declared numbers, not links.

## Publish

1. Create the public repo with the API (`POST /user/repos`), push `main`.
2. Pages: source **GitHub Actions** (`POST /repos/{owner}/{repo}/pages` with `build_type: workflow`).
3. First deploy: the push to `main` runs `pages.yml` (builds from committed data).
   `weekly.yml` runs on Mondays at 05:41 UTC.
4. `curl -sI https://<account>.github.io/display-update-watch/` returns 200; `about.html`,
   `search.html` and one brand page open.
5. Open the issues in `ISSUES.md` with the label `good first issue`.

## Repo settings

- Description: "Years of software updates and spare parts that TV and monitor makers declare in the EU product database (EPREL), by brand. Weekly."
- Topics: `right-to-repair`, `ecodesign`, `eprel`, `open-data`, `tv`, `monitor`, `eu`.
- Website: the Pages URL.

## Facts for posts (snapshot 2026-11-29)

- 37,937 display models from 1,143 brands in EPREL: 25,055 TVs, 10,568 monitors, 1,413 signage displays.
- Ecodesign floor (Regulation (EU) 2019/2021): 8 years of firmware/security updates, 7 years of spare parts.
- 21.1 % declare fewer than 8 years of updates and 9.4 % declare nothing; 17.4 % declare fewer than 7 years of parts.
- The big brands declare exactly the floor: Samsung (1,624 models), Hisense (1,918), TCL (1,802), Philips (1,468), Panasonic (1,322), Sony, Dell and Xiaomi, median 8 years of updates, almost none below.
- Budget TV brands declare 2 years of everything: Techwood (133 models), NABO (111), Horizon (92), Luxor, Tucson, GoGEN, all 100 % below.
- Odd cases: Grundig declares 7 years of software on 73 % of 688 TVs; MSI declares 3 years of spare parts on 240 of 241 monitors; EIZO declares 5 years on most monitors; Thomson and Akai leave the fields empty on ~68 % of their 2023–2025 sheets.
- The "guarantee" field is the maker's own commercial guarantee, not the legal one; Panasonic's median is 1 year, 4,743 sheets say 0.

Wording rule: say "declared in EPREL", with date and source. Never "breaks the law": the period
runs from the last unit sold, which EPREL does not show, and a low number may be a typo.
