param([Parameter(Mandatory=$true)][string]$Key, [Parameter(Mandatory=$true)][string]$Value, [switch]$Force)
$path = Join-Path (Split-Path -Parent $PSScriptRoot) ".env"
$lines = @()
if (Test-Path $path) { $lines = [System.IO.File]::ReadAllLines($path) }
$found = $false; $changed = $false
$out = @()
foreach ($l in $lines) {
  if ($l -match ("^\s*" + [regex]::Escape($Key) + "\s*=(.*)$")) {
    $found = $true
    if ($Force -or [string]::IsNullOrWhiteSpace($Matches[1])) { $out += ($Key + "=" + $Value); $changed = $true } else { $out += $l }
  } else { $out += $l }
}
if (-not $found) { $out += ($Key + "=" + $Value); $changed = $true }
if ($changed) {
  [System.IO.File]::WriteAllLines($path, [string[]]$out, (New-Object System.Text.UTF8Encoding $false))
  Write-Host ($Key + " set in .env")
} else { Write-Host ($Key + " already has a value (use -Force to overwrite)") }
