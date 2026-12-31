param(
    [ValidateSet("start","stop","restart","status")][string]$Action="start",
    [ValidatePattern("^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$")][string]$Device,
    [string]$LanIP
)
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
New-Item -Type Directory -Force -Path .cache | Out-Null
$record = Join-Path $PSScriptRoot ".cache/bridge.pid"
$running = $null
if(Test-Path $record) {
    $recordedId = [int](Get-Content -LiteralPath $record -Raw)
    $running = Get-CimInstance Win32_Process -Filter "ProcessId=$recordedId AND Name='node.exe'" |
        Where-Object { $_.CommandLine -match 'bridge\.mjs"?$' }
}
if($Action -eq "status") {
    if($running) { Write-Output "HoneyBear PID $($running.ProcessId) http://127.0.0.1:18080/" }
    else { Write-Output "HoneyBear stopped" }
    exit
}
if($running -and $Action -in @("stop","restart")) {
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($running.ProcessId) AND Name='ssh.exe'" |
        Where-Object { $_.CommandLine -match '127\.0\.0\.1:18003:127\.0\.0\.1:18003' }
    Stop-Process -Id $running.ProcessId
    foreach($child in $children) { Stop-Process -Id $child.ProcessId -ErrorAction SilentlyContinue }
    $running=$null
}
if($Action -eq "stop") { exit }
if(!$running) {
    if($Device) {
        if(!$LanIP) {throw "Supply -LanIP with -Device or set both values in .env"}
        if(!(Get-NetIPAddress -IPAddress $LanIP -ErrorAction SilentlyContinue)) { throw "LAN IP not found" }
        $env:BEAR_DEVICE=$Device
        $env:BEAR_LAN=$LanIP
    }
    if(!(Test-Path node_modules/ws)) {
        npm.cmd ci --ignore-scripts --no-audit --no-fund
        if($LASTEXITCODE) { throw "npm ci failed" }
    }
    $process=Start-Process -WindowStyle Hidden -FilePath node -ArgumentList "bridge.mjs" -WorkingDirectory $PSScriptRoot -RedirectStandardOutput "$PSScriptRoot\.cache\bridge.log" -RedirectStandardError "$PSScriptRoot\.cache\bridge.err" -PassThru
    Start-Sleep -Seconds 2
    if ($process.HasExited) { throw (Get-Content .cache/bridge.err -Raw) }
    Set-Content -LiteralPath $record -Value $process.Id
}
Write-Output "HoneyBear http://127.0.0.1:18080/"
Get-Content .cache/bridge.log
