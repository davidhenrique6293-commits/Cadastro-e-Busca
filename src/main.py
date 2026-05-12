import os
import sys
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import tkinter.font as tkfont

from .db import (
    init_db,
    init_teachers_db,
    add_student,
    add_teacher,
    search_students,
    search_teachers,
    search_by_field,
    search_teachers_by_field,
    get_student_by_id,
    get_teacher_by_id,
    update_student,
    update_teacher,
    delete_student,
    delete_teacher,
    set_db_key,
    get_effective_db_key,
    get_restricted_db_key,
)
from tkinter import simpledialog

project_db = os.path.join(os.path.dirname(__file__), 'students.db')
project_teachers_db = os.path.join(os.path.dirname(__file__), 'teachers.db')
if os.path.exists(project_db):
    DB_PATH = project_db
else:
    DB_PATH = os.path.join(os.getenv('LOCALAPPDATA') or os.path.dirname(__file__), 'SistemaEscolar', 'students.db')

if os.path.exists(project_teachers_db):
    TEACHER_DB_PATH = project_teachers_db
else:
    TEACHER_DB_PATH = os.path.join(os.getenv('LOCALAPPDATA') or os.path.dirname(__file__), 'SistemaEscolar', 'teachers.db')


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Sistema Escolar - Cadastro/Busca')
        self.geometry('700x420')
        default_font = tkfont.nametofont('TkDefaultFont')
        default_font.configure(size=10)
        self.heading_font = tkfont.Font(family='Arial', size=11, weight='bold')
        self.option_add('*Font', 'Arial 10')
        style = ttk.Style(self)
        style.configure('TButton', padding=6)
        try:
            self.state('zoomed')
        except Exception:
            pass
        try:
            menubar = tk.Menu(self)
            self.modo_menu = tk.Menu(menubar, tearoff=0)
            self.modo_menu.add_radiobutton(label='Aluno', command=lambda: self._set_mode('students'))
            self.modo_menu.add_radiobutton(label='Professor', command=lambda: self._set_mode('teachers'))
            menubar.add_cascade(label='Modo', menu=self.modo_menu)
            self.config(menu=menubar)
        except Exception:
            pass
        self.fullscreen = False
        self.bind('<F11>', lambda e: self.toggle_fullscreen())
        self.bind('<Escape>', lambda e: self.exit_fullscreen())
        auth_ok = False
        try:
            auth_ok = self._authenticate()
        except Exception as e:
            try:
                messagebox.showerror('Erro de autenticação', f'Falha ao solicitar senha: {e}', parent=self)
            except Exception:
                pass
            auth_ok = False

        if not auth_ok:
            try:
                self.destroy()
            except Exception:
                pass
            return

        init_db(DB_PATH)
        try:
            init_teachers_db(TEACHER_DB_PATH)
        except Exception:
            pass
        self._build()
        try:
            self._on_search()
        except Exception:
            pass

    def _build(self):
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(paned, padding=12)
        right = ttk.Frame(paned, padding=12)
        paned.add(left, weight=1)
        try:
            paned.paneconfig(left, minsize=300)
        except Exception:
            try:
                paned.paneconfigure(left, minsize=300)
            except Exception:
                pass
        paned.add(right, weight=3)

        left.columnconfigure(0, weight=0)
        left.columnconfigure(1, weight=1)

        self.title_label = tk.Label(left, text='Cadastrar Aluno', font=self.heading_font)
        self.title_label.grid(row=0, column=0, columnspan=2, sticky='w', pady=(0,8))

        ttk.Label(left, text='Nome').grid(row=1, column=0, sticky='w', pady=4)
        self.name_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.name_var, width=36).grid(row=1, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        ttk.Label(left, text='Nome da Mãe').grid(row=2, column=0, sticky='w', pady=4)
        self.mother_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.mother_var, width=36).grid(row=2, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        ttk.Label(left, text='RG').grid(row=3, column=0, sticky='w', pady=4)
        self.rg_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.rg_var, width=36).grid(row=3, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        ttk.Label(left, text='CPF').grid(row=4, column=0, sticky='w', pady=4)
        self.cpf_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.cpf_var, width=36).grid(row=4, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        self.rm_label = ttk.Label(left, text='RM')
        self.rm_label.grid(row=5, column=0, sticky='w', pady=4)
        self.rm_var = tk.StringVar()
        self.rm_entry = ttk.Entry(left, textvariable=self.rm_var, width=36)
        self.rm_entry.grid(row=5, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        ttk.Label(left, text='Nascimento').grid(row=6, column=0, sticky='w', pady=4)
        self.birth_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.birth_var, width=36).grid(row=6, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        ttk.Label(left, text='Nº Caixa/Arquivo').grid(row=7, column=0, sticky='w', pady=4)
        self.box_var = tk.StringVar()
        ttk.Entry(left, textvariable=self.box_var, width=36).grid(row=7, column=1, sticky='ew', padx=(8,0), pady=2, ipady=4)

        btn_frame = ttk.Frame(left)
        btn_frame.grid(row=8, column=0, columnspan=2, pady=(12,0), sticky='ew')
        btn_frame.columnconfigure(0, weight=1)
        ttk.Button(btn_frame, text='Cadastrar', command=self._on_register).grid(row=0, column=1, sticky='e', ipadx=8, ipady=4)

        mode_sub = ttk.Frame(btn_frame)
        mode_sub.grid(row=0, column=0, sticky='w')
        self.mode = 'students'
        self.btn_aluno = ttk.Button(mode_sub, text='Aluno', command=lambda: self._set_mode('students'))
        self.btn_prof = ttk.Button(mode_sub, text='Professor', command=lambda: self._set_mode('teachers'))
        self.btn_aluno.grid(row=0, column=0, padx=(0,8))
        self.btn_prof.grid(row=0, column=1)
        try:
            self.btn_aluno.state(['disabled'])
        except Exception:
            pass
        try:
            if getattr(self, 'restricted_access', False):
                try:
                    self.btn_prof.state(['disabled'])
                except Exception:
                    pass
        except Exception:
            pass

        right.columnconfigure(0, weight=1)
        top_search = ttk.Frame(right)
        top_search.grid(row=0, column=0, sticky='ew')
        top_search.columnconfigure(0, weight=1)

        search_lbl = tk.Label(top_search, text='Buscar (por Nome / RM / RG / Mãe)', font=self.heading_font)
        search_lbl.grid(row=0, column=0, sticky='w')
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top_search, textvariable=self.search_var)
        search_entry.grid(row=1, column=0, sticky='ew', pady=(4,8))
        self.search_field = ttk.Combobox(top_search, values=['Todos','Nome','RM','RG','Mãe','CPF'], width=8, state='readonly')
        self.search_field.set('Todos')
        self.search_field.grid(row=1, column=1, sticky='e', padx=(4,0))
        ttk.Button(top_search, text='Procurar', command=self._on_search).grid(row=1, column=2, sticky='w', padx=(8,0), ipadx=6, ipady=3)

        columns = ('rm', 'rg', 'cpf', 'name', 'mother', 'birthdate', 'box')
        self.tree = ttk.Treeview(right, columns=columns, show='headings')
        self._configure_tree_for_mode(self.mode)
        try:
            self.tree.bind('<Configure>', lambda e: self._autosize_columns())
        except Exception:
            pass

        vsb = ttk.Scrollbar(right, orient='vertical', command=self.tree.yview)
        hsb = ttk.Scrollbar(right, orient='horizontal', command=self.tree.xview)
        self.tree.configure(yscroll=vsb.set, xscroll=hsb.set)
        self.tree.grid(row=1, column=0, sticky='nsew')
        vsb.grid(row=1, column=1, sticky='ns')
        hsb.grid(row=2, column=0, columnspan=2, sticky='ew')
        right.rowconfigure(1, weight=1)
        self.tree.bind('<Double-1>', self._on_tree_double)
        for col in columns:
            self.tree.heading(col, text=self.tree.heading(col)['text'], command=lambda c=col: self._tree_sort_column(c, False))

    def _set_mode(self, mode: str):
        if mode == 'teachers' and getattr(self, 'restricted_access', False):
            try:
                messagebox.showwarning('Acesso restrito', 'Esta conta não tem permissão para acessar professores')
            except Exception:
                pass
            return
        if mode == self.mode:
            return
        self.mode = mode
        if mode == 'students':
            try:
                self.title_label.config(text='Cadastrar Aluno')
            except Exception:
                pass
            try:
                self.rm_label.grid()
                self.rm_entry.grid()
            except Exception:
                pass
            try:
                self.btn_aluno.state(['disabled'])
                self.btn_prof.state(['!disabled'])
            except Exception:
                pass
            self.search_field['values'] = ['Todos','Nome','RM','RG','Mãe','CPF']
        else:
            try:
                self.title_label.config(text='Cadastrar Professor')
            except Exception:
                pass
            try:
                self.rm_label.grid_remove()
                self.rm_entry.grid_remove()
            except Exception:
                pass
            try:
                self.btn_prof.state(['disabled'])
                self.btn_aluno.state(['!disabled'])
            except Exception:
                pass
            self.search_field['values'] = ['Todos','Nome','RG','Mãe','CPF']
        try:
            self.search_field.set('Todos')
        except Exception:
            pass
        self._configure_tree_for_mode(mode)
        try:
            self.after(50, self._autosize_columns)
        except Exception:
            pass
        try:
            self._on_search()
        except Exception:
            pass

    def _on_import_excel(self):
        raise RuntimeError('Importação via UI foi removida nesta versão')

    def _configure_tree_for_mode(self, mode: str):
        if mode == 'students':
            self.tree.heading('rm', text='RM')
            self.tree.column('rm', width=80, anchor='center', stretch=True)
            self.tree.heading('rg', text='RG')
            self.tree.column('rg', width=120, anchor='center', stretch=True)
            self.tree.heading('cpf', text='CPF')
            self.tree.column('cpf', width=120, anchor='center', stretch=True)
            self.tree.heading('name', text='Nome')
            self.tree.column('name', width=400, stretch=True)
            self.tree.heading('mother', text='Mãe')
            self.tree.column('mother', width=250, stretch=True)
            self.tree.heading('birthdate', text='Nascimento')
            self.tree.column('birthdate', width=140, anchor='center', stretch=True)
            self.tree.heading('box', text='Caixa')
            self.tree.column('box', width=100, anchor='center', stretch=True)
            try:
                for c in ('rm', 'rg', 'cpf', 'name', 'mother', 'birthdate', 'box'):
                    self.tree.column(c, stretch=True)
            except Exception:
                pass
            # show RM column for students
            try:
                self.tree['displaycolumns'] = ('rm', 'rg', 'cpf', 'name', 'mother', 'birthdate', 'box')
                self.after(20, self._autosize_columns)
            except Exception:
                pass
        else:
            self.tree.heading('rm', text='')
            self.tree.column('rm', width=50, anchor='center', stretch=False)
            self.tree.heading('rg', text='RG')
            self.tree.column('rg', width=140, anchor='center', stretch=True)
            self.tree.heading('cpf', text='CPF')
            self.tree.column('cpf', width=120, anchor='center', stretch=True)
            self.tree.heading('name', text='Nome')
            self.tree.column('name', width=500, stretch=True)
            self.tree.heading('mother', text='Mãe')
            self.tree.column('mother', width=250, stretch=True)
            self.tree.heading('birthdate', text='Nascimento')
            self.tree.column('birthdate', width=140, anchor='center', stretch=True)
            self.tree.heading('box', text='Caixa')
            self.tree.column('box', width=100, anchor='center', stretch=True)
            try:
                for c in ('rg', 'cpf', 'name', 'mother', 'birthdate', 'box'):
                    self.tree.column(c, stretch=True)
            except Exception:
                pass
            # hide RM column for teachers
            try:
                self.tree['displaycolumns'] = ('rg', 'cpf', 'name', 'mother', 'birthdate', 'box')
                self.after(20, self._autosize_columns)
            except Exception:
                pass

    def _autosize_columns(self):
        try:
            try:
                self.tree.update_idletasks()
            except Exception:
                pass
            cols = self.tree['displaycolumns']
            if not cols:
                return
            w = self.tree.winfo_width()
            if w <= 40:
                try:
                    self.after(50, self._autosize_columns)
                except Exception:
                    pass
                return
            weights = {'rm':1, 'rg':1, 'cpf':1, 'name':4, 'mother':2, 'birthdate':1, 'box':1}
            total = sum(weights.get(c, 1) for c in cols)
            avail = max(w - margin, 50)
            for c in cols:
                wt = weights.get(c, 1)
                col_w = max(50, int(avail * wt / total))
                try:
                    self.tree.column(c, width=col_w)
                except Exception:
                    pass
        except Exception:
            pass

    def _on_register(self):
        name = self.name_var.get().strip()
        mother = self.mother_var.get().strip() if hasattr(self, 'mother_var') else ''
        rg = self.rg_var.get().strip()
        cpf = self.cpf_var.get().strip() if hasattr(self, 'cpf_var') else ''
        rm = self.rm_var.get().strip() if hasattr(self, 'rm_var') else ''
        birth = self.birth_var.get().strip()
        box = self.box_var.get().strip()
        if self.mode == 'students':
            if not name or not rm:
                messagebox.showwarning('Dados incompletos', 'Preencha ao menos Nome e RM')
                return
            add_student(DB_PATH, name, mother, rg, cpf, rm, birth, box)
            messagebox.showinfo('Sucesso', 'Aluno cadastrado')
        else:
            if getattr(self, 'restricted_access', False):
                messagebox.showwarning('Acesso restrito', 'Esta conta não tem permissão para cadastrar professores')
                return
            if not name:
                messagebox.showwarning('Dados incompletos', 'Preencha ao menos Nome')
                return
            add_teacher(TEACHER_DB_PATH, name, mother, rg, cpf, birth, box)
            messagebox.showinfo('Sucesso', 'Professor cadastrado')
        self.name_var.set('')
        if hasattr(self, 'mother_var'):
            self.mother_var.set('')
        self.rg_var.set('')
        if hasattr(self, 'cpf_var'):
            self.cpf_var.set('')
        try:
            self.rm_var.set('')
        except Exception:
            pass
        self.birth_var.set('')
        self.box_var.set('')

    def _authenticate(self) -> bool:
        try:
            self.restricted_access = False
            effective = get_effective_db_key()
            restricted = get_restricted_db_key()
            if effective or restricted:
                pwd = simpledialog.askstring('Senha', 'Informe a senha para abrir o aplicativo:', show='*', parent=self)
                if pwd is None:
                    return False
                pv = pwd.strip()
                if effective and pv == effective:
                    self.restricted_access = False
                    return True
                if restricted and pv == restricted:
                    self.restricted_access = True
                    return True
                messagebox.showerror('Senha incorreta', 'Senha inválida. O aplicativo será fechado.')
                return False
            else:
                p1 = simpledialog.askstring('Definir senha', 'Defina uma senha para abrir o aplicativo:', show='*', parent=self)
                if not p1:
                    return False
                p2 = simpledialog.askstring('Confirmar senha', 'Confirme a senha:', show='*', parent=self)
                if p1 != p2:
                    messagebox.showerror('Erro', 'Senhas não conferem. Reinicie a aplicação para tentar novamente.')
                    return False
                try:
                    appdata = os.getenv('LOCALAPPDATA') or os.path.expanduser('~')
                    folder = os.path.join(appdata, 'SistemaEscolar')
                    os.makedirs(folder, exist_ok=True)
                    with open(os.path.join(folder, '.db_key'), 'w', encoding='utf-8') as f:
                        f.write(p1.strip())
                except Exception:
                    try:
                        set_db_key(p1.strip())
                    except Exception:
                        pass
                messagebox.showinfo('Senha gravada', 'Senha criada com sucesso.')
                return True
        except Exception:
            return False

    def _on_search(self):
        q = self.search_var.get().strip()
        field = (self.search_field.get() or 'Todos')
        for i in self.tree.get_children():
            self.tree.delete(i)
        rows = []
        if self.mode == 'students':
            if field == 'Todos':
                rows = search_students(DB_PATH, q)
            else:
                map_field = {'Nome': 'name', 'RM': 'rm', 'RG': 'rg', 'Mãe': 'mother_name', 'CPF': 'cpf'}
                f = map_field.get(field, 'name')
                rows = search_by_field(DB_PATH, f, q)
        else:
            if field == 'Todos':
                rows = search_teachers(TEACHER_DB_PATH, q)
            else:
                map_field = {'Nome': 'name', 'RG': 'rg', 'Mãe': 'mother_name', 'CPF': 'cpf'}
                f = map_field.get(field, 'name')
                rows = search_teachers_by_field(TEACHER_DB_PATH, f, q)

        for r in rows:
            mother_val = r.get('mother_name') or r.get('mother') or ''
            rowid = r.get('rowid') or r.get('id')
            iid = str(rowid) if rowid is not None else None
            if self.mode == 'students':
                self.tree.insert('', tk.END, iid=iid, values=(r.get('rm',''), r.get('rg',''), r.get('cpf',''), r.get('name',''), mother_val, r.get('birthdate',''), r.get('box','')))
            else:
                self.tree.insert('', tk.END, iid=iid, values=('', r.get('rg',''), r.get('cpf',''), r.get('name',''), mother_val, r.get('birthdate',''), r.get('box','')))

    def _on_tree_double(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        rowid = int(item)
        if self.mode == 'students':
            rec = get_student_by_id(DB_PATH, rowid)
        else:
            if getattr(self, 'restricted_access', False):
                try:
                    messagebox.showerror('Acesso restrito', 'Esta conta não tem permissão para visualizar professores')
                except Exception:
                    pass
                return
            rec = get_teacher_by_id(TEACHER_DB_PATH, rowid)
        if not rec:
            messagebox.showerror('Erro', 'Registro não encontrado')
            return
        modal = tk.Toplevel(self)
        modal.title('Editar Professor' if self.mode == 'teachers' else 'Editar Aluno')
        modal.transient(self)
        modal.grab_set()
        if self.mode == 'students':
            labels = [('Nome', 'name'), ('Nome da Mãe', 'mother_name'), ('RG', 'rg'), ('CPF', 'cpf'), ('RM', 'rm'), ('Nascimento', 'birthdate'), ('Nº Caixa/Arquivo', 'box')]
        else:
            labels = [('Nome', 'name'), ('Nome da Mãe', 'mother_name'), ('RG', 'rg'), ('CPF', 'cpf'), ('Nascimento', 'birthdate'), ('Nº Caixa/Arquivo', 'box')]
        vars = {}
        for i, (lab, key) in enumerate(labels):
            ttk.Label(modal, text=lab).grid(row=i, column=0, sticky='w', padx=8, pady=4)
            v = tk.StringVar(value=rec.get(key, ''))
            vars[key] = v
            ttk.Entry(modal, textvariable=v, width=40).grid(row=i, column=1, sticky='ew', padx=8, pady=4)

        def _save():
            try:
                if self.mode == 'students':
                    update_student(DB_PATH, rowid, vars['name'].get().strip(), vars['mother_name'].get().strip(), vars['rg'].get().strip(), vars['cpf'].get().strip(), vars['rm'].get().strip(), vars['birthdate'].get().strip(), vars['box'].get().strip())
                else:
                    update_teacher(TEACHER_DB_PATH, rowid, vars['name'].get().strip(), vars['mother_name'].get().strip(), vars['rg'].get().strip(), vars['cpf'].get().strip(), vars['birthdate'].get().strip(), vars['box'].get().strip())
                messagebox.showinfo('Salvo', 'Registro atualizado')
                modal.destroy()
                self._on_search()
            except Exception as e:
                messagebox.showerror('Erro ao salvar', str(e))

        def _delete():
            try:
                if not messagebox.askyesno('Confirmar exclusão', 'Deseja excluir este registro? Esta ação não pode ser desfeita.'):
                    return
                if self.mode == 'students':
                    delete_student(DB_PATH, rowid)
                else:
                    delete_teacher(TEACHER_DB_PATH, rowid)
                messagebox.showinfo('Deletado', 'Registro excluído')
                modal.destroy()
                self._on_search()
            except Exception as e:
                messagebox.showerror('Erro ao excluir', str(e))

        try:
            modal.columnconfigure(0, weight=0)
            modal.columnconfigure(1, weight=1)
        except Exception:
            pass

        del_btn = ttk.Button(modal, text='Deletar', command=_delete)
        del_btn.grid(row=len(labels), column=0, sticky='ew', padx=8, pady=8)
        save_btn = ttk.Button(modal, text='Salvar', command=_save)
        save_btn.grid(row=len(labels), column=1, sticky='ew', padx=8, pady=8)

        try:
            modal.update_idletasks()
            try:
                px = self.winfo_rootx()
                py = self.winfo_rooty()
                pw = self.winfo_width()
                ph = self.winfo_height()
            except Exception:
                pw = modal.winfo_screenwidth()
                ph = modal.winfo_screenheight()
                px = 0
                py = 0
            mw = modal.winfo_width() or 300
            mh = modal.winfo_height() or 180
            mx = px + (pw // 2) - (mw // 2)
            my = py + (ph // 2) - (mh // 2)
            modal.geometry(f'+{mx}+{my}')
        except Exception:
            pass

    def _tree_sort_column(self, col, reverse):
        col_map = {'rm':0, 'rg':1, 'cpf':2, 'name':3, 'mother':4, 'birthdate':5, 'box':6}
        idx = col_map.get(col, 0)
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        try:
            data.sort(key=lambda t: (t[0] is None, t[0]), reverse=reverse)
        except Exception:
            data.sort(key=lambda t: str(t[0]), reverse=reverse)
        for index, (val, k) in enumerate(data):
            self.tree.move(k, '', index)
        self.tree.heading(col, command=lambda c=col: self._tree_sort_column(c, not reverse))

    def toggle_fullscreen(self):
        try:
            self.fullscreen = not self.fullscreen
            self.attributes('-fullscreen', self.fullscreen)
            try:
                if self.fullscreen:
                    self._prev_heading_size = self.heading_font.cget('size')
                    self.heading_font.configure(size=max(self._prev_heading_size + 2, 12))
                else:
                    if hasattr(self, '_prev_heading_size'):
                        self.heading_font.configure(size=self._prev_heading_size)
            except Exception:
                pass
        except Exception:
            if not self.fullscreen:
                try:
                    self.state('zoomed')
                except Exception:
                    pass
            else:
                try:
                    self.state('normal')
                except Exception:
                    pass

    def exit_fullscreen(self):
        try:
            self.fullscreen = False
            self.attributes('-fullscreen', False)
        except Exception:
            try:
                self.state('normal')
            except Exception:
                pass


def _cli_handle_args():
    if '--set-key' in sys.argv:
        try:
            idx = sys.argv.index('--set-key')
            key = None
            if len(sys.argv) > idx + 1 and not sys.argv[idx + 1].startswith('-'):
                key = sys.argv[idx + 1]
            else:
                from getpass import getpass
                key = getpass('Senha para gravar no keyring: ')
            set_db_key(key)
            print('Chave gravada no keyring')
            return True
        except Exception as e:
            print('Falha ao gravar chave:', e)
            return True

    if '--migrate' in sys.argv:
        try:
            args = ['python', os.path.join(os.path.dirname(__file__), '..', 'scripts', 'migrate_to_sqlcipher.py')]
            i = sys.argv.index('--migrate')
            extra = sys.argv[i+1:]
            args.extend(extra)
            print('Executando migração:', ' '.join(args))
            subprocess.run(args)
        except Exception as e:
            print('Erro ao executar migração:', e)
        return True



if __name__ == '__main__':
    if _cli_handle_args():
        sys.exit(0)
    app = App()
    app.mainloop()
