param([switch]$Test)
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    if (!$env:BLOOD_CACHE_DIR) { $env:BLOOD_CACHE_DIR = Join-Path $env:TEMP 'blood-libs-cache' }
    $out = Join-Path $PWD 'out/mini-apps'
    New-Item -ItemType Directory -Force $out | Out-Null
    function Assert-Exit { if ($LASTEXITCODE) { throw "Tool returned $LASTEXITCODE" } }

    blood pkg fetch
    Assert-Exit
    blood check --frozen
    Assert-Exit

    $pkgRoot = if ($env:BLOOD_PKG_CACHE) { $env:BLOOD_PKG_CACHE } else { Join-Path $env:BLOOD_CACHE_DIR 'v1/pkgs' }
    $hash = [regex]::Match((Get-Content package.lock -Raw), '(?s)name: "ui".*?hash: "blake3:([a-f0-9]{64})"').Groups[1].Value
    if (!$hash) { throw 'UI package missing from package.lock' }
    $ui = Join-Path $pkgRoot $hash
    if (!(Test-Path "$ui/win/shell_win.c")) { throw "Missing pinned Blood UI source: $ui" }
    $work = Join-Path $out "build-$([guid]::NewGuid())"
    New-Item -ItemType Directory $work | Out-Null
    $reportIr = Join-Path $work 'reportkit.ll'
    blood build reportkit.main --emit ir --frozen -o $reportIr
    Assert-Exit
    clang -Wno-override-module (Get-ChildItem "$reportIr/*.ll").FullName -lsynchronization -lbcrypt -lws2_32 -ladvapi32 -luserenv -o "$out/ReportKit.exe"
    Assert-Exit
    $ir = Join-Path $work 'inputlab.ll'
    blood build inputlab.main --emit ir --frozen -o $ir
    Assert-Exit
    $objects = foreach ($part in @('win/shell_win.c','win/text_win.c','win/d3d12_win.c','win/uia_win.c','linux/wayland_stubs.c')) {
        $obj = Join-Path $work ([IO.Path]::GetFileNameWithoutExtension($part) + '.o')
        clang -std=c23 -D_WIN32_WINNT=0x0A00 -DWINVER=0x0A00 -DWIN32_LEAN_AND_MEAN -DNOMINMAX -DUNICODE -D_UNICODE -DCOBJMACROS "-I$ui" "-I$ui/win" "-I$ui/mac" -O1 -c (Join-Path $ui $part) -o $obj
        Assert-Exit
        $obj
    }
    $appearance = Join-Path $work 'appearance.o'
    clang -std=c17 -O1 -c (Join-Path $PWD 'blood-ui/host/appearance.c') -o $appearance
    Assert-Exit
    $objects += $appearance
    clang -Wno-override-module -mwindows (Get-ChildItem "$ir/*.ll").FullName $objects -lxinput9_1_0 -lcomctl32 -ld3d12 -ldxgi -ldwrite -ldcomp -ldwmapi -limm32 -lole32 -loleaut32 -ldxguid -luser32 -lgdi32 -lsynchronization -lbcrypt -lws2_32 -lcomdlg32 -lshell32 -ladvapi32 '-Wl,--export-all-symbols' -o "$out/InputLab.exe"
    Assert-Exit
    if ($Test) {
        python "$PSScriptRoot/test_apps.py" --input-lab "$out/InputLab.exe" --report-kit "$out/ReportKit.exe"
        Assert-Exit
    }
    Write-Output "Built $out/InputLab.exe and $out/ReportKit.exe"
} finally { Pop-Location }
