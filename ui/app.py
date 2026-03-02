"""
PySide6 GUI wrapper for Shipment Automation.
Provides a Run tab to trigger main.py with filters and stream logs.
Provides a Scheduler tab to manage Windows Task Scheduler tasks.
"""
from __future__ import annotations

import sys
import os
import subprocess
import contextlib
from pathlib import Path
from datetime import date, timedelta

import yaml
from PySide6.QtCore import Qt, QThread, Signal, QDate, QTime
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QDateEdit,
    QTimeEdit,
    QCheckBox,
    QSpinBox,
    QPushButton,
    QTextEdit,
    QMessageBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QGroupBox,
    QFormLayout,
    QLineEdit,
    QFileDialog,
)


class SignalWriter:
    """Forward writes to the GUI log via signal."""
    def __init__(self, emit_cb):
        self.emit = emit_cb

    def write(self, s):
        if not s:
            return
        for line in s.splitlines():
            if line.strip() == "":
                continue
            self.emit(line.rstrip())

    def flush(self):
        pass


BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
# Saat dibundle PyInstaller, tambahkan folder ekstraksi (_MEIPASS) untuk menemukan modul terpaket
if getattr(sys, "frozen", False):
    bundle_dir = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    if str(bundle_dir) not in sys.path:
        sys.path.insert(0, str(bundle_dir))
else:
    bundle_dir = BASE_DIR

import main as automation_main


# ============ SCHEDULER FUNCTIONS ============

TASK_PREFIX = "ShipmentAutomation_"


def get_app_executable() -> str:
    """Get path to the current executable."""
    if getattr(sys, "frozen", False):
        return sys.executable
    else:
        # Development mode - return python path + script
        return f'"{sys.executable}" "{Path(__file__).resolve()}"'


