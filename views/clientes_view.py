import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import logging

# Configuração de log
logging.basicConfig(level=logging.INFO, format='[%(levelname)s] %(message)s')


class ClienteForm(tk.Toplevel):
    """
    Janela Toplevel (Formulário) para Clientes, 100% ttk.
    """

    def __init__(self, parent, on_save_callback, cliente=None):
        super().__init__(parent)
        self.parent = parent
        self.on_save_callback = on_save_callback
        self.cliente = cliente

        self.title("Editar Cliente" if cliente else "Cadastrar Novo Cliente")
        self.geometry("450x230")
        self.transient(parent)
        self.grab_set()

        self._is_dirty = False
        self._original_data = {}

        self.nome_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.telefone_var = tk.StringVar()

        # Adiciona 'trace' para 'dirty check'
        self.nome_var.trace_add('write', self._set_dirty)
        self.email_var.trace_add('write', self._set_dirty)
        self.telefone_var.trace_add('write', self._set_dirty)

        if cliente:
            self._carregar_dados_cliente()
        else:
            # Garante que o original_data seja inicializado para novos clientes
            self._original_data = {'nome': '', 'email': '', 'telefone': ''}

        self._setup_ui()

        # Intercepta o botão 'X' da janela
        self.protocol("WM_DELETE_WINDOW", self._on_close_window)

    def _set_dirty(self, *args):
        """Marca o formulário como 'sujo' (dados alterados)."""
        # Garante que original_data exista
        if not hasattr(self, '_original_data') or not self._original_data:
            if self.cliente:
                self._carregar_dados_cliente()
            else:
                self._original_data = {'nome': '', 'email': '', 'telefone': ''}

        # Agora compara
        nome_atual = self.nome_var.get()
        email_atual = self.email_var.get()
        tel_atual = self.telefone_var.get()

        if (nome_atual != self._original_data['nome'] or
                email_atual != self._original_data['email'] or
                tel_atual != self._original_data['telefone']):
            self._is_dirty = True

    def _carregar_dados_cliente(self):
        """Preenche os StringVars com os dados do cliente para edição."""
        nome = self.cliente.get('nome', '')
        email = self.cliente.get('email', '')
        telefone = self.cliente.get('telefone', '')

        self.nome_var.set(nome)
        self.email_var.set(email)
        self.telefone_var.set(telefone)

        # Armazena os dados originais para o 'dirty check'
        self._original_data = {'nome': nome, 'email': email, 'telefone': telefone}

    def _setup_ui(self):
        """Cria e organiza os widgets na janela."""
        frame = ttk.Frame(self, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(1, weight=1)  # Faz as caixas de entrada expandirem

        # --- Widgets ---
        ttk.Label(frame, text="Nome:").grid(row=0, column=0, sticky="w", pady=5, padx=5)
        self.entry_nome = ttk.Entry(frame, textvariable=self.nome_var, width=40)
        self.entry_nome.grid(row=0, column=1, sticky="we", pady=5, padx=5)

        ttk.Label(frame, text="E-mail:").grid(row=1, column=0, sticky="w", pady=5, padx=5)
        self.entry_email = ttk.Entry(frame, textvariable=self.email_var, width=40)
        self.entry_email.grid(row=1, column=1, sticky="we", pady=5, padx=5)

        ttk.Label(frame, text="Telefone:").grid(row=2, column=0, sticky="w", pady=5, padx=5)
        self.entry_telefone = ttk.Entry(frame, textvariable=self.telefone_var, width=40)
        self.entry_telefone.grid(row=2, column=1, sticky="we", pady=5, padx=5)

        # --- Botões ---
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, sticky="e", pady=(20, 0), padx=5)

        btn_salvar = ttk.Button(btn_frame, text="💾 Salvar",
                                command=self._on_save,
                                style="Accent.TButton")  # Botão 'Salvar' (Azul)
        btn_salvar.pack(side=tk.RIGHT, padx=5)

        btn_cancelar = ttk.Button(btn_frame, text="❌ Cancelar",
                                  command=self._on_close_window)  # Botão 'Cancelar' (Padrão)
        btn_cancelar.pack(side=tk.RIGHT)

        self.entry_nome.focus_set()  # Foca no primeiro campo

    def _validate_inputs(self, nome, email, telefone):
        """Valida os dados de entrada e foca no campo inválido."""
        if not nome:
            messagebox.showerror("Erro de Validação", "O campo 'Nome' é obrigatório.", parent=self)
            self.entry_nome.focus_set()
            return False
        if email and ('@' not in email or '.' not in email):
            messagebox.showerror("Erro de Validação", "O 'E-mail' parece inválido.", parent=self)
            self.entry_email.focus_set()
            return False
        if telefone:
            digitos_telefone = "".join(filter(str.isdigit, telefone))
            if not (8 <= len(digitos_telefone) <= 15):
                messagebox.showerror("Erro de Validação", "O 'Telefone' deve conter entre 8 e 15 dígitos.", parent=self)
                self.entry_telefone.focus_set()
                return False
        return True

    def _on_save(self):
        """Callback interno do botão Salvar."""
        nome = self.nome_var.get().strip()
        email = self.email_var.get().strip()
        telefone = self.telefone_var.get().strip()

        if not self._validate_inputs(nome, email, telefone):
            return

        data = {'nome': nome, 'email': email, 'telefone': telefone}
        if self.cliente:
            data['id'] = self.cliente['id']

        try:
            self.on_save_callback(data)  # Chama o callback (do main.py)
            self._is_dirty = False  # Marca como "limpo"
            self.destroy()
        except Exception as e:
            logging.error(f"Falha ao executar on_save_callback: {e}")
            messagebox.showerror("Erro", f"Ocorreu um erro ao salvar: {e}", parent=self)

    def _on_close_window(self):
        """Verifica se há dados 'sujos' antes de fechar."""
        if self._is_dirty:
            if messagebox.askyesno("Sair sem Salvar?",
                                   "Você tem alterações não salvas. Deseja fechar assim mesmo?",
                                   parent=self):
                self.destroy()
        else:
            self.destroy()  # Fecha se não houver alterações


