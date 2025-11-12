import tkinter as tk
from tkinter import ttk


class DashboardView(ttk.Frame):
    """
    Frame (View) para o Dashboard com os principais KPIs
    e a nova seção de Análise de IA (Prompt 9).
    """

    def __init__(self, parent, on_atualizar_click, on_analisar_click):  # <-- NOVO CALLBACK
        super().__init__(parent, padding=20)
        self.on_atualizar_click = on_atualizar_click
        self.on_analisar_click = on_analisar_click  # <-- NOVO

        # --- Frame Principal ---
        frame_main = ttk.Frame(self)
        frame_main.pack(fill=tk.BOTH, expand=True)

        # --- Título e Botão de Atualizar ---
        frame_header = ttk.Frame(frame_main)
        frame_header.pack(fill=tk.X, pady=(0, 20))

        lbl_titulo = ttk.Label(frame_header, text="Dashboard de Performance", font=("-size 16 -weight bold"))
        lbl_titulo.pack(side=tk.LEFT)

        btn_atualizar = ttk.Button(frame_header, text="🔄 Atualizar KPIs",
                                   command=self.on_atualizar_click,
                                   style="Accent.TButton")
        btn_atualizar.pack(side=tk.RIGHT)

        # --- Container para os Cartões KPI ---
        frame_kpis = ttk.Frame(frame_main)
        frame_kpis.pack(fill=tk.BOTH, expand=True)  # Alterado para fill BOTH
        frame_kpis.columnconfigure((0, 1, 2), weight=1)
        frame_kpis.rowconfigure(0, weight=1)  # Faz os cartões crescerem na vertical

        # --- Cartão 1: Total de Clientes ---
        card1 = ttk.LabelFrame(frame_kpis, text="Total de Clientes", padding=20)
        card1.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        content_frame1 = ttk.Frame(card1)
        content_frame1.pack(expand=True)  # Centraliza
        lbl_icon1 = ttk.Label(content_frame1, text="👥", font=("-size 40"))
        lbl_icon1.pack(side=tk.LEFT, padx=(10, 15))
        self.lbl_total_clientes_valor = ttk.Label(content_frame1, text="...", font=("-size 40 -weight bold"))
        self.lbl_total_clientes_valor.pack(side=tk.LEFT, padx=(0, 10))

        # --- Cartão 2: Pedidos no Mês ---
        card2 = ttk.LabelFrame(frame_kpis, text="Total de Pedidos (Mês Atual)", padding=20)
        card2.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        content_frame2 = ttk.Frame(card2)
        content_frame2.pack(expand=True)
        lbl_icon2 = ttk.Label(content_frame2, text="📦", font=("-size 40"))
        lbl_icon2.pack(side=tk.LEFT, padx=(10, 15))
        self.lbl_pedidos_mes_valor = ttk.Label(content_frame2, text="...", font=("-size 40 -weight bold"))
        self.lbl_pedidos_mes_valor.pack(side=tk.LEFT, padx=(0, 10))

        # --- Cartão 3: Ticket Médio ---
        card3 = ttk.LabelFrame(frame_kpis, text="Ticket Médio (Geral)", padding=20)
        card3.grid(row=0, column=2, sticky="nsew", padx=10, pady=10)
        content_frame3 = ttk.Frame(card3)
        content_frame3.pack(expand=True)
        lbl_icon3 = ttk.Label(content_frame3, text="💲", font=("-size 32"))
        lbl_icon3.pack(side=tk.LEFT, padx=(10, 15))
        self.lbl_ticket_medio_valor = ttk.Label(content_frame3, text="...", font=("-size 32 -weight bold"))
        self.lbl_ticket_medio_valor.pack(side=tk.LEFT, padx=(0, 10))

        # --- Área de Análise IA (PROMPT 9) ---
        frame_ia = ttk.LabelFrame(frame_main, text="Análise de IA dos Últimos Pedidos", padding=15)
        frame_ia.pack(fill=tk.BOTH, expand=True, pady=(20, 0), padx=10)

        # Botão para iniciar a análise
        self.btn_analisar = ttk.Button(frame_ia, text="🤖 Analisar Últimos 5 Pedidos",
                                       command=self.on_analisar_click,
                                       style="Success.TButton")  # Botão verde
        self.btn_analisar.pack(pady=5)

        # Frame para o Text e a Scrollbar
        frame_texto_ia = ttk.Frame(frame_ia)
        frame_texto_ia.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Scrollbar
        scrollbar_ia = ttk.Scrollbar(frame_texto_ia)
        scrollbar_ia.pack(side=tk.RIGHT, fill=tk.Y)

        # Text Widget (para exibir o resultado)
        self.txt_analise_ia = tk.Text(
            frame_texto_ia,
            height=7,
            wrap=tk.WORD,  # Quebra de linha por palavra
            font=("Arial", 10),  # Fonte padrão
            relief=tk.FLAT,  # Remove a borda feia do tk.Text
            yscrollcommand=scrollbar_ia.set
        )
        self.txt_analise_ia.pack(fill=tk.BOTH, expand=True)
        scrollbar_ia.config(command=self.txt_analise_ia.yview)

        # Configura o Text widget para usar as cores do tema (dark/light)
        try:
            bg_color = self.txt_analise_ia.cget('background')
            self.txt_analise_ia.configure(
                background=self.winfo_toplevel().option_get('background', 'TLabel'),
                foreground=self.winfo_toplevel().option_get('foreground', 'TLabel'),
                insertbackground=self.winfo_toplevel().option_get('foreground', 'TLabel')
            )
        except tk.TclError:
            pass  # Falha em pegar as cores do tema

        # ===================================================================
        # AQUI ESTÁ A CORREÇÃO FINAL: Mudar de 'disabled' para 'normal'
        self.exibir_analise_ia("Clique no botão 'Analisar' para gerar insights...", 'normal')
        # ===================================================================


    def atualizar_kpis(self, total_clientes: int, total_pedidos_mes: int, ticket_medio: float):
        """ Recebe os valores do controlador e atualiza os labels na UI. """
        self.lbl_total_clientes_valor.config(text=f"{total_clientes}")
        self.lbl_pedidos_mes_valor.config(text=f"{total_pedidos_mes}")

        formatted_ticket = f"R$ {ticket_medio:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        self.lbl_ticket_medio_valor.config(text=formatted_ticket)

    def exibir_analise_ia(self, texto: str, estado: str = 'normal'):
        """
        Exibe o texto da análise de IA no Text widget.
        'estado' pode ser 'normal' ou 'disabled' (para carregamento).
        """
        self.txt_analise_ia.config(state=tk.NORMAL)
        self.txt_analise_ia.delete("1.0", tk.END)
        self.txt_analise_ia.insert("1.0", texto)

        if estado == 'disabled':
            self.txt_analise_ia.config(state=tk.DISABLED)
            self.btn_analisar.config(state=tk.DISABLED, text="🤖 Analisando... Aguarde...")
        else:
            self.txt_analise_ia.config(state=tk.NORMAL) # <- Correto
            self.btn_analisar.config(state=tk.NORMAL, text="🤖 Analisar Últimos 5 Pedidos") # <- Correto