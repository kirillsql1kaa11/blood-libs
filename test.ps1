param([switch]$Notify)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$dir = New-Item -ItemType Directory "out/test-$([guid]::NewGuid())"
function Invoke-DemoTest($flag,$expected) {
    $p = Start-Process "$PWD/out/ClassicDemo.exe" -WorkingDirectory $dir.FullName -ArgumentList $flag -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode -ne $expected) { throw "$flag returned $($p.ExitCode), expected $expected" }
}
Invoke-DemoTest '--test' 0
$file = Join-Path $dir.FullName 'blood-report.docx'
$hash = (Get-FileHash $file).Hash
Invoke-DemoTest '--test' 1
if ((Get-FileHash $file).Hash -ne $hash) { throw 'Existing file changed' }
$zip = [IO.Compression.ZipFile]::OpenRead($file)
try {
    foreach ($part in '[Content_Types].xml','_rels/.rels','word/document.xml') {
        $reader = [IO.StreamReader]::new($zip.GetEntry($part).Open())
        try { [xml]$xml = $reader.ReadToEnd() } finally { $reader.Dispose() }
    }
    if (($xml.GetElementsByTagName('w:t').InnerText -join '/') -cne 'Отчёт/Данные: <готово> & Blood') { throw 'Invalid text' }
    if (!$xml.GetElementsByTagName('w:outlineLvl').Count) { throw 'Missing heading' }
} finally { $zip.Dispose() }
Write-Output "DOCX PASS $file"
Invoke-DemoTest '--test-showcase' 0
Write-Output 'Blood UI headless showcase PASS'
if ($Notify) {
    Invoke-DemoTest '--test-notify' 0
    Write-Output 'Shell_NotifyIconW PASS'
}

