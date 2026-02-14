# Instruksi Setup & Instalasi EXE

## ⚠️ Perhatian Penting Sebelum Distribusi

> [!CAUTION]
> **Playwright Chromium Browser** tidak ter-bundle dalam EXE. Pada PC target yang belum memiliki Chromium, aplikasi akan ERROR. Pastikan PC target sudah install Chromium via Playwright.

> [!WARNING]
> **File `.env`** sudah ter-bundle dalam EXE dan berisi kredensial sensitif. Sebelum distribusi ke orang lain:
> 1. Edit file `.env` di folder sumber (hapus/kosongkan password)
> 2. Build ulang EXE dengan `pyinstaller ShipmentAutomation.spec -y`
> 3. User target mengisi credential sendiri dengan mengedit `.env` di folder `_internal`
>
> 🔒 **NEW:** Gunakan fitur **Keamanan & Lisensi** untuk enkripsi kredensial yang lebih aman. Lihat [SECURITY.md](SECURITY.md) untuk detailnya.

---

## 1) Persyaratan & Setup di Perangkat Baru (Developer/Full Setup)

### Persyaratan Sistem
- **OS**: Windows 10/11, PowerShell 5.1+
- **Python**: 3.12 atau 3.13 (64-bit)
- **Disk space**: ~500MB untuk virtualenv + ~400MB untuk Chromium browser

### Langkah Instalasi

1. **Clone/copy** proyek ke folder kerja:
   ```powershell
   cd D:\Projects
   git clone <repo-url> shipment_automation
   cd shipment_automation
   ```

2. **Buat virtualenv**:
   ```powershell
   python -m venv .venv
   ```

3. **Install dependensi**:
   ```powershell
   .\.venv\Scripts\pip install --no-cache-dir -r requirements.txt
   ```

4. **Install browser Playwright** (WAJIB, ~400MB):
   ```powershell
   .\.venv\Scripts\python -m playwright install chromium
   ```
   
   > Browser akan di-install ke `%LOCALAPPDATA%\ms-playwright\`

5. **Isi kredensial** di `.env`:
   ```ini
   PORTAL_URL=https://...
   PORTAL_USERNAME=<your_username>
   PORTAL_PASSWORD=<your_password>
   ```

6. **Sesuaikan** `config.yaml` jika selector/menu portal berubah.

7. **Jalankan GUI**:
   ```powershell
   .\.venv\Scripts\python ui/app.py
   ```

---

## 2) Build EXE untuk Distribusi

### Proses Build

1. **Pastikan semua dependensi terinstall** (lihat bagian 1).

2. **Build dengan PyInstaller** (one-dir, disarankan):
   ```powershell
   .\.venv\Scripts\pyinstaller --noconsole --name ShipmentAutomation `
     --add-data "config.yaml;." --add-data ".env;." ui/app.py
   ```
   
   Hasil build ada di: `dist/ShipmentAutomation/`

3. **Verifikasi hasil build**:
   ```powershell
   Get-ChildItem dist\ShipmentAutomation\_internal | Select-Object Name -First 10
   # Pastikan ada: config.yaml, playwright folder
   ```

### ✅ Checklist Sebelum Distribusi

