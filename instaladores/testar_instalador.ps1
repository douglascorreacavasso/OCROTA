$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $root
$compiler = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (-not (Test-Path $compiler)) {
    choco install innosetup --no-progress -y
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup installation failed' }
}
if (-not (Test-Path $compiler)) { throw 'Inno Setup compiler missing' }
$payload = Join-Path $root 'dist\OCROTA'
if (-not (Test-Path (Join-Path $payload 'OCROTA.exe'))) { throw 'Frozen app missing' }
$logs = Join-Path $root 'evidencias-installer'
New-Item -ItemType Directory -Force $logs | Out-Null

function Build-Setup([string]$Version, [string]$Name) {
    Set-Content -LiteralPath (Join-Path $payload 'package-version.txt') -Value $Version -Encoding ascii
    & $compiler "/DPackageVersion=$Version" "/DOutputFile=$Name" 'instaladores\ocrota.iss' | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "ISCC failed: $Version" }
    $file = Join-Path $root "dist\installer\$Name.exe"
    if (-not (Test-Path $file -PathType Leaf)) { throw "Missing installer: $file" }
    return $file
}
function Invoke-Setup([string]$Exe, [string]$Log, [string[]]$Extra = @(), [bool]$ExpectSuccess = $true) {
    $arguments = @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/NOICONS',('/LOG="' + (Join-Path $logs $Log) + '"')) + $Extra
    $process = Start-Process -FilePath $Exe -ArgumentList $arguments -Wait -PassThru
    if ($ExpectSuccess -and $process.ExitCode -ne 0) { throw "Setup failed: $Log ($($process.ExitCode))" }
    if (-not $ExpectSuccess -and $process.ExitCode -eq 0) { throw "Setup unexpectedly succeeded: $Log" }
}
function Confirm-Version([string]$Expected) {
    $installed = Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.OCROTA_is1'
    if ($installed.DisplayVersion -ne $Expected) { throw "Wrong registry version: $($installed.DisplayVersion)" }
    $marker = (Get-Content -Raw -LiteralPath (Join-Path $target 'package-version.txt')).Trim()
    if ($marker -ne $Expected) { throw "Wrong installed payload: $marker" }
    if (-not (Test-Path (Join-Path $target 'OCROTA.exe'))) { throw 'Installed executable missing' }
    if ((Get-Content -Raw -LiteralPath $fixture).Trim() -ne 'PTSA synthetic user data') { throw 'User data lost' }
}

$old = Build-Setup '0.1.0' 'OCROTA-baseline-fixture'
$new = Build-Setup '0.1.1' 'Instalar_Windows'
$target = Join-Path $env:RUNNER_TEMP 'OCROTA teste instalado'
$data = Join-Path $env:RUNNER_TEMP 'OCROTA dados sinteticos'
New-Item -ItemType Directory -Force $data | Out-Null
$fixture = Join-Path $data 'projeto.txt'
Set-Content -LiteralPath $fixture -Value 'PTSA synthetic user data'
# Clean installation in a custom path; update and repair must reuse it.
Invoke-Setup $old '01-install.log' @(('/DIR="' + $target + '"'))
Confirm-Version '0.1.0'
Invoke-Setup $new '02-update.log'
Confirm-Version '0.1.1'
# Same installer repairs missing payload.
Remove-Item -LiteralPath (Join-Path $target 'package-version.txt')
Invoke-Setup $new '03-repair.log'
Confirm-Version '0.1.1'
# Older installer must not overwrite the current installation.
Invoke-Setup $old '04-downgrade.log' @() $false
Confirm-Version '0.1.1'
# Run real frozen program, not source imports.
python programa/ferramentas/validar_pacote.py (Join-Path $target 'OCROTA.exe') --out (Join-Path $logs 'aplicativo')
if ($LASTEXITCODE -ne 0) { throw 'Installed application validation failed' }
$uninstaller = Join-Path $target 'unins000.exe'
if (-not (Test-Path $uninstaller)) { throw 'Uninstaller missing' }
Invoke-Setup $uninstaller '05-uninstall.log'
if (Test-Path (Join-Path $target 'OCROTA.exe')) { throw 'Uninstall left main executable' }
if ((Get-Content -Raw -LiteralPath $fixture).Trim() -ne 'PTSA synthetic user data') { throw 'External fixture removed' }
if (Test-Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorreaCavasso.OCROTA_is1') { throw 'Uninstall registry remains' }
Get-FileHash -Algorithm SHA256 -LiteralPath $new | Format-List | Out-File (Join-Path $logs 'SHA256.txt')
'PASS: clean install; upgrade; repair; downgrade blocked; installed app smoke and pipeline; uninstall; external synthetic fixture retained.' | Set-Content (Join-Path $logs 'resultado.txt')
