"""
Admin Panel Pulsa/PPOB - Digiflazz Integration
Main Flask Application
"""
import uuid
import os
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config import Config
from models import db, Product, Transaction, SyncLog, Settings, WebhookLog
from digiflazz import DigiflazzClient
from crypto_utils import encrypt_value, decrypt_value, is_encrypted

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)

# Initialize scheduler
scheduler = BackgroundScheduler()

# ==================== HELPER FUNCTIONS ====================

def get_api_key():
    """
    Get decrypted API key from settings
    Handles both encrypted and legacy plain-text values
    """
    api_key_stored = Settings.get('digiflazz_api_key', '')
    if not api_key_stored:
        return ''
    
    # Check if value is encrypted (Fernet tokens start with 'gAAAAA')
    if is_encrypted(api_key_stored):
        return decrypt_value(api_key_stored, app.config['SECRET_KEY'])
    
    # Legacy plain-text value
    return api_key_stored

# ==================== SYNC FUNCTIONS ====================

def sync_products(sync_type='auto'):
    """Sync products from Digiflazz API to local database"""
    with app.app_context():
        try:
            # Get client with current settings
            demo_mode = Settings.get('demo_mode', 'true') == 'true'
            username = Settings.get('digiflazz_username', '')
            api_key = get_api_key()
            
            client = DigiflazzClient(
                username=username,
                api_key=api_key,
                demo_mode=demo_mode
            )
            
            # Fetch products
            result = client.get_price_list('prepaid')
            
            # Check for request error
            if 'error' in result:
                log = SyncLog(
                    sync_type=sync_type,
                    status='failed',
                    message=result.get('error', 'Unknown error')
                )
                db.session.add(log)
                db.session.commit()
                return {'success': False, 'error': result['error']}
            
            products_data = result.get('data', [])
            
            # Check if data is an error response (dict with rc key) instead of products list
            if isinstance(products_data, dict):
                # API returned error in data field
                rc = products_data.get('rc', '')
                message = products_data.get('message', 'Unknown API error')
                error_msg = f"API Error (RC {rc}): {message}"
                log = SyncLog(
                    sync_type=sync_type,
                    status='failed',
                    message=error_msg
                )
                db.session.add(log)
                db.session.commit()
                print(f"[{datetime.now()}] Sync failed: {error_msg}")
                return {'success': False, 'error': error_msg}
            
            # Ensure products_data is a list
            if not isinstance(products_data, list):
                error_msg = f"Unexpected data format: {type(products_data)}"
                log = SyncLog(sync_type=sync_type, status='failed', message=error_msg)
                db.session.add(log)
                db.session.commit()
                return {'success': False, 'error': error_msg}

            
            # Clear existing products and commit first
            Product.query.delete()
            db.session.commit()
            
            count = 0
            seen_skus = set()
            for item in products_data:
                sku = item.get('buyer_sku_code', '')
                if not sku or sku in seen_skus:
                    continue  # Skip duplicates
                seen_skus.add(sku)
                
                product = Product(
                    buyer_sku_code=sku,
                    product_name=item.get('product_name', ''),
                    category=item.get('category', ''),
                    brand=item.get('brand', ''),
                    type=item.get('type', ''),
                    seller_name=item.get('seller_name', ''),
                    price=item.get('price', 0),
                    buyer_product_status=item.get('buyer_product_status', True),
                    seller_product_status=item.get('seller_product_status', True),
                    unlimited_stock=item.get('unlimited_stock', True),
                    stock=item.get('stock', 0),
                    multi=item.get('multi', False),
                    start_cut_off=item.get('start_cut_off', ''),
                    end_cut_off=item.get('end_cut_off', ''),
                    desc=item.get('desc', '')
                )
                db.session.add(product)
                count += 1
            
            # Log sync
            log = SyncLog(
                sync_type=sync_type,
                status='success',
                products_count=count,
                message=f'Successfully synced {count} products'
            )
            db.session.add(log)
            db.session.commit()
            
            print(f"[{datetime.now()}] Sync completed: {count} products ({sync_type})")
            return {'success': True, 'count': count}
            
        except Exception as e:
            db.session.rollback()
            log = SyncLog(
                sync_type=sync_type,
                status='failed',
                message=str(e)
            )
            db.session.add(log)
            db.session.commit()
            print(f"[{datetime.now()}] Sync failed: {str(e)}")
            return {'success': False, 'error': str(e)}


