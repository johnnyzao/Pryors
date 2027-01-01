# Enters TestZone and opens a room in one process and joins it from another.
# Use -Mismatch to check that a guest with another version is told so.
# Use -GuestUnverified with -TeamsOnly to check that a guest without a verified account still gets cars.
# Use -ExpectVersion to check the version number inside the tested game.
# Use -Executable with the packaged Pryors/Binaries/Win64/Pryors.exe to test the delivery itself.
[CmdletBinding()]
param([string]$EngineRoot=$env:UE_ROOT,[int]$Port=17994,[ValidateRange(0,200)][int]$LagMs=0,
    [ValidateSet('Development','DebugGame')][string]$Configuration='Development',[switch]$KeepShots,[switch]$Money,[ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$OutputFolder,[switch]$TeamsOnly,[switch]$Cars,[switch]$Sales,[switch]$SellerAudio,[switch]$Cargo,[string]$Executable,[switch]$Mismatch,[switch]$GuestUnverified,[string]$ExpectVersion)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'Pryors.uproject'
if (!$EngineRoot -and !$Executable) {
    $version=(Get-Content -Raw -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $EngineRoot=(Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version").InstalledDirectory
}
if ($Executable) { $exe=(Resolve-Path -LiteralPath $Executable).Path; $prefix='' }
else {
    $name='UnrealEditor-Cmd.exe'
    $exe=Join-Path $EngineRoot "Engine/Binaries/Win64/$name"
    $prefix='"'+$project+'" '
}
$mutex=[Threading.Mutex]::new($false,'Local\PRY-Unreal-20261213')
$held=$false
$jobs=[ordered]@{}
$passed=$false
$identityService=$null
. (Join-Path $PSScriptRoot 'AlphaIdentities.ps1')
function Start-AlphaPeer([string]$role) {
    $log=Join-Path $dir "$role.log"
    $options="-game -NoPryorsBooking -PryorsAlphaNet=$role -PryorsAlphaPort=$Port -PryorsAlphaShots=`"$dir`" -RenderOffscreen -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384 -windowed -ResX=1280 -ResY=720 -ExecCmds=`"t.MaxFPS 45`""
    $options+=' -NoSound -nosplash -nop4 -NoLiveCoding -unattended -NoSteam -NoAnalytics -NoCrashDialog -forcelogflush -multiprocess -NoAssetRegistryCacheWrite'
    $options+=' -ModelContextProtocolPort='+($Port+10+$jobs.Count)+' -UserDir="'+(Join-Path $dir $role)+'" -abslog="'+$log+'"'
    if ($Money) { $options+=' -AdminMoneyRoom -PryorsBayProbe="'+(Join-Path $dir $role)+'"' }
    if ($role -eq 'host') { $options+=" -port=$Port" }
    if ($Mismatch -and $role -eq 'guest') { $options+=' -ini:Game:[/Script/EngineSettings.GeneralProjectSettings]:ProjectVersion=9.9.9' }
    if ($LagMs) { $options+=" -PktLag=$LagMs" }
    $map='/Game/Pryors/Maps/Menu'
    if ($TeamsOnly -or $Cars -or $Sales -or $Cargo) {
        if ($Sales) { $options+=' -TestRoomSales' }
        if ($Sales -and $SellerAudio -and $role -eq 'guest') {
            $options=$options.Replace(' -NoSound ', ' -AudioMixer -SellerAudioTest ')
        }
        if ($Cargo) { $options+=' -TestRoomCargo' }
        if ($Cars) { $options+=' -TestRoomCars' }
        $map='/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit'
        $options+=' -TestRoomTeams'
        if ($role -eq 'guest') { $options=$options.Replace('-ResY=720','-ResY=800 -ForceRes') }
    }
    $jobs[$role]=& (Join-Path $PSScriptRoot '../Tools/Invoke-PryorsEditor.ps1') -FilePath $exe -ArgumentList ($prefix+$map+' '+$options)
}
function Wait-AlphaLine([string]$role,[string]$pattern,[int]$seconds) {
    $end=(Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $end) {
        Start-Sleep -Milliseconds 500
        foreach ($peer in @($jobs.Keys)) {
            $log=Join-Path $dir "$peer.log"
            if (!(Test-Path -LiteralPath $log)) { continue }
            $bad=Select-String -LiteralPath $log -Pattern 'ALPHA_NET FAIL|Fatal error|Assertion failed|Ensure condition failed' | Select-Object -First 1
            if ($bad) { throw "$peer $($bad.Line)" }
        }
        $log=Join-Path $dir "$role.log"
        if ((Test-Path -LiteralPath $log) -and (Select-String -LiteralPath $log -Pattern $pattern -Quiet)) { return }
        if ($jobs[$role].HasExited) { throw "$role exited before $pattern" }
    }
    throw "$role timed out before $pattern"
}
try {
    try { $held=$mutex.WaitOne(900000) } catch [Threading.AbandonedMutexException] { $held=$true }
    if (!$held) { throw 'Unreal queue timeout' }
    if (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { throw "Port $Port busy" }
    $outputRoot=Join-Path $root 'output'
    if ($OutputFolder) { $outputRoot=Join-Path $outputRoot $OutputFolder }
    $dir=(New-Item -ItemType Directory -Path (Join-Path $outputRoot ('alpha-net-'+[guid]::NewGuid().ToString('N')))).FullName
    if ($Money) {
        [IO.File]::WriteAllText((Join-Path $dir 'host.base'),'35000,0,0,0')
        [IO.File]::WriteAllText((Join-Path $dir 'guest.base'),'12000,0,0,0')
    }
    Start-AlphaIdentities
    Start-AlphaPeer host
    Wait-AlphaLine host "ALPHA_NET room port=$Port" 240
    if ($Executable) {
        $configLine = Select-String -LiteralPath (Join-Path $dir 'host.log') -Pattern 'LogInit: Build Configuration:' | Select-Object -First 1
        if (!$configLine -or $configLine.Line -notmatch 'LogInit: Build Configuration:\s+Development\s*$') {
            throw "Alpha requires a confirmed Development build. Found: $($configLine.Line)"
        }
        Write-Output 'PASS packaged Alpha configuration: Development'
    }
    if ($ExpectVersion -and !(Select-String -LiteralPath (Join-Path $dir 'host.log') -SimpleMatch "Set ProjectVersion to $ExpectVersion." -Quiet)) {
        throw "The game does not have version $ExpectVersion."
    }
    Start-AlphaPeer guest
    if ($Mismatch) {
        Wait-AlphaLine guest 'PRYORS_CONNECTION VERSION' 120
        Start-Sleep -Seconds 1
        Write-Output 'PASS a guest with another version is refused and told why'
        return
    }
    Wait-AlphaLine host 'ALPHA_NET DONE' 300
    Wait-AlphaLine guest 'ALPHA_NET DONE' 90
    foreach ($role in $jobs.Keys) {
        Select-String -LiteralPath (Join-Path $dir "$role.log") -Pattern 'ALPHA_NET (OK|entries|admin|reload).*|PRYORS_TESTZONE car=.*|PRYORS_SOCIAL verified=.*' | ForEach-Object { $_.Matches[0].Value }
    }
    if ($Sales -and $SellerAudio) {
        $dialogue=@(Select-String -LiteralPath (Join-Path $dir 'guest.log') -Pattern 'SELLER_DIALOGUE .*')
        if ($dialogue.Count -ne 3) { throw "Expected three greetings and no farewell, heard $($dialogue.Count)" }
        $events=Select-String -LiteralPath (Join-Path $dir 'guest.log') -Pattern 'SELLER_AUDIO .*'
        if ($events.Count -ne 3) { throw "Expected three sale sounds, heard $($events.Count)" }
        for ($i=0; $i -lt 3; $i++) {
            $greeting=$dialogue[$i].Matches[0].Value
            if ($greeting -ne "SELLER_DIALOGUE Seller_Open$($i+1) voice=1") { throw "Unexpected greeting $greeting" }
            Write-Output $greeting
            $line=$events[$i].Matches[0].Value
            if ($line -ne "SELLER_AUDIO cash=1 voice=1 line=$($i+1)") { throw "Unexpected seller event $line" }
            Write-Output $line
        }
    }
    if ($Money) {
        foreach ($role in 'guest','host') {
            $expected=if ($role -eq 'guest') { '12000' } else { '35000' }
            $actual=(Get-Content -Raw -LiteralPath (Join-Path $dir "$role.base")).Split(',')[0]
            if ($actual -ne $expected) { throw "$role balance $actual expected $expected" }
            Write-Output "PASS $role balance $actual"
        }
    }
    Write-Output "PASS TestZone room, requested lag $LagMs ms"
    $passed=$true
    if ($KeepShots) { Write-Output "SHOTS $dir" }
} catch {
    foreach ($role in $jobs.Keys) {
        Select-String -LiteralPath (Join-Path $dir "$role.log") -Pattern 'PRYORS_SOCIAL verified=|PRYORS_TESTZONE car=|ALPHA_NET|PRYORS_ALPHA|PRYORS_CONNECTION|Fatal|Assertion|Ensure|NetworkFailure|TravelFailure' -ErrorAction SilentlyContinue |
            Select-Object -Last 32 | ForEach-Object { "$role $($_.Line)" }
    }
    throw
} finally {
    foreach ($p in $jobs.Values) { if (!$p.HasExited) { $p.Kill(); $p.WaitForExit() } }
    if ($identityService -and !$identityService.HasExited) { $identityService.Kill(); $identityService.WaitForExit() }
    if ($dir -and (Split-Path -Parent $dir) -eq $outputRoot -and (Split-Path -Leaf $dir) -match '^alpha-net-[a-f0-9]{32}$') {
        foreach ($private in 'service','host/Saved/Pryors','guest/Saved/Pryors') {
            $path=Join-Path $dir $private
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
        }
        if ($Money) { Write-Output "Money evidence $dir" }
        elseif ($Sales -or $Cargo) { Write-Output "Sale evidence $dir" }
        elseif ($KeepShots) { Get-ChildItem -LiteralPath $dir | Where-Object Extension -ne '.png' | Remove-Item -Recurse -Force }
        else { Remove-Item -LiteralPath $dir -Recurse -Force }
    }
    if ($held) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
