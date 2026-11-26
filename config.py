"""
Configuration settings for Admin Panel Pulsa/PPOB
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'admin-panel-secret-key-2024')
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///pulsa_admin.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Digiflazz API
    DIGIFLAZZ_USERNAME = os.getenv('DIGIFLAZZ_USERNAME', '')
    DIGIFLAZZ_API_KEY = os.getenv('DIGIFLAZZ_API_KEY', '')
    DIGIFLAZZ_BASE_URL = 'https://api.digiflazz.com/v1'
    
    # Demo Mode - Set to False when using real Digiflazz account
    DEMO_MODE = os.getenv('DEMO_MODE', 'true').lower() == 'true'
    
    # Auto Sync Interval (in seconds) - Default: 1 hour
    AUTO_SYNC_INTERVAL = int(os.getenv('AUTO_SYNC_INTERVAL', 3600))
