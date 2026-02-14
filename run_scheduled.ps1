# ----- run_scheduled.ps1 (Windows PowerShell 5.1 kompatibel) -----
param(
  [string]$Ssid = "SIG",   # ganti jadi SSID kantor
  [switch]$SkipSsidCheck,               # pakai -SkipSsidCheck untuk melewati cek SSID
  [string]$ReportKey = "po_complete",   # kunci report di config.yaml
  [string]$Material = ""                # kosong = skip filter material
)

$ErrorActionPreference = "Stop"

# Pastikan running dari folder skrip
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

# Cek SSID (kecuali diminta skip)
if (-not $SkipSsidCheck) {
  $ssidNow = (& netsh wlan show interfaces) -match '^\s*SSID\s*:\s*(.+)$' | ForEach-Object {
    ($_ -replace '^\s*SSID\s*:\s*','').Trim()
  } | Select-Object -First 1
  if (-not $ssidNow -or $ssidNow -ne $Ssid) {
    Write-Host "[INFO] Bukan jaringan kantor (SSID sekarang: '$ssidNow'). Keluar tanpa run."
    exit 0
  }
}

# Python venv
$python = ".\.venv\Scripts\python.exe"
if (!(Test-Path $python)) {
  Write-Host "[ERROR] Python venv tidak ditemukan di $python"
  exit 1
}

# Range tanggal kemarin saja (Today()-1): kemarin → kemarin (format YYYY-MM-DD)
# Contoh: jika hari ini 25/12/2025, maka Dari 24/12/2025 - Sampai 24/12/2025
$yesterday = (Get-Date).AddDays(-1).ToString('yyyy-MM-dd')
$from = $yesterday
$to   = $yesterday

# Argumen headless (TANPA --headful)
$args = @(
  "main.py",
  "--report-key", $ReportKey,
  "--date-from",  $from,
  "--date-to",    $to,
  "--export",     "excel"
)
if ($Material) { $args += @("--material",$Material) }

# Log folder
$logDir = Join-Path $here "logs"
if (!(Test-Path $logDir)) { New-Item -ItemType Directory -Force $logDir | Out-Null }
$runId  = Get-Date -Format "yyyyMMdd_HHmmss"
$log    = Join-Path $logDir "scheduled_$runId.log"
$downloads = Join-Path $here "downloads"

# --- Notifikasi helper (BurntToast jika ada; fallback WScript popup) ---
function Notify-Toast {
  param([string]$Title, [string]$Body, [switch]$ErrorToast)
  $hasBT = Get-Module -ListAvailable -Name BurntToast
  if ($hasBT) {
    try {
      Import-Module BurntToast -ErrorAction Stop | Out-Null
      New-BurntToastNotification -Text $Title, $Body | Out-Null
      return
    } catch { }
  }
  try {
    $ws = New-Object -ComObject WScript.Shell
    $icon = 64; if ($ErrorToast) { $icon = 16 }
    $ws.Popup($Body, 10, $Title, $icon) | Out-Null
  } catch { }
}

# Jalankan & simpan log
& $python $args 2>&1 | Tee-Object -FilePath $log -Append
$code = $LASTEXITCODE

if ($code -eq 0) {
  $msg = "Sukses tanpa error.`nLog: $log`nUnduhan: $downloads"
  Notify-Toast -Title "Shipment Automation (Scheduled): SUKSES" -Body $msg
  exit 0
} else {
  $msg = "Gagal (exit code $code).`nCek log: $log"
  Notify-Toast -Title "Shipment Automation (Scheduled): GAGAL" -Body $msg -ErrorToast
  exit $code
}
