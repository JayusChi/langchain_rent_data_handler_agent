param(
    [int[]]$FastApiPorts = @(8000, 8001),
    [int]$StreamlitPort = 8501
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$FastApiScript = Join-Path $ProjectRoot "start_fastapi.ps1"

if (-not (Test-Path $PythonExe)) {
    throw "Python executable not found: $PythonExe"
}

if (-not (Test-Path $FastApiScript)) {
    throw "FastAPI launcher not found: $FastApiScript"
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

function Wait-RentAnalysisApi {
    param(
        [string]$BaseUrl,
        [int]$TimeoutSeconds = 25
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)

    while ((Get-Date) -lt $deadline) {
        if (Test-RentAnalysisApi -BaseUrl $BaseUrl) {
            return $true
        }

        Start-Sleep -Milliseconds 800
    }

    return $false
}

function Find-ExistingApi {
    param(
        [int[]]$Ports
    )

    foreach ($port in $Ports) {
        $baseUrl = "http://127.0.0.1:$port"
        if (Test-RentAnalysisApi -BaseUrl $baseUrl) {
            return $baseUrl
        }
    }

    return $null
}

$BackendUrl = Find-ExistingApi -Ports $FastApiPorts

if (-not $BackendUrl) {
    Write-Host "No FastAPI backend detected. Starting one automatically..." -ForegroundColor Yellow

    foreach ($port in $FastApiPorts) {
        $candidateUrl = "http://127.0.0.1:$port"
        $portInUse = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue

        if ($portInUse) {
            Write-Host "Port $port is already in use. Trying next port..." -ForegroundColor DarkYellow
            continue
        }

        Write-Host "Starting FastAPI in a new PowerShell window: $candidateUrl" -ForegroundColor Cyan

        $backendCommand = "& '$FastApiScript' -Port $port"

        Start-Process -FilePath "powershell.exe" `
            -WorkingDirectory $ProjectRoot `
            -ArgumentList @(
                "-NoExit",
                "-ExecutionPolicy", "Bypass",
                "-Command", $backendCommand
            ) | Out-Null

        if (Wait-RentAnalysisApi -BaseUrl $candidateUrl) {
            $BackendUrl = $candidateUrl
            break
        }

        Write-Host "Backend startup timed out on port $port. Trying next port..." -ForegroundColor DarkYellow
    }
}

if (-not $BackendUrl) {
    throw "Unable to start FastAPI automatically. Run .\start_fastapi.ps1 first."
}

$env:RENT_ANALYSIS_API_BASE_URL = $BackendUrl

Write-Host "Using backend: $BackendUrl" -ForegroundColor Green
Write-Host "Starting Streamlit at http://127.0.0.1:$StreamlitPort" -ForegroundColor Cyan
Write-Host ""

& $PythonExe -m streamlit run app.py --server.port $StreamlitPort
