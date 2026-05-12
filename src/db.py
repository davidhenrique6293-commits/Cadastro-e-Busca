import sqlite3
from typing import List, Dict
import os
import sys
import importlib
import shutil
import subprocess
import tempfile
import atexit
from types import SimpleNamespace


def _is_sqlite_file(path: str) -> bool:
    try:
        with open(path, 'rb') as f:
            header = f.read(16)
            return header.startswith(b'SQLite format 3\x00')
    except Exception:
        return False


def _find_sqlcipher_cli():
    try:
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            candidate = os.path.join(meipass, 'sqlcipher.exe')
            if os.path.isfile(candidate):
                return candidate
            candidate2 = os.path.join(meipass, 'bin', 'sqlcipher.exe')
            if os.path.isfile(candidate2):
                return candidate2
    except Exception:
        pass

    exe = shutil.which('sqlcipher')
    if exe:
        return exe
    common = [
        r'C:\msys64\mingw64\bin\sqlcipher.exe',
        r'C:\msys64\usr\bin\sqlcipher.exe',
        r'C:\Program Files\sqlcipher\sqlcipher.exe',
    ]
    for p in common:
        if os.path.isfile(p):
            return p
    return None


def _run_sqlcipher_cli(db_path: str, sql_commands: str, key: str):
    exe = _find_sqlcipher_cli()
    if not exe:
        return 2, '', 'sqlcipher CLI not found'
    cmds = f"PRAGMA key = '{key}';\n{sql_commands}\n.exit\n"
    proc = subprocess.run([exe, db_path], input=cmds.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out = proc.stdout.decode('utf-8', errors='ignore')
    err = proc.stderr.decode('utf-8', errors='ignore')
    return proc.returncode, out, err
 


_TEMP_DB_FILES: List[str] = []

_TEMP_DB_MAP = {}


class _ConnProxy:
    def __init__(self, conn, tmp_path):
        self._conn = conn
        self._tmp = tmp_path

    def cursor(self, *a, **kw):
        return self._conn.cursor(*a, **kw)

    def commit(self, *a, **kw):
        return self._conn.commit(*a, **kw)

    def rollback(self, *a, **kw):
        return self._conn.rollback(*a, **kw)

    def execute(self, *a, **kw):
        return self._conn.execute(*a, **kw)

    def executemany(self, *a, **kw):
        return self._conn.executemany(*a, **kw)

    def __getattr__(self, name):
        return getattr(self._conn, name)

    def close(self):
        try:
            try:
                self._conn.commit()
            except Exception:
                pass
            mapping = _TEMP_DB_MAP.get(self._tmp)
            if mapping:
                orig_path, orig_key = mapping
                try:
                    if os.path.exists(orig_path):
                        shutil.copy2(orig_path, orig_path + '.bak')
                except Exception:
                    pass
                exe = _find_sqlcipher_cli()
                if exe:
                    cmds = f"PRAGMA key = '';\nATTACH DATABASE '{orig_path}' AS encrypted KEY '{orig_key}';\nSELECT sqlcipher_export('encrypted');\nDETACH DATABASE encrypted;\n.exit\n"
                    try:
                        subprocess.run([exe, self._tmp], input=cmds.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    except Exception:
                        pass
        finally:
            try:
                self._conn.close()
            except Exception:
                pass


def _cleanup_temps():
    for p in list(_TEMP_DB_FILES):
        try:
            if os.path.exists(p):
                os.remove(p)
        except Exception:
            pass


atexit.register(_cleanup_temps)


def get_conn(db_path: str = 'students.db') -> sqlite3.Connection:
    key = None
    key = get_effective_db_key()

    sqlcipher_mod = None
    try:
        sqlcipher_mod = importlib.import_module('sqlcipher3.dbapi2')
    except Exception:
        try:
            sqlcipher_mod = importlib.import_module('pysqlcipher3.dbapi2')
        except Exception:
            sqlcipher_mod = None

    def _is_sqlite_file(path: str) -> bool:
        try:
            with open(path, 'rb') as f:
                header = f.read(16)
                return header.startswith(b'SQLite format 3\x00')
        except Exception:
            return False




    def _decrypt_to_temp_with_cli(src_path: str, key: str):
        exe = _find_sqlcipher_cli()
        if not exe:
            return None
        tmpf = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        tmpf.close()
        tmp_path = tmpf.name
        cmds = f"PRAGMA key = '{key}';\nATTACH DATABASE '{tmp_path}' AS plaintext KEY '';\nSELECT sqlcipher_export('plaintext');\nDETACH DATABASE plaintext;\n.exit\n"
        proc = subprocess.run([exe, src_path], input=cmds.encode('utf-8'), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            try:
                os.remove(tmp_path)
            except Exception:
                pass
            return None
        _TEMP_DB_FILES.append(tmp_path)
        _TEMP_DB_MAP[tmp_path] = (src_path, key)
        return tmp_path

    if os.path.exists(db_path):
        is_plain = _is_sqlite_file(db_path)
    else:
        is_plain = True

    if sqlcipher_mod and key and not is_plain:
        # Use SQLCipher driver when available and key provided. Do not set sqlite3.Row
        # as the sqlcipher module provides its own cursor types.
        conn = sqlcipher_mod.connect(db_path)
        cur = conn.cursor()
        try:
            cur.execute(f"PRAGMA key = '{key}';")
        except Exception:
            pass
        return conn

    if os.path.exists(db_path) and not is_plain:
        if not key:
            try:
                i = 0
                basebak = db_path + '.encrypted.bak'
                bak = basebak
                while os.path.exists(bak):
                    i += 1
                    bak = f"{basebak}.{i}"
                shutil.move(db_path, bak)
            except Exception:
                try:
                    import time
                    bak2 = db_path + '.encrypted.' + str(int(time.time())) + '.bak'
                    shutil.move(db_path, bak2)
                except Exception:
                    pass
            # cria novo DB plain vazio
            conn = sqlite3.connect(db_path)
            try:
                conn.row_factory = sqlite3.Row
            except Exception:
                pass
            return conn
        tmp = _decrypt_to_temp_with_cli(db_path, key)
        if tmp:
            conn = sqlite3.connect(tmp)
            conn.row_factory = sqlite3.Row
            return _ConnProxy(conn, tmp)
        else:
            raise RuntimeError('Banco encriptado detectado, mas não foi possível descriptografar: instale o driver SQLCipher (pysqlcipher3/sqlcipher3) ou o binário sqlcipher CLI.')

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = 'students.db') -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY,
        name TEXT,
        mother_name TEXT,
        rg TEXT,
        cpf TEXT,
        rm TEXT UNIQUE,
        birthdate TEXT,
        box TEXT
    )
    ''')
    cur.execute("PRAGMA table_info(students)")
    cols = [r[1] for r in cur.fetchall()]
    if 'mother_name' not in cols:
        try:
            cur.execute('ALTER TABLE students ADD COLUMN mother_name TEXT')
        except Exception:
            pass
    if 'cpf' not in cols:
        try:
            cur.execute('ALTER TABLE students ADD COLUMN cpf TEXT')
        except Exception:
            pass

    try:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='students_fts'")
        exists = cur.fetchone()
        if exists:
            try:
                cur.execute('DROP TABLE IF EXISTS students_fts')
            except Exception:
                pass
        cur.execute('CREATE VIRTUAL TABLE IF NOT EXISTS students_fts USING fts5(name, mother_name, rg, rm, cpf, birthdate, box)')
        cur.execute('INSERT INTO students_fts(rowid, name, mother_name, rg, rm, cpf, birthdate, box) SELECT id, name, mother_name, rg, rm, cpf, birthdate, box FROM students')
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


def set_db_key(key: str) -> None:
    try:
        keyring = importlib.import_module('keyring')
        keyring.set_password('SistemaEscolar', 'db_key', key)
    except Exception as e:
        raise RuntimeError('Não foi possível gravar a chave no keyring: ' + str(e))


def get_db_key() -> str:
    try:
        keyring = importlib.import_module('keyring')
        return keyring.get_password('SistemaEscolar', 'db_key')
    except Exception:
        return None


def set_restricted_db_key(key: str) -> None:
    try:
        keyring = importlib.import_module('keyring')
        keyring.set_password('SistemaEscolar', 'db_key_restricted', key)
    except Exception as e:
        raise RuntimeError('Não foi possível gravar a chave restrita no keyring: ' + str(e))


def get_effective_db_key() -> str:
    k = get_db_key()
    if k:
        return k
    k = os.environ.get('SISTEMA_DB_KEY')
    if k:
        return k
    try:
        appdata = os.getenv('LOCALAPPDATA') or os.path.expanduser('~')
        user_key_path = os.path.join(appdata, 'SistemaEscolar', '.db_key')
        if os.path.exists(user_key_path):
            with open(user_key_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        p = os.path.join(root, '.db_key')
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f:
                return f.read().strip()
    except Exception:
        pass
    return None


def get_restricted_db_key() -> str:
    try:
        keyring = importlib.import_module('keyring')
        kr = keyring.get_password('SistemaEscolar', 'db_key_restricted')
        if kr:
            return kr
    except Exception:
        pass
    k = os.environ.get('SISTEMA_DB_KEY_RESTRICTED')
    if k:
        return k
    try:
        appdata = os.getenv('LOCALAPPDATA') or os.path.expanduser('~')
        user_key_path = os.path.join(appdata, 'SistemaEscolar', '.db_key_restricted')
        if os.path.exists(user_key_path):
            with open(user_key_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        common = os.getenv('PROGRAMDATA') or os.getenv('ALLUSERSPROFILE')
        if common:
            common_key_path = os.path.join(common, 'SistemaEscolar', '.db_key_restricted')
            if os.path.exists(common_key_path):
                with open(common_key_path, 'r', encoding='utf-8') as f:
                    return f.read().strip()
        # Fallback: check for .db_key_restricted next to the application (legacy)
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        p = os.path.join(root, '.db_key_restricted')
        if os.path.exists(p):
            with open(p, 'r', encoding='utf-8') as f:
                return f.read().strip()
    except Exception:
        pass
    return None


def clear_db_key() -> None:
    try:
        keyring = importlib.import_module('keyring')
        keyring.delete_password('SistemaEscolar', 'db_key')
    except Exception:
        pass


def add_student(db_path: str, name: str, mother_name: str, rg: str, cpf: str, rm: str, birthdate: str, box: str) -> None:
    try:
        debug_prefix = f"add_student: db={db_path} rm={rm}"
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_effective_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada (keyring/env/.db_key)')
            ins = f"INSERT OR REPLACE INTO students (name, mother_name, rg, cpf, rm, birthdate, box) VALUES ('{name.replace("'","''")}', '{mother_name.replace("'","''")}', '{rg.replace("'","''")}', '{cpf.replace("'","''")}', '{rm.replace("'","''")}', '{birthdate.replace("'","''")}', '{box.replace("'","''")}');"
            code, out, err = _run_sqlcipher_cli(db_path, ins, k)
            
            try:
                fts_sql = "INSERT OR REPLACE INTO students_fts(rowid, name, mother_name, rg, rm, cpf, birthdate, box) SELECT id, name, mother_name, rg, rm, cpf, birthdate, box FROM students WHERE rm = '%s';" % rm.replace("'","''")
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception as e:
        pass
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('INSERT OR REPLACE INTO students (name, mother_name, rg, cpf, rm, birthdate, box) VALUES (?,?,?,?,?,?,?)',
                (name, mother_name, rg, cpf, rm, birthdate, box))
    lastrow = cur.lastrowid
    try:
        cur.execute('INSERT OR REPLACE INTO students_fts(rowid, name, mother_name, rg, rm, cpf, birthdate, box) VALUES (?,?,?,?,?,?,?,?)',
                    (lastrow, name, mother_name, rg, rm, cpf, birthdate, box))
    except Exception:
        pass
    conn.commit()
    conn.close()


def get_student_by_id(db_path: str, rowid: int):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('SELECT id as rowid, name, mother_name, rg, cpf, rm, birthdate, box FROM students WHERE id = ?', (rowid,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None


def update_student(db_path: str, rowid: int, name: str, mother_name: str, rg: str, cpf: str, rm: str, birthdate: str, box: str):
    try:
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada no keyring')
            upd = f"UPDATE students SET name='{name.replace("'","''")}', mother_name='{mother_name.replace("'","''")}', rg='{rg.replace("'","''")}', cpf='{cpf.replace("'","''")}', rm='{rm.replace("'","''")}', birthdate='{birthdate.replace("'","''")}', box='{box.replace("'","''")}' WHERE id={rowid};"
            code, out, err = _run_sqlcipher_cli(db_path, upd, k)
            try:
                fts_sql = "INSERT OR REPLACE INTO students_fts(rowid, name, mother_name, rg, rm, cpf, birthdate, box) SELECT id, name, mother_name, rg, rm, cpf, birthdate, box FROM students WHERE id = %d;" % rowid
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception:
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('UPDATE students SET name=?, mother_name=?, rg=?, cpf=?, rm=?, birthdate=?, box=? WHERE id=?',
                (name, mother_name, rg, cpf, rm, birthdate, box, rowid))
    try:
        cur.execute('INSERT OR REPLACE INTO students_fts(rowid, name, mother_name, rg, rm, cpf, birthdate, box) VALUES (?,?,?,?,?,?,?,?)',
                    (rowid, name, mother_name, rg, rm, cpf, birthdate, box))
    except Exception:
        pass
    conn.commit()
    conn.close()


def delete_student(db_path: str, rowid: int) -> None:
    try:
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_effective_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada (keyring/env/.db_key)')
            dele = f"DELETE FROM students WHERE id = {int(rowid)};"
            code, out, err = _run_sqlcipher_cli(db_path, dele, k)
            try:
                fts_sql = f"DELETE FROM students_fts WHERE rowid = {int(rowid)};"
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception:
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('DELETE FROM students WHERE id = ?', (rowid,))
    try:
        cur.execute('DELETE FROM students_fts WHERE rowid = ?', (rowid,))
    except Exception:
        pass
    conn.commit()
    conn.close()


def search_students(db_path: str, q: str) -> List[Dict]:
    conn = get_conn(db_path)
    cur = conn.cursor()
    results = []
    q = q.strip()
    if not q:
        cur.execute('SELECT id as rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students')
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results

    try:
        cur.execute('SELECT rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students_fts WHERE students_fts MATCH ?', (q + '*',))
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results
    except Exception:
        likeq = '%' + q + '%'
        cur.execute('SELECT id as rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students WHERE name LIKE ? OR rm LIKE ? OR rg LIKE ? OR mother_name LIKE ? OR cpf LIKE ?',
                    (likeq, likeq, likeq, likeq, likeq))
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results


def search_by_field(db_path: str, field: str, q: str) -> List[Dict]:
    allowed = {'name', 'rm', 'rg', 'mother_name', 'cpf', 'box'}
    if field not in allowed:
        raise ValueError('Campo de busca inválido')
    conn = get_conn(db_path)
    cur = conn.cursor()
    q = q.strip()
    if not q:
        conn = get_conn(db_path)
        cur = conn.cursor()
        cur.execute('SELECT id as rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students')
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results
    likeq = '%' + q + '%'
    try:
        cur.execute(f"SELECT rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students_fts WHERE {field} MATCH ?", (q + '*',))
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results
    except Exception:
        cur.execute(f"SELECT id as rowid, name, mother_name, rg, rm, cpf, birthdate, box FROM students WHERE {field} LIKE ?", (likeq,))
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results


def init_teachers_db(db_path: str = 'teachers.db') -> None:
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS teachers (
        id INTEGER PRIMARY KEY,
        name TEXT,
        mother_name TEXT,
        rg TEXT,
        cpf TEXT,
        birthdate TEXT,
        box TEXT
    )
    ''')
    cur.execute("PRAGMA table_info(teachers)")
    cols = [r[1] for r in cur.fetchall()]
    if 'mother_name' not in cols:
        try:
            cur.execute('ALTER TABLE teachers ADD COLUMN mother_name TEXT')
        except Exception:
            pass
    if 'cpf' not in cols:
        try:
            cur.execute('ALTER TABLE teachers ADD COLUMN cpf TEXT')
        except Exception:
            pass

    try:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='teachers_fts'")
        exists = cur.fetchone()
        if exists:
            try:
                cur.execute('DROP TABLE IF EXISTS teachers_fts')
            except Exception:
                pass
        cur.execute('CREATE VIRTUAL TABLE IF NOT EXISTS teachers_fts USING fts5(name, mother_name, rg, cpf, birthdate, box)')
        cur.execute('INSERT INTO teachers_fts(rowid, name, mother_name, rg, cpf, birthdate, box) SELECT id, name, mother_name, rg, cpf, birthdate, box FROM teachers')
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


