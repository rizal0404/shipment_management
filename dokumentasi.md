# Dokumentasi Shipment Automation

## Ringkasan Alur
- Script utama `main.py` (Playwright) membuka portal berdasarkan kredensial di `.env`, login, memilih menu sesuai `config.yaml`, mengisi filter (material opsional, tanggal wajib), klik FIND lalu EXPORT (Excel/Print), menyimpan file ke `downloads/<YYYY-MM>/`, dan otomatis mengonversi hasil `.xls` menjadi `.xlsx` lalu menghapus `.xls`.
- Konfigurasi selector, tombol, timeout, dan folder unduhan diatur di `config.yaml` sehingga bisa disesuaikan tanpa mengubah kode.
- Jalur eksekusi umum: `run_manual.ps1` untuk run ad-hoc, `run_scheduled.ps1` untuk run harian/headless; `create_task.ps1` membantu membuat Task Scheduler.

## Struktur Berkas Penting
- `main.py`      : Otomasi Playwright (login, navigasi menu, filter, export, download, trace/video opsi debug).
- `config.yaml`  : Definisi report (`menu_text`, selector filter & tombol, timeout, folder unduhan).
- `.env`         : `PORTAL_URL`, `PORTAL_USERNAME`, `PORTAL_PASSWORD`.
- `run_manual.ps1`: Jalankan report secara manual dengan rentang tanggal custom, log & notifikasi.
- `run_scheduled.ps1`: Jalankan headless (default kemarin-hari ini), cek SSID kantor, log & notifikasi.
- `create_task.ps1`: Membuat/ubah jadwal Windows Task Scheduler untuk `run_scheduled.ps1`.
- `logs/`        : Hasil log setiap run.
- `downloads/`   : Hasil unduhan per tanggal (plus trace/video saat debug).
- `ui/app.py`    : Aplikasi GUI PySide6 untuk menjalankan `main.py` dengan form (report, tanggal, material, opsi debug) dan viewer log live.

## Prasyarat
- Windows dengan PowerShell 5.1+.
- Python 3.12/3.13 (64-bit) dan akses membuat venv.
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
3) Isi `.env` dengan kredensial portal:
```
PORTAL_URL=https://...
PORTAL_USERNAME=...
PORTAL_PASSWORD=...
```
4) Sesuaikan `config.yaml` bila selector/menu portal berubah (lihat bagian Konfigurasi Report).
5) Catatan versi Python: venv direkomendasikan menggunakan Python 3.12 (wheel Playwright tersedia).

## Konfigurasi Report (`config.yaml`)
- `reports.<key>.menu_text` : Teks menu yang diklik setelah login.
- `filters.dropdown.material`: Selector dropdown material (boleh CSS/xpath). Kosongkan argumen `--material` untuk skip.
- `filters.date.from` / `to`: Selector input tanggal (format yang diisi `DD-MM-YYYY`).
- `buttons.find`, `export_excel`, `print`: Selector tombol aksi.
- `timeouts.page_load_ms`, `action_ms`: Timeout Playwright.
- `downloads_dir`: Folder dasar penyimpanan unduhan (default `downloads`).
Untuk menambah report baru, duplikasi blok `po_complete`, isi `menu_text`, selector filter/tombol, lalu panggil dengan `--report-key <key>`.

## UI Native (PySide6)
- Jalankan GUI: `.\.venv\Scripts\python ui/app.py` (pastikan `.env` dan `config.yaml` sudah terisi).
- Fitur: pilih report (terbaca dari `config.yaml`), date range, material opsional, jenis export, headful/slowmo (debug), tombol Run, log live.
- GUI menjalankan `main.py` via interpreter Python yang terdeteksi (`.venv/Scripts/python.exe` jika ada).

### Build EXE dengan PyInstaller (one-dir disarankan untuk Playwright)
```
.\.venv\Scripts\pyinstaller --noconsole --name ShipmentAutomation ^
  --add-data "config.yaml;." --add-data ".env;." ui/app.py
```
- Pastikan browser Playwright sudah terpasang (`.\.venv\Scripts\python -m playwright install chromium`) sebelum build.
- Hasil ada di `dist/ShipmentAutomation/`; bisa dibungkus installer (Inno Setup/NSIS) jika perlu shortcut/uninstall.

## Versi dan kompatibilitas library
- Python: gunakan 3.12 atau 3.13 (64-bit). Playwright 1.50.0 dan PySide6 6.10.1 memiliki wheel untuk 3.13; versi lebih lama (mis. Playwright 1.47) memaksa greenlet 3.0.3 yang tidak punya wheel cp313 dan akan gagal build.
- Dependensi utama (`requirements.txt`):
  - python-dotenv==1.0.1
  - playwright==1.50.0
  - pyyaml==6.0.2
  - openpyxl==3.1.5
  - xlrd==1.2.0
  - PySide6==6.10.1
  - pyinstaller==6.10.0
- Instalasi bersih (hindari cache/compat issue):
  ```
  Remove-Item -Recurse -Force .\.venv
  python -m venv .venv
  .\.venv\Scripts\pip install --no-cache-dir -r requirements.txt
  .\.venv\Scripts\python -m playwright install chromium
  ```
