Param(
    [string]$InstallerPath = ".\SistemaEscolar_Installer.exe",
    [switch]$Silent
)

$ResultFile = "C:\installer_test_result.txt"
Remove-Item -Force -ErrorAction SilentlyContinue $ResultFile

function Write-Log($msg){ $line = "$(Get-Date -Format o) - $msg"; Write-Output $line; Add-Content -Path $ResultFile -Value $line }

Write-Log "Starting installer test. InstallerPath=$InstallerPath"

if (-not (Test-Path $InstallerPath)) { Write-Log "Installer not found: $InstallerPath"; exit 2 }

# Run installer
$installArgs = @('/LOG="$env:TEMP\installer_run.log"')
if ($Silent) { $installArgs = @('/VERYSILENT','/NORESTART','/LOG="$env:TEMP\installer_run.log"') }

Write-Log "Running installer with args: $($installArgs -join ' ')"
Start-Process -FilePath (Resolve-Path $InstallerPath).Path -ArgumentList $installArgs -Wait -NoNewWindow
Write-Log "Installer process finished."

# Paths to check
$programExe = Join-Path $env:ProgramFiles "Sistema Escolar\SistemaEscolar_final.exe"
$dbPath = Join-Path $env:LOCALAPPDATA "SistemaEscolar\students.db"

if (Test-Path $programExe) { Write-Log "Program installed: $programExe" } else { Write-Log "Program EXE missing: $programExe" }

if (Test-Path $dbPath) {
    $size = (Get-Item $dbPath).Length
    Write-Log "DB exists: $dbPath (size=$size)"

    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        Write-Log "Python found: $($pythonCmd.Path). Inspecting DB schema and row count..."
        $tmpPy = Join-Path $env:TEMP "inspect_db.py"
        $pyCode = @'
import sqlite3, os, sys
p = r"'" + r"$dbPath" + r"'"
if not os.path.exists(p):
    print('MISSING')
    sys.exit(1)
conn = sqlite3.connect(p)
cur = conn.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cur.fetchall()
print('TABLES:' + ','.join(t[0] for t in tables))
try:
    cur.execute('SELECT count(*) FROM students;')
    print('STUDENTS_COUNT:' + str(cur.fetchone()[0]))
except Exception as e:
    print('STUDENTS_COUNT:ERROR:' + str(e))
conn.close()
'@
        Set-Content -Path $tmpPy -Value $pyCode -Encoding UTF8
        try {
            $pyOut = & python $tmpPy 2>&1
            Add-Content -Path $ResultFile -Value $pyOut
            Write-Log "Python inspection finished."
        } catch {
            Write-Log "Python inspection failed: $_"
        } finally {
            Remove-Item -Force $tmpPy -ErrorAction SilentlyContinue
        }
    } else {
        Write-Log "Python not found. Skipping DB content inspection."
    }
} else {
    Write-Log "DB missing: $dbPath"
}

Write-Log "Installer test finished."

# exit code: 0 if both exe and db present, else 1
if ((Test-Path $programExe) -and (Test-Path $dbPath)) { exit 0 } else { exit 1 }
