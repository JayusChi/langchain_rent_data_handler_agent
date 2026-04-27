param(
    [int[]]$FastApiPorts = @(8000, 8001),
    [int]$StreamlitPort = 8501
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$StartStreamlitScript = Join-Path $ProjectRoot "start_streamlit.ps1"

if (-not (Test-Path $StartStreamlitScript)) {
    throw "Launcher not found: $StartStreamlitScript"
}

& $StartStreamlitScript -FastApiPorts $FastApiPorts -StreamlitPort $StreamlitPort
