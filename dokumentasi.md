# Dokumentasi Shipment Automation

## Ringkasan Alur
- Script utama `main.py` (Playwright) membuka portal berdasarkan kredensial (terenkripsi di `.credentials.enc` atau fallback ke `.env`), login, memilih menu sesuai `config.yaml`, mengisi filter (material opsional, tanggal wajib), klik FIND lalu EXPORT (Excel/Print), menyimpan file ke folder unduhan yang dipilih, dan otomatis mengonversi hasil `.xls` menjadi `.xlsx` lalu menghapus `.xls`.
- Konfigurasi selector, tombol, timeout, dan folder unduhan diatur di `config.yaml` sehingga bisa disesuaikan tanpa mengubah kode.
- Jalur eksekusi umum: `ui/app.py` (GUI) untuk run interactive; `run_manual.ps1` untuk run ad-hoc terminal; `run_scheduled.ps1` untuk run harian/headless.

## Struktur Berkas Penting
- `main.py`            : Otomasi Playwright (login, navigasi menu, filter, export, download, trace/video opsi debug).
- `config.yaml`        : Definisi report (`menu_text`, selector filter & tombol, timeout, folder unduhan).
- `.credentials.enc`   : Kredensial terenkripsi (dibuat via tab Keamanan di GUI).
- `.env`               : Fallback `PORTAL_URL`, `PORTAL_USERNAME`, `PORTAL_PASSWORD` jika tidak ada enkripsi.
- `ui/app.py`          : Aplikasi GUI PySide6 dengan tab Run, Scheduler, dan Keamanan.
- `ui/setup_dialog.py` : Dialog setup keamanan & enkripsi kredensial.
- `utils/security.py`  : Modul enkripsi/dekripsi kredensial dan manajemen lisensi.
- `run_manual.ps1`     : Jalankan report secara manual dengan rentang tanggal custom, log & notifikasi.
- `run_scheduled.ps1`  : Jalankan headless (default kemarin-hari ini), cek SSID kantor, log & notifikasi.
- `create_task.ps1`    : Membuat/ubah jadwal Windows Task Scheduler untuk `run_scheduled.ps1`.
- `ShipmentAutomation.spec` : Konfigurasi PyInstaller untuk build EXE portable.
- `logs/`              : Hasil log setiap run.
- `downloads/`         : Hasil unduhan per bulan (plus trace/video saat debug).

## Prasyarat
- Windows dengan PowerShell 5.1+.
- Python 3.12 atau 3.13 (64-bit) dan akses membuat venv.
- Koneksi ke portal dan SSID kantor (default dikunci di `run_scheduled.ps1`).
- Izin mengeksekusi script PowerShell (`ExecutionPolicy` boleh bypass per-invocation).

## Instalasi & Setup Awal
1) Buat virtualenv dan install dependensi:
```
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```
2) Install browser Playwright (Chromium):
```
.\.venv\Scripts\python -m playwright install chromium
```
3) Isi kredensial melalui GUI tab **Keamanan** (disarankan — tersimpan terenkripsi). Atau isi `.env`:
```
PORTAL_URL=https://...
PORTAL_USERNAME=...
PORTAL_PASSWORD=...
```
4) Sesuaikan `config.yaml` bila selector/menu portal berubah (lihat bagian Konfigurasi Report).

## Konfigurasi Report (`config.yaml`)
- `reports.<key>.menu_text`   : Teks menu yang diklik setelah login.
- `filters.dropdown.material` : Selector dropdown material (CSS/xpath). Kosongkan `--material` untuk skip.
- `filters.date.from` / `to`  : Selector input tanggal (format `DD-MM-YYYY`).
- `buttons.find`, `export_excel`, `print` : Selector tombol aksi.
- `timeouts.page_load_ms`, `action_ms`   : Timeout Playwright.
- `downloads_dir` : Folder dasar penyimpanan unduhan (default `downloads`).

Untuk menambah report baru, duplikasi blok `po_complete`, isi `menu_text`, selector filter/tombol, lalu panggil dengan `--report-key <key>`.

## UI Native (PySide6 GUI)
Jalankan GUI:
```
.\.venv\Scripts\python ui/app.py
```

### Tab Run
- Pilih report, date range, material (opsional), folder download, jenis export.
- **Tombol ▶ Run** — mulai proses. Saat berjalan, berubah menjadi **■ Batal** untuk menghentikan proses.
- **Tombol 🗑 Clear Log** — bersihkan isi log kapan saja.
- **Tombol ⟳ Reload config** — muat ulang `config.yaml` tanpa restart.
- Log ditampilkan secara live di area bawah.

### Tab Scheduler
- Buat dan hapus jadwal Windows Task Scheduler langsung dari GUI.
- Pilih report, material, waktu, frekuensi (Harian/Mingguan/Bulanan), dan folder download.
- Hanya aktif saat menjalankan sebagai EXE (mode frozen).

### Tab Keamanan
- Simpan `PORTAL_URL`, username, dan password secara terenkripsi ke `.credentials.enc`.
- Enkripsi menggunakan kunci mesin + lisensi untuk proteksi tambahan.

## Manajemen Playwright Browser

Aplikasi mendeteksi browser Chromium secara **otomatis dan versi-agnostik** tanpa path absolut:
1. **EXE mode** — cari folder `playwright-browsers/` di dalam bundle (`_internal/`).
2. **Fallback sistem** — cari `chrome.exe` / `headless_shell.exe` secara rekursif di `%LOCALAPPDATA%\ms-playwright`.
3. **Bersihkan env var residual** — jika `PLAYWRIGHT_BROWSERS_PATH` menunjuk ke path yang tidak ada (dari instalasi EXE lama), variabel otomatis dihapus sebelum deteksi ulang.

> Tidak perlu mengatur `PLAYWRIGHT_BROWSERS_PATH` secara manual. Cukup jalankan:
> ```
> .\.venv\Scripts\python -m playwright install chromium
> ```

## Build EXE Portable (PyInstaller)
```powershell
# Pastikan chromium sudah terinstall terlebih dahulu
.\.venv\Scripts\python -m playwright install chromium

# Build
.\.venv\Scripts\pyinstaller ShipmentAutomation.spec --clean
```
- Output: `dist/ShipmentAutomation/` — copy seluruh folder ke PC target.
- Browser Chromium (`chromium-1155` untuk Playwright 1.50.0) otomatis di-bundle.
- End-user tidak perlu install Python atau Playwright.

Membuat ZIP untuk distribusi:
```powershell
Compress-Archive -Path "dist\ShipmentAutomation\*" -DestinationPath "ShipmentAutomation-Portable.zip"
```

## Versi dan Kompatibilitas Library
- Python: gunakan 3.12 atau 3.13 (64-bit).
- Dependensi utama (`requirements.txt`):
  - `playwright==1.50.0`
  - `PySide6==6.10.1`
  - `python-dotenv==1.0.1`
  - `pyyaml==6.0.2`
  - `openpyxl==3.1.5`
  - `xlrd==1.2.0`
  - `pyinstaller==6.10.0`
  - `cryptography` (enkripsi kredensial)

Instalasi bersih:
```powershell
Remove-Item -Recurse -Force .\.venv
python -m venv .venv
.\.venv\Scripts\pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python -m playwright install chromium
```

## Menjalankan Manual (ad-hoc via Terminal)
```
powershell -ExecutionPolicy Bypass -File .\run_manual.ps1 -DateFrom 2025-01-01 -DateTo 2025-01-02 [-Material "ABC"]
```
- Default tanpa argumen: kemarin-hari ini, export Excel, `report-key` = `po_complete`.
- Output: log `logs/run_<timestamp>.log`, file di `downloads/<YYYY-MM>/`, otomatis dikonversi ke `.xlsx`.
- Notifikasi: BurntToast jika modul tersedia; fallback WScript popup.

### Menggunakan filter material "-pilih material-"
- Isi argumen material persis dengan label yang muncul di dropdown portal.
- Contoh:
  ```
  powershell -ExecutionPolicy Bypass -File .\run_manual.ps1 -DateFrom 2025-01-01 -DateTo 2025-01-02 -Material "-pilih material-"
  ```

## Menjalankan Terjadwal / Headless
```
powershell -ExecutionPolicy Bypass -File .\run_scheduled.ps1 [-Ssid "SSIDKantor"] [-SkipSsidCheck] [-ReportKey po_complete] [-Material "ABC"]
```
- Default tanggal: kemarin saja.
- Cek SSID: hanya jalan jika SSID aktif sesuai argumen `-Ssid` (kecuali pakai `-SkipSsidCheck`).
- Log: `logs/scheduled_<timestamp>.log`.

## Menjadwalkan dengan Task Scheduler
```
powershell -ExecutionPolicy Bypass -File .\create_task.ps1 -TaskName "Shipment Automation (Daily 08 WiFi)" -Time "08:00"
```

## Mode Debug / Investigasi
```
.\.venv\Scripts\python main.py --report-key po_complete --date-from 2025-01-01 --date-to 2025-01-02 --export excel --headful --slowmo 300 --trace --video
```
- `--headful` : tampilkan browser GUI.
- `--slowmo`  : delay per aksi (ms).
- `--trace`   : simpan `trace.zip` di folder unduhan.
- `--video`   : rekam sesi ke `downloads/<YYYY-MM-DD>/video/`.

## Troubleshooting Ringkas
| Gejala | Solusi |
|--------|--------|
| Login gagal | Cek kredensial di tab Keamanan atau `.env`, cek koneksi ke portal |
| `BrowserType.launch: Executable doesn't exist` | Jalankan `.\.venv\Scripts\python -m playwright install chromium` |
| Selector berubah | Perbarui `config.yaml` sesuai elemen baru portal |
| Unduhan tidak muncul | Cek popup/permission browser, lihat log untuk error download |
| SSID tidak cocok (scheduled) | Jalankan dengan `-SkipSsidCheck` atau perbaiki argumen `-Ssid` |
| Venv tidak ditemukan | Buat `.venv` dan install dependensi (lihat Instalasi) |
| Proses tidak bisa dibatalkan | Klik tombol **■ Batal** di GUI; proses dihentikan max 3 detik |
