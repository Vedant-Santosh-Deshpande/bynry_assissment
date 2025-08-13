import os
import argparse
from datetime import datetime, timedelta
from flask_sqlalchemy import SQLAlchemy
from flask import Flask
from sqlalchemy import func, UniqueConstraint

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///stockflow.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- Models (subset needed for the endpoint/demo) ---
class Company(db.Model):
    __tablename__ = 'companies'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)

class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(255), nullable=False)

class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id', ondelete='SET NULL'))
    name = db.Column(db.String(255), nullable=False)
    sku = db.Column(db.String(64), nullable=False, unique=True)
    product_type = db.Column(db.String(16), nullable=False, default='single')  # 'single'|'bundle'
    price_cents = db.Column(db.Integer, nullable=False, default=0)
    low_stock_threshold = db.Column(db.Integer, nullable=True)

class Inventory(db.Model):
    __tablename__ = 'inventory'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (UniqueConstraint('product_id', 'warehouse_id', name='uq_inventory_product_warehouse'),)

class InventoryTransaction(db.Model):
    __tablename__ = 'inventory_transactions'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False)
    change_qty = db.Column(db.Integer, nullable=False)  # negative for sales, positive for receipts
    reason = db.Column(db.String(32), nullable=False)   # 'sale', 'purchase', 'transfer_in', 'transfer_out', 'adjustment'
    occurred_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Supplier(db.Model):
    __tablename__ = 'suppliers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    contact_email = db.Column(db.String(255))

class ProductSupplier(db.Model):
    __tablename__ = 'product_suppliers'
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='CASCADE'), primary_key=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey('suppliers.id', ondelete='CASCADE'), primary_key=True)
    is_primary = db.Column(db.Boolean, default=False)
    lead_time_days = db.Column(db.Integer)

def init_db(sample=False):
    db.drop_all()
    db.create_all()

    if sample:
        # seed minimal data for quick manual testing
        c = Company(name='Demo Co')
        db.session.add(c)
        db.session.flush()
        w1 = Warehouse(company_id=c.id, name='Main Warehouse')
        w2 = Warehouse(company_id=c.id, name='Secondary')
        db.session.add_all([w1, w2])
        p1 = Product(company_id=c.id, name='Widget A', sku='WID-001', low_stock_threshold=20)
        p2 = Product(company_id=c.id, name='Widget B', sku='WID-002', low_stock_threshold=10)
        db.session.add_all([p1, p2])
        s1 = Supplier(name='Supplier Corp', contact_email='orders@supplier.com')
        db.session.add(s1); db.session.flush()
        db.session.add_all([ProductSupplier(product_id=p1.id, supplier_id=s1.id, is_primary=True)])
        db.session.flush()
        db.session.add_all([
            Inventory(product_id=p1.id, warehouse_id=w1.id, quantity=5),
            Inventory(product_id=p1.id, warehouse_id=w2.id, quantity=3),
            Inventory(product_id=p2.id, warehouse_id=w1.id, quantity=25),
        ])
        # sales in last 14 days for p1, none for p2
        now = datetime.utcnow()
        for d in range(1, 8):
            db.session.add(InventoryTransaction(product_id=p1.id, warehouse_id=w1.id, change_qty=-1, reason='sale', occurred_at=now - timedelta(days=d)))
        db.session.commit()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--init', action='store_true', help='Initialize database')
    parser.add_argument('--sample', action='store_true', help='Seed sample data')
    args = parser.parse_args()
    if args.init:
        init_db(sample=args.sample)
        print('Database initialized.')