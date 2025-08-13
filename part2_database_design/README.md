# Part 2 — Database Design

## Entities & Rationale
- **companies**: tenant boundary; warehouses belong to a company.
- **warehouses**: per-company storage locations; `(company_id, name)` unique.
- **products**: global SKU uniqueness; supports `product_type` (`single` or `bundle`) and per-product threshold.
- **inventory**: stock by `(product, warehouse)`; unique pair.
- **inventory_transactions**: immutable history to support auditing, avg daily sales, and stockout forecasting.
- **suppliers** & **product_suppliers**: many-to-many supplier mapping with lead time/MOQ.
- **product_bundles**: bundle composition.

## Missing Requirements / Questions
1. **Multi-tenancy**: Are SKUs unique globally or per company? (Spec says globally; reconfirm.)
2. **Currency**: Single currency or multi-currency pricing?
3. **Thresholds**: Is low-stock threshold per product, per warehouse, or per product-type default with overrides?
4. **Sales signal**: What defines “recent sales activity”? Time window? Source of sales data?
5. **Bundles stock math**: Should bundle availability be derived from components?
6. **Lead times**: Need supplier SLAs to compute reorder dates?
7. **Transfers**: Inter-warehouse transfers should be represented as paired transactions (`transfer_out`, `transfer_in`).
8. **Data retention**: How long to keep transaction history?
9. **Access control**: Company boundaries for products—can the same product appear across companies?

## Indexes & Constraints
- Unique SKU, unique `(product, warehouse)` for inventory.
- Time-based index on `inventory_transactions` for fast recent-sales queries.
- Optional trigram index on product name for search.