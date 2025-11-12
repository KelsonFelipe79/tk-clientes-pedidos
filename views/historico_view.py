import tkinter as tk
from tkinter import ttk, messagebox
import logging
import utils  # Para pegar o LOG_FILE


class HistoricoView(tk.Toplevel):
    """
    Janela Toplevel para exibir o arquivo de log (histórico).
    """

    def __init__(self, parent, on_limpar_callback):
        """
        Inicializa a janela de histórico.

        Args:
            parent (tk.Widget): O widget pai (janela principal).
            on_limpar_callback (function): Função a ser chamada quando
                                            o botão 'Limpar' for clicado.
        """
        super().__init__(parent)
        self.parent = parent
        self.on_limpar_callback = on_limpar_callback

        self.title("Histórico de Ações (Logs)")
        self.geometry("800x500")

        # Janela modal
        self.transient(parent)
        self.grab_set()

        self._setup_ui()
        self.recarregar_log()  # Carrega o log ao abrir

    def _setup_ui(self):
        """Cria os widgets da interface."""

        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Frame de Botões (Topo) ---
        frame_botoes = ttk.Frame(main_frame)
        frame_botoes.pack(fill=tk.X, pady=(0, 10))

        btn_atualizar = ttk.Button(frame_botoes, text="🔄 Recarregar",
                                   command=self.recarregar_log,
                                   style="Accent.TButton")
        btn_atualizar.pack(side=tk.LEFT)

        btn_limpar = ttk.Button(frame_botoes, text="❌ Limpar Histórico",
                                command=self._on_limpar_click,
                                style="Accent.Red.TButton")
        btn_limpar.pack(side=tk.RIGHT)

        # --- Frame do Log (Text + Scrollbar) ---
        frame_log = ttk.Frame(main_frame)
        frame_log.pack(fill=tk.BOTH, expand=True)

        scrollbar = ttk.Scrollbar(frame_log)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.txt_log = tk.Text(
            frame_log,
            wrap=tk.WORD,
            font=("Arial", 9),
            yscrollcommand=scrollbar.set,
            relief=tk.FLAT
        )
        self.txt_log.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.txt_log.yview)

        # Tenta aplicar as cores do tema ao tk.Text
        try:
            self.txt_log.configure(
                background=self.winfo_toplevel().option_get('background', 'TLabel'),
                foreground=self.winfo_toplevel().option_get('foreground', 'TLabel'),
                insertbackground=self.winfo_toplevel().option_get('foreground', 'TLabel')
            )
        except tk.TclError:
            pass  # Falha ao pegar cores (ex: tema padrão)

    def recarregar_log(self):
        """Lê o arquivo de log e exibe no Text widget."""
        logging.info("Recarregando visualizador de histórico.")
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.delete("1.0", tk.END)

        try:
            with open(utils.LOG_FILE, 'r', encoding='utf-8') as f:
                # Lê as últimas 1000 linhas (para performance)
                linhas = f.readlines()
                linhas_recentes = linhas[-1000:]  # Pega as últimas 1000

                if not linhas_recentes:
                    self.txt_log.insert("1.0", "O histórico está vazio.")
                else:
                    if len(linhas) > 1000:
                        self.txt_log.insert("1.0", f"--- (Exibindo as últimas 1000 de {len(linhas)} linhas) ---\n\n")

                    # Insere o texto
                    self.txt_log.insert(tk.END, "".join(linhas_recentes))
                    # Rola até o fim
                    self.txt_log.see(tk.END)

        except FileNotFoundError:
            self.txt_log.insert("1.0", "Arquivo de log ainda não foi criado. Realize uma ação para começar.")
        except Exception as e:
            logging.error(f"Erro ao ler arquivo de log: {e}")
            self.txt_log.insert("1.0", f"Erro ao ler o arquivo de log: {e}")

        self.txt_log.config(state=tk.DISABLED)  # Torna somente leitura

    def _on_limpar_click(self):
        """Pede confirmação e chama o callback externo para limpar."""
        if messagebox.askyesno("Confirmar",
                               "Tem certeza que deseja limpar permanentemente o histórico de ações?",
                               parent=self):
            # Chama o callback (main.py) para fazer a limpeza
            self.on_limpar_callback()