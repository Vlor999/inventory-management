# 0002. Budget slider range derives from the full restock cost

- Status: accepted
- Date: 2026-12-08
- Commit: daa0e3a

The slider runs from 0 to the **full restock cost** (every shortfall covered at unit cost, about $18.5K with the mock data), rounded up to the next 1, 2 or 5 × 10ⁿ value (`niceCeil`, giving $20,000). The step is 1% of the range; the default is half the full restock cost, snapped to the step ($9,200). A fixed range (for example $0 to $50,000) was rejected: with this data most of it would buy nothing more, and it would go stale whenever forecasts change.
