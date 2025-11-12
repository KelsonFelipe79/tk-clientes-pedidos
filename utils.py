import csv
import logging
import os
import webbrowser
from tkinter import messagebox, filedialog
from datetime import datetime
import json
import requests

# --- Constantes de Log ---
LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "app.log")
# -----------------------------

# Tenta importar o reportlab
PDF_HABILITADO = False
try:
    from reportlab.lib.pagesizes import A4
    # Imports completos do reportlab
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from reportlab.lib.units import inch

    PDF_HABILITADO = True
except ImportError:
    logging.warning("Biblioteca 'reportlab' não encontrada. A exportação para PDF estará desabilitada.")
    logging.warning("Instale com: pip install reportlab")


# --- Função para Limpar Log ---
def limpar_log_file():
    """Deleta o arquivo de log do disco."""
    try:
        if os.path.exists(LOG_FILE):
            os.remove(LOG_FILE)
            logging.info("Arquivo de log limpo pelo usuário.")
        return True
    except PermissionError:
        logging.error("Falha ao limpar log: Permissão negada.")
        messagebox.showerror("Erro",
                             f"Não foi possível limpar o log. O arquivo pode estar sendo usado por outro processo.")
        return False
    except Exception as e:
        logging.error(f"Falha ao limpar log: {e}")
        messagebox.showerror("Erro", f"Não foi possível limpar o log: {e}")
        return False


# --- LÓGICA DE IA (PROMPT 9) ---

API_KEY = "AIzaSyBEeChadViyI_GP3JwcJMUX53xOEZ8c6r4"




def _preprocessar_dados_para_ia(dados_pedidos: list) -> str:
    # (Esta função estava correta)
    if not dados_pedidos:
        return "Não há dados de pedidos para analisar."
    pedidos_agrupados = {}
    for (pid, data, cliente, produto, qtd, preco) in dados_pedidos:
        if pid not in pedidos_agrupados:
            pedidos_agrupados[pid] = {'data': data, 'cliente': cliente, 'itens': []}
        subtotal = qtd * preco
        pedidos_agrupados[pid]['itens'].append(
            f"{produto} (Qtd: {qtd}, Preço Unit: R${preco:.2f}, Subtotal: R${subtotal:.2f})"
        )
    texto_formatado = "Dados dos 5 pedidos mais recentes:\n\n"
    for pid, info in pedidos_agrupados.items():
        texto_formatado += f"Pedido ID {pid} (Cliente: {info['cliente']}, Data: {info['data']}):\n"
        for item_str in info['itens']:
            texto_formatado += f"  - {item_str}\n"
        texto_formatado += "\n"
    return texto_formatado


def analisar_pedidos(dados_pedidos: list) -> str:
    logging.info("Iniciando análise de IA...")

    # Verificação de segurança (corrigida)
    if not API_KEY or API_KEY == "COLE_A_SUA_NOVA_CHAVE_DO_AI_STUDIO_AQUI":
        logging.error("API_KEY não configurada no utils.py")
        return ("ERRO DE CONFIGURAÇÃO:\n\n"
                "A Chave de API (API_KEY) não foi definida no arquivo utils.py.\n\n"
                "Por favor, obtenha sua *NOVA* chave no Google AI Studio e cole na variável API_KEY "
                "no topo do arquivo utils.py para continuar.")

    try:
        user_prompt = _preprocessar_dados_para_ia(dados_pedidos)
        if user_prompt == "Não há dados de pedidos para analisar.":
            return user_prompt

        system_prompt = """
        Aja como um analista de negócios sênior. Você receberá os dados brutos dos 
        últimos 5 pedidos de um sistema de gestão. 
        Seu objetivo é gerar um resumo executivo curto (máximo 5-7 linhas) 
        com insights acionáveis. Não repita os dados linha por linha.
        Foque em:
        - Produtos que estão vendendo bem (mais vendidos).
        - Clientes que estão comprando com frequência.
        - O valor médio (ticket médio) desses pedidos.
        - Qualquer padrão óbvio.
        Responda em português do Brasil, em tom profissional e direto.
        """


        API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"


        payload = {
            "contents": [{"parts": [{"text": user_prompt}]}],
            "systemInstruction": {"parts": [{"text": system_prompt}]}
        }


        headers = {'Content-Type': 'application/json'}
        response = requests.post(API_URL, headers=headers, data=json.dumps(payload), timeout=30)
        response.raise_for_status()
        result = response.json()

        if "candidates" in result and result["candidates"]:
            candidate = result["candidates"][0]
            if "content" in candidate and "parts" in candidate["content"]:
                text = candidate["content"]["parts"][0]["text"]
                logging.info("Análise de IA recebida com sucesso.")
                return text.strip()

        logging.warning(f"Resposta da API recebida, mas em formato inesperado: {result}")
        return "Erro: A API de IA retornou uma resposta vazia ou em formato inesperado."

    except requests.exceptions.Timeout:
        logging.error("Timeout ao chamar a API de IA.")
        return "Erro: A requisição para a API de IA demorou muito (timeout)."
    except requests.exceptions.HTTPError as http_err:
        logging.error(f"Erro HTTP da API de IA: {http_err}")
        return f"Erro na API ({http_err.response.status_code}): {http_err.response.text}"
    except requests.exceptions.RequestException as e:
        logging.error(f"Erro de rede ao chamar a API de IA: {e}")
        return f"Erro de conexão com a API de IA: {e}"
    except Exception as e:
        logging.error(f"Erro inesperado no processamento da IA: {e}")
        return f"Ocorreu um erro inesperado durante a análise: {e}"


# --- Funções de Exportação (CSV e PDF) ---

def _abrir_arquivo(filepath):
    try:
        abs_path = os.path.abspath(filepath)
        webbrowser.open(f"file://{abs_path}")
        logging.info(f"Abrindo arquivo: {abs_path}")
    except Exception as e:
        logging.error(f"Não foi possível abrir o arquivo {filepath}: {e}")
        messagebox.showwarning("Aviso", f"Não foi possível abrir o arquivo automaticamente: {e}")


def exportar_pedido_csv(pedido_info: dict, itens_pedido: list):
    if not pedido_info or not itens_pedido:
        messagebox.showerror("Erro", "Dados inválidos para exportação.")
        return
    pedido_id = pedido_info['id']
    data_pedido = pedido_info['data']
    cliente_nome = pedido_info['cliente_nome']
    total_pedido = pedido_info['total']
    filepath = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("Arquivos CSV", "*.csv"), ("Todos os arquivos", "*.*")],
        initialfile=f"pedido_{pedido_id}_{cliente_nome.replace(' ', '_')}.csv",
        title="Salvar CSV do Pedido"
    )
    if not filepath:
        logging.info("Exportação CSV cancelada pelo usuário.")
        return
    logging.info(f"Exportando CSV para: {filepath}")
    try:
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(["Relatório de Pedido"])
            writer.writerow([])
            writer.writerow(["Pedido ID:", pedido_id])
            writer.writerow(["Cliente:", cliente_nome])
            writer.writerow(["Data:", data_pedido])
            writer.writerow(["Total do Pedido:", f"R$ {total_pedido:,.2f}"])
            writer.writerow([])
            writer.writerow(["Itens do Pedido"])
            writer.writerow(
                ["ID Item", "Pedido ID", "Produto", "Quantidade", "Preço Unit.", "Subtotal"])
            for item in itens_pedido:
                item_id, pid, produto, qtd, preco_unit = item
                subtotal = qtd * preco_unit
                writer.writerow([item_id, pid, produto, qtd, f"R$ {preco_unit:,.2f}", f"R$ {subtotal:.2f}"])
        messagebox.showinfo("Sucesso", f"Relatório CSV salvo com sucesso em:\n{filepath}")
        _abrir_arquivo(filepath)
    except IOError as e:
        logging.error(f"Erro de E/S ao salvar CSV: {e}")
        messagebox.showerror("Erro de Arquivo", f"Não foi possível salvar o arquivo:\n{e}")
    except Exception as e:
        logging.error(f"Erro inesperado ao gerar CSV: {e}")
        messagebox.showerror("Erro", f"Ocorreu um erro inesperado:\n{e}")


def exportar_pedido_pdf(pedido_info: dict, itens_pedido: list):
    if not PDF_HABILITADO:
        messagebox.showwarning("PDF Desabilitado",
                               "A biblioteca 'reportlab' não está instalada. "
                               "Instale com: pip install reportlab")
        return
    if not pedido_info or not itens_pedido:
        messagebox.showerror("Erro", "Dados inválidos para exportação.")
        return
    pedido_id = pedido_info['id']
    data_pedido = pedido_info['data']
    cliente_nome = pedido_info['cliente_nome']
    total_pedido = pedido_info['total']
    filepath = filedialog.asksaveasfilename(
        defaultextension=".pdf",
        filetypes=[("Arquivos PDF", "*.pdf"), ("Todos os arquivos", "*.*")],
        initialfile=f"pedido_{pedido_id}_{cliente_nome.replace(' ', '_')}.csv",
        title="Salvar PDF do Pedido"
    )
    if not filepath:
        logging.info("Exportação PDF cancelada pelo usuário.")
        return
    logging.info(f"Exportando PDF para: {filepath}")
    try:
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=inch / 2, leftMargin=inch / 2, topMargin=inch / 2,
                                bottomMargin=inch / 2)
        styles = getSampleStyleSheet()
        story = []
        story.append(Paragraph("Relatório de Pedido", styles['h1']))
        story.append(Spacer(1, 12))
        info_data = [
            ["Pedido ID:", f"#{pedido_id}"],
            ["Cliente:", Paragraph(cliente_nome, styles['BodyText'])],
            ["Data:", data_pedido],
            ["Total do Pedido:", Paragraph(f"R$ {total_pedido:,.2f}", styles['h3'])],
        ]
        info_table = Table(info_data, colWidths=[1.5 * inch, 5.5 * inch])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 24))
        story.append(Paragraph("Itens do Pedido", styles['h2']))
        story.append(Spacer(1, 12))
        table_data = [["Produto", "Quantidade", "Preço Unit.", "Subtotal"]]
        for item in itens_pedido:
            _, _, produto, qtd, preco_unit = item
            subtotal = qtd * preco_unit
            table_data.append([
                Paragraph(produto, styles['BodyText']),
                str(qtd),
                f"R$ {preco_unit:,.2f}",
                f"R$ {subtotal:.2f}"
            ])
        item_table = Table(table_data, colWidths=[3.5 * inch, 1 * inch, 1.5 * inch, 1.5 * inch])
        item_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4472C4")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor("#D9E1F2")),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor("#9CC2E5")),
            ('BOX', (0, 0), (-1, -1), 1, colors.black),
            ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(item_table)
        doc.build(story)
        messagebox.showinfo("Sucesso", f"Relatório PDF salvo com sucesso em:\n{filepath}")
        _abrir_arquivo(filepath)
    except IOError as e:
        logging.error(f"Erro de E/S ao salvar PDF: {e}")
        messagebox.showerror("Erro de Arquivo", f"Não foi possível salvar o arquivo:\n{e}")
    except Exception as e:
        logging.error(f"Erro inesperado ao gerar PDF: {e}")
        messagebox.showerror("Erro", f"Ocorreu um erro inesperado:\n{e}")