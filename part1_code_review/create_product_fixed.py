from decimal import Decimal, InvalidOperation
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, CheckConstraint, func
from sqlalchemy.exc import IntegrityError
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///stockflow_part1.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- Models ---
class Product(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    sku = db.Column(db.String(64), nullable=False, unique=True)  # SKU unique across platform
    price_cents = db.Column(db.Integer, nullable=False, default=0)  # store money as integer (minor units)
    description = db.Column(db.Text)

class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)

class Inventory(db.Model):
    __tablename__ = 'inventory'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id', ondelete='CASCADE'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id', ondelete='CASCADE'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    __table_args__ = (UniqueConstraint('product_id', 'warehouse_id', name='uq_inventory_product_warehouse'),)

db.create_all()

def parse_decimal_price(value):
    try:
        d = Decimal(str(value))
        if d < 0:
            raise ValueError("price must be >= 0")
        # convert to cents to avoid float issues
        cents = int((d * 100).to_integral_value(rounding='ROUND_HALF_UP'))
        return cents
    except (InvalidOperation, ValueError) as e:
        raise ValueError(f"invalid price: {e}")

@app.route('/api/products', methods=['POST'])
def create_product():
    payload = request.get_json(silent=True) or {}
    # Validate required fields
    name = payload.get('name')
    sku = payload.get('sku')
    price = payload.get('price')
    warehouse_id = payload.get('warehouse_id')  # optional for product creation, used only if initial stock is provided
    initial_quantity = payload.get('initial_quantity', 0)

    errors = {}
    if not name:
        errors['name'] = 'name is required'
    if not sku:
        errors['sku'] = 'sku is required'
    try:
        price_cents = parse_decimal_price(price)
    except Exception as e:
        errors['price'] = str(e)

    if errors:
        return jsonify({'errors': errors}), 400

    # Validate optional types
    if warehouse_id is not None and not isinstance(warehouse_id, int):
        return jsonify({'error': 'warehouse_id must be an integer'}), 400
    if initial_quantity is None:
        initial_quantity = 0
    try:
        initial_quantity = int(initial_quantity)
        if initial_quantity < 0:
            raise ValueError
    except Exception:
        return jsonify({'error': 'initial_quantity must be a non-negative integer'}), 400

    try:
        # Single transaction boundary
        product = Product(name=name.strip(), sku=sku.strip(), price_cents=price_cents, description=payload.get('description'))
        db.session.add(product)

        # If initial inventory is provided with a warehouse, validate warehouse & create inventory row
        if warehouse_id is not None:
            wh = Warehouse.query.get(warehouse_id)
            if not wh:
                return jsonify({'error': f'warehouse_id {warehouse_id} not found'}), 404
            inv = Inventory(product_id=product.id, warehouse_id=warehouse_id, quantity=initial_quantity)
            db.session.add(inv)

        db.session.commit()
        resp = {
            'message': 'Product created',
            'product_id': product.id,
            'sku': product.sku,
            'initial_inventory': {'warehouse_id': warehouse_id, 'quantity': initial_quantity} if warehouse_id is not None else None
        }
        return jsonify(resp), 201

    except IntegrityError as ie:
        db.session.rollback()
        # Likely unique constraint on SKU
        return jsonify({'error': 'SKU already exists'}), 409
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'internal_error', 'detail': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)