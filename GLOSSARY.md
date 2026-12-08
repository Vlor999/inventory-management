# Factory Inventory Management

Vocabulary of the demo app: stock across three warehouses, customer orders, demand forecasts and the restocking orders built from them. Decisions live in [docs/adr/](docs/adr/); defects in [docs/bug-bounty.md](docs/bug-bounty.md).

## Stock and demand

**Warehouse**:
One of the three stock locations: San Francisco, London, Tokyo. Also the destination of a restocking order.
_Avoid_: site, location, depot

**Inventory item**:
A SKU held in one warehouse, with its quantity on hand and unit cost (`server/data/inventory.json`).
_Avoid_: product, stock line

**Demand forecast**:
The expected demand for a SKU over the coming period (`forecasted_demand` in `server/data/demand_forecasts.json`).
_Avoid_: prediction, projection

**Shortfall**:
Forecasted demand minus current stock, floored at zero, in units. Current stock is summed across all warehouses.
_Avoid_: gap, deficit, missing stock

**Backlog item**:
A customer order line that cannot be served from current stock (`quantity_needed` above `quantity_available`). Shown on the Dashboard as "Inventory Shortages".
_Avoid_: shortage (as a data term), pending order

## Restocking

**Restocking order**:
An order to replenish stock, built on the Restocking tab from a budget and submitted to one destination warehouse. Numbered `RST-<year>-<seq>`.
_Avoid_: purchase order (a different, unimplemented concept: KI-01), submitted order

**Budget**:
The amount, in USD, the user allows for one restocking order.
_Avoid_: spend limit, cap

**Full restock cost**:
The cost of covering every shortfall at unit cost; sets the top of the budget slider.
_Avoid_: max budget, total need

**Recommended quantity**:
The units of a SKU the budget covers, from zero up to its shortfall ([ADR 0001](docs/adr/0001-restocking-greedy-fill-by-largest-shortfall.md)).
_Avoid_: order quantity, allocation

**Funded item**:
A candidate SKU with a recommended quantity above zero. The others are **over budget**.
_Avoid_: selected item, affordable item

**Lead time**:
Days between submission and delivery of a restocking order; set per destination warehouse (`lead_time_days`).
_Avoid_: delay, shipping time

**Expected delivery**:
Submission time plus lead time (`expected_delivery`).
_Avoid_: ETA, due date

## Filtering

**Global filters**:
The four header filters (Time Period, Warehouse, Category, Order Status), sent as query params through `client/src/api.js`. Restocking, Spending (KI-06) and the backlog (KI-03) do not send them.
_Avoid_: filter bar settings, query filters

**Time Period**:
The `month` query param. The filter bar sends a `YYYY-MM` month of 2025 or `all`; the server also accepts a quarter key `Q1-2025` to `Q4-2025` (`QUARTER_MAP` in `server/main.py`).
_Avoid_: date range, month filter