- [ ] File `config.yaml` ada di `dist\ShipmentAutomation\_internal\`
- [ ] File `.env` ada di `dist\ShipmentAutomation\` (atau `_internal`)
- [ ] Jika `.env` tidak ada, copy manual dari folder sumber
- [ ] Hapus/kosongkan credential sensitif dari `.env` jika perlu
- [ ] Test jalankan `ShipmentAutomation.exe` di PC sumber dulu

---

## 3) Instalasi & Pemakaian di PC Target (End-User)

### Persyaratan PC Target
- **OS**: Windows 10/11 (64-bit)
- **RAM**: Minimal 4GB (disarankan 8GB)
- **Internet**: Untuk download Chromium (~400MB sekali saja)

### Langkah Instalasi

1. **Copy folder** `dist/ShipmentAutomation/` ke PC target.

2. **Siapkan file `.env`** di dalam folder `ShipmentAutomation/`:
   ```ini
   PORTAL_URL=https://...
   PORTAL_USERNAME=<username_anda>
   PORTAL_PASSWORD=<password_anda>
   ```

3. **Install Chromium Browser** (WAJIB untuk pertama kali):
   
   **Opsi A** - Jika PC target PUNYA Python:
   ```powershell
   python -m pip install playwright
   python -m playwright install chromium
   ```
   
   **Opsi B** - Jika PC target TIDAK PUNYA Python:
   - Install Python dari https://www.python.org/downloads/
   - Lalu jalankan perintah Opsi A di atas
   
   **Opsi C** - Copy browser dari PC sumber:
   - Copy folder `%LOCALAPPDATA%\ms-playwright\` dari PC sumber
   - Paste ke lokasi yang sama di PC target

4. **Jalankan aplikasi**:
   ```
   ShipmentAutomation.exe
   ```

---

## 4) Troubleshooting

### ❌ Error: "Executable doesn't exist at ..."
**Penyebab**: Chromium browser belum terinstall.
**Solusi**: Jalankan `python -m playwright install chromium`

### ❌ Error: "PORTAL_URL / USERNAME / PASSWORD belum terisi"
**Penyebab**: File `.env` tidak ada atau kosong.
**Solusi**: Buat/edit file `.env` dengan kredensial yang benar.

### ❌ Error: "Tidak menemukan config.yaml"
**Penyebab**: File `config.yaml` tidak ada di folder aplikasi.
**Solusi**: Copy `config.yaml` dari folder sumber ke `_internal/`.

### ❌ Aplikasi tidak merespon / hang
**Penyebab**: Proses Playwright/Chromium masih berjalan.
**Solusi**: 
1. Buka Task Manager
2. End task semua proses `chromium.exe` dan `node.exe`
3. Jalankan ulang aplikasi

### ❌ Login portal gagal
**Penyebab**: Credential salah atau selector portal berubah.
**Solusi**: 
1. Cek ulang username/password di `.env`
2. Jalankan dengan mode `--headful` untuk debug
3. Update selector di `config.yaml` jika portal berubah

### ❌ Error: "Fatal error in launcher" saat menjalankan pip/python
**Penyebab**: Folder `.venv` dipindahkan dari lokasi aslinya atau path berubah (misal ganti nama folder project). Pip menyimpan absolute path saat instalasi.
**Solusi (Reset Virtual Environment)**:
1. Hapus folder `.venv` lama.
2. Buat ulang virtual environment:
   ```powershell
   python -m venv .venv
   ```
3. Install ulang dependencies:
   ```powershell
   .\.venv\Scripts\pip install -r requirements.txt
   ```
4. Install ulang browser Playwright:
   ```powershell
   .\.venv\Scripts\python -m playwright install chromium
   ```

---

## 5) Struktur File yang Diperlukan

```
ShipmentAutomation/
├── ShipmentAutomation.exe     # Executable utama
├── .env                        # Kredensial (WAJIB, isi manual)
└── _internal/
    ├── config.yaml            # Konfigurasi selector & menu
    ├── playwright/            # Playwright driver (bundled)
    └── ... (dependencies)
```

**Di PC target juga diperlukan** (di luar folder aplikasi):
```
%LOCALAPPDATA%\ms-playwright\
└── chromium-xxxx/             # Browser Chromium (~400MB)
```

---

## 6) Tips & Best Practices

1. **Backup credential**: Simpan credential di tempat aman, jangan hanya di `.env`
2. **Test berkala**: Jalankan aplikasi secara berkala untuk memastikan selector masih valid
3. **Update Chromium**: Jika ada error browser, update dengan `playwright install chromium`
4. **Log files**: Cek folder `logs/` untuk troubleshooting jika ada error

---

## 7) Membuat Installer (Opsional)

Untuk membuat installer Windows yang lebih user-friendly:

1. **Download Inno Setup**: https://jrsoftware.org/isinfo.php

2. **Buat script .iss** dengan konfigurasi:
   - Source: folder `dist\ShipmentAutomation\`
   - Destination: `{app}\ShipmentAutomation`
   - Shortcut: Desktop dan Start Menu

3. **Catatan penting**: Installer TIDAK bisa meng-include Chromium browser. User tetap perlu install Chromium terpisah.

---

## 8) Kompatibilitas Versi Library

> [!IMPORTANT]
> Lihat file `VERSIONS.md` untuk dokumentasi lengkap versi library yang digunakan.

### Versi Tercatat Saat Ini (2024-12-24)

| Library | Versi | Catatan |
|---------|-------|---------|
| Python | 3.13.3 | 64-bit, Windows |
| playwright | 1.50.0 | + Chromium browser terpisah |
| PySide6 | 6.10.1 | Qt6 GUI framework |
| xlrd | **1.2.0** | ⚠️ Jangan upgrade ke 2.0+ |
| openpyxl | 3.1.5 | Baca/tulis .xlsx |
| pyinstaller | 6.10.0 | Build EXE |

### ⚠️ Library yang Tidak Boleh Di-upgrade

- **xlrd**: Tetap gunakan versi **1.2.0**. Versi 2.0+ tidak support file `.xls` (Excel 97-2003).

### Tips Update Library

1. Backup `requirements.txt` sebelum update
2. Test di virtualenv terpisah dulu
3. Jalankan `pip check` setelah update untuk cek conflicts
4. Build ulang EXE dan test di PC berbeda
5. Update file `VERSIONS.md` jika berhasil
