# 0004. Restocking orders live in server memory and are priced by the server

- Status: accepted
- Date: 2026-12-08
- Commits: daa0e3a, baaf71d

`POST /api/restocking/orders` takes `{sku, quantity}` items only. The server resolves each item's name and unit cost by SKU (`price_restocking_item` in `server/main.py`, with the precedence of ADR 0005) and ignores any name or price the client sends. It rejects with 400 an unknown SKU, a SKU without a positive unit cost, an unknown warehouse, or an order above the submitted budget; an empty order or a zero quantity gets 422 (Pydantic). Accepted orders are appended to a module-level list in `server/main.py` and served by `GET /api/restocking/orders`; the Orders tab shows them in "Submitted Restocking Orders".

Storage follows the rest of the app (in-memory mock data, no database): **orders are lost when the backend restarts**, and order numbers (`RST-<year>-<seq>`) restart at 0001. Writing to `server/data/*.json` was rejected: it would mutate tracked mock data on every demo. Trusting client prices was rejected in review of PR #2: the budget check would then refuse nothing a caller could not avoid.
