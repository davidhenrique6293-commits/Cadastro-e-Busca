Param(
    [int]$Port = 8000
)

$ErrorActionPreference = 'Stop'
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$outDir = Join-Path $scriptDir 'Output'
if (-not (Test-Path $outDir)) { New-Item -ItemType Directory -Path $outDir | Out-Null }

$srcTest = Join-Path $scriptDir 'test_installer.ps1'
if (Test-Path $srcTest) {
    Copy-Item -Force $srcTest $outDir
    Write-Output "Copied test_installer.ps1 to $outDir"
} else {
    Write-Output "test_installer.ps1 not found in $scriptDir"
}

# find python
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Python not found in PATH. Install Python or add to PATH and retry."
    exit 2
}

# start http server in background
$startInfo = @{ FilePath = $pythonCmd.Path; ArgumentList = @('-m','http.server',$Port,'--bind','0.0.0.0'); WorkingDirectory = $outDir; WindowStyle='Hidden' }
$proc = Start-Process @startInfo -PassThru
Start-Sleep -Seconds 1
Write-Output "Started HTTP server (PID=$($proc.Id)) serving: $outDir on port $Port"

# try to get a suitable IPv4 address
$ip = $null
try {
    $ip = Get-NetIPAddress -AddressFamily IPv4 -PrefixOrigin DHCP,Manual -ErrorAction SilentlyContinue |
        Where-Object { ($_.IPAddress -ne '127.0.0.1') -and ($_.IPAddress -notlike '169.*') -and ($_.InterfaceOperationalStatus -eq 'Up') } |
        Select-Object -First 1 -ExpandProperty IPAddress -ErrorAction SilentlyContinue
} catch { }
if (-not $ip) {
    try {
        $ip = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object { ($_.IPAddress -ne '127.0.0.1') -and ($_.InterfaceOperationalStatus -eq 'Up') } |
            Select-Object -First 1 -ExpandProperty IPAddress -ErrorAction SilentlyContinue
    } catch { }
}
if (-not $ip) { $ip = 'HOST_IP' }

Write-Output "Host IP (use this on the VM): $ip"

Write-Output "--- Comandos para a VM (cole no PowerShell da VM e substitua HOST_IP se necessário) ---"
Write-Output "New-Item -Path C:\\Temp\\installer_test -ItemType Directory -Force"
Write-Output "cd C:\\Temp\\installer_test"
Write-Output "`$hostIP = '$ip'"
Write-Output "Invoke-WebRequest \"http://`$hostIP:$Port/installer/Output/SistemaEscolar_Installer.exe\" -OutFile .\\SistemaEscolar_Installer.exe"
Write-Output "Invoke-WebRequest \"http://`$hostIP:$Port/installer/Output/test_installer.ps1\" -OutFile .\\test_installer.ps1"
Write-Output "powershell -ExecutionPolicy Bypass -File .\\test_installer.ps1 -InstallerPath .\\SistemaEscolar_Installer.exe -Silent"

Write-Output "--- Para parar o servidor no host ---"
Write-Output "Stop-Process -Id $($proc.Id) -Force"

Write-Output "If you need to show the server log, check files in: $outDir"
