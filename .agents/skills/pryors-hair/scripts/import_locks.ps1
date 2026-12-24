# Imports one cut made of locks and photographs it. Run from the project root:
#   powershell -NoProfile -File .agents/skills/pryors-hair/scripts/import_locks.ps1 -Name HushSwept -Fbx output/<work> -Body /Game/Pryors/People/Street/SK_Model_M
# Without -Install the mesh goes to a trial folder and the game keeps its own. It waits for the game and any build to end, up to -WaitMinutes.
param([Parameter(Mandatory)][string]$Name,[Parameter(Mandatory)][string]$Fbx,[string]$Body='',[string]$Colour='.27,.293,.32',[string]$Scalp='',[string]$Cards='',[string]$Screens='1,.10,.04,.015',[switch]$Install,[int]$WaitMinutes=60)
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
if(!(Test-Path "$root/Pryors.uproject")){throw 'run it from the project root'}
$hair="$root/Content/Pryors/People/Street/Hair"
$fbxPath=(Resolve-Path $Fbx).Path
foreach($s in '','_1','_2','_3'){if(!(Test-Path "$fbxPath/SM_$Name$s.fbx")){throw "missing SM_$Name$s.fbx"}}
function Test-Free{
    if(Get-Process UnrealEditor,cl,link -ErrorAction SilentlyContinue){return $false}
    foreach($f in Get-ChildItem $hair -Filter *.uasset){try{([IO.File]::Open($f.FullName,'Open','ReadWrite','None')).Close()}catch{return $false}}
    return $true
}
foreach($p in $Body,$Scalp){if($p -and $p -notlike '/Game/*'){throw "'$p' is not a /Game path. From Git Bash set MSYS_NO_PATHCONV=1"}}
$end=(Get-Date).AddMinutes($WaitMinutes)
while(!(Test-Free)){if((Get-Date) -gt $end){throw 'the game or a build is still open'};Start-Sleep 5}
$dest=if($Install){'/Game/Pryors/People/Street/Hair'}else{'/Game/Pryors/People/Street/LocksTrial'}
$file=if($Install){"$hair/SM_$Name.uasset"}else{"$root/Content/Pryors/People/Street/LocksTrial/SM_$Name.uasset"}
if($Install -and (Test-Path $file)){New-Item -ItemType Directory -Force "$fbxPath/before" | Out-Null;Copy-Item $file "$fbxPath/before/SM_$Name-$(Get-Date -Format yyyyMMdd-HHmmss).uasset"}
$env:LOCKS_FBX=$fbxPath;$env:LOCKS_NAME=$Name;$env:LOCKS_DEST=$dest;$env:LOCKS_BODY=$Body;$env:LOCKS_COLOUR=$Colour;$env:LOCKS_SCALP=$Scalp;$env:LOCKS_CARDS=$Cards;$env:LOCKS_SCREENS=$Screens;$env:LOCKS_OUT="$fbxPath/photos"
$engine=(Get-ItemProperty 'HKLM:/SOFTWARE/EpicGames/Unreal Engine/5.9').InstalledDirectory
$log="$fbxPath/import-$Name.log"
$start=Get-Date
$opts=@("$root/Pryors.uproject",'-unattended','-nosplash','-nop4','-NoSound','-NoLiveCoding','-NoAnalytics','-multiprocess',"-abslog=$log",'-RenderOffscreen','-ini:Engine:[SystemSettings]:r.Streaming.PoolSize=384','-AllowCommandletRendering','-NoTextureStreaming','-dpcvars=Editor.AsyncTextureCompilation=0,Editor.AsyncAssetCompilation=0,Editor.AsyncSkinnedAssetCompilation=0','-run=pythonscript',"-script=$($PSScriptRoot -replace '\\','/')/import_locks.py")
$p=& "$root/Tools/Invoke-PryorsEditor.ps1" -FilePath "$engine/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" -ArgumentList $opts -WindowStyle Hidden
if(!$p.WaitForExit(420000)){$p.Kill();throw 'Unreal took more than seven minutes'}
Select-String -Path $log -Pattern 'LOCKS_IMPORTED|LogPython: Error|not saved' | Select-Object -Last 12 | ForEach-Object Line
# A run that dies half way leaves the old file and no error, so the file and the last line are the only proof
$done=(Select-String -Path $log -Pattern 'LOCKS_IMPORTED done' -Quiet) -and !(Select-String -Path $log -Pattern 'LogPython: Error|not saved' -Quiet)
if(!$done -or !(Test-Path $file) -or (Get-Item $file).LastWriteTime -lt $start){Write-Output 'FAILED: nothing usable was saved';exit 1}
Write-Output "SAVED $file"
