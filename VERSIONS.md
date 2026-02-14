# Kompatibilitas Versi Library

Dokumen ini mencatat versi library yang digunakan dan catatan kompatibilitas untuk referensi di masa depan.

---

## Versi Tercatat (2024-12-24)

### Environment
| Item | Versi | Catatan |
|------|-------|---------|
| Python | 3.13.3 | 64-bit, Windows |
| pip | 25.3 | - |
| OS | Windows 10/11 | 64-bit required |

### Library Utama

| Library | Versi | Min Python | Catatan Penting |
|---------|-------|------------|-----------------|
| `playwright` | 1.50.0 | 3.8+ | Memerlukan `playwright install chromium` terpisah |
| `PySide6` | 6.10.1 | 3.9+ | Qt6 bindings, versi 6.8+ ada API changes |
| `openpyxl` | 3.1.5 | 3.8+ | Untuk file .xlsx modern |
| `xlrd` | **1.2.0** | 2.7+ | ⚠️ **JANGAN upgrade ke 2.0+** (tidak support .xls) |
| `pyinstaller` | 6.10.0 | 3.8+ | Build standalone EXE |
| `python-dotenv` | 1.0.1 | 3.8+ | Load .env files |
| `pyyaml` | 6.0.2 | 3.8+ | Parsing YAML config |

### Library Dependency (Auto-installed)

| Library | Versi | Parent |
|---------|-------|--------|
| `pyee` | 12.1.1 | playwright |
| `greenlet` | 3.3.0 | playwright |
| `shiboken6` | 6.10.1 | PySide6 |
| `PySide6_Essentials` | 6.10.1 | PySide6 |
| `PySide6_Addons` | 6.10.1 | PySide6 |
| `et_xmlfile` | 2.0.0 | openpyxl |
| `altgraph` | 0.17.5 | pyinstaller |
| `pefile` | 2024.8.26 | pyinstaller |
| `pywin32-ctypes` | 0.2.3 | pyinstaller |
| `pyinstaller-hooks-contrib` | 2025.10 | pyinstaller |
| `typing_extensions` | 4.15.0 | playwright |
| `packaging` | 25.0 | pyinstaller |

---

## ⚠️ Catatan Upgrade

### Playwright
```bash
# Setelah upgrade playwright, WAJIB install ulang browser:
pip install playwright==<new_version>
python -m playwright install chromium

# Cek versi browser yang terinstall:
python -m playwright --version
```

**Breaking Changes yang Mungkin Terjadi:**
- API `sync_playwright()` mungkin berubah di major version
- Selector default mungkin berbeda
- Browser version akan berubah (cek `%LOCALAPPDATA%\ms-playwright\`)

### PySide6
```bash
# Cek kompatibilitas Python:
pip install PySide6==<version> --dry-run
```

**Breaking Changes:**
- Versi 6.8+ menggunakan `exec()` bukan `exec_()`
- API beberapa widget mungkin berubah
- Minimal Python 3.9 untuk versi terbaru

### xlrd
> [!CAUTION]
> **JANGAN upgrade xlrd ke versi 2.0+**
> 
> xlrd 2.0+ menghapus support untuk format `.xls` (Excel 97-2003).
> Aplikasi ini memerlukan kemampuan membaca file `.xls` dari portal.

```bash
# Jika tidak sengaja upgrade:
pip install xlrd==1.2.0 --force-reinstall
```

### PyInstaller
```bash
# Jika ada error hooks setelah upgrade:
pip install --upgrade pyinstaller-hooks-contrib
```

**Tips:**
- Selalu test build setelah upgrade
- Cek folder `dist/` untuk memastikan semua files ter-bundle
- Jalankan EXE di environment yang berbeda untuk testing

---

## Perintah Berguna

### Cek Dependency Conflicts
```bash
pip check
```

### Export Exact Versions
```bash
pip freeze > requirements-lock.txt
```

### Install dari Lock File
```bash
pip install -r requirements-lock.txt
```

### Melihat Outdated Packages
```bash
pip list --outdated
```

---

## Checklist Update Library

Sebelum update library apapun, ikuti checklist ini:

- [ ] Baca release notes / changelog library yang akan diupdate
- [ ] Cek breaking changes
- [ ] Backup `requirements.txt` dan `requirements-lock.txt`
- [ ] Update di environment terpisah dulu (test venv)
- [ ] Jalankan `pip check` untuk cek conflicts
- [ ] Test aplikasi manual (GUI, automation, export)
- [ ] Build ulang EXE dengan PyInstaller
- [ ] Test EXE di PC yang berbeda
- [ ] Update dokumentasi versi jika berhasil
