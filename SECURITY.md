# Panduan Keamanan & Lisensi Shipment Automation

Aplikasi ini dilengkapi dengan fitur keamanan untuk melindungi kredensial sensitif dan sistem lisensi untuk mengontrol distribusi aplikasi.

## 🔐 1. Enkripsi Kredensial

Aplikasi ini menggunakan sistem enkripsi **Machine-Bound** untuk melindungi password portal Anda. Kredensial yang tersimpan **hanya dapat didekripsi di komputer yang sama** tempat kredensial tersebut dibuat. Jika file kredensial dicopy ke komputer lain, file tersebut *tidak akan bisa dibaca*.

### Cara Menggunakan:
1. Buka aplikasi (`ShipmentAutomation.exe`).
2. Masuk ke tab **Keamanan** atau jika baru pertama kali, dialog Setup akan muncul otomatis.
3. Masukkan `Portal URL`, `Username`, dan `Password`.
4. Klik **Enkripsi & Simpan**.
5. File `.credentials.enc` akan dibuat di folder aplikasi.

### Migrasi dari .env
Jika Anda sebelumnya menggunakan file `.env`:
1. Buka menu Setup Keamanan.
2. Klik tombol **Migrasi dari .env**.
3. Aplikasi akan membaca kredensial lama, mengenkripsinya, dan menyimpannya dengan aman.

---

## 📜 2. Sistem Lisensi (Hardware Lock)

Untuk mencegah penggunaan tidak sah, aplikasi ini dilindungi oleh sistem lisensi berbasis Hardware ID. Aplikasi tidak akan dapat berjalan (baik mode GUI maupun Scheduled) tanpa lisensi yang valid.

### Cara Aktivasi (End-User):
1. Saat aplikasi dijalankan pertama kali, buka tab **Lisensi** pada dialog Setup.
2. Anda akan melihat **Hardware ID** unik komputer Anda (contoh: `A1B2-C3D4-E5F6-G7H8`).
3. Klik tombol **Copy** dan kirimkan ID tersebut ke Administrator/Developer.
4. Tunggu Administrator memberikan file lisensi (`license.json`).
5. Letakkan file `license.json` di folder yang sama dengan `ShipmentAutomation.exe`.
6. Klik **Refresh Status** atau restart aplikasi untuk verifikasi.

> ⚠️ **PENTING:** End-user TIDAK dapat membuat lisensi sendiri. Lisensi harus dibuat oleh Administrator menggunakan tool khusus.

---

## 🔑 3. License Generator (Admin Only)

Tool terpisah untuk Administrator membuat file lisensi. **JANGAN distribusikan tool ini ke end-user!**

### Lokasi:
```
tools/license_generator.py
```

### Cara Menjalankan:
```powershell
.\.venv\Scripts\python tools\license_generator.py
```

### Workflow Administrator:
1. Terima **Hardware ID** dari end-user (format: `XXXX-XXXX-XXXX-XXXX`).
2. Jalankan License Generator.
3. Masukkan Hardware ID dan nama pemegang lisensi.
4. Pilih tipe lisensi (Perpetual, Trial, 1 Tahun, atau Custom).
5. Klik **Generate License**.
6. Simpan file `license.json` dan kirimkan ke end-user.

### Screenshot Tool:
```
┌─────────────────────────────────────────────────────┐
│  ⚠️ ADMIN TOOL - Jangan distribusikan ke end-user! │
├─────────────────────────────────────────────────────┤
│  Input Data Lisensi                                 │
│  ─────────────────                                  │
│  Hardware ID:  [A1B2-C3D4-E5F6-G7H8]               │
│  Nama Pemegang: [PT Contoh Indonesia    ]           │
│  Tipe Lisensi: [Perpetual (Selamanya) ▼]           │
│                                                     │
│         [🔐 Generate License]                       │
├─────────────────────────────────────────────────────┤
│  Output License (JSON)                              │
│  ─────────────────────                              │
│  {                                                  │
│    "hardware_id": "A1B2-C3D4-E5F6-G7H8",           │
│    "issued_to": "PT Contoh Indonesia",             │
│    "expires_at": null,                             │
│    ...                                              │
│  }                                                  │
│         [💾 Simpan ke File]  [📋 Copy]             │
└─────────────────────────────────────────────────────┘
```

---

## ⚠️ Troubleshooting Keamanan

**Q: Aplikasi tidak mau jalan di Task Scheduler setelah pindah PC/harddisk?**
A: Karena enkripsi terikat pada hardware (Motherboard/Disk/MAC), perubahan hardware signifikan akan mengubah Hardware ID.
*Solusi*: 
1. Buka aplikasi mode GUI.
2. Setup ulang kredensial (input ulang password dan simpan).
3. Minta lisensi baru dari Administrator dengan Hardware ID yang baru.

**Q: "Error: Lisensi tidak valid" saat menjalankan otomatis?**
A: Pastikan file `license.json` ada dan Hardware ID cocok dengan PC tersebut. Jalankan aplikasi secara manual (GUI) untuk melihat detail error.

**Q: Apakah saya masih butuh file .env?**
A: Tidak wajib. Jika `.credentials.enc` sudah ada dan valid, aplikasi akan menggunakannya. File `.env` hanya digunakan sebagai fallback jika file enkripsi rusak/hilang.

**Q: Bagaimana jika Hardware ID berubah setelah upgrade komponen?**
A: Hardware ID dihitung dari kombinasi UUID motherboard, MAC address, dan serial disk. Jika salah satu berubah signifikan:
1. Hardware ID akan berbeda
2. Lisensi lama tidak valid
3. Minta lisensi baru ke Administrator

---

## 📋 File Penting

### File End-User (didistribusikan):
| File | Fungsi | Keamanan |
|------|--------|----------|
| `ShipmentAutomation.exe` | Aplikasi utama | - |
| `.credentials.enc` | Kredensial terenkripsi | 🔒 Terikat Hardware |
| `license.json` | File lisensi | 🔒 Terikat Hardware + Signed |

### File Developer/Admin (JANGAN didistribusikan):
| File | Fungsi | Alasan |
|------|--------|--------|
| `tools/license_generator.py` | Membuat lisensi | Berisi secret signing key |
| `utils/security.py` | Source code keamanan | Berisi algoritma enkripsi |

---

## 🛡️ Keamanan Secret Key

File `tools/license_generator.py` mengandung **SECRET_KEY** yang digunakan untuk menandatangani lisensi. 

> ⚠️ **PERINGATAN:** Jika secret key bocor ke end-user, mereka dapat membuat lisensi sendiri!

**Best Practice:**
1. Jangan commit `tools/` ke repository publik
2. Simpan License Generator hanya di komputer admin
3. Pertimbangkan untuk menyimpan SECRET_KEY di environment variable
