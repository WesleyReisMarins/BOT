"""
Categorização automática de gastos baseada em palavras-chave.

Como funciona:
- Cada categoria tem uma lista de palavras/expressões associadas.
- O texto do gasto é comparado (sem acentos, minúsculo) contra essas listas.
- A primeira categoria que bater uma palavra-chave é escolhida.
- Se nada bater, cai em "Outros".

Fica fácil de editar: só adicionar/remover palavras nas listas abaixo.
"""
import unicodedata

CATEGORIAS = {
    "Alimentação": [
        "ifood", "restaurante", "lanche", "lanchonete", "rango", "comida",
        "almoço", "almoco", "janta", "jantar", "padaria", "pizza", "hamburguer",
        "hamburger", "cafe", "café", "bar", "cerveja", "delivery", "marmita"
    ],
    "Mercado": [
        "mercado", "supermercado", "atacadao", "atacadão", "feira", "hortifruti",
        "acougue", "açougue", "compras do mes", "compras do mês"
    ],
    "Transporte": [
        "uber", "99", "taxi", "táxi", "gasolina", "combustivel", "combustível",
        "onibus", "ônibus", "metro", "metrô", "passagem", "estacionamento",
        "pedagio", "pedágio", "posto"
    ],
    "Moradia": [
        "aluguel", "condominio", "condomínio", "luz", "energia", "agua", "água",
        "internet", "gas", "gás", "iptu", "reforma", "manutencao", "manutenção"
    ],
    "Saúde": [
        "farmacia", "farmácia", "remedio", "remédio", "medico", "médico",
        "consulta", "dentista", "plano de saude", "plano de saúde", "exame",
        "academia"
    ],
    "Lazer": [
        "cinema", "netflix", "spotify", "show", "viagem", "hotel", "pousada",
        "streaming", "jogo", "bar", "festa", "parque"
    ],
    "Educação": [
        "curso", "faculdade", "livro", "mensalidade", "material escolar",
        "escola", "apostila"
    ],
    "Vestuário": [
        "roupa", "sapato", "tenis", "tênis", "camisa", "calca", "calça", "loja"
    ],
    "Outros": []
}


def _normalizar(texto: str) -> str:
    """Remove acentos e coloca em minúsculo para facilitar a comparação."""
    texto = texto.lower().strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto


def categorizar(descricao: str) -> str:
    """Recebe a descrição do gasto e retorna a categoria identificada."""
    descricao_norm = _normalizar(descricao)

    for categoria, palavras in CATEGORIAS.items():
        for palavra in palavras:
            if _normalizar(palavra) in descricao_norm:
                return categoria

    return "Outros"
