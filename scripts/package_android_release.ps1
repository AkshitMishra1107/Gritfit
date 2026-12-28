param([string]$Version='0.10.0',[int]$VersionCode=11,[string]$CoachOrigin='https://gritfit-coach-proxy.akshitmishra117.workers.dev')
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $PSScriptRoot
if((Get-Location).Path -ne $taskRoot){throw 'Run this script from the Gritfit checkout root.'}
if($Version -notmatch '^\d+\.\d+\.\d+$'){throw 'Use a numeric release version.'}
$env:JAVA_HOME=Join-Path $taskRoot '.tools/java/jdk17.0.21_1'
$env:PATH=(Join-Path $env:JAVA_HOME 'bin')+';'+$env:PATH
$python=Join-Path $taskRoot '.venv/Scripts/python.exe'
$aapt=Join-Path $taskRoot '.tools/android-sdk/build-tools/35.0.0/aapt.exe'
$source=Join-Path $taskRoot 'android/app/build/outputs/apk/release/app-release-unsigned.apk'
$badging=& $aapt dump badging $source
if($LASTEXITCODE -ne 0 -or -not ($badging -match "versionCode='$VersionCode' versionName='$([regex]::Escape($Version))'")){throw 'Unexpected release version.'}
if(-not ($badging -match "native-code: 'arm64-v8a' 'armeabi-v7a'")){throw 'Missing phone architectures.'}
& $python scripts/verify_android_bundle.py $source --coach-origin $CoachOrigin
if($LASTEXITCODE -ne 0){throw 'Unsigned package verification failed.'}
$output=Join-Path $taskRoot "dist/gritfit-$Version.apk"
& $python scripts/sign_apk.py $source --signer .tools/android-sdk/build-tools/35.0.0/lib/apksigner.jar --output $output --require-existing-key --expected-certificate-sha256 3d01773f6c61da028d4c4b41b3d321468684d36720b8c3511cc91c4958fae218
if($LASTEXITCODE -ne 0){throw 'Release signing failed.'}
& $python scripts/verify_android_bundle.py $output --coach-origin $CoachOrigin
if($LASTEXITCODE -ne 0){throw 'Signed package verification failed.'}
Copy-Item -LiteralPath $output -Destination (Join-Path $taskRoot 'dist/gritfit.apk')
if(Test-Path -LiteralPath "$output.idsig"){Copy-Item -LiteralPath "$output.idsig" -Destination (Join-Path $taskRoot 'dist/gritfit.apk.idsig')}
$taskHash=(Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLower()
Set-Content -LiteralPath (Join-Path $taskRoot 'dist/gritfit.apk.sha256') -Value ($taskHash+'  gritfit.apk') -Encoding ascii
Write-Output "Verified signed $Version APK. SHA256: $taskHash"
