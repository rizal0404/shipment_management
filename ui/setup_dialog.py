"""
Setup/Security Dialog for Shipment Automation

Provides:
1. Credential encryption setup
2. License activation
3. Hardware ID display
4. Migration from plain-text .env
"""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QGroupBox,
    QFormLayout,
    QMessageBox,
    QTextEdit,
    QTabWidget,
    QWidget,
)

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.security import (
    CRYPTO_AVAILABLE,
    get_hardware_id_short,
    save_encrypted_credentials,
    load_encrypted_credentials,
    migrate_from_dotenv,
    LicenseManager,
    get_base_path,
    get_license_path,
    get_credentials_path,
)


class SetupDialog(QDialog):
    """Dialog for initial setup and security configuration."""
    
    def __init__(self, parent=None, require_setup: bool = False):
        super().__init__(parent)
        self.require_setup = require_setup
        self.setup_complete = False
        
        self.setWindowTitle("Setup Keamanan - Shipment Automation")
        self.setMinimumWidth(550)
        self.setMinimumHeight(450)
        
        self._build_ui()
        self._load_current_state()
    
    def _build_ui(self):
        layout = QVBoxLayout(self)
        
        # Tabs
        self.tabs = QTabWidget()
        
        # Credentials tab
        self.creds_tab = self._build_credentials_tab()
        self.tabs.addTab(self.creds_tab, "🔐 Kredensial")
        
        # License tab
        self.license_tab = self._build_license_tab()
        self.tabs.addTab(self.license_tab, "📜 Lisensi")
        
        # Hardware info tab
        self.hw_tab = self._build_hardware_tab()
        self.tabs.addTab(self.hw_tab, "💻 Hardware")
        
        layout.addWidget(self.tabs)
        
        # Bottom buttons
        btn_row = QHBoxLayout()
        
        if self.require_setup:
            self.cancel_btn = QPushButton("Keluar")
            self.cancel_btn.clicked.connect(self.reject)
        else:
            self.cancel_btn = QPushButton("Tutup")
            self.cancel_btn.clicked.connect(self.accept)
        
        btn_row.addStretch()
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)
    
    def _build_credentials_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Status group
        status_group = QGroupBox("Status Kredensial")
        status_layout = QVBoxLayout(status_group)
        
        self.creds_status = QLabel("Memeriksa...")
        self.creds_status.setWordWrap(True)
        status_layout.addWidget(self.creds_status)
        
        layout.addWidget(status_group)
        
        # Setup group
        setup_group = QGroupBox("Setup Kredensial Baru")
        setup_layout = QFormLayout(setup_group)
        
        self.portal_url = QLineEdit()
        self.portal_url.setPlaceholderText("https://portal.example.com")
        setup_layout.addRow("Portal URL:", self.portal_url)
        
        self.username = QLineEdit()
        self.username.setPlaceholderText("username")
        setup_layout.addRow("Username:", self.username)
        
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setPlaceholderText("••••••••")
        setup_layout.addRow("Password:", self.password)
        
        self.encrypt_btn = QPushButton("🔒 Enkripsi & Simpan")
        self.encrypt_btn.clicked.connect(self._encrypt_credentials)
        setup_layout.addRow(self.encrypt_btn)
        
        layout.addWidget(setup_group)
        
        # Migration group
        migrate_group = QGroupBox("Migrasi dari .env")
        migrate_layout = QVBoxLayout(migrate_group)
        
        migrate_info = QLabel(
            "Jika Anda sudah memiliki file .env dengan kredensial plain-text, "
            "klik tombol di bawah untuk mengenkripsi dan memigrasikannya."
        )
        migrate_info.setWordWrap(True)
        migrate_layout.addWidget(migrate_info)
        
        self.migrate_btn = QPushButton("📦 Migrasi dari .env")
        self.migrate_btn.clicked.connect(self._migrate_from_dotenv)
        migrate_layout.addWidget(self.migrate_btn)
        
        layout.addWidget(migrate_group)
        
        layout.addStretch()
        return tab
    
    def _build_license_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Status group
        status_group = QGroupBox("Status Lisensi")
        status_layout = QVBoxLayout(status_group)
        
        self.license_status = QLabel("Memeriksa...")
        self.license_status.setWordWrap(True)
        status_layout.addWidget(self.license_status)
        
        self.license_info = QTextEdit()
        self.license_info.setReadOnly(True)
        self.license_info.setMaximumHeight(120)
        status_layout.addWidget(self.license_info)
        
        layout.addWidget(status_group)
        
        # Hardware ID group (for copying and sending to admin)
        hw_group = QGroupBox("Hardware ID Anda")
        hw_layout = QVBoxLayout(hw_group)
        
        hw_info = QLabel(
            "Kirimkan Hardware ID di bawah ini ke Administrator\n"
            "untuk mendapatkan file lisensi (license.json)."
        )
        hw_info.setWordWrap(True)
        hw_layout.addWidget(hw_info)
        
        hw_row = QHBoxLayout()
        self.hw_id_display = QLineEdit()
        self.hw_id_display.setReadOnly(True)
        self.hw_id_display.setText(get_hardware_id_short())
        self.hw_id_display.setStyleSheet("font-family: monospace; font-size: 14px; font-weight: bold;")
        hw_row.addWidget(self.hw_id_display)
        
        copy_btn = QPushButton("📋 Copy")
        copy_btn.clicked.connect(self._copy_hw_id)
        hw_row.addWidget(copy_btn)
        hw_layout.addLayout(hw_row)
        
        layout.addWidget(hw_group)
        
        # Instructions group
        instr_group = QGroupBox("Cara Aktivasi")
        instr_layout = QVBoxLayout(instr_group)
        
        instructions = QLabel(
            "1. Copy Hardware ID di atas\n"
            "2. Kirimkan ke Administrator/Developer\n"
            "3. Terima file license.json dari Administrator\n"
            "4. Letakkan file license.json di folder aplikasi\n"
            "5. Klik 'Refresh Status' atau restart aplikasi"
        )
        instructions.setWordWrap(True)
        instructions.setStyleSheet("color: #666;")
        instr_layout.addWidget(instructions)
        
        self.refresh_license_btn = QPushButton("🔄 Refresh Status Lisensi")
        self.refresh_license_btn.clicked.connect(self._load_current_state)
        instr_layout.addWidget(self.refresh_license_btn)
        
        layout.addWidget(instr_group)
        
        layout.addStretch()
        return tab
    
    def _build_hardware_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Hardware info
        hw_group = QGroupBox("Informasi Perangkat")
        hw_layout = QFormLayout(hw_group)
        
        hw_id = get_hardware_id_short()
        
        hw_id_field = QLineEdit(hw_id)
        hw_id_field.setReadOnly(True)
        hw_layout.addRow("Hardware ID:", hw_id_field)
        
        import platform
        hw_layout.addRow("Computer:", QLabel(platform.node()))
        hw_layout.addRow("OS:", QLabel(f"{platform.system()} {platform.release()}"))
        hw_layout.addRow("Python:", QLabel(platform.python_version()))
        hw_layout.addRow("Crypto:", QLabel("✅ Tersedia" if CRYPTO_AVAILABLE else "❌ Tidak tersedia"))
        
        layout.addWidget(hw_group)
        
        # Paths info
        paths_group = QGroupBox("Lokasi File")
        paths_layout = QFormLayout(paths_group)
        
        base_path = get_base_path()
        creds_path = get_credentials_path()
        license_path = get_license_path()
        
        paths_layout.addRow("Base:", QLabel(str(base_path)))
        paths_layout.addRow("Credentials:", QLabel(str(creds_path)))
        paths_layout.addRow("License:", QLabel(str(license_path)))
        
        layout.addWidget(paths_group)
        
        layout.addStretch()
        return tab
    
    def _load_current_state(self):
        """Load current credential and license status."""
        # Check credentials
        creds_path = get_credentials_path()
        if creds_path.exists():
            url, user, pwd, err = load_encrypted_credentials(creds_path)
            if err:
                self.creds_status.setText(f"❌ Kredensial error: {err}")
                self.creds_status.setStyleSheet("color: red;")
            else:
                self.creds_status.setText(
                    f"✅ Kredensial terenkripsi tersedia\n"
                    f"   Portal: {url}\n"
                    f"   User: {user}"
                )
                self.creds_status.setStyleSheet("color: green;")
                self.portal_url.setText(url or "")
                self.username.setText(user or "")
        else:
            # Check if .env exists with credentials
            env_path = get_base_path() / ".env"
            if env_path.exists():
                self.creds_status.setText(
                    "⚠️ Ditemukan file .env dengan kredensial plain-text.\n"
                    "Disarankan untuk migrasi ke format terenkripsi."
                )
                self.creds_status.setStyleSheet("color: orange;")
            else:
                self.creds_status.setText("❌ Belum ada kredensial. Silakan setup.")
                self.creds_status.setStyleSheet("color: red;")
        
        # Check license
        license_path = get_license_path()
        lm = LicenseManager(license_path)
        valid, msg = lm.validate()
        
        if valid:
            self.license_status.setText(f"✅ {msg}")
            self.license_status.setStyleSheet("color: green;")
            
            info = lm.license_info
            days = lm.days_remaining
            
            info_text = f"Pemegang: {info.get('issued_to', 'N/A')}\n"
            info_text += f"Dikeluarkan: {info.get('issued_at', 'N/A')[:10]}\n"
            
            if days is None:
                info_text += "Masa berlaku: Selamanya (Perpetual)"
            else:
                info_text += f"Sisa hari: {days} hari"
                if days < 30:
                    info_text += " ⚠️"
            
            self.license_info.setText(info_text)
            self.setup_complete = True
        else:
            self.license_status.setText(f"❌ {msg}")
            self.license_status.setStyleSheet("color: red;")
            self.license_info.setText("Lisensi belum aktif. Silakan aktivasi.")
    
    def _encrypt_credentials(self):
        """Encrypt and save credentials."""
        url = self.portal_url.text().strip()
        user = self.username.text().strip()
        pwd = self.password.text()
        
        if not url or not user or not pwd:
            QMessageBox.warning(self, "Error", "Semua field harus diisi!")
            return
        
        if not CRYPTO_AVAILABLE:
            QMessageBox.critical(
                self, "Error",
                "Library cryptography tidak tersedia.\n"
                "Jalankan: pip install cryptography"
            )
            return
        
        creds_path = get_credentials_path()
        success, msg = save_encrypted_credentials(creds_path, url, user, pwd)
        
        if success:
            QMessageBox.information(self, "Berhasil", msg)
            self._load_current_state()
        else:
            QMessageBox.warning(self, "Gagal", msg)
    
    def _migrate_from_dotenv(self):
        """Migrate credentials from .env file."""
        env_path = get_base_path() / ".env"
        creds_path = get_credentials_path()
        
        if not env_path.exists():
            QMessageBox.warning(self, "Error", f"File .env tidak ditemukan di:\n{env_path}")
            return
        
        reply = QMessageBox.question(
            self, "Konfirmasi Migrasi",
            f"Migrasi kredensial dari:\n{env_path}\n\n"
            f"Kredensial akan dienkripsi dan disimpan ke:\n{creds_path}\n\n"
            "Password di file .env asli akan dihapus.\nLanjutkan?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            success, msg = migrate_from_dotenv(env_path, creds_path)
            if success:
                QMessageBox.information(self, "Berhasil", msg)
                self._load_current_state()
            else:
                QMessageBox.warning(self, "Gagal", msg)
    
    def _copy_hw_id(self):
        """Copy hardware ID to clipboard."""
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(get_hardware_id_short())
        
        # Brief feedback
        self.hw_id_display.selectAll()


class SecurityTab(QWidget):
    """Security tab for embedding in main window."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._load_status()
    
    def _build_ui(self):
        layout = QVBoxLayout(self)
        
        # Quick status
        self.status_group = QGroupBox("Status Keamanan")
        status_layout = QVBoxLayout(self.status_group)
        
        self.creds_status = QLabel("Memeriksa kredensial...")
        status_layout.addWidget(self.creds_status)
        
        self.license_status = QLabel("Memeriksa lisensi...")
        status_layout.addWidget(self.license_status)
        
        self.hw_id_label = QLabel(f"Hardware ID: {get_hardware_id_short()}")
        self.hw_id_label.setStyleSheet("font-family: monospace;")
        status_layout.addWidget(self.hw_id_label)
        
        layout.addWidget(self.status_group)
        
        # Actions
        actions_group = QGroupBox("Aksi")
        actions_layout = QVBoxLayout(actions_group)
        
        self.setup_btn = QPushButton("🔧 Buka Setup Keamanan...")
        self.setup_btn.clicked.connect(self._open_setup)
        actions_layout.addWidget(self.setup_btn)
        
        self.refresh_btn = QPushButton("🔄 Refresh Status")
        self.refresh_btn.clicked.connect(self._load_status)
        actions_layout.addWidget(self.refresh_btn)
        
        layout.addWidget(actions_group)
        
        layout.addStretch()
    
    def _load_status(self):
        """Load and display security status."""
        # Credentials
        creds_path = get_credentials_path()
        if creds_path.exists():
            url, user, pwd, err = load_encrypted_credentials(creds_path)
            if err:
                self.creds_status.setText(f"❌ Kredensial: {err}")
                self.creds_status.setStyleSheet("color: red;")
            else:
                self.creds_status.setText(f"✅ Kredensial: Terenkripsi ({user})")
                self.creds_status.setStyleSheet("color: green;")
        else:
            env_path = get_base_path() / ".env"
            if env_path.exists():
                self.creds_status.setText("⚠️ Kredensial: Plain-text (perlu migrasi)")
                self.creds_status.setStyleSheet("color: orange;")
            else:
                self.creds_status.setText("❌ Kredensial: Belum diatur")
                self.creds_status.setStyleSheet("color: red;")
        
        # License
        license_path = get_license_path()
        lm = LicenseManager(license_path)
        valid, msg = lm.validate()
        
        if valid:
            days = lm.days_remaining
            if days is None:
                self.license_status.setText(f"✅ Lisensi: {msg} (Perpetual)")
            else:
                self.license_status.setText(f"✅ Lisensi: {msg} ({days} hari tersisa)")
            self.license_status.setStyleSheet("color: green;")
        else:
            self.license_status.setText(f"❌ Lisensi: {msg}")
            self.license_status.setStyleSheet("color: red;")
    
    def _open_setup(self):
        """Open the setup dialog."""
        dialog = SetupDialog(self)
        dialog.exec()
        self._load_status()


# ============================================================================
# CHECK FUNCTIONS (for main app integration)
# ============================================================================

def check_security_setup() -> tuple[bool, str]:
    """
    Check if security is properly set up.
    Returns (is_ready, message).
    """
    errors = []
    
    # Check crypto availability
    if not CRYPTO_AVAILABLE:
        errors.append("Library cryptography tidak tersedia")
    
    # Check credentials
    creds_path = get_credentials_path()
    env_path = get_base_path() / ".env"
    
    if creds_path.exists():
        url, user, pwd, err = load_encrypted_credentials(creds_path)
        if err:
            errors.append(f"Kredensial error: {err}")
    elif not env_path.exists():
        errors.append("Kredensial belum diatur")
    
    # Check license
    license_path = get_license_path()
    lm = LicenseManager(license_path)
    valid, msg = lm.validate()
    
    if not valid:
        errors.append(f"Lisensi: {msg}")
    
    if errors:
        return False, "\n".join(errors)
    
    return True, "OK"


def require_setup_if_needed(parent=None) -> bool:
    """
    Show setup dialog if needed.
    Returns True if setup is complete, False if user cancelled.
    """
    is_ready, _ = check_security_setup()
    
    if not is_ready:
        dialog = SetupDialog(parent, require_setup=True)
        result = dialog.exec()
        return dialog.setup_complete
    
    return True


def get_credentials_for_automation() -> tuple[str, str, str, str | None]:
    """
    Get credentials for automation.
    Tries encrypted credentials first, then falls back to .env.
    Returns (portal_url, username, password, error_message).
    """
    # Try encrypted credentials first
    creds_path = get_credentials_path()
    if creds_path.exists():
        url, user, pwd, err = load_encrypted_credentials(creds_path)
        if not err:
            return url, user, pwd, None
        # If decryption failed, continue to try .env
    
    # Fallback to .env (for migration compatibility)
    import os
    from dotenv import load_dotenv
    
    env_path = get_base_path() / ".env"
    load_dotenv(env_path, override=True)
    
    portal_url = (os.getenv("PORTAL_URL") or "").strip()
    username = (os.getenv("PORTAL_USERNAME") or os.getenv("USERNAME") or "").strip()
    password = (os.getenv("PORTAL_PASSWORD") or os.getenv("PASSWORD") or "").strip()
    
    if portal_url and username and password:
        return portal_url, username, password, None
    
    return "", "", "", "Kredensial tidak tersedia. Jalankan setup terlebih dahulu."


if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import sys
    
    app = QApplication(sys.argv)
    
    dialog = SetupDialog(require_setup=False)
    dialog.show()
    
    sys.exit(app.exec())
