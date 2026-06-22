param(
  [int]$Steps = 220
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

python -m pip install -e .
powershell -ExecutionPolicy Bypass -File .\scripts\run_5seed_experiment.ps1 -Steps $Steps
