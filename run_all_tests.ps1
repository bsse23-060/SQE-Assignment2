# Runs one unused representative per main case and saves output/browser images.
# No arguments means dry-run. Actual execution: .\run_all_tests.ps1 --execute --permission
$ErrorActionPreference = 'Stop'
$projectDirectory = $PSScriptRoot
$suitePython = Join-Path $projectDirectory '.venv\Scripts\python.exe'
$suiteScript = Join-Path $projectDirectory 'tools\run_all_tests.py'
if (-not (Test-Path -LiteralPath $suitePython)) {
    throw 'Project .venv is missing. Follow README.md setup first.'
}
Push-Location -LiteralPath $projectDirectory
try {
    & $suitePython $suiteScript @args
    $suiteExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}
exit $suiteExitCode
