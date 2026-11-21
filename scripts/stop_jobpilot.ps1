$root = Split-Path -Parent $PSScriptRoot
$me = $PID
$pat = 'app\.scheduler|app\.api\.main|app\.worker|app\.clip_server|run_jobpilot\.ps1'
$procs = Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $me -and $_.Name -match '^(python|pythonw|powershell|pwsh)\.exe$' -and $_.CommandLine -match $pat }
$targets = $procs | Where-Object { $_.CommandLine -like ("*" + $root + "*") -or $_.CommandLine -match 'run_jobpilot\.ps1' }
foreach ($t in $targets) {
  Write-Host ("Stopping PID " + $t.ProcessId + " (" + $t.Name + ")")
  & taskkill /PID $t.ProcessId /T /F 2>&1 | Out-Null
}
Write-Host "JobPilot stopped."
