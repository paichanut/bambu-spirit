# Lets phones/PCs on the home network open Pai Handy (port 8791). Run as administrator, once. Only with the owner's yes.
# Windows made its own "block python.exe" rules for public networks when the page first started; a block beats any allow.
# 1. switches those block rules off (does not delete them)   2. allows port 8791 only, only from the same subnet
# Undo:  .\open-lan.ps1 -Undo
param([switch]$Undo)
$ErrorActionPreference = 'Stop'
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$name = 'Pai Handy 8791 (home LAN)'
$block = @(Get-NetFirewallApplicationFilter | Where-Object { $_.Program -eq $py } | Get-NetFirewallRule |
  Where-Object { $_.Direction -eq 'Inbound' -and $_.Action -eq 'Block' })
Get-NetFirewallRule -DisplayName $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule
if ($Undo) { $block | Enable-NetFirewallRule; 'closed again'; exit 0 }
$block | Disable-NetFirewallRule
New-NetFirewallRule -DisplayName $name -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8791 -Program $py `
  -RemoteAddress LocalSubnet -Profile Any | Out-Null
"block rules switched off: $($block.Count); port 8791 open for the home network"
