# Script para compilar o instalador com Inno Setup (ISCC)
# Requer Inno Setup instalado. Ajuste o caminho de ISCC.exe se necessário.

param(
    [string]$DownloadUrl = ''
)

$iss = "installer\SistemaEscolar_installer.iss"
$inno = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if (-Not (Test-Path $inno)) {
    Write-Output "ISCC.exe não encontrado em: $inno. Abra o Inno Setup Compiler manualmente e compile o .iss"
    Exit 1
}

# Cria pasta payload onde colocamos os artefatos que o instalador irá embalar
$payload = Join-Path (Get-Location) 'installer\payload'
if (Test-Path $payload) { Remove-Item -Recurse -Force $payload }
New-Item -ItemType Directory -Path $payload | Out-Null

# Detecta build do PyInstaller: suporte a --onefile (exe único) e --onedir (pasta com exe)
$exeName = 'SistemaEscolar_final.exe'
$onefilePath = Join-Path (Get-Location) ('dist\SistemaEscolar_final\' + $exeName)
$onedirFolder = Join-Path (Get-Location) 'dist\SistemaEscolar_final\SistemaEscolar_final'
if (Test-Path $onefilePath) {
    Copy-Item $onefilePath -Destination $payload
} elseif (Test-Path $onedirFolder) {
    Copy-Item (Join-Path $onedirFolder '*') -Destination $payload -Recurse
} else {
    Write-Output "Build não encontrado em dist\. Rode build_exe.ps1 antes de criar o instalador."; Exit 1
}

# Copia arquivos estáticos opcionais para o payload
$readme = Join-Path (Get-Location) 'README_MINIMAL.txt'
if (Test-Path $readme) { Copy-Item $readme -Destination $payload }
$icon = Join-Path (Get-Location) 'icon.ico'
if (Test-Path $icon) { Copy-Item $icon -Destination $payload }
if (Test-Path 'src\students.db') { Copy-Item 'src\students.db' -Destination $payload }
if (Test-Path 'src\teachers.db') { Copy-Item 'src\teachers.db' -Destination $payload }
# Inclui arquivo de chave restrita, se presente no repositório
if (Test-Path '.db_key_restricted') { Copy-Item '.db_key_restricted' -Destination $payload }

# Chama o Inno Setup Compiler apontando para o .iss
if ($DownloadUrl -ne '') {
    Write-Output "Compilando instalador com download remoto: $DownloadUrl"
    & "$inno" $iss "/dAppDownloadURL=$DownloadUrl"
} else {
    Write-Output "Compilando instalador sem URL de download (usar payload local)."
    & "$inno" $iss
}
Write-Output "Compilação do instalador requisitada. Verifique a pasta Output\."