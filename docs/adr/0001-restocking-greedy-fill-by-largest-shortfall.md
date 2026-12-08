# 0001. Restocking fills the budget greedily, largest shortfall first, with partial quantities

- Status: accepted
- Date: 2026-12-08
- Commits: daa0e3a, 1d24fe7

The Restocking tab turns a budget into a recommended order. Candidates are demand-forecast items with a positive **shortfall** (forecasted demand minus current stock) and a known unit cost. They are sorted by shortfall in units, largest first, SKU as tie-break. Each item then receives as many units as the remaining budget buys, capped at its shortfall: an item that does not fit fully gets a partial quantity, and cheaper items further down still use the leftover budget. Rows that get nothing are greyed out and tagged "Over budget".

## Considered options

- **All-or-nothing per item**: simpler to read, but a single expensive item at the top blocks the whole budget and leaves money unspent.
- **Optimise value per dollar (knapsack)**: maximises units bought, but recommends cheap low-shortfall items before the most urgent ones and is hard to explain in the UI.
- **Greedy by largest shortfall with partial fill** (chosen): urgency first, no unspent budget when something still fits, explainable in one sentence.

## Consequences

- The rule is a pure module, `client/src/utils/restocking.js`, tested in `restocking.test.js` (`npm test`).
- Stock for an item is summed across all warehouses, while the order targets one destination warehouse. The shortfall is a company-wide figure, not a per-warehouse one.
- Items without a unit cost are left out; the page shows how many under the table.
