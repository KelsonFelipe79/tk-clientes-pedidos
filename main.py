import tkinter as tk
from tkinter import ttk, messagebox
import logging
import logging.handlers  # Para logs
from datetime import datetime
import threading
import os

# Módulos do projeto
import db
import utils

try:
    import sv_ttk  # <- REATIVADO
except ImportError:
    logging.warning("Biblioteca 'sv_ttk' não encontrada. O tema padrão será usado.")


    class sv_ttk_mock:
        @staticmethod
        def set_theme(mode): pass

        @staticmethod
        def toggle_theme(): pass


    sv_ttk = sv_ttk_mock()

# Views (Classes de UI)
from views.clientes_view import ClienteView, ClienteForm
from views.pedidos_view import PedidoView, PedidoForm
from views.dashboard_view import DashboardView
from views.historico_view import HistoricoView


# --- CONFIGURAÇÃO DE LOG (PROMPT 10) ---
def _setup_logging():
    """Configura o logger para salvar em console E em arquivo."""
    os.makedirs(utils.LOG_DIR, exist_ok=True)
    log_format = logging.Formatter(
        "%(asctime)s [%(levelname)-8s] %(message)s (%(filename)s:%(lineno)d)"
    )
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Limpa handlers antigos
    for h in logger.handlers[:]:
        h.close()
        logger.removeHandler(h)

    # 1. Handler do Console
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_format)
    console_handler.setLevel(logging.INFO)
    logger.addHandler(console_handler)

    # 2. Handler do Arquivo (logs/app.log)
    file_handler = logging.handlers.RotatingFileHandler(
        utils.LOG_FILE,
        maxBytes=1 * 1024 * 1024,  # 1 MB
        backupCount=2,
        encoding='utf-8'
    )
    file_handler.setFormatter(log_format)
    file_handler.setLevel(logging.INFO)
    logger.addHandler(file_handler)


# ---------------------------------------------
_setup_logging()
# ---------------------------------------------


# --- Constantes de Cor ---
DARK_GREEN = "#1a9641"
DARK_GREEN_HOVER = "#147532"
DARK_YELLOW = "#fec900"
DARK_YELLOW_HOVER = "#f0b400"
DARK_YELLOW_FG = "black"
LIGHT_GREEN = "#107c10"
LIGHT_GREEN_HOVER = "#0d630d"
LIGHT_YELLOW = "#f7b000"
LIGHT_YELLOW_HOVER = "#e09e00"
LIGHT_YELLOW_FG = "black"


