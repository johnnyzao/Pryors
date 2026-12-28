# Compiles PRYORS-Setup.exe. It needs only the Visual Studio Build Tools and the .NET Framework in Windows.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^[\w.-]+/[\w.-]+$')][string]$Repository,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$art=Join-Path $root 'Assets/Interface/Brand'
$vswhere=Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$csc=& $vswhere -products '*' -all -property installationPath |
    ForEach-Object { Join-Path $_ 'MSBuild/Current/Bin/Roslyn/csc.exe' } |
    Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (!$csc) { throw 'The C# compiler of the Visual Studio Build Tools is missing.' }
$framework=Join-Path $env:windir 'Microsoft.NET/Framework64/v4.0.30319'
$Output=[IO.Path]::GetFullPath($Output)
$work=(New-Item -ItemType Directory -Path (Join-Path $root ('output/installer-build-'+[guid]::NewGuid().ToString('N')))).FullName
try {
    "namespace Pryors { static class Feed { public const string Url=`"https://github.com/$Repository/releases/latest/download/`"; } }" |
        Set-Content -LiteralPath (Join-Path $work 'Feed.cs') -Encoding utf8
    $references='mscorlib','System','System.Core','System.Drawing','System.Windows.Forms','System.IO.Compression','System.IO.Compression.FileSystem','System.Web.Extensions' |
        ForEach-Object { "/reference:$framework/$_.dll" }
    $sources=@(Get-ChildItem -LiteralPath $PSScriptRoot -Filter *.cs | ForEach-Object FullName)+(Join-Path $work 'Feed.cs')
    & $csc /nologo /noconfig /nostdlib+ /optimize+ /deterministic+ /warnaserror+ /codepage:65001 /target:winexe /platform:x64 $references "/out:$Output" `
        "/win32icon:$root/Build/Windows/Application.ico" "/win32manifest:$PSScriptRoot/app.manifest" "/resource:$art/Installer.png,logo.png" "/resource:$root/Build/Windows/Application.ico,icon.ico" $sources
    if ($LASTEXITCODE) { throw "csc: $LASTEXITCODE" }
} finally { Remove-Item -LiteralPath $work -Recurse -Force }
