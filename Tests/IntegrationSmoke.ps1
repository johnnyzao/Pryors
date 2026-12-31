# python -B Tools/RunTest.py -n 1 -- Tests/IntegrationSmoke.ps1 -ProjectRoot <copy>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$ProjectRoot)
$ErrorActionPreference='Stop'
if (!$env:PRYORS_IN_QUEUE) { throw 'Run this test through Tools/RunTest.py -n 1.' }
$root=Split-Path -Parent $PSScriptRoot
$project=(Get-Item -LiteralPath (Join-Path $ProjectRoot 'Pryors.uproject')).FullName
$ProjectRoot=Split-Path -Parent $project
$engine=$env:UE_ROOT
if (!$engine) {
    $version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $engine=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
}
$exe=Join-Path $engine 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$run=Join-Path $root ('output/integration-smoke-'+[guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($run)
$log=Join-Path $run 'smoke.log'
Write-Output "Log $log"
$bin=Join-Path $ProjectRoot 'Binaries/Win64'
$manifest=Join-Path $bin 'UnrealEditor.modules'
$name=(Get-Content -Raw -LiteralPath $manifest | ConvertFrom-Json).Modules.Pryors
if ($name -notmatch '^UnrealEditor-Pryors(-[0-9]+)?\.dll$') { throw 'Expected a Development module.' }
$dll=(Get-Item -LiteralPath (Join-Path $bin $name)).FullName
$hash=(Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash
$options=@(('"'+$project+'"'),'/Game/Pryors/Maps/TestZone','-game','-NullRHI','-unattended',
    '-NoSound','-nosplash','-nop4','-NoLiveCoding','-NoAnalytics','-NoMCP','-NoSteam',
    '-NoCrashDialog','-NoSaveConfig','-multiprocess','-forcelogflush',
    ('-UserDir="'+(Join-Path $run 'user')+'"'),('-abslog="'+$log+'"'),
    '-ExecCmds="Pryors.TestPlayerName"')
$proc=& (Join-Path $root 'Tools/Invoke-PryorsEditor.ps1') -FilePath $exe -ProjectRoot $ProjectRoot -ArgumentList $options
try {
    $loaded=@($proc.Modules | Where-Object { $_.ModuleName -match '^UnrealEditor-Pryors(-[0-9]+)?\.dll$' })
    if ($loaded.Count -ne 1 -or $loaded[0].FileName -ne $dll) { throw 'Unexpected loaded module.' }
    if ((Get-FileHash -LiteralPath $loaded[0].FileName -Algorithm SHA256).Hash -ne $hash) {
        throw 'Development module changed during startup.'
    }
    $deadline=(Get-Date).AddSeconds(180)
    while (!(Select-String -LiteralPath $log -Pattern 'PRYORS_PLAYER_NAME (PASS|FAIL)' -Quiet -ErrorAction SilentlyContinue)) {
        if ($proc.HasExited) { throw "Unreal exited early ($($proc.ExitCode)). See $log" }
        if ((Get-Date) -gt $deadline) { throw "Player name test timed out. See $log" }
        Start-Sleep -Milliseconds 250
    }
    $results=@(Select-String -LiteralPath $log -Pattern 'PRYORS_PLAYER_NAME|Fatal error|Assertion failed|Ensure condition failed')
    if ($results.Count -ne 1 -or $results[0].Line -notmatch 'PRYORS_PLAYER_NAME PASS cases=[1-9]\d*\b') {
        throw "Player name test failed. See $log"
    }
    Write-Output $results[0].Line
    Write-Output "Development $dll SHA256 $hash"
} finally {
    if (!$proc.HasExited) { $proc.Kill() }
    $proc.WaitForExit()
    $proc.Dispose()
}