class AppController:
    """
    Classe principal (Controlador) que gerencia a lógica de negócios
    e conecta as Views (UI) ao Modelo (DB).
    """

    def __init__(self, root):
        self.root = root
        self.root.title("Gestão de Clientes & Pedidos")
        self.root.geometry("1000x700")
        self.root.minsize(900, 650)

        self.style = ttk.Style(self.root)
        self.is_dark_theme = True
        self.lista_clientes_cache = []

        try:
            db.inicializar_db()
            logging.info("Banco de dados inicializado com sucesso.")
            self.lista_clientes_cache = self._buscar_lista_clientes()

        except Exception as e:
            logging.error(f"FATAL: Não foi possível inicializar o banco de dados: {e}")
            messagebox.showerror("Erro Crítico", f"Não foi possível iniciar o DB: {e}")
            self.root.destroy()
            return

        # --- Criação do Menu Superior ---
        self._setup_menu()

        # --- Setup da UI principal (Abas) ---
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=(10, 0))

        # --- Aba 1: Dashboard ---
        self.frame_dashboard = DashboardView(
            self.notebook,
            on_atualizar_click=self._atualizar_dashboard,
            on_analisar_click=self.handle_analisar_pedidos
        )
        self.notebook.add(self.frame_dashboard, text="📊 Dashboard")

        # --- Aba 2: Clientes ---
        self.frame_clientes = ClienteView(
            self.notebook,
            on_novo_click=self.handle_novo_cliente,
            on_editar_click=self.handle_editar_cliente,
            on_excluir_click=self.handle_excluir_cliente,
            on_buscar_click=self.handle_buscar_clientes
        )
        self.notebook.add(self.frame_clientes, text="👥 Clientes")

        # --- Aba 3: Relatórios ---
        self.frame_pedidos = PedidoView(
            self.notebook,
            on_novo_click=self.handle_novo_pedido,
            on_filtrar_click=self.handle_filtrar_pedidos,
            on_exportar_csv_click=self.handle_exportar_csv,
            on_exportar_pdf_click=self.handle_exportar_pdf,
            on_pedido_selecionado_click=self.handle_pedido_selecionado,
            lista_clientes=self.lista_clientes_cache
        )
        self.notebook.add(self.frame_pedidos, text="📈 Relatórios")

        # Seleciona o Dashboard como aba inicial
        self.notebook.select(self.frame_dashboard)

        # --- Carregamento Inicial ---
        logging.info("Aplicativo iniciado.")
        self._atualizar_dashboard()
        self.handle_buscar_clientes()
        self.handle_filtrar_pedidos(None, None, None)

        # --- Rodapé (Botão de Tema) ---
        self.frame_rodape = ttk.Frame(self.root, padding=(10, 5))
        self.frame_rodape.pack(side=tk.BOTTOM, fill=tk.X)

        self.btn_toggle_theme = ttk.Button(
            self.frame_rodape,
            text="Mudar para Tema Claro",
            command=self.toggle_theme
        )
        self.btn_toggle_theme.pack(side=tk.RIGHT)

        # Aplica o tema inicial
        self.apply_theme()

        # --- UX: Intercepta o "X" da janela principal ---
        self.root.protocol("WM_DELETE_WINDOW", self._on_sair)

    def _setup_menu(self):
        """Cria e configura o Menu Superior."""
        self.menu_bar = tk.Menu(self.root)

        # --- Menu Arquivo ---
        arquivo_menu = tk.Menu(self.menu_bar, tearoff=0)
        arquivo_menu.add_command(
            label="Sair",
            command=self._on_sair
        )
        self.menu_bar.add_cascade(label="Arquivo", menu=arquivo_menu)

        # --- Menu Navegar ---
        navegar_menu = tk.Menu(self.menu_bar, tearoff=0)
        navegar_menu.add_command(
            label="Dashboard (IA/Análises)",
            command=lambda: self.notebook.select(self.frame_dashboard)
        )
        navegar_menu.add_command(
            label="Clientes",
            command=lambda: self.notebook.select(self.frame_clientes)
        )
        navegar_menu.add_command(
            label="Relatórios (Pedidos)",
            command=lambda: self.notebook.select(self.frame_pedidos)
        )
        self.menu_bar.add_cascade(label="Navegar", menu=navegar_menu)

        # --- Menu Ações ---
        acoes_menu = tk.Menu(self.menu_bar, tearoff=0)
        acoes_menu.add_command(
            label="Atualizar Dashboard",
            command=self._atualizar_dashboard
        )
        acoes_menu.add_separator()
        acoes_menu.add_command(
            label="Novo Cliente...",
            command=self.handle_novo_cliente
        )
        acoes_menu.add_command(
            label="Novo Pedido...",
            command=self.handle_novo_pedido
        )
        self.menu_bar.add_cascade(label="Ações", menu=acoes_menu)

        # --- Menu Opções ---
        opcoes_menu = tk.Menu(self.menu_bar, tearoff=0)
        opcoes_menu.add_command(
            label="Mudar Tema (Claro/Escuro)",
            command=self.toggle_theme
        )
        self.menu_bar.add_cascade(label="Opções", menu=opcoes_menu)

        # --- Menu Histórico ---
        historico_menu = tk.Menu(self.menu_bar, tearoff=0)
        historico_menu.add_command(
            label="Ver Histórico...",
            command=self.handle_abrir_historico
        )
        historico_menu.add_separator()
        historico_menu.add_command(
            label="Limpar Histórico...",
            command=self.handle_limpar_historico
        )
        self.menu_bar.add_cascade(label="Histórico", menu=historico_menu)

        # --- Menu Ajuda ---
        ajuda_menu = tk.Menu(self.menu_bar, tearoff=0)
        ajuda_menu.add_command(label="Sobre...", command=self._on_sobre)
        self.menu_bar.add_cascade(label="Ajuda", menu=ajuda_menu)

        # Adiciona o menu à janela principal
        self.root.config(menu=self.menu_bar)

    def _on_sair(self):
        """Fecha o aplicativo."""
        logging.info("Aplicativo fechado pelo usuário.")
        self.root.destroy()

    def _on_sobre(self):
        """Mostra a janela 'Sobre'."""
        messagebox.showinfo("Sobre Gestão de Pedidos",
                            "Aplicativo de Gestão de Clientes e Pedidos\n"
                            "Desenvolvido por Kelson (com auxílio de IA)\n\n"
                            "Versão: 2.1 (Fase 2 completa)",
                            parent=self.root)

    # --- Lógica de Tema ---
    def apply_theme(self):
        try:
            if self.is_dark_theme:
                sv_ttk.set_theme("dark")
                self.btn_toggle_theme.config(text="Mudar para Tema Claro")
                self.style.configure("Success.TButton", font=("-weight bold"), foreground="white",
                                     background=DARK_GREEN)
                self.style.map("Success.TButton",
                               background=[('active', DARK_GREEN_HOVER), ('hover', DARK_GREEN_HOVER)])
                self.style.configure("Warning.TButton", font=("-weight bold"), foreground=DARK_YELLOW_FG,
                                     background=DARK_YELLOW)
                self.style.map("Warning.TButton",
                               background=[('active', DARK_YELLOW_HOVER), ('hover', DARK_YELLOW_HOVER)])
                even_tag, odd_tag = "evenrow_dark", "oddrow_dark"
                self.style.configure(even_tag, background="#282828")
                self.style.configure(odd_tag, background="#2D2D2D")
            else:
                sv_ttk.set_theme("light")
                self.btn_toggle_theme.config(text="Mudar para Tema Escuro")
                self.style.configure("Success.TButton", font=("-weight bold"), foreground="white",
                                     background=LIGHT_GREEN)
                self.style.map("Success.TButton",
                               background=[('active', LIGHT_GREEN_HOVER), ('hover', LIGHT_GREEN_HOVER)])
                self.style.configure("Warning.TButton", font=("-weight bold"), foreground=LIGHT_YELLOW_FG,
                                     background=LIGHT_YELLOW)
                self.style.map("Warning.TButton",
                               background=[('active', LIGHT_YELLOW_HOVER), ('hover', LIGHT_YELLOW_HOVER)])
                even_tag, odd_tag = "evenrow_light", "oddrow_light"
                self.style.configure(even_tag, background="#f0f0f0")
                self.style.configure(odd_tag, background="#ffffff")

            if hasattr(self, 'frame_clientes'):
                self.frame_clientes.set_row_style_tags(even_tag, odd_tag)
            if hasattr(self, 'frame_pedidos'):
                self.frame_pedidos.set_row_style_tags(even_tag, odd_tag)
        except Exception as e:
            logging.error(f"Falha ao aplicar tema: {e}")

    def toggle_theme(self):
        self.is_dark_theme = not self.is_dark_theme
        logging.info(f"Mudando tema para: {'dark' if self.is_dark_theme else 'light'}")
        self.apply_theme()

    # --- Helpers de Dados ---
    def _buscar_lista_clientes(self):
        try:
            logging.info("Buscando lista de clientes (cache)...")
            clientes = db.executar_comando("SELECT id, nome FROM clientes ORDER BY nome", fetch='all')
            self.lista_clientes_cache = clientes or []
            return self.lista_clientes_cache
        except Exception as e:
            logging.error(f"Erro ao buscar lista de clientes: {e}")
            return []

    # --- Lógica de Clientes (Controlador) ---
    def handle_buscar_clientes(self, termo=""):
        logging.info(f"Buscando clientes com termo: '{termo}'")
        try:
            if termo:
                sql = "SELECT * FROM clientes WHERE nome LIKE ? OR email LIKE ?"
                params = (f'%{termo}%', f'%{termo}%')
            else:
                sql = "SELECT * FROM clientes ORDER BY nome"
                params = ()
            resultados = db.executar_comando(sql, params, fetch='all')
            if hasattr(self, 'frame_clientes'):
                self.frame_clientes.carregar_clientes(resultados or [])
        except Exception as e:
            logging.error(f"Erro ao buscar clientes: {e}")
            messagebox.showerror("Erro de DB", f"Não foi possível buscar clientes: {e}", parent=self.root)

    def handle_salvar_cliente(self, data: dict):
        try:
            if 'id' in data:
                logging.info(f"Atualizando Cliente ID: {data['id']}, Nome: {data['nome']}")
                sql = "UPDATE clientes SET nome=?, email=?, telefone=? WHERE id=?"
                params = (data['nome'], data['email'], data['telefone'], data['id'])
            else:
                logging.info(f"Inserindo Novo Cliente: {data['nome']}")
                sql = "INSERT INTO clientes (nome, email, telefone) VALUES (?, ?, ?)"
                params = (data['nome'], data['email'], data['telefone'])
            sucesso = db.executar_comando(sql, params)
            if sucesso:
                messagebox.showinfo("Sucesso", "Cliente salvo.", parent=self.root)
                self._buscar_lista_clientes()
                self.handle_buscar_clientes()
                self._atualizar_dashboard()
                self.frame_pedidos._popular_combobox_clientes(self.lista_clientes_cache)
            else:
                messagebox.showerror("Erro de DB", "Falha ao salvar o cliente.", parent=self.root)
        except Exception as e:
            logging.error(f"Erro ao salvar cliente: {e}")
            messagebox.showerror("Erro", f"Ocorreu um erro ao salvar: {e}", parent=self.root)
            raise e

    def handle_novo_cliente(self):
        logging.info("Abrindo ClienteForm (Novo).")
        form = ClienteForm(self.root, self.handle_salvar_cliente, cliente=None)
        self.root.wait_window(form)

    def handle_editar_cliente(self, cliente: dict):
        logging.info(f"Abrindo ClienteForm (Editar ID: {cliente.get('id')}).")
        form = ClienteForm(self.root, self.handle_salvar_cliente, cliente=cliente)
        self.root.wait_window(form)

    def handle_excluir_cliente(self, cliente_id: int):
        logging.info(f"Tentando excluir Cliente ID: {cliente_id}")
        try:
            sql = "DELETE FROM clientes WHERE id = ?"
            sucesso = db.executar_comando(sql, (cliente_id,))
            if sucesso:
                messagebox.showinfo("Sucesso", "Cliente excluído.", parent=self.root)
                logging.warning(f"Cliente ID {cliente_id} EXCLUÍDO com sucesso.")
                self._buscar_lista_clientes()
                self.handle_buscar_clientes()
                self._atualizar_dashboard()
                self.frame_pedidos._popular_combobox_clientes(self.lista_clientes_cache)
                self.handle_filtrar_pedidos(None, None, None)
            else:
                messagebox.showerror("Erro de DB", "Falha ao excluir o cliente.", parent=self.root)
        except Exception as e:
            logging.error(f"Erro ao excluir cliente: {e}")
            if "FOREIGN KEY constraint failed" in str(e):
                messagebox.showerror("Erro de Exclusão",
                                     "Não é possível excluir este cliente pois ele possui pedidos associados.",
                                     parent=self.root)
            else:
                messagebox.showerror("Erro", f"Ocorreu um erro ao excluir: {e}", parent=self.root)

    # --- Lógica do Dashboard ---
    def _atualizar_dashboard(self):
        logging.info("Atualizando KPIs do Dashboard...")
        try:
            sql_clientes = "SELECT COUNT(id) FROM clientes"
            total_clientes_result = db.executar_comando(sql_clientes, fetch='one')
            total_clientes = total_clientes_result[0] if total_clientes_result else 0
            sql_pedidos_mes = """
                SELECT COUNT(id) FROM pedidos
                WHERE STRFTIME('%Y-%m', data) = STRFTIME('%Y-%m', 'now')
            """
            pedidos_mes_result = db.executar_comando(sql_pedidos_mes, fetch='one')
            total_pedidos_mes = pedidos_mes_result[0] if pedidos_mes_result else 0
            sql_ticket_medio = "SELECT AVG(total) FROM pedidos"
            ticket_medio_result = db.executar_comando(sql_ticket_medio, fetch='one')
            ticket_medio = ticket_medio_result[0] if ticket_medio_result and ticket_medio_result[0] is not None else 0.0
            self.frame_dashboard.atualizar_kpis(
                total_clientes=total_clientes,
                total_pedidos_mes=total_pedidos_mes,
                ticket_medio=ticket_medio
            )
        except Exception as e:
            logging.error(f"Erro ao atualizar o dashboard: {e}")
            messagebox.showerror("Erro no Dashboard",
                                 f"Não foi possível carregar os dados do dashboard: {e}",
                                 parent=self.root)

    # --- Lógica de Relatórios (Pedidos) ---
    def handle_filtrar_pedidos(self, data_inicio, data_fim, cliente_id):
        logging.info(f"Filtrando relatórios. Início: {data_inicio}, Fim: {data_fim}, Cliente: {cliente_id}")
        try:
            sql = """
                SELECT p.id, p.data, c.nome, p.total 
                FROM pedidos p
                JOIN clientes c ON p.cliente_id = c.id
            """
            params = []
            conditions = []
            if data_inicio:
                conditions.append("p.data >= ?")
                params.append(data_inicio)
            if data_fim:
                conditions.append("p.data <= ?")
                params.append(data_fim)
            if cliente_id:
                conditions.append("p.cliente_id = ?")
                params.append(cliente_id)
            if conditions:
                sql += " WHERE " + " AND ".join(conditions)
            sql += " ORDER BY p.data DESC"
            resultados = db.executar_comando(sql, tuple(params), fetch='all')
            if hasattr(self, 'frame_pedidos'):
                self.frame_pedidos.carregar_pedidos(resultados or [])
        except Exception as e:
            logging.error(f"Erro ao filtrar relatórios: {e}")
            messagebox.showerror("Erro de DB", f"Não foi possível buscar os relatórios: {e}", parent=self.root)

    def _buscar_itens_pedido(self, pedido_id):
        if not pedido_id:
            return []
        try:
            sql = "SELECT id, pedido_id, produto, quantidade, preco_unit FROM itens_pedido WHERE pedido_id = ?"
            return db.executar_comando(sql, (pedido_id,), fetch='all')
        except Exception as e:
            logging.error(f"Erro ao buscar itens do pedido {pedido_id}: {e}")
            return []

    def handle_pedido_selecionado(self, pedido_id: int):
        logging.info(f"Selecionado Pedido ID: {pedido_id}. Buscando itens...")
        if not pedido_id:
            self.frame_pedidos.carregar_itens([])
            return
        try:
            itens = self._buscar_itens_pedido(pedido_id)
            itens_para_view = []
            if itens:
                for item_tupla in itens:
                    itens_para_view.append(
                        (item_tupla[0], item_tupla[2], item_tupla[3], item_tupla[4])
                    )
            self.frame_pedidos.carregar_itens(itens_para_view or [])
        except Exception as e:
            logging.error(f"Erro ao carregar itens do pedido: {e}")
            self.frame_pedidos.carregar_itens([])

    def handle_novo_pedido(self):
        logging.info("Abrindo PedidoForm (Novo).")
        try:
            clientes_atualizados = self._buscar_lista_clientes()
            if not clientes_atualizados:
                messagebox.showwarning("Aviso",
                                       "Não há clientes cadastrados. Cadastre um cliente antes de criar um pedido.",
                                       parent=self.root)
                return
            form = PedidoForm(self.root, self.handle_salvar_pedido, clientes_atualizados)
            self.root.wait_window(form)
        except Exception as e:
            logging.error(f"Erro ao preparar formulário de pedido: {e}")
            messagebox.showerror("Erro", f"Não foi possível abrir o formulário: {e}", parent=self.root)

    def handle_salvar_pedido(self, payload: tuple):
        info_pedido, lista_itens = payload
        logging.info("Iniciando salvamento transacional do pedido...")
        try:
            sql_pedido = "INSERT INTO pedidos (cliente_id, data, total) VALUES (?, ?, ?)"
            params_pedido = (info_pedido['cliente_id'], info_pedido['data'], info_pedido['total'])
            novo_pedido_id = db.executar_comando(sql_pedido, params_pedido)
            if not novo_pedido_id:
                raise Exception("Falha ao criar o registro mestre do pedido (ID nulo).")
            logging.info(
                f"Pedido ID {novo_pedido_id} CRIADO. Cliente ID: {info_pedido['cliente_id']}, Total: {info_pedido['total']}")
            sql_item = "INSERT INTO itens_pedido (pedido_id, produto, quantidade, preco_unit) VALUES (?, ?, ?, ?)"
            for item in lista_itens:
                params_item = (novo_pedido_id, item['produto'], item['qtd'], item['preco'])
                sucesso_item = db.executar_comando(sql_item, params_item)
                if not sucesso_item:
                    raise Exception(f"Fala ao salvar o item: {item['produto']}")
            logging.info(f"Itens salvos para o Pedido ID {novo_pedido_id}.")
            messagebox.showinfo("Sucesso", f"Pedido ID {novo_pedido_id} salvo com sucesso!", parent=self.root)
            self.handle_filtrar_pedidos(None, None, None)
            self._atualizar_dashboard()
        except Exception as e:
            logging.error(f"ERRO NA TRANSAÇÃO: {e}. Rollback executado.")
            messagebox.showerror("Erro na Transação",
                                 f"Não foi possível salvar o pedido: {e}\n\nO banco de dados foi revertido.",
                                 parent=self.root)
            raise e

    # --- Lógica de Exportação (Controlador) ---
    def handle_exportar_csv(self, pedido_info: dict):
        if not pedido_info:
            messagebox.showwarning("Seleção", "Por favor, selecione um pedido para exportar.", parent=self.root)
            return
        logging.info(f"Iniciando exportação CSV para Pedido ID: {pedido_info.get('id')}")
        try:
            pedido_id = pedido_info['id']
            itens = self._buscar_itens_pedido(pedido_id)
            if not itens:
                messagebox.showwarning("Aviso", "Este pedido não contém itens.", parent=self.root)
                return
            utils.exportar_pedido_csv(pedido_info, itens)
        except Exception as e:
            logging.error(f"Erro ao preparar dados para CSV: {e}")
            messagebox.showerror("Erro", f"Não foi possível exportar CSV: {e}", parent=self.root)

    def handle_exportar_pdf(self, pedido_info: dict):
        if not pedido_info:
            messagebox.showwarning("Seleção", "Por favor, selecione um pedido para exportar.", parent=self.root)
            return
        logging.info(f"Iniciando exportação PDF para Pedido ID: {pedido_info.get('id')}")
        try:
            pedido_id = pedido_info['id']
            itens = self._buscar_itens_pedido(pedido_id)
            if not itens:
                messagebox.showwarning("Aviso", "Este pedido não contém itens.", parent=self.root)
                return
            utils.exportar_pedido_pdf(pedido_info, itens)
        except Exception as e:
            logging.error(f"Erro ao preparar dados para PDF: {e}")
            messagebox.showerror("Erro", f"Não foi possível exportar PDF: {e}", parent=self.root)

    # --- LÓGICA DE IA (PROMPT 9) ---
    def _buscar_ultimos_5_pedidos_e_itens(self) -> list:
        try:
            sql = """
            SELECT p.id, p.data, c.nome, ip.produto, ip.quantidade, ip.preco_unit
            FROM pedidos p
            JOIN clientes c ON p.cliente_id = c.id
            JOIN itens_pedido ip ON p.id = ip.pedido_id
            WHERE p.id IN (
                SELECT id FROM pedidos
                ORDER BY data DESC
                LIMIT 5
            )
            ORDER BY p.data DESC, p.id, ip.id;
            """
            dados = db.executar_comando(sql, fetch='all')
            return dados or []
        except Exception as e:
            logging.error(f"Erro ao buscar dados para IA: {e}")
            return []



    # PASSO 1: A função que o botão chama
    def handle_analisar_pedidos(self):
        logging.info("Handle_analisar_pedidos chamado...")
        try:
            # 1. ATUALIZA A UI *IMEDIATAMENTE*
            logging.info("Atualizando UI para estado de 'carregando'.")
            self.frame_dashboard.exibir_analise_ia(
                "Buscando dados e conectando à IA... Por favor, aguarde.",
                'disabled'
            )

            # Força o update dos widgets específicos
            self.frame_dashboard.btn_analisar.update()
            self.frame_dashboard.txt_analise_ia.update()

            # 2. INICIA A THREAD (sem argumentos)
            logging.info("Iniciando a thread de análise...")
            thread_ia = threading.Thread(
                target=self._thread_analise_ia,
                daemon=True
            )
            thread_ia.start()

        except Exception as e:
            logging.error(f"Erro ao iniciar thread de IA (handle): {e}")
            self.frame_dashboard.exibir_analise_ia(f"Erro ao iniciar thread: {e}", 'normal')

    # PASSO 2: A thread que faz o trabalho pesado
    def _thread_analise_ia(self):
        try:
            logging.info("Thread da IA: Buscando dados dos pedidos...")
            dados_pedidos = self._buscar_ultimos_5_pedidos_e_itens()

            logging.info(f"Thread da IA: Dados encontrados ({len(dados_pedidos)} itens). Chamando IA...")

            logging.info("Thread da IA: Chamando utils.analisar_pedidos...")
            resultado_ia = utils.analisar_pedidos(dados_pedidos)  # Passa os dados aqui

            logging.info("Thread da IA: Chamada concluída, agendando atualização da UI.")

            self.root.after(0,
                            lambda: self.frame_dashboard.exibir_analise_ia(resultado_ia, 'normal')
                            )
        except Exception as e:
            logging.error(f"Erro na thread de análise: {e}")
            erro_msg = f"Ocorreu um erro na thread de análise:\n{e}"
            self.root.after(0,
                            lambda: self.frame_dashboard.exibir_analise_ia(erro_msg, 'normal')
                            )

    # --- Funções de Histórico ---
    def handle_abrir_historico(self):
        """Abre a janela de Histórico de Logs."""
        logging.info("Abrindo janela de Histórico de Logs.")

        if hasattr(self, 'hist_window') and self.hist_window.winfo_exists():
            self.hist_window.focus()
            return

        self.hist_window = HistoricoView(self.root, self.handle_limpar_historico)

    def handle_limpar_historico(self):
        """Limpa o arquivo de log e atualiza a view."""
        logging.warning("Usuário solicitou limpeza do histórico de logs.")

        sucesso = utils.limpar_log_file()

        if sucesso:
            _setup_logging()
            logging.info("Arquivo de log limpo e logger reiniciado.")

            if hasattr(self, 'hist_window') and self.hist_window.winfo_exists():
                self.hist_window.recarregar_log()

            messagebox.showinfo("Sucesso", "Histórico de logs foi limpo.", parent=self.root)
        else:
            logging.error("Falha ao limpar o histórico de logs (visto pelo main).")


# --- Bloco de Execução Principal ---
if __name__ == '__main__':
    root = tk.Tk()
    app = AppController(root)
    root.mainloop()