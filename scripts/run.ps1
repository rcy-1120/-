$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Push-Location $projectRoot
try {
    & python -X utf8 main.py @args
    $code = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $code