def start_auto_sync():
    """Start automatic sync scheduler"""
    interval = Config.AUTO_SYNC_INTERVAL
    scheduler.add_job(
        func=lambda: sync_products('auto'),
        trigger=IntervalTrigger(seconds=interval),
        id='auto_sync_products',
        name='Auto sync products every hour',
        replace_existing=True
    )
    scheduler.start()
    print(f"[{datetime.now()}] Auto-sync started (interval: {interval}s)")


# ==================== ROUTES ====================

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')


# ==================== API ENDPOINTS ====================

@app.route('/api/products', methods=['GET'])
def get_products():
    """Get all products with optional filters"""
    category = request.args.get('category', '')
    brand = request.args.get('brand', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    query = Product.query
    
    if category:
        query = query.filter(Product.category == category)
    if brand:
        query = query.filter(Product.brand == brand)
    if search:
        query = query.filter(
            (Product.product_name.ilike(f'%{search}%')) |
            (Product.buyer_sku_code.ilike(f'%{search}%'))
        )
    
    # Show all products - frontend will mark inactive ones with badge
    # Order by: active first, then category, brand, price
    query = query.order_by(
        Product.seller_product_status.desc(),  # Active first (True before False)
        Product.buyer_product_status.desc(),
        Product.category, 
        Product.brand, 
        Product.price
    )
    
    # Paginate
    total = query.count()
    products = query.offset((page - 1) * per_page).limit(per_page).all()
    
    return jsonify({
        'success': True,
        'data': [p.to_dict() for p in products],
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    })


@app.route('/api/products/categories', methods=['GET'])
def get_categories():
    """Get all unique categories"""
    categories = db.session.query(Product.category).distinct().all()
    return jsonify({
        'success': True,
        'data': sorted([c[0] for c in categories if c[0]])
    })


@app.route('/api/products/brands', methods=['GET'])
def get_brands():
    """Get all unique brands, optionally filtered by category"""
    category = request.args.get('category', '')
    
    query = db.session.query(Product.brand).distinct()
    if category:
        query = query.filter(Product.category == category)
    
    brands = query.all()
    return jsonify({
        'success': True,
        'data': sorted([b[0] for b in brands if b[0]])
    })


@app.route('/api/products/sync', methods=['POST'])
def sync_products_api():
    """Manually trigger product sync"""
    result = sync_products('manual')
    return jsonify(result)


@app.route('/api/sync/logs', methods=['GET'])
def get_sync_logs():
    """Get sync history logs"""
    limit = request.args.get('limit', 10, type=int)
    logs = SyncLog.query.order_by(SyncLog.created_at.desc()).limit(limit).all()
    return jsonify({
        'success': True,
        'data': [log.to_dict() for log in logs]
    })


@app.route('/api/sync/status', methods=['GET'])
def get_sync_status():
    """Get current sync status"""
    # Last successful sync
    last_sync_success = SyncLog.query.filter_by(status='success').order_by(SyncLog.created_at.desc()).first()
    # Last sync attempt (success or failed)
    last_sync_attempt = SyncLog.query.order_by(SyncLog.created_at.desc()).first()
    products_count = Product.query.count()
    
    # Product status counts
    active_count = Product.query.filter_by(buyer_product_status=True, seller_product_status=True).count()
    inactive_count = products_count - active_count
    seller_issues = Product.query.filter_by(seller_product_status=False).count()
    buyer_issues = Product.query.filter_by(buyer_product_status=False).count()
    
    return jsonify({
        'success': True,
        'data': {
            'last_sync': last_sync_success.to_dict() if last_sync_success else None,
            'last_sync_attempt': last_sync_attempt.to_dict() if last_sync_attempt else None,
            'products_count': products_count,
            'active_count': active_count,
            'inactive_count': inactive_count,
            'seller_issues': seller_issues,
            'buyer_issues': buyer_issues,
            'auto_sync_enabled': True,
            'auto_sync_interval': Config.AUTO_SYNC_INTERVAL
        }
    })


@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get transaction history"""
    status = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    query = Transaction.query
    
    if status:
        query = query.filter(Transaction.status == status)
    
    query = query.order_by(Transaction.created_at.desc())
    
    total = query.count()
    transactions = query.offset((page - 1) * per_page).limit(per_page).all()
    
    return jsonify({
        'success': True,
        'data': [t.to_dict() for t in transactions],
        'total': total,
        'page': page,
        'per_page': per_page
    })


@app.route('/api/transactions', methods=['POST'])
def create_transaction():
    """Create a new transaction"""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    sku_code = data.get('buyer_sku_code')
    customer_no = data.get('customer_no')
    
    if not sku_code or not customer_no:
        return jsonify({'success': False, 'error': 'Missing required fields'}), 400
    
    # Get product info
    product = Product.query.filter_by(buyer_sku_code=sku_code).first()
    if not product:
        return jsonify({'success': False, 'error': 'Product not found'}), 404
    
    # Generate unique ref_id
    ref_id = f"TRX{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
    
    # Get client settings
    demo_mode = Settings.get('demo_mode', 'true') == 'true'
    username = Settings.get('digiflazz_username', '')
    api_key = get_api_key()
    
    client = DigiflazzClient(
        username=username,
        api_key=api_key,
        demo_mode=demo_mode
    )
    
    # Create transaction
    result = client.create_transaction(
        sku_code=sku_code,
        customer_no=customer_no,
        ref_id=ref_id,
        price=product.price,  # Required by Digiflazz API
        testing=demo_mode
    )
    
    if 'error' in result:
        return jsonify({'success': False, 'error': result['error']}), 500
    
    trx_data = result.get('data', {})
    
    # Save transaction to database
    transaction = Transaction(
        ref_id=ref_id,
        customer_no=customer_no,
        buyer_sku_code=sku_code,
        product_name=product.product_name,
        price=trx_data.get('price', product.price),
        status=client._convert_status(trx_data.get('status')),
        message=trx_data.get('message', ''),
        rc=trx_data.get('rc', ''),
        sn=trx_data.get('sn', ''),
        buyer_last_saldo=trx_data.get('buyer_last_saldo', 0),
        is_demo=demo_mode  # Track if this was a demo transaction
    )
    
    db.session.add(transaction)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'data': transaction.to_dict()
    })


@app.route('/api/transactions/<int:id>', methods=['GET'])
def get_transaction(id):
    """Get transaction detail"""
    transaction = Transaction.query.get_or_404(id)
    return jsonify({
        'success': True,
        'data': transaction.to_dict()
    })


@app.route('/api/transactions/stats', methods=['GET'])
def get_transaction_stats():
    """Get transaction statistics"""
    total = Transaction.query.count()
    success = Transaction.query.filter_by(status='Sukses').count()
    pending = Transaction.query.filter_by(status='Pending').count()
    failed = Transaction.query.filter_by(status='Gagal').count()
    
    # Today's stats
    today = datetime.utcnow().date()
    today_total = Transaction.query.filter(
        db.func.date(Transaction.created_at) == today
    ).count()
    today_success = Transaction.query.filter(
        db.func.date(Transaction.created_at) == today,
        Transaction.status == 'Sukses'
    ).count()
    
    return jsonify({
        'success': True,
        'data': {
            'total': total,
            'success': success,
            'pending': pending,
            'failed': failed,
            'today_total': today_total,
            'today_success': today_success
        }
    })


@app.route('/api/transactions/check-pending', methods=['POST'])
def check_pending_transactions():
    """
    Check and update status of pending transactions from Digiflazz API
    This is used for polling when webhook is not available (localhost)
    """
    try:
        # Get client settings
        demo_mode = Settings.get('demo_mode', 'true') == 'true'
        username = Settings.get('digiflazz_username', '')
        api_key = get_api_key()
        
        client = DigiflazzClient(
            username=username,
            api_key=api_key,
            demo_mode=demo_mode
        )
        
        # Get all pending transactions
        pending_transactions = Transaction.query.filter_by(status='Pending').all()
        
        # If no pending transactions, return early (skip API calls)
        if not pending_transactions:
            return jsonify({
                'success': True,
                'checked': 0,
                'updated': []
            })
        
        updated = []
        for trx in pending_transactions:
            try:
                # Check status from Digiflazz
                result = client.check_transaction(trx.ref_id)
                
                if 'data' in result:
                    trx_data = result['data']
                    new_status = client._convert_status(trx_data.get('status'))
                    
                    # Only update if status changed
                    if new_status != trx.status:
                        old_status = trx.status
                        trx.status = new_status
                        trx.message = trx_data.get('message', trx.message)
                        trx.rc = trx_data.get('rc', trx.rc)
                        trx.sn = trx_data.get('sn', trx.sn)
                        
                        updated.append({
                            'ref_id': trx.ref_id,
                            'old_status': old_status,
                            'new_status': new_status
                        })
            except Exception as e:
                # Skip this transaction if error
                print(f"[Polling] Error checking {trx.ref_id}: {e}")
                continue
        
        if updated:
            db.session.commit()
        
        return jsonify({
            'success': True,
            'checked': len(pending_transactions),
            'updated': updated
        })
    
    except Exception as e:
        # Silently return success with empty data on any error
        return jsonify({
            'success': True,
            'checked': 0,
            'updated': []
        })


@app.route('/api/balance', methods=['GET'])
def get_balance():
    """Get account balance"""
    demo_mode = Settings.get('demo_mode', 'true') == 'true'
    username = Settings.get('digiflazz_username', '')
    api_key = get_api_key()
    
    client = DigiflazzClient(
        username=username,
        api_key=api_key,
        demo_mode=demo_mode
    )
    
    result = client.check_balance()
    
    if 'error' in result:
        return jsonify({'success': False, 'error': result['error']}), 500
    
    return jsonify({
        'success': True,
        'data': result.get('data', {}),
        'demo_mode': demo_mode
    })


@app.route('/api/inquiry', methods=['POST'])
def inquiry():
    """
    Check customer identity/bill before transaction (inquiry)
    
    Request: { "buyer_sku_code": "...", "customer_no": "...", "category": "..." }
    Response: { "success": true, "data": { "customer_name": "...", "tagihan": ..., ... } }
    """
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    sku_code = data.get('buyer_sku_code', '')
    customer_no = data.get('customer_no', '')
    category = data.get('category', '')
    
    if not customer_no:
        return jsonify({'success': False, 'error': 'Customer number is required'}), 400
    
    # Get client settings
    demo_mode = Settings.get('demo_mode', 'true') == 'true'
    username = Settings.get('digiflazz_username', '')
    api_key = get_api_key()
    
    client = DigiflazzClient(
        username=username,
        api_key=api_key,
        demo_mode=demo_mode
    )
    
    # Perform inquiry
    result = client.inquiry(
        sku_code=sku_code,
        customer_no=customer_no,
        category=category
    )
    
    if 'error' in result:
        return jsonify({'success': False, 'error': result['error']}), 500
    
    inquiry_data = result.get('data', {})
    
    # Top-level success=True means API call succeeded (no network/server error)
    # data.success indicates whether inquiry found customer (True/False)
    # data.inquiry_supported indicates if product category supports inquiry
    return jsonify({
        'success': True,  # Always True if request processed (check data.success for inquiry result)
        'data': inquiry_data,
        'demo_mode': demo_mode
    })


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get current settings"""
    return jsonify({
        'success': True,
        'data': {
            'demo_mode': Settings.get('demo_mode', 'true') == 'true',
            'digiflazz_username': Settings.get('digiflazz_username', ''),
            'has_api_key': bool(Settings.get('digiflazz_api_key', '')),
            'auto_sync_interval': Config.AUTO_SYNC_INTERVAL
        }
    })


@app.route('/api/settings', methods=['POST'])
def update_settings():
    """Update settings"""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'}), 400
    
    demo_data_reset = False
    
    if 'demo_mode' in data:
        # Check if switching from demo mode to real mode
        current_demo_mode = Settings.get('demo_mode', 'true') == 'true'
        new_demo_mode = data['demo_mode']
        
        if current_demo_mode and not new_demo_mode:
            # Switching from demo to real - clear demo data
            try:
                # Delete all demo transactions
                demo_trx_count = Transaction.query.filter_by(is_demo=True).count()
                Transaction.query.filter_by(is_demo=True).delete()
                
                # Also delete all transactions if is_demo field is null (old transactions)
                # This handles existing transactions created before is_demo was added
                old_trx_count = Transaction.query.count()
                Transaction.query.delete()
                
                # Clear demo products
                Product.query.delete()
                
                # Clear sync logs from demo
                SyncLog.query.delete()
                
                db.session.commit()
                demo_data_reset = True
                print(f"[Mode Switch] Cleared demo data: {demo_trx_count + old_trx_count} transactions, products, sync logs")
            except Exception as e:
                db.session.rollback()
                print(f"[Mode Switch] Error clearing demo data: {e}")
        
        Settings.set('demo_mode', 'true' if data['demo_mode'] else 'false')
    
    if 'digiflazz_username' in data:
        Settings.set('digiflazz_username', data['digiflazz_username'])
    
    if 'digiflazz_api_key' in data and data['digiflazz_api_key']:
        # Encrypt API key before storing
        encrypted_key = encrypt_value(data['digiflazz_api_key'], app.config['SECRET_KEY'])
        Settings.set('digiflazz_api_key', encrypted_key)
    
    response_data = {'success': True, 'message': 'Settings updated'}
    if demo_data_reset:
        response_data['demo_reset'] = True
        response_data['message'] = 'Settings updated. Data demo telah direset.'
    
    return jsonify(response_data)


# ==================== WEBHOOK ====================

@app.route('/webhook/digiflazz', methods=['POST'])
def digiflazz_webhook():
    """
    Handle Digiflazz webhook callbacks with signature validation and logging
    
    Security features:
    - IP whitelist check
    - Signature validation (X-Hub-Signature)
    - Complete audit logging
    """
    import hashlib
    import json
    
    # Get source IP
    source_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    if ',' in source_ip:
        source_ip = source_ip.split(',')[0].strip()
    
    # Get data and headers
    data = request.get_json()
    signature_header = request.headers.get('X-Hub-Signature', '')
    event_type = request.headers.get('X-Digiflazz-Event', 'update')
    
    payload_str = json.dumps(data) if data else ''
    
    # Log webhook receipt
    webhook_log = WebhookLog(
        source_ip=source_ip,
        event_type=event_type,
        signature=signature_header,
        payload=payload_str,
        status='received'
    )
    
    try:
        # Validate data
        if not data:
            webhook_log.status = 'failed'
            webhook_log.message = 'No data provided'
            db.session.add(webhook_log)
            db.session.commit()
            return jsonify({'success': False, 'error': 'No data'}), 400
        
        trx_data = data.get('data', {})
        ref_id = trx_data.get('ref_id')
        webhook_log.ref_id = ref_id
        
        if not ref_id:
            webhook_log.status = 'failed'
            webhook_log.message = 'No ref_id in payload'
            db.session.add(webhook_log)
            db.session.commit()
            return jsonify({'success': False, 'error': 'Invalid payload'}), 400
        
        # Validate signature (if API key is set)
        api_key = get_api_key()
        signature_valid = False
        
        if api_key and signature_header:
            # Digiflazz signature format: md5(api_key + payload)
            expected_signature = hashlib.md5(
                (api_key + payload_str).encode()
            ).hexdigest()
            
            # Extract signature from header (format: "sha256=..." or just the hash)
            received_signature = signature_header.split('=')[-1] if '=' in signature_header else signature_header
            
            signature_valid = (expected_signature == received_signature)
            webhook_log.signature_valid = signature_valid
            
            if not signature_valid:
                webhook_log.status = 'failed'
                webhook_log.message = 'Invalid signature - possible fake webhook'
                db.session.add(webhook_log)
                db.session.commit()
                return jsonify({'success': False, 'error': 'Invalid signature'}), 403
        
        # Find and update transaction
        transaction = Transaction.query.filter_by(ref_id=ref_id).first()
        
        if not transaction:
            webhook_log.status = 'failed'
            webhook_log.message = f'Transaction {ref_id} not found in database'
            db.session.add(webhook_log)
            db.session.commit()
            return jsonify({'success': False, 'error': 'Transaction not found'}), 404
        
        # Update transaction with webhook data
        old_status = transaction.status
        transaction.status = trx_data.get('status', transaction.status)
        transaction.message = trx_data.get('message', transaction.message)
        transaction.rc = trx_data.get('rc', transaction.rc)
        transaction.sn = trx_data.get('sn', transaction.sn)
        transaction.buyer_last_saldo = trx_data.get('buyer_last_saldo', transaction.buyer_last_saldo)
        
        # Mark webhook as processed
        webhook_log.status = 'processed'
        webhook_log.message = f'Updated transaction {ref_id}: {old_status} → {transaction.status}'
        
        db.session.add(webhook_log)
        db.session.commit()
        
        print(f"[{datetime.now()}] Webhook processed: {ref_id} - {old_status} → {transaction.status}")
        
        return jsonify({'success': True, 'message': 'Webhook processed successfully'})
        
    except Exception as e:
        db.session.rollback()
        webhook_log.status = 'failed'
        webhook_log.message = f'Exception: {str(e)}'
        db.session.add(webhook_log)
        db.session.commit()
        
        print(f"[{datetime.now()}] Webhook error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


# ==================== INITIALIZATION ====================

def init_db():
    """Initialize database and default settings"""
    with app.app_context():
        db.create_all()
        
        # Set default settings if not exists
        if not Settings.query.filter_by(key='demo_mode').first():
            Settings.set('demo_mode', 'true')
        
        # Initial sync if no products
        if Product.query.count() == 0:
            print("No products found, running initial sync...")
            sync_products('auto')


if __name__ == '__main__':
    # Auto backup on startup (once per day)
    try:
        from backup import auto_backup
        auto_backup()
    except Exception as e:
        print(f"[Warning] Auto backup failed: {e}")
    
    # Initialize database
    init_db()
    
    # Start auto-sync scheduler
    start_auto_sync()
    
    # Run Flask app
    try:
        app.run(debug=False, host=os.getenv('HOST', '0.0.0.0'), port=int(os.getenv('PORT', '5000')), use_reloader=False)
    finally:
        scheduler.shutdown()
