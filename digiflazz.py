"""
Digiflazz API Client
Supports demo mode and real API integration
"""
import hashlib
import requests
import random
from datetime import datetime
from config import Config


class DigiflazzClient:
    """Client for Digiflazz API with demo mode support"""
    
    def __init__(self, username=None, api_key=None, demo_mode=None):
        self.username = username or Config.DIGIFLAZZ_USERNAME
        self.api_key = api_key or Config.DIGIFLAZZ_API_KEY
        self.base_url = Config.DIGIFLAZZ_BASE_URL
        self.demo_mode = demo_mode if demo_mode is not None else Config.DEMO_MODE
        self._is_dev_key = self._check_is_dev_key()
    
    def _check_is_dev_key(self):
        """Check if API key is a development key (starts with 'dev-')"""
        if self.api_key:
            return str(self.api_key).lower().startswith('dev-')
        return False
    
    def is_dev_key(self):
        """Return True if using development API key"""
        return self._is_dev_key
    
    def validate_key_for_production(self):
        """
        Validate API key for production use.
        Returns (is_valid, error_message)
        
        Rules:
        - Demo Mode ON: Dev key allowed (will use testing=true)
        - Demo Mode OFF: Dev key NOT allowed (requires production key)
        """
        if not self.demo_mode and self._is_dev_key:
            return False, "Development Key tidak bisa digunakan untuk transaksi nyata. Gunakan Production Key atau aktifkan Demo Mode."
        return True, None
    
    def _generate_signature(self, ref_id=''):
        """Generate MD5 signature: md5(username + api_key + ref_id)"""
        text = f"{self.username}{self.api_key}{ref_id}"
        return hashlib.md5(text.encode()).hexdigest()
    
    def _make_request(self, endpoint, data):
        """Make HTTP POST request to Digiflazz API"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        try:
            response = requests.post(url, json=data, headers=headers, timeout=30)
            
            # Digiflazz returns 400 for business errors (saldo kurang, signature salah, etc)
            # but still with valid JSON - so we should parse the response regardless
            try:
                return response.json()
            except:
                # If JSON parsing fails, return error with status code
                return {'error': f'{response.status_code} {response.reason} for url: {url}'}
                
        except requests.exceptions.RequestException as e:
            return {'error': str(e)}
    
    def _convert_status(self, status):
        """
        Convert Digiflazz status to app format
        
        Digiflazz Prabayar returns numeric status:
        - 0 = Sedang Diproses (Pending)
        - 1 = Sukses
        - 2 = Gagal
        
        But also sometimes returns string status like 'Sukses', 'Pending', 'Gagal'
        """
        if status is None:
            return 'Pending'
        
        # Handle numeric status from Digiflazz
        if isinstance(status, int) or (isinstance(status, str) and status.isdigit()):
            status_int = int(status)
            if status_int == 0:
                return 'Pending'
            elif status_int == 1:
                return 'Sukses'
            elif status_int == 2:
                return 'Gagal'
        
        # Handle string status (already in correct format)
        status_str = str(status).lower()
        if 'sukses' in status_str or 'success' in status_str:
            return 'Sukses'
        elif 'gagal' in status_str or 'fail' in status_str:
            return 'Gagal'
        elif 'pending' in status_str or 'proses' in status_str:
            return 'Pending'
        
        # Default to Pending if unknown
        return 'Pending'
    
    # ==================== DEMO DATA ====================
    
    def _get_demo_products(self):
        """Generate complete demo products for all Digiflazz categories"""
        products = []
        
        def add_product(name, category, brand, ptype, price, sku, desc=''):
            products.append({
                'product_name': name, 'category': category, 'brand': brand, 'type': ptype,
                'seller_name': 'Digiflazz Demo', 'price': price, 'buyer_sku_code': sku,
                'buyer_product_status': True, 'seller_product_status': True,
                'unlimited_stock': True, 'stock': 0, 'multi': False,
                'start_cut_off': '', 'end_cut_off': '', 'desc': desc or name
            })
        
        # ========== PRABAYAR ==========
        # 1. Pulsa
        for op, code in [('TELKOMSEL','tsel'),('INDOSAT','isat'),('XL','xl'),('AXIS','axis'),('TRI','tri'),('SMARTFREN','sf')]:
            for nom in [5000,10000,15000,20000,25000,50000,100000]:
                add_product(f'{op} {nom//1000}K', 'Pulsa', op, 'Umum', nom+random.randint(100,500), f'{code}{nom//1000}')
        
        # 2. Data
        for op, code in [('TELKOMSEL','tsel'),('INDOSAT','isat'),('XL','xl'),('AXIS','axis')]:
            for pkg, price in [('1GB',6500),('3GB',15000),('5GB',25000),('10GB',50000),('25GB',100000)]:
                add_product(f'{op} {pkg} 30 Hari', 'Data', op, 'Paket Data', price, f'{code}d{price//1000}')
        
        # 3. Games
        games = [('MOBILE LEGENDS','ml'),('FREE FIRE','ff'),('PUBG MOBILE','pubg'),('GENSHIN IMPACT','gi'),('VALORANT','vp'),('HONKAI STAR RAIL','hsr'),('ARENA OF VALOR','aov'),('CALL OF DUTY','cod'),('POINT BLANK','pb'),('RAGNAROK','ro')]
        for g, c in games:
            for amt, p in [(50,7500),(100,15000),(300,45000),(500,75000),(1000,150000)]:
                add_product(f'{g} {amt}', 'Games', g, 'Voucher', p, f'{c}{amt}')
        
        # 4. Voucher
        for v in [('GOOGLE PLAY','gplay'),('STEAM WALLET','steam'),('PLAYSTATION','psn'),('NETFLIX','netflix'),('SPOTIFY','spotify'),('DISCORD','discord'),('APPLE','apple')]:
            for nom in [50000,100000,150000,300000,500000]:
                add_product(f'{v[0]} {nom//1000}K', 'Voucher', v[0], 'Voucher', nom+2000, f'{v[1]}{nom//1000}')
        
        # 5. E-Money
        for em in [('GOPAY','gopay'),('OVO','ovo'),('DANA','dana'),('SHOPEEPAY','spay'),('LINKAJA','linkaja'),('ISAKU','isaku'),('SAKUKU','sakuku')]:
            for nom in [10000,20000,50000,100000,200000,500000]:
                add_product(f'{em[0]} {nom//1000}K', 'E-Money', em[0], 'Top Up', nom+1500, f'{em[1]}{nom//1000}')
        
        # 6. PLN Token
        for nom in [20000,50000,100000,200000,500000,1000000]:
            add_product(f'Token PLN {nom//1000}K', 'PLN', 'PLN', 'Token', nom+2500, f'pln{nom//1000}')
        
        # 7. Paket SMS & Telpon
        for op in ['TELKOMSEL','INDOSAT','XL']:
            for pkg, p in [('100 SMS',5000),('500 Menit',25000),('Unlimited',50000)]:
                add_product(f'{op} {pkg}', 'Paket SMS & Telpon', op, 'Paket', p, f'{op.lower()[:4]}sms{p//1000}')
        
        # 8. Masa Aktif
        for op in ['TELKOMSEL','INDOSAT','XL','AXIS','TRI']:
            for d, p in [(30,10000),(60,18000),(90,25000),(365,85000)]:
                add_product(f'{op} Masa Aktif {d} Hari', 'Masa Aktif', op, 'Masa Aktif', p, f'{op.lower()[:4]}ma{d}')
        
        # 9. Streaming
        for sv in [('NETFLIX','netflix'),('DISNEY+','disney'),('VIDIO','vidio'),('VISIONPLUS','vplus'),('WETV','wetv'),('VIVO','vivo')]:
            for dur, p in [('1 Bulan',50000),('3 Bulan',135000),('1 Tahun',500000)]:
                add_product(f'{sv[0]} {dur}', 'Streaming', sv[0], 'Langganan', p, f'{sv[1]}{p//1000}')
        
        # 10. TV
        for tv in [('K-VISION','kvision'),('TRANSVISION','trans'),('TOPAS TV','topas'),('NUSANTARA','nusa'),('BIG TV','bigtv')]:
            for pkg, p in [('Basic',50000),('Premium',150000)]:
                add_product(f'{tv[0]} {pkg}', 'TV', tv[0], 'Paket TV', p, f'{tv[1]}{p//1000}')
        
        # 11. Aktivasi Voucher
        for v in [('GARENA','garena'),('UNIPIN','unipin'),('CODASHOP','coda')]:
            for nom in [10000,25000,50000,100000]:
                add_product(f'{v[0]} Voucher {nom//1000}K', 'Aktivasi Voucher', v[0], 'Voucher', nom+1000, f'{v[1]}v{nom//1000}')
        
        # 12. eSIM
        for op in [('TELKOMSEL','tsel'),('INDOSAT','isat'),('XL','xl')]:
            add_product(f'{op[0]} eSIM', 'eSIM', op[0], 'eSIM', 25000, f'{op[1]}esim')
        
        # 13. Aktivasi Perdana
        for op in [('TELKOMSEL','tsel'),('INDOSAT','isat'),('XL','xl'),('AXIS','axis'),('TRI','tri')]:
            add_product(f'Perdana {op[0]}', 'Aktivasi Perdana', op[0], 'Perdana', 15000, f'{op[1]}perdana')
        
        # 14. Media Sosial (Bundling)
        for op in ['TELKOMSEL','INDOSAT','XL']:
            for app in ['WhatsApp','Instagram','TikTok','YouTube']:
                add_product(f'{op} {app} 30 Hari', 'Media Sosial', op, 'Bundling', 15000, f'{op.lower()[:4]}{app.lower()[:4]}')
        
        # 15. Bundling
        for op in ['TELKOMSEL','INDOSAT']:
            for pkg, p in [('Combo 5GB+100Menit',35000),('Super Combo 15GB',75000)]:
                add_product(f'{op} {pkg}', 'Bundling', op, 'Bundling', p, f'{op.lower()[:4]}bundle{p//1000}')
        
        # 16. Gas (PGN)
        add_product('Gas PGN', 'Gas', 'PGN', 'Tagihan', 2500, 'pgn')
        
        # 17. International Top Up
        for country, c in [('Malaysia','my'),('Philippines','ph'),('Singapore','sg'),('Thailand','th'),('Vietnam','vn'),('China','cn')]:
            for nom in [50000,100000,200000]:
                add_product(f'{country} Top Up {nom//1000}K', f'{country} TOPUP', country.upper(), 'International', nom+5000, f'{c}topup{nom//1000}')
        
        # ========== PASCABAYAR ==========
        # PLN Pascabayar
        add_product('PLN Pascabayar', 'PLN Pascabayar', 'PLN', 'Tagihan', 2500, 'plnpasca')
        add_product('PLN Non-Taglis', 'PLN Nontaglis', 'PLN', 'Tagihan', 2500, 'plnnontaglis')
        
        # PDAM
        for kota in ['Jakarta','Surabaya','Bandung','Semarang','Medan','Makassar','Yogyakarta','Denpasar']:
            add_product(f'PDAM {kota}', 'PDAM', 'PDAM', 'Tagihan', 2500, f'pdam{kota.lower()[:4]}')
        
        # HP Pascabayar
        for op in ['TELKOMSEL','INDOSAT','XL','TRI','SMARTFREN']:
            add_product(f'{op} Pascabayar', 'HP Pascabayar', op, 'Tagihan', 2500, f'{op.lower()[:4]}pasca')
        
        # Internet Pascabayar
        for isp in ['INDIHOME','BIZNET','MYREPUBLIC','FIRSTMEDIA','MNC PLAY','ICONNET','CBN']:
            add_product(f'{isp} Internet', 'Internet Pascabayar', isp, 'Tagihan', 2500, f'{isp.lower()[:4]}net')
        
        # BPJS
        add_product('BPJS Kesehatan', 'BPJS Kesehatan', 'BPJS', 'Tagihan', 2500, 'bpjskes')
        add_product('BPJS Ketenagakerjaan', 'BPJS Ketenagakerjaan', 'BPJSTK', 'Tagihan', 2500, 'bpjstk')
        
        # Multifinance
        for fin in ['ADIRA','FIF','BAF','WOM','MEGA','MANDIRI TUNAS','BCA FINANCE','TOYOTA ASTRA']:
            add_product(f'{fin} Finance', 'Multifinance', fin, 'Tagihan', 2500, f'{fin.lower().replace(" ","")[:6]}fin')
        
        # PBB
        for kota in ['Jakarta','Surabaya','Bandung','Semarang','Medan','Makassar']:
            add_product(f'PBB {kota}', 'PBB', 'PBB', 'Tagihan', 2500, f'pbb{kota.lower()[:4]}')
        
        # Gas Negara
        add_product('Gas Negara (PGN)', 'Gas Negara', 'PGN', 'Tagihan', 2500, 'pgnpasca')
        
        # TV Pascabayar
        for tv in ['INDOVISION','TRANSVISION','TOPAS TV','K-VISION','BIG TV','NUSANTARA HD']:
            add_product(f'{tv} Tagihan', 'TV Pascabayar', tv, 'Tagihan', 2500, f'{tv.lower().replace(" ","")[:6]}tv')
        
        # SAMSAT
        for prov in ['JATIM','JATENG','JABAR','DKI','BALI','SUMUT','SULSEL']:
            add_product(f'SAMSAT {prov}', 'SAMSAT', 'SAMSAT', 'Tagihan', 5000, f'samsat{prov.lower()}')
        
        # Telkomsel Omni, Indosat Only4u, Tri CuanMax, XL Axis Cuanku, by.U
        add_product('Telkomsel Omni', 'Telkomsel Omni', 'TELKOMSEL', 'Tagihan', 2500, 'tselomni')
        add_product('Indosat Only4u', 'Indosat Only4u', 'INDOSAT', 'Tagihan', 2500, 'isatonly4u')
        add_product('Tri CuanMax', 'Tri CuanMax', 'TRI', 'Tagihan', 2500, 'tricuanmax')
        add_product('XL Axis Cuanku', 'XL Axis Cuanku', 'XL', 'Tagihan', 2500, 'xlcuanku')
        add_product('by.U Tagihan', 'by.U', 'TELKOMSEL', 'Tagihan', 2500, 'byu')
        
        # E-Money Pascabayar
        add_product('E-Toll Mandiri', 'E-Money', 'MANDIRI', 'Tagihan', 1500, 'etollmandiri')
        add_product('Flazz BCA', 'E-Money', 'BCA', 'Tagihan', 1500, 'flazzbca')
        add_product('Brizzi BRI', 'E-Money', 'BRI', 'Tagihan', 1500, 'brizzibri')
        
        return products
    
    def _get_demo_transaction_result(self, sku_code, customer_no, ref_id):
        """Generate demo transaction result based on customer_no pattern"""
        base_response = {
            'ref_id': ref_id,
            'customer_no': customer_no,
            'buyer_sku_code': sku_code,
            'buyer_last_saldo': random.randint(500000, 10000000),
            'price': 10000,
            'tele': '@digiflazz_demo',
            'wa': '081234567890'
        }
        
        # Test case patterns from Digiflazz documentation
        if customer_no.endswith('0'):  # Success
            return {
                **base_response,
                'message': 'Transaksi Sukses',
                'status': 'Sukses',
                'rc': '00',
                'sn': f'SN{datetime.now().strftime("%Y%m%d%H%M%S")}{random.randint(1000, 9999)}'
            }
        elif customer_no.endswith('2'):  # Failed
            return {
                **base_response,
                'message': 'Transaksi Gagal - Nomor tidak valid',
                'status': 'Gagal',
                'rc': '02',
                'sn': ''
            }
        elif customer_no.endswith('3'):  # Pending
            return {
                **base_response,
                'message': 'Transaksi sedang diproses',
                'status': 'Pending',
                'rc': '03',
                'sn': ''
            }
        else:
            # Random result for other numbers
            outcomes = [
                ('Transaksi Sukses', 'Sukses', '00', f'SN{datetime.now().strftime("%Y%m%d%H%M%S")}{random.randint(1000, 9999)}'),
                ('Transaksi sedang diproses', 'Pending', '03', ''),
            ]
            outcome = random.choice(outcomes)
            return {
                **base_response,
                'message': outcome[0],
                'status': outcome[1],
                'rc': outcome[2],
                'sn': outcome[3]
            }
    
    def _get_demo_inquiry_result(self, sku_code, customer_no, category=''):
        """Generate demo inquiry result based on customer_no pattern and category"""
        import random
        
        # Demo nicknames for games
        game_nicknames = [
            "PLAYER★LEGEND", "ProGamer123", "ShadowKnight", "DiamondKing♠",
            "MobileWarrior", "TopGlobal★ML", "RankPusher99", "MyStic☆Hunter",
            "EpicPlayer", "NightStalker", "DragonSlayer", "PhoenixRising"
        ]
        
        # Demo names for PLN/PDAM/BPJS
        customer_names = [
            "BUDI SANTOSO", "AHMAD HIDAYAT", "SITI RAHAYU", "JOKO WIDODO",
            "RINA MARLINA", "DEDI SUPRIADI", "DEWI LESTARI", "AGUS PRATAMA",
            "MARIA KRISTINA", "BAMBANG SUTRISNO", "FITRI HANDAYANI", "HENDRA WIJAYA"
        ]
        
        # Determine category from SKU if not provided
        sku_lower = sku_code.lower()
        if not category:
            if any(g in sku_lower for g in ['ml', 'ff', 'pubg', 'gi', 'aov', 'cod', 'hsr', 'vp']):
                category = 'Games'
            elif 'pln' in sku_lower and 'pasca' not in sku_lower:
                category = 'PLN'
            elif 'pdam' in sku_lower:
                category = 'PDAM'
            elif 'bpjs' in sku_lower:
                category = 'BPJS'
            elif any(p in sku_lower for p in ['pasca', 'internet', 'tv']):
                category = 'Pascabayar'
            elif any(sku_lower.startswith(prefix) for prefix in ['tsel', 'isat', 'xl', 'axis', 'tri', 'sf', 'smart']):
                # Pulsa/Data products - check prefix to avoid false matches like 'axis' matching 'isat'
                category = 'Pulsa'
        
        # Check if category supports inquiry
        # Categories that DON'T support inquiry in real Digiflazz
        unsupported_categories = [
            'Pulsa', 'Data', 'Paket SMS & Telpon', 'Masa Aktif', 'Streaming',
            'Voucher', 'E-Money', 'Aktivasi Voucher', 'eSIM', 'Aktivasi Perdana',
            'Media Sosial', 'Bundling', 'International'
        ]
        
        if category in unsupported_categories:
            return {
                'success': False,
                'rc': '99',
                'message': 'Inquiry tidak didukung untuk produk ini',
                'customer_name': None,
                'inquiry_supported': False
            }
        
        # Test patterns based on last digit (for supported categories)
        last_digit = customer_no[-1] if customer_no else '0'
        
        # Pattern: ends with 2 = not found
        if last_digit == '2':
            return {
                'success': False,
                'rc': '02',
                'message': 'ID Pelanggan tidak ditemukan',
                'customer_name': None,
                'inquiry_supported': True
            }
        
        # Pattern: ends with 9 = generic inquiry error (simulates server issue)
        if last_digit == '9':
            return {
                'success': False,
                'rc': '99',
                'message': 'Inquiry tidak tersedia saat ini',
                'customer_name': None,
                'inquiry_supported': True
            }
        
        # Success cases
        base_response = {
            'success': True,
            'rc': '00',
            'message': 'INQUIRY SUCCESS',
            'inquiry_supported': True,
            'customer_no': customer_no
        }
        
        if category == 'Games':
            nickname = random.choice(game_nicknames)
            # Extract zone from customer_no if available
            zone = customer_no[-4:] if len(customer_no) > 8 else '1234'
            return {
                **base_response,
                'customer_name': nickname,
                'zone_id': zone,
                'user_id': customer_no[:-4] if len(customer_no) > 8 else customer_no,
                'category': 'Games'
            }
        
        elif category == 'PLN':
            name = random.choice(customer_names)
            segments = ['R1/450VA', 'R1/900VA', 'R1/1300VA', 'R1/2200VA', 'R2/3500VA', 'R3/6600VA']
            return {
                **base_response,
                'customer_name': name,
                'segment': random.choice(segments),
                'power': random.choice(['450', '900', '1300', '2200', '3500']),
                'category': 'PLN'
            }
        
        elif category in ['BPJS', 'BPJS Kesehatan', 'BPJS Ketenagakerjaan']:
            name = random.choice(customer_names)
            bill = random.randint(1, 6) * 50000  # 50k - 300k
            return {
                **base_response,
                'customer_name': name,
                'tagihan': bill,
                'periode': f"{random.randint(1, 3)} Bulan",
                'category': 'BPJS'
            }
        
        elif category == 'PDAM':
            name = random.choice(customer_names)
            bill = random.randint(25, 250) * 1000  # 25k - 250k
            return {
                **base_response,
                'customer_name': name,
                'tagihan': bill,
                'kubikasi': f"{random.randint(5, 50)} m³",
                'category': 'PDAM'
            }
        
        elif category in ['Pascabayar', 'HP Pascabayar', 'Internet Pascabayar', 'TV Pascabayar']:
            name = random.choice(customer_names)
            bill = random.randint(50, 500) * 1000  # 50k - 500k
            return {
                **base_response,
                'customer_name': name,
                'tagihan': bill,
                'category': 'Pascabayar'
            }
        
        else:
            # Default: just return name
            return {
                **base_response,
                'customer_name': random.choice(customer_names),
                'category': category or 'Lainnya'
            }
    
    def inquiry(self, sku_code, customer_no, category=''):
        """
        Check customer identity/bill info before transaction (inquiry)
        
        Based on Digiflazz documentation:
        - PLN: uses inquiry-pln endpoint with sign = md5(username + apiKey + customer_no)
        - Pascabayar: uses inq-pasca command with sign = md5(username + apiKey + ref_id)
        - Prepaid (Games, Pulsa, Data): NO inquiry supported
        
        Args:
            sku_code: Product SKU code
            customer_no: Customer ID/number
            category: Product category (optional, will be inferred from SKU)
        
        Returns:
            Customer name, bill amount (for postpaid), etc.
        """
        if self.demo_mode:
            result = self._get_demo_inquiry_result(sku_code, customer_no, category)
            return {'data': result}
        
        # Determine category if not provided
        sku_lower = sku_code.lower() if sku_code else ''
        detected_category = category.lower() if category else ''
        
        # Detect if this is PLN prepaid (token) - uses inquiry-pln
        is_pln_prepaid = ('pln' in sku_lower and 'pasca' not in sku_lower) or detected_category == 'pln'
        
        # Detect if this is a prepaid product (games, pulsa, data, voucher, e-money)
        # Prepaid products do NOT support inquiry in Digiflazz
        prepaid_prefixes = ['ml', 'ff', 'pubg', 'gi', 'aov', 'cod', 'hsr', 'vp', 'pb', 'ro',
                           'tsel', 'isat', 'xl', 'axis', 'tri', 'sf', 'smart',
                           'gopay', 'ovo', 'dana', 'spay', 'linkaja']
        is_prepaid_game = any(sku_lower.startswith(prefix) for prefix in prepaid_prefixes) or detected_category.lower() == 'games'
        
        prepaid_categories = ['pulsa', 'data', 'games', 'voucher', 'e-money', 'streaming', 
                             'paket sms', 'masa aktif', 'bundling', 'media sosial']
        is_prepaid_category = any(cat in detected_category for cat in prepaid_categories)
        
        # Return "not supported" for prepaid products (except PLN Token)
        if (is_prepaid_game or is_prepaid_category) and not is_pln_prepaid:
            return {
                'data': {
                    'success': False,
                    'rc': '99',
                    'message': 'Inquiry tidak didukung untuk produk prabayar (prepaid)',
                    'customer_name': None,
                    'inquiry_supported': False
                }
            }
        
        # PLN Token (Prepaid) uses inquiry-pln endpoint
        # Signature format: md5(username + apiKey + customer_no)
        if is_pln_prepaid:
            data = {
                'customer_no': customer_no,
                'username': self.username,
                'sign': self._generate_signature(customer_no)  # Uses customer_no for PLN inquiry!
            }
            response = self._make_request('inquiry-pln', data)
            
        else:
            # Pascabayar (postpaid) uses inq-pasca command on transaction endpoint
            # Signature format: md5(username + apiKey + ref_id)
            ref_id = f"INQ{datetime.now().strftime('%Y%m%d%H%M%S')}"
            data = {
                'commands': 'inq-pasca',
                'username': self.username,
                'buyer_sku_code': sku_code,
                'customer_no': customer_no,
                'ref_id': ref_id,
                'sign': self._generate_signature(ref_id)
            }
            response = self._make_request('transaction', data)
        
        # Parse response to standard format
        if 'data' in response:
            resp_data = response['data']
            result = {
                'success': resp_data.get('rc') == '00',
                'rc': resp_data.get('rc', '99'),
                'message': resp_data.get('message', 'Unknown'),
                'customer_name': resp_data.get('customer_name') or resp_data.get('nama') or resp_data.get('name'),
                'inquiry_supported': True,
                'raw': resp_data
            }
            # Add PLN-specific fields
            if is_pln_prepaid:
                result['meter_no'] = resp_data.get('meter_no')
                result['subscriber_id'] = resp_data.get('subscriber_id')
                result['segment_power'] = resp_data.get('segment_power')
            # Add postpaid bill amount
            result['tagihan'] = resp_data.get('price') or resp_data.get('nominal') or resp_data.get('tagihan')
            return {'data': result}
        
        return {'data': {'success': False, 'message': response.get('error', 'Inquiry failed'), 'inquiry_supported': True}}

    # ==================== API METHODS ====================
    
    def get_price_list(self, cmd='prepaid'):
        """
        Get price list from Digiflazz
        cmd: 'prepaid' or 'pasca'
        """
        if self.demo_mode:
            return {'data': self._get_demo_products()}
        
        # Signature for price-list: md5(username + api_key + "pricelist")
        data = {
            'cmd': cmd,
            'username': self.username,
            'sign': self._generate_signature('pricelist')
        }
        return self._make_request('price-list', data)
    
    def check_balance(self):
        """Check account balance"""
        if self.demo_mode:
            return {
                'data': {
                    'deposit': random.randint(1000000, 50000000),
                    'bonus': random.randint(0, 100000)
                }
            }
        
        # Signature for cek-saldo: md5(username + api_key + "depo")
        data = {
            'cmd': 'deposit',
            'username': self.username,
            'sign': self._generate_signature('depo')
        }
        return self._make_request('cek-saldo', data)
    
    def create_transaction(self, sku_code, customer_no, ref_id, price=0, testing=True):
        """
        Create a transaction (top up)
        
        Args:
            sku_code: Product SKU code (buyer_sku_code)
            customer_no: Customer phone number or ID
            ref_id: Unique reference ID for this transaction
            price: Product price (required by Digiflazz API)
            testing: If True, uses test mode (no real transaction)
        """
        # Validate dev key for production use
        is_valid, error_msg = self.validate_key_for_production()
        if not is_valid:
            return {'error': error_msg, 'data': {'rc': '41', 'status': 'Gagal', 'message': error_msg}}
        
        # Demo mode behavior:
        # - If dev key: Call real API with testing=true
        # - If no key: Use local simulation
        if self.demo_mode:
            if self._is_dev_key and self.api_key:
                # Dev key + demo mode: Call real Digiflazz API with testing=true
                data = {
                    'username': self.username,
                    'buyer_sku_code': sku_code,
                    'customer_no': customer_no,
                    'ref_id': ref_id,
                    'sign': self._generate_signature(ref_id),
                    'testing': True  # Force testing mode for dev key
                }
                return self._make_request('transaction', data)
            else:
                # No key or no dev key: Use local simulation
                result = self._get_demo_transaction_result(sku_code, customer_no, ref_id)
                return {'data': result}
        
        # Production mode: Call real API
        # Use correct parameter names per Digiflazz API documentation:
        # - buyer_sku_code: kode produk (SKU code from price list)
        # - customer_no: nomor pelanggan (customer number/phone)
        data = {
            'username': self.username,
            'buyer_sku_code': sku_code,
            'customer_no': customer_no,
            'ref_id': ref_id,
            'sign': self._generate_signature(ref_id)
        }
        
        if testing:
            data['testing'] = True
        
        return self._make_request('transaction', data)
    
    def check_transaction(self, ref_id):
        """Check transaction status by ref_id"""
        if self.demo_mode:
            # In demo mode, return based on ref_id pattern
            return {
                'data': {
                    'ref_id': ref_id,
                    'status': 'Sukses' if 'success' in ref_id.lower() else 'Pending',
                    'message': 'Demo transaction status'
                }
            }
        
        data = {
            'username': self.username,
            'buyer_sku_code': '',
            'customer_no': '',
            'ref_id': ref_id,
            'sign': self._generate_signature(ref_id)
        }
        return self._make_request('transaction', data)


# Singleton instance
digiflazz_client = DigiflazzClient()
