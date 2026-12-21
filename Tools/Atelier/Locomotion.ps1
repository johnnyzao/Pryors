# Alterna a locomoção A/B (Gesto 11 <-> GASP) na sessão Live aberta, sem consola. A arma vai sempre para cima.
# Usa a porta MCP nativa do UE 5.9 que o Tools/Pryors.ps1 Live já liga.
param([ValidateSet('Toggle','GASP','Gesture11')][string]$Mode='Toggle',
      [ValidateSet(-1,0,1)][int]$Agachado=-1,[int]$Port=0)
$ErrorActionPreference='Stop'

. (Join-Path $PSScriptRoot 'Mcp.ps1')
$S=Select-PryorsMcpSession -Port $Port -ForWrite

# -Agachado 1/0 changes only the crouch study, preserving gait and weapon preferences.
if ($Agachado -ge 0) {
    Invoke-PryorsConsole $S 'SetCVarValue' @{ name='Pryors.CrouchGASP'; value="$Agachado" } | Out-Null
    $Value=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.CrouchGASP' }
    if ("$Value" -ne "$Agachado") { throw "CrouchGASP indisponível na sessão $($S.Id)" }
    Write-Host "Sessão $($S.Id) · CrouchGASP = $Value"
    return
}
$Now=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.Locomotion' }
if ($Now -notin "0","1") { throw "Sessão $($S.Id): esta compilação não tem Pryors.Locomotion." }
$On=switch ($Mode) { 'GASP' {$true} 'Gesture11' {$false} default { $Now -ne '1' } }
Invoke-PryorsConsole $S 'SetCVarValue' @{ name='Pryors.Locomotion'; value=$(if ($On) {'1'} else {'0'}) } | Out-Null
$Got=Invoke-PryorsConsole $S 'GetCVarValue' @{ name='Pryors.Locomotion' }
if ([string]$Got -ne [string][int]$On) { throw "A sessão $($S.Id) não mudou a locomoção." }
$Label=if ($Got -eq '1') {'GASP'} else {'Gesto 11'}
Write-Host "Sessão $($S.Id) (porta $($S.Port)): locomoção = $Label"
