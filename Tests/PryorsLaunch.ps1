$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Output.ps1')
$fixture = Resolve-PryorsTestOutput ('pryors-launch ' + [guid]::NewGuid().ToString('N'))
$project = Join-Path $fixture 'Pryors.uproject'
$tools = Join-Path $fixture 'Tools'
$engine = Join-Path $fixture 'Engine local'
$launcher = Join-Path $tools 'Pryors.ps1'
$installer = Join-Path $tools 'Shortcuts.ps1'
$now = [datetime]::UtcNow

function Confirm([bool]$Condition, [string]$Message) {
    if (!$Condition) { throw $Message }
}

function New-FixtureFile([string]$Path, [string]$Content = '', [int]$AgeMinutes = 0) {
    $itemPath = Join-Path $fixture $Path
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $itemPath))
    Set-Content -LiteralPath $itemPath -Value $Content -Encoding Ascii
    (Get-Item -LiteralPath $itemPath).LastWriteTimeUtc = $now.AddMinutes(-$AgeMinutes)
}

try {
    [void][IO.Directory]::CreateDirectory($tools)
    foreach ($name in 'Bulk.py', 'EditorGate.ps1', 'Get-PryorsMaps.ps1', 'Confirm-PryorsEditor.ps1', 'Pryors.ps1', 'Shortcuts.ps1', 'Wait-PryorsModule.ps1', 'Invoke-PryorsEditor.ps1','Test-PryorsObjects.ps1') {
        Copy-Item -LiteralPath (Join-Path "$PSScriptRoot/../Tools" $name) -Destination $tools
    }
    New-FixtureFile 'Pryors.uproject' '{"EngineAssociation":"5.9"}'
    New-FixtureFile 'Content/Pryors/Maps/PortoGaia.umap'
    New-FixtureFile 'Content/Pryors/Maps/Menu.umap'
    New-FixtureFile 'Engine local/Engine/Binaries/Win64/UnrealEditor.exe'
    New-FixtureFile 'Engine local/Engine/Binaries/Win64/UnrealEditor-Win64-DebugGame.exe'
    New-FixtureFile 'Tools/GuildService.ps1' '# No service in this fixture.'
    New-FixtureFile 'vswhere.ps1' 'Write-Output "Fixture VS"'
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Pryors.dll' -AgeMinutes 30
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Pryors-selected-Win64-DebugGame.dll' -AgeMinutes 20
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Pryors-newer-Win64-DebugGame.dll'
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Win64-DebugGame.modules' `
        '{"Modules":{"Pryors":"UnrealEditor-Pryors-selected-Win64-DebugGame.dll"}}'
    New-FixtureFile 'Source/Pryors/Audio/PryorsSfx.cpp' -AgeMinutes 10
    New-FixtureFile 'Source/Pryors/UI/PryorsMenu.cpp' -AgeMinutes 40
    $objects='Intermediate/Build/Win64/x64/UnrealEditor/Development/Pryors'
    $header=Join-Path $fixture 'Source/Pryors/PryorsCar.h'
    New-FixtureFile 'Source/Pryors/PryorsCar.h' 'first layout' 25
    $inputs=@()
    foreach ($unit in 'PryorsCar','PryorsPlayableFleet') {
        New-FixtureFile "Source/Pryors/$unit.cpp" '' 25
        $deps=@{Data=@{Source=(Join-Path $fixture "Source/Pryors/$unit.cpp");Includes=@($header)}}
        New-FixtureFile "$objects/$unit.cpp.dep.json" ($deps | ConvertTo-Json -Depth 4)
        New-FixtureFile "$objects/$unit.cpp.obj" 'object' 20
        $inputs+='"'+(Join-Path $fixture "$objects/$unit.cpp.obj")+'"'
    }
    foreach ($suffix in '','-7493') {
        Set-Content -LiteralPath (Join-Path $fixture "$objects/UnrealEditor-Pryors$suffix.dll.rsp") -Value $inputs -Encoding Ascii
    }

    $shortcut = & $installer -EngineRoot $engine
    $shell = New-Object -ComObject WScript.Shell
    $link = $shell.CreateShortcut($shortcut.FullName)
    Confirm ($shortcut.Name -eq 'Play Pryors.lnk') 'Shortcut name differs.'
    Confirm ($link.TargetPath -eq (Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe')) 'Shortcut target differs.'
    Confirm ($link.WorkingDirectory -eq $fixture) 'Shortcut working directory differs.'
    Confirm ($link.Arguments -eq ('-NoProfile -ExecutionPolicy Bypass -File "{0}" Live -Menu -EngineRoot "{1}"' -f $launcher, $engine)) 'Shortcut arguments differ.'
    $shortcut = & $installer
    $link = $shell.CreateShortcut($shortcut.FullName)
    Confirm ($link.Arguments -eq ('-NoProfile -ExecutionPolicy Bypass -File "{0}" Live -Menu' -f $launcher)) 'Shortcut should autodetect the engine without an explicit root.'

    Confirm (!(Test-Path -LiteralPath "$tools/Shortcuts")) 'Technical shortcuts should be optional.'
    New-FixtureFile 'Content/Pryors/Maps/TestZone.umap'
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Pryors-7493.dll' -AgeMinutes 5
    New-FixtureFile 'Binaries/Win64/UnrealEditor.modules' '{"Modules":{"Pryors":"UnrealEditor-Pryors-7493.dll"}}'
    $all = @(& $installer -EngineRoot $engine -Technical)
    Confirm ($all.Count -eq 5 -and @(Get-ChildItem -LiteralPath "$tools/Shortcuts" -Filter '*.lnk').Count -eq 4) 'Wrong shortcut count.'
    Confirm (Test-Path -LiteralPath "$tools/Shortcuts/Pryors Wardrobe.lnk") 'Missing wardrobe shortcut.'
    $testzoneLink = $shell.CreateShortcut("$tools/Shortcuts/Pryors TestZone.lnk")
    Confirm ($testzoneLink.Arguments -like '*Live -TestZone -EngineRoot *') 'Wrong TestZone shortcut.'
    Confirm (@(Get-ChildItem -LiteralPath $fixture -Filter '*.lnk').Count -eq 1) 'Extra root shortcuts.'

    # Stub environment checks and the active local server. No Unreal executable is run.
    $runs = [Collections.Generic.List[object]]::new()
    function Join-Path($Path, $ChildPath) {
        if ($ChildPath -eq 'Microsoft Visual Studio/Installer/vswhere.exe') { return "$fixture\vswhere.ps1" }
        Microsoft.PowerShell.Management\Join-Path -Path $Path -ChildPath $ChildPath
    }
    function Get-ChildItem($LiteralPath, $Path, [switch]$Recurse, [switch]$File, $ErrorAction) {
        if ($Path -match '[\\/](?:Windows\.h|mscoree\.h)$') { return 'Fixture SDK' }
        Microsoft.PowerShell.Management\Get-ChildItem -LiteralPath $LiteralPath -Recurse:$Recurse -File:$File
    }
    function Get-CimInstance($ClassName, $Filter) {
        if ($Filter -match 'dotnet') {
            if ($buildState.Pending) {
                return [pscustomobject]@{ CommandLine = "dotnet UnrealBuildTool.dll PryorsEditor Win64 Development -Project=$($project.Replace('\','/'))" }
            }
            return
        }
        [pscustomobject]@{ CommandLine = "UnrealEditor-Cmd.exe `"$project`" /Game/Pryors/Maps/PortoGaia -server -port=7777" }
    }
    function Start-Process($FilePath, $ArgumentList, $WorkingDirectory, $WindowStyle, [switch]$PassThru) {
        $ArgumentList=$ArgumentList -join ' '
        Confirm (Test-Path -LiteralPath $FilePath -PathType Leaf) "Unexpected executable: $FilePath"
        $runs.Add(@{ FilePath = $FilePath; Arguments = $ArgumentList; WorkingDirectory = $WorkingDirectory })
        $proc=[pscustomobject]@{HasExited=$false;Modules=@();Polls=0}
        $proc | Add-Member ScriptMethod Refresh {
            $this.Polls++
            if ($this.Polls -gt 1) {
                $name=(Get-Content -Raw "$fixture/Binaries/Win64/UnrealEditor.modules" | ConvertFrom-Json).Modules.Pryors
                $this.Modules=@([pscustomobject]@{FileName=(Get-Item "$fixture/Binaries/Win64/$name").FullName})
            }
        }
        return $proc
    }

    $buildState=@{Pending=$false}
    function Start-Sleep($Seconds,$Milliseconds) {
        if ($Milliseconds) { $buildState.Polls++; return }
        Confirm ($buildState.Pending -and $runs.Count -eq 4) 'Unexpected wait or early launch.'
        $buildState.Pending=$false
        New-FixtureFile 'Binaries/Win64/UnrealEditor.modules' '{"Modules":{"Pryors":"UnrealEditor-Pryors.dll"}}'
    }
    New-FixtureFile 'Saved/LiveTestResolution.ini' '1920x1080'
    & $launcher Live -Menu -EngineRoot $engine -WarningVariable menuWarnings -WarningAction SilentlyContinue
    Confirm ($runs.Count -eq 1) 'Expected one Menu launch alongside the server.'
    $launch = $runs[0]
    Confirm ((Split-Path -Leaf $launch.FilePath) -eq 'UnrealEditor.exe') 'Expected Development.'
    Confirm ($launch.WorkingDirectory -eq $fixture) 'Wrong Unreal working directory.'
    $expected = '"{0}" /Game/Pryors/Maps/Menu -LiveCoding -ModelContextProtocolPort=18593 -game' -f $project
    Confirm ($launch.Arguments -eq $expected) "Unexpected Menu arguments: $($launch.Arguments)"

    & $launcher Live -Base -EngineRoot $engine -WarningAction SilentlyContinue
    Confirm ($runs.Count -eq 2 -and $runs[1].Arguments -match '/Menu\?game=/Script/Pryors\.PryorsHomeMode -LiveCoding -ModelContextProtocolPort=18590 -game') 'Base shortcut behaviour changed.'

    foreach ($invalid in @(@{ Action = 'Live'; Base = $true }, @{ Action = 'Live'; CityServer = $true }, @{ Action = 'Play' })) {
        $failure = $null
        try { & $launcher @invalid -Menu -EngineRoot $engine } catch { $failure = $_ }
        Confirm ($failure.Exception.Message -eq 'Use Live -Menu without another location.') 'Expected the Menu choice to be rejected.'
    }
    Confirm ($runs.Count -eq 2) 'An incompatible choice launched a process.'

    New-FixtureFile 'Source/Pryors/UI/PryorsMenu.cpp'
    & $launcher Live -Menu -EngineRoot $engine -WarningVariable staleWarnings -WarningAction SilentlyContinue
    Confirm ($runs.Count -eq 3 -and "$staleWarnings" -match 'existing module UnrealEditor-Pryors-7493\.dll') 'Busy sessions kept the last verified build from opening.'
    $runs.RemoveAt(2)
    $buildState.Polls--

    New-FixtureFile 'Source/Pryors/UI/PryorsMenu.cpp' -AgeMinutes 40
    Remove-Item -LiteralPath (Join-Path $fixture 'Content/Pryors/Maps/Menu.umap')
    $failure = $null
    try { & $launcher Live -Menu -EngineRoot $engine -WarningAction SilentlyContinue } catch { $failure = $_ }
    Confirm ($failure.Exception.Message -match '^Missing Menu\.umap' -and $runs.Count -eq 2) 'Expected the menu map to be required.'
    New-FixtureFile 'Content/Pryors/Maps/Menu.umap'
    New-FixtureFile 'Source/Pryors/Audio/PryorsSfx.cpp' -AgeMinutes 40
    & $launcher Live -TestZone -EngineRoot $engine
    Confirm ($runs[2].Arguments -match '/TestZone\?Admin\?Parque\?Profile=1\?Kit -LiveCoding -ModelContextProtocolPort=18592 -game -ResX=1920 -ResY=1080$') 'Wrong TestZone launch.'
    & $launcher Live -Wardrobe -EngineRoot $engine
    Confirm ($runs.Count -eq 4 -and $runs[3].Arguments -match '-PryorsWardrobe') 'Wrong wardrobe launch.'
    foreach ($run in $runs) {
        Confirm ($run.WorkingDirectory -eq $fixture -and $run.Arguments.StartsWith(('"{0}" ' -f $project))) 'Live must use the Play Pryors project.'
        Confirm ($run.Arguments -notmatch ' -UserDir| -SaveToUserDir|\?PryorsName=| -NoPryorsBooking| -ini:| -GameUserSettingsINI=') 'Live must inherit the player profile.'
        Confirm ((Split-Path -Leaf $run.FilePath) -eq 'UnrealEditor.exe' -and $run.Arguments -notmatch ' -debug') 'Expected only Development launches.'
    }
    New-FixtureFile 'Binaries/Win64/UnrealEditor.modules' '{"Modules":{"Pryors":"UnrealEditor-Pryors-newer-Win64-DebugGame.dll"}}'
    $failure = $null
    try { & $launcher Live -Menu -EngineRoot $engine } catch { $failure = $_ }
    Confirm ($runs.Count -eq 4 -and $failure.Exception.Message -match 'requires Development') 'DebugGame manifest was not blocked.'
    New-FixtureFile 'Binaries/Win64/UnrealEditor-Pryors.dll' 'ready'
    $manifest=Join-Path $fixture 'Binaries/Win64/UnrealEditor.modules'
    Remove-Item -LiteralPath $manifest
    foreach ($invalid in $null,'{','{}','{"Modules":{"Pryors":"UnrealEditor-Pryors-123.dll"}}') {
        if ($invalid) { New-FixtureFile 'Binaries/Win64/UnrealEditor.modules' $invalid }
        $failure=$null
        try { & $launcher Live -Menu -EngineRoot $engine } catch { $failure=$_ }
        Confirm ($runs.Count -eq 4 -and $failure.Exception.Message -match 'needs a rebuild') 'Invalid module allowed a launch.'
    }
    Remove-Item -LiteralPath $manifest
    $buildState.Pending=$true
    & $launcher Live -Menu -EngineRoot $engine
    Confirm (!$buildState.Pending -and $runs.Count -eq 5) 'Launch did not resume after compilation.'
    Confirm ($buildState.Polls -eq 5) 'Did not wait for each process to load its module.'
    # Reproduce a relink where Car.cpp picked up the new layout but Fleet.cpp did not.
    New-FixtureFile 'Source/Pryors/PryorsCar.h' 'new layout' 15
    New-FixtureFile "$objects/PryorsCar.cpp.obj" 'updated' 10
    $failure=$null
    try { & (Join-Path $tools 'Wait-PryorsModule.ps1') } catch { $failure=$_ }
    Confirm ($failure.Exception.Message -match 'PryorsPlayableFleet.cpp.obj predates') 'Mixed class layouts passed validation.'
    New-FixtureFile "$objects/PryorsPlayableFleet.cpp.obj" 'updated' 10
    $null=& (Join-Path $tools 'Wait-PryorsModule.ps1')
    $resolver=Join-Path $tools 'Get-PryorsMaps.ps1'
    $section='[/Script/UnrealEd.ProjectPackagingSettings]'
    $row='+MapsToCook=(FilePath="/Game/Pryors/Maps/Menu")'
    New-FixtureFile 'Content/Pryors/Maps/Marina.umap'
    New-FixtureFile 'Config/DefaultGame.ini' "$section`n$row"
    Confirm ((& $resolver -Root $fixture) -eq '/Game/Pryors/Maps/Menu') 'Resolver did not use the project INI.'
    foreach ($invalid in '',"$row`n$row",$row.Replace('Menu','Missing'),$row.Replace('Menu','Marina'),'!MapsToCook=ClearArray',$row.Replace('Menu','../Menu')) {
        New-FixtureFile 'Config/DefaultGame.ini' "$section`n$invalid"
        $failure=$null
        try { & $resolver -Root $fixture } catch { $failure=$_ }
        Confirm ($null -ne $failure) "Invalid map row accepted: $invalid"
    }
    # Exercise the actual launcher branch against an isolated queue stand-in.
    New-FixtureFile 'Content/Pryors/Effects/NS_Ricochet.uasset'
    New-FixtureFile 'Tools/Build.ps1' 'param($Project,$EngineRoot)
if ($Project -ne (Join-Path (Split-Path -Parent $PSScriptRoot) "Pryors.uproject")) { throw "Wrong project" }
Set-Content (Join-Path $PSScriptRoot "queue-called") $EngineRoot
exit 0'
    & $launcher Build -EngineRoot $engine
    Confirm ((Get-Content "$tools/queue-called") -eq $engine) 'Build missed the shared queue.'
    New-FixtureFile 'Tools/Build.ps1' 'exit 32'
    $failure=$null
    try { & $launcher Build -EngineRoot $engine } catch { $failure=$_ }
    Confirm ($failure.Exception.Message -match 'queue failed: 32') 'Queue failure was accepted.'
    # BuildQueue.ps1 covers concurrent builds, dependency retry and recovery.
    New-FixtureFile 'Intermediate/PryorsEditor.pending' 'failed'
    $failure=$null
    try { & (Join-Path $tools 'Wait-PryorsModule.ps1') } catch { $failure=$_ }
    Confirm ($failure.Exception.Message -match 'Unverified') 'Failed build left an eligible DLL.'
    Remove-Item -LiteralPath "$fixture/Intermediate/PryorsEditor.pending"
    $null=& (Join-Path $tools 'Wait-PryorsModule.ps1')
    Write-Output 'Pryors launcher PASS'
} finally {
    $resolved = (Resolve-Path -LiteralPath $fixture).ProviderPath
    $output = (Resolve-Path -LiteralPath "$PSScriptRoot/../output").ProviderPath
    if ((Split-Path -Parent $resolved) -eq $output) { Remove-Item -LiteralPath $resolved -Recurse -Force }
}
