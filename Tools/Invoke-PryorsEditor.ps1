param(
    [Parameter(Mandatory)][string]$FilePath,
    [Parameter(Mandatory)][string[]]$ArgumentList,
    [ValidateSet('Normal','Hidden')][string]$WindowStyle='Hidden',
    [switch]$Wait,
    [string]$ProjectRoot,
    [ValidateRange(120,600)][int]$ModuleTimeoutSeconds=120
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
if ($ProjectRoot) { $root=(Get-Item -LiteralPath $ProjectRoot).FullName }
$check=Join-Path $PSScriptRoot 'Wait-PryorsModule.ps1'
. (Join-Path $PSScriptRoot 'EditorGate.ps1')
$binary=Split-Path -Leaf $FilePath
if ($binary -eq 'Pryors.exe') {
    return Start-Process -FilePath $FilePath -ArgumentList $ArgumentList -WorkingDirectory $root -WindowStyle $WindowStyle -PassThru -Wait:$Wait
}
if ($binary -notin 'UnrealEditor.exe','UnrealEditor-Cmd.exe' -or ($ArgumentList -join ' ') -match '(?:^|\s)-debug(?:game)?(?:\s|$)') {
    throw 'Expected UnrealEditor Development or packaged Pryors.exe.'
}
& $check -WaitOnly -ProjectRoot $root
$gate=New-PryorsStartupGate $root
try {
    try { $null=$gate.WaitOne() } catch [Threading.AbandonedMutexException] { }
    try {
        $dll=& $check -ProjectRoot $root
        $unattended=($ArgumentList -join ' ') -match '(?:^|\s)-unattended(?:\s|$)'
        if ($unattended -and $env:PRYORS_QA_DIR -and !$PSBoundParameters.ContainsKey('ModuleTimeoutSeconds')) {
            $ModuleTimeoutSeconds=360
        }
        $proc=Start-Process -FilePath $FilePath -ArgumentList $ArgumentList -WorkingDirectory $root -WindowStyle $WindowStyle -PassThru
        & (Join-Path $PSScriptRoot 'Confirm-PryorsEditor.ps1') -Proc $proc -Dll $dll -ModuleTimeoutSeconds $ModuleTimeoutSeconds -Unattended:$unattended
    } finally { $gate.ReleaseMutex() }
} finally { $gate.Dispose() }
if ($Wait) { $proc.WaitForExit() }
return $proc
