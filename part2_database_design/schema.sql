-- Part 2 — Database Schema (PostgreSQL-flavored SQL)

-- Companies
CREATE TABLE companies (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Warehouses (per company)
CREATE TABLE warehouses (
  id BIGSERIAL PRIMARY KEY,
  company_id BIGINT NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  location TEXT,
  UNIQUE(company_id, name)
);

-- Products (SKU unique across platform)
CREATE TABLE products (
  id BIGSERIAL PRIMARY KEY,
  company_id BIGINT NULL REFERENCES companies(id) ON DELETE SET NULL, -- optional multi-tenant linkage
  name TEXT NOT NULL,
  sku TEXT NOT NULL UNIQUE,
  product_type TEXT NOT NULL DEFAULT 'single', -- 'single' | 'bundle'
  price_cents INTEGER NOT NULL CHECK (price_cents >= 0),
  low_stock_threshold INTEGER NULL CHECK (low_stock_threshold >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Inventory per warehouse
CREATE TABLE inventory (
  id BIGSERIAL PRIMARY KEY,
  product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id) ON DELETE CASCADE,
  quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
  UNIQUE(product_id, warehouse_id)
);

-- Inventory transactions (history)
CREATE TABLE inventory_transactions (
  id BIGSERIAL PRIMARY KEY,
  product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  warehouse_id BIGINT NOT NULL REFERENCES warehouses(id) ON DELETE CASCADE,
  change_qty INTEGER NOT NULL, -- positive for receive, negative for sale/adjustment
  reason TEXT NOT NULL, -- 'sale', 'purchase', 'transfer_in', 'transfer_out', 'adjustment'
  occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_inv_txn_prod_time ON inventory_transactions(product_id, occurred_at);

-- Suppliers
CREATE TABLE suppliers (
  id BIGSERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  contact_email TEXT,
  phone TEXT
);

-- Product ↔ Supplier (many-to-many, preferred flag)
CREATE TABLE product_suppliers (
  product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  supplier_id BIGINT NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
  is_primary BOOLEAN NOT NULL DEFAULT FALSE,
  lead_time_days INTEGER NULL CHECK (lead_time_days >= 0),
  min_order_qty INTEGER NULL CHECK (min_order_qty >= 0),
  PRIMARY KEY (product_id, supplier_id)
);

-- Bundles: product contains other products with quantities
CREATE TABLE product_bundles (
  bundle_product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
  component_product_id BIGINT NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
  component_qty INTEGER NOT NULL CHECK (component_qty > 0),
  PRIMARY KEY (bundle_product_id, component_product_id),
  CHECK (bundle_product_id <> component_product_id)
);

-- Useful Indexes
CREATE INDEX idx_inventory_product ON inventory(product_id);
CREATE INDEX idx_inventory_wh ON inventory(warehouse_id);
CREATE INDEX idx_products_name_trgm ON products USING GIN (name gin_trgm_ops); -- if pg_trgm enabled