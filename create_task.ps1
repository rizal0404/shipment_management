# ----- create_task.ps1 -----
param(
  [string]$TaskName = "Shipment Automation (Daily 08 WiFi)",
  [string]$Time = "08:00"  # format HH:mm
)

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$ps1  = Join-Path $here "run_scheduled.ps1"
if (!(Test-Path $ps1)) {
  Write-Host "[ERROR] Tidak menemukan run_scheduled.ps1 di $ps1"
  exit 1
}

# Perintah yang dieksekusi oleh Task Scheduler (headless)
$action = "powershell.exe"
$args   = "-NoProfile -ExecutionPolicy Bypass -File `"$ps1`""

# Buat / update task harian
$exists = schtasks /Query /TN "$TaskName" 2>$null
if ($LASTEXITCODE -eq 0) {
  schtasks /Change /TN "$TaskName" /TR "$action $args" /ST $Time /SD $(Get-Date -Format yyyy-MM-dd) /RI 0 /ENABLE | Out-Null
  Write-Host "Task di-update: $TaskName"
} else {
  schtasks /Create /SC DAILY /TN "$TaskName" /TR "$action $args" /ST $Time /F | Out-Null
  Write-Host "Task dibuat: $TaskName @ $Time"
}

Write-Host "Tips: buka Task Scheduler untuk set 'Run whether user is logged on or not' jika perlu."
