param([switch]$OpenBrowser, [int]$Port = 8010)
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$created = $false
$mutex = New-Object System.Threading.Mutex($true, "Local\JobPilotSupervisor", [ref]$created)
if (-not $created) { Write-Host "JobPilot is already running."; exit 0 }

$py = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host ("venv python not found: " + $py); exit 1 }
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

function Log($msg) {
  Add-Content -Path (Join-Path $root "logs\supervisor.log") -Value ((Get-Date -Format "yyyy-MM-dd HH:mm:ss") + "  " + $msg)
}

function Archive-Logs($name) {
  $base = Join-Path $root ("logs\" + $name)
  $hist = $base + ".history.log"
  if ((Test-Path $hist) -and ((Get-Item $hist).Length -gt 5MB)) { Remove-Item $hist -Force }
  foreach ($ext in @(".out.log", ".err.log")) {
    $f = $base + $ext
    if ((Test-Path $f) -and ((Get-Item $f).Length -gt 0)) {
      Add-Content -Path $hist -Value ("===== " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " " + $name + $ext + " =====")
      Get-Content $f | Add-Content -Path $hist
    }
  }
}

$script:warned = $false
function Start-Svc($svc) {
  if ($svc.Name -eq "api") {
    $busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($busy) {
      if (-not $script:warned) { Log ("port " + $Port + " already in use, api not started (will retry)"); $script:warned = $true }
      return $null
    }
    $script:warned = $false
  }
  Archive-Logs $svc.Name
  $log = Join-Path $root ("logs\" + $svc.Name)
  $p = Start-Process -FilePath $py -ArgumentList $svc.Args -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput ($log + ".out.log") -RedirectStandardError ($log + ".err.log")
  $null = $p.Handle
  Log ($svc.Name + " started, pid " + $p.Id)
  return $p
}

$services = @(
  @{ Name = "api";       Args = @("-u","-m","uvicorn","app.api.main:app","--host","127.0.0.1","--port",[string]$Port) },
  @{ Name = "scheduler"; Args = @("-u","-m","app.scheduler") }
)
$procs = @{}
$apiUp = $false
Log ("supervisor started (api port " + $Port + ")")
if ($OpenBrowser) { Start-Job -ScriptBlock { param($p) Start-Sleep -Seconds 8; Start-Process ("http://127.0.0.1:" + $p) } -ArgumentList $Port | Out-Null }

try {
  while ($true) {
    foreach ($svc in $services) {
      $p = $procs[$svc.Name]
      if ($null -eq $p -or $p.HasExited) {
        if ($null -ne $p) {
          Log ($svc.Name + " exited with code " + $p.ExitCode + ", restarting in 10s")
          Start-Sleep -Seconds 10
        }
        if ($svc.Name -eq "api") { $apiUp = $false }
        $procs[$svc.Name] = Start-Svc $svc
      }
    }
    if (-not $apiUp -and $procs["api"] -and -not $procs["api"].HasExited) {
      $code = $null
      try { $code = (Invoke-WebRequest -Uri ("http://127.0.0.1:" + $Port + "/api/health") -UseBasicParsing -TimeoutSec 2).StatusCode } catch { if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode } }
      if ($code) { $apiUp = $true; Log ("api is up on http://127.0.0.1:" + $Port + " (health status " + $code + ")") }
    }
    Start-Sleep -Seconds 15
  }
} finally {
  foreach ($p in $procs.Values) { if ($p -and -not $p.HasExited) { Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue } }
  Log "supervisor stopped"
}