def add_teacher(db_path: str, name: str, mother_name: str, rg: str, cpf: str, birthdate: str, box: str) -> None:
    try:
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_effective_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada (keyring/env/.db_key)')
            ins = f"INSERT OR REPLACE INTO teachers (name, mother_name, rg, cpf, birthdate, box) VALUES ('{name.replace("'","''")}', '{mother_name.replace("'","''")}', '{rg.replace("'","''")}', '{cpf.replace("'","''")}', '{birthdate.replace("'","''")}', '{box.replace("'","''")}');"
            code, out, err = _run_sqlcipher_cli(db_path, ins, k)
            try:
                fts_sql = "INSERT OR REPLACE INTO teachers_fts(rowid, name, mother_name, rg, cpf, birthdate, box) SELECT id, name, mother_name, rg, cpf, birthdate, box FROM teachers WHERE id = (SELECT id FROM teachers WHERE name = '%s' LIMIT 1);" % name.replace("'","''")
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception:
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('INSERT OR REPLACE INTO teachers (name, mother_name, rg, cpf, birthdate, box) VALUES (?,?,?,?,?,?)',
                (name, mother_name, rg, cpf, birthdate, box))
    lastrow = cur.lastrowid
    try:
        cur.execute('INSERT OR REPLACE INTO teachers_fts(rowid, name, mother_name, rg, cpf, birthdate, box) VALUES (?,?,?,?,?,?,?)',
                    (lastrow, name, mother_name, rg, cpf, birthdate, box))
    except Exception:
        pass
    conn.commit()
    conn.close()


