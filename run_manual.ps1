# ----- run_manual.ps1 (compatible with Windows PowerShell 5.1) -----
param(
  [string]$DateFrom = (Get-Date).AddDays(-1).ToString('yyyy-MM-dd'),
  [string]$DateTo   = (Get-Date).ToString('yyyy-MM-dd'),
  [string]$Material = ""   # kosong = skip material
)

$ErrorActionPreference = "Stop"

# Pastikan berjalan dari folder skrip
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

# Python venv
$python = ".\.venv\Scripts\python.exe"
if (!(Test-Path $python)) {
  Write-Host "[ERROR] Python venv tidak ditemukan di $python"
  exit 1
}

# Argumen untuk headless run (jangan pakai --headful)
$args = @(
  "main.py",
  "--report-key","po_complete",
  "--date-from",$DateFrom,
  "--date-to",$DateTo,
  "--export","excel"
)
if ($Material) { $args += @("--material",$Material) }

# Siapkan log
$logDir = Join-Path $here "logs"
if (!(Test-Path $logDir)) { New-Item -ItemType Directory -Force $logDir | Out-Null }
$runId  = Get-Date -Format "yyyyMMdd_HHmmss"
$log    = Join-Path $logDir "run_$runId.log"
$downloads = Join-Path $here "downloads"

# Jalankan & tangkap log/output
& $python $args 2>&1 | Tee-Object -FilePath $log -Append
$code = $LASTEXITCODE

function Notify-Toast {
  param(
    [string]$Title,
    [string]$Body,
    [switch]$ErrorToast
  )
  $hasBT = Get-Module -ListAvailable -Name BurntToast
  if ($hasBT) {
    try {
      Import-Module BurntToast -ErrorAction Stop | Out-Null

      # Pastikan shortcut AppID dibuat TANPA prompt
      $lnk = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\BurntToast.lnk'
      if (-not (Test-Path $lnk)) {
        # v1.x butuh -AppId; buat shortcut 'BurntToast' secara silent
        New-BTShortcut -AppId 'BurntToast' -Force -ErrorAction SilentlyContinue | Out-Null
      }

      # Kirim toast
      New-BurntToastNotification -Text $Title, $Body | Out-Null
      return
    } catch {
      # jatuh ke fallback di bawah
    }
  }

  # Fallback: WScript popup (tanpa modul)
  try {
    $ws = New-Object -ComObject WScript.Shell
    $icon = if ($ErrorToast) { 16 } else { 64 }  # 16=Stop, 64=Info
    $ws.Popup($Body, 10, $Title, $icon) | Out-Null
  } catch {
    Write-Host "[WARN] Notifikasi gagal ditampilkan: $($_.Exception.Message)"
  }
}

# Ambil 10 baris terakhir log (jika ada) supaya ringkas di toast
$tail = ""
try {
  if (Test-Path $log) {
    $tail = (Get-Content -Tail 10 -Path $log) -join "`n"
  }
} catch {}

if ($code -eq 0) {
  $msg = "Selesai tanpa error.`nLog: $log`nFolder unduhan: $downloads"
  Notify-Toast -Title "Shipment Automation: SUKSES" -Body $msg
  exit 0
} else {
  $msg = "Terjadi error (exit code $code).`nCek log: $log"
  Notify-Toast -Title "Shipment Automation: GAGAL" -Body $msg -ErrorToast
  exit $code
}
