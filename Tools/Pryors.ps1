[CmdletBinding()]
param(
    [ValidateSet('Check','Build','Map','Play','Test','Editor','Live','Balcony','Solo','Host','Join','Pair','Package')]
    [string]$Action='Check',
    [string]$EngineRoot=$env:UE_ROOT,
    [string]$Address='127.0.0.1',
    [ValidateRange(1,65535)][int]$Port=7777,
    [ValidatePattern('^[a-zA-Z0-9_-]{1,10}$')][string]$Nickname,
    [switch]$Menu,
    [switch]$TestZone,
    [switch]$CornerMarket,
    [switch]$Electronics,
    [switch]$Pharmacy,
    [switch]$PurpleJeweller,
    [switch]$PurpleHouse,
    [switch]$HouseY,
    [switch]$CedarEstate,
    [switch]$LegendaryHouse,
    [switch]$CollectorHouse,
    [switch]$LegendaryJeweller,
    [switch]$DriveRamps,
    [switch]$CarryLayers,
    [switch]$Auroch,
    [switch]$BikePair,
    [switch]$DoorLineup,
    [switch]$Training,
    [switch]$Base,
    [switch]$CityServer,
    [switch]$Online,
    [switch]$Wardrobe,
    [switch]$FromSource,
    [switch]$Alpha,
    [switch]$LowMem,
    [ValidateSet('Rules','Smoke','Game','Network','All')][string]$Suite='Smoke'
)
$ErrorActionPreference='Stop'
if ($HouseY -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleHouse -or $PurpleJeweller -or $LegendaryHouse -or $LegendaryJeweller -or $CornerMarket -or $Electronics -or $Pharmacy -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $CityServer -or $PSBoundParameters.ContainsKey('CedarEstate'))) {
    throw 'Use Live -TestZone -HouseY on its own.'
}
if ($CedarEstate -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $PurpleHouse -or $LegendaryHouse -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $CityServer -or $CornerMarket -or $Pharmacy -or $Electronics -or $Menu -or $Base -or $PSBoundParameters.ContainsKey('HouseY'))) {
    throw 'Use Live -TestZone -CedarEstate on its own.'
}
if ($CollectorHouse -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $PurpleHouse -or $LegendaryJeweller -or $LegendaryHouse -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $CityServer -or $HouseY -or $CedarEstate -or $Pharmacy -or $CornerMarket -or $Electronics -or $Menu -or $Base)) {
    throw 'Use Live -TestZone -CollectorHouse on its own.'
}
if ($LegendaryHouse -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $PurpleHouse -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $CityServer)) {
    throw 'Use Live -TestZone -LegendaryHouse on its own.'
}
if ($CornerMarket -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $Pharmacy -or $Electronics -or $PurpleJeweller -or $PurpleHouse -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $PSBoundParameters.ContainsKey('LegendaryHouse'))) {
    throw 'Use Live -TestZone -CornerMarket on its own.'
}
if ($Pharmacy -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $PurpleHouse -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $PSBoundParameters.ContainsKey('LegendaryHouse'))) {
    throw 'Use Live -TestZone -Pharmacy on its own.'
}
if ($PurpleHouse -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup)) {
    throw 'Use Live -TestZone -PurpleHouse on its own.'
}
if ($LegendaryJeweller -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $PurpleJeweller -or $CarryLayers)) {
    throw 'Use Live -TestZone -LegendaryJeweller on its own.'
}
if ($PurpleJeweller -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $PSBoundParameters.ContainsKey('LegendaryHouse') -or $PSBoundParameters.ContainsKey('CornerMarket'))) {
    throw 'Use Live -TestZone -PurpleJeweller on its own.'
}
if ($Electronics -and ($Action -ne 'Live' -or !$TestZone -or $Training -or $Pharmacy -or $PurpleJeweller -or $PurpleHouse -or $LegendaryJeweller -or $CarryLayers -or $BikePair -or $DriveRamps -or $DoorLineup -or $Auroch -or $PSBoundParameters.ContainsKey('LegendaryHouse') -or $PSBoundParameters.ContainsKey('CornerMarket'))) {
    throw 'Use Live -TestZone -Electronics on its own.'
}
if ($CarryLayers -and ($Action -ne 'Live' -or !$TestZone -or $Training)) {
    throw 'Use Live -TestZone -CarryLayers.'
}
$root=Split-Path -Parent $PSScriptRoot
$project=Join-Path $root 'Pryors.uproject'
$modes='Play','Solo','Pair','Host','Join'
$portable=Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Pryors/Binaries/Win64/Pryors.exe')
$legacyTestZone=$Training -or $Action -eq 'Balcony'
if ($legacyTestZone) {
    if ($Action -notin 'Balcony','Live','Solo' -or $Menu -or $Base -or $Wardrobe -or $CityServer) { throw 'Use Live -TestZone on its own.' }
    if ($portable) { $Action='Solo' }
    else { $Action='Live'; $TestZone=$true; $FromSource=$false }
}
if ($Online -and ($Action -ne 'Live' -or !($CityServer -or $Menu -or $Base))) { throw 'Use -Online with Live -CityServer, -Menu or -Base.' }
if ($Alpha -and $Action -notin 'Host','Join','Pair') { throw 'Use -Alpha with Host, Join or Pair.' }
if ($portable) {
    if ($Action -notin $modes -or $FromSource) { throw 'Use Play, Solo, Host, Join or Pair.' }
    $root=$PSScriptRoot
    $windows=$root
} else {
    $version=(Get-Content -Raw -Encoding utf8 -LiteralPath $project | ConvertFrom-Json).EngineAssociation
    $dest=Join-Path $root 'Builds/Pryors'
    $windows=Join-Path $dest 'Windows'
}
$testzoneTravel='/Game/Pryors/Maps/TestZone?Admin?Parque?Profile=1?Kit'
if ($TestZone -and !$portable) {
    if (!(Test-Path -LiteralPath (Join-Path $root 'Content/Pryors/Maps/TestZone.umap'))) { throw 'Missing TestZone.umap.' }
    $localEngine=Join-Path $HOME "Epic Games/UE_$version"
    if (!$EngineRoot -and (Test-Path "$localEngine/Engine/Binaries/Win64/UnrealEditor.exe")) { $EngineRoot=$localEngine }
}
$map=Join-Path $root 'Content/Pryors/Maps/PortoGaia.umap'
$game=Join-Path $windows 'Pryors/Binaries/Win64/Pryors.exe'
if ($FromSource -and $Action -notin $modes) { throw 'FromSource requires a game mode.' }
if ($TestZone -and ($Action -ne 'Live' -or $Menu -or $Base -or $Wardrobe -or $CityServer)) { throw 'Use Live -TestZone on its own.' }
if ($Menu -and ($Action -ne 'Live' -or $Base -or $CityServer -or $Wardrobe)) { throw 'Use Live -Menu without another location.' }
if (($Base -or $CityServer) -and ($Action -ne 'Live' -or $Wardrobe -or ($Base -and $CityServer))) { throw 'Use Live -Base or Live -CityServer.' }
if ($Wardrobe -and ($Action -ne 'Live')) { throw 'Wardrobe requires Live without another location.' }
if ($PSBoundParameters.ContainsKey('Suite') -and $Action -ne 'Test') { throw 'Suite requires Test.' }
if ($Action -eq 'Test') {
    if (!$PSBoundParameters.ContainsKey('Port')) { $Port=17847 }
    & (Join-Path $PSScriptRoot 'Test-Pryors.ps1') -Executable $game -Suite $Suite -Port $Port
    return
}
$usePackage=($Action -in $modes) -and !$FromSource
if ($usePackage -and !(Test-Path -LiteralPath $game)) {
    throw 'Missing Windows build. Run .\Tools\Pryors.ps1 Package or use -FromSource for development.'
}
if ($Action -eq 'Package' -and (Get-Process -Name Pryors -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $game })) {
    throw 'Close the running Pryors build before packaging.'
}
if (!$usePackage) {
    if (-not $EngineRoot) {
        $location=Get-ItemProperty -LiteralPath "HKLM:/SOFTWARE/EpicGames/Unreal Engine/$version" -ErrorAction SilentlyContinue
        $EngineRoot=$location.InstalledDirectory
        if (!$EngineRoot) {
            $EngineRoot=Get-ItemPropertyValue -LiteralPath 'HKCU:/Software/Epic Games/Unreal Engine/Builds' -Name $version -ErrorAction SilentlyContinue
        }
        if (-not $EngineRoot) { $EngineRoot=Join-Path $env:ProgramFiles "Epic Games/UE_$version" }
    }
    $editor=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor.exe'
    $uat=Join-Path $EngineRoot 'Engine/Build/BatchFiles/RunUAT.bat'
    $vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    $vs=if(Test-Path -LiteralPath $vswhere) { & $vswhere -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -latest -property installationPath }
    if (!$vs -and (Test-Path -LiteralPath $vswhere)) {
        # Some Build Tools installations omit the component registration.
        $vs = & $vswhere -products '*' -all -property installationPath |
            Where-Object { Test-Path -Path (Join-Path $_ 'VC/Tools/MSVC/*/bin/Hostx64/x64/cl.exe') } |
            Select-Object -First 1
    }
    $sdk=Get-ChildItem -Path "${env:ProgramFiles(x86)}\Windows Kits\10\Include\*\um\Windows.h" -ErrorAction SilentlyContinue
    $framework=Get-ChildItem -Path "${env:ProgramFiles(x86)}\Windows Kits\NETFXSDK\*\Include\um\mscoree.h" -ErrorAction SilentlyContinue
    if ($Action -eq 'Check') {
        [PSCustomObject]@{Version=$version;Editor=(Test-Path -LiteralPath $editor);MSVC=[bool]$vs;WindowsSDK=[bool]$sdk;FrameworkSDK=[bool]$framework;Map=(Test-Path -LiteralPath $map);Package=(Test-Path -LiteralPath $game);Root=$EngineRoot}
        return
    }
    if (!(Test-Path -LiteralPath $editor)) { throw "Unreal Engine $version missing at $EngineRoot. Use -EngineRoot to override." }
    if (!$vs -or !$sdk) { throw 'MSVC x64 and Windows SDK required.' }
    if (!$framework) { throw 'The Unreal Editor build requires the .NET Framework SDK (4.8 recommended).' }
}
function Build-PryorsEditor {
    $build=Join-Path $EngineRoot "Engine/Build/BatchFiles/Build.bat"
    $buildArgs=@('PryorsEditor','Win64','Development',"-Project=$project",'-WaitMutex','-NoHotReloadFromIDE')
    if ($Action -in 'Build','Package' -and (Get-Process UnrealEditor,UnrealEditor-Cmd -ErrorAction SilentlyContinue)) {
        # A regular build can also try to delete hot-reload DLLs held by live sessions.
        do { $suffix=Get-Random -Minimum 1000 -Maximum 9999 }
        while (Test-Path "$root/Binaries/Win64/UnrealEditor-Pryors-$suffix.dll")
        $buildArgs+="-ModuleWithSuffix=Pryors,$suffix"
    }
    & $editorRunner -Build -FilePath $build -ArgumentList $buildArgs
    # The Niagara template stays in the developer's engine installation.
    $effect=Join-Path $root 'Content/Pryors/Effects/NS_Ricochet.uasset'
    if (!(Test-Path -LiteralPath $effect)) {
        $commandlet=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
        $script=Join-Path $PSScriptRoot 'effects.py'
        $opts='"'+$project+'" -run=pythonscript -script="'+$script+'" -NullRHI -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics'
        $run=& $editorRunner -FilePath $commandlet -ArgumentList $opts -Wait
        if ($run.ExitCode -ne 0 -or !(Test-Path -LiteralPath $effect)) {
            throw 'Niagara setup failed. See Saved/Logs/Pryors.log.'
        }
    }
}
function New-PryorsMap {
    $script=Join-Path $PSScriptRoot 'build_porto_gaia.py'
    $commandlet=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    foreach ($city in 'PortoGaia','Marina') {
        $level=Join-Path $root "Content/Pryors/Maps/$city.umap"
        $log=Join-Path $root "Saved/Logs/Build-$city.log"
        if (Test-Path -LiteralPath $log) { Remove-Item -LiteralPath $log }
        $opts='"' + $project + '" -ExecutePythonScript="' + $script + '" -Cidade=' + $city + ' -abslog="' + $log + '" -NullRHI -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics'
        $process=& $editorRunner -FilePath $commandlet -ArgumentList $opts
        $process.WaitForExit()
        if (!(Select-String -LiteralPath $log -Pattern 'PG_PRONTO' -Quiet) -or !(Test-Path -LiteralPath $level)) {
            throw "Map generation failed for $city. See $log."
        }
    }
}
function Start-PryorsGame([string]$Travel,[int]$Left) {
    $app=if($usePackage){$game}else{$editor}
    $prefix=if($usePackage){''}else{'"' + $project + '" '}
    $opts=$prefix + $Travel + ' -game -nosplash -NoSteam'
    if ($LowMem) { $opts+=' -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384' }
    # Two windows side by side. Every other launch follows the window chosen in Definições.
    if ($Action -eq 'Pair') { $opts+=' -windowed -ResX=900 -ResY=600 -WinX=' + $Left + ' -WinY=70' }
    if (!$usePackage) { return & $editorRunner -FilePath $app -ArgumentList $opts -WindowStyle Normal }
    Start-Process -FilePath $app -ArgumentList $opts -WorkingDirectory $root -PassThru -WindowStyle Normal
}
if($Action -eq 'Join' -and $Address -notmatch '^[a-zA-Z0-9.-]+(:[0-9]{1,5})?$'){throw 'Invalid host.'}
if ($Action -eq 'Join') {
    if ($Address -notmatch ':') { $Address+=":$Port" }
    else {
        $embeddedPort=[int]($Address.Split(':')[1])
        if ($embeddedPort -lt 1 -or $embeddedPort -gt 65535) { throw 'Invalid port.' }
    }
}
if ($Action -in 'Pair','Host' -and (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue)) {
    throw "UDP $Port is in use."
}
$nameOption=if ($Nickname) { "?PryorsName=$Nickname" } else { '' }
# An Alpha-Tester room is a listen game in the TestZone that equips everyone.
$room=if ($Alpha) { '/Game/Pryors/Maps/TestZone?listen?Alpha?MaxPlayers=4' } else { '/Game/Pryors/Maps/PortoGaia?listen' }
$joinOption=if ($Alpha) { '?Alpha' } else { '' }
$checkModule=Join-Path $PSScriptRoot 'Wait-PryorsModule.ps1'
$editorRunner=Join-Path $PSScriptRoot 'Invoke-PryorsEditor.ps1'
# The menu's guild page needs its local service (Docs/Guilds.md). The packaged copy has none.
if (!$portable -and !$CityServer -and $Action -in 'Live','Play','Solo','Host','Join','Pair') {
    & (Join-Path $PSScriptRoot 'GuildService.ps1')
}
if ($Action -eq 'Live') {
    if (!($TestZone -or $Menu -or $Base -or $CityServer -or $Wardrobe)) {
        $Menu=$true
    }
    # A packaged build does not refresh the editor DLL. Rebuild only when stale.
    $module=& $checkModule -AllowMissing
    # Always launch the Development module built by Build-PryorsEditor.
    $newer=Get-ChildItem -LiteralPath (Join-Path $root 'Source') -Recurse -File |
        Where-Object { $_.Extension -in '.cpp','.h','.inl','.cs' -and (!$module -or $_.LastWriteTimeUtc -gt $module.LastWriteTimeUtc) } |
        Select-Object -First 1
    if (!$module -or $newer) {
        $active=Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%.exe'" |
            Where-Object { $_.CommandLine -like "*$project*" }
        # Other sessions may be testing or still editing. That never keeps the player out of the last verified build.
        $busy=[bool]$active
        if ($module -and !$busy) {
            $null=& python (Join-Path $PSScriptRoot 'Bulk.py') check --root $root --pid $PID
            $busy=$LASTEXITCODE -ne 0
        }
        if ($module -and $busy) {
            Write-Warning "Opening with the existing module $($module.Name) ($($module.LastWriteTime)). Newer source changes are not compiled."
        } elseif ($active) {
            throw 'Pryors Live needs a rebuild. Close the active session before relaunching.'
        } else {
            Build-PryorsEditor
            $null=& $checkModule
        }
    }
    if (!$TestZone -and !(Test-Path -LiteralPath $map)) { New-PryorsMap }
    if (($TestZone -or $Menu -or $Base -or $Wardrobe) -and !(Test-Path -LiteralPath (Join-Path $root 'Content/Pryors/Maps/Menu.umap'))) {
        throw 'Missing Menu.umap. Restore the gallery map before starting Live.'
    }
    $options='"' + $project + '" '
    if ($CityServer) {
        if (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { throw "UDP $Port is in use." }
        $serverPath=Join-Path $EngineRoot "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
        $options+="/Game/Pryors/Maps/PortoGaia -server -port=$Port -MULTIHOME=127.0.0.1 -nullrhi -NoSound -NoLiveCoding -NoSteam -unattended -NoAnalytics -ModelContextProtocolPort=18591"
        if ($Online) {
            # Progress kept by the service (Docs/Progress-Server.md). The key goes by file, never on the command line.
            & (Join-Path $PSScriptRoot 'GuildService.ps1')
            $matchKey=Join-Path $root 'Saved/GuildService/match-city-local.key'
            if (!(Test-Path -LiteralPath $matchKey)) {
                & node (Join-Path $root 'Services/Guilds/local/match-key.mjs') city-local
                if ($LASTEXITCODE -or !(Test-Path -LiteralPath $matchKey)) { throw 'Could not create the match key.' }
            }
            $options+=' -PryorsMatchKey="' + $matchKey + '"' + " -PryorsAddress=127.0.0.1:$Port"
        }
        $city=& $editorRunner -FilePath $serverPath -ArgumentList $options
        Write-Output "Porto/Gaia local 127.0.0.1:$Port   PID $($city.Id)"
        return
    } elseif ($TestZone) {
        $testzoneMcp=if ($CarryLayers) { 18596 } else { 18592 }
        if ($PurpleJeweller) {
            $testzoneMcp=18683
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($LegendaryJeweller) {
            $testzoneMcp=18642
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($PurpleHouse) { $testzoneMcp=18644 }
        if ($HouseY) {
            $testzoneMcp=18657
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($CedarEstate) {
            $testzoneMcp=18664
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($LegendaryHouse) { $testzoneMcp=18645 }
        if ($CollectorHouse) {
            $testzoneMcp=18668
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($Pharmacy) { $testzoneMcp=18647 }
        if ($Electronics) {
            $testzoneMcp=18649
            # The standard kit menu starts a vehicle draw and moves the visitor to the car park.
            $testzoneTravel=$testzoneTravel.Replace('?Kit','')
        }
        if ($CornerMarket) { $testzoneMcp=18650 }
        $options+="$testzoneTravel$nameOption -LiveCoding -ModelContextProtocolPort=$testzoneMcp"
        if ($PurpleHouse) { $options+=' -PurpleHouseReview' }
        if ($HouseY) { $options+=' -HouseYReview' }
        if ($CedarEstate) { $options+=' -CedarEstateReview' }
        if ($LegendaryHouse) { $options+=' -WatchmakerReview' }
        if ($CollectorHouse) { $options+=' -CollectorReview' }
        if ($Pharmacy) { $options+=' -PharmacyReview' }
        if ($Electronics) { $options+=' -ElectronicsReview' }
        if ($CornerMarket) { $options+=' -CornerMarketReview' }
        if ($PurpleJeweller) { $options+=' -PurpleJewellerReview' }
        if ($LegendaryJeweller) { $options+=' -LegendaryJewellerReview' }
        if ($CarryLayers) { $options+=' -CarryLayers' }
        if ($Auroch) { $options+=" -TestAuroch" }
        if ($DriveRamps) { $options+=' -ExecCmds="Pryors.DriveRamps"' }
        elseif ($BikePair) { $options+=' -BikePair -ExecCmds="Pryors.DoorLineup"' }
        elseif ($DoorLineup) { $options+=' -DoorLineup -ExecCmds="Pryors.DoorLineup"' }
    } elseif ($Menu) {
        $options+='/Game/Pryors/Maps/Menu -LiveCoding -ModelContextProtocolPort=18593'
    } elseif ($Base) {
        $options+='/Game/Pryors/Maps/Menu?game=/Script/Pryors.PryorsHomeMode -LiveCoding -ModelContextProtocolPort=18590'
    } elseif ($Wardrobe) {
        $options+='/Game/Pryors/Maps/Menu -LiveCoding -PryorsWardrobe -ModelContextProtocolPort=18378'
    } else {
        $options+='/Game/Pryors/Maps/PortoGaia -LiveCoding -ModelContextProtocolPort=18487'
    }
    if ($Online) { $options+=' -PryorsOnline' }
    $options+=' -game'
    # Direct test windows share Play Pryors's Saved profile. Only override the local test size.
    $sizeFile=Join-Path $root 'Saved/LiveTestResolution.ini'
    if (!$Menu -and (Test-Path -LiteralPath $sizeFile -PathType Leaf)) {
        $size=(Get-Content -LiteralPath $sizeFile -Raw).Trim()
        if ($size -notmatch '^([1-9][0-9]{2,4})x([1-9][0-9]{2,4})$') { throw 'Expected WIDTHxHEIGHT in Saved/LiveTestResolution.ini.' }
        $options+=" -ResX=$($Matches[1]) -ResY=$($Matches[2])"
    }
    if ($LowMem) { $options+=' -ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384' }
    # Verify the final command and manifest after any rebuild, including Live Coding suffixes.
    $liveModule=(& $checkModule).Name
    if ((Split-Path -Leaf $editor) -ne 'UnrealEditor.exe' -or
        $options -match '(?:^|\s)-debug(?:game)?(?:\s|$)' -or $liveModule -match 'DebugGame') {
        throw 'Pryors Live requires Development. DebugGame launch blocked.'
    }
    $null=& $editorRunner -FilePath $editor -ArgumentList $options -WindowStyle Normal
    return
}
if (!$usePackage) { Build-PryorsEditor }
if ($Action -eq 'Build') { return }
if (!$usePackage -and ($Action -eq 'Map' -or !(Test-Path -LiteralPath $map))) { New-PryorsMap }
$gallery=Join-Path $root 'Content/Pryors/Maps/Menu.umap'
if (!$usePackage -and $Action -in 'Play','Package' -and !(Test-Path -LiteralPath $gallery)) {
    $generator=Join-Path $PSScriptRoot 'build_gallery.py'
    $commandlet=Join-Path $EngineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
    $opts='"'+$project+'" -run=pythonscript -script="'+$generator+'" -NullRHI -unattended -nosplash -nop4 -NoSound -NoLiveCoding -NoAnalytics'
    $run=& $editorRunner -FilePath $commandlet -ArgumentList $opts -Wait
    if ($run.ExitCode -ne 0 -or !(Test-Path -LiteralPath $gallery)) { throw 'Gallery generation failed.' }
}
switch ($Action) {
    'Play' { Start-PryorsGame '/Game/Pryors/Maps/Menu' 10 }
    'Editor' { $null=& $editorRunner -FilePath $editor -ArgumentList ('"' + $project + '"') -WindowStyle Normal }
    'Solo' { if ($legacyTestZone) { Start-PryorsGame "$testzoneTravel$nameOption" 10 } else { Start-PryorsGame "/Game/Pryors/Maps/PortoGaia$nameOption" 10 } }
    'Host' { Start-PryorsGame "$room$nameOption -port=$Port" 10 }
    'Join' { Start-PryorsGame "$Address$joinOption$nameOption" 930 }
    'Pair' {
        $server=Start-PryorsGame "$room$nameOption -port=$Port -MULTIHOME=127.0.0.1" 10
        $ready=$false
        for ($i=0; $i -lt 180; $i++) {
            Start-Sleep -Seconds 1
            if ($server.HasExited) { throw 'Local server stopped during startup.' }
            if (Get-NetUDPEndpoint -LocalPort $Port -OwningProcess $server.Id -ErrorAction SilentlyContinue) { $ready=$true;break }
        }
        if (!$ready) { throw "No server on UDP $Port. Check the host log and use Join once ready." }
        Start-PryorsGame "127.0.0.1:$Port$joinOption" 930
    }
    'Package' {
        # Build-PryorsEditor has just run. A second editor build would fail with a Live window open.
        & $uat -WaitForUATMutex BuildCookRun "-project=$project" -nop4 -platform=Win64 -clientconfig=Development "-ubtargs=-WaitMutex" -build -skipbuildeditor -cook -map=/Game/Pryors/Maps/PortoGaia+/Game/Pryors/Maps/Menu+/Game/Pryors/Maps/MenuBasement+/Game/Pryors/Maps/TestZone -stage -pak -archive "-archivedirectory=$dest" -unattended -utf8output
        if($LASTEXITCODE) { throw "RunUAT: $LASTEXITCODE" }
        if (!(Test-Path -LiteralPath $game)) { throw "Missing $game after packaging." }
        Copy-Item -LiteralPath $PSCommandPath -Destination (Join-Path $dest 'Windows/Pryors.ps1')
        Copy-Item -LiteralPath (Join-Path $root 'Docs/Team.md') -Destination (Join-Path $dest 'Windows/Team.md')
    }
}
