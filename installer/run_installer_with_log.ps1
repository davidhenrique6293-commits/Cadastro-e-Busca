$log = Join-Path $env:TEMP 'installer_gui.log'
if (Test-Path $log) { Remove-Item $log -Force }
$arg = "/LOG=$log"
$installer = Join-Path $PSScriptRoot 'Output\SistemaEscolar_Installer.exe'
if (-not (Test-Path $installer)) { Write-Error "Installer not found: $installer"; exit 2 }
Start-Process -FilePath $installer -ArgumentList $arg -Wait -PassThru | Out-Null
Write-Output '---INSTALLER LOG START---'
if (Test-Path $log) { Get-Content $log -Raw } else { Write-Output "Log not found: $log" }
Write-Output '---INSTALLER LOG END---'
