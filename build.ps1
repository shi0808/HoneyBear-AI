param([Parameter(Mandatory=$true)][string]$LanIP)
$ErrorActionPreference="Stop"
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force release | Out-Null
$image="espressif/idf@sha256:19154d116552b14a64c7a77ee8116a6a2110698ac57202acd43ed68b715419a5"
docker run --rm -e "BEAR_LAN=$LanIP" -v "$($PWD.Path)/device:/device:ro" -v "$($PWD.Path)/release:/out" -v honeybear_idf_cache:/root/.cache -w /work $image bash /device/build.sh
if ($LASTEXITCODE) { throw "Build failed" }
