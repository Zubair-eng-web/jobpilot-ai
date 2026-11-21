param([switch]$OpenBrowser)
$root = Split-Path -Parent $PSScriptRoot
$target = Join-Path $root "scripts\run_jobpilot.ps1"
$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "JobPilotAI.lnk"
$arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$target`""
if ($OpenBrowser) { $arguments += " -OpenBrowser" }
$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut($lnk)
$s.TargetPath = "powershell.exe"
$s.Arguments = $arguments
$s.WorkingDirectory = $root
$s.WindowStyle = 7
$s.Save()
Write-Host ("Autostart installed: " + $lnk)
