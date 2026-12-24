"""A prova do uso do tutorial contra o Postgres do `des` (spec 015, T054, T062 e T097).

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTE SCRIPT EXISTE
═══════════════════════════════════════════════════════════════════════════

O upsert do uso (`api/tutoriais/repositorio.py`) é testado de verdade num SQLite de
memória, mas com seis trechos trocados: o SQLite escreve de outro jeito `GREATEST`,
`LEAST` e tudo o que é `JSONB`. O que ficou por provar é justamente o que só o
Postgres faz, e a junção dos tempos passo a passo é quase toda disso.

Este modo não precisa da tabela, e por isso rodou antes de a `0044` existir em banco
nenhum: o que o reenvio calcula são EXPRESSÕES sobre duas linhas, a gravada (`t`) e a que chegou
(`EXCLUDED`). Um `SELECT` com essas duas linhas escritas à mão, e com os mesmos
apelidos, roda as mesmas expressões.

⚠️ **As expressões são importadas do repositório, e não copiadas.** Uma cópia
continuaria verde no dia em que o original mudasse.

Pelo mesmo caminho se prova a consulta do painel
(`ferramentas/consultas_sql/uso_do_tutorial_por_jogo.sql`, na raiz): o arquivo de
verdade, dividido em blocos pelo divisor do painel, com a view trocada por linhas
escritas à mão. Primeiro as cinco do `data-model.md` §1.3, que o dono validou; depois
um grupo de pessoas do mesmo jogo, porque com uma linha por jogo a mediana e a ordem
dos passos não teriam como errar.

═══════════════════════════════════════════════════════════════════════════
O UPSERT INTEIRO, NUMA TRANSAÇÃO DESFEITA (`--transacao-desfeita`, T097)
═══════════════════════════════════════════════════════════════════════════

Com a `0044` no banco, este modo roda o que o anterior não alcança: o `INSERT ... ON
CONFLICT` com a tabela, os `CHECK` e a FK de verdade, pelo mesmo `ServicoUsoTutorial`
que a rota chama, e a exclusão de conta pelas funções de `api/conta`. As contas e os
aparelhos da prova são inventados e nascem dentro da transação.

⚠️ **Ele escreve, e desfaz tudo no fim.** O script abre a transação e a sessão entra
nela como *savepoint* (`join_transaction_mode="create_savepoint"`): o `commit()` do
serviço só fecha o savepoint, e o `ROLLBACK` de fora apaga o resto. A última condição
confere isso por uma CONEXÃO NOVA.

═══════════════════════════════════════════════════════════════════════════
⚠️ SÓ O `des`; E, SEM O PARÂMETRO, SOMENTE LEITURA
═══════════════════════════════════════════════════════════════════════════

A URL é sempre `DATABASE_URL_DES`, do catálogo fora do Git; `identificar_banco.py`
confere host e porta antes de qualquer consulta. No modo de sempre a transação é `READ
ONLY`, imposta pelo banco, e nenhuma tabela é lida.

Uso (do `arena-sagaz-backend`, ~3 s):

    .venv\\Scripts\\python scripts\\conferir_uso_do_tutorial.py
    .venv\\Scripts\\python scripts\\conferir_uso_do_tutorial.py --transacao-desfeita

Saída 0 só quando todas as condições fecham.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import sys
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from uuid import uuid4

# `parents[1]` é a raiz do backend: é dela que `api` e `scripts` são importáveis.
RAIZ_BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_BACKEND))

# O console do Windows é cp1252; sem isto, o primeiro emoji derruba o script.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from api.aparelhos.repositorio import RepositorioAparelho  # noqa: E402
from api.conta.repositorio import RepositorioUsuario  # noqa: E402
from api.tutoriais.modelos import UsoDoTutorial  # noqa: E402
from api.tutoriais.repositorio import REENVIO, RepositorioUsoTutorial  # noqa: E402
from api.tutoriais.servico import ServicoUsoTutorial  # noqa: E402
from scripts.conferir_portao_t050 import Relatorio, url_do_des  # noqa: E402
from scripts.identificar_banco import _nomear_ambiente  # noqa: E402
from tests.unitarios.modelo_do_uso_tutorial import (  # noqa: E402
    linhas_da_tabela_de_colunas,
    linhas_de_exemplo,
    secao_1,
)

RAIZ_ECOSSISTEMA = RAIZ_BACKEND.parent
CONSULTA = RAIZ_ECOSSISTEMA / "ferramentas" / "consultas_sql" / "uso_do_tutorial_por_jogo.sql"

C_REENVIO = "(a) o reenvio: o maior passo, o maior tempo de cada passo e a conclusão recalculada"
C_EXEMPLOS = "(b) a consulta do painel sobre as cinco linhas de exemplo do data-model.md"
C_GRUPO = "(c) a consulta do painel sobre sete pessoas no mesmo tutorial"


# ═══════════════════════════════════════════════════════════════════════════
# (a) As expressões do reenvio
# ═══════════════════════════════════════════════════════════════════════════


def _linha(prefixo: str) -> str:
    """O `SELECT` de uma linha escrita à mão, com o tipo da coluna em cada valor.

    ⚠️ O tipo é o da `0044`: sem o `CAST`, o Postgres trataria tudo como texto, e a
    expressão estaria sendo provada sobre outra coisa.
    """
    tipos = {
        "co_origem": "VARCHAR(15)",
        "co_resposta_convite": "VARCHAR(10)",
        "qt_passos": "SMALLINT",
        "nu_passo_maximo": "SMALLINT",
        "js_tempo_passos": "JSONB",
        "dh_fim": "TIMESTAMPTZ",
    }
    return "SELECT " + ", ".join(
        f"CAST(:{prefixo}_{coluna} AS {tipo}) AS {coluna}" for coluna, tipo in tipos.items()
    )


#: As expressões do `DO UPDATE`, sobre as duas linhas com os apelidos de lá.
SQL_REENVIO = (
    "SELECT "
    + ", ".join(f"{expressao} AS {coluna}" for coluna, expressao in REENVIO.items())
    + f"\n  FROM ({_linha('gravada')}) AS t,\n       ({_linha('chegou')}) AS excluded"
)


def _instante(segundo: int) -> datetime:
    return datetime(2027, 1, 13, 23, 15, segundo, tzinfo=timezone.utc)


def _uso(
    passo: int,
    tempos: dict[str, int],
    segundo: int,
    *,
    passos: int = 9,
    origem: str = "convite",
    resposta: str | None = "aceito",
) -> dict[str, Any]:
    """As colunas de uma linha que as expressões do reenvio leem."""
    return {
        "co_origem": origem,
        "co_resposta_convite": resposta,
        "qt_passos": passos,
        "nu_passo_maximo": passo,
        "js_tempo_passos": tempos,
        "dh_fim": _instante(segundo),
    }


def _fica(
    passo: int, tempos: dict[str, int], segundo: int, *, concluiu: bool, resposta: str | None = "aceito"
) -> dict[str, Any]:
    """O que tem de sobrar na linha depois do reenvio."""
    return {
        "co_resposta_convite": resposta,
        "nu_passo_maximo": passo,
        "ic_concluido": concluiu,
        "js_tempo_passos": tempos,
        "dh_fim": _instante(segundo),
    }


#: `(o caso, a gravada, a que chegou, o que tem de ficar)`.
CASOS_DO_REENVIO = [
    (
        "a mais nova depois da antiga avança e conclui",
        _uso(5, {"chegada": 2800, "objetivo": 5100}, 31),
        _uso(9, {"chegada": 2800, "objetivo": 5100, "vez": 4300}, 49),
        _fica(9, {"chegada": 2800, "objetivo": 5100, "vez": 4300}, 49, concluiu=True),
    ),
    (
        "a antiga depois da nova não faz recuar, e cada tempo se compara sozinho",
        _uso(9, {"chegada": 3000, "objetivo": 4000, "vez": 4300}, 49),
        _uso(2, {"chegada": 2800, "objetivo": 5100}, 20),
        _fica(9, {"chegada": 3000, "objetivo": 5100, "vez": 4300}, 49, concluiu=True),
    ),
    (
        # ⚠️ Como texto, "900" é maior que "12000": é o caso que cai se o `CAST` sumir.
        "os tempos se comparam como número, e não como texto",
        _uso(1, {"chegada": 900}, 10),
        _uso(1, {"chegada": 12000}, 10),
        _fica(1, {"chegada": 12000}, 10, concluiu=False),
    ),
    (
        "dois convites sem resposta: os tempos ficam {}, e não NULL",
        _uso(0, {}, 10, resposta=None),
        _uso(0, {}, 12, resposta=None),
        _fica(0, {}, 12, concluiu=False, resposta=None),
    ),
    (
        "a resposta preenche a vazia",
        _uso(0, {}, 10, resposta=None),
        _uso(0, {}, 12, resposta="recusado"),
        _fica(0, {}, 12, concluiu=False, resposta="recusado"),
    ),
    (
        "outro total de passos não passa do gravado",
        _uso(5, {}, 10),
        _uso(12, {}, 12, passos=12),
        _fica(9, {}, 12, concluiu=True),
    ),
    (
        "a linha aberta pelo botão não ganha resposta",
        _uso(3, {}, 10, origem="botao_partida", resposta=None),
        _uso(3, {}, 10),
        _fica(3, {}, 10, concluiu=False, resposta=None),
    ),
]


async def _conferir_reenvio(conexao: AsyncConnection, relatorio: Relatorio) -> None:
    for nome, gravada, chegou, esperado in CASOS_DO_REENVIO:
        parametros = {
            f"{prefixo}_{coluna}": json.dumps(valor) if coluna == "js_tempo_passos" else valor
            for prefixo, linha in (("gravada", gravada), ("chegou", chegou))
            for coluna, valor in linha.items()
        }
        achado = dict((await conexao.execute(text(SQL_REENVIO), parametros)).mappings().one())
        # Conforme o driver, o JSONB volta como dicionário ou como texto.
        if isinstance(achado["js_tempo_passos"], str):
            achado["js_tempo_passos"] = json.loads(achado["js_tempo_passos"])
        passou = achado == esperado
        relatorio.anotar(
            C_REENVIO, passou, nome if passou else f"{nome}\n     veio     {achado}\n     esperado {esperado}"
        )


# ═══════════════════════════════════════════════════════════════════════════
# (b) e (c) A consulta do painel
# ═══════════════════════════════════════════════════════════════════════════

VIEW = "log.vw005_uso_tutorial"

#: O que uma linha de resultado é aqui: os valores, na ordem das colunas.
Tabela = list[tuple[Any, ...]]


def _blocos_da_consulta() -> list[str]:
    """O `.sql` de verdade, dividido pelo divisor do próprio painel.

    O painel não é um pacote instalável, e o `sql_em_blocos.py` só depende da
    biblioteca padrão: é carregado pelo caminho, sem pôr a pasta dele no `sys.path`.
    """
    caminho = RAIZ_ECOSSISTEMA / "painel" / "servidor" / "sql_em_blocos.py"
    receita = importlib.util.spec_from_file_location("sql_em_blocos", caminho)
    modulo = importlib.util.module_from_spec(receita)
    # O `@dataclass` procura o módulo em `sys.modules` ao montar a classe.
    sys.modules[receita.name] = modulo
    receita.loader.exec_module(modulo)
    return [bloco.codigo for bloco in modulo.dividir(CONSULTA.read_text(encoding="utf-8"))]


def _no_lugar_da_view(linhas: list[dict[str, Any]]) -> str:
    """As [linhas] como uma subconsulta com as colunas e os tipos da view.

    Os tipos saem do §1.1 do documento, que o cadeado da migração já compara com a
    `0044`. O JSON vai dentro do texto do SQL, com a aspa simples dobrada, porque a
    consulta não tem parâmetros.
    """
    tipos = ", ".join(
        f"{coluna} {tipo}" for coluna, tipo, _ in linhas_da_tabela_de_colunas(secao_1())
    )
    dado = json.dumps(linhas, ensure_ascii=False).replace("'", "''")
    return f"(SELECT * FROM jsonb_to_recordset('{dado}'::jsonb) AS linha({tipos}))"


async def _rodar_a_consulta(
    conexao: AsyncConnection, linhas: list[dict[str, Any]]
) -> list[Tabela]:
    """O resultado de cada bloco do `.sql`, com [linhas] no lugar da view."""
    tabelas: list[Tabela] = []
    for codigo in _blocos_da_consulta():
        if VIEW not in codigo:
            raise SystemExit(f"⛔ um bloco de {CONSULTA.name} não lê a {VIEW}.")
        # O `AS vista` é para o bloco que lê a view sem apelido.
        fonte = _no_lugar_da_view(linhas)
        sem_apelido = codigo.replace(f"{VIEW} as U", f"{fonte} as U")
        sql = sem_apelido.replace(VIEW, f"{fonte} as vista")
        # `exec_driver_sql` manda o texto como está: o `text()` leria os `::` do JSON.
        resultado = await conexao.exec_driver_sql(sql)
        tabelas.append([tuple(linha) for linha in resultado])
    return tabelas


def _d(texto: str) -> Decimal:
    return Decimal(texto)


#: Os três blocos sobre as cinco linhas do §1.3, contados à mão no documento.
ESPERADO_DOS_EXEMPLOS: list[tuple[str, Tabela]] = [
    (
        "o convite",
        # jogo, versão, convidados, aceitaram, recusaram, sem resposta, % aceitou,
        # pelo botão, concluíram, % concluiu
        [
            ("damas", 1, 0, 0, 0, 0, None, 1, 0, _d("0.0")),
            ("pontinhos", 1, 0, 0, 0, 0, None, 1, 1, _d("100.0")),
            ("quatro", 1, 1, 1, 0, 0, _d("100.0"), 0, 1, _d("100.0")),
            # Recusou: ninguém aprendeu, e não há sobre quem calcular a conclusão.
            ("velha", 1, 1, 0, 1, 0, _d("0.0"), 0, 0, None),
            ("xadrez", 1, 1, 1, 0, 0, _d("100.0"), 0, 0, _d("0.0")),
        ],
    ),
    (
        "em que passo param",
        # Uma pessoa por jogo: tirando a chegada, a ordem ainda não dá para saber.
        [
            (
                "damas", 1, "anglo", 9, 14, "parou aqui",
                "um destes: alcance_da_dama, comer, comer_varias, coroacao, "
                "objetivo, obrigatorio, pedra_anda, recuo_da_pedra",
                1, _d("100.0"),
            ),
            (
                "pontinhos", 1, "(todas)", 9, 9, "foi até o fim",
                "um destes: entregar_poucas, fechar, fim, joga_de_novo, "
                "objetivo, poderes, riscar, terceiro_lado",
                1, _d("100.0"),
            ),
            (
                "quatro", 1, "(todas)", 9, 9, "foi até o fim",
                "um destes: bloquear, centro, duas_ameacas, empate, objetivo, "
                "poderes, queda, vez",
                1, _d("100.0"),
            ),
            (
                "xadrez", 1, "(todas)", 4, 20, "parou aqui",
                "um destes: bispo, objetivo, torre",
                1, _d("100.0"),
            ),
        ],
    ),
    (
        "o tempo mediano por passo",
        # Com uma pessoa por jogo, a mediana é o tempo dela.
        [
            (jogo, 1, roteiro, "1" if passo == "chegada" else f"2 a {len(passos)}", passo, 1, _d(segundos))
            for jogo, roteiro, passos in [
                (
                    "damas",
                    "anglo",
                    {
                        "chegada": "1.2", "alcance_da_dama": "8.8", "comer": "2.1",
                        "comer_varias": "1.9", "coroacao": "2.3", "objetivo": "1.5",
                        "obrigatorio": "2.6", "pedra_anda": "1.4", "recuo_da_pedra": "6.1",
                    },
                ),
                (
                    "pontinhos",
                    "(todas)",
                    {
                        "chegada": "2.0", "entregar_poucas": "9.1", "fechar": "3.5",
                        "fim": "2.7", "joga_de_novo": "4.2", "objetivo": "3.9",
                        "poderes": "4.4", "riscar": "3.0", "terceiro_lado": "6.3",
                    },
                ),
                (
                    "quatro",
                    "(todas)",
                    {
                        "chegada": "2.8", "bloquear": "6.0", "centro": "4.1",
                        "duas_ameacas": "7.2", "empate": "3.3", "objetivo": "5.1",
                        "poderes": "5.6", "queda": "4.7", "vez": "4.3",
                    },
                ),
                (
                    "xadrez",
                    "(todas)",
                    {"chegada": "3.1", "bispo": "2.9", "objetivo": "6.4", "torre": "5.2"},
                ),
            ]
            for passo, segundos in passos.items()
        ],
    ),
]


def _grupo() -> list[dict[str, Any]]:
    """Sete pessoas convidadas ao Quatro em Linha, a partir do exemplo C, e uma no
    tutorial de versão 2, que não pode se misturar com elas.

    O tempo de cada passo é `segundos` vezes a posição dele, para a mediana de cada um
    ser diferente.
    """
    modelo = linhas_de_exemplo()["C"]
    ordem = ["chegada", "objetivo", "vez", "queda", "bloquear", "empate", "centro",
             "duas_ameacas", "poderes"]

    def pessoa(resposta: str | None, ate: int, segundos: int, versao: int = 1) -> dict[str, Any]:
        return modelo | {
            "nu_versao_tutorial": versao,
            "co_resposta_convite": resposta,
            "nu_passo_maximo": ate,
            "ic_concluido": ate == 9,
            "js_tempo_passos": {p: segundos * 1000 * (i + 1) for i, p in enumerate(ordem[:ate])},
        }

    return [
        pessoa(None, 0, 0),
        pessoa("recusado", 0, 0),
        pessoa("aceito", 1, 1),
        pessoa("aceito", 2, 3),
        pessoa("aceito", 4, 2),
        pessoa("aceito", 4, 10),
        pessoa("aceito", 9, 4),
        pessoa("aceito", 1, 99, versao=2),
    ]


ESPERADO_DO_GRUPO: list[tuple[str, Tabela]] = [
    (
        "o convite, com quem não respondeu, e as versões separadas",
        [
            ("quatro", 1, 7, 5, 1, 1, _d("71.4"), 0, 1, _d("20.0")),
            ("quatro", 2, 1, 1, 0, 0, _d("100.0"), 0, 0, _d("0.0")),
        ],
    ),
    (
        "em que passo param, já com o nome de quem parou sozinho na sua vez",
        [
            ("quatro", 1, "(todas)", 1, 9, "parou aqui", "chegada", 1, _d("20.0")),
            ("quatro", 1, "(todas)", 2, 9, "parou aqui", "objetivo", 1, _d("20.0")),
            ("quatro", 1, "(todas)", 4, 9, "parou aqui", "um destes: queda, vez", 2, _d("40.0")),
            (
                "quatro", 1, "(todas)", 9, 9, "foi até o fim",
                "um destes: bloquear, centro, duas_ameacas, empate, poderes", 1, _d("20.0"),
            ),
            ("quatro", 2, "(todas)", 1, 9, "parou aqui", "chegada", 1, _d("100.0")),
        ],
    ),
    (
        "o tempo mediano, e quantos viram cada passo",
        [
            # chegada: 1, 2, 3, 4 e 10 s. objetivo: 4, 6, 8 e 20 s, entre dois valores.
            ("quatro", 1, "(todas)", "1", "chegada", 5, _d("3.0")),
            ("quatro", 1, "(todas)", "2", "objetivo", 4, _d("7.0")),
            ("quatro", 1, "(todas)", "3 a 4", "queda", 3, _d("16.0")),
            ("quatro", 1, "(todas)", "3 a 4", "vez", 3, _d("12.0")),
            ("quatro", 1, "(todas)", "5 a 9", "bloquear", 1, _d("20.0")),
            ("quatro", 1, "(todas)", "5 a 9", "centro", 1, _d("28.0")),
            ("quatro", 1, "(todas)", "5 a 9", "duas_ameacas", 1, _d("32.0")),
            ("quatro", 1, "(todas)", "5 a 9", "empate", 1, _d("24.0")),
            ("quatro", 1, "(todas)", "5 a 9", "poderes", 1, _d("36.0")),
            ("quatro", 2, "(todas)", "1", "chegada", 1, _d("99.0")),
        ],
    ),
]


async def _conferir_a_consulta(conexao: AsyncConnection, relatorio: Relatorio) -> None:
    for condicao, linhas, esperado in (
        (C_EXEMPLOS, list(linhas_de_exemplo().values()), ESPERADO_DOS_EXEMPLOS),
        (C_GRUPO, _grupo(), ESPERADO_DO_GRUPO),
    ):
        achado = await _rodar_a_consulta(conexao, linhas)
        # `strict`: um bloco a mais ou a menos no `.sql` é falha, e não um caso a menos.
        for (nome, tabela), veio in zip(esperado, achado, strict=True):
            passou = veio == tabela
            corpo = "".join(f"\n     {' · '.join(str(v) for v in linha)}" for linha in veio)
            relatorio.anotar(condicao, passou, nome + corpo)
            if not passou:
                falta = [linha for linha in tabela if linha not in veio]
                relatorio.anotar(condicao, False, f"{nome}: faltou {falta}")


# ═══════════════════════════════════════════════════════════════════════════
# O upsert inteiro, na transação desfeita
# ═══════════════════════════════════════════════════════════════════════════

C_ESQUEMA = "(d) a tabela e a view têm as colunas do data-model.md, na ordem"
C_UPSERT = "(e) o upsert de verdade: reenvio, fora de ordem e outro aparelho"
C_EXCLUSAO = "(f) a pessoa: só o INSERT a escreve, e a exclusão de conta a esvazia"
C_DESFEITA = "(g) nada da prova ficou no banco (por uma conexão nova)"


def _pedido(
    id_uso: str, passo: int, segundo: int, *, resposta: str | None = "aceito", **tempos: int
) -> UsoDoTutorial:
    """Uma linha do Quatro em Linha como o app a manda, validada pelo modelo da rota."""
    return UsoDoTutorial(
        id=id_uso, jogo="quatro", variante="tradicional", versao_tutorial=1,
        personagem="pita", origem="convite", modo="vs_cpu", resposta=resposta,
        passos=9, passo_maximo=passo, tempos=tempos,
        inicio=_instante(0), fim=_instante(segundo), offset=-180,
        versao_app="1.8.0+23", idioma="pt",
    )


async def _conferir_esquema(conexao: AsyncConnection, relatorio: Relatorio) -> None:
    esperadas = [coluna for coluna, _, _ in linhas_da_tabela_de_colunas(secao_1())]
    for objeto in ("tb005_uso_tutorial", "vw005_uso_tutorial"):
        achadas = list(
            (
                await conexao.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = 'log' AND table_name = :objeto "
                        "ORDER BY ordinal_position"
                    ),
                    {"objeto": objeto},
                )
            ).scalars()
        )
        relatorio.anotar(
            C_ESQUEMA, achadas == esperadas, f"log.{objeto}: {len(achadas)} de {len(esperadas)}"
        )


async def _conferir_upsert(sessao: AsyncSession, relatorio: Relatorio) -> dict[str, list[str]]:
    """Roda os casos pelo serviço da rota e devolve os ids que a prova criou."""
    aparelhos = RepositorioAparelho(sessao)
    contas = RepositorioUsuario(sessao)
    usos = RepositorioUsoTutorial(sessao)
    servico = ServicoUsoTutorial(repo=usos, aparelhos=aparelhos, sessao=sessao)
    aparelho, outro_aparelho = str(uuid4()), str(uuid4())
    do_convidado, da_pessoa, da_vizinha, repetida = (str(uuid4()) for _ in range(4))

    async def mandar(*linhas: UsoDoTutorial, de: str = aparelho, uid: str | None = None) -> int:
        return await servico.registrar(usos=linhas, id_aparelho=de, plataforma="ios", uid=uid)

    async def ler(id_uso: str) -> dict[str, Any]:
        """A linha pela view, que é por onde o painel a lê."""
        linha = await sessao.execute(
            text(f"SELECT * FROM {VIEW} WHERE id_uso_tutorial = :id"), {"id": id_uso}
        )
        valores = dict(linha.mappings().one())
        if isinstance(valores["js_tempo_passos"], str):
            valores["js_tempo_passos"] = json.loads(valores["js_tempo_passos"])
        return valores

    def anotar(condicao: str, nome: str, achado: Any, esperado: Any) -> None:
        passou = achado == esperado
        relatorio.anotar(
            condicao, passou, nome if passou else f"{nome}\n     veio     {achado}\n     esperado {esperado}"
        )

    def resumo(linha: dict[str, Any]) -> tuple[Any, ...]:
        return (
            linha["co_resposta_convite"], linha["nu_passo_maximo"],
            linha["ic_concluido"], linha["js_tempo_passos"], linha["dh_fim"],
        )

    # ── O mesmo tutorial subindo várias vezes, como o app faz ────────────────
    aceitos = await mandar(_pedido(do_convidado, 0, 1, resposta=None))
    anotar(C_UPSERT, "o convite sem resposta cria a linha", (aceitos, resumo(await ler(do_convidado))),
           (1, (None, 0, False, {}, _instante(1))))

    await mandar(_pedido(do_convidado, 5, 31, chegada=2800, objetivo=5100))
    anotar(C_UPSERT, "o reenvio preenche a resposta e avança", resumo(await ler(do_convidado)),
           ("aceito", 5, False, {"chegada": 2800, "objetivo": 5100}, _instante(31)))

    final = _pedido(do_convidado, 9, 49, chegada=2800, objetivo=5100, vez=4300)
    await mandar(final)
    completa = await ler(do_convidado)
    anotar(C_UPSERT, "o último envio conclui", resumo(completa),
           ("aceito", 9, True, {"chegada": 2800, "objetivo": 5100, "vez": 4300}, _instante(49)))

    aceitos = await mandar(final)
    anotar(C_UPSERT, "o mesmo pedido outra vez é aceito e não muda nada",
           (aceitos, await ler(do_convidado)), (1, completa))

    await mandar(_pedido(do_convidado, 2, 20, chegada=900))
    anotar(C_UPSERT, "o pedido antigo que chega depois não faz recuar", await ler(do_convidado), completa)

    aceitos = await mandar(_pedido(do_convidado, 9, 59, chegada=99999), de=outro_aparelho)
    anotar(C_UPSERT, "outro aparelho com o mesmo id: nenhuma aceita, e a linha igual",
           (aceitos, await ler(do_convidado)), (0, completa))

    aceitos = await mandar(_pedido(repetida, 1, 5, chegada=1000), _pedido(repetida, 3, 9, vez=2000))
    anotar(C_UPSERT, "o mesmo id duas vezes no lote: uma linha só, com os dois juntos",
           (aceitos, resumo(await ler(repetida))),
           (2, ("aceito", 3, False, {"chegada": 1000, "vez": 2000}, _instante(9))))

    # ── De quem é a linha ────────────────────────────────────────────────────
    async def conta() -> tuple[str, str]:
        """Uma conta inventada: `(uid, id_usuario)`. O código tem 8 letras."""
        marca = uuid4().hex
        linha = await contas.criar(
            co_usuario=marca[:8].upper(), co_identidade_externa=f"t097-{marca}",
            co_provedor_principal="google",
        )
        return f"t097-{marca}", str(linha["id_usuario"])

    uid, id_pessoa = await conta()
    uid_vizinha, id_vizinha = await conta()

    await mandar(final, uid=uid)
    anotar(C_EXCLUSAO, "a linha do convidado, reenviada depois do login, continua sem pessoa",
           (await ler(do_convidado))["id_usuario"], None)

    await mandar(_pedido(da_pessoa, 4, 20, chegada=1500), uid=uid)
    await mandar(_pedido(da_vizinha, 4, 20, chegada=1500), uid=uid_vizinha)
    antes = await ler(da_pessoa)
    anotar(C_EXCLUSAO, "a linha de quem está logado nasce com a pessoa", str(antes["id_usuario"]), id_pessoa)

    # As duas funções que o serviço de conta chama ao excluir.
    await contas.remover_dados_vinculados(id_pessoa)
    await contas.anonimizar_usuario(id_pessoa)
    anotar(C_EXCLUSAO, "a exclusão esvazia a pessoa, e o resto da linha fica",
           await ler(da_pessoa), antes | {"id_usuario": None})
    anotar(C_EXCLUSAO, "a linha de outra pessoa não é tocada",
           str((await ler(da_vizinha))["id_usuario"]), id_vizinha)

    # O pior caso: o pedido atrasado que já tinha descoberto a pessoa antes da exclusão.
    await usos.gravar(id_aparelho=aparelho, id_usuario=id_pessoa,
                      colunas=_pedido(da_pessoa, 6, 30).colunas())
    atrasada = await ler(da_pessoa)
    anotar(C_EXCLUSAO, "um reenvio atrasado avança a linha e não traz a pessoa de volta",
           (atrasada["nu_passo_maximo"], atrasada["id_usuario"]), (6, None))

    return {
        "log.tb005_uso_tutorial:id_uso_tutorial": [do_convidado, da_pessoa, da_vizinha, repetida],
        "log.tb003_aparelho:id_aparelho": [aparelho, outro_aparelho],
        "conta.tb001_usuario:id_usuario": [id_pessoa, id_vizinha],
    }


async def conferir_com_transacao_desfeita() -> int:
    """Roda o upsert inteiro, desfaz tudo e confere que nada ficou."""
    url = _url_conferida()
    print("banco: DES, com escrita numa transação que será desfeita")
    relatorio = Relatorio()
    motor = create_async_engine(url, poolclass=NullPool)
    try:
        async with motor.connect() as conexao:
            transacao = await conexao.begin()
            try:
                await _conferir_esquema(conexao, relatorio)
                async with AsyncSession(
                    bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False
                ) as sessao:
                    criados = await _conferir_upsert(sessao, relatorio)
            finally:
                # Também quando um caso estoura: nada desta prova pode ficar.
                await transacao.rollback()

        async with motor.connect() as nova:
            await nova.execute(text("SET TRANSACTION READ ONLY"))
            for onde, ids in criados.items():
                tabela, coluna = onde.split(":")
                sobrou = await nova.scalar(
                    text(f"SELECT count(*) FROM {tabela} WHERE CAST({coluna} AS TEXT) = ANY(:ids)"),
                    {"ids": ids},
                )
                relatorio.anotar(C_DESFEITA, sobrou == 0, f"{tabela}: {sobrou} de {len(ids)}")
            total = await nova.scalar(text("SELECT count(*) FROM log.tb005_uso_tutorial"))
            print(f"linhas em log.tb005_uso_tutorial agora: {total}")
    finally:
        await motor.dispose()
    return 0 if relatorio.imprimir() else 1


# ═══════════════════════════════════════════════════════════════════════════


def _url_conferida() -> str:
    """A URL do `des`, ou para o script se ela apontar para outro banco."""
    url = url_do_des()
    ambiente, explicacao = _nomear_ambiente(url)
    if ambiente != "DES":
        raise SystemExit(f"⛔ o banco não é o `des` ({ambiente}: {explicacao}).")
    return url


async def conferir() -> int:
    """Roda as condições numa transação só-leitura e devolve o código de saída."""
    url = _url_conferida()
    print("banco: DES, somente leitura")

    relatorio = Relatorio()
    motor = create_async_engine(url, poolclass=NullPool)
    try:
        async with motor.connect() as conexao:
            # A trava que o banco impõe, e não o script.
            await conexao.execute(text("SET TRANSACTION READ ONLY"))
            await _conferir_reenvio(conexao, relatorio)
            await _conferir_a_consulta(conexao, relatorio)
    finally:
        await motor.dispose()
    return 0 if relatorio.imprimir() else 1


if __name__ == "__main__":
    leitor = argparse.ArgumentParser(description="Prova do uso do tutorial no `des`.")
    leitor.add_argument(
        "--transacao-desfeita",
        action="store_true",
        help="roda o upsert inteiro na tabela, e desfaz no fim (precisa da 0044)",
    )
    prova = conferir_com_transacao_desfeita if leitor.parse_args().transacao_desfeita else conferir
    raise SystemExit(asyncio.run(prova()))