def get_teacher_by_id(db_path: str, rowid: int):
    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('SELECT id as rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers WHERE id = ?', (rowid,))
    r = cur.fetchone()
    conn.close()
    return dict(r) if r else None


def update_teacher(db_path: str, rowid: int, name: str, mother_name: str, rg: str, cpf: str, birthdate: str, box: str):
    try:
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada no keyring')
            upd = f"UPDATE teachers SET name='{name.replace("'","''")}', mother_name='{mother_name.replace("'","''")}', rg='{rg.replace("'","''")}', cpf='{cpf.replace("'","''")}', birthdate='{birthdate.replace("'","''")}', box='{box.replace("'","''")}' WHERE id={rowid};"
            code, out, err = _run_sqlcipher_cli(db_path, upd, k)
            try:
                fts_sql = "INSERT OR REPLACE INTO teachers_fts(rowid, name, mother_name, rg, cpf, birthdate, box) SELECT id, name, mother_name, rg, cpf, birthdate, box FROM teachers WHERE id = %d;" % rowid
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception:
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('UPDATE teachers SET name=?, mother_name=?, rg=?, cpf=?, birthdate=?, box=? WHERE id=?',
                (name, mother_name, rg, cpf, birthdate, box, rowid))
    try:
        cur.execute('INSERT OR REPLACE INTO teachers_fts(rowid, name, mother_name, rg, cpf, birthdate, box) VALUES (?,?,?,?,?,?,?)',
                    (rowid, name, mother_name, rg, cpf, birthdate, box))
    except Exception:
        pass
    conn.commit()
    conn.close()


