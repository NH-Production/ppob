"""
Script untuk sync produk langsung dari API Digiflazz ke database
Menggunakan credentials dari Settings database
"""
import requests
import hashlib
from app import app, db, get_api_key
from models import Product, Settings

def sync_products():
    """Sync products from Digiflazz API to local database"""
    with app.app_context():
        # Get credentials from database
        username = Settings.get('digiflazz_username')
        api_key = get_api_key()
        
        if not username or not api_key:
            print('❌ Error: Username atau API Key belum diatur!')
            print('   Silakan atur di Settings website terlebih dahulu.')
            return
        
        print(f'Username: {username}')
        print(f'API Key: {api_key[:10]}...{api_key[-5:]}')
        
        # Generate signature
        sign = hashlib.md5(f'{username}{api_key}pricelist'.encode()).hexdigest()
        
        # Fetch products from API
        data = {'cmd': 'prepaid', 'username': username, 'sign': sign}
        print('\nMengambil produk dari Digiflazz API...')
        
        try:
            response = requests.post('https://api.digiflazz.com/v1/price-list', json=data, timeout=30)
            result = response.json()
        except Exception as e:
            print(f'❌ Error request: {e}')
            return
        
        products = result.get('data', [])
        
        # Check for API error
        if isinstance(products, dict):
            rc = products.get('rc', '??')
            message = products.get('message', 'Unknown error')
            print(f'❌ API Error (RC {rc}): {message}')
            return
        
        print(f'✅ Berhasil ambil {len(products)} produk dari API')
        
        # Clear existing products
        Product.query.delete()
        db.session.commit()
        print('🗑️ Database produk dikosongkan')
        
        # Insert new products
        count = 0
        errors = 0
        
        for p in products:
            try:
                prod = Product(
                    buyer_sku_code=p.get('buyer_sku_code', ''),
                    product_name=p.get('product_name', ''),
                    category=p.get('category', ''),
                    brand=p.get('brand', ''),
                    type=p.get('type', ''),
                    seller_name=p.get('seller_name', ''),
                    price=p.get('price', 0),
                    buyer_product_status=p.get('buyer_product_status', True),
                    seller_product_status=p.get('seller_product_status', True),
                    unlimited_stock=p.get('unlimited_stock', True),
                    stock=p.get('stock', 0),
                    multi=p.get('multi', False),
                    start_cut_off=p.get('start_cut_off', ''),
                    end_cut_off=p.get('end_cut_off', ''),
                    desc=p.get('desc', '')
                )
                db.session.add(prod)
                count += 1
            except Exception as e:
                errors += 1
                print(f'⚠️ Error inserting product: {e}')
        
        db.session.commit()
        print(f'\n✅ Selesai! Inserted: {count}, Errors: {errors}')

if __name__ == '__main__':
    sync_products()
