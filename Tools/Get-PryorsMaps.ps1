param([Parameter(Mandatory)][string]$Root)
$ErrorActionPreference='Stop'
$Root=(Get-Item -LiteralPath $Root).FullName
$ini=Join-Path $Root 'Config/DefaultGame.ini'
$maps=@()
foreach ($directory in 'Config','Platforms') {
    $folder=Join-Path $Root $directory
    if (!(Test-Path -LiteralPath $folder)) { continue }
    foreach ($file in Microsoft.PowerShell.Management\Get-ChildItem -LiteralPath $folder -Filter '*.ini' -Recurse -File) {
        $active=$false
        foreach ($raw in [IO.File]::ReadAllLines($file.FullName)) {
            $line=($raw -split ';',2)[0].Trim()
            if ($line.StartsWith('[')) { $active=$line -eq '[/Script/UnrealEd.ProjectPackagingSettings]' }
            if (!$active -or $line -notmatch '^[+.!-]?\s*MapsToCook\b') { continue }
            if ($file.FullName -ne $ini -or $line -cnotmatch '^\+MapsToCook\s*=\s*\(\s*FilePath\s*=\s*"(/Game/Pryors/Maps/[A-Za-z0-9_]+)"\s*\)$') {
                throw "Unsupported map entry in $file - $line"
            }
            $path=$Matches[1]
            $level=Join-Path $Root ('Content/'+$path.Substring(6)+'.umap')
            if ($maps -contains $path -or $path -eq '/Game/Pryors/Maps/Marina' -or
                !(Test-Path -LiteralPath $level -PathType Leaf) -or (Get-Item -LiteralPath $level).BaseName -cne ($path.Split('/')[-1])) {
                throw "Duplicate, disabled or missing map: $path"
            }
            $maps+=$path
        }
    }
}
if (!$maps.Count) { throw 'Empty MapsToCook.' }
$maps -join '+'
