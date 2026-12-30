param([switch]$Notify)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$dir = New-Item -ItemType Directory "out/test-$([guid]::NewGuid())"
function Invoke-DemoTest($flag,$expected) {
    $p = Start-Process "$PWD/out/Demo.exe" -WorkingDirectory $dir.FullName -ArgumentList $flag -Wait -PassThru -WindowStyle Hidden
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
