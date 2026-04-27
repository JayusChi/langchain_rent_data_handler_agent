param(
    [int]$Port = 8000,
    [switch]$NoReload
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    throw "Python executable not found: $PythonExe"
}

function Test-RentAnalysisApi {
    param(
        [string]$BaseUrl
    )

    try {
        $response = Invoke-RestMethod -Uri "$BaseUrl/health" -TimeoutSec 5
        return ($response.service -eq "rent-analysis-api")
    }
    catch {
        return $false
    }
}

$BaseUrl = "http://127.0.0.1:$Port"

if (Test-RentAnalysisApi -BaseUrl $BaseUrl) {
    Write-Host "FastAPI already running at $BaseUrl" -ForegroundColor Green
    return
}

$ArgumentList = @(
    "-m", "uvicorn",
    "api.main:app",
    "--host", "127.0.0.1",
    "--port", "$Port"
)

if (-not $NoReload) {
    $ArgumentList += "--reload"
}

Write-Host "Starting FastAPI at $BaseUrl" -ForegroundColor Cyan
Write-Host "Python: $PythonExe"
Write-Host ""

& $PythonExe @ArgumentList
