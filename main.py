
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime
import xlrd
from openpyxl import Workbook
import yaml
from dotenv import load_dotenv

# Deteksi apakah berjalan sebagai bundle PyInstaller atau development
def get_base_path():
    """Return base path: _MEIPASS saat frozen, atau folder proyek saat development."""
    if getattr(sys, "frozen", False):
        # Saat di-bundle PyInstaller, data files ada di _MEIPASS
        return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    else:
        # Development mode: relatif ke lokasi main.py
        return Path(__file__).resolve().parent

BASE_PATH = get_base_path()
DOTENV_PATH = BASE_PATH / ".env"
load_dotenv(DOTENV_PATH, override=True)

# Konfigurasi Playwright browser path
# Logika pemilihan browser:
# 1. Prioritas 1: Browser yang di-bundle bersama EXE (playwright-browsers/)
# 2. Prioritas 2: Lokasi sistem standar (%LOCALAPPDATA%\ms-playwright)
# Versi browser dideteksi otomatis dari folder yang tersedia (tidak hardcode)
def _find_chromium_exe(browsers_root: Path) -> Path | None:
    """Cari chrome.exe atau headless_shell.exe di bawah browsers_root secara dinamis."""
    for pattern in ["**/chrome-win/chrome.exe", "**/chrome-linux/chrome",
                    "**/chrome-win/headless_shell.exe", "**/headless_shell.exe", "**/chrome.exe"]:
        found = list(browsers_root.glob(pattern))
        if found:
            return found[0]
    return None


def setup_playwright_browsers():
    """Setup Playwright untuk menggunakan browser bundle atau browser yang sudah terinstall."""
    # Bersihkan env var yang mungkin residual / sudah tidak valid
    existing = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
    if existing and not Path(existing).exists():
        del os.environ["PLAYWRIGHT_BROWSERS_PATH"]
        print(f"[INFO] Cleared invalid PLAYWRIGHT_BROWSERS_PATH: {existing}")

    if getattr(sys, "frozen", False):
        # Saat di-bundle: gunakan playwright-browsers yang ada di _internal/
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
        bundled_browsers = base / "playwright-browsers"
        if bundled_browsers.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(bundled_browsers)
            print(f"[INFO] Using bundled browsers: {bundled_browsers}")
            return

    # Fallback: cari di lokasi sistem standar ms-playwright
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        browsers_path = Path(local_app_data) / "ms-playwright"
        if browsers_path.exists():
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers_path)
            print(f"[INFO] Using system browsers: {browsers_path}")
            return

    # Browser tidak ditemukan di manapun (tidak raise di sini, biarkan Playwright coba sendiri)
    print("[WARNING] ms-playwright folder tidak ditemukan. Jalankan: playwright install chromium")


setup_playwright_browsers()

from playwright.sync_api import sync_playwright
from playwright.sync_api import TimeoutError as PWTimeoutError


def close_datepicker_overlays(ctx):
    # 1) tekan ESC beberapa kali untuk menutup popup
    try:
        ctx.keyboard.press("Escape")
        ctx.keyboard.press("Escape")
    except Exception:
        pass
    # 2) blur elemen yang aktif
    try:
        ctx.evaluate("() => document.activeElement && document.activeElement.blur()")
    except Exception:
        pass
    # 3) coba sembunyikan elemen kalender yang umum (Dynarch/datepicker lama)
    try:
        ctx.evaluate("""
        () => {
          const selectors = [
            '.DynarchCalendar', '.calendar', '.datepicker', '.ui-datepicker', 
            '[id*="Calendar"]', '[class*="Calendar"]'
          ];
          for (const sel of selectors) {
            document.querySelectorAll(sel).forEach(el => { el.style.display = 'none'; });
          }
        }
        """)
    except Exception:
        pass

def log(msg):
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)

def ensure_dir(p: Path):
    p.mkdir(parents=True, exist_ok=True)

