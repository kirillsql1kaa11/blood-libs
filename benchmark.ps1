[CmdletBinding()]
param(
    [ValidateRange(1,100)][int]$Warmup = 2,
    [ValidateRange(3,200)][int]$Samples = 7,
    [string]$OutputPath = 'out/benchmark-results.json'
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if ($PSVersionTable.PSVersion.Major -lt 7) { throw 'Use PowerShell 7 or later (pwsh).' }
    if (-not (Get-Command blood -ErrorAction SilentlyContinue) -and $IsWindows) {
        $env:PATH = "$(Join-Path $env:LOCALAPPDATA 'Programs/Blood/bin');$env:PATH"
    }
    if (-not $env:BLOOD_CACHE_DIR) {
        $env:BLOOD_CACHE_DIR = Join-Path ([IO.Path]::GetTempPath()) 'blood-libs-cache'
    }
    $out = New-Item -ItemType Directory -Force out
    $exe = Join-Path $out.FullName $(if ($IsWindows) { 'docx-bench.exe' } else { 'docx-bench' })
    $blood = ((& blood --version) -join ' ').Trim()
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read Blood version.' }
    $clang = @(& clang --version)[0]
    if ($LASTEXITCODE -ne 0) { throw 'Cannot read Clang version.' }
    & blood pkg fetch
    if ($LASTEXITCODE -ne 0) { throw 'Fetching locked dependencies failed.' }
    & blood build docxbench.main --release --frozen -o $exe
    if ($LASTEXITCODE -ne 0) { throw 'Cannot build native DOCX benchmark.' }
    $lines = @(& $exe $Warmup $Samples)
    if ($LASTEXITCODE -ne 0) { throw 'Native DOCX benchmark failed. No report written.' }
    $data = @{}
    foreach ($line in $lines) {
        if ($line -cnotmatch '^SAMPLE\|(create|open|replace|serialize)\|(8|64)\|([1-9]\d*)\|([1-9]\d*)\|([1-9]\d*)$') { throw "Unexpected benchmark output: $line" }
        $job,$rows,$bytes,$index,$ns = $Matches[1],([int]$Matches[2]),([long]$Matches[3]),([int]$Matches[4]),([long]$Matches[5])
        $key = "$job/$rows"
        if (-not $data.ContainsKey($key)) { $data[$key] = @{ bytes = $bytes; ns = [Collections.Generic.List[long]]::new() } }
        $entry = $data[$key]
        if ($index -ne (1 + $entry.ns.Count) -or $bytes -ne $entry.bytes) { throw "Inconsistent sample: $line" }
        $entry.ns.Add($ns)
    }
    $results = foreach ($rows in 8,64) {
        foreach ($job in 'create','open','replace','serialize') {
            $entry = $data["$job/$rows"]
            if ($null -eq $entry -or $entry.ns.Count -ne $Samples) { throw "Missing samples for $job/$rows" }
            $sorted = @($entry.ns | Sort-Object)
            $lo = [int][Math]::Floor(($Samples - 1) / 2)
            $hi = [int][Math]::Floor($Samples / 2)
            $median = ($sorted[$lo] + $sorted[$hi]) / 2.0
            [pscustomobject][ordered]@{
                operation = $job; paragraphs = $rows; fixture_zip_bytes = $entry.bytes
                median_ns = $median; min_ns = $sorted[0]; max_ns = $sorted[-1]; samples_ns = $entry.ns.ToArray()
            }
        }
    }
    $arch = [Runtime.InteropServices.RuntimeInformation]
    $cpu = if ($IsWindows) {
        try { (Get-CimInstance Win32_Processor -ErrorAction Stop | Select-Object -First 1).Name.Trim() } catch { $env:PROCESSOR_IDENTIFIER }
    } elseif (Test-Path '/proc/cpuinfo') {
        ((Get-Content /proc/cpuinfo | Select-String '^model name\s*:' | Select-Object -First 1) -replace '^.*?:\s*','')
    }
    $commit = $null
    $modified = $null
    if (Get-Command git -ErrorAction SilentlyContinue) {
        $gitRevision = & git rev-parse --verify HEAD 2>$null
        if ($LASTEXITCODE -eq 0) {
            $commit = $gitRevision
            $modified = [bool](& git status --porcelain -- benchmarks benchmark.ps1 blood-docx package.lock workspace.blood)
        }
    }
    $report = [ordered]@{
        schema_version = 1; measured_at_utc = [datetime]::UtcNow.ToString('o'); revision = $commit; benchmark_sources_modified = $modified
        environment = [ordered]@{ os = $arch::OSDescription; architecture = $arch::ProcessArchitecture.ToString(); cpu = $cpu; logical_cpus = [Environment]::ProcessorCount; blood = $blood; clang = $clang; profile = 'release' }
        methodology = [ordered]@{ unit = 'ns/operation'; clock = 'std.perf.now_ns'; warmups_per_case = $Warmup; samples_per_case = $Samples; operations_per_sample = 1; validated = $true }
        results = @($results)
    }
    $target = [IO.Path]::GetFullPath($OutputPath, $PSScriptRoot)
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    $tmp = "$target.$([guid]::NewGuid().ToString('N')).tmp"
    try {
        [IO.File]::WriteAllText($tmp, ($report | ConvertTo-Json -Depth 6) + "`n", [Text.UTF8Encoding]::new($false))
        [IO.File]::Move($tmp, $target, $true)
    } finally { if ([IO.File]::Exists($tmp)) { [IO.File]::Delete($tmp) } }
    $results | Format-Table operation,paragraphs,fixture_zip_bytes,@{Label='median (us/op)'; Expression={ [Math]::Round($_.median_ns / 1000, 3) }} | Out-Host
    Write-Output "Verified $($results.Count) cases; wrote $target"
} finally { Pop-Location }
