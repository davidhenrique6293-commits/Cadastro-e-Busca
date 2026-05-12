# Build script para gerar o executável com PyInstaller
# Uso: abra o PowerShell no diretório do projeto e execute:
# .\.venv\Scripts\Activate.ps1
# .\build_exe.ps1

$ErrorActionPreference = 'Stop'
Write-Output "Iniciando build com PyInstaller..."

# opções recomendadas:
# - --onefile: gera um único executável que não precisa da pasta dist\<name> (bom para distribuir)
# - --onedir: facilita depuração e inclusão de arquivos estáticos
# - --windowed: aplica GUI sem console
# - --noconfirm, --clean: limpa builds anteriores
# - --add-data para incluir students_template.db e outros recursos

# Parâmetro simples para escolher modo de build: OneFile por padrão
$name = 'SistemaEscolar_final'
$oneFile = $true
# Generate icon if missing
$iconPath = Join-Path (Get-Location) 'icon.ico'
$makeIconScript = Join-Path (Get-Location) 'tools\make_icon.py'
if (-Not (Test-Path $iconPath)) {
	if (Test-Path $makeIconScript) {
		Write-Output "Gerando ícone via $makeIconScript"
		& .\.venv\Scripts\python.exe $makeIconScript
	}
}
# Inclui arquivos estáticos úteis no executável (--add-data) para facilitar a distribuição
# Não incluímos DB de produção sensível, apenas templates se existirem em src\

# inclui sqlcipher.exe se existir em dist\bin
$sqlcipherPath = Join-Path (Get-Location) 'dist\bin\sqlcipher.exe'
$addBinary = $null
if (Test-Path $sqlcipherPath) {
	Write-Output "Incluindo sqlcipher CLI em build: $sqlcipherPath"
	$addBinary = (Resolve-Path $sqlcipherPath).Path + ';bin'
}

$iconArg = $null
if (Test-Path $iconPath) {
	$iconArg = $iconPath
}

# diretórios de saída temporários para evitar conflitos com pastas travadas
$distPath = Join-Path (Get-Location) 'dist\SistemaEscolar_final'
$workPath = Join-Path (Get-Location) 'build\SistemaEscolar_final'

# monta array de argumentos para evitar problemas de escape
if ($oneFile) {
	$buildMode = '--onefile'
} else {
	$buildMode = '--onedir'
}

$pyArgs = @($buildMode,'--noconfirm','--clean','--windowed','--name',$name,'--distpath',$distPath,'--workpath',$workPath)
if ($addBinary) { $pyArgs += @('--add-binary', $addBinary) }
if ($iconArg) { $pyArgs += @('--icon', $iconArg) }

# adiciona README e ícone como dados para garantir que fiquem acessíveis quando necessário
$readme = Join-Path (Get-Location) 'README_MINIMAL.txt'
if (Test-Path $readme) { $pyArgs += @('--add-data', ($readme + ';.')) }
if (Test-Path $iconPath) { $pyArgs += @('--add-data', ($iconPath + ';.')) }

# inclui templates de DB se existirem
$students = Join-Path (Get-Location) 'src\students.db'
$teachers = Join-Path (Get-Location) 'src\teachers.db'
if (Test-Path $students) { $pyArgs += @('--add-data', ($students + ';.')) }
if (Test-Path $teachers) { $pyArgs += @('--add-data', ($teachers + ';.')) }

Write-Output "Executando: pyinstaller $($pyArgs -join ' ') painel.py"
& pyinstaller @pyArgs 'painel.py'

Write-Output "Build concluído. Resultado em dist\$name"