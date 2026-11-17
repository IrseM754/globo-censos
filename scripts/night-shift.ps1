<#
  Turno nocturno: sesiones sucesivas de `claude -p` hasta la hora de fin (config.shiftEnd) o -DurationMinutes.
  Uso:  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\night-shift.ps1 [-DurationMinutes 15] [-Model sonnet]
#>
param(
  [int]$DurationMinutes = 0,
  [string]$Model = ""
)
$ErrorActionPreference = "Continue"

# Releer el PATH desde el registro: si se instaló algo (p. ej. Node.js) despues de
# iniciar sesion, este proceso y sus hijos (cmd.exe, claude -p, npm) heredarian el
# PATH obsoleto de la sesion en curso hasta un reinicio/relogin. Forzamos el actual.
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
            [Environment]::GetEnvironmentVariable("Path", "User")

$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$cfg = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot "config.json") | ConvertFrom-Json
if (-not $Model) { $Model = $cfg.model }
$notify = Join-Path $PSScriptRoot "notify.ps1"
New-Item -ItemType Directory -Force (Join-Path $root "logs") | Out-Null
$stamp = Get-Date -Format "yyyyMMdd-HHmm"
$log = Join-Path $root "logs\night-$stamp.log"
function Log($m) { $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $m; Add-Content -Path $log -Value $line -Encoding UTF8; Write-Host $line }
function Notify($t, $m, $p = "default") { & powershell -NoProfile -ExecutionPolicy Bypass -File $notify -Title $t -Message $m -Priority $p | Out-Null }

# --- Hora de fin ---
$start = Get-Date
if ($DurationMinutes -gt 0) { $end = $start.AddMinutes($DurationMinutes) }
else {
  $end = [datetime]::ParseExact($cfg.shiftEnd, "HH:mm", $null)
  if ($end -le $start) { $end = $end.AddDays(1) }
}

# --- Evitar ejecuciones dobles ---
$lock = Join-Path $root "logs\night.lock"
if (Test-Path $lock) {
  $old = Get-Content $lock -ErrorAction SilentlyContinue
  if ($old -and (Get-Process -Id $old -ErrorAction SilentlyContinue)) { Log "Ya hay un turno en marcha (PID $old). Salgo."; exit 0 }
}
Set-Content $lock $PID

# --- Mantener el equipo despierto mientras dure el proceso ---
Add-Type -Namespace Win32 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[Win32.Power]::SetThreadExecutionState([uint32]"0x80000001") | Out-Null   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED

# --- Rama night ---
$branch = (git branch --show-current).Trim()
if ($branch -ne "night") {
  if (git branch --list night) { git switch night 2>&1 | Out-Null } else { git switch -c night 2>&1 | Out-Null }
}
$startHead = (git rev-parse HEAD 2>$null)
Log "Turno iniciado. Fin: $($end.ToString('yyyy-MM-dd HH:mm')). Modelo: $Model. Rama: $(git branch --show-current)"

