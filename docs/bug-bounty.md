# Bug register

Every defect found during the workshop, numbered once and never renumbered. For BUG rows, line numbers point to the code **before** the fix (`git show <commit>^:<path>`); for KI and AUD rows, to the head of `new_features`.

- **BUG-nn**: fixed.
- **KI-nn**: known issue, seen but deliberately left out of scope.
- **AUD-nn**: optimisation or defect reported by the `vue-component-analysis` skill; not fixed.

## Fixed: Reports page (Expert Challenge, commit 116c389)

| ID | Category | Where (before fix) | Defect | Fix |
|---|---|---|---|---|
| BUG-01 | i18n | `client/src/views/Reports.vue:4-120` | Every label hard-coded in English; switching to Japanese changes nothing | All strings through `t()`, `reports.*` keys in `en.js` / `ja.js` |
| BUG-02 | i18n | `client/src/App.vue:29` | "Reports" nav tab not translated | `t('nav.reports')` |
| BUG-03 | Filters | `Reports.vue:156,162`; `server/main.py:266,312` | Page ignores the global filter bar; report endpoints accept no filter | Endpoints take warehouse/category/status/month ([ADR 0007](adr/0007-report-endpoints-accept-order-filters.md)); page watches filters and reloads |
| BUG-04 | Console | `Reports.vue:145-176` and formatters | Debug `console.log` on mount, on each load step and on every number formatted | Removed; only `console.error` on failure |
| BUG-05 | Pattern | `Reports.vue:130-132` | Options API (`data()`, `methods`) while every other view uses the Composition API | Rewritten with `setup()` |
| BUG-06 | Pattern | `Reports.vue:128,156,162` | Direct `axios` calls with a hard-coded `http://localhost:8001` URL, bypassing `api.js` | `api.getQuarterlyReports` / `api.getMonthlyTrends` |
| BUG-07 | Lists | `Reports.vue:28,51,82` | `v-for` keyed on `index` | Keys `q.quarter` and `row.month` |
| BUG-08 | Currency | `Reports.vue` custom formatter | Truncates decimals and always prints `$`, even in Japanese | Shared `utils/currency.js` helper (¥ in Japanese) |
| BUG-09 | Dates | `Reports.vue:59,83` (`formatMonth`) | No input validation ("undefined NaN" on bad data); English month names only | Validates `YYYY-MM`, translated month names (`client/src/constants.js`) |
| BUG-10 | Errors | `Reports.vue:172` | Error state never reset between loads; logged with `console.log` | Reset before each load; `console.error` |
| BUG-11 | UX | `Reports.vue` | No empty state when filters match nothing | Empty-state message |
| BUG-12 | Perf | `Reports.vue` template | Max value and month-over-month change recomputed in each cell; two requests run in sequence | Computed properties; `Promise.all` |

Also in the same commit: "(YTD)" dropped from labels that are not year-to-date, duplicate `margin-top` removed.

## Fixed: Backlog page (stretch goal, commit a143b75)

| ID | Category | Where (before fix) | Defect | Fix |
|---|---|---|---|---|
| BUG-13 | i18n | `client/src/views/Backlog.vue` | All strings hard-coded in English | `t()` with `backlog.*` keys; no route added ([ADR 0008](adr/0008-backlog-stays-a-dashboard-modal.md)) |

## Fixed: Go Further (branch `fix/known-bugs`)

| ID | Was | Where (before fix) | Defect | Fix |
|---|---|---|---|---|
| BUG-14 | AUD-01 | `views/Inventory.vue:63-64`, `views/Orders.vue:59,71` | Currency symbol plus raw USD value: Japanese shows ¥ with an unconverted amount | Format through `utils/currency` (`6ac9d1e`) |
| BUG-15 | AUD-02 | `views/Inventory.vue:136-140` | Search matches only the English name while Japanese displays translated names | `utils/search.js` `matchesSearch` on both names, with tests (`9d65a19`) |
| BUG-16 | KI-01 | `client/src/api.js:93-121`, `App.vue:92` | `/api/tasks` and `/api/purchase-orders` not served: 404 on every page load | In-memory endpoints with tests; shared `find_or_404` lookup (`e65ef68`) |
| BUG-17 | KI-02 | `views/Dashboard.vue:289` | `PurchaseOrderModal` used but never defined | New `components/PurchaseOrderModal.vue`; Create/View switch reads `has_purchase_order` (`9becb57`) |

## Known issues, not fixed

| ID | Where | Issue |
|---|---|---|
| KI-01 | — | Fixed as BUG-16 |
| KI-02 | — | Fixed as BUG-17 |
| KI-03 | `server/main.py:210` (`/api/backlog`) | Backlog takes no filter, so the Dashboard "Inventory Shortages" list ignores the filter bar |
| KI-04 | `server/main.py:41` (`apply_filters`) | Warehouse filter is case-sensitive, unlike category and status |
| KI-05 | `server/main.py:31` (`filter_by_month`) | Month filter is a substring match on `order_date` |
| KI-06 | `client/src/views/Spending.vue` | Fetches its data without the global filters |
| KI-07 | `client/index.html` | No favicon (404 in the console) |
| KI-08 | `server/main.py` (`restocking_orders`) | Restocking orders, tasks and purchase orders created through the API are lost on backend restart ([ADR 0004](adr/0004-restocking-orders-in-memory-priced-by-server.md)) |
| KI-09 | `server/main.py` (`create_restocking_order`) | Order refusal reasons (unknown SKU, no unit cost, unit cost not positive, over budget, unknown warehouse) come from the server in English; the Japanese page shows them after a translated prefix |

## Audit findings, not fixed (`vue-component-analysis` skill)

| ID | Impact | Where | Finding |
|---|---|---|---|
| AUD-01 | — | — | Fixed as BUG-14 |
| AUD-02 | — | — | Fixed as BUG-15 |
| AUD-03 | High | `views/Orders.vue:213-214` | `formatDate` calls `useI18n()` on every call, outside `setup` |
| AUD-04 | High | `views/Inventory.vue:146-147` | Stock status recomputed inside the sort comparator and per row |
| AUD-05 | Medium (bug) | `views/Inventory.vue:162`, `views/Orders.vue:172` | Error strings bypass `t()`; `error` never reset (the Orders submitted-orders error at line 185 is translated since PR #2 review) |
| AUD-06 | Medium | `views/Orders.vue:57` | `v-for` keyed on `idx` |
| AUD-07 | Medium | Inventory, Dashboard, Spending, Orders, Restocking | Duplicated helpers (`translateCategory` ×3, `currencySymbol` ×6, `formatDate` ×4) worth moving to `useI18n` / `utils` |
| AUD-08 | Medium | `views/Orders.vue:14-26` | Status counts filter the full list 4 times per render |
