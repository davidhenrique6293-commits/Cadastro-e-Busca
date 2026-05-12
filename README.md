# Sistema Escolar

Um sistema de cadastro e busca para alunos e professores, desenvolvido em Python com Tkinter. Inclui suporte a encriptação de banco de dados usando SQLCipher.

## Funcionalidades

- Cadastro de alunos e professores
- Busca por nome, RM, RG, CPF, nome da mãe
- Interface gráfica intuitiva
- Autenticação com senha
- Suporte a bancos de dados encriptados
- Modo restrito para usuários limitados

## Requisitos

- Python 3.8+
- Tkinter (incluído no Python padrão)
- SQLite3 (incluído no Python)
- Opcional: SQLCipher para encriptação (pysqlcipher3 ou sqlcipher CLI)

## Instalação

1. Clone o repositório:
   ```bash
   git clone https://github.com/seu-usuario/sistema-escolar.git
   cd sistema-escolar
   ```

2. Crie um ambiente virtual:
   ```bash
   python -m venv .venv
   # No Windows:
   .\.venv\Scripts\activate
   # No Linux/Mac:
   source .venv/bin/activate
   ```

3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

Execute o aplicativo:
```bash
python painel.py
```

### Funcionalidades da Interface

- **Modo Aluno/Professor**: Alterne entre cadastro de alunos ou professores.
- **Cadastro**: Preencha os campos e clique em "Cadastrar".
- **Busca**: Digite termos de busca e selecione o campo (ou "Todos").
- **Editar/Excluir**: Clique duplo em um registro na tabela para editar ou excluir.

### Autenticação

Na primeira execução, defina uma senha. Para acesso restrito, use uma senha diferente.

## Build e Distribuição

Para gerar um executável standalone:

1. Instale PyInstaller:
   ```bash
   pip install pyinstaller
   ```

2. Execute o script de build:
   ```bash
   .\build_exe.ps1  # Windows
   ```

Para gerar um instalador (requere Inno Setup):
```bash
.\build_installer.ps1  # Windows
```

## Estrutura do Projeto

- `painel.py`: Ponto de entrada da aplicação
- `src/main.py`: Interface gráfica principal
- `src/db.py`: Funções de banco de dados
- `requirements.txt`: Dependências Python
- `build_exe.ps1`: Script para gerar executável
- `build_installer.ps1`: Script para gerar instalador
- `installer/`: Arquivos do instalador