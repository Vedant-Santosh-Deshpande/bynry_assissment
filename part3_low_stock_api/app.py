import os
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, and_, or_, select
from models import app as models_app, db, Company, Warehouse, Product, Inventory, InventoryTransaction, Supplier, ProductSupplier

# Reuse the models' Flask app & DB to keep a single SQLAlchemy context
app = models_app

def get_recent_sales_q(days:int=30):
    cutoff = datetime.utcnow() - timedelta(days=days)
    return db.session.query(InventoryTransaction.product_id).filter(
        InventoryTransaction.reason == 'sale',
        InventoryTransaction.occurred_at >= cutoff
    ).distinct().subquery()

def avg_daily_sales(product_id:int, days:int=14):
    cutoff = datetime.utcnow() - timedelta(days=days)
    total_sold = db.session.query(func.sum(-InventoryTransaction.change_qty)).filter(
        InventoryTransaction.product_id == product_id,
        InventoryTransaction.reason == 'sale',
        InventoryTransaction.occurred_at >= cutoff,
        InventoryTransaction.change_qty < 0
    ).scalar() or 0
    return total_sold / float(days)

@app.get('/api/companies/<int:company_id>/alerts/low-stock')
def low_stock_alerts(company_id:int):
    # Inputs
    days_window = int(request.args.get('sales_window_days', 30))
    horizon_days = int(request.args.get('forecast_window_days', 14))

    # Validate company
    company = Company.query.get(company_id)
    if not company:
        return jsonify({'error': 'company_not_found'}), 404

    # Recent sales filter
    recent_sales_sq = get_recent_sales_q(days_window)

    # Fetch inventory across all warehouses for this company & products with recent sales
    inv_rows = db.session.query(
        Product.id.label('product_id'),
        Product.name.label('product_name'),
        Product.sku.label('sku'),
        Warehouse.id.label('warehouse_id'),
        Warehouse.name.label('warehouse_name'),
        Inventory.quantity.label('qty'),
        Product.low_stock_threshold.label('threshold')
    ).join(Inventory, Inventory.product_id == Product.id
    ).join(Warehouse, Warehouse.id == Inventory.warehouse_id
    ).filter(Warehouse.company_id == company_id
    ).filter(Product.id.in_(select(recent_sales_sq.c.product_id))
    ).all()

    alerts = []
    for row in inv_rows:
        threshold = row.threshold if row.threshold is not None else 20  # default threshold if missing
        if row.qty <= threshold:
            ads = avg_daily_sales(row.product_id, days=horizon_days)
            days_until_stockout = None
            if ads > 0:
                days_until_stockout = int(row.qty / ads)
            # Supplier info (prefer primary supplier, else any)
            supplier = db.session.query(Supplier).join(ProductSupplier, ProductSupplier.supplier_id == Supplier.id
                        ).filter(ProductSupplier.product_id == row.product_id
                        ).order_by(ProductSupplier.is_primary.desc()).first()
            supplier_info = None
            if supplier:
                supplier_info = {'id': supplier.id, 'name': supplier.name, 'contact_email': supplier.contact_email}

            alerts.append({
                'product_id': row.product_id,
                'product_name': row.product_name,
                'sku': row.sku,
                'warehouse_id': row.warehouse_id,
                'warehouse_name': row.warehouse_name,
                'current_stock': row.qty,
                'threshold': threshold,
                'days_until_stockout': days_until_stockout,
                'supplier': supplier_info
            })

    return jsonify({'alerts': alerts, 'total_alerts': len(alerts)}), 200