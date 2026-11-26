"""
Database Models for Admin Panel Pulsa/PPOB
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Product(db.Model):
    """Product model - cached from Digiflazz"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    buyer_sku_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    product_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), nullable=False, index=True)
    brand = db.Column(db.String(50), nullable=False, index=True)
    type = db.Column(db.String(50), default='')
    seller_name = db.Column(db.String(100), default='')
    price = db.Column(db.Integer, nullable=False)
    buyer_product_status = db.Column(db.Boolean, default=True)
    seller_product_status = db.Column(db.Boolean, default=True)
    unlimited_stock = db.Column(db.Boolean, default=True)
    stock = db.Column(db.Integer, default=0)
    multi = db.Column(db.Boolean, default=False)
    start_cut_off = db.Column(db.String(10), default='')
    end_cut_off = db.Column(db.String(10), default='')
    desc = db.Column(db.Text, default='')
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'buyer_sku_code': self.buyer_sku_code,
            'product_name': self.product_name,
            'category': self.category,
            'brand': self.brand,
            'type': self.type,
            'seller_name': self.seller_name,
            'price': self.price,
            'buyer_product_status': self.buyer_product_status,
            'seller_product_status': self.seller_product_status,
            'unlimited_stock': self.unlimited_stock,
            'stock': self.stock,
            'multi': self.multi,
            'start_cut_off': self.start_cut_off,
            'end_cut_off': self.end_cut_off,
            'desc': self.desc,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Transaction(db.Model):
    """Transaction history model"""
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    ref_id = db.Column(db.String(50), unique=True, nullable=False, index=True)
    customer_no = db.Column(db.String(50), nullable=False)
    buyer_sku_code = db.Column(db.String(50), nullable=False)
    product_name = db.Column(db.String(200), default='')
    price = db.Column(db.Integer, default=0)
    
    # Transaction Status
    status = db.Column(db.String(20), default='Pending')  # Pending, Sukses, Gagal
    message = db.Column(db.String(500), default='')
    rc = db.Column(db.String(10), default='')  # Response code
    sn = db.Column(db.String(100), default='')  # Serial number
    
    # Demo mode flag - to separate demo transactions from real ones
    is_demo = db.Column(db.Boolean, default=False, index=True)
    
    # Additional info
    buyer_last_saldo = db.Column(db.Integer, default=0)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'ref_id': self.ref_id,
            'customer_no': self.customer_no,
            'buyer_sku_code': self.buyer_sku_code,
            'product_name': self.product_name,
            'price': self.price,
            'status': self.status,
            'message': self.message,
            'rc': self.rc,
            'sn': self.sn,
            'is_demo': self.is_demo,
            'buyer_last_saldo': self.buyer_last_saldo,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class SyncLog(db.Model):
    """Sync history log"""
    __tablename__ = 'sync_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    sync_type = db.Column(db.String(20), nullable=False)  # manual, auto
    status = db.Column(db.String(20), nullable=False)  # success, failed
    products_count = db.Column(db.Integer, default=0)
    message = db.Column(db.String(500), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'sync_type': self.sync_type,
            'status': self.status,
            'products_count': self.products_count,
            'message': self.message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Settings(db.Model):
    """Application settings"""
    __tablename__ = 'settings'
    
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(50), unique=True, nullable=False)
    value = db.Column(db.Text, default='')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @staticmethod
    def get(key, default=''):
        setting = Settings.query.filter_by(key=key).first()
        return setting.value if setting else default
    
    @staticmethod
    def set(key, value):
        setting = Settings.query.filter_by(key=key).first()
        if setting:
            setting.value = value
        else:
            setting = Settings(key=key, value=value)
            db.session.add(setting)
        db.session.commit()
        return setting


class WebhookLog(db.Model):
    """Webhook callback logs for audit trail"""
    __tablename__ = 'webhook_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    source_ip = db.Column(db.String(50), nullable=False)
    event_type = db.Column(db.String(20), default='update')  # create, update
    ref_id = db.Column(db.String(50), index=True)
    signature = db.Column(db.String(255), default='')
    signature_valid = db.Column(db.Boolean, default=False)
    payload = db.Column(db.Text, default='')  # JSON string
    status = db.Column(db.String(20), default='received')  # received, processed, failed
    message = db.Column(db.String(500), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'source_ip': self.source_ip,
            'event_type': self.event_type,
            'ref_id': self.ref_id,
            'signature_valid': self.signature_valid,
            'status': self.status,
            'message': self.message,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
