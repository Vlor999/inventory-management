---
name: vue-component-analysis
description: Read-only audit of Vue 3 components and views in client/src that reports performance and code-reuse optimizations as a ranked findings table. Use this skill when asked to analyze, audit, review the structure of, or optimize a Vue component or view (e.g. "analyze Inventory.vue", "find duplicated logic across views", "why does this page re-render so much"). Does not edit code.
---

# Vue Component Analysis

Analyze one or more `.vue` files and produce a report of optimization opportunities. This skill is **read-only**: do not edit any file. Fixes are suggested, then implemented separately (via the `vue-expert` agent) only if the user asks.

## Inputs

- Target: the file(s) the user names. If none, ask which view, or audit all of `client/src/views/`.
- Always read alongside the target, to judge reuse and conventions:
  - `client/src/composables/` (`useFilters.js`, `useI18n.js`, `useAuth.js`)
  - `client/src/api.js`, `client/src/utils/`, `client/src/constants.js`
  - Global styles in `client/src/App.vue`
  - Other views/components, via `grep`, for each helper or markup block that looks generic

## Checks

Run every check. Cite exact `file:line` from `cat -n` output; never estimate line numbers.

### Performance and reactivity
1. **Per-render work in templates**: functions called in the template that filter, sort, map or build objects (e.g. `getXByStatus('A').length` repeated per stat card) belong in a `computed`.
2. **Per-row helpers** inside `v-for` that recompute the same derived value several times per row (status key, class, label) - derive once per item in a computed list.
3. **Expensive work in sort/filter callbacks** (helpers called inside a comparator run O(n log n) times) - precompute keys.
4. **Objects rebuilt on each call** (lookup maps, `Intl`/locale options, regexes declared inside a function) - hoist to module scope or `constants.js`.
5. **Composables called outside `setup`** (e.g. `useI18n()` inside a formatter) - call once in `setup`.
6. **Watchers that only derive state** (`watch` writing a ref from other refs) - replace with `computed`. Watchers that fetch on filter change are fine.
7. **Error/loading state** not reset before a reload (`error` stays set after a successful retry).

### Lists
8. **`v-for` keys**: missing, `index`/`idx`, or non-unique. Use `id`, `sku`, `month`, etc. (CLAUDE.md rule).
9. `v-if` and `v-for` on the same element.

### Reuse
10. **Duplicated logic across files**: same helper (formatters, status-to-class maps, translation maps, currency symbol, filter-reload boilerplate) in 2+ files. Suggest the existing composable/util to extend, or a new composable in `client/src/composables/`. Report every file that has a copy.
11. **Duplicated markup**: the same template block repeated within a file or across files (tables, badges, details dropdowns, search box, stat cards) - suggest a shared component in `client/src/components/`.
12. **Duplicated CSS**: scoped rules that re-declare global classes from `App.vue` (`.page-header`, `.card-header`, `.stat-card`, `.badge`, ...).
13. **Magic values** (thresholds, rates, sizes) inline or repeated - move to `client/src/constants.js`.

### Project conventions
14. **API access**: any `axios`, `fetch(` or hardcoded URL outside `client/src/api.js`.
15. **Filters**: data views must read `useFilters()` and pass `getCurrentFilters()` to the API, watching exactly the filters the endpoint supports (inventory, demand, backlog: warehouse + category only; orders, dashboard: all four). Flag filters ignored, watched but unsupported, or applied client-side when the API supports them.
16. **i18n**: user-visible strings not going through `t()` (literals in templates, `error.value = 'Failed...'`, `alert()`, `title`/`placeholder` attributes), and data labels not translated (`translateProductName`, `translateWarehouse`, categories). Also flag search/sort working on raw English values while the UI shows translated ones.
17. **Currency**: amounts shown as `currencySymbol + value` without conversion - must go through `client/src/utils/currency.js` (`formatCurrency*`) so JPY values are converted, not just re-labelled.

### Structure
18. **Size**: components over ~400 lines, or with several independent sections (charts, tables, modals), are candidates to split. Name the proposed child components.
19. **Unused code**: imports, refs, functions or `return` entries from `setup()` not used in the template or script. Grep each returned name in the template before reporting.

## Ranking

Rank by impact, then by effort ascending:
- **High**: visible bug (wrong value, wrong currency, untranslated UI, missing filter), or work repeated per row/render on lists that can grow.
- **Medium**: duplication across 2+ files, per-render work on small fixed data, oversized component.
- **Low**: style, unused code, single-file duplication.

Effort: **S** < 30 min, one file; **M** a few files or a new composable/component; **L** restructuring a view or cross-cutting change.

Classify a correctness bug found along the way as High and mark it `(bug)` in the Issue column; do not omit it because it is outside the performance/reuse scope.

## Output format

```markdown
## Vue component analysis: <file(s)>

**Summary**: <1-2 sentences: biggest risks and quickest wins>

| # | Impact | File:line | Issue | Suggested fix | Effort |
|---|--------|-----------|-------|---------------|--------|
| 1 | High | views/Orders.vue:71 | (bug) ... | ... | S |

### Cross-file reuse opportunities
- <helper/markup>: <file:line, file:line, ...> -> <target composable/component/util>

### Not flagged
<checks that passed, one line, so the reader knows they were run>
```

Rules for the table:
- One row per distinct issue; group identical occurrences in one file as `file:12,40,88`.
- Paths relative to `client/src/`.
- "Suggested fix" names the concrete target (`useI18n.translateCategory`, `components/StatusBadge.vue`, `computed statusCounts`), not a generic "refactor".
- No code blocks in the table; add a short snippet below the table only for non-obvious fixes.
