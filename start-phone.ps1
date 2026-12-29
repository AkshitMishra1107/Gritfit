param([ValidateRange(1024,65535)][int]$Port = 8000)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$gritfitPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $gritfitPython)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11 or newer, then try again.' }
}
& $gritfitPython -c 'import fastapi, uvicorn, httpx, cryptography, tzdata'
if ($LASTEXITCODE -ne 0) {
    & $gritfitPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'The free app dependencies could not be installed.' }
}
$env:GRITFIT_FREE_ONLY = 'true'
$env:GRITFIT_ENABLE_EXTERNAL = 'false'
$gritfitAddresses = [System.Net.Dns]::GetHostAddresses([System.Net.Dns]::GetHostName()) |
    Where-Object { $_.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork -and
        ($_.IPAddressToString -match '^(192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)') }
Write-Host 'Connect your Android phone to the same Wi-Fi, open Gritfit and enter your laptop address:'
foreach ($gritfitAddress in $gritfitAddresses) { Write-Host ('  http://{0}:{1}' -f $gritfitAddress.IPAddressToString,$Port) }
Write-Host 'Choose the address for your Wi-Fi connection. Keep this window and your laptop running.'
Write-Host 'If Windows asks for network access, allow your private home network.'
Write-Host 'This is your personal saved workspace. Use share-demo.ps1 for disposable public demonstrations.'
& $gritfitPython run.py --host 0.0.0.0 --port $Port
