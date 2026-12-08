# 0003. Delivery lead time depends only on the destination warehouse

- Status: accepted
- Date: 2026-12-08
- Commits: daa0e3a, baaf71d

The data has no supplier lead times, so the Restocking order needs a rule. The user picks a destination warehouse on the page and the **lead time** is fixed per warehouse, reflecting distance from a supplier hub on the US west coast: San Francisco 3 days, London 7, Tokyo 10. The table lives in `server/constants.py` (`WAREHOUSE_LEAD_TIME_DAYS`); the server computes `expected_delivery = submitted_at + lead_time_days`. `GET /api/restocking/warehouses` serves the same table, so the destination dropdown has no second list to keep in sync. Per-item or per-supplier lead times were rejected because no field in `server/data/` supports them.
