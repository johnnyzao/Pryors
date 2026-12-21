# Toggles only the medkit animation in the Pryors Live sessions.
param([ValidateSet('Toggle','A','B')][string]$Mode='Toggle',[int]$Port=0)
$ErrorActionPreference='Stop'

. (Join-Path $PSScriptRoot 'Mcp.ps1')
$S=Select-PryorsMcpSession -Port $Port -ForWrite

$Name='Pryors.Medkit'
$Now=Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$Name }
if ($Now -notin '0','1') { throw "Session $($S.Id) has no medkit variant." }
$On=$Mode -eq 'B' -or ($Mode -eq 'Toggle' -and $Now -eq '0')
$Value=if ($On) {'1'} else {'0'}
Invoke-PryorsConsole $S 'SetCVarValue' @{ name=$Name; value=$Value } | Out-Null
$Got=Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$Name }
if ($Got -ne $Value) { throw "Session $($S.Id) did not change gesture." }
Write-Host "Session $($S.Id) — Medkit $(if ($On) {'B · Costelas'} else {'A · Original'})"
