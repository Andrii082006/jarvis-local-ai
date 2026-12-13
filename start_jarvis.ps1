param(
    [switch]$Docker
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$stateFile = Join-Path $PSScriptRoot "launcher_state.json"
$mutex = New-Object System.Threading.Mutex(
    $false, "Local\JARVIS_DESKTOP_LAUNCHER"
)
$locked = $false

function Test-Ollama {
    try {
        $null = Invoke-RestMethod `
            -Uri "http://127.0.0.1:11434/api/tags" `
            -TimeoutSec 2
        return $true
    } catch {
        return $false
    }
}

function Test-Dashboard {
    try {
        $result = Invoke-WebRequest `
            -Uri "http://127.0.0.1:8501/_stcore/health" `
            -UseBasicParsing -TimeoutSec 2
        return ($result.StatusCode -eq 200)
    } catch {
        return $false
    }
}

function Start-OwnedProcess {
    param($Role, $Arguments)

    $process = Start-Process `
        -FilePath $python `
        -ArgumentList $Arguments `
        -WorkingDirectory $PSScriptRoot `
        -PassThru

    $record = [pscustomobject]@{
        role = $Role
        pid = $process.Id
        started = $process.StartTime.ToUniversalTime().Ticks.ToString()
    }

    $script:records += $record

    ConvertTo-Json -InputObject @($script:records) |
        Set-Content $stateFile -Encoding UTF8

    Write-Host "[STARTED] $Role PID=$($process.Id)" -ForegroundColor Green
}

try {

    $locked = $mutex.WaitOne(0)

    if (-not $locked) {
        Write-Host "[INFO] Launcher already running."
        return
    }

    if (-not (Test-Path $python)) {
        throw "Python environment missing."
    }

    $script:records = @()

    if (Test-Path $stateFile) {
        $script:records = @(
            Get-Content $stateFile -Raw | ConvertFrom-Json
        )
    }

    Clear-Host

    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host " J.A.R.V.I.S. DESKTOP LAUNCHER v1.0.0" -ForegroundColor Cyan
    Write-Host " LOCAL AI | WINDOWS 11 | 0 PLN API"
    Write-Host "========================================" -ForegroundColor Cyan

    if (-not (Test-Ollama)) {

        Write-Host "[START] Ollama"

        $ollama = Get-Command ollama -ErrorAction Stop

        Start-Process `
            -FilePath $ollama.Source `
            -ArgumentList "serve" `
            -WindowStyle Minimized

        for ($i = 0; $i -lt 30; $i++) {
            if (Test-Ollama) { break }
            Start-Sleep -Seconds 1
        }
    }

    if (-not (Test-Ollama)) {
        throw "Ollama is unavailable."
    }

    Write-Host "[OK] Ollama ONLINE" -ForegroundColor Green

    if ($Docker) {

        $dockerPath = Join-Path $env:ProgramFiles `
            "Docker\Docker\Docker Desktop.exe"

        if (Test-Path $dockerPath) {

            if (-not (Get-Process "Docker Desktop" -ErrorAction SilentlyContinue)) {
                Start-Process $dockerPath
            }

            Write-Host "[INFO] Docker requested. Check readiness in System Monitor."

        } else {
            Write-Host "[WARNING] Docker Desktop not found." -ForegroundColor Yellow
        }

    } else {
        Write-Host "[INFO] Docker auto-start disabled."
    }

    $workerCount = & $python -c "import system_monitor as s; print(s.worker_status()['count'])"

    if ($LASTEXITCODE -ne 0) {
        throw "Worker diagnostics failed."
    }

    if ([int]$workerCount -eq 0) {

        Start-OwnedProcess "worker" @("-u", "worker.py")

    } elseif ([int]$workerCount -eq 1) {

        Write-Host "[OK] Worker already running." -ForegroundColor Green

    } else {

        Write-Host "[WARNING] Multiple worker groups detected." -ForegroundColor Yellow
    }

    $listeners = @(
        Get-NetTCPConnection `
            -LocalPort 8501 `
            -State Listen `
            -ErrorAction SilentlyContinue
    )

    if ($listeners.Count -gt 0) {

        $ours = $false

        foreach ($listener in $listeners) {

            $proc = Get-CimInstance Win32_Process `
                -Filter "ProcessId=$($listener.OwningProcess)"

            if ($proc -and $proc.CommandLine -and
                $proc.CommandLine.Contains($PSScriptRoot) -and
                $proc.CommandLine -match "streamlit.*dashboard\.py") {

                $ours = $true
            }
        }

        if (-not $ours) {
            throw "Port 8501 is occupied by an unrecognized process."
        }

    } else {

        Start-OwnedProcess "dashboard" @(
            "-m", "streamlit", "run",
            ('"' + (Join-Path $PSScriptRoot "dashboard.py") + '"'),
            "--server.address", "127.0.0.1",
            "--server.port", "8501",
            "--server.headless", "true"
        )
    }

    for ($i = 0; $i -lt 30; $i++) {
        if (Test-Dashboard) { break }
        Start-Sleep -Seconds 1
    }

    if (-not (Test-Dashboard)) {
        throw "Dashboard did not become ready."
    }

    Start-Process "http://127.0.0.1:8501"

    Write-Host "[OK] JARVIS SYSTEM ONLINE" -ForegroundColor Green

} catch {

    Write-Host "[ERROR] $_" -ForegroundColor Red
    Read-Host "Press Enter to close"

} finally {

    if ($locked) {
        $mutex.ReleaseMutex()
    }

    $mutex.Dispose()
}