def build_export_filename(suggested_name: str, date_from, date_to):
    """Generate a unique export filename using the date range to avoid overwrite."""
    stem = Path(suggested_name).stem or "export"
    suffix = Path(suggested_name).suffix or ".xls"
    fmt = "%d-%m-%Y"  # gunakan dash agar aman untuk nama file
    if date_from == date_to:
        date_label = date_from.strftime(fmt)
    else:
        date_label = f"{date_from.strftime(fmt)}_to_{date_to.strftime(fmt)}"
    return f"{stem}_{date_label}{suffix}"

def convert_xls_to_xlsx(xls_path: Path):
    """Convert .xls to .xlsx for better compatibility; hapus .xls jika konversi sukses."""
    if xls_path.suffix.lower() != ".xls":
        return xls_path
    xlsx_path = xls_path.with_suffix(".xlsx")
    try:
        with open(os.devnull, "w") as null:  # bisukan peringatan xlrd di stderr
            book = xlrd.open_workbook(xls_path, logfile=null)
        wb = Workbook()
        # hapus sheet default
        if wb.active:
            wb.remove(wb.active)
        for sheet_name in book.sheet_names():
            sh = book.sheet_by_name(sheet_name)
            ws = wb.create_sheet(sheet_name or "Sheet1")
            for row_idx in range(sh.nrows):
                ws.append(sh.row_values(row_idx))
        wb.save(xlsx_path)
        try:
            xls_path.unlink(missing_ok=True)
        except Exception as e_unlink:
            log(f"PERINGATAN: XLSX berhasil, tapi gagal hapus sumber .xls ({e_unlink}); file: {xls_path}")
        log(f"Konversi XLS -> XLSX: {xlsx_path}")
        return xlsx_path
    except Exception as e:
        log(f"PERINGATAN: gagal konversi ke XLSX ({e}); file asli disimpan: {xls_path}")
        return xls_path

def wait_and_click(page_like, selector):
    loc = page_like.locator(selector).first
    loc.wait_for(state="visible", timeout=15000)
    try:
        loc.click()  # normal
    except PWTimeoutError:
        # kalau masih ketutup overlay, paksa klik
        loc.click(force=True)

def js_set_value_and_change(page_like, selector, value):
    page_like.evaluate(
        """([sel, val]) => {
            const xp = sel.startsWith('xpath=') ? sel.slice(6) : sel;
            const node = xp.startsWith('/') ? document.evaluate(xp, document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue
                                            : document.querySelector(xp);
            if (!node) return false;
            node.value = val;
            node.dispatchEvent(new Event('input', { bubbles: true }));
            node.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        }""",
        [selector, value]
    )

def find_nav_frame(page, menu_text):
    for f in page.frames:
        try:
            if f.get_by_text("Laporan", exact=False).count() > 0 or f.get_by_text(menu_text, exact=False).count() > 0:
                return f
        except Exception:
            pass
    return None

def find_content_frame(page):
    for f in page.frames:
        try:
            if f.get_by_text("Export To Excel", exact=False).count() > 0:
                return f
        except Exception:
            pass
    return page

