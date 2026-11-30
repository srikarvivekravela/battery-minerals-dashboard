# Capstone dashboard — data methodology and presentation notes

## Do not combine these three measures as if they were the same price

1. **Global commodity benchmark** — World Bank Pink Sheet LME benchmarks for copper, nickel, aluminum, lead, tin and zinc. These are monthly global metal benchmark quotations, averaged by calendar year from the available monthly observations. The current year is YTD when fewer than 12 months are published.
2. **Annual material-specific reference series** — USGS MCS 2026 snapshots: battery-grade lithium carbonate annual average price; cobalt metal LME cash annual average (converted from USD/lb to USD/t); and natural flake graphite average U.S. import unit value at foreign ports. Graphite is a customs unit value and not a synthetic-graphite price. USGS 2025 values are estimates in the 2026 edition.
3. **India import unit value** — UN Comtrade reported import value divided by reported net weight, converted to USD/metric tonne. The new updater uses calendar years. This is a customs unit-value proxy, not a market quote or India-delivered contract price.

## Trade profile and supplier shares

The FY2025 trade profile and supplier shares are a separate IEEFA/UN Comtrade research snapshot (FY2025 means India's 2024–25 financial year). The scheduled price workflow does not refresh this FY profile. Update it separately when the next validated financial-year trade data are available.

## Data-quality display

The dashboard displays source/series, unit, refresh cadence and updater status. A retained value means the last known source-backed snapshot is still displayed; it does not mean it is live. Missing or unusable quantity values are not converted into unit values. Do not silently interpolate missing trade values.

## Suggested viva / report wording

"I separate international benchmark prices from India’s customs import unit values. The World Bank Pink Sheet is used only for clearly matching LME benchmark series. Lithium, cobalt and graphite use distinct USGS annual reference series with their specific product basis stated. India’s import unit value is calculated as import value divided by net weight from UN Comtrade and is interpreted as a proxy, not a market price. Source status and update dates are displayed so users can distinguish refreshed data from retained snapshots."


## Supplied dashboard display and projection
The projection graph is expanded to one dataset per listed raw-material product category. Related categories can share a proxy benchmark (e.g. copper cathodes, copper ores and copper compounds use the copper benchmark; graphite product categories use natural-flake/amorphous graphite proxy series). These are benchmark-based illustrative projections, not direct forecasts of each import product's transaction price. The all-products view intentionally displays all lines; the projection dropdown filters to one selected product line.


## Interactive supplier-country cross-filter
Selecting a supplier country allocates FY2025 import values and quantities by the reported supplier shares for each material. These are calculated estimates, not a separate observed country-level series. The dashboard cross-filters the import KPIs and charts. Global benchmark prices remain global commodity benchmarks; the projection chart can limit displayed product categories to those with reported imports from the selected supplier, but does not claim country-specific prices. Click bars/slices to select material or country and use Reset all filters to clear.
