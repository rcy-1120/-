$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("base-converter-clean-" + [guid]::NewGuid().ToString("N"))
$code = 1
try {
    New-Item -ItemType Directory -Path $tempRoot | Out-Null
    $target = Join-Path $tempRoot "base-converter"
    New-Item -ItemType Directory -Path $target | Out-Null
    Get-ChildItem -LiteralPath $projectRoot -Force | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse -Force
    }
    Get-ChildItem -LiteralPath $target -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force

    Write-Output "[clean] copied project to $target"
    Write-Output "[clean] runtime dependencies: Python 3.10+ standard library only (requirements.txt has no pip packages)"
    Push-Location $target
    try {
        & python -X utf8 main.py --self-check
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        $testOutput = & cmd /c "python -X utf8 -m unittest discover -s tests -q 2>&1"
        $code = $LASTEXITCODE
        $testOutput | ForEach-Object { Write-Output $_ }
    }
    finally {
        Pop-Location
    }
    if ($code -eq 0) {
        Write-Output "[clean] CLEAN_RUN_OK"
    }
}
finally {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}
exit $code
