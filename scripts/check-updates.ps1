<#
  Weekly check for new versions of the official sources (Phase 6, Q28 = C).

  Runs pipeline/check_updates.py --exit-code with the project's .venv Python, keeps the report in
  logs/check-updates/, and sends a phone notification (scripts/notify.ps1, ntfy) when a source changed
  or the check itself failed. Nothing is downloaded or re-processed: the notification says which
  sources to refresh by hand (download_* -> transform_* -> validate.py), see docs/update-checks.md.

  Usage:
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check-updates.ps1 [-Record] [-NoNotify] [-NotifyUnchanged] [sources...]

  -Record           also write the new fingerprints to data/update_state.json (default: read only, so a
                    detected change keeps being reported until someone processes it and records it).
  -NoNotify         print and log only (for testing).
  -NotifyUnchanged  also notify when nothing changed (to confirm the weekly task runs).
  sources           optional source_ids (e.g. us/acs5_2024); default: every source in config/update_checks.yaml.

  Exit codes: 0 nothing changed, 3 at least one source changed, other = the check failed.
  Notification texts are in Spanish (CLAUDE.md: notifications stay in Spanish).
#>
param(
  [switch]$Record,
  [switch]$NoNotify,
  [switch]$NotifyUnchanged,
  [Parameter(ValueFromRemainingArguments = $true)][string[]]$Sources = @()
)
$ErrorActionPreference = "Continue"

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
$notify = Join-Path $PSScriptRoot "notify.ps1"
$logDir = Join-Path $root "logs\check-updates"
New-Item -ItemType Directory -Force $logDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$log = Join-Path $logDir "check-$stamp.log"
$report = Join-Path $logDir "check-$stamp.json"

function Send-Notice($title, $message, $priority = "default") {
  if ($NoNotify) { Write-Host "[notify skipped] $title - $message"; return }
  & powershell -NoProfile -ExecutionPolicy Bypass -File $notify -Title $title -Message $message -Priority $priority -NoSpeech | Out-Null
}

if (-not (Test-Path $python)) {
  $msg = "No se encuentra .venv\Scripts\python.exe en $root"
  Set-Content -Path $log -Value $msg -Encoding UTF8
  Send-Notice "Comprobacion de fuentes: error" $msg "high"
  exit 1
}

$pyArgs = @("pipeline\check_updates.py", "--exit-code", "--report", $report)
if ($Record) { $pyArgs += "--record" }
if ($Sources.Count -gt 0) { $pyArgs += $Sources }

# Python prints UTF-8 (source names, URLs); capture stdout+stderr into the log.
$env:PYTHONIOENCODING = "utf-8"
$output = & $python @pyArgs 2>&1 | ForEach-Object { "$_" }
$code = $LASTEXITCODE
$output | Set-Content -Path $log -Encoding UTF8
$output | Write-Host

# Summary from the machine-readable report (statuses: changed, new, error, manual, unchanged).
$changed = @(); $errors = @(); $total = 0
if (Test-Path $report) {
  try {
    $res = (Get-Content -Raw -Encoding UTF8 $report | ConvertFrom-Json).results
    $total = @($res).Count
    $changed = @($res | Where-Object { $_.status -eq "changed" } | ForEach-Object { $_.source_id } | Sort-Object -Unique)
    $errors = @($res | Where-Object { $_.status -eq "error" } | ForEach-Object { "$($_.source_id) ($($_.probe))" })
  } catch { Write-Warning "could not read $report : $($_.Exception.Message)" }
}

if ($code -eq 3) {
  $msg = "Fuentes con version nueva: " + ($changed -join ", ") + ". Revisar y volver a descargar/transformar/validar; informe en logs\check-updates\check-$stamp.log"
  if ($errors.Count -gt 0) { $msg += ". Sondas con error: $($errors.Count)" }
  Send-Notice "Fuentes actualizadas" $msg "high"
} elseif ($code -ne 0) {
  Send-Notice "Comprobacion de fuentes: error" "check_updates.py termino con codigo $code; ver logs\check-updates\check-$stamp.log" "high"
} elseif ($errors.Count -gt 0) {
  Send-Notice "Comprobacion de fuentes" "Sin versiones nuevas, pero $($errors.Count) de $total sondas fallaron: $($errors -join ', ')" "low"
} elseif ($NotifyUnchanged) {
  Send-Notice "Comprobacion de fuentes" "Sin versiones nuevas ($total sondas)." "min"
}
exit $code
