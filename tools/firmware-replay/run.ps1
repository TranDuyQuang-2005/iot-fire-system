param(
    [Parameter(Mandatory)][string]$ArduinoJsonSrc,
    [Parameter(Mandatory)][string]$OutputDir,
    [string]$BaselineFirmware,
    [string]$ReplayInput,
    [ValidateSet("replay.cpp","phase0c.cpp","twin_host.cpp")][string]$HostSource = "replay.cpp",
    [switch]$CompileOnly
)

$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$target = (Resolve-Path -LiteralPath $ArduinoJsonSrc).Path
$null = New-Item -ItemType Directory -Path $OutputDir -Force
$output = (Resolve-Path -LiteralPath $OutputDir).Path
$programFilesX86 = [Environment]::GetEnvironmentVariable('ProgramFiles(x86)')
$vswhere = Join-Path $programFilesX86 'Microsoft Visual Studio/Installer/vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (-not $vs) { throw 'Visual Studio C++ tools unavailable' }
$vc = Get-ChildItem -LiteralPath (Join-Path $vs 'VC/Tools/MSVC') -Directory |
    Sort-Object Name -Descending | Select-Object -First 1
$sdk = Join-Path $programFilesX86 'Windows Kits/10'
$sdkVersion = Get-ChildItem -LiteralPath (Join-Path $sdk 'Include') -Directory |
    Sort-Object Name -Descending | Where-Object { Test-Path (Join-Path $_.FullName 'ucrt/math.h') } |
    Select-Object -First 1
if (-not $vc -or -not $sdkVersion) { throw 'MSVC or Windows SDK includes unavailable' }

$firmware = if ($BaselineFirmware) { (Resolve-Path -LiteralPath $BaselineFirmware).Path }
    else { Join-Path $projectRoot 'firmware' }
$source = if ($BaselineFirmware) { 'reproduce.cpp' } else { $HostSource }
$binary = Join-Path $output ([IO.Path]::GetFileNameWithoutExtension($source) + '.exe')
$object = [IO.Path]::ChangeExtension($binary, '.obj')
$includes = @((Join-Path $vc.FullName 'include'), (Join-Path $sdkVersion.FullName 'ucrt'),
    (Join-Path $sdkVersion.FullName 'shared'), (Join-Path $sdkVersion.FullName 'um'))
$sdkLib = Join-Path (Join-Path $sdk 'Lib') $sdkVersion.Name
$libraries = @((Join-Path $vc.FullName 'lib/x64'), (Join-Path $sdkLib 'ucrt/x64'), (Join-Path $sdkLib 'um/x64'))
$replayPath = if ($ReplayInput) { (Resolve-Path -LiteralPath $ReplayInput).Path }
$priorInclude = $env:INCLUDE
$priorLib = $env:LIB
try {
    $env:INCLUDE = $includes -join ';'
    $env:LIB = $libraries -join ';'
    $compiler = Join-Path $vc.FullName 'bin/Hostx64/x64/cl.exe'
    $compileArgs = @('/nologo','/std:c++17','/EHsc','/utf-8','/Zc:__cplusplus',
        '/I',(Join-Path $PSScriptRoot 'stubs'),'/I',(Join-Path $firmware 'src'),
        '/I',(Join-Path $firmware 'include'),'/I',$target,
        (Join-Path $PSScriptRoot $source),"/Fo:$object","/Fe:$binary")
    & $compiler @compileArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    if ($CompileOnly) { exit 0 }
    if ($replayPath) { Get-Content -Encoding UTF8 -LiteralPath $replayPath | & $binary --replay }
    else { & $binary }
    exit $LASTEXITCODE
} finally {
    $env:INCLUDE = $priorInclude
    $env:LIB = $priorLib
}
