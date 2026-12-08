# Architecture decision records

| # | Decision | Commit |
|---|---|---|
| [0001](0001-restocking-greedy-fill-by-largest-shortfall.md) | Restocking fills the budget greedily, largest shortfall first, with partial quantities | daa0e3a, 1d24fe7 |
| [0002](0002-budget-slider-range-from-full-restock-cost.md) | Budget slider range derives from the full restock cost | daa0e3a |
| [0003](0003-lead-time-per-destination-warehouse.md) | Delivery lead time depends only on the destination warehouse | daa0e3a, baaf71d |
| [0004](0004-restocking-orders-in-memory-priced-by-server.md) | Restocking orders live in server memory and are priced by the server | daa0e3a, baaf71d |
| [0005](0005-synthetic-stock-and-cost-in-demand-forecasts.md) | Demand forecasts carry their own stock and unit cost when inventory lacks the SKU | daa0e3a |
| [0006](0006-budget-stored-in-usd.md) | Budgets and order totals are stored in USD; JPY is display only | daa0e3a |
| [0007](0007-report-endpoints-accept-order-filters.md) | Report endpoints accept the same filters as /api/orders | 116c389 |
| [0008](0008-backlog-stays-a-dashboard-modal.md) | Backlog gets translated but no route | a143b75 |

Defects found and left open: [docs/bug-bounty.md](../bug-bounty.md). Vocabulary: [GLOSSARY.md](../../GLOSSARY.md).
