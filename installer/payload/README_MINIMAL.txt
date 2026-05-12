Sistema Escolar — Instruções mínimas para build/instalador

1) Preparar ambiente
- Ative o venv: .\.venv\Scripts\Activate.ps1
- Instale dependências: pip install -r requirements.txt
- Instale PyInstaller: pip install pyinstaller

2) Copiar DB template (já incluído no repo em src/students.db.bak)
- Já copiado para: dist\students_template.db (se presente)

3) Gerar executável
- Execute: .\build_exe.ps1
- Resultado: dist\SistemaEscolar_final\SistemaEscolar_final.exe

4) Gerar instalador (requere Inno Setup)
- Abra o Inno Setup Compiler e carregue installer\SistemaEscolar_installer.iss
- Ou rode: .\build_installer.ps1
- Resultado: pasta Output\ com o instalador

Observações
- Se usar SQLCipher, inclua o binário em dist\bin e ajuste os parâmetros do build.
- Teste em máquinas limpas antes de distribuir.
