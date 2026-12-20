# Starts the Pai Handy page (http://127.0.0.1:8791) on this PC. With -Tunnel it also opens a Cloudflare quick
# tunnel and prints its https address (the address changes each time the tunnel starts).
# Stop:  Get-Content $env:USERPROFILE\.pai_handy_run\pids.txt | ForEach-Object { Stop-Process -Id $_ }
param([switch]$Tunnel)
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$dir = Join-Path $env:USERPROFILE '.pai_handy_run'
New-Item -ItemType Directory -Force $dir | Out-Null
$pids = Join-Path $dir 'pids.txt'
$env:PYTHONIOENCODING = 'utf-8'

if (-not (Get-NetTCPConnection -State Listen -LocalPort 8791 -ErrorAction SilentlyContinue)) {
  $p = Start-Process $py -ArgumentList "`"$PSScriptRoot\server.py`"" -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput "$dir\server.log" -RedirectStandardError "$dir\server.err.log"
  $p.Id | Out-File $pids -Encoding ascii
}
'http://127.0.0.1:8791'

if ($Tunnel) {
  $cf = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
  if (-not $cf) { $cf = "${env:ProgramFiles(x86)}\cloudflared\cloudflared.exe" }
  if (-not (Test-Path $cf)) { 'cloudflared is not installed'; exit 1 }
  $log = "$dir\tunnel.log"
  $t = Start-Process $cf -ArgumentList 'tunnel', '--no-autoupdate', '--url', 'http://127.0.0.1:8791' -WindowStyle Hidden -PassThru `
    -RedirectStandardError $log -RedirectStandardOutput "$log.out"
  $t.Id | Out-File $pids -Append -Encoding ascii
  foreach ($i in 1..30) {
    Start-Sleep 1
    $m = Select-String -Path $log -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' | Select-Object -Last 1
    if ($m) { $m.Matches[0].Value; exit 0 }
  }
  'tunnel did not start, see ' + $log; exit 1
}
