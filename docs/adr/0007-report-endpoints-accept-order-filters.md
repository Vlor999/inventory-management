# 0007. Report endpoints accept the same filters as /api/orders

- Status: accepted
- Date: 2026-12-08
- Commit: 116c389

The Reports page ignored the global filter bar (BUG-03 in [the bug register](../bug-bounty.md)). Filtering on the client was possible but would download every order. Instead `GET /api/reports/quarterly` and `GET /api/reports/monthly-trends` take `warehouse`, `category`, `status` and `month`, reusing `apply_filters` and `filter_by_month` from `server/main.py`, and the page calls them through `api.getQuarterlyReports` / `api.getMonthlyTrends`. Reports therefore inherit the known quirks of those helpers (KI-04, KI-05).