class ClienteView(ttk.Frame):
    """
    Frame principal (View) para Clientes, 100% ttk.
    """

    def __init__(self, parent,
                 on_novo_click,
                 on_editar_click,
                 on_excluir_click,
                 on_buscar_click):

        super().__init__(parent, padding=10)

        # Callbacks
        self.on_novo_click = on_novo_click
        self.on_editar_click = on_editar_click
        self.on_excluir_click = on_excluir_click
        self.on_buscar_click = on_buscar_click

        self.busca_var = tk.StringVar()

        # Tags de estilo (serão atualizadas pelo main.py)
        self.tag_even = "evenrow_light"
        self.tag_odd = "oddrow_light"

        self._setup_ui()

    def set_row_style_tags(self, even_tag, odd_tag):
        """Define quais tags de estilo usar (chamado pelo main.py)."""
        self.tag_even = even_tag
        self.tag_odd = odd_tag

    def _setup_ui(self):
        """Cria os widgets da interface (busca, botões, treeview)."""

        # --- Frame Superior (Busca e Botões) ---
        frame_top = ttk.Frame(self)
        frame_top.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))

        # Lado Esquerdo: Busca
        frame_busca = ttk.Frame(frame_top)
        frame_busca.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(frame_busca, text="Buscar:").pack(side=tk.LEFT, padx=(0, 5))
        entry_busca = ttk.Entry(frame_busca, textvariable=self.busca_var, width=40)
        entry_busca.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # --- Botão Buscar (Padrão) ---
        btn_buscar = ttk.Button(frame_busca, text="🔍 Buscar",
                                command=self._on_buscar_click_interno,
                                style="Accent.TButton")  # Azul
        btn_buscar.pack(side=tk.LEFT, padx=5)
        entry_busca.bind("<Return>", (lambda event: self._on_buscar_click_interno()))

        # Lado Direito: Botões de Ação
        frame_botoes = ttk.Frame(frame_top)
        frame_botoes.pack(side=tk.RIGHT)

        # --- Botão Novo (Azul) ---
        btn_novo = ttk.Button(frame_botoes, text="➕ Novo Cliente",
                              command=self.on_novo_click,
                              style="Accent.TButton")  # Azul (padrão 'Accent')
        btn_novo.pack(side=tk.LEFT, padx=5)

        # --- Botão Editar (Padrão) ---
        btn_editar = ttk.Button(frame_botoes, text="✏️ Editar",
                                command=self._on_editar_click_interno)  # Estilo Padrão
        btn_editar.pack(side=tk.LEFT, padx=5)

        # --- Botão Excluir (Padrão) ---
        btn_excluir = ttk.Button(frame_botoes, text="❌ Excluir",
                                 command=self._on_excluir_click_interno)  # Estilo Padrão
        btn_excluir.pack(side=tk.LEFT, padx=5)

        # --- Frame Inferior (Treeview) ---
        frame_tree = ttk.LabelFrame(self, text="Clientes Cadastrados", padding=10)
        frame_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Colunas
        colunas = ('id', 'nome', 'email', 'telefone')
        self.tree = ttk.Treeview(frame_tree, columns=colunas, show='headings')
        self.tree.heading('id', text='ID')
        self.tree.heading('nome', text='Nome')
        self.tree.heading('email', text='E-mail')
        self.tree.heading('telefone', text='Telefone')
        self.tree.column('id', width=50, stretch=tk.NO, anchor=tk.CENTER)
        self.tree.column('nome', width=200)
        self.tree.column('email', width=200)
        self.tree.column('telefone', width=120)

        # Scrollbar
        scrollbar = ttk.Scrollbar(frame_tree, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def _on_buscar_click_interno(self):
        """Chama o callback externo de busca."""
        termo_busca = self.busca_var.get()
        self.on_buscar_click(termo_busca)

    def _get_cliente_selecionado_dict(self):
        """Pega os dados do cliente selecionado no Treeview."""
        selected_iid = self.tree.focus()
        if not selected_iid:
            return None
        valores = self.tree.item(selected_iid)['values']
        try:
            cliente = {
                'id': int(valores[0]),
                'nome': str(valores[1]),
                'email': str(valores[2]),
                'telefone': str(valores[3])
            }
            return cliente
        except (ValueError, TypeError, IndexError):
            logging.warning("Não foi possível converter dados do treeview.", exc_info=True)
            return None

    def _on_editar_click_interno(self):
        """Pega o cliente selecionado e chama o callback de edição."""
        cliente_selecionado = self._get_cliente_selecionado_dict()
        if cliente_selecionado is None:
            messagebox.showwarning("Seleção", "Por favor, selecione um cliente para editar.", parent=self)
            return
        self.on_editar_click(cliente_selecionado)

    def _on_excluir_click_interno(self):
        """Pega o cliente selecionado, pede confirmação e chama o callback de exclusão."""
        cliente_selecionado = self._get_cliente_selecionado_dict()
        if cliente_selecionado is None:
            messagebox.showwarning("Seleção", "Por favor, selecione um cliente para excluir.", parent=self)
            return

        cliente_id = cliente_selecionado['id']
        cliente_nome = cliente_selecionado['nome']

        if messagebox.askyesno("Confirmar Exclusão",
                               f"Tem certeza que deseja excluir '{cliente_nome}' (ID: {cliente_id})?",
                               parent=self):
            self.on_excluir_click(cliente_id)

    def carregar_clientes(self, clientes: list):
        """ Limpa o Treeview e carrega uma nova lista de clientes. """
        # Limpa todos os itens existentes
        for i in self.tree.get_children():
            self.tree.delete(i)

        # Insere os novos itens (com tags de estilo)
        for i, cliente in enumerate(clientes):
            tag = self.tag_even if i % 2 == 0 else self.tag_odd
            self.tree.insert('', tk.END, values=cliente, tags=(tag,))

