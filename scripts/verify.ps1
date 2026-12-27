$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $projectRoot
$code = 1
try {
    & python -X utf8 -m compileall -q main.py src tests tools scripts/capture_screenshots.py web/build_single.py
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & python -X utf8 main.py --self-check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $testOutput = & cmd /c "python -X utf8 -m unittest discover -s tests -v 2>&1"
    $code = $LASTEXITCODE
    $testOutput | ForEach-Object { Write-Output $_ }
    if ($code -ne 0) { exit $code }

    & python -X utf8 tools/radix_cli.py check-examples examples/classroom_cases.json
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    & python -X utf8 web/build_single.py --check
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
    if ($null -ne $nodeCmd) {
        & $nodeCmd.Source --check web/core.js
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $nodeCmd.Source --check web/report.js
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $nodeCmd.Source --check web/app.js
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $nodeCmd.Source web/tests/core.test.js
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & $nodeCmd.Source web/tests/report.test.js
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    else {
        Write-Output "[web] SKIP Node.js tests: node not found on PATH"
    }
    $code = 0
}
finally {
    Pop-Location
}
exit $code
