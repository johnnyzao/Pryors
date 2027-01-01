# python -B Tools/RunTest.py -n 1 -- Tests/FirstEntry.ps1
[CmdletBinding()]
param(
    [string]$ProjectRoot,
    [switch]$Cinema,
    [string]$EngineRoot=$env:UE_ROOT
)
$ErrorActionPreference='Stop'
if (!$env:PRYORS_IN_QUEUE) { throw 'Run this test through Tools/RunTest.py -n 1.' }
if (!$ProjectRoot) { $ProjectRoot=Split-Path -Parent $PSScriptRoot }
$root=(Get-Item -LiteralPath $ProjectRoot).FullName
$tools=Join-Path (Split-Path -Parent $PSScriptRoot) 'Tools'
$project=Join-Path $root 'Pryors.uproject'
if (!$EngineRoot) {
    $version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $EngineRoot=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
}
$exe=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$run=New-Item -ItemType Directory -Path (Join-Path $root ('output/first-entry-'+[guid]::NewGuid().ToString('N')))
Write-Output $run.FullName
$failed=@()
foreach ($mode in 'keyboard','mouse') {
    $dir=(New-Item -ItemType Directory -Path (Join-Path $run.FullName $mode)).FullName
    $user=Join-Path $dir 'user'
    $log=Join-Path $dir 'entry.log'
    $options=if ($mode -eq 'keyboard') { '-ResX=1280 -ResY=720 -PryorsLanguage=en' } else { '-ResX=1680 -ResY=720 -PryorsLanguage=pt-PT -PryorsNameClick' }
    $arguments='"'+$project+'" /Game/Pryors/Maps/Menu -game -unattended -NoSound -nosplash -nop4 -NoLiveCoding -NoAnalytics -NoMCP -NoSteam -NoCrashDialog -NoSaveConfig -multiprocess -RenderOffscreen -windowed -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384 -ExecCmds="t.MaxFPS 45" '+$options+' -PryorsBookingProbe="'+$dir+'" -UserDir="'+$user+'" -abslog="'+$log+'"'
    # The editor's MCP listener can still start with -NoMCP. Isolate parallel runs.
    $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,0)
    $listener.Start()
    try { $arguments+=" -ModelContextProtocolPort=$($listener.LocalEndpoint.Port)" }
    finally { $listener.Stop() }
    if ($Cinema) {
        $arguments=$arguments.Replace('-NoSound','-AudioMixer -UnattendedSound')
        if ($mode -eq 'mouse') { $arguments+=' -PryorsBookingHush' }
    } else { $arguments+=' -PryorsNameOnly' }
    $nameRules=Test-Path -LiteralPath (Join-Path $root 'Source/Pryors/Tests/PryorsPlayerNameTest.cpp')
    if ($nameRules) { $arguments=$arguments.Replace('t.MaxFPS 45','t.MaxFPS 45,Pryors.TestPlayerName') }
    $proc=& (Join-Path $tools 'Invoke-PryorsEditor.ps1') -ProjectRoot $root -FilePath $exe -ArgumentList $arguments
    try {
        $module=$proc.Modules | Where-Object { $_.ModuleName -match '^UnrealEditor-Pryors(-[0-9]+)?\.dll$' } | Select-Object -First 1
        if (!$module) { throw 'Development module missing from the test process.' }
        $hasher=[System.Security.Cryptography.SHA256]::Create()
        $stream=[System.IO.File]::OpenRead($module.FileName)
        try {
            $digest=[System.BitConverter]::ToString($hasher.ComputeHash($stream)).Replace('-','')
        } finally {
            $stream.Dispose()
            $hasher.Dispose()
        }
        "$digest  $($module.ModuleName)" | Set-Content -LiteralPath (Join-Path $dir 'module.sha256') -Encoding ascii
        Write-Output "$mode $($module.ModuleName) $digest"
        if (!$proc.WaitForExit(600000)) { throw "$mode timed out" }
        $text=Get-Content -Encoding utf8 -Raw -LiteralPath $log
        if ($nameRules -and $text -notmatch 'PRYORS_PLAYER_NAME PASS') { throw "Name rules failed. Check $log" }
        if ($proc.ExitCode -ne 0 -or $text -notmatch 'PRYORS_NAME confirmed=1 length=14' -or
            $text -match 'PRYORS_BOOKING open|Booking\.mp4|Fatal error|Ensure condition failed|Assertion failed|: Error:') {
            throw "Check $log"
        }
        foreach ($step in 'empty','short','name','wall') {
            if (!(Get-Item -LiteralPath (Join-Path $dir "$step.png")).Length) { throw "Missing $step capture" }
        }
        if (Get-ChildItem -LiteralPath $dir -Filter 'Booking.ini' -File -Recurse) { throw 'Probe wrote a profile' }
        if ($Cinema) {
            $body=if ($mode -eq 'mouse') { 'Hush' } else { 'Raven' }
            $clips=[regex]::Matches($text,'PRYORS_BOOKING audio=(\w+) playing=1 loop=(\d)')
            $sequence=($clips | ForEach-Object { $_.Groups[1].Value+$_.Groups[2].Value }) -join ','
            if ($sequence -cne "${body}Intro0,${body}Wait1,${body}Exit0" -or
                $text -notmatch 'PRYORS_BOOKING wardrobe' -or $text -notmatch 'PRYORS_BOOKING room=1' -or
                $text -notmatch 'PRYORS_BOOKING wall at' -or $text -match 'Invalid first entry clip') {
                throw "Unexpected cinematic playback $sequence. Check $log"
            }
            Write-Output "CINEMA $sequence PASS"
        } else {
            & python -B (Join-Path $PSScriptRoot 'first_entry_pixels.py') $dir
            if ($LASTEXITCODE -ne 0) { throw 'First entry image check failed.' }
        }
        Write-Output "FIRST_ENTRY $mode PASS"
    } catch {
        $failed+=$mode
        Write-Warning "$mode failed in $dir. $($_.Exception.Message)"
    } finally {
        if (!$proc.HasExited) { $proc.Kill(); $proc.WaitForExit() }
    }
}
if ($failed.Count) { throw "First entry failed for $($failed -join ', ')" }
