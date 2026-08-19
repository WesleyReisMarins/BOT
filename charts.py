"""
Geração de gráficos de gastos usando matplotlib.
"""
import matplotlib
matplotlib.use("Agg")  # não precisa de tela, só gera imagem
import matplotlib.pyplot as plt
import io


def gerar_grafico_pizza(dados, titulo="Gastos por categoria"):
    """
    dados: lista de linhas do banco com colunas 'categoria' e 'total'
    Retorna um BytesIO pronto para enviar no Telegram.
    """
    categorias = [row["categoria"] for row in dados]
    valores = [row["total"] for row in dados]

    if not categorias:
        return None

    fig, ax = plt.subplots(figsize=(6, 6))
    cores = plt.cm.Set3.colors
    ax.pie(
        valores,
        labels=[f"{c}\nR$ {v:,.2f}" for c, v in zip(categorias, valores)],
        autopct="%1.1f%%",
        startangle=90,
        colors=cores
    )
    ax.set_title(titulo, fontsize=14, fontweight="bold")
    ax.axis("equal")

    buffer = io.BytesIO()
    plt.savefig(buffer, format="png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return buffer


def gerar_grafico_barras(dados, titulo="Gastos por categoria"):
    """Alternativa em barras horizontais, útil quando há muitas categorias."""
    categorias = [row["categoria"] for row in dados]
    valores = [row["total"] for row in dados]

    if not categorias:
        return None

    fig, ax = plt.subplots(figsize=(7, 5))
    ax.barh(categorias, valores, color="#4C72B0")
    ax.set_xlabel("Valor gasto (R$)")
    ax.set_title(titulo, fontsize=14, fontweight="bold")
    ax.invert_yaxis()

    for i, v in enumerate(valores):
        ax.text(v, i, f" R$ {v:,.2f}", va="center")

    buffer = io.BytesIO()
    plt.savefig(buffer, format="png", bbox_inches="tight", dpi=150)
    plt.close(fig)
    buffer.seek(0)
    return buffer
