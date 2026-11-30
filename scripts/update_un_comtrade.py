#!/usr/bin/env python3
"""Refresh calendar-year India import values, net weights and unit values.

Uses UN Comtrade public preview API (no key; limited preview). This is distinct
from the FY2025 IEEFA trade snapshot and from World Bank global benchmarks.
Unit value = primary trade value / reported net weight, converted to USD/metric t.
If the API has no record or no usable weight, the prior observation is preserved
and the product is marked retained/unavailable rather than inventing a value.
"""
from __future__ import annotations
import json, time
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "data" / "dashboard-data.json"
BASE = "https://comtradeapi.un.org/public/v1/preview/C/A/HS"
HEADERS = {"User-Agent": "IndiaBatteryCapstoneDashboard/1.1 (UN Comtrade public preview)"}
REPORTER_INDIA = "356"
WORLD = "0"
IMPORTS = "M"


def fetch_one(session, hs, year):
    params = {"reporterCode": REPORTER_INDIA, "partnerCode": WORLD, "period": str(year), "cmdCode": str(hs), "flowCode": IMPORTS}
    last = None
    for attempt in range(4):
        try:
            resp = session.get(BASE, params=params, headers=HEADERS, timeout=45)
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1)); continue
            resp.raise_for_status()
            payload = resp.json()
            if payload.get("error"):
                raise RuntimeError(payload["error"])
            rows = payload.get("data", [])
            # Partner World normally returns one aggregate row. If preview returns
            # partner detail, prefer the aggregate World row and never sum it twice.
            rows = [r for r in rows if str(r.get("partnerCode")) == WORLD or r.get("partnerDesc", "").lower() == "world"] or rows
            if not rows:
                return None
            row = rows[0]
            value = row.get("primaryValue")
            kg = row.get("netWgt")
            if (kg is None or float(kg or 0) <= 0) and row.get("qty") is not None:
                unit = str(row.get("qtyUnitAbbr") or row.get("qtyUnit") or "").strip().lower()
                if unit in {"kg", "kilogram", "kilograms"}:
                    kg = row.get("qty")
            if value is None or kg is None or float(kg) <= 0:
                return {"year": int(year), "valueUSD": value, "netWeightKg": kg, "unitValueUSDPerTonne": None,
                        "classification": row.get("classificationCode"), "status": "reported value/weight incomplete", "cmdCode": str(hs)}
            value = float(value); kg = float(kg)
            return {"year": int(year), "valueUSD": round(value, 2), "netWeightKg": round(kg, 3),
                    "netWeightTonnes": round(kg / 1000, 6), "unitValueUSDPerTonne": round(value / (kg / 1000), 2),
                    "classification": row.get("classificationCode"), "cmdCode": str(hs),
                    "cmdDescription": row.get("cmdDesc"), "status": "updated from UN Comtrade public preview"}
        except Exception as exc:
            last = exc
            time.sleep(1.0 * (attempt + 1))
    raise RuntimeError(f"UN Comtrade query failed for HS {hs}, {year}: {last}")


def main():
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    product_rows = data.get("products", [])
    saved = data.setdefault("indiaImportUnitValues", {})
    session = requests.Session()
    current_year = datetime.now(timezone.utc).year
    years = list(range(max(2019, current_year - 4), current_year)) # latest completed calendar years
    updated, retained, errors = [], [], []
    for product in product_rows:
        key = product["key"]
        hs = str(product.get("hs", ""))
        if not hs:
            retained.append(key); continue
        observations = saved.setdefault(key, {"product": product.get("product"), "hs": hs, "observations": [], "source": "UN Comtrade", "unit": "USD per metric tonne", "status": "no refresh yet"})
        by_year = {int(o["year"]): o for o in observations.get("observations", []) if o.get("year") is not None}
        got = 0
        for year in years:
            try:
                result = fetch_one(session, hs, year)
                time.sleep(0.35)
                if result and result.get("unitValueUSDPerTonne") is not None:
                    by_year[year] = result; got += 1
            except Exception as exc:
                errors.append(f"{key} {year}: {exc}")
        if got:
            observations["observations"] = [by_year[y] for y in sorted(by_year)]
            observations["status"] = "updated; calendar-year import unit values"
            observations["updatedAt"] = datetime.now(timezone.utc).isoformat()
            observations["sourceUrl"] = "https://comtradeapi.un.org/en/api-docs"
            updated.append(key)
        else:
            observations["status"] = "retained prior data or unavailable; no usable new Comtrade weight/value"
            retained.append(key)
    data["indiaTradeUpdateStatus"] = {
        "provider": "UN Comtrade public preview API", "updatedProducts": updated,
        "retainedProducts": retained, "calendarYearsChecked": years,
        "checkedAt": datetime.now(timezone.utc).isoformat(), "errors": errors[:30],
        "note": "Calendar-year imports (not India's FY). Unit value = reported trade value / reported net weight; USD/t. Not a market quote, delivered price, or battery-grade price. Public preview is limited and may not return complete records."
    }
    data["indiaTradeSourceUrl"] = "https://comtradeapi.un.org/en/api-docs"
    JSON_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print("UN Comtrade updated product forms:", updated)
    print("Retained/unavailable product forms:", retained)
    if errors:
        print("Some query errors (non-fatal):", errors[:10])

if __name__ == "__main__":
    main()
