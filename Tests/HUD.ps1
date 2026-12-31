[CmdletBinding()]
param(
    [switch]$DebugGame,[switch]$City,[switch]$Marina,[switch]$Reload,[switch]$KillFeed,[switch]$MapOnly,
    [Parameter(Mandatory)][string]$CaptureDirectory,
    [int]$Width=1280,[int]$Height=720,
    [string]$EngineRoot=$env:UE_ROOT
)
$ErrorActionPreference='Stop'
# The Marina checks the city HUD only. The ping and chart points below belong to Porto/Gaia.
if ($Marina) { $City=$true }
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'Pryors.uproject'
if (!$EngineRoot) {
    $version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $EngineRoot=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
}
$exe='UnrealEditor-Cmd.exe'
. (Join-Path $PSScriptRoot 'Output.ps1')
$dest=Resolve-PryorsTestOutput $CaptureDirectory
$run=New-Item -ItemType Directory -Path (Join-Path $root ('output/hud-'+[guid]::NewGuid().ToString('N')))
$probe=Join-Path $run.FullName 'input'
$log=Join-Path $run.FullName 'game.log'
function Wait-HUD([string]$Pattern,[int]$Seconds=20) {
    $end=(Get-Date).AddSeconds($Seconds)
    do {
        Start-Sleep -Milliseconds 250
        if ($game.HasExited) { throw "Editor exited before $Pattern" }
        if (Test-Path -LiteralPath $log) {
            $lines=Get-Content -LiteralPath $log -Tail 100
            if ($Pattern.StartsWith('PRYORS_HUD ')) {
                $lines=$lines | Where-Object {$_ -match 'PRYORS_HUD '} | Select-Object -Last 1
            }
            if ($lines -match 'Fatal error|Assertion failed') { throw 'Editor failure' }
            if ($lines -match $Pattern) { return }
        }
    } until ((Get-Date) -gt $end)
    throw "Timeout waiting for $Pattern"
}
function Send-HUD([string]$Command,[int]$Delay=650) {
    [System.IO.File]::WriteAllText($probe,$Command)
    Start-Sleep -Milliseconds $Delay
}
function Save-HUD([string]$Title) {
    Send-HUD "shot $Title"
    $end=(Get-Date).AddSeconds(15)
    while (!(Test-Path -LiteralPath "$probe.png")) {
        if ((Get-Date) -gt $end) { throw "No capture for $Title" }
        Start-Sleep -Milliseconds 200
    }
    Start-Sleep -Milliseconds 250
    if ((Get-Item -LiteralPath "$probe.png").Length -lt 10000) { throw "Empty capture $Title" }
    Move-Item -LiteralPath "$probe.png" -Destination (Join-Path $dest "$Title.png") -Force
}
try {
    $opts='"'+$project+'" /Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1 -game -PryorsHUDProbe -PryorsKeys -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -forcelogflush -windowed -RenderOffscreen -ModelContextProtocolPort=18486 -ExecCmds="t.MaxFPS 45"'
    if ($City) { $opts=$opts.Replace('/Maps/TestZone?Admin?Parque?Profile=1 -game',"/Maps/$(if ($Marina) {'Marina'} else {'PortoGaia'})?Profile=0 -game") }
    $probeFlag='PryorsBayProbe'
    $opts+=" -Multiprocess -MultiprocessSaveConfig -NoAssetRegistryCacheWrite -ResX=$Width -ResY=$Height -$probeFlag=`"$probe`" -abslog=`"$log`" -UserDir=`"$($run.FullName)`""
    $game=& (Join-Path $PSScriptRoot '../Tools/Invoke-PryorsEditor.ps1') -FilePath (Join-Path $EngineRoot "Engine/Binaries/Win64/$exe") -ArgumentList $opts
    if ($City) { Wait-HUD 'PRYORS_HUD .*city=1' 150 }
    else {
        Wait-HUD 'PRYORS_TESTZONE_STATE .*bots=12 .*ms=[1-9][0-9]{2,}' 150
        Send-HUD 'haze testzone'
        Wait-HUD 'PRYORS_HUD .*ammo=30 design=0'
    }
    if ($KillFeed) {
        Save-HUD 'Before'
        Send-HUD 'haze killfeed' 800
        Save-HUD 'Outline'
        Start-Sleep -Seconds 4
        Save-HUD 'Expired'
        Write-Output "Kill feed captures saved at ${Width}x$Height"
        return
    }
    if ($Reload) {
        foreach ($view in 'terceira','primeira') {
            if ($view -eq 'primeira') { Send-HUD 'haze perspective' }
            Save-HUD "normal-$view"
            Send-HUD 'haze fire'
            Wait-HUD 'PRYORS_HUD .*ammo=29 '
            # Allow the 250 ms input probe to consume reload before the screenshot command.
            Send-HUD 'haze reload' 500
            Save-HUD "recarga-$view"
            Wait-HUD 'PRYORS_HUD .*ammo=30 '
        }
        Send-HUD 'haze swap'
        Wait-HUD 'PRYORS_HUD .*ammo=10 design=1 '
        Send-HUD 'haze fire'
        Wait-HUD 'PRYORS_HUD .*ammo=9 design=1 '
        Save-HUD 'px9s-ativa'
        Send-HUD 'haze swap'
        Wait-HUD 'PRYORS_HUD .*ammo=30 design=0 '
        Save-HUD 'px9s-inativa'
        Write-Output "HUD reload PASS ${Width}x$Height"
        return
    }
    Save-HUD 'HUD'
    # The input probe cannot detect Slate silently dropping every glyph on Canvas.
    Add-Type -AssemblyName System.Drawing
    $frame=[System.Drawing.Bitmap]::new((Join-Path $dest 'HUD.png'))
    try {
        if ($frame.Width -ne $Width -or $frame.Height -ne $Height) { throw 'Unexpected viewport size' }
        $s=[Math]::Min($Width/1600.0,$Height/900.0)
        $ink=0
        $paper=0
        # Focus leaves the city column empty in free roam. Name and health stay visible in both modes.
        $first,$last=812,844
        $left=28
        for ($v=$first;$v -lt $last;$v++) {
            for ($u=$left;$u -lt $left+248;$u++) {
                $at=$u*$s
                $pixel=$frame.GetPixel([int]$at,[int]($v*$s))
                if ($pixel.R -lt 98 -and $pixel.G -lt 125) { $ink++ }
                if ($pixel.R -gt 200 -and $pixel.G -gt 195) { $paper++ }
            }
        }
        if ($ink -lt 65 -or $paper -lt 65) { throw "Unreadable HUD text ($ink dark, $paper light)" }
        Write-Output "Haze pixels $ink dark / $paper light"
    } finally { $frame.Dispose() }
    if ($Marina) { return }
    if ($City) { Send-HUD 'place safe' }
    Save-HUD 'Entrada'
    Send-HUD 'haze effects'
    Save-HUD 'Efeitos'
    if ($City) {
        # The eye sits just beyond the health number, centred at (302,842).
        $eye=[System.Drawing.Bitmap]::new((Join-Path $dest 'Efeitos.png'))
        try {
            $white=0
            for ($y=832;$y -le 852;$y++) {
                for ($x=287;$x -le 317;$x++) {
                    $p=$eye.GetPixel([int]($x*$s),[int]($y*$s))
                    if ([Math]::Min([int]$p.R,[Math]::Min([int]$p.G,[int]$p.B)) -gt 205) { $white++ }
                }
            }
            if ($white -lt 55) { throw "Missing Wanted eye ($white light samples)" }
            Write-Output "Focus Wanted eye PASS ($white light samples)"
        } finally { $eye.Dispose() }
    }
    Send-HUD 'haze aim'
    Wait-HUD 'PRYORS_HUD map=0 .*count=1 own=1'
    Save-HUD 'Ping'
    # The city starts with its own weapons.
    $ammo,$gun=if ($City) {30,4} else {30,0}
    # The same two chart points cover a larger area in the city than in TestZone.
    # Porto spans 2040 m. The probe clicks at (56%,40%) and (30%,40%).
    $east,$west=if ($City) {'15[4-8]..,12[0-4]..','15[4-8]..,-40[6-9]..'} else {'1[789]..,34...','-[56]...,34...'}
    Send-HUD 'map on'
    Wait-HUD 'PRYORS_HUD map=1 tab=0 settings=0'
    Send-HUD 'haze point'
    Wait-HUD "PRYORS_HUD map=1 .*count=1 own=1 xy=$east ammo=$ammo"
    Save-HUD 'Mapa'
    Send-HUD 'haze point mouse'
    Wait-HUD 'PRYORS_HUD map=1 .*count=0 own=0'
    Save-HUD 'Carta'
    Send-HUD 'haze point west'
    Wait-HUD "PRYORS_HUD map=1 .*count=1 own=1 xy=$west ammo=$ammo"
    Send-HUD 'map off'
    Wait-HUD "PRYORS_HUD map=0 .*count=1 own=1 xy=$west ammo=$ammo"
    Save-HUD 'Marker'
    if ($MapOnly) { Write-Output "Map PASS ${Width}x$Height"; return }
    Send-HUD 'tab on'
    Wait-HUD 'PRYORS_HUD map=0 tab=1 settings=0'
    Save-HUD 'Classificacoes'
    Send-HUD 'settings open'
    Wait-HUD 'PRYORS_HUD map=0 tab=0 settings=1'
    Save-HUD 'Settings'
    Send-HUD 'hudclick drag'
    Wait-HUD 'PRYORS_CLICK action=drag controls=0 volume=30'
    Save-HUD 'Volume'
    Send-HUD 'hudclick volume'
    Wait-HUD 'PRYORS_CLICK action=volume controls=0 volume=95'
    Send-HUD 'hudclick crosshair'
    Wait-HUD 'PRYORS_CLICK action=crosshair controls=0 volume=95'
    Send-HUD 'hudclick controls'
    Wait-HUD 'PRYORS_CLICK action=controls controls=1 volume=95'
    Save-HUD 'Controls'
    # Ping is on the second page of keys.
    Send-HUD 'press PageDown'
    Send-HUD 'hudclick ping'
    Wait-HUD 'PRYORS_CLICK action=ping controls=1 volume=95'
    Send-HUD 'haze side'
    Wait-HUD 'PRYORS_HUD .*settings=1 .*bind=1'
    $saved=Get-ChildItem -LiteralPath $run.FullName -Recurse -Filter GameUserSettings.ini -File |
        Select-String -Pattern '^Ping=ThumbMouseButton$'
    if (!$saved) { throw 'The local mouse button preference was not saved' }
    Write-Output 'Ping button persisted in isolated profile'
    Send-HUD 'hudclick back'
    Wait-HUD 'PRYORS_CLICK action=back controls=0 volume=95'
    Send-HUD 'tab off'
    Send-HUD 'settings close'
    Send-HUD 'haze side again'
    Wait-HUD 'PRYORS_HUD map=0 .*settings=0 count=1 own=1 .*bind=1'
    Send-HUD 'haze side remove'
    Wait-HUD 'PRYORS_HUD map=0 .*settings=0 count=0 own=0 .*bind=1'
    Send-HUD 'haze swap'
    Wait-HUD "PRYORS_HUD .*design=$(if ($City) {'(?!4 )\d+'} else {1}) bind=1"
    Save-HUD 'Troca'
    Send-HUD 'haze swap'
    Wait-HUD "PRYORS_HUD .*ammo=$ammo design=$gun bind=1"
    Save-HUD 'Selecao'
    $dll=Select-String -LiteralPath $log -Pattern 'InternalLoadLibrary.*UnrealEditor-Pryors.*dll' | Select-Object -First 1
    if ($dll) { Write-Output $dll.Line }
    if (Select-String -LiteralPath $log -Pattern 'Failed to load .*Art/HUD|Failed to load font|Fatal error|Assertion failed') {
        throw 'Missing HUD resources or runtime error'
    }
    Write-Output "HUD PASS ${Width}x$Height"
} catch {
    if (Test-Path -LiteralPath $log) {
        Select-String -LiteralPath $log -Pattern 'Error:|Fatal|PRYORS_HUD|PRYORS_CLICK|Assertion failed|Failed to load font' |
            Select-Object -Last 5 -ExpandProperty Line
    }
    throw
} finally {
    if ($game -and !$game.HasExited) { $game.Kill(); $game.WaitForExit() }
    if ($run.Name -match '^hud-[0-9a-f]{32}$' -and $run.Parent.FullName -eq (Resolve-Path (Join-Path $root 'output')).Path) {
        Remove-Item -LiteralPath $run.FullName -Recurse -Force
    }
}
