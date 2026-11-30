#!/usr/bin/env python3
"""Refresh only explicitly mapped World Bank Pink Sheet benchmark series.

Series are matched by normalized exact names/approved variants. Never use fuzzy
prefix/suffix matching for commodity prices: that can silently select an index,
sub-grade, or unrelated series. Unmatched materials retain their independently
sourced annual snapshot and are recorded in data quality metadata.
"""
from __future__ import annotations
import io, json, re
from datetime import datetime, timezone
from pathlib import Path
import requests
import pandas as pd
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "data" / "dashboard-data.json"
LANDING = "https://www.worldbank.org/en/research/commodity-markets"
HEADERS = {"User-Agent": "IndiaBatteryCapstoneDashboard/1.1 (data refresh; public source attribution)"}

# Exact label variants documented for Pink Sheet LME benchmark columns.
# Do not add Lithium, Cobalt, or Graphite here: those are not matching WB series.
WB_SERIES = {
    "Copper": {"labels": ["Copper", "Copper (LME)"], "series_description": "LME grade A copper cathodes/wire bars; global benchmark", "unit": "USD per metric tonne"},
    "Nickel": {"labels": ["Nickel", "Nickel (LME)"], "series_description": "LME high-grade nickel cathodes; global benchmark", "unit": "USD per metric tonne"},
    "Aluminium": {"labels": ["Aluminum", "Aluminium", "Aluminum (LME)", "Aluminium (LME)"], "series_description": "LME high-grade primary aluminum ingot; global benchmark", "unit": "USD per metric tonne"},
    "Lead": {"labels": ["Lead", "Lead (LME)"], "series_description": "LME refined lead; global benchmark", "unit": "USD per metric tonne"},
    "Tin": {"labels": ["Tin", "Tin (LME)"], "series_description": "LME refined tin; global benchmark", "unit": "USD per metric tonne"},
    "Zinc": {"labels": ["Zinc", "Zinc (LME)"], "series_description": "LME refined zinc; global benchmark", "unit": "USD per metric tonne"},
}


def norm(s) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s).lower())


