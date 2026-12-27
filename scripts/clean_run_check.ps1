$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("radix-lab-clean-" + [guid]::NewGuid().ToString("N"))
$code = 1
try {
    New-Item -ItemType Directory -Path $tempRoot | Out-Null
    $target = Join-Path $tempRoot "radix-lab"
    New-Item -ItemType Directory -Path $target | Out-Null
    $skipTopLevel = @(".git", "dist", "__pycache__", ".pytest_cache")
    Get-ChildItem -LiteralPath $projectRoot -Force | Where-Object { $_.Name -notin $skipTopLevel } | ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse -Force
    }
    Get-ChildItem -LiteralPath $target -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force

    Write-Output "[clean] copied project to $target (without .git, dist and caches)"
    Write-Output "[clean] runtime dependencies: Python 3.10+ standard library only"
    Write-Output "[clean] optional web tests: Node.js 20+"
    Push-Location $target
    try {
        & python -X utf8 main.py --self-check
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        $testOutput = & cmd /c "python -X utf8 -m unittest discover -s tests -q 2>&1"
        $code = $LASTEXITCODE
        $testOutput | ForEach-Object { Write-Output $_ }
        if ($code -ne 0) { exit $code }

        & python -X utf8 tools/radix_cli.py check-examples examples/classroom_cases.json
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        & python -X utf8 web/build_single.py --check
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

        $nodeCmd = Get-Command node -ErrorAction SilentlyContinue
        if ($null -ne $nodeCmd) {
            & $nodeCmd.Source web/tests/core.test.js
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
            & $nodeCmd.Source web/tests/report.test.js
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        else {
            Write-Output "[clean] SKIP Node.js tests: node not found on PATH"
        }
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
