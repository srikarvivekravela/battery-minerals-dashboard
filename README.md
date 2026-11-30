# India Battery & Critical Minerals Dashboard — World Bank-connected build

This build keeps the dark dashboard and country/material cross-filter interactions and adds a scheduled data refresh pipeline for matching World Bank Pink Sheet commodity benchmarks.

## How the World Bank connection works

The browser reads the dashboard's local `data.json` feed on page load and every five minutes. A GitHub Actions workflow checks the official World Bank Commodity Markets page weekly, discovers its monthly historical workbook, and refreshes exact, approved LME benchmark series (copper, nickel, aluminium, lead, tin and zinc). It then rebuilds `data.json`; GitHub Pages can serve the refreshed file on the next page load.

This is a **scheduled data-feed connection**, not a direct browser scrape of the World Bank website. That avoids browser CORS issues and keeps the dashboard's source mapping auditable.

## Data boundaries

- World Bank prices are global benchmark series, not India-delivered prices or supplier-country prices.
- Lithium, cobalt and graphite remain separate USGS annual snapshots/proxies because the Pink Sheet does not provide directly matching series for them.
- FY2025 imports and supplier shares remain the IEEFA/UN Comtrade research snapshot. The World Bank workflow does not refresh that trade profile.
- The dashboard's country allocation uses FY2025 supplier shares and is an estimate, not an observed country-by-country annual time series.
- Calendar-year commodity prices and India financial-year trade data are different periods/bases.

## Run locally

Python 3.10+ is recommended.

```bash
pip install -r requirements.txt
python scripts/update_world_bank.py
python scripts/update_un_comtrade.py
python scripts/build_dashboard_data.py
python -m http.server 8000
```

Open `http://localhost:8000`. Use a local web server rather than opening `index.html` via `file://`, because the dashboard fetches `data.json`.

## Publish

Upload the package contents to a GitHub repository. In Settings → Pages, deploy `main` from the repository root. In Settings → Actions → General, allow workflow read/write access. Run the workflow once manually and inspect its logs before treating the refresh as validated. The scheduled workflow runs weekly; page data is fetched every five minutes while open.

## Sources

- World Bank Commodity Markets / Pink Sheet: https://www.worldbank.org/en/research/commodity-markets
- UN Comtrade: https://comtrade.un.org/en/api-docs
- USGS Mineral Commodity Summaries 2026: https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf
- FY2025 supplier/import snapshot: IEEFA source PDF is recorded in `data/dashboard-data.json`.
