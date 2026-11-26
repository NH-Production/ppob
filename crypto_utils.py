"""
Crypto Utilities for API Key Encryption
Uses Fernet symmetric encryption with key derived from SECRET_KEY
"""
import base64
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Salt for key derivation (fixed for consistency)
SALT = b'digiflazz_admin_panel_salt_2024'


def _get_fernet(secret_key: str) -> Fernet:
    """
    Create Fernet instance using derived key from SECRET_KEY
    
    Args:
        secret_key: Flask's SECRET_KEY
    
    Returns:
        Fernet instance for encryption/decryption
    """
    # Derive a 32-byte key from SECRET_KEY using PBKDF2
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=SALT,
        iterations=100000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(secret_key.encode()))
    return Fernet(key)


def encrypt_value(value: str, secret_key: str) -> str:
    """
    Encrypt a string value
    
    Args:
        value: Plain text value to encrypt
        secret_key: Flask's SECRET_KEY
    
    Returns:
        Encrypted string (base64 encoded)
    """
    if not value:
        return ''
    
    fernet = _get_fernet(secret_key)
    encrypted = fernet.encrypt(value.encode())
    return encrypted.decode()


def decrypt_value(encrypted: str, secret_key: str) -> str:
    """
    Decrypt an encrypted string value
    
    Args:
        encrypted: Encrypted string (base64 encoded)
        secret_key: Flask's SECRET_KEY
    
    Returns:
        Decrypted plain text value
    """
    if not encrypted:
        return ''
    
    try:
        fernet = _get_fernet(secret_key)
        decrypted = fernet.decrypt(encrypted.encode())
        return decrypted.decode()
    except InvalidToken:
        # If decryption fails, return original value
        # (might be unencrypted legacy value)
        return encrypted


def is_encrypted(value: str) -> bool:
    """
    Check if a value appears to be encrypted (Fernet token)
    Fernet tokens start with 'gAAAAA'
    
    Args:
        value: String to check
    
    Returns:
        True if value appears to be encrypted
    """
    if not value:
        return False
    return value.startswith('gAAAAA')
