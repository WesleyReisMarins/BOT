"""
Camada de acesso ao banco de dados (SQLite).
Guarda os lançamentos financeiros de cada usuário.
"""
import sqlite3
from datetime import datetime
from contextlib import contextmanager

DB_PATH = "financas.db"


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Cria as tabelas se ainda não existirem."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lancamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                valor REAL NOT NULL,
                descricao TEXT NOT NULL,
                categoria TEXT NOT NULL,
                data TEXT NOT NULL
            )
        """)


def adicionar_lancamento(user_id: int, valor: float, descricao: str, categoria: str):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO lancamentos (user_id, valor, descricao, categoria, data)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, valor, descricao, categoria, datetime.now().isoformat())
        )


def listar_lancamentos(user_id: int, mes: int = None, ano: int = None):
    """Retorna os lançamentos de um usuário, opcionalmente filtrando por mês/ano."""
    with get_connection() as conn:
        if mes and ano:
            cursor = conn.execute(
                """SELECT * FROM lancamentos
                   WHERE user_id = ?
                   AND strftime('%m', data) = ?
                   AND strftime('%Y', data) = ?
                   ORDER BY data DESC""",
                (user_id, f"{mes:02d}", str(ano))
            )
        else:
            cursor = conn.execute(
                "SELECT * FROM lancamentos WHERE user_id = ? ORDER BY data DESC",
                (user_id,)
            )
        return cursor.fetchall()


def resumo_por_categoria(user_id: int, mes: int = None, ano: int = None):
    """Retorna total gasto por categoria."""
    with get_connection() as conn:
        if mes and ano:
            cursor = conn.execute(
                """SELECT categoria, SUM(valor) as total
                   FROM lancamentos
                   WHERE user_id = ?
                   AND strftime('%m', data) = ?
                   AND strftime('%Y', data) = ?
                   GROUP BY categoria
                   ORDER BY total DESC""",
                (user_id, f"{mes:02d}", str(ano))
            )
        else:
            cursor = conn.execute(
                """SELECT categoria, SUM(valor) as total
                   FROM lancamentos
                   WHERE user_id = ?
                   GROUP BY categoria
                   ORDER BY total DESC""",
                (user_id,)
            )
        return cursor.fetchall()


def excluir_ultimo_lancamento(user_id: int):
    """Remove o lançamento mais recente do usuário (para comando /desfazer)."""
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT id FROM lancamentos WHERE user_id = ? ORDER BY data DESC LIMIT 1",
            (user_id,)
        )
        row = cursor.fetchone()
        if row:
            conn.execute("DELETE FROM lancamentos WHERE id = ?", (row["id"],))
            return True
        return False