def discover_workbook_url() -> str:
    r = requests.get(LANDING, headers=HEADERS, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    candidates = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        label = " ".join(a.get_text(" ", strip=True).lower().split())
        if "cmo-historical-data-monthly.xlsx" in href.lower() or ("historical" in label and "monthly" in label and ".xlsx" in href.lower()):
            if href.startswith("//"): href = "https:" + href
            elif href.startswith("/"): href = "https://www.worldbank.org" + href
            if href.startswith("https://thedocs.worldbank.org/"):
                candidates.append(href)
    if not candidates:
        raise RuntimeError("Could not discover the official World Bank monthly historical workbook.")
    return candidates[0]


def parse_monthly_prices(content: bytes) -> pd.DataFrame:
    # Parse rows by the period signature, not fixed header offsets.
    book = pd.ExcelFile(io.BytesIO(content), engine="openpyxl")
    if "Monthly Prices" not in book.sheet_names:
        raise RuntimeError("World Bank workbook has no 'Monthly Prices' sheet.")
    raw = pd.read_excel(book, sheet_name="Monthly Prices", header=None, engine="openpyxl")
    period_row = None
    for idx in range(min(len(raw), 50)):
        vals = raw.iloc[idx].astype(str).str.strip()
        if vals.str.match(r"^\d{4}M\d{2}$").any():
            period_row = idx
            break
    if period_row is None:
        raise RuntimeError("Could not locate monthly period row (expected YYYY Mmm format such as 1960M01).")
    # Column labels are immediately above the first period row in current workbook.
    header_row = max(0, period_row - 2)
    columns = [str(x).strip() for x in raw.iloc[header_row].tolist()]
    df = raw.iloc[period_row:].copy()
    df.columns = columns
    first = df.columns[0]
    df = df.rename(columns={first: "period"})
    df["period"] = df["period"].astype(str).str.strip()
    df = df[df["period"].str.match(r"^\d{4}M\d{2}$")].copy()
    df["year"] = df["period"].str[:4].astype(int)
    for col in df.columns:
        if col not in ("period", "year"):
            df[col] = pd.to_numeric(df[col], errors="coerce")
    # Validate only the exact expected series; workbook label variants are logged.
    if len(df) == 0:
        raise RuntimeError("Monthly Prices sheet parsed but contains no monthly observations.")
    return df


def find_exact_column(columns, accepted_labels):
    accepted = {norm(x) for x in accepted_labels}
    matches = [c for c in columns if norm(c) in accepted]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise RuntimeError(f"Ambiguous exact Pink Sheet series matches: {matches}")
    return None


def main():
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    url = discover_workbook_url()
    r = requests.get(url, headers=HEADERS, timeout=120)
    r.raise_for_status()
    df = parse_monthly_prices(r.content)
    year_map = data.setdefault("priceYearsByMaterial", {})
    source_map = data.setdefault("priceSourceByMaterial", {})
    notes = data.setdefault("priceNotes", {})
    updated, retained, matched_series = [], [], {}
    current_year = datetime.now(timezone.utc).year
    years_target = list(range(2023, current_year + 1))

    for material, spec in WB_SERIES.items():
        if material not in data.get("priceHistory", {}):
            continue
        col = find_exact_column(df.columns, spec["labels"])
        if col is None:
            retained.append(material)
            old = source_map.get(material, {})
            old.update({"status": "retained snapshot; exact Pink Sheet column not found", "automatic": False, "checkedAt": datetime.now(timezone.utc).isoformat()})
            source_map[material] = old
            continue
        annual = df.groupby("year")[col].mean()
        ys, vals = [], []
        for y in years_target:
            v = annual.get(y)
            if pd.notna(v) and float(v) > 0:
                ys.append(int(y)); vals.append(round(float(v), 4))
        if len(ys) < 3:
            retained.append(material)
            source_map[material] = {**source_map.get(material, {}), "status": "retained snapshot; fewer than 3 annual observations", "automatic": False}
            continue
        data["priceHistory"][material] = vals
        year_map[material] = ys
        matched_series[material] = str(col)
        source_map[material] = {
            "provider": "World Bank Pink Sheet", "series": str(col), "description": spec["series_description"],
            "unit": spec["unit"], "workbook": url, "frequency": "monthly; calendar-year mean of available months",
            "automatic": True, "status": "updated from official monthly workbook", "latestMonth": str(df["period"].max()),
            "latestYearIsYTD": ys[-1] == current_year, "checkedAt": datetime.now(timezone.utc).isoformat()
        }
        notes[material] = f"World Bank Pink Sheet '{col}' — {spec['series_description']}. Annual mean of available monthly observations, nominal USD per metric tonne. Latest calendar year is year-to-date if not all 12 months are published. This is a global benchmark, not an India import unit value or battery-grade chemical quote."
        updated.append(material)

    latest_period = str(df["period"].max())
    data["priceYearsByMaterial"] = year_map
    data["priceSourceByMaterial"] = source_map
    data["worldBankSourceUrl"] = url
    data["worldBankUpdatedAt"] = latest_period
    data["worldBankUpdateStatus"] = {
        "updatedMaterials": updated, "retainedSnapshotMaterials": retained,
        "matchedSeries": matched_series, "latestMonth": latest_period,
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "message": "Only exact approved Pink Sheet benchmark series are updated. Other material price snapshots are retained with source/status metadata."
    }
    data["dataAsOf"] = f"World Bank Pink Sheet through {latest_period}; other annual source snapshots identified separately"
    JSON_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("World Bank latest month:", latest_period)
    print("Updated exact series:", updated)
    print("Retained other price series:", retained)
    if not updated:
        print("WARNING: no approved exact World Bank series updated; prior benchmark snapshots retained. Workflow may continue to refresh UN Comtrade import unit values.")

if __name__ == "__main__":
    main()