$workbench = "$PWD/out/Demo.exe"
$wb = Start-Process $workbench -WorkingDirectory $dir.FullName -ArgumentList '--self-test' -Wait -PassThru -WindowStyle Hidden
if ($wb.ExitCode -ne 0) { throw "Blood Workbench self-test returned $($wb.ExitCode)" }
Write-Output 'Blood Workbench self-test PASS'
function Invoke-WorkbenchTest($flag,$expected) {
    $p = Start-Process $workbench -WorkingDirectory $dir.FullName -ArgumentList $flag -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode -ne $expected) { throw "Workbench $flag returned $($p.ExitCode), expected $expected" }
}
Invoke-WorkbenchTest '--export-reports' 0
$wbDoc = Join-Path $dir.FullName 'Blood-Workbench-Report.docx'
$wbBook = Join-Path $dir.FullName 'Blood-Workbench-Data.xlsx'
$docHash = (Get-FileHash $wbDoc).Hash
$bookHash = (Get-FileHash $wbBook).Hash
Invoke-WorkbenchTest '--export-reports' 20
if ((Get-FileHash $wbDoc).Hash -ne $docHash -or (Get-FileHash $wbBook).Hash -ne $bookHash) { throw 'Workbench modified an existing export' }
function Read-ArchivePart($file, $entryName) {
    $archive = [IO.Compression.ZipFile]::OpenRead($file)
    try {
        $entry = $archive.GetEntry($entryName)
        if (!$entry) { throw "Missing $entryName in $file" }
        $reader = [IO.StreamReader]::new($entry.Open())
        try { $reader.ReadToEnd() } finally { $reader.Dispose() }
    } finally { $archive.Dispose() }
}
[xml]$word = Read-ArchivePart $wbDoc 'word/document.xml'
$wordText = ($word.SelectNodes("//*[local-name()='t']") | ForEach-Object { $_.PSBase.InnerText }) -join ' '
if (!$wordText.Contains('Edited and verified') -or !$wordText.Contains('13 completed')) { throw 'Workbench DOCX edit missing' }
[xml]$sheet = Read-ArchivePart $wbBook 'xl/worksheets/sheet1.xml'
$formulas = @($sheet.SelectNodes("//*[local-name()='f']") | ForEach-Object { $_.PSBase.InnerText })
if ($formulas -notcontains 'SUM(B4:B6)') { throw 'Workbench XLSX formula missing' }
Write-Output 'Workbench Word + Excel export, edit, formula and no-clobber PASS'
$previousWarp = $env:BLOOD_UI_FORCE_WARP
try {
    $env:BLOOD_UI_FORCE_WARP = '1'
    Invoke-WorkbenchTest '--render-preview' 0
    $preview = Join-Path $dir.FullName 'workbench-preview.png'
    $bytes = [IO.File]::ReadAllBytes($preview)
    if ($bytes.Length -lt 1000 -or $bytes.Length -gt 3000000 -or [BitConverter]::ToString($bytes,0,8) -ne '89-50-4E-47-0D-0A-1A-0A') { throw 'Workbench native preview PNG invalid' }
    Copy-Item $preview (Join-Path $PWD 'out/workbench-preview.png') -Force
    if ($env:GITHUB_ACTIONS -eq 'true') {
        $value = [Convert]::ToBase64String($bytes)
        $n = 0
        for ($i=0; $i -lt $value.Length; $i+=2048) {
            Write-Output ("WORKBENCH_NATIVE_PREVIEW:{0:D5}:{1}" -f $n,$value.Substring($i,[Math]::Min(2048,$value.Length-$i)))
            $n++
        }
        Write-Output "WORKBENCH_NATIVE_PREVIEW_SHA256:$((Get-FileHash $preview).Hash.ToLowerInvariant())"
    }
    Write-Output 'Workbench native WARP preview PASS'
} finally { $env:BLOOD_UI_FORCE_WARP = $previousWarp }
$demoDir = New-Item -ItemType Directory "out/render-$([guid]::NewGuid())"
$previousWarp = $env:BLOOD_UI_FORCE_WARP
try {
    $env:BLOOD_UI_FORCE_WARP = '1'
    $p = Start-Process $workbench -WorkingDirectory $demoDir.FullName -ArgumentList '--render-demo' -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode -ne 0) { throw "Workbench demo rendering returned $($p.ExitCode)" }
    foreach ($number in 1..5) {
        $sequence = '{0:D2}' -f $number
        $frame = Join-Path $demoDir.FullName "workbench-demo-$sequence.png"
        $bytes = [IO.File]::ReadAllBytes($frame)
        if ($bytes.Length -lt 1000 -or $bytes.Length -gt 3000000 -or [BitConverter]::ToString($bytes,0,8) -ne '89-50-4E-47-0D-0A-1A-0A') { throw "Demo render $sequence is invalid" }
        if ($env:GITHUB_ACTIONS -eq 'true') {
            $value = [Convert]::ToBase64String($bytes)
            $n = 0
            for ($i=0; $i -lt $value.Length; $i+=2048) {
                Write-Output ("WORKBENCH_NATIVE_DEMO_{0}:{1:D5}:{2}" -f $sequence,$n,$value.Substring($i,[Math]::Min(2048,$value.Length-$i)))
                $n++
            }
            Write-Output "WORKBENCH_NATIVE_DEMO_${sequence}_SHA256:$((Get-FileHash $frame).Hash.ToLowerInvariant())"
        }
    }
    Write-Output 'Workbench native demo sequence: five genuine frames, actual document export and offline fixtures PASS'
} finally { $env:BLOOD_UI_FORCE_WARP = $previousWarp }

$previousWarp = $env:BLOOD_UI_FORCE_WARP
try {
    $env:BLOOD_UI_FORCE_WARP = '1'
    Invoke-WorkbenchTest '--test-ui05' 0
    Invoke-WorkbenchTest '--render-ui05' 0
    $ui05 = Join-Path $dir.FullName 'workbench-ui05.png'
    $bytes = [IO.File]::ReadAllBytes($ui05)
    if ($bytes.Length -lt 1000 -or $bytes.Length -gt 3000000 -or [BitConverter]::ToString($bytes,0,8) -ne '89-50-4E-47-0D-0A-1A-0A') { throw 'UI Atelier native screenshot invalid' }
    $hash = (Get-FileHash $ui05).Hash
    Invoke-WorkbenchTest '--render-ui05' 57
    if ((Get-FileHash $ui05).Hash -ne $hash) { throw 'UI Atelier preview overwrote existing PNG' }
    Copy-Item $ui05 (Join-Path $PWD 'out/workbench-ui05.png') -Force
    Write-Output 'Blood UI 0.6 Atelier materials, rich editing, multi-series chart action, two independent offscreen surfaces and preview PASS'
} finally { $env:BLOOD_UI_FORCE_WARP = $previousWarp }
