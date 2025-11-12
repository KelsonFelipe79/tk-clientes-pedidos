import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import DateEntry
import logging
import utils
from datetime import datetime


# (Esta classe PedidoForm não muda, mas é necessária no arquivo)
class PedidoForm(tk.Toplevel):
    # ... (O código do __init__ continua) ...
    """
    Janela Toplevel para criar ou editar um Pedido.
    (Com o DateEntry 'selectmode='day'' corrigido)
    """

    def __init__(self, parent, on_save_callback, lista_clientes: list):
        super().__init__(parent)
        self.parent = parent
        self.on_save_callback = on_save_callback
        self.lista_clientes_map = {}  # Para mapear "Nome (ID)" -> ID

        self.title("Novo Pedido")

        # --- AQUI ESTÁ A CORREÇÃO ---
        # Aumentamos a altura de 550 para 650
        self.geometry("750x650")
        # -----------------------------

        self.transient(parent)
        self.grab_set()

        # Variáveis do formulário
        self.cliente_var = tk.StringVar()
        self.data_var = tk.StringVar(value=datetime.today().strftime('%Y-%m-%d'))

        # Variáveis dos Itens
        self.item_produto_var = tk.StringVar()
        self.item_qtd_var = tk.StringVar(value="1")
        self.item_preco_var = tk.StringVar(value="0.00")

        # Lista interna de itens
        self.itens_pedido = []
        self.total_pedido = 0.0

        # --- Setup UI ---
        self._setup_ui()

        # Popula o combobox de clientes
        self._popular_combobox(lista_clientes)

        self.protocol("WM_DELETE_WINDOW", self._on_close_window)

    def _popular_combobox(self, lista_clientes):
        """Popula o combobox com 'Nome (ID: id)'."""
        if not lista_clientes:
            self.combo_cliente.config(values=["Nenhum cliente cadastrado"])
            self.combo_cliente.current(0)
            return

        # Limpa o mapa
        self.lista_clientes_map.clear()

        # Formato "Nome (ID: 1)"
        nomes_formatados = []
        for (id_cliente, nome) in lista_clientes:
            texto_formatado = f"{nome} (ID: {id_cliente})"
            nomes_formatados.append(texto_formatado)
            self.lista_clientes_map[texto_formatado] = id_cliente

        self.combo_cliente['values'] = nomes_formatados

    def _setup_ui(self):
        """Cria os widgets do formulário."""

        # --- Frame Principal ---
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- 1. Informações do Pedido (Mestre) ---
        frame_info = ttk.LabelFrame(main_frame, text="Informações do Pedido", padding=15)
        frame_info.pack(fill=tk.X, expand=False, pady=(0, 15))
        frame_info.columnconfigure(1, weight=1)

        ttk.Label(frame_info, text="Cliente:").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        self.combo_cliente = ttk.Combobox(frame_info, textvariable=self.cliente_var, state="readonly")
        self.combo_cliente.grid(row=0, column=1, sticky="we", padx=5, pady=5)

        ttk.Label(frame_info, text="Data:").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        # Usando o DateEntry corrigido
        date_entry = DateEntry(
            frame_info,
            textvariable=self.data_var,
            date_pattern='y-mm-dd',
            locale='pt_BR',
            # Opções para o widget Calendar que abre:
            calendar_options={
                "selectmode": 'day',  # Habilita seleção de mês/ano
                "showweeknumbers": False
            }
        )
        date_entry.grid(row=0, column=3, sticky="e", padx=5, pady=5)

        # --- 2. Adicionar Itens ---
        frame_novo_item = ttk.LabelFrame(main_frame, text="Adicionar Item", padding=15)
        frame_novo_item.pack(fill=tk.X, expand=False, pady=(0, 15))
        frame_novo_item.columnconfigure(1, weight=3)  # Coluna Produto
        frame_novo_item.columnconfigure(3, weight=1)  # Coluna Qtd
        frame_novo_item.columnconfigure(5, weight=1)  # Coluna Preço

        ttk.Label(frame_novo_item, text="Produto:").grid(row=0, column=0, padx=5)
        self.entry_produto = ttk.Entry(frame_novo_item, textvariable=self.item_produto_var, width=40)
        self.entry_produto.grid(row=0, column=1, sticky="we", padx=5)

        ttk.Label(frame_novo_item, text="Qtd:").grid(row=0, column=2, padx=5)
        self.entry_qtd = ttk.Entry(frame_novo_item, textvariable=self.item_qtd_var, width=5)
        self.entry_qtd.grid(row=0, column=3, padx=5)

        ttk.Label(frame_novo_item, text="Preço Unit (R$):").grid(row=0, column=4, padx=5)
        self.entry_preco = ttk.Entry(frame_novo_item, textvariable=self.item_preco_var, width=10)
        self.entry_preco.grid(row=0, column=5, padx=5)

        btn_adicionar = ttk.Button(frame_novo_item, text="➕ Adicionar Item",
                                   command=self._on_adicionar_item,
                                   style="Accent.TButton")
        btn_adicionar.grid(row=0, column=6, sticky="e", padx=10)

        # Bind <Enter> no último campo de item para adicionar
        self.entry_preco.bind("<Return>", (lambda event: self._on_adicionar_item()))

        # --- 3. Itens do Pedido (Treeview) ---
        frame_itens = ttk.LabelFrame(main_frame, text="Itens no Pedido", padding=15)
        frame_itens.pack(fill=tk.BOTH, expand=True)

        colunas_itens = ('produto', 'qtd', 'preco_unit', 'subtotal')
        self.tree_itens = ttk.Treeview(frame_itens, columns=colunas_itens, show='headings')
        self.tree_itens.heading('produto', text='Produto')
        self.tree_itens.heading('qtd', text='Qtd')
        self.tree_itens.heading('preco_unit', text='Preço Unit.')
        self.tree_itens.heading('subtotal', text='Subtotal')

        self.tree_itens.column('produto', width=300)
        self.tree_itens.column('qtd', width=50, anchor=tk.CENTER)
        self.tree_itens.column('preco_unit', width=100, anchor=tk.E)
        self.tree_itens.column('subtotal', width=100, anchor=tk.E)

        scrollbar_itens = ttk.Scrollbar(frame_itens, orient=tk.VERTICAL, command=self.tree_itens.yview)
        self.tree_itens.configure(yscrollcommand=scrollbar_itens.set)

        scrollbar_itens.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree_itens.pack(fill=tk.BOTH, expand=True)

        btn_remover_item = ttk.Button(frame_itens, text="❌ Remover Item Selecionado",
                                      command=self._on_remover_item,
                                      style="Accent.Red.TButton")
        btn_remover_item.pack(side=tk.LEFT, pady=(10, 0))

        # --- 4. Total e Botões de Ação ---
        frame_botoes = ttk.Frame(main_frame)
        frame_botoes.pack(fill=tk.X, expand=False, pady=(20, 0))

        self.lbl_total = ttk.Label(frame_botoes, text="Total: R$ 0,00", font=("-size 14 -weight bold"))
        self.lbl_total.pack(side=tk.LEFT, padx=10)

        btn_salvar = ttk.Button(frame_botoes, text="💾 Salvar Pedido",
                                command=self._on_save,
                                style="Success.TButton")
        btn_salvar.pack(side=tk.RIGHT, padx=5)

        btn_cancelar = ttk.Button(frame_botoes, text="Cancelar", command=self._on_close_window)
        btn_cancelar.pack(side=tk.RIGHT, padx=5)

    # --- Lógica do Formulário (Callbacks Internos) ---

    def _repopular_treeview_e_total(self):
        """Limpa e recarrega a árvore de itens e atualiza o total."""
        # Limpa treeview
        for i in self.tree_itens.get_children():
            self.tree_itens.delete(i)

        self.total_pedido = 0.0

        # Popula treeview e calcula total
        for item in self.itens_pedido:
            produto = item['produto']
            qtd = item['qtd']
            preco = item['preco']
            subtotal = qtd * preco

            # Formata para exibição
            preco_str = f"R$ {preco:,.2f}"
            subtotal_str = f"R$ {subtotal:,.2f}"

            self.tree_itens.insert('', tk.END, values=(produto, qtd, preco_str, subtotal_str))
            self.total_pedido += subtotal

        # Atualiza o Label Total
        total_str = f"R$ {self.total_pedido:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        self.lbl_total.config(text=f"Total: {total_str}")
        logging.info(f"Total do pedido recalculado: {self.total_pedido}")

    def _on_adicionar_item(self):
        """Valida e adiciona um item à lista interna 'self.itens_pedido'."""
        produto = self.item_produto_var.get().strip()

        # Validações
        if not produto:
            messagebox.showerror("Erro", "Nome do produto não pode ser vazio.", parent=self)
            self.entry_produto.focus_set()
            return

        try:
            qtd = int(self.item_qtd_var.get())
            if qtd <= 0: raise ValueError("Qtd deve ser positiva")
        except ValueError:
            messagebox.showerror("Erro", "Quantidade inválida (deve ser um nº inteiro > 0).",
                                 parent=self)
            self.entry_qtd.focus_set()
            return

        try:
            preco = float(self.item_preco_var.get().replace(',', '.'))
            if preco < 0: raise ValueError("Preço não pode ser negativo")
        except ValueError:
            messagebox.showerror("Erro", "Preço inválido (deve ser um nº >= 0).",
                                 parent=self)
            self.entry_preco.focus_set()
            return

        # Adiciona na lista interna
        item_data = {'produto': produto, 'qtd': qtd, 'preco': preco}
        self.itens_pedido.append(item_data)
        logging.info(f"Item adicionado: {item_data}")

        # Atualiza a UI
        self._repopular_treeview_e_total()

        # Limpa os campos de entrada e foca no produto
        self.item_produto_var.set("")
        self.item_qtd_var.set("1")
        self.item_preco_var.set("0.00")
        self.entry_produto.focus_set()

    def _on_remover_item(self):
        """Remove o(s) item(ns) selecionado(s) da lista interna."""
        selecionados = self.tree_itens.selection()
        if not selecionados:
            messagebox.showwarning("Seleção", "Selecione um item para remover.", parent=self)
            return

        indices_para_remover = []
        for iid in selecionados:
            try:
                idx = self.tree_itens.index(iid)
                indices_para_remover.append(idx)
            except ValueError:
                pass

        try:
            indices_para_remover.sort(reverse=True)
            for idx in indices_para_remover:
                self.itens_pedido.pop(idx)
            logging.info(f"Itens removidos nos índices: {indices_para_remover}")
        except Exception as e:
            logging.error(f"Erro ao remover item da lista: {e}")
            messagebox.showerror("Erro Interno", "Não foi possível remover o item da lista.", parent=self)

        self._repopular_treeview_e_total()

    def _on_save(self):
        """Valida os dados principais e envia o payload para o callback."""

        # 1. Valida Cliente
        cliente_selecionado = self.cliente_var.get()
        if not cliente_selecionado or cliente_selecionado not in self.lista_clientes_map:
            messagebox.showerror("Erro", "Cliente inválido ou não selecionado.", parent=self)
            return

        cliente_id = self.lista_clientes_map[cliente_selecionado]

        # 2. Valida Data
        data_pedido = self.data_var.get()
        try:
            datetime.strptime(data_pedido, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Erro", "Formato da data inválido. Use AAAA-MM-DD.",
                                 parent=self)
            return

        # 3. Valida Itens
        if not self.itens_pedido:
            messagebox.showerror("Erro", "O pedido deve ter pelo menos um item.", parent=self)
            return

        # 4. Prepara o Payload
        info_pedido = {
            'cliente_id': cliente_id,
            'data': data_pedido,
            'total': self.total_pedido
        }

        payload = (info_pedido, self.itens_pedido)
        logging.info("Enviando payload de salvamento...")

        # 5. Chama o callback (do main.py)
        try:
            self.on_save_callback(payload)
            self.destroy()
        except Exception as e:
            logging.error(f"O callback de salvar falhou (visto pelo PedidoForm): {e}")
            pass

    def _on_close_window(self):
        """Verifica se há itens no pedido antes de fechar."""
        if self.itens_pedido:
            if messagebox.askyesno("Descartar Pedido?",
                                   "Você tem itens no pedido. Deseja fechar e descartar as alterações?",
                                   parent=self):
                self.destroy()
        else:
            self.destroy()


