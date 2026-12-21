# Toggles only the repair gesture in the Pryors Live sessions.
param([ValidateSet('Toggle','GASP','GASPALS','Original')][string]$Mode='Toggle',[int]$Port=0)
$ErrorActionPreference='Stop'

. (Join-Path $PSScriptRoot 'Mcp.ps1')
$S=Select-PryorsMcpSession -Port $Port -ForWrite

$Name='Pryors.RepairGASP'
$Now=Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$Name }
if ($Now -notin '0','1') { throw "Session $($S.Id) has no repair variant." }
$LayerName='Pryors.RepairLayers'
$Layer=Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$LayerName }
if ($Mode -eq 'GASPALS' -and $Layer -notin '0','1') { throw "Session $($S.Id) has no repair layers." }
$On=$Mode -in 'GASP','GASPALS' -or ($Mode -eq 'Toggle' -and $Now -eq '0')
if ($Layer -in '0','1') {
    $Overlay=if ($Mode -eq 'GASPALS') {'1'} else {'0'}
    Invoke-PryorsConsole $S 'SetCVarValue' @{ name=$LayerName; value=$Overlay } | Out-Null
    if ((Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$LayerName }) -ne $Overlay) { throw "Failed to change the layers in session $($S.Id)." }
}
$Value=if ($On) {'1'} else {'0'}
Invoke-PryorsConsole $S 'SetCVarValue' @{ name=$Name; value=$Value } | Out-Null
$Got=Invoke-PryorsConsole $S 'GetCVarValue' @{ name=$Name }
if ($Got -ne $Value) { throw "Session $($S.Id) did not change gesture." }
Write-Host "Session $($S.Id) — repair $(if ($Mode -eq 'GASPALS') {'GASPALS'} elseif ($On) {'GASP'} else {'original'})"