- Jika memakai Python 3.10/3.11, versi di atas tetap kompatibel; jika terkunci di Python lebih lama, sesuaikan Playwright ke rilisan yang menyediakan wheel untuk versi Python tersebut.

## Menjalankan Manual (ad-hoc)
Gunakan saat butuh rentang tanggal khusus atau uji cepat.
```
powershell -ExecutionPolicy Bypass -File .\run_manual.ps1 -DateFrom 2025-01-01 -DateTo 2025-01-02 [-Material "ABC"]
```
- Default tanpa argumen: kemarin-hari ini, export Excel, `report-key` = `po_complete`.
- Output: log `logs/run_<timestamp>.log`, file di `downloads/<YYYY-MM>/` (bulan berjalan), otomatis dikonversi ke `.xlsx` dan file `.xls` dihapus setelah konversi sukses.
- Nama file hasil download otomatis ditambahkan tanggal (contoh `lap_complete_01-01-2025_to_02-01-2025.xlsx`) untuk menghindari tertimpa.
- Notifikasi: BurntToast jika modul tersedia; fallback WScript popup.

### Menggunakan filter material "-pilih material-"
- Beberapa portal mewajibkan memilih entri default berlabel `-pilih material-` sebelum tombol FIND aktif atau data tampil.
- Isi argumen material persis dengan label tersebut agar Playwright memilihnya.
- Contoh manual: 
  ```
  powershell -ExecutionPolicy Bypass -File .\run_manual.ps1 -DateFrom 2025-01-01 -DateTo 2025-01-02 -Material "-pilih material-"
  ```
- Contoh terjadwal: 
  ```
  powershell -ExecutionPolicy Bypass -File .\run_scheduled.ps1 -Material "-pilih material-"
  ```
- Contoh langsung Python (debug/headful): 
  ```
  .\.venv\Scripts\python main.py --report-key po_complete --date-from 2025-01-01 --date-to 2025-01-02 --material "-pilih material-" --export excel --headful --slowmo 300
  ```
- Pastikan penulisan label sama persis dengan yang muncul di dropdown; skrip memilih berdasarkan label.

## Menjalankan Terjadwal / Headless
Script utama: `run_scheduled.ps1` (headless, cek SSID).
```
powershell -ExecutionPolicy Bypass -File .\run_scheduled.ps1 [-Ssid "SSIDKantor"] [-SkipSsidCheck] [-ReportKey po_complete] [-Material "ABC"]
```
- Default tanggal: kemarin saja (contoh: jika hari ini 25/12, maka tanggal yang diambil adalah 24/12 - 24/12 untuk mendapatkan data 24 jam kemarin).
- Cek SSID: hanya jalan jika SSID aktif sesuai argumen `-Ssid` (kecuali pakai `-SkipSsidCheck`).
- Log: `logs/scheduled_<timestamp>.log`; unduhan di `downloads/<YYYY-MM>/`, otomatis dikonversi ke `.xlsx` dan file `.xls` dihapus setelah konversi sukses.

## Menjadwalkan dengan Task Scheduler
Buat/ubah task harian memakai helper:
```
powershell -ExecutionPolicy Bypass -File .\create_task.ps1 -TaskName "Shipment Automation (Daily 08 WiFi)" -Time "08:00"
```
- Task menjalankan `run_scheduled.ps1` dengan ExecutionPolicy bypass.
- Setelah dibuat, di Task Scheduler bisa atur opsi "Run whether user is logged on or not" dan kondisi jaringan sesuai kebutuhan.

## Mode Debug / Investigasi
Jalankan Python langsung untuk observasi UI atau merekam trace/video:
```
.\.venv\Scripts\python main.py --report-key po_complete --date-from 2025-01-01 --date-to 2025-01-02 --export excel --headful --slowmo 300 --trace --video
```
- `--headful`: tampilkan browser GUI.
- `--slowmo`: delay per aksi (ms) untuk melihat step.
- `--trace`: simpan `trace.zip` di folder tanggal unduhan.
- `--video`: rekam sesi ke `downloads/<YYYY-MM-DD>/video/`.

## Notifikasi, Log, dan Output
- Log PowerShell: `logs/run_*.log` (manual) atau `logs/scheduled_*.log` (jadwal).
- File unduhan: `downloads/<YYYY-MM>/` (per bulan) dengan nama berlabel tanggal dan dikonversi ke `.xlsx`; file `.xls` dihapus setelah konversi sukses.
- Notifikasi: BurntToast jika modul tersedia, fallback WScript popup; menampilkan status sukses/gagal dan lokasi log/unduhan.

## Troubleshooting Ringkas
- Login gagal: cek `.env` (URL/user/pass) dan koneksi ke portal.
- Selector berubah: perbarui `config.yaml` sesuai elemen baru portal.
- Unduhan tidak muncul: cek popup/permission browser; pastikan Playwright chromium sudah terinstall; lihat log untuk error download.
- SSID tidak cocok (scheduled): jalankan dengan `-SkipSsidCheck` atau perbaiki argumen `-Ssid`.
- Venv tidak ditemukan: pastikan `.venv` ada; jika belum, buat dan install dependensi (lihat Instalasi).
