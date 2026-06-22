param(
  [string]$Site = "toy-demo",
  [string]$Seeds = "seed1,seed2,seed3,seed4,seed5",
  [int]$Steps = 220
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

python .\scripts\run_5seed_experiment.py `
  --site $Site `
  --seeds $Seeds `
  --steps $Steps
