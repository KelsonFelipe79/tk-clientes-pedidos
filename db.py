import sqlite3

# Define o nome do arquivo do banco de dados
DATABASE = 'gestao_pedidos.db'


def inicializar_db():
    """
    Cria as tabelas necessárias (clientes, pedidos, itens_pedido)
    no banco de dados SQLite se elas não existirem.
    """

    # SQL para criar as tabelas
    sql_creates = [
        """
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT,
            telefone TEXT
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id INTEGER NOT NULL,
            data TEXT NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY (cliente_id) REFERENCES clientes (id)
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS itens_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            produto TEXT NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unit REAL NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos (id) ON DELETE CASCADE
        );
        """
    ]

    try:
        # Conecta ao banco (cria o arquivo se não existir)
        # O 'with' garante o commit ou rollback e o fechamento da conexão.
        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            # O 'executescript' permite executar múltiplos comandos SQL de uma vez
            for statement in sql_creates:
                cursor.execute(statement)
        print("Banco de dados e tabelas criados com sucesso.")

    except sqlite3.Error as e:
        print(f"Erro ao inicializar o banco de dados: {e}")


def executar_comando(sql: str, params: tuple = (), fetch=None):
    """
    Executa um comando SQL parametrizado de forma segura.

    Args:
        sql (str): A string SQL (ex: "INSERT INTO ... (?, ?)")
        params (tuple): Uma tupla de parâmetros para o SQL.
        fetch (str, optional): 'one' (para fetchone), 'all' (para fetchall).
                               Se None, executa CUD (INSERT, UPDATE, DELETE).

    Returns:
        mixed: Resultados (se fetch) ou ID (se INSERT) ou True/False.
    """
    try:
        with sqlite3.connect(DATABASE) as conn:
            # Habilita o suporte a chaves estrangeiras (importante!)
            conn.execute("PRAGMA foreign_keys = ON;")

            cursor = conn.cursor()
            cursor.execute(sql, params)

            if fetch == 'one':
                return cursor.fetchone()
            if fetch == 'all':
                return cursor.fetchall()

            # Se for CUD (fetch=None), o 'with' fará o commit automático

            # Se for um INSERT, retorna o ID do novo registro
            if sql.strip().upper().startswith('INSERT'):
                return cursor.lastrowid

            return True  # Sucesso genérico para UPDATE/DELETE

    except sqlite3.Error as e:
        print(f"Erro ao executar comando: {e}\nSQL: {sql}\nParams: {params}")
        # O 'with' faz o rollback automático em caso de exceção
        return False  # Indica falha


# --- Bloco de Execução Principal ---
if __name__ == '__main__':
    print("Inicializando o banco de dados...")
    inicializar_db()
    print("Banco de dados pronto para uso.")