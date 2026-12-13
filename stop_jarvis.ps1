$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$stateFile = Join-Path $PSScriptRoot "launcher_state.json"

Write-Host "JARVIS SHUTDOWN" -ForegroundColor Cyan

if (-not (Test-Path $stateFile)) {
    Write-Host "No launcher-owned processes recorded."
    Read-Host "Press Enter"
    return
}

Write-Host "Finish all active AI tasks before stopping."
Write-Host "Only launcher-owned Python processes will be stopped."

$confirm = Read-Host "Stop JARVIS? (tak/nie)"

if ($confirm -ne "tak") {
    return
}

$records = @(
    Get-Content $stateFile -Raw | ConvertFrom-Json
)

$remaining = @()

foreach ($role in @("dashboard", "worker")) {

    foreach ($record in $records) {

        if ($record.role -ne $role) { continue }

        $p = Get-Process -Id $record.pid -ErrorAction SilentlyContinue

        if (-not $p) { continue }

        try {

            $ticks = $p.StartTime.ToUniversalTime().Ticks.ToString()

            if ($ticks -ne $record.started) {
                continue
            }

            if ($p.ProcessName -notmatch "^python(w)?$") {
                $remaining += $record
                continue
            }

            taskkill.exe /PID $record.pid /T /F

            if ($LASTEXITCODE -ne 0) {
                $remaining += $record
            }

        } catch {
            $remaining += $record
        }
    }
}

ConvertTo-Json -InputObject @($remaining) |
    Set-Content $stateFile -Encoding UTF8

Write-Host "Ollama and Docker were left untouched."
Write-Host "Shutdown procedure finished."
Read-Host "Press Enter"