# ---------------------------------------------------------------------------
# --- CLASSE DE VIEW (Relatórios) ---
# ---------------------------------------------------------------------------

class PedidoView(ttk.Frame):
    """
    Frame principal (View) para Relatórios de Pedidos.
    (Versão Mestre-Detalhe com filtro de cliente)
    """

    def __init__(self, parent,
                 on_novo_click,
                 on_filtrar_click,
                 on_exportar_csv_click,
                 on_exportar_pdf_click,
                 on_pedido_selecionado_click,  # Novo callback
                 lista_clientes: list  # Novo: para o combobox
                 ):

        super().__init__(parent, padding=10)

        # Callbacks
        self.on_novo_click = on_novo_click
        self.on_filtrar_click = on_filtrar_click
        self.on_exportar_csv_click = on_exportar_csv_click
        self.on_exportar_pdf_click = on_exportar_pdf_click
        self.on_pedido_selecionado_click = on_pedido_selecionado_click

        self.lista_clientes_map = {}
        self.tag_even = "evenrow_light"
        self.tag_odd = "oddrow_light"
        self.data_inicio_var = tk.StringVar(value="")
        self.data_fim_var = tk.StringVar(value="")
        self.cliente_var = tk.StringVar(value="")

        self._setup_ui()
        self._popular_combobox_clientes(lista_clientes)

    def set_row_style_tags(self, even_tag, odd_tag):
        """Define quais tags de estilo usar (chamado pelo main.py)."""
        self.tag_even = even_tag
        self.tag_odd = odd_tag

    def _popular_combobox_clientes(self, lista_clientes):
        """Popula o combobox de filtro com 'Nome (ID: id)'."""
        if not lista_clientes:
            self.combo_cliente.config(values=["Nenhum cliente cadastrado"])
            return

        self.lista_clientes_map.clear()
        nomes_formatados = [""]  # Opção "Todos"

        for (id_cliente, nome) in lista_clientes:
            texto_formatado = f"{nome} (ID: {id_cliente})"
            nomes_formatados.append(texto_formatado)
            self.lista_clientes_map[texto_formatado] = id_cliente

        self.combo_cliente['values'] = nomes_formatados
        self.combo_cliente.current(0)

    def _setup_ui(self):
        """Cria os widgets da interface (filtros, botões, treeviews)."""

        # --- 1. Frame de Filtros ---
        frame_filtros = ttk.LabelFrame(self, text="Filtros e Ações", padding=15)
        frame_filtros.pack(side=tk.TOP, fill=tk.X)
        frame_filtros.columnconfigure((1, 3, 5), weight=1)

        ttk.Label(frame_filtros, text="Data Início:").pack(side=tk.LEFT, padx=(0, 5))
        date_entry_inicio = DateEntry(
            frame_filtros, textvariable=self.data_inicio_var, width=12,
            date_pattern='y-mm-dd', locale='pt_BR',
            calendar_options={"selectmode": 'day'}
        )
        date_entry_inicio.pack(side=tk.LEFT, padx=5)

        ttk.Label(frame_filtros, text="Data Fim:").pack(side=tk.LEFT, padx=5)
        date_entry_fim = DateEntry(
            frame_filtros, textvariable=self.data_fim_var, width=12,
            date_pattern='y-mm-dd', locale='pt_BR',
            calendar_options={"selectmode": 'day'}
        )
        date_entry_fim.pack(side=tk.LEFT, padx=5)

        ttk.Label(frame_filtros, text="Cliente:").pack(side=tk.LEFT, padx=(10, 5))
        self.combo_cliente = ttk.Combobox(frame_filtros, textvariable=self.cliente_var,
                                          state="readonly", width=30)
        self.combo_cliente.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        btn_filtrar = ttk.Button(frame_filtros, text="🔍 Filtrar",
                                 command=self._on_filtrar_click_interno,
                                 style="Accent.TButton")
        btn_filtrar.pack(side=tk.LEFT, padx=10)

        btn_limpar = ttk.Button(frame_filtros, text="Limpar Filtro",
                                command=self._on_limpar_filtro_click_interno)
        btn_limpar.pack(side=tk.LEFT, padx=5)

        # --- 2. Frame Mestre (Lista de Pedidos) ---
        frame_mestre = ttk.LabelFrame(self, text="Pedidos (Mestre)", padding=15)
        frame_mestre.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(10, 5))

        colunas_mestre = ('id', 'data', 'cliente', 'total')
        self.tree = ttk.Treeview(frame_mestre, columns=colunas_mestre, show='headings', height=7)
        self.tree.heading('id', text='ID Pedido')
        self.tree.heading('data', text='Data')
        self.tree.heading('cliente', text='Nome do Cliente')
        self.tree.heading('total', text='Total (R$)')
        self.tree.column('id', width=80, stretch=tk.NO, anchor=tk.CENTER)
        self.tree.column('data', width=100, anchor=tk.CENTER)
        self.tree.column('cliente', width=300)
        self.tree.column('total', width=120, anchor=tk.E)

        scrollbar = ttk.Scrollbar(frame_mestre, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_pedido_selecionado)

        # --- 3. Frame Detalhe (Itens do Pedido) ---
        frame_detalhe = ttk.LabelFrame(self, text="Itens do Pedido Selecionado (Detalhe)", padding=15)
        frame_detalhe.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=(5, 10))

        colunas_detalhe = ('id', 'produto', 'qtd', 'preco_unit', 'subtotal')
        self.tree_itens = ttk.Treeview(frame_detalhe, columns=colunas_detalhe, show='headings', height=5)
        self.tree_itens.heading('id', text='ID Item')
        self.tree_itens.heading('produto', text='Produto')
        self.tree_itens.heading('qtd', text='Qtd')
        self.tree_itens.heading('preco_unit', text='Preço Unit.')
        self.tree_itens.heading('subtotal', text='Subtotal')
        self.tree_itens.column('id', width=60, stretch=tk.NO, anchor=tk.CENTER)
        self.tree_itens.column('produto', width=300)
        self.tree_itens.column('qtd', width=50, anchor=tk.CENTER)
        self.tree_itens.column('preco_unit', width=100, anchor=tk.E)
        self.tree_itens.column('subtotal', width=100, anchor=tk.E)

        scrollbar_itens = ttk.Scrollbar(frame_detalhe, orient=tk.VERTICAL, command=self.tree_itens.yview)
        self.tree_itens.configure(yscrollcommand=scrollbar_itens.set)
        scrollbar_itens.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree_itens.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # --- 4. Botões de Ação (Novo, Exportar) ---
        # --- INÍCIO DA CORREÇÃO ---

        # Frame principal dos botões, preenche o espaço
        frame_botoes = ttk.Frame(self)
        frame_botoes.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))  # Adiciona padding no topo

        # Frame da Esquerda (Novo Pedido, PDF)
        frame_esquerda = ttk.Frame(frame_botoes)
        frame_esquerda.pack(side=tk.LEFT)

        btn_novo = ttk.Button(frame_esquerda, text="➕ Novo Pedido",
                              command=self.on_novo_click,
                              style="Success.TButton")
        btn_novo.pack(side=tk.LEFT, padx=(0, 5))  # Padding à direita

        btn_export_pdf = ttk.Button(frame_esquerda, text="Exportar PDF (do Pedido 🧾)",
                                    command=self._on_exportar_pdf_click_interno)
        btn_export_pdf.pack(side=tk.LEFT)  # Adiciona o PDF à esquerda

        # Frame da Direita (CSV)
        frame_direita = ttk.Frame(frame_botoes)
        frame_direita.pack(side=tk.RIGHT)

        btn_export_csv = ttk.Button(frame_direita, text="Exportar CSV (do Pedido 📄)",
                                    command=self._on_exportar_csv_click_interno)
        btn_export_csv.pack(side=tk.RIGHT)  # Empacota o CSV na direita

        # --- FIM DA CORREÇÃO ---

        if not utils.PDF_HABILITADO:
            btn_export_pdf.config(state=tk.DISABLED)

    # --- Callbacks Internos ---

    def _get_pedido_selecionado_dict(self):
        """Helper para pegar os dados do pedido selecionado no Treeview Mestre."""
        selected_iid = self.tree.focus()
        if not selected_iid:
            return None

        valores = self.tree.item(selected_iid)['values']
        try:
            total_str = str(valores[3])

            # Remove o separador de milhar (ponto ou vírgula)
            if ',' in total_str and '.' in total_str:
                # Formato '8.400,00' (BR)
                if total_str.rfind(',') > total_str.rfind('.'):
                    total_limpo = total_str.replace(".", "").replace(",", ".")
                # Formato '8,400.00' (EN)
                else:
                    total_limpo = total_str.replace(",", "")
            else:
                # Caso simples ou sem separador de milhar
                total_limpo = total_str.replace(",", ".")

            pedido = {
                'id': int(valores[0]),
                'data': str(valores[1]),
                'cliente_nome': str(valores[2]),
                'total': float(total_limpo)
            }
            return pedido
        except (ValueError, TypeError, IndexError):
            logging.warning("Não foi possível converter dados do treeview de pedidos.", exc_info=True)
            return None

    def _on_pedido_selecionado(self, event=None):
        """Callback quando um pedido é selecionado na lista mestre."""
        pedido_selecionado = self._get_pedido_selecionado_dict()

        if pedido_selecionado:
            pedido_id = pedido_selecionado['id']
            self.on_pedido_selecionado_click(pedido_id)
        else:
            self.carregar_itens([])

    def _on_filtrar_click_interno(self):
        """Coleta os dados dos filtros e chama o callback externo."""
        data_inicio = self.data_inicio_var.get()
        data_fim = self.data_fim_var.get()

        cliente_id = None
        cliente_selecionado = self.cliente_var.get()
        if cliente_selecionado and cliente_selecionado in self.lista_clientes_map:
            cliente_id = self.lista_clientes_map[cliente_selecionado]

        try:
            if data_inicio: datetime.strptime(data_inicio, '%Y-%m-%d')
            if data_fim: datetime.strptime(data_fim, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Erro de Filtro",
                                 "Data inválida. Use o formato AAAA-MM-DD.",
                                 parent=self)
            return

        self.on_filtrar_click(data_inicio or None, data_fim or None, cliente_id)
        self.carregar_itens([])

    def _on_limpar_filtro_click_interno(self):
        """Limpa todos os campos de filtro e recarrega a lista."""
        self.data_inicio_var.set("")
        self.data_fim_var.set("")
        self.cliente_var.set("")
        self.combo_cliente.current(0)

        self.on_filtrar_click(None, None, None)
        self.carregar_itens([])

    def _on_exportar_csv_click_interno(self):
        """Pede ao main.py para exportar o pedido selecionado."""
        pedido_selecionado = self._get_pedido_selecionado_dict()
        if not pedido_selecionado:
            messagebox.showwarning("Seleção", "Selecione um pedido na lista (mestre) para exportar.", parent=self)
            return
        self.on_exportar_csv_click(pedido_selecionado)

    def _on_exportar_pdf_click_interno(self):
        """Pede ao main.py para exportar o pedido selecionado."""
        pedido_selecionado = self._get_pedido_selecionado_dict()
        if not pedido_selecionado:
            messagebox.showwarning("Seleção", "Selecione um pedido na lista (mestre) para exportar.", parent=self)
            return
        self.on_exportar_pdf_click(pedido_selecionado)

    # --- Funções Públicas (chamadas pelo main.py) ---

    def carregar_pedidos(self, pedidos: list):
        """ Limpa o Treeview MESTRE e carrega a lista de pedidos. """
        for i in self.tree.get_children():
            self.tree.delete(i)

        for i, pedido in enumerate(pedidos):
            pedido_formatado = list(pedido)
            try:
                # Padroniza para formato EN (8,400.00)
                pedido_formatado[3] = f"{float(pedido[3]):,.2f}"
            except (ValueError, TypeError):
                pedido_formatado[3] = "0.00"

            tag = self.tag_even if i % 2 == 0 else self.tag_odd
            self.tree.insert('', tk.END, values=pedido_formatado, tags=(tag,))

    def carregar_itens(self, itens: list):
        """ Limpa o Treeview DETALHE e carrega a lista de itens. """
        for i in self.tree_itens.get_children():
            self.tree_itens.delete(i)

        for i, item in enumerate(itens):
            # item: (id, produto, quantidade, preco_unit)
            item_id, produto, qtd, preco_unit = item
            subtotal = qtd * preco_unit

            # Formata para padrão EN (8,400.00)
            preco_str = f"R$ {preco_unit:,.2f}"
            subtotal_str = f"R$ {subtotal:,.2f}"

            tag = self.tag_even if i % 2 == 0 else self.tag_odd
            self.tree_itens.insert('', tk.END,
                                   values=(item_id, produto, qtd, preco_str, subtotal_str),
                                   tags=(tag,))