"""
Security Utilities for Shipment Automation

This module provides:
1. Machine-bound credential encryption (credentials tied to specific hardware)
2. Hardware ID licensing system (application only runs on authorized machines)

Security Design:
- Credentials are encrypted using a key derived from hardware fingerprint
- License files are digitally signed and bound to hardware ID
- Even if files are copied, they won't work on different machines
"""

import os
import sys
import json
import hashlib
import base64
import platform
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Tuple

# Use cryptography library for proper encryption
try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    print("[WARNING] cryptography library not installed. Run: pip install cryptography")


# ============================================================================
# HARDWARE FINGERPRINT
# ============================================================================

def get_windows_uuid() -> str:
    """Get Windows machine UUID from registry/WMI."""
    try:
        # Method 1: WMI (more reliable)
        result = subprocess.run(
            ["wmic", "csproduct", "get", "uuid"],
            capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
        if result.returncode == 0:
            lines = [l.strip() for l in result.stdout.strip().split('\n') if l.strip() and l.strip() != 'UUID']
            if lines:
                return lines[0]
    except Exception:
        pass
    
    try:
        # Method 2: PowerShell (fallback)
        result = subprocess.run(
            ["powershell", "-Command", "(Get-CimInstance -ClassName Win32_ComputerSystemProduct).UUID"],
            capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    
    return ""


def get_mac_address() -> str:
    """Get primary network adapter MAC address."""
    try:
        import uuid
        mac = uuid.getnode()
        # Format as hex string
        return ':'.join(('%012x' % mac)[i:i+2] for i in range(0, 12, 2))
    except Exception:
        return ""


def get_disk_serial() -> str:
    """Get primary disk serial number (Windows)."""
    try:
        result = subprocess.run(
            ["wmic", "diskdrive", "get", "serialnumber"],
            capture_output=True, text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        )
        if result.returncode == 0:
            lines = [l.strip() for l in result.stdout.strip().split('\n') 
                     if l.strip() and l.strip().lower() != 'serialnumber']
            if lines:
                return lines[0].replace(' ', '')
    except Exception:
        pass
    return ""


def get_hardware_id() -> str:
    """
    Generate a unique hardware fingerprint.
    Combines multiple hardware identifiers for uniqueness.
    """
    components = []
    
    # 1. Windows UUID (most unique)
    win_uuid = get_windows_uuid()
    if win_uuid:
        components.append(f"UUID:{win_uuid}")
    
    # 2. MAC address (can change with network adapter)
    mac = get_mac_address()
    if mac:
        components.append(f"MAC:{mac}")
    
    # 3. Disk serial (persistent)
    disk = get_disk_serial()
    if disk:
        components.append(f"DISK:{disk}")
    
    # 4. Computer name (less unique but useful)
    computer_name = platform.node()
    if computer_name:
        components.append(f"NODE:{computer_name}")
    
    # Combine and hash
    fingerprint = "|".join(components)
    
    # Return SHA-256 hash (shorter, consistent format)
    return hashlib.sha256(fingerprint.encode()).hexdigest()[:32].upper()


def get_hardware_id_short() -> str:
    """Get a shorter, user-friendly hardware ID for display."""
    full_id = get_hardware_id()
    # Format as XXXX-XXXX-XXXX-XXXX
    return '-'.join([full_id[i:i+4] for i in range(0, 16, 4)])


# ============================================================================
# CREDENTIAL ENCRYPTION
# ============================================================================

def derive_key_from_hardware() -> bytes:
    """
    Derive a Fernet encryption key from hardware ID.
    The key is bound to this specific machine.
    """
    if not CRYPTO_AVAILABLE:
        raise RuntimeError("cryptography library required for encryption")
    
    hw_id = get_hardware_id()
    
    # Use PBKDF2 to derive a proper encryption key
    salt = b"ShipmentAutomation_v1"  # Fixed salt for consistency
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    
    key = base64.urlsafe_b64encode(kdf.derive(hw_id.encode()))
    return key


def encrypt_credentials(portal_url: str, username: str, password: str) -> str:
    """
    Encrypt credentials using machine-bound key.
    Returns base64-encoded encrypted JSON.
    """
    if not CRYPTO_AVAILABLE:
        raise RuntimeError("cryptography library required")
    
    key = derive_key_from_hardware()
    fernet = Fernet(key)
    
    data = json.dumps({
        "portal_url": portal_url,
        "username": username,
        "password": password,
        "encrypted_at": datetime.now().isoformat(),
        "hw_id": get_hardware_id_short()
    })
    
    encrypted = fernet.encrypt(data.encode())
    return base64.b64encode(encrypted).decode()


def decrypt_credentials(encrypted_data: str) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """
    Decrypt credentials using machine-bound key.
    Returns (portal_url, username, password, error_message).
    If successful, error_message is None.
    """
    if not CRYPTO_AVAILABLE:
        return None, None, None, "cryptography library not installed"
    
    try:
        key = derive_key_from_hardware()
        fernet = Fernet(key)
        
        encrypted_bytes = base64.b64decode(encrypted_data)
        decrypted = fernet.decrypt(encrypted_bytes)
        data = json.loads(decrypted.decode())
        
        return data["portal_url"], data["username"], data["password"], None
        
    except InvalidToken:
        return None, None, None, "Dekripsi gagal: Kredensial tidak valid untuk perangkat ini"
    except Exception as e:
        return None, None, None, f"Dekripsi gagal: {e}"


def save_encrypted_credentials(filepath: Path, portal_url: str, username: str, password: str) -> Tuple[bool, str]:
    """Save encrypted credentials to file."""
    try:
        encrypted = encrypt_credentials(portal_url, username, password)
        
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"# Encrypted credentials - DO NOT EDIT\n")
            f.write(f"# Hardware ID: {get_hardware_id_short()}\n")
            f.write(f"# Created: {datetime.now().isoformat()}\n")
            f.write(f"ENCRYPTED_CREDENTIALS={encrypted}\n")
        
        return True, f"Kredensial berhasil dienkripsi dan disimpan"
        
    except Exception as e:
        return False, f"Gagal menyimpan: {e}"


def load_encrypted_credentials(filepath: Path) -> Tuple[Optional[str], Optional[str], Optional[str], Optional[str]]:
    """
    Load and decrypt credentials from file.
    Returns (portal_url, username, password, error_message).
    """
    try:
        if not filepath.exists():
            return None, None, None, f"File tidak ditemukan: {filepath}"
        
        content = filepath.read_text(encoding="utf-8")
        
        # Parse the encrypted data
        for line in content.splitlines():
            if line.startswith("ENCRYPTED_CREDENTIALS="):
                encrypted_data = line.split("=", 1)[1].strip()
                return decrypt_credentials(encrypted_data)
        
        return None, None, None, "Format file tidak valid"
        
    except Exception as e:
        return None, None, None, f"Gagal membaca: {e}"


# ============================================================================
# HARDWARE LICENSE SYSTEM
# ============================================================================

class LicenseManager:
    """
    Simple hardware-locked license manager.
    
    License file format (JSON):
    {
        "hardware_id": "XXXX-XXXX-XXXX-XXXX",
        "issued_to": "Company Name",
        "issued_at": "2024-12-24T00:00:00",
        "expires_at": "2025-12-24T00:00:00" or null for perpetual,
        "features": ["feature1", "feature2"],
        "signature": "base64_signature"
    }
    """
    
    # Simple symmetric key for license signing (in production, use RSA)
    # This key should be kept secret and not exposed in source
    _SECRET_KEY = b"ShipmentAutomation_LicenseKey_2024_Secure"
    
    def __init__(self, license_path: Path):
        self.license_path = license_path
        self._license_data = None
        self._is_valid = None
        self._error_message = None
    
    def _sign_license(self, data: dict) -> str:
        """Generate signature for license data."""
        # Create deterministic string from license data
        sign_data = f"{data['hardware_id']}|{data['issued_to']}|{data.get('expires_at', 'perpetual')}"
        
        # HMAC signature
        signature = hashlib.sha256(
            self._SECRET_KEY + sign_data.encode()
        ).hexdigest()
        
        return signature
    
    def _verify_signature(self, data: dict) -> bool:
        """Verify license signature."""
        expected_sig = self._sign_license(data)
        return data.get("signature") == expected_sig
    
    def generate_license(
        self,
        issued_to: str,
        expires_days: Optional[int] = None,
        features: Optional[list] = None
    ) -> Tuple[bool, str]:
        """
        Generate a new license for current hardware.
        This would normally be done by a license server or admin tool.
        """
        hw_id = get_hardware_id_short()
        
        license_data = {
            "hardware_id": hw_id,
            "issued_to": issued_to,
            "issued_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + timedelta(days=expires_days)).isoformat() if expires_days else None,
            "features": features or ["full"]
        }
        
        # Sign the license
        license_data["signature"] = self._sign_license(license_data)
        
        try:
            with open(self.license_path, "w", encoding="utf-8") as f:
                json.dump(license_data, f, indent=2)
            
            return True, f"Lisensi berhasil dibuat untuk {issued_to}"
        except Exception as e:
            return False, f"Gagal membuat lisensi: {e}"
    
    def validate(self) -> Tuple[bool, str]:
        """
        Validate the license file.
        Returns (is_valid, message).
        """
        if self._is_valid is not None:
            return self._is_valid, self._error_message or "OK"
        
        try:
            # Check file exists
            if not self.license_path.exists():
                self._is_valid = False
                self._error_message = "File lisensi tidak ditemukan"
                return False, self._error_message
            
            # Load license
            with open(self.license_path, "r", encoding="utf-8") as f:
                self._license_data = json.load(f)
            
            # Verify signature
            if not self._verify_signature(self._license_data):
                self._is_valid = False
                self._error_message = "Lisensi tidak valid (signature error)"
                return False, self._error_message
            
            # Verify hardware ID
            current_hw = get_hardware_id_short()
            if self._license_data.get("hardware_id") != current_hw:
                self._is_valid = False
                self._error_message = f"Lisensi tidak cocok dengan perangkat ini\nLisensi untuk: {self._license_data.get('hardware_id')}\nPerangkat ini: {current_hw}"
                return False, self._error_message
            
            # Check expiration
            expires_at = self._license_data.get("expires_at")
            if expires_at:
                expiry_date = datetime.fromisoformat(expires_at)
                if datetime.now() > expiry_date:
                    self._is_valid = False
                    self._error_message = f"Lisensi sudah expired pada {expiry_date.strftime('%d-%m-%Y')}"
                    return False, self._error_message
            
            self._is_valid = True
            self._error_message = None
            return True, f"Lisensi valid untuk {self._license_data.get('issued_to', 'Unknown')}"
            
        except json.JSONDecodeError:
            self._is_valid = False
            self._error_message = "Format lisensi tidak valid"
            return False, self._error_message
        except Exception as e:
            self._is_valid = False
            self._error_message = f"Error validasi: {e}"
            return False, self._error_message
    
    @property
    def is_valid(self) -> bool:
        if self._is_valid is None:
            self.validate()
        return self._is_valid or False
    
    @property
    def license_info(self) -> Optional[dict]:
        if self._license_data is None:
            self.validate()
        return self._license_data
    
    @property
    def days_remaining(self) -> Optional[int]:
        """Get days remaining on license, or None if perpetual."""
        if not self.is_valid:
            return 0
        
        expires_at = self._license_data.get("expires_at") if self._license_data else None
        if not expires_at:
            return None  # Perpetual
        
        expiry_date = datetime.fromisoformat(expires_at)
        remaining = (expiry_date - datetime.now()).days
        return max(0, remaining)


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def get_base_path() -> Path:
    """Get application base path (works in both dev and frozen modes)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    else:
        return Path(__file__).resolve().parent.parent


def get_license_path() -> Path:
    """Get default license file path."""
    return get_base_path() / "license.json"


def get_credentials_path() -> Path:
    """Get default encrypted credentials path."""
    return get_base_path() / ".credentials.enc"


# ============================================================================
# MIGRATION HELPERS
# ============================================================================

def migrate_from_dotenv(dotenv_path: Path, credentials_path: Path) -> Tuple[bool, str]:
    """
    Migrate plain-text .env credentials to encrypted format.
    """
    try:
        if not dotenv_path.exists():
            return False, f"File .env tidak ditemukan: {dotenv_path}"
        
        # Read .env
        content = dotenv_path.read_text(encoding="utf-8")
        
        portal_url = ""
        username = ""
        password = ""
        
        for line in content.splitlines():
            line = line.strip()
            if line.startswith("PORTAL_URL="):
                portal_url = line.split("=", 1)[1].strip()
            elif line.startswith("PORTAL_USERNAME="):
                username = line.split("=", 1)[1].strip()
            elif line.startswith("PORTAL_PASSWORD="):
                password = line.split("=", 1)[1].strip()
        
        if not portal_url or not username or not password:
            return False, "File .env tidak lengkap (butuh PORTAL_URL, PORTAL_USERNAME, PORTAL_PASSWORD)"
        
        # Encrypt and save
        success, msg = save_encrypted_credentials(credentials_path, portal_url, username, password)
        
        if success:
            # Optionally clear the .env file
            # We'll leave it but remove sensitive data
            new_content = []
            for line in content.splitlines():
                if line.startswith("PORTAL_PASSWORD="):
                    new_content.append("PORTAL_PASSWORD=*** MIGRATED TO ENCRYPTED ***")
                else:
                    new_content.append(line)
            
            dotenv_path.write_text("\n".join(new_content), encoding="utf-8")
            
            return True, f"Migrasi berhasil.\nKredensial terenkripsi tersimpan di: {credentials_path}"
        
        return success, msg
        
    except Exception as e:
        return False, f"Gagal migrasi: {e}"


# ============================================================================
# CLI TESTING
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("SECURITY UTILITIES TEST")
    print("=" * 60)
    
    print(f"\n[Hardware ID]")
    print(f"  Full ID:  {get_hardware_id()}")
    print(f"  Short ID: {get_hardware_id_short()}")
    
    print(f"\n[Crypto Available]: {CRYPTO_AVAILABLE}")
    
    if CRYPTO_AVAILABLE:
        print(f"\n[Encryption Test]")
        encrypted = encrypt_credentials("https://test.com", "user", "pass123")
        print(f"  Encrypted: {encrypted[:50]}...")
        
        url, user, pwd, err = decrypt_credentials(encrypted)
        print(f"  Decrypted: url={url}, user={user}, pass={'*' * len(pwd) if pwd else 'None'}")
        print(f"  Error: {err}")
    
    print(f"\n[License Test]")
    test_license = Path("test_license.json")
    lm = LicenseManager(test_license)
    success, msg = lm.generate_license("Test User", expires_days=30)
    print(f"  Generate: {msg}")
    
    valid, msg = lm.validate()
    print(f"  Validate: {valid} - {msg}")
    print(f"  Days remaining: {lm.days_remaining}")
    
    # Cleanup test file
    if test_license.exists():
        test_license.unlink()
    
    print("\n" + "=" * 60)
