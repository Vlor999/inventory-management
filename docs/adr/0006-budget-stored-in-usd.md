# 0006. Budgets and order totals are stored in USD; JPY is display only

- Status: accepted
- Date: 2026-12-08
- Commit: daa0e3a

The app's currency helper (`client/src/utils/currency.js`) converts USD to JPY at a fixed rate of 150 for display when the locale is Japanese. The Restocking budget, line totals and order totals follow the same rule: the slider value and every API payload are in USD, and only the labels show ¥. A budget entered "in yen" therefore does not exist; switching language does not change the order.
