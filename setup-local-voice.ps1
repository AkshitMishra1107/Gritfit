param([ValidateSet('en','hi')][string]$Language = 'en', [string]$PythonExe = 'python')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$gritfitVoicePython = Join-Path $PSScriptRoot '.voice-venv\Scripts\python.exe'
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { throw 'Install free FFmpeg first and add it to PATH.' }
if (-not (Test-Path -LiteralPath $gritfitVoicePython)) {
    $gritfitVoiceVersion = & $PythonExe -c 'import sys; print(str(sys.version_info.major)+"."+str(sys.version_info.minor))'
    if ($gritfitVoiceVersion -ne '3.11') { throw 'The optional Chatterbox environment requires Python 3.11. Pass -PythonExe with that interpreter. The standalone Android app does not require this setup.' }
    & $PythonExe -m venv .voice-venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11 is recommended for the optional voice environment.' }
}
$gritfitVoiceVersion = & $gritfitVoicePython -c 'import sys; print(str(sys.version_info.major)+"."+str(sys.version_info.minor))'
if ($gritfitVoiceVersion -ne '3.11') { throw 'This voice environment uses the wrong Python version. Recreate only .voice-venv with Python 3.11. The Android app does not need it.' }
Write-Host 'Installing free local voice software and model weights. Downloads can use several GB.'
Write-Host 'No voice recording or saved account is uploaded. Inference runs on your own computer.'
& $gritfitVoicePython -m pip install -r requirements-voice.txt
if ($LASTEXITCODE -ne 0) { throw 'Local voice installation failed. The regular app and original recording still work.' }
$env:GRITFIT_LOCAL_VOICE_CACHE = Join-Path $PSScriptRoot '.voice-models'
& $gritfitVoicePython scripts/local_voice_worker.py --prepare --language $Language --allow-download
if ($LASTEXITCODE -ne 0) { throw 'The free voice models could not be prepared. Check the local voice guide.' }
Write-Host 'Models prepared. Add this private setting to .env, then restart Gritfit:'
Write-Host ('GRITFIT_LOCAL_VOICE_PYTHON="{0}"' -f $gritfitVoicePython)
Write-Host 'Keep GRITFIT_LOCAL_VOICE_ALLOW_DOWNLOAD=false for normal offline generation.'