def get_scheduled_tasks() -> list[dict]:
    """Query existing ShipmentAutomation tasks from Windows Task Scheduler."""
    tasks = []
    try:
        result = subprocess.run(
            ["schtasks", "/query", "/fo", "CSV", "/v"],
            capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            if len(lines) > 1:
                headers = lines[0].replace('"', '').split(',')
                name_idx = headers.index("TaskName") if "TaskName" in headers else 0
                next_run_idx = headers.index("Next Run Time") if "Next Run Time" in headers else 1
                status_idx = headers.index("Status") if "Status" in headers else 2
                
                for line in lines[1:]:
                    if TASK_PREFIX in line:
                        parts = line.replace('"', '').split(',')
                        if len(parts) > max(name_idx, next_run_idx, status_idx):
                            task_name = parts[name_idx].split('\\')[-1]  # Get just the task name
                            if task_name.startswith(TASK_PREFIX):
                                tasks.append({
                                    "name": task_name,
                                    "next_run": parts[next_run_idx] if next_run_idx < len(parts) else "N/A",
                                    "status": parts[status_idx] if status_idx < len(parts) else "Unknown"
                                })
    except Exception as e:
        print(f"[ERROR] Failed to query tasks: {e}")
    return tasks


def create_scheduled_task(task_name: str, time_str: str, report_key: str, material: str | None, download_dir: str, frequency: str = "daily") -> tuple[bool, str]:
    """Create a new Windows Task Scheduler task."""
    exe_path = sys.executable if getattr(sys, "frozen", False) else ""
    if not exe_path:
        return False, "Tidak dapat membuat jadwal dalam mode development. Build EXE terlebih dahulu."
    
    # Build command line arguments for the task
    args = f'--silent --report-key {report_key} --yesterday --export excel'
    if material:
        args += f' --material "{material}"'
    args += f' --download-dir "{download_dir}"'
    
    full_command = f'"{exe_path}" {args}'
    
    # Map frequency to schtasks parameter
    freq_map = {"Harian": "daily", "Mingguan": "weekly", "Bulanan": "monthly"}
    sched_freq = freq_map.get(frequency, "daily")
    
    try:
        result = subprocess.run(
            [
                "schtasks", "/create",
                "/tn", task_name,
                "/tr", full_command,
                "/sc", sched_freq,
                "/st", time_str,
                "/f"  # Force overwrite if exists
            ],
            capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode == 0:
            return True, f"Jadwal '{task_name}' berhasil dibuat."
        else:
            return False, f"Gagal membuat jadwal: {result.stderr}"
    except Exception as e:
        return False, f"Error: {e}"



def delete_scheduled_task(task_name: str) -> tuple[bool, str]:
    """Delete a Windows Task Scheduler task."""
    try:
        result = subprocess.run(
            ["schtasks", "/delete", "/tn", task_name, "/f"],
            capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
        if result.returncode == 0:
            return True, f"Jadwal '{task_name}' berhasil dihapus."
        else:
            return False, f"Gagal menghapus jadwal: {result.stderr}"
    except Exception as e:
        return False, f"Error: {e}"


# ============ CONFIG LOADER ============

def load_config():
    cfg_path = bundle_dir / "config.yaml"
    if not cfg_path.exists():
        cfg_path = BASE_DIR / "config.yaml"
    if not cfg_path.exists():
        raise FileNotFoundError(f"Tidak menemukan config.yaml di {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ============ MATERIALS LIST ============

MATERIALS = [
    "(tanpa filter material)",
    "BATUBARA HIGH CALORI",
    "BATUBARA MEDIUM CALORI 4200 (GAR)",
    "BATUBARA MEDIUM CALORI GENERAL",
    "BATUBARA MEDIUM CALORI SPESIAL",
    "BATUBARA LOW CALORI 4500-4900",
    "BATUBARA MEDIUM CALORY 5700 (ADB)",
    "BATUBARA LOW CALORY 5300 (ADB)",
    "BCO",
    "GYPSUM GRANULAR",
    "GYPSUM PURIFIED",
    "KLINKER",
    "TANAH LIAT BELI",
    "TANAH LIAT TAMBANG",
    "KULIT JAMBU MENTE",
    "LIMBAH MENTEGA",
    "COPPER SLAG",
    "SEKAM PADI",
    "SILIKA",
    "SOLAR INDUSTRI",
    "TRASS",
    "SERBUK GERGAJI",
    "SERPENTINE",
    "KULIT KEMIRI",
    "BATU KAPUR",
    "FLY ASH",
    "BOTTOM ASH",
    "SEMEN",
    "GYPSUM NATURAL",
    "CO2",
    "BATUBARA MEDIUM GENERAL 4000 GAR",
    "BATU TRASS",
    "BATUBARA 4100 GAR",
    "LIMBAH B3",
    "LAIN-LAIN",
    "TRASS HIGH GRADE",
]


# ============ RUNNER THREAD ============

class RunnerThread(QThread):
    line = Signal(str)
    finished = Signal(int)

    def __init__(self, payload: dict, workdir: Path):
        super().__init__()
        self.payload = payload
        self.workdir = workdir
        self._stopping = False

    def stop(self):
        """Minta thread berhenti dan terminate jika perlu."""
        self._stopping = True
        self.requestInterruption()
        if not self.wait(3000):  # tunggu 3 detik agar thread selesai secara natural
            self.terminate()    # paksa terminate jika tidak mau berhenti
            self.wait()

    def run(self):
        try:
            os.chdir(self.workdir)
            writer = SignalWriter(self.line.emit)
            with contextlib.redirect_stdout(writer), contextlib.redirect_stderr(writer):
                automation_main.run(**self.payload)
            self.finished.emit(0)
        except SystemExit as se:
            code = int(getattr(se, "code", 1) or 0)
            if self._stopping:
                self.line.emit("[INFO] Proses dibatalkan oleh pengguna.")
            else:
                self.line.emit(f"[EXIT] sys.exit({code})")
            self.finished.emit(code)
        except Exception as e:
            if self._stopping:
                self.line.emit("[INFO] Proses dibatalkan oleh pengguna.")
            else:
                self.line.emit(f"[ERROR] {e}")
            self.finished.emit(1)


# ============ RUN TAB ============

class RunTab(QWidget):
    def __init__(self, cfg: dict, log_callback):
        super().__init__()
        self.cfg = cfg
        self.log_callback = log_callback
        self.runner: RunnerThread | None = None
        self._build_ui()
        self._load_reports()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Report selector
        layout.addWidget(QLabel("Report"))
        self.report_cb = QComboBox()
        layout.addWidget(self.report_cb)

        # Date range
        row = QHBoxLayout()
        row.addWidget(QLabel("Dari"))
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDate(QDate.currentDate().addDays(-1))
        row.addWidget(self.date_from)
        row.addWidget(QLabel("Sampai"))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(QDate.currentDate())
        row.addWidget(self.date_to)
        layout.addLayout(row)

        # Material dropdown
        self.material = QComboBox()
        self.material.setEditable(False)
        self.material.addItems(MATERIALS)
        self.material.setCurrentIndex(0)
        layout.addWidget(self.material)

        # Download folder
        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel("Download ke:"))
        self.download_dir = QLineEdit()
        default_download = str(Path.home() / "Documents" / "ShipmentAutomation")
        self.download_dir.setText(default_download)
        self.download_dir.setPlaceholderText("Folder tujuan download")
        folder_row.addWidget(self.download_dir)
        self.browse_btn = QPushButton("📁 Browse...")
        self.browse_btn.clicked.connect(self.browse_folder)
        folder_row.addWidget(self.browse_btn)
        layout.addLayout(folder_row)

        # Export options
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Export"))
        self.export_cb = QComboBox()
        self.export_cb.addItems(["excel", "print", "find"])
        row2.addWidget(self.export_cb)
        self.headful = QCheckBox("Headful (debug)")
        row2.addWidget(self.headful)
        row2.addWidget(QLabel("Slowmo (ms)"))
        self.slowmo = QSpinBox()
        self.slowmo.setRange(0, 2000)
        self.slowmo.setSingleStep(50)
        self.slowmo.setValue(250)
        row2.addWidget(self.slowmo)
        row2.addStretch()
        layout.addLayout(row2)

        # Buttons
        btn_row = QHBoxLayout()
        self.run_btn = QPushButton("▶  Run")
        self.run_btn.clicked.connect(self._on_run_btn_clicked)
        self.run_btn.setMinimumWidth(90)
        self.reload_btn = QPushButton("⟳ Reload config")
        self.reload_btn.clicked.connect(self.reload_config)
        self.clear_btn = QPushButton("🗑 Clear Log")
        self.clear_btn.clicked.connect(self.clear_log)
        btn_row.addWidget(self.run_btn)
        btn_row.addWidget(self.reload_btn)
        btn_row.addWidget(self.clear_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Status
        self.status_lbl = QLabel("Siap.")
        layout.addWidget(self.status_lbl)

        # Log view
        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setLineWrapMode(QTextEdit.NoWrap)
        layout.addWidget(self.log_view, stretch=1)

    def _load_reports(self):
        reports = list((self.cfg.get("reports") or {}).keys())
        self.report_cb.clear()
        if reports:
            self.report_cb.addItems(reports)
        else:
            self.report_cb.addItem("(no reports)")

    def reload_config(self):
        try:
            self.cfg = load_config()
            self._load_reports()
            self.append_log("[INFO] config.yaml dimuat ulang.")
        except Exception as e:
            QMessageBox.warning(self, "Gagal reload", str(e))

    def _on_run_btn_clicked(self):
        """Toggle antara Run dan Batal."""
        if self.runner and self.runner.isRunning():
            self.cancel_run()
        else:
            self.start_run()

    def cancel_run(self):
        """Batalkan proses yang sedang berjalan."""
        if self.runner and self.runner.isRunning():
            self.append_log("[INFO] Membatalkan proses...")
            self.status_lbl.setText("Membatalkan...")
            self.run_btn.setEnabled(False)
            self.runner.stop()
            # _run_finished akan dipanggil otomatis saat thread selesai

    def start_run(self):
        report = self.report_cb.currentText().strip()
        if not report or report == "(no reports)":
            QMessageBox.warning(self, "Report kosong", "Pilih report yang tersedia.")
            return

        df = self.date_from.date().toPython()
        dt = self.date_to.date().toPython()

        args = [
            "--report-key", report,
            "--date-from", df.strftime("%Y-%m-%d"),
            "--date-to", dt.strftime("%Y-%m-%d"),
            "--export", self.export_cb.currentText(),
        ]
        mat = self.material.currentText()
        if mat and not mat.startswith("(tanpa"):
            args.extend(["--material", mat])
        if self.headful.isChecked():
            args.append("--headful")
            args.extend(["--slowmo", str(self.slowmo.value())])

        self.append_log(f"[INFO] Menjalankan: main.py {' '.join(args)}")
        self.status_lbl.setText("Berjalan...")
        # Ubah tombol menjadi Batal
        self.run_btn.setText("■  Batal")
        self.run_btn.setEnabled(True)

        download_folder = self.download_dir.text().strip()
        if not download_folder:
            QMessageBox.warning(self, "Folder kosong", "Pilih folder download terlebih dahulu.")
            self.run_btn.setText("▶  Run")
            return

        self.append_log(f"[INFO] Download folder: {download_folder}")

        payload = dict(
            report_key=report,
            material=mat if (mat and not mat.startswith("(tanpa")) else None,
            date_from=df,
            date_to=dt,
            export=self.export_cb.currentText(),
            headful=self.headful.isChecked(),
            slowmo=self.slowmo.value(),
            trace=False,
            video=False,
            downloads_dir=download_folder,
        )

        self.runner = RunnerThread(payload, BASE_DIR)
        self.runner.line.connect(self.append_log)
        self.runner.finished.connect(self._run_finished)
        self.runner.start()

    def _run_finished(self, code: int):
        # Kembalikan tombol ke Run
        self.run_btn.setText("▶  Run")
        self.run_btn.setEnabled(True)
        if self.runner and self.runner._stopping:
            self.status_lbl.setText("Dibatalkan.")
        else:
            self.status_lbl.setText(f"Selesai (exit {code}).")
            self.append_log(f"[EXIT] code={code}")

    def clear_log(self):
        """Bersihkan isi log."""
        self.log_view.clear()

    def append_log(self, line: str):
        self.log_view.append(line)
        cursor = self.log_view.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_view.setTextCursor(cursor)
        if self.log_callback:
            self.log_callback(line)

    def browse_folder(self):
        """Open folder selection dialog."""
        folder = QFileDialog.getExistingDirectory(
            self, "Pilih Folder Download",
            self.download_dir.text() or str(Path.home())
        )
        if folder:
            self.download_dir.setText(folder)

# ============ SCHEDULER TAB ============

class SchedulerTab(QWidget):
    def __init__(self, cfg: dict):
        super().__init__()
        self.cfg = cfg
        self._build_ui()
        self.refresh_tasks()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Active tasks group
        tasks_group = QGroupBox("Jadwal Aktif")
        tasks_layout = QVBoxLayout(tasks_group)

        self.tasks_table = QTableWidget()
        self.tasks_table.setColumnCount(4)
        self.tasks_table.setHorizontalHeaderLabels(["Nama Task", "Waktu Berikutnya", "Status", "Aksi"])
        self.tasks_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tasks_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tasks_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tasks_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tasks_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.tasks_table.setEditTriggers(QTableWidget.NoEditTriggers)
        tasks_layout.addWidget(self.tasks_table)

        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.clicked.connect(self.refresh_tasks)
        tasks_layout.addWidget(refresh_btn)

        layout.addWidget(tasks_group)

        # Create new schedule group
        create_group = QGroupBox("Buat Jadwal Baru")
        create_layout = QFormLayout(create_group)

        self.sched_report = QComboBox()
        reports = list((self.cfg.get("reports") or {}).keys())
        self.sched_report.addItems(reports if reports else ["(no reports)"])
        create_layout.addRow("Report:", self.sched_report)

        self.sched_material = QComboBox()
        self.sched_material.addItems(MATERIALS)
        self.sched_material.setCurrentIndex(0)
        create_layout.addRow("Material:", self.sched_material)

        self.sched_time = QTimeEdit()
        self.sched_time.setTime(QTime(8, 0))
        self.sched_time.setDisplayFormat("HH:mm")
        create_layout.addRow("Waktu:", self.sched_time)

        self.sched_freq = QComboBox()
        self.sched_freq.addItems(["Harian", "Mingguan", "Bulanan"])
        create_layout.addRow("Frekuensi:", self.sched_freq)

        # Download folder
        folder_row = QHBoxLayout()
        self.sched_download_dir = QLineEdit()
        default_download = str(Path.home() / "Documents" / "ShipmentAutomation")
        self.sched_download_dir.setText(default_download)
        folder_row.addWidget(self.sched_download_dir)
        sched_browse_btn = QPushButton("📁")
        sched_browse_btn.clicked.connect(self.browse_folder)
        folder_row.addWidget(sched_browse_btn)
        create_layout.addRow("Download ke:", folder_row)

        self.create_btn = QPushButton("📅 Buat Jadwal")
        self.create_btn.clicked.connect(self.create_task)
        create_layout.addRow(self.create_btn)

        layout.addWidget(create_group)

        # Status label
        self.status_lbl = QLabel("Siap.")
        layout.addWidget(self.status_lbl)

        layout.addStretch()

    def refresh_tasks(self):
        """Refresh the tasks table with current scheduled tasks."""
        self.tasks_table.setRowCount(0)
        tasks = get_scheduled_tasks()

        for task in tasks:
            row = self.tasks_table.rowCount()
            self.tasks_table.insertRow(row)
            self.tasks_table.setItem(row, 0, QTableWidgetItem(task["name"]))
            self.tasks_table.setItem(row, 1, QTableWidgetItem(task["next_run"]))
            self.tasks_table.setItem(row, 2, QTableWidgetItem(task["status"]))

            delete_btn = QPushButton("🗑️ Hapus")
            delete_btn.clicked.connect(lambda checked, name=task["name"]: self.delete_task(name))
            self.tasks_table.setCellWidget(row, 3, delete_btn)

        if not tasks:
            self.status_lbl.setText("Tidak ada jadwal aktif.")
        else:
            self.status_lbl.setText(f"{len(tasks)} jadwal ditemukan.")

    def create_task(self):
        """Create a new scheduled task."""
        report = self.sched_report.currentText()
        if not report or report == "(no reports)":
            QMessageBox.warning(self, "Error", "Pilih report terlebih dahulu.")
            return

        download_dir = self.sched_download_dir.text().strip()
        if not download_dir:
            QMessageBox.warning(self, "Error", "Pilih folder download terlebih dahulu.")
            return

        time_str = self.sched_time.time().toString("HH:mm")
        frequency = self.sched_freq.currentText()
        
        mat = self.sched_material.currentText()
        material = mat if (mat and not mat.startswith("(tanpa")) else None

        # Generate task name
        task_name = f"{TASK_PREFIX}{time_str.replace(':', '')}"

        reply = QMessageBox.question(
            self, "Konfirmasi",
            f"Buat jadwal '{task_name}' untuk jam {time_str} ({frequency})?\nDownload ke: {download_dir}",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            success, message = create_scheduled_task(task_name, time_str, report, material, download_dir, frequency)
            if success:
                QMessageBox.information(self, "Berhasil", message)
                self.refresh_tasks()
            else:
                QMessageBox.warning(self, "Gagal", message)
            self.status_lbl.setText(message)

    def delete_task(self, task_name: str):
        """Delete a scheduled task."""
        reply = QMessageBox.question(
            self, "Konfirmasi",
            f"Hapus jadwal '{task_name}'?",
            QMessageBox.Yes | QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            success, message = delete_scheduled_task(task_name)
            if success:
                QMessageBox.information(self, "Berhasil", message)
                self.refresh_tasks()
            else:
                QMessageBox.warning(self, "Gagal", message)
            self.status_lbl.setText(message)

    def browse_folder(self):
        """Open folder selection dialog."""
        folder = QFileDialog.getExistingDirectory(
            self, "Pilih Folder Download",
            self.sched_download_dir.text() or str(Path.home())
        )
        if folder:
            self.sched_download_dir.setText(folder)


# ============ MAIN WINDOW ============

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Shipment Automation")
        self.setMinimumWidth(800)
        self.setMinimumHeight(600)

        self.cfg = load_config()
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # Tab widget
        self.tabs = QTabWidget()

        # Run tab
        self.run_tab = RunTab(self.cfg, None)
        self.tabs.addTab(self.run_tab, "▶️ Run")

        # Scheduler tab
        self.scheduler_tab = SchedulerTab(self.cfg)
        self.tabs.addTab(self.scheduler_tab, "📅 Scheduler")

        # Security tab
        try:
            from ui.setup_dialog import SecurityTab
            self.security_tab = SecurityTab()
            self.tabs.addTab(self.security_tab, "🔐 Keamanan")
        except ImportError as e:
            print(f"[WARNING] Security tab not available: {e}")

        layout.addWidget(self.tabs)

# ============ TOAST NOTIFICATION (Windows Native) ============

def show_toast(title: str, body: str, is_error: bool = False):
    """Show Windows toast notification using PowerShell."""
    try:
        # Try BurntToast first (if installed)
        ps_script = f'''
        $hasBT = Get-Module -ListAvailable -Name BurntToast
        if ($hasBT) {{
            try {{
                Import-Module BurntToast -ErrorAction Stop | Out-Null
                New-BurntToastNotification -Text "{title}", "{body}" | Out-Null
                exit 0
            }} catch {{ }}
        }}
        # Fallback to WScript popup
        $ws = New-Object -ComObject WScript.Shell
        $icon = if ({str(is_error).lower()}) {{ 16 }} else {{ 64 }}
        $ws.Popup("{body}", 10, "{title}", $icon) | Out-Null
        '''
        subprocess.run(
            ["powershell", "-WindowStyle", "Hidden", "-Command", ps_script],
            capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW
        )
    except Exception as e:
        print(f"[WARNING] Toast notification failed: {e}")


# ============ SILENT/HEADLESS RUNNER ============

def run_silent(args):
    """Run automation in silent/headless mode with toast notification."""
    from datetime import date, timedelta
    
    # Determine date range
    if args.yesterday:
        date_from = date.today() - timedelta(days=1)
        date_to = date.today()
    else:
        from datetime import datetime
        date_from = datetime.strptime(args.date_from, "%Y-%m-%d").date()
        date_to = datetime.strptime(args.date_to, "%Y-%m-%d").date()
    
    # Determine download directory
    download_dir = args.download_dir if args.download_dir else str(Path.home() / "Documents" / "ShipmentAutomation")
    
    # Setup logging in the download directory
    log_dir = Path(download_dir) / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    from datetime import datetime as dt
    log_file = log_dir / f"scheduled_{dt.now().strftime('%Y%m%d_%H%M%S')}.log"
    
    print(f"[INFO] Silent mode: report={args.report_key}, material={args.material}")
    print(f"[INFO] Date range: {date_from} to {date_to}")
    print(f"[INFO] Download folder: {download_dir}")
    print(f"[INFO] Log file: {log_file}")
    
    exit_code = 0
    log_lines = []
    
    try:
        # Capture output
        import io
        output_buffer = io.StringIO()
        
        with contextlib.redirect_stdout(output_buffer), contextlib.redirect_stderr(output_buffer):
            automation_main.run(
                report_key=args.report_key,
                material=args.material if args.material else None,
                date_from=date_from,
                date_to=date_to,
                export=args.export,
                headful=False,
                slowmo=0,
                trace=False,
                video=False,
                downloads_dir=download_dir,
            )
        
        log_lines = output_buffer.getvalue().splitlines()
        
    except SystemExit as se:
        exit_code = int(getattr(se, "code", 1) or 0)
        log_lines.append(f"[EXIT] sys.exit({exit_code})")
    except Exception as e:
        exit_code = 1
        log_lines.append(f"[ERROR] {e}")
    
    # Write log file
    with open(log_file, "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines))
    
    # Show toast notification
    if exit_code == 0:
        show_toast(
            "Shipment Automation: SUKSES",
            f"Sukses tanpa error.\\nLog: {log_file.name}\\nUnduhan: {download_dir}"
        )
    else:
        show_toast(
            "Shipment Automation: GAGAL",
            f"Gagal (exit code {exit_code}).\\nCek log: {log_file.name}",
            is_error=True
        )
    
    return exit_code


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Shipment Automation")
    parser.add_argument("--silent", action="store_true", help="Run in silent/headless mode (no GUI)")
    parser.add_argument("--report-key", default="po_complete", help="Report key from config.yaml")
    parser.add_argument("--material", default="", help="Material filter (optional)")
    parser.add_argument("--yesterday", action="store_true", help="Use yesterday to today date range")
    parser.add_argument("--date-from", help="Start date (YYYY-MM-DD)")
    parser.add_argument("--date-to", help="End date (YYYY-MM-DD)")
    parser.add_argument("--export", choices=["excel", "print", "find"], default="excel", help="Export type")
    parser.add_argument("--download-dir", default="", help="Download folder path")
    
    args = parser.parse_args()
    
    if args.silent:
        # Silent/headless mode - check license first
        try:
            from utils.security import LicenseManager, get_license_path
            lm = LicenseManager(get_license_path())
            valid, msg = lm.validate()
            if not valid:
                print(f"[ERROR] Lisensi tidak valid: {msg}")
                print("        Jalankan aplikasi dalam mode GUI untuk aktivasi.")
                sys.exit(1)
        except ImportError:
            pass  # Security module not available, skip license check
        
        exit_code = run_silent(args)
        sys.exit(exit_code)
    else:
        # GUI mode
        app = QApplication(sys.argv)
        
        # Check if setup is needed
        try:
            from ui.setup_dialog import check_security_setup, SetupDialog
            is_ready, msg = check_security_setup()
            if not is_ready:
                # Show setup dialog first
                dialog = SetupDialog(require_setup=True)
                result = dialog.exec()
                if not dialog.setup_complete:
                    # User cancelled setup
                    reply = QMessageBox.question(
                        None, "Setup Belum Selesai",
                        "Setup keamanan belum selesai.\n\nLanjutkan tanpa enkripsi?",
                        QMessageBox.Yes | QMessageBox.No
                    )
                    if reply == QMessageBox.No:
                        sys.exit(0)
        except ImportError as e:
            print(f"[WARNING] Security check skipped: {e}")
        
        w = MainWindow()
        w.show()
        sys.exit(app.exec())


if __name__ == "__main__":
    main()
