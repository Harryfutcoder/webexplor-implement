param(
  [string]$Config = "",
  [int]$TimeoutMs = 1000
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Config)) {
  $root = Split-Path -Parent $PSScriptRoot
  $Config = Join-Path $root "configs\sites.example.json"
}

$data = Get-Content $Config -Raw | ConvertFrom-Json
$missing = @()

foreach ($site in $data.sites) {
  $name = [string]$site.name
  $requiresDocker = [bool]$site.docker_required

  if (-not $requiresDocker) {
    Write-Host ("[skip] {0}: remote target {1}" -f $name, $site.entry_url)
    continue
  }

  $hostName = [string]$site.docker.host
  $port = [int]$site.docker.port
  $client = $null
  $connected = $false

  try {
    $client = [System.Net.Sockets.TcpClient]::new()
    $async = $client.BeginConnect($hostName, $port, $null, $null)
    $connected = $async.AsyncWaitHandle.WaitOne($TimeoutMs, $false)
    if ($connected) {
      $client.EndConnect($async)
    }
    $async.AsyncWaitHandle.Close()
  }
  catch {
    $connected = $false
  }
  finally {
    if ($null -ne $client) {
      $client.Close()
    }
  }

  if ($connected) {
    Write-Host ("[ok] {0}: {1}:{2}" -f $name, $hostName, $port)
  }
  else {
    Write-Host ("[missing] {0}: {1}:{2}" -f $name, $hostName, $port)
    $missing += $name
  }
}

if ($missing.Count -gt 0) {
  Write-Host ("Missing Docker ports: {0}" -f ($missing -join ", "))
  exit 1
}

Write-Host "All configured Docker site ports are reachable."
