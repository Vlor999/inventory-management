# 0004. Restocking orders live in server memory and are priced by the server

- Status: accepted
- Date: 2026-12-08
- Commit: daa0e3a

`POST /api/restocking/orders` recomputes each line total and the order total, rejects an order above the submitted budget or for an unknown warehouse with 400, and rejects an empty order or a zero quantity with 422 (Pydantic). Accepted orders are appended to a module-level list in `server/main.py` and served by `GET /api/restocking/orders`; the Orders tab shows them in "Submitted Restocking Orders".

Storage follows the rest of the app (in-memory mock data, no database): **orders are lost when the backend restarts**, and order numbers (`RST-<year>-<seq>`) restart at 0001. Writing to `server/data/*.json` was rejected: it would mutate tracked mock data on every demo.