$promptFile = Join-Path $PSScriptRoot "night-prompt.txt"
$session = 0; $failStreak = 0; $stopReason = "hora de fin"
while ((Get-Date) -lt $end) {
  $session++
  $out = Join-Path $root "logs\night-$stamp-s$session.out"
  $cmd = "claude -p --model $Model --permission-mode acceptEdits --max-turns $($cfg.maxTurnsPerSession) < `"$promptFile`" > `"$out`" 2>&1"
  Log "Sesion $session -> $out"
  $p = Start-Process -FilePath cmd.exe -ArgumentList "/c", $cmd -WorkingDirectory $root -WindowStyle Hidden -PassThru
  while (-not $p.HasExited -and (Get-Date) -lt $end) { Start-Sleep -Seconds 20 }
  if (-not $p.HasExited) {
    Log "Hora de fin alcanzada: detengo la sesion $session."
    taskkill /PID $p.Id /T /F 2>&1 | Out-Null
    break
  }
  $text = if (Test-Path $out) { Get-Content -Raw -Encoding UTF8 $out } else { "" }
  $tail = if ($text.Length -gt 400) { $text.Substring($text.Length - 400) } else { $text }

  if ($text -match '(?i)Failed to authenticate|OAuth session expired|Invalid API key|Please run /login|not logged in') {
    $stopReason = "Claude Code no tiene la sesion iniciada"
    Log $stopReason
    Notify "Turno nocturno detenido" "Claude Code no tiene la sesion iniciada. Abre una terminal, ejecuta claude y haz /login." "high"
    break
  }
  if ($text -match '(?i)has not been trusted') {
    Log "Aviso: la carpeta no es de confianza; se ignoran los permisos permitidos de .claude/settings.json."
  }
  if ($text -match '(?i)weekly (usage )?limit|limite semanal') {
    $stopReason = "limite semanal alcanzado"
    Log $stopReason
    Notify "Turno nocturno detenido" "Se ha alcanzado el limite semanal de uso de Claude. El turno se para hasta que se renueve." "high"
    break
  }
  if ($text -match '(?i)usage limit|hit your limit|limit reached|rate.?limit|resets? (at )?\d') {
    $wait = [int]$cfg.usageLimitRetryMinutes
    if ($text -match '\|(\d{10})') {
      $reset = [DateTimeOffset]::FromUnixTimeSeconds([long]$Matches[1]).LocalDateTime
      $wait = [Math]::Max(1, [int][Math]::Ceiling(($reset - (Get-Date)).TotalMinutes) + 1)
    }
    $until = (Get-Date).AddMinutes($wait); if ($until -gt $end) { $until = $end }
    Log "Limite de uso alcanzado. Espero hasta $($until.ToString('HH:mm'))."
    while ((Get-Date) -lt $until) { Start-Sleep -Seconds 60 }
    continue
  }
  $lastLine = ($text -split "`r?`n" | Where-Object { $_.Trim() -ne '' } | Select-Object -Last 1)
  if ($lastLine -and $lastLine.Trim() -eq 'SIN_TAREAS') { $stopReason = "no quedan tareas desbloqueadas"; Log $stopReason; break }

  if ($p.ExitCode -ne 0) {
    $failStreak++
    Log "Sesion $session termino con codigo $($p.ExitCode) (fallos seguidos: $failStreak). Final: $tail"
    if ($failStreak -ge 3) { Log "3 fallos seguidos: pausa de 10 min."; Start-Sleep -Seconds 600; $failStreak = 0 }
  } else { $failStreak = 0; Log "Sesion $session terminada." }
  Start-Sleep -Seconds 10
}

# --- Resumen ---
$commits = @()
if ($startHead) { $commits = @(git log --oneline "$startHead..HEAD" 2>$null) } else { $commits = @(git log --oneline 2>$null) }
$open = @(Select-String -Path (Join-Path $root "QUESTIONS.md") -Pattern '^## Q\d+.*ABIERTA' -Encoding UTF8 -ErrorAction SilentlyContinue).Count
$stuck = @(Select-String -Path (Join-Path $root "PROGRESS.md") -Pattern 'ATASCADA' -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { $_.Line -match '^\s*- ' }).Count
$blocked = @(Select-String -Path (Join-Path $root "PROGRESS.md") -Pattern 'BLOQUEADA' -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { $_.Line -match '^\s*- ' }).Count
$list = ($commits | Select-Object -First 8) -join "`n"
$msg = "Fin del turno ($stopReason). Sesiones: $session. Commits: $($commits.Count). Preguntas abiertas: $open. Atascadas: $stuck. Bloqueadas: $blocked."
if ($list) { $msg += "`n$list" }
Log $msg
Notify "Resumen del turno nocturno" $msg

[Win32.Power]::SetThreadExecutionState([uint32]"0x80000000") | Out-Null
Remove-Item $lock -ErrorAction SilentlyContinue
exit 0
