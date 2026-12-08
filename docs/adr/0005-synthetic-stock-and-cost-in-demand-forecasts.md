# 0005. Demand forecasts carry their own stock and unit cost when inventory lacks the SKU

- Status: accepted
- Date: 2026-12-08
- Commit: daa0e3a

Only 1 of the 9 SKUs in `server/data/demand_forecasts.json` exists in `inventory.json`, and that one has no shortfall, so the Restocking tab would always be empty. Invented `current_stock` and `unit_cost` fields were added to the forecast records; both are optional in the `DemandForecast` model. When the SKU exists in inventory, inventory values win.

The figures are demo data, not derived from anything real. Adding the 8 missing SKUs to `inventory.json` was rejected because it would change every other page (Inventory, Dashboard KPIs, Finance totals).
