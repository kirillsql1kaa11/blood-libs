$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
if (!$IsWindows -or [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'The demo requires a Windows x64 runner.'
}
foreach ($name in 'RUNNER_TEMP','GITHUB_PATH','GITHUB_ENV') {
    if (![Environment]::GetEnvironmentVariable($name)) { throw "Missing Actions variable: $name" }
}
$ProgressPreference = 'SilentlyContinue'
$base = Join-Path $env:RUNNER_TEMP 'blood-libs-tools'
New-Item -ItemType Directory -Force $base | Out-Null

function Get-VerifiedFile([string]$Uri, [string]$Destination, [string]$Sha256) {
    Invoke-WebRequest -Uri $Uri -OutFile $Destination -MaximumRetryCount 3 -RetryIntervalSec 3
    if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -ne $Sha256) {
        throw "Unexpected SHA-256 for $Uri"
    }
}

$bloodRoot = Join-Path $base 'blood'
$installer = Join-Path $base 'install-blood.ps1'
Get-VerifiedFile 'https://raw.githubusercontent.com/anomalyco/blood/427981f4d5a53da52eaa1f70b75170bd23c2de46/tools/install/install.ps1' $installer 'd9d321a1b85fa34f6dd2ba8ebcf2ab4229d657381c043e84cebd7d6b281574df'
$bloodSha = '5a1b0c39c73243f5371d05e60f9f9880255f1d8e3b5069a86c4c77f4bf81b914'
$bloodRelease = 'https://github.com/anomalyco/blood/releases/download/v0.0.25'
$archive = Join-Path $base 'blood-0.0.25-windows-x86_64.zip'
$sums = Join-Path $base 'SHA256SUMS.txt'
Get-VerifiedFile "$bloodRelease/blood-0.0.25-windows-x86_64.zip" $archive $bloodSha
Get-VerifiedFile "$bloodRelease/SHA256SUMS.txt" $sums 'd7dd09e1e62810dd0f5e1f4718a248fb5ba74f5f84a6119ba427ac52635c12f9'
& pwsh -NoLogo -NoProfile -File $installer -Version 0.0.25 -ArchivePath $archive -ChecksumsPath $sums -ExpectedSha256 $bloodSha -InstallRoot $bloodRoot -NoPathUpdate -SkipDoctor
if ($LASTEXITCODE -ne 0) { throw "Blood installation failed ($LASTEXITCODE)." }

$llvmName = 'llvm-mingw-20260616-ucrt-x86_64'
$llvmZip = Join-Path $base "$llvmName.zip"
Get-VerifiedFile "https://github.com/mstorsjo/llvm-mingw/releases/download/20260616/$llvmName.zip" $llvmZip 'b9b68a4d276e16fa25802aaba458e4638f64b3884c290aaccdc2d87083b6ca35'
& tar.exe -xf $llvmZip -C $base
if ($LASTEXITCODE -ne 0) { throw "LLVM-MinGW extraction failed ($LASTEXITCODE)." }

$bloodBin = Join-Path $bloodRoot 'bin'
$llvmBin = Join-Path $base "$llvmName/bin"
$cc = Join-Path $llvmBin 'clang.exe'
$env:PATH = "$bloodBin;$llvmBin;$env:PATH"
$version = & (Join-Path $bloodBin 'blood.exe') --version
if ($LASTEXITCODE -ne 0 -or "$version" -notmatch '\b0\.0\.25\b') { throw "Unexpected Blood: $version" }
$clangVersion = & $cc --version
if ($LASTEXITCODE -ne 0 -or "$clangVersion" -notmatch '\b22\.1\.8\b') { throw "Unexpected Clang: $clangVersion" }
$target = & $cc -dumpmachine
if ($LASTEXITCODE -ne 0 -or "$target" -notmatch '^x86_64-.*(mingw|windows-gnu)') { throw "Unexpected Clang target: $target" }
Write-Host "$version / $($clangVersion[0]) / $target"
@($bloodBin, $llvmBin) | Out-File -LiteralPath $env:GITHUB_PATH -Append -Encoding utf8
"BLOOD_CC=$cc" | Out-File -LiteralPath $env:GITHUB_ENV -Append -Encoding utf8
