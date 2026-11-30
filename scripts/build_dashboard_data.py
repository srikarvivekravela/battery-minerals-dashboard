#!/usr/bin/env python3
"""Build data.json consumed by the Capstone HTML dashboard.
Only matching World Bank annual benchmark series are refreshed; independently
sourced lithium/cobalt/graphite snapshots remain unchanged.
"""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
base=json.loads((ROOT/'data/base-dashboard-data.json').read_text(encoding='utf-8'))
raw_path=ROOT/'data/dashboard-data.json'
if raw_path.exists():
    raw=json.loads(raw_path.read_text(encoding='utf-8'))
    hist=raw.get('priceHistory',{})
    # Exact commodity mappings only; never substitute a different grade/product.
    mapping={'copper':'Copper','nickel':'Nickel','aluminium':'Aluminium','lead':'Lead','tin':'Tin','zinc':'Zinc'}
    for target,source in mapping.items():
        vals=hist.get(source)
        if isinstance(vals,list) and len(vals)>=3:
            base['PS'][target]['v']=[float(x) if x is not None else None for x in vals[:3]]
            base['PS'][target]['src']=raw.get('priceNotes',{}).get(source,base['PS'][target].get('src','World Bank Pink Sheet'))
    base['updated']=raw.get('dataAsOf') or raw.get('updated') or base.get('updated')
# Keep the static FY2025 trade/supplier profile and USGS annual snapshots intact.
(ROOT/'data.json').write_text(json.dumps(base,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('Built data.json; trade/supplier snapshot and USGS annual series retained.')
