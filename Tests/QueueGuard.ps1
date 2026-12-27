$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$work=New-Item -ItemType Directory -Path (Join-Path $root ('output/qa/guard-'+[guid]::NewGuid().ToString('N')))
$previous=$env:PRYORS_IN_QUEUE
$parentReport=$env:PRYORS_QA_DIR
$state=@{calls=@()}
function python {
    $state.calls+=,($args -join '|')
    $global:LASTEXITCODE=0
}
try {
    $env:PRYORS_IN_QUEUE=$null
    & (Join-Path $PSScriptRoot 'Walkthrough.ps1') -Pair -Scenario Duel -Executable 'C:\Game path\Game.exe'
    & (Join-Path $PSScriptRoot 'Gallery.ps1') -Fps 30
    if ($state.calls.Count -ne 2 -or $state.calls[0] -notlike '*RunTest.py|-n|2|--|*Walkthrough.ps1*' -or
        $state.calls[0] -notlike '*|-Pair*' -or $state.calls[0] -notlike '*|-Executable|C:\Game path\Game.exe*' -or
        $state.calls[1] -notlike '*RunTest.py|-n|1|--|*Gallery.ps1|-Fps|30') { throw ($state.calls -join ',') }

    . (Join-Path $PSScriptRoot 'Queued.ps1')
    $env:PRYORS_QA_DIR=$work.FullName
    $run=New-Item -ItemType Directory -Path (Join-Path $work.FullName 'source/play-fixture') -Force
    Set-Content -LiteralPath (Join-Path $run.FullName 'host.log') -Value (1..1004)
    try { throw 'Fixture failure' } catch {
        Save-PryorsFailure $run $_ 'Walkthrough.ps1' @{Scenario='Duel'} | Out-Null
    }
    $log=Get-Content -LiteralPath (Join-Path $work.FullName 'play-fixture/host.log')
    $failure=Get-Content -LiteralPath (Join-Path $work.FullName 'play-fixture/failure.json') -Raw | ConvertFrom-Json
    if ($log.Count -ne 1000 -or $log[-1] -ne '1004' -or $failure.parameters.Scenario -ne 'Duel') {
        throw 'Missing failure evidence'
    }
    # Fail during inspection, before the caller can receive a process handle.
    & {
        $confirm=Join-Path $root 'Tools/Confirm-PryorsEditor.ps1'
        foreach ($unattended in $true,$false) {
            $child=[pscustomobject]@{HasExited=$false; Killed=$false; Waited=$false; Modules=@(); Id=123}
            $child | Add-Member ScriptMethod Refresh { if (!$unattended) { throw 'Fixture inspection error' } }
            $child | Add-Member ScriptMethod Kill { $this.Killed=$true }
            $child | Add-Member ScriptMethod WaitForExit { $this.Waited=$true }
            try {
                & $confirm -Proc $child -Dll ([IO.FileInfo]'fixture.dll') -ModuleTimeoutSeconds 1 -Unattended:$unattended
                throw 'Expected a failed module check'
            } catch {
                $expected=if ($unattended) { '*Could not confirm fixture.dll*' } else { '*Fixture inspection error*' }
                if ($_.Exception.Message -notlike $expected) { throw }
            }
            if ($child.Killed -ne $unattended -or $child.Waited -ne $unattended) {
                throw 'Incorrect ownership of an unconfirmed editor child'
            }
        }
    }
    'PRYORS_TEST PASS queue guard'
} finally {
    $env:PRYORS_IN_QUEUE=$previous
    $env:PRYORS_QA_DIR=$parentReport
    if ($work.Name -match '^guard-[0-9a-f]{32}$') { Remove-Item -LiteralPath $work.FullName -Recurse -Force }
}
