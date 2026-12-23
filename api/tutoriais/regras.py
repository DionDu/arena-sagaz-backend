"""As regras do uso do tutorial, sem banco e sem HTTP (T053 da spec 015).

Aqui moram os vocabulários fechados e os tetos do contrato
(`contracts/uso-do-tutorial.md` §4), num lugar só: `modelos.py` os transforma em
validação, e os testes os comparam com as larguras que o dono validou no
`data-model.md` §1.1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, get_args

# ═══════════════════════════════════════════════════════════════════════════
# Os vocabulários fechados
# ═══════════════════════════════════════════════════════════════════════════
#
# `Literal[...]` do Python é a forma de dizer "só estes valores", e o Pydantic o
# transforma em validação. `get_args` devolve os valores de volta, para quem
# precisa da lista.

#: Os jogos com tutorial. ⚠️ A lista mora AQUI, e não num `CHECK` do banco: o 7º
#: jogo entra com uma linha nesta lista, sem `ALTER` numa tabela com dados.
JogoDoTutorial = Literal["velha", "quatro", "pontinhos", "damas", "xadrez", "gamao"]
JOGOS_DO_TUTORIAL: tuple[str, ...] = get_args(JogoDoTutorial)

#: Quem ensina: os quatro personagens. A dois, é a Cacau.
PersonagemDoTutorial = Literal["cacau", "pita", "tex", "magno"]

# Os três de baixo espelham, um a um, os `CHECK` da 0044.
OrigemDoTutorial = Literal["convite", "botao_partida", "botao_escolha"]
ModoDoTutorial = Literal["vs_cpu", "pvp_local", "desafio"]
RespostaAoConvite = Literal["aceito", "recusado"]

# ═══════════════════════════════════════════════════════════════════════════
# Os tetos
# ═══════════════════════════════════════════════════════════════════════════

#: Quantas linhas cabem num pedido. O app manda em lotes porque o servidor limita
#: os `POST` por IP.
USOS_POR_PEDIDO = 20
#: O maior `SMALLINT` do Postgres.
SMALLINT_MAXIMO = 32_767
#: O maior roteiro previsto. O mais longo de hoje, o do Xadrez, tem 20 passos com
#: a chegada; o teto é sanidade.
PASSOS_MAXIMO = 40
#: Uma hora num passo só: acima disso é relógio com defeito, e não leitura.
TEMPO_MAXIMO_MS = 3_600_000
#: O maior deslocamento de fuso do mundo (UTC+14), em minutos. O mesmo teto de
#: `api/aparelhos/regras.py` e dos `CHECK` das outras tabelas.
OFFSET_MAXIMO_MINUTOS = 840

# ═══════════════════════════════════════════════════════════════════════════
# As formas dos textos livres
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Por que uma forma, e não só um tamanho.** O Postgres não guarda o
# caractere nulo (`\u0000`) num `VARCHAR` nem num `JSONB`: um texto com ele
# passaria pelo tamanho, estouraria no INSERT e voltaria `500`, que o app guarda e
# reenvia para sempre. A forma diz o que ENTRA, e por isso não há lista do que
# falta barrar.

#: O código da modalidade ou do tamanho, o mesmo do log da partida (`3x3`).
FORMA_DA_VARIANTE = r"^[A-Za-z0-9_]{1,30}$"
#: O identificador do passo no roteiro (`duas_ameacas`).
FORMA_DO_PASSO = r"^[a-z0-9_]{1,30}$"
#: A versão do app: de `!` a `~` são os caracteres ASCII que se veem, sem espaço.
#:
#: ⚠️ Mais larga que a de `api/aparelhos/regras.py`, de propósito: lá as versões
#: se comparam, e aqui ela só é guardada. Recusar uma versão estranha jogaria fora
#: a linha inteira.
FORMA_DA_VERSAO_DO_APP = r"^[!-~]{1,20}$"
#: O idioma: `pt`, `en_GB`.
FORMA_DO_IDIOMA = r"^[A-Za-z_-]{1,5}$"


def concluiu(*, passo_maximo: int, passos: int) -> bool:
    """O último passo apareceu?

    ⚠️ Quem responde é o servidor, e não o app: a conclusão sai dos dois números,
    e o `ck005_concluido` recusa uma linha que diga o contrário.
    """
    return passo_maximo == passos


def em_utc(instante: datetime) -> datetime:
    """O mesmo instante, escrito em UTC.

    ⚠️ **Existe pelos instantes do fim do calendário.** O driver do Postgres
    converte para UTC ao gravar, e `0001-01-01T00:00+14:00` cai num ano que o
    Python não tem: seria um `500` depois da validação. Convertido aqui, o estouro
    vira a recusa que tem de ser.

    Raises:
        ValueError: o instante não existe em UTC.
    """
    try:
        return instante.astimezone(timezone.utc)
    except OverflowError as erro:
        raise ValueError("instante fora do calendário") from erro