def delete_teacher(db_path: str, rowid: int) -> None:
    try:
        if os.path.exists(db_path) and not _is_sqlite_file(db_path):
            k = get_effective_db_key()
            if not k:
                raise RuntimeError('Chave do DB não encontrada (keyring/env/.db_key)')
            dele = f"DELETE FROM teachers WHERE id = {int(rowid)};"
            code, out, err = _run_sqlcipher_cli(db_path, dele, k)
            try:
                fts_sql = f"DELETE FROM teachers_fts WHERE rowid = {int(rowid)};"
                code2, out2, err2 = _run_sqlcipher_cli(db_path, fts_sql, k)
            except Exception:
                pass
            if code != 0:
                raise RuntimeError('sqlcipher CLI falhou: ' + err)
            return
    except Exception:
        pass

    conn = get_conn(db_path)
    cur = conn.cursor()
    cur.execute('DELETE FROM teachers WHERE id = ?', (rowid,))
    try:
        cur.execute('DELETE FROM teachers_fts WHERE rowid = ?', (rowid,))
    except Exception:
        pass
    conn.commit()
    conn.close()


def search_teachers(db_path: str, q: str) -> List[Dict]:
    conn = get_conn(db_path)
    cur = conn.cursor()
    results = []
    q = q.strip()
    if not q:
        cur.execute('SELECT id as rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers')
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results

    try:
        cur.execute('SELECT rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers_fts WHERE teachers_fts MATCH ?', (q + '*',))
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results
    except Exception:
        likeq = '%' + q + '%'
        cur.execute('SELECT id as rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers WHERE name LIKE ? OR rg LIKE ? OR mother_name LIKE ? OR cpf LIKE ?',
                    (likeq, likeq, likeq, likeq))
        rows = cur.fetchall()
        for r in rows:
            results.append(dict(r))
        conn.close()
        return results


def search_teachers_by_field(db_path: str, field: str, q: str) -> List[Dict]:
    allowed = {'name', 'rg', 'mother_name', 'cpf', 'box'}
    if field not in allowed:
        raise ValueError('Campo de busca inválido')
    conn = get_conn(db_path)
    cur = conn.cursor()
    q = q.strip()
    if not q:
        conn = get_conn(db_path)
        cur = conn.cursor()
        cur.execute('SELECT id as rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers')
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results
    likeq = '%' + q + '%'
    try:
        cur.execute(f"SELECT rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers_fts WHERE {field} MATCH ?", (q + '*',))
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results
    except Exception:
        cur.execute(f"SELECT id as rowid, name, mother_name, rg, cpf, birthdate, box FROM teachers WHERE {field} LIKE ?", (likeq,))
        rows = cur.fetchall()
        results = [dict(r) for r in rows]
        conn.close()
        return results
