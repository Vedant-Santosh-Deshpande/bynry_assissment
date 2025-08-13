# Part 1 — Code Review & Debugging

## Issues Identified
1. **No input validation**: Missing checks for required/optional fields; may raise `KeyError` or accept bad data.
2. **No SKU uniqueness enforcement**: Business rule says SKUs must be unique across the platform; DB or code must enforce.
3. **Price type & validation**: Should be decimal; also needs non-negative check.
4. **Products in multiple warehouses**: Endpoint implicitly binds a product to a single `warehouse_id`; product should be independent of warehouses, with inventory tracked per warehouse.
5. **No transaction boundary**: Two separate commits may leave DB in inconsistent state (product created, inventory failed).
6. **Missing error handling/rollback**: Exceptions will bubble up and leave session dirty.
7. **No response status codes**: Always returns 200-like JSON; should use 201 for success, 400/409 for validation/uniqueness errors.
8. **No referential checks**: `warehouse_id` may not exist; foreign key validation should occur.
9. **No defaults/optional handling**: `initial_quantity` might be optional; should default to 0.
10. **Security/robustness**: No payload size/type checks; susceptible to unexpected fields.

## Impact in Production
- Inconsistent data, partial writes, duplicate SKUs, broken foreign keys, wrong prices, runtime errors, and poor client experience.

## Fixes (Summary)
- Add schema validation, uniqueness checks, and proper types.
- Use a single DB transaction (commit once) and rollback on error.
- Decouple product creation from warehouse stock via `Inventory`.
- Return appropriate status codes and error messages.

See `create_product_fixed.py` for an implementation with explanations.