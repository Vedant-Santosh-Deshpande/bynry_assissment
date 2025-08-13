# Part 3 — Low-Stock Alerts API

## Endpoint
`GET /api/companies/{company_id}/alerts/low-stock`

### Query Params
- `sales_window_days` (default 30): recent sales window.
- `forecast_window_days` (default 14): horizon for average daily sales.

### Logic
1. **Recent sales filter**: Only include products with a sale in the last `sales_window_days`.
2. **Low stock threshold**: Use `product.low_stock_threshold` if set; default to 20 otherwise.
3. **Per-warehouse view**: Evaluate inventory at each warehouse of the company.
4. **Forecasting**: Average daily sales over `forecast_window_days` to estimate `days_until_stockout`.
5. **Supplier info**: Prefer primary supplier (`product_suppliers.is_primary = true`), else any supplier.

### Edge Cases
- No recent sales ⇒ no alerts.
- Zero or missing thresholds ⇒ default applied.
- No suppliers ⇒ `supplier` is `null` in response.
- Division by zero guarded by checking `ads > 0`.

### Demo / Bootstrapping
- SQLite defaults for quick runs.
- Initialize with sample data:
  ```bash
  python part3_low_stock_api/models.py --init --sample
  flask run
  # Try: GET http://127.0.0.1:5000/api/companies/1/alerts/low-stock
  ```

### Assumptions
- SKU is globally unique.
- Threshold maintained at product-level with optional overrides; per-warehouse thresholds can be added later.
- “Recent sales activity” means any sale transaction in last N days.