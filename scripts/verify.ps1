$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $projectRoot
try {
    & python -X utf8 -m compileall -q main.py src tests scripts/capture_screenshots.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & python -X utf8 main.py --self-check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    $testOutput = & cmd /c "python -X utf8 -m unittest discover -s tests -v 2>&1"
    $code = $LASTEXITCODE
    $testOutput | ForEach-Object { Write-Output $_ }
}
finally {
    Pop-Location
}
exit $code
