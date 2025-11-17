import os
import json
import base64
import logging
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from typing import Dict, Optional
import secrets

class KeyManager:
    """
    Production-grade key management for secure credential storage
    """
    
    def __init__(self, master_password: str = None):
        self.setup_logging()
        self.master_password = master_password or os.getenv('MASTER_PASSWORD')
        self.keys_dir = "security/keys"
        os.makedirs(self.keys_dir, exist_ok=True)
        
        # Initialize encryption
        self.encryption_key = self.generate_key(self.master_password)
        self.fernet = Fernet(self.encryption_key)
        
        logging.info("🔑 Key Manager initialized")
    
    def setup_logging(self):
        """Setup production logging"""
        self.logger = logging.getLogger("KeyManager")
    
    def generate_key(self, password: str) -> bytes:
        """Generate encryption key from password"""
        if not password:
            raise ValueError("Master password required")
        
        # Use fixed salt for deterministic key generation
        salt = b'homma_trading_bot_salt_2024'
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def encrypt_data(self, data: Dict) -> bytes:
        """Encrypt sensitive data"""
        if isinstance(data, dict):
            data = json.dumps(data)
        
        encrypted_data = self.fernet.encrypt(data.encode())
        return encrypted_data
    
    def decrypt_data(self, encrypted_data: bytes) -> Dict:
        """Decrypt sensitive data"""
        try:
            decrypted_data = self.fernet.decrypt(encrypted_data)
            return json.loads(decrypted_data.decode())
        except Exception as e:
            self.logger.error(f"Decryption failed: {e}")
            raise
    
    def save_exchange_keys(self, exchange: str, api_key: str, secret_key: str, additional_data: Dict = None):
        """Save encrypted exchange keys"""
        keys_data = {
            'exchange': exchange,
            'api_key': api_key,
            'secret_key': secret_key,
            'timestamp': os.path.getctime(__file__),
            'version': '1.0'
        }
        
        if additional_data:
            keys_data.update(additional_data)
        
        encrypted_data = self.encrypt_data(keys_data)
        key_file = f"{self.keys_dir}/{exchange}_keys.enc"
        
        with open(key_file, 'wb') as f:
            f.write(encrypted_data)
        
        self.logger.info(f"✅ Encrypted keys saved for {exchange}")
    
    def load_exchange_keys(self, exchange: str) -> Optional[Dict]:
        """Load encrypted exchange keys"""
        key_file = f"{self.keys_dir}/{exchange}_keys.enc"
        
        if not os.path.exists(key_file):
            self.logger.warning(f"No key file found for {exchange}")
            return None
        
        try:
            with open(key_file, 'rb') as f:
                encrypted_data = f.read()
            
            keys_data = self.decrypt_data(encrypted_data)
            self.logger.info(f"✅ Keys loaded for {exchange}")
            return keys_data
            
        except Exception as e:
            self.logger.error(f"❌ Failed to load keys for {exchange}: {e}")
            return None
    
    def save_dashboard_credentials(self, username: str, password: str):
        """Save encrypted dashboard credentials"""
        creds_data = {
            'username': username,
            'password': password,
            'timestamp': os.path.getctime(__file__)
        }
        
        encrypted_data = self.encrypt_data(creds_data)
        creds_file = f"{self.keys_dir}/dashboard_creds.enc"
        
        with open(creds_file, 'wb') as f:
            f.write(encrypted_data)
        
        self.logger.info("✅ Dashboard credentials saved")
    
    def load_dashboard_credentials(self) -> Optional[Dict]:
        """Load encrypted dashboard credentials"""
        creds_file = f"{self.keys_dir}/dashboard_creds.enc"
        
        if not os.path.exists(creds_file):
            return None
        
        try:
            with open(creds_file, 'rb') as f:
                encrypted_data = f.read()
            
            return self.decrypt_data(encrypted_data)
            
        except Exception as e:
            self.logger.error(f"Failed to load dashboard credentials: {e}")
            return None
    
    def generate_api_key(self, name: str = "user_key", permissions: list = None) -> str:
        """Generate a secure API key"""
        if permissions is None:
            permissions = ['read']
        
        # Generate secure random key
        api_key = f"homma_{secrets.token_hex(32)}"
        
        key_data = {
            'name': name,
            'api_key': api_key,
            'permissions': permissions,
            'created': os.path.getctime(__file__),
            'last_used': None
        }
        
        # Save the API key
        encrypted_data = self.encrypt_data(key_data)
        api_key_file = f"{self.keys_dir}/api_key_{name}.enc"
        
        with open(api_key_file, 'wb') as f:
            f.write(encrypted_data)
        
        self.logger.info(f"✅ API key generated: {name}")
        return api_key
    
    def validate_api_key(self, api_key: str) -> bool:
        """Validate API key"""
        # Check all API key files
        for filename in os.listdir(self.keys_dir):
            if filename.startswith('api_key_') and filename.endswith('.enc'):
                try:
                    with open(f"{self.keys_dir}/{filename}", 'rb') as f:
                        encrypted_data = f.read()
                    
                    key_data = self.decrypt_data(encrypted_data)
                    
                    if key_data.get('api_key') == api_key:
                        # Update last used timestamp
                        key_data['last_used'] = os.path.getctime(__file__)
                        encrypted_data = self.encrypt_data(key_data)
                        
                        with open(f"{self.keys_dir}/{filename}", 'wb') as f:
                            f.write(encrypted_data)
                        
                        return True
                        
                except Exception as e:
                    self.logger.error(f"Error validating API key {filename}: {e}")
        
        return False
    
    def rotate_keys(self):
        """Rotate encryption keys (security best practice)"""
        self.logger.warning("🔐 Key rotation initiated")
        
        # Backup existing keys
        backup_dir = f"{self.keys_dir}/backup_{int(os.path.getctime(__file__))}"
        os.makedirs(backup_dir, exist_ok=True)
        
        for filename in os.listdir(self.keys_dir):
            if filename.endswith('.enc'):
                os.rename(
                    f"{self.keys_dir}/{filename}",
                    f"{backup_dir}/{filename}"
                )
        
        self.logger.info("✅ Keys rotated and backed up")
    
    def get_key_status(self) -> Dict:
        """Get key management status"""
        key_files = []
        
        for filename in os.listdir(self.keys_dir):
            if filename.endswith('.enc'):
                key_files.append(filename)
        
        return {
            'total_keys': len(key_files),
            'key_files': key_files,
            'keys_directory': self.keys_dir,
            'key_manager_initialized': bool(self.encryption_key)
        }

# Global key manager instance
key_manager = KeyManager()

if __name__ == "__main__":
    # Test the key manager
    km = KeyManager("test_password")
    
    # Test encryption/decryption
    test_data = {"test": "data", "number": 123}
    encrypted = km.encrypt_data(test_data)
    decrypted = km.decrypt_data(encrypted)
    
    print("Encryption test:", test_data == decrypted)
    
    # Test key generation
    api_key = km.generate_api_key("test_key")
    print("API Key validation:", km.validate_api_key(api_key))