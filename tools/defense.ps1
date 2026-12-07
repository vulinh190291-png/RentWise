param([ValidateSet('start','stop','status')][string]$Action = 'start')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
if ($Action -eq 'start') {
    python -B -c "import sys; sys.path.insert(0,'tools'); import defense; sys.exit(1 if defense.supervisor_running() else 0)"
    if ($LASTEXITCODE -ne 0) { throw 'Defense supervisor already running; use status' }
    $demoProcess = Start-Process -FilePath (Get-Command python).Source -ArgumentList '-B tools/defense.py run' -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru
    python -B -c "import sys; sys.path.insert(0,'tools'); import defense; defense.wait_started(int(sys.argv[1]))" $demoProcess.Id
    if ($LASTEXITCODE -ne 0 -or $demoProcess.HasExited) { throw 'Startup not acknowledged; inspect status.' }
    Write-Output "Defense supervisor PID $($demoProcess.Id). Use status to confirm readiness."
    exit 0
}
python -B tools/defense.py $Action
exit $LASTEXITCODE