def run(report_key, material, date_from, date_to, export, headful, slowmo, trace=False, video=False, downloads_dir=None):
    # Try to load credentials from encrypted file first, then fallback to .env
    portal_url = ""
    username = ""
    password = ""
    
    try:
        from utils.security import load_encrypted_credentials, get_credentials_path
        creds_path = get_credentials_path()
        if creds_path.exists():
            url, user, pwd, err = load_encrypted_credentials(creds_path)
            if not err:
                portal_url = url or ""
                username = user or ""
                password = pwd or ""
                log("[SECURITY] Menggunakan kredensial terenkripsi")
    except ImportError:
        pass  # Security module not available, use .env
    except Exception as e:
        log(f"[WARNING] Gagal load kredensial terenkripsi: {e}")
    
    # Fallback to .env if encrypted credentials not available
    if not (portal_url and username and password):
        portal_url = (os.getenv("PORTAL_URL") or "").strip()
        username = (os.getenv("PORTAL_USERNAME") or os.getenv("USERNAME") or "").strip()
        password = (os.getenv("PORTAL_PASSWORD") or os.getenv("PASSWORD") or "").strip()
        if portal_url and username and password:
            log("[SECURITY] Menggunakan kredensial dari .env (tidak terenkripsi)")
    
    if not (portal_url and username and password):
        log("ERROR: Kredensial tidak tersedia. Jalankan setup keamanan terlebih dahulu.")
        log("       Atau isi file .env dengan PORTAL_URL, PORTAL_USERNAME, PORTAL_PASSWORD")
        sys.exit(1)

    with open(BASE_PATH / "config.yaml", "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    report = cfg["reports"].get(report_key)
    if not report:
        log(f"ERROR: report-key '{report_key}' tidak ditemukan di config.yaml")
        sys.exit(1)

    # Use provided downloads_dir, or fall back to config, or default to "downloads"
    if downloads_dir:
        downloads_root = Path(downloads_dir)
    else:
        downloads_root = Path(cfg.get("downloads_dir", "downloads"))
    target_dir = downloads_root / datetime.now().strftime("%Y-%m")
    ensure_dir(target_dir)
    log(f"Download folder: {target_dir}")

    with sync_playwright() as p:
        launch_args = {
            "headless": not headful,
            "slow_mo": slowmo,
            "args": ["--start-maximized"],
            "ignore_default_args": ["--enable-automation"]
        }

        # Cari executable secara dinamis dari PLAYWRIGHT_BROWSERS_PATH
        # agar tidak terikat path absolut atau versi tertentu
        browsers_root_str = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")
        if browsers_root_str:
            browsers_root = Path(browsers_root_str)
            exe = _find_chromium_exe(browsers_root)
            if exe:
                launch_args["executable_path"] = str(exe)
                log(f"[INFO] Using chromium: {exe}")

        browser = p.chromium.launch(**launch_args)

        ctx_args = dict(accept_downloads=True, ignore_https_errors=True, viewport={"width":1600,"height":900})
        if video:
            # simpan video per-run di folder downloads/YYYY-MM-DD/video
            video_dir = (target_dir / "video"); video_dir.mkdir(parents=True, exist_ok=True)
            ctx_args["record_video_dir"] = video_dir.as_posix()

        context = browser.new_context(**ctx_args)
        page = context.new_page()

        if trace:
            context.tracing.start(title="shipment-run", screenshots=True, snapshots=True, sources=True)

        try:
            # Login
            log("Membuka portal...")
            page.goto(portal_url, timeout=cfg["timeouts"]["page_load_ms"])
            page.locator("#ctl0_ctl3_Username").wait_for(state="visible", timeout=15000)
            page.locator("#ctl0_ctl3_Username").fill(username)
            page.locator("#ctl0_ctl3_Password").fill(password)
            login_btn = page.locator("input[type='submit'][value='Login'], button:has-text('Login')").first
            if login_btn.count() > 0:
                login_btn.click()
            else:
                page.keyboard.press("Enter")
            page.wait_for_load_state("networkidle")

            # Menu
            menu_text = report["menu_text"]
            nav = find_nav_frame(page, menu_text)
            target = nav if nav else page
            log(f"Membuka menu: {menu_text}")
            try:
                target.get_by_role("link", name=menu_text, exact=False).first.click(timeout=30000)
            except Exception:
                target.get_by_text(menu_text, exact=False).first.click(timeout=30000)

            # Content frame & filters
            content = find_content_frame(page)
            filters = report["filters"]
            df = date_from.strftime("%d-%m-%Y")
            dt = date_to.strftime("%d-%m-%Y")

            # Material
            mat_sel = filters["dropdown"]["material"]
            if material:  # hanya isi kalau ada
                try:
                    content.select_option(mat_sel, label=material)
                except Exception:
                    js_set_value_and_change(content, mat_sel, material)
                content.wait_for_timeout(300)  # jeda jika ada postback
            else:
                log("Lewati filter material (kosong)")            

            # Tanggal
            df = date_from.strftime("%d-%m-%Y")
            content.locator(filters["date"]["from"]).first.click()
            content.locator(filters["date"]["from"]).first.fill("")
            content.locator(filters["date"]["from"]).first.type(df, delay=20)
            js_set_value_and_change(content, filters["date"]["from"], df)
            close_datepicker_overlays(content)

            dt = date_to.strftime("%d-%m-%Y")
            content.locator(filters["date"]["to"]).first.click()
            content.locator(filters["date"]["to"]).first.fill("")
            content.locator(filters["date"]["to"]).first.type(dt, delay=20)
            js_set_value_and_change(content, filters["date"]["to"], dt)
            close_datepicker_overlays(content)

            try:
                content.select_option(mat_sel, label=material)
            except Exception:
                js_set_value_and_change(content, mat_sel, material)
            content.wait_for_timeout(300)  # postback

            # klik area label "Tanggal:" atau area kosong agar fokus keluar
            try:
                content.get_by_text("Tanggal", exact=False).first.click()
            except Exception:
                content.mouse.click(10, 10)  # klik di pojok kiri atas frame

            # Klik FIND untuk refresh data sebelum export
            log("Klik FIND lebih dulu...")
            wait_and_click(content, report["buttons"]["find"])

            # Jika butuh menunggu refresh/postback
            try:
                content.wait_for_load_state("networkidle", timeout=5000)
            except Exception:
                content.wait_for_timeout(700)

            # Lalu EXPORT
            if export == "excel":
                log("Klik EXPORT TO EXCEL...")
                with page.expect_download(timeout=60000) as dl_info:
                    wait_and_click(content, report["buttons"]["export_excel"])
                download = dl_info.value
                filename = build_export_filename(download.suggested_filename, date_from, date_to)
                save_path = target_dir / filename
                download.save_as(save_path.as_posix())
                log(f"File tersimpan: {save_path}")
                converted = convert_xls_to_xlsx(save_path)
                if converted != save_path:
                    log(f"File dikonversi ke XLSX: {converted}")
            elif export == "print":
                log("Klik PRINT LAPORAN...")
                with page.expect_download(timeout=60000) as dl_info:
                    wait_and_click(content, report["buttons"]["print"])
                download = dl_info.value
                filename = build_export_filename(download.suggested_filename, date_from, date_to)
                save_path = target_dir / filename
                download.save_as(save_path.as_posix())
                log(f"File tersimpan: {save_path}")
                converted = convert_xls_to_xlsx(save_path)
                if converted != save_path:
                    log(f"File dikonversi ke XLSX: {converted}")
            else:
                log("Only 'find' requested; selesai.")

        finally:
            if trace:
                trace_path = (target_dir / "trace.zip").as_posix()
                context.tracing.stop(path=trace_path)
            context.close()
            browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Shipment Portal Automation")
    ap.add_argument("--report-key", required=True)
    #ap.add_argument("--material", required=True)
    ap.add_argument("--material", help="Kosongkan untuk skip filter material")
    ap.add_argument("--yesterday", action="store_true", help="Gunakan tanggal kemarin saja (kemarin - kemarin)")
    ap.add_argument("--date-from")
    ap.add_argument("--date-to")
    ap.add_argument("--export", choices=["excel","print","find"], default="excel")
    ap.add_argument("--headful", action="store_true", help="Tampilkan browser GUI untuk debug")
    ap.add_argument("--slowmo", type=int, default=0, help="Delay per-aksi (ms) saat debug")
    ap.add_argument("--trace", action="store_true", help="Simpan Playwright trace (untuk debugging)")
    ap.add_argument("--video", action="store_true", help="Rekam video sesi (untuk debugging)")
    args = ap.parse_args()
    from datetime import datetime, timedelta, date

    if args.yesterday:
        yesterday = date.today() - timedelta(days=1)
        dfrom = yesterday
        dto   = yesterday  # Kemarin saja (kemarin - kemarin) untuk data 24 jam
    else:
        dfrom = datetime.strptime(args.date_from, "%Y-%m-%d").date()
        dto   = datetime.strptime(args.date_to, "%Y-%m-%d").date()

    #dfrom = datetime.strptime(args.date_from, "%Y-%m-%d").date()
    #dto   = datetime.strptime(args.date_to, "%Y-%m-%d").date()
    run(args.report_key, args.material, dfrom, dto, args.export, args.headful, args.slowmo, args.trace, args.video)
