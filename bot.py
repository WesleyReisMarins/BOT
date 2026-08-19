"""
Bot de Controle Financeiro para Telegram.

Comandos:
/start        - mensagem de boas-vindas
/gasto <valor> <descrição>   - registra um gasto (ex: /gasto 45 mercado)
/resumo       - mostra o resumo do mês atual (texto)
/grafico      - envia o gráfico de pizza do mês atual
/historico    - lista os últimos lançamentos
/desfazer     - apaga o último lançamento
/ajuda        - lista de comandos

Você também pode mandar direto, sem comando, no formato:
"Gastei 45 no mercado" ou "45 uber"
O bot tenta interpretar automaticamente.
"""
import os
import re
import logging
from datetime import datetime

from dotenv import load_dotenv
from telegram import Update, InputFile
from telegram.ext import (
    Application, CommandHandler, MessageHandler, ContextTypes, filters
)

from database import (
    init_db, adicionar_lancamento, listar_lancamentos,
    resumo_por_categoria, excluir_ultimo_lancamento
)
from categorizer import categorizar
from charts import gerar_grafico_pizza

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Regex para tentar extrair valor de uma mensagem em texto livre
VALOR_REGEX = re.compile(r"(\d+[.,]?\d*)")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Olá! Eu sou seu bot de controle financeiro.\n\n"
        "Você pode registrar um gasto assim:\n"
        "  /gasto 45 mercado\n"
        "ou simplesmente escrever:\n"
        "  Gastei 45 no mercado\n\n"
        "Comandos disponíveis:\n"
        "/resumo - resumo do mês atual\n"
        "/grafico - gráfico de gastos por categoria\n"
        "/historico - últimos lançamentos\n"
        "/desfazer - apaga o último lançamento\n"
        "/ajuda - mostra esta mensagem"
    )


async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)


async def registrar_gasto(update: Update, context: ContextTypes.DEFAULT_TYPE, valor: float, descricao: str):
    user_id = update.effective_user.id
    categoria = categorizar(descricao)
    adicionar_lancamento(user_id, valor, descricao, categoria)

    await update.message.reply_text(
        f"✅ Gasto registrado!\n\n"
        f"💰 Valor: R$ {valor:,.2f}\n"
        f"📝 Descrição: {descricao}\n"
        f"🏷️ Categoria: {categoria}\n\n"
        f"Se a categoria estiver errada, me avise que eu ajusto a lógica."
    )


async def comando_gasto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/gasto 45 mercado"""
    args = context.args
    if not args or len(args) < 2:
        await update.message.reply_text(
            "Use assim: /gasto 45 mercado\n(valor e depois a descrição)"
        )
        return

    valor_str = args[0].replace(",", ".")
    try:
        valor = float(valor_str)
    except ValueError:
        await update.message.reply_text("Não consegui entender o valor. Exemplo: /gasto 45 mercado")
        return

    descricao = " ".join(args[1:])
    await registrar_gasto(update, context, valor, descricao)


async def mensagem_livre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Tenta interpretar mensagens em texto livre, tipo:
    "Gastei 45 no mercado" ou "45 uber"
    """
    texto = update.message.text.strip()
    match = VALOR_REGEX.search(texto)

    if not match:
        await update.message.reply_text(
            "Não consegui identificar um valor na sua mensagem.\n"
            "Tente algo como: 'Gastei 45 no mercado' ou '/gasto 45 mercado'"
        )
        return

    valor_str = match.group(1).replace(",", ".")
    try:
        valor = float(valor_str)
    except ValueError:
        await update.message.reply_text("Não consegui entender o valor informado.")
        return

    # remove o valor do texto para sobrar a descrição
    descricao = (texto[:match.start()] + texto[match.end():]).strip()
    # limpa palavras comuns tipo "gastei", "no", "em", "com", "r$"
    descricao = re.sub(
        r"\b(gastei|gasto|no|na|em|com|de|do|da|reais|r\$)\b", "", descricao,
        flags=re.IGNORECASE
    ).strip()
    descricao = re.sub(r"\s+", " ", descricao).strip()

    if not descricao:
        descricao = "Sem descrição"

    await registrar_gasto(update, context, valor, descricao)


async def resumo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    hoje = datetime.now()
    dados = resumo_por_categoria(user_id, mes=hoje.month, ano=hoje.year)

    if not dados:
        await update.message.reply_text("Você ainda não tem lançamentos este mês.")
        return

    total = sum(row["total"] for row in dados)
    linhas = [f"📊 Resumo de {hoje.strftime('%m/%Y')}\n"]
    for row in dados:
        pct = (row["total"] / total) * 100
        linhas.append(f"  {row['categoria']}: R$ {row['total']:,.2f} ({pct:.1f}%)")
    linhas.append(f"\n💰 Total: R$ {total:,.2f}")

    await update.message.reply_text("\n".join(linhas))


async def grafico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    hoje = datetime.now()
    dados = resumo_por_categoria(user_id, mes=hoje.month, ano=hoje.year)

    if not dados:
        await update.message.reply_text("Você ainda não tem lançamentos este mês para gerar o gráfico.")
        return

    buffer = gerar_grafico_pizza(dados, titulo=f"Gastos em {hoje.strftime('%m/%Y')}")
    await update.message.reply_photo(photo=InputFile(buffer, filename="grafico.png"))


async def historico(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    dados = listar_lancamentos(user_id)[:10]  # últimos 10

    if not dados:
        await update.message.reply_text("Você ainda não tem lançamentos registrados.")
        return

    linhas = ["🧾 Últimos lançamentos:\n"]
    for row in dados:
        data = datetime.fromisoformat(row["data"]).strftime("%d/%m %H:%M")
        linhas.append(
            f"  {data} — R$ {row['valor']:,.2f} — {row['descricao']} ({row['categoria']})"
        )

    await update.message.reply_text("\n".join(linhas))


async def desfazer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    sucesso = excluir_ultimo_lancamento(user_id)
    if sucesso:
        await update.message.reply_text("🗑️ Último lançamento removido.")
    else:
        await update.message.reply_text("Não há lançamentos para remover.")


def main():
    if not TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN não encontrado. Configure o arquivo .env "
            "(veja .env.example)."
        )

    init_db()

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CommandHandler("gasto", comando_gasto))
    app.add_handler(CommandHandler("resumo", resumo))
    app.add_handler(CommandHandler("grafico", grafico))
    app.add_handler(CommandHandler("historico", historico))
    app.add_handler(CommandHandler("desfazer", desfazer))

    # qualquer mensagem de texto que não seja comando
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mensagem_livre))

    logger.info("Bot iniciado. Aguardando mensagens...")
    app.run_polling()


if __name__ == "__main__":
    main()
