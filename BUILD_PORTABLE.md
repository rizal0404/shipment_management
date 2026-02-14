# Build Portable ShipmentAutomation.exe

## Prerequisites

1. **Python 3.12+** terinstall dengan pip
2. **Virtual environment** sudah dibuat dan dependensi terinstall:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install -r requirements.txt
   ```
3. **Playwright Chromium** sudah terinstall:
   ```powershell
   .\.venv\Scripts\python -m playwright install chromium
   ```

## Build Commands

### Build Portable EXE (dengan bundled browser)

```powershell
cd "d:\shipment_automation_starter - Copy"
.\.venv\Scripts\pyinstaller ShipmentAutomation.spec --clean
```

Build akan memakan waktu beberapa menit karena meng-copy browser (~253MB).

### Hasil Build

Output berada di folder `dist/ShipmentAutomation/`:
- `ShipmentAutomation.exe` - Executable utama
- `playwright-browsers/` - Folder berisi Chromium headless shell
- File pendukung lainnya

**Estimasi ukuran total: ~400-500MB**

## Distribusi

1. **Copy seluruh folder** `dist/ShipmentAutomation/` ke PC target
2. End-user cukup **double-click** `ShipmentAutomation.exe`
3. Tidak perlu install Python atau Playwright!

### Membuat ZIP untuk distribusi

```powershell
Compress-Archive -Path "dist\ShipmentAutomation\*" -DestinationPath "ShipmentAutomation-Portable.zip"
```

## Troubleshooting

### Error: "Chromium browser tidak ditemukan"

Browser tidak ter-bundle dengan benar. Pastikan:
1. `playwright install chromium` sudah dijalankan sebelum build
2. Folder `%LOCALAPPDATA%\ms-playwright\chromium_headless_shell-1200` ada

### EXE tidak mau jalan

1. Cek apakah antivirus memblokir
2. Pastikan menjalankan dari folder yang berisi semua file (jangan pindahkan EXE saja)

### Browser crash

Jika menggunakan Windows versi lama, mungkin butuh update:
- Visual C++ Redistributable 2019 atau lebih baru
- Windows 10 1809 atau lebih baru
