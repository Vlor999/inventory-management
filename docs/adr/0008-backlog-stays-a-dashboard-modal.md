# 0008. Backlog gets translated but no route

- Status: accepted
- Date: 2026-12-08
- Commit: a143b75

The workshop stretch goal names a `/backlog` page, but `client/src/main.js` has never registered that route (true since the initial commit); backlog items are shown from the Dashboard ("Inventory Shortages") and its detail modal. The fix translates `client/src/views/Backlog.vue` through `t()` and adds no route, so navigation stays as the upstream app designed it.
