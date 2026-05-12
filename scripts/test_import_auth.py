import os
import tempfile
import pandas as pd
import sys
import importlib.util
import types

src_path = os.path.join(os.getcwd(), 'src')
pkg = types.ModuleType('src')
pkg.__path__ = [src_path]
sys.modules['src'] = pkg

db_path = os.path.join(src_path, 'db.py')
spec_db = importlib.util.spec_from_file_location('src.db', db_path)
db = importlib.util.module_from_spec(spec_db)
sys.modules['src.db'] = db
spec_db.loader.exec_module(db)

imp_path = os.path.join(src_path, 'importer.py')
spec_imp = importlib.util.spec_from_file_location('src.importer', imp_path)
importer = importlib.util.module_from_spec(spec_imp)
sys.modules['src.importer'] = importer
spec_imp.loader.exec_module(importer)

print('Starting test_import_auth')
eff = db.get_effective_db_key()
res = db.get_restricted_db_key()
print('effective_key_len=', len(eff) if eff else None)
print('restricted_key_len=', len(res) if res else None)

df = pd.DataFrame([
    {'name': 'Teste Aluno 1', 'mother_name': 'Mae 1', 'rg': 'RG1', 'cpf': 'CPF1', 'rm': 'RM1', 'birthdate': '2000-01-01', 'box': '1'},
    {'name': 'Teste Aluno 2', 'mother_name': 'Mae 2', 'rg': 'RG2', 'cpf': 'CPF2', 'rm': 'RM2', 'birthdate': '2001-02-02', 'box': '2'},
])

tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
tmp_path = tmp.name
tmp.close()

with pd.ExcelWriter(tmp_path, engine='openpyxl') as writer:
    df.to_excel(writer, index=False)

print('Created sample excel at', tmp_path)

# Target DB path: prefer LocalAppData copy created by installer
appdata = os.getenv('LOCALAPPDATA') or os.path.expanduser('~')
db_folder = os.path.join(appdata, 'SistemaEscolar')
students_db = os.path.join(db_folder, 'students.db')
print('Using students DB at', students_db)

n = importer.import_students_from_excel(tmp_path, students_db)
print('Imported rows:', n)

# Query DB to confirm count
conn = db.get_conn(students_db)
cur = conn.cursor()
cur.execute('SELECT count(*) FROM students')
cnt = cur.fetchone()[0]
conn.close()
print('Total students in DB:', cnt)

# Cleanup temp excel
try:
    os.remove(tmp_path)
except Exception:
    pass

print('Test finished')
