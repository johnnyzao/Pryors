# Toggles the A/B locomotion (Gesture 11 <-> GASP) in the open Live session, without a console. The weapon always goes up.
# Uses the native MCP port of UE 5.9 that Tools/Pryors.ps1 Live already connects.
param([ValidateSet('Toggle','GASP','Gesture11')][string]$Mode='Toggle',
      [ValidateSet(-1,0,1)][int]$Agachado=-1,[int]$Port=0)
$ErrorActionPreference='Stop'

. (Join-Path $PSScriptRoot 'Mcp.ps1')
$S=Select-PryorsMcpSession -Port $Port -ForWrite

# -Agachado 1/0 changes only the crouch study, preserving gait and weapon preferences.
if ($Agachado -ge 0) {
    Invoke-PryorsConsole $S 'SetCVarValue' @{ name='Pryors.CrouchGASP'; value="$Agachado" } | Out-Null
    $Value=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.CrouchGASP' }
    if ("$Value" -ne "$Agachado") { throw "CrouchGASP unavailable in session $($S.Id)" }
    Write-Host "Session $($S.Id) · CrouchGASP = $Value"
    return
}
$Now=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.Locomotion' }
if ($Now -notin "0","1") { throw "Session $($S.Id): this build does not have Pryors.Locomotion." }
$On=switch ($Mode) { 'GASP' {$true} 'Gesture11' {$false} default { $Now -ne '1' } }
Invoke-PryorsConsole $S 'SetCVarValue' @{ name='Pryors.Locomotion'; value=$(if ($On) {'1'} else {'0'}) } | Out-Null
$Got=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.Locomotion' }
if ([string]$Got -ne [string][int]$On) { throw "Session $($S.Id) did not change locomotion." }
$Label=if ($Got -eq '1') {'GASP'} else {'Gesture 11'}
Write-Host "Session $($S.Id) (port $($S.Port)): locomotion = $Label"
