<#
  Aviso al movil (ntfy) y, entre speakFromHour y speakUntilHour, lectura en voz alta.
  Uso manual:  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\notify.ps1 -Title "T" -Message "M" [-Priority high]
  Como hook de Claude Code (evento Notification): ... notify.ps1 -Hook   (lee el JSON del hook por stdin)
#>
param(
  [string]$Title = "globo-censos",
  [string]$Message = "",
  [ValidateSet("min","low","default","high","urgent")][string]$Priority = "default",
  [switch]$Hook,
  [switch]$NoSpeech
)
$ErrorActionPreference = "Continue"
$cfg = Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot "config.json") | ConvertFrom-Json

if ($Hook) {
  try {
    $raw = [Console]::In.ReadToEnd()
    $j = $raw | ConvertFrom-Json
    if ($j.message) { $Message = $j.message }
    if ($j.title)   { $Title = $j.title } else { $Title = "Claude Code necesita tu atencion" }
  } catch { if (-not $Message) { $Message = "Claude Code necesita tu atencion" } }
}
if (-not $Message) { $Message = "(sin mensaje)" }

# 1) ntfy (JSON en UTF-8 para que acentos y enes lleguen bien)
$body = @{ topic = $cfg.ntfyTopic; title = $Title; message = $Message; priority = @{min=1;low=2;default=3;high=4;urgent=5}[$Priority]; tags = @("globe_with_meridians") } | ConvertTo-Json -Compress
try {
  Invoke-RestMethod -Uri $cfg.ntfyServer -Method Post -ContentType "application/json; charset=utf-8" `
    -Body ([Text.Encoding]::UTF8.GetBytes($body)) -TimeoutSec 15 | Out-Null
} catch {
  Write-Warning "ntfy fallo: $($_.Exception.Message)"
}

# 2) Voz solo de dia
$h = (Get-Date).Hour
if (-not $NoSpeech -and $h -ge $cfg.speakFromHour -and $h -lt $cfg.speakUntilHour) {
  try {
    Add-Type -AssemblyName System.Speech
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $es = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like "es-*" } | Select-Object -First 1
    if ($es) { $s.SelectVoice($es.VoiceInfo.Name) }
    $s.Speak("$Title. $Message")
    $s.Dispose()
  } catch { Write-Warning "voz fallo: $($_.Exception.Message)" }
}
exit 0
