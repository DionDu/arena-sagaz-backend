"""A prova do uso do tutorial contra o Postgres do `des`, SÓ LENDO (spec 015, T054).

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTE SCRIPT EXISTE
═══════════════════════════════════════════════════════════════════════════

O upsert do uso (`api/tutoriais/repositorio.py`) é testado de verdade num SQLite de
memória, mas com seis trechos trocados: o SQLite escreve de outro jeito `GREATEST`,
`LEAST` e tudo o que é `JSONB`. O que ficou por provar é justamente o que só o
Postgres faz, e a junção dos tempos passo a passo é quase toda disso.

A tabela ainda não existe (a `0044` é o dono quem aplica), e não faz falta: o que o
reenvio calcula são EXPRESSÕES sobre duas linhas, a gravada (`t`) e a que chegou
(`EXCLUDED`). Um `SELECT` com essas duas linhas escritas à mão, e com os mesmos
apelidos, roda as mesmas expressões.

⚠️ **As expressões são importadas do repositório, e não copiadas.** Uma cópia
continuaria verde no dia em que o original mudasse.

═══════════════════════════════════════════════════════════════════════════
⚠️ SOMENTE LEITURA, E SÓ O `des`
═══════════════════════════════════════════════════════════════════════════

A URL é sempre `DATABASE_URL_DES`, do catálogo fora do Git; `identificar_banco.py`
confere host e porta antes de qualquer consulta; e a transação é `READ ONLY`, imposta
pelo banco. Nenhuma tabela é lida.

Uso (do `arena-sagaz-backend`, ~3 s):

    .venv\\Scripts\\python scripts\\conferir_uso_do_tutorial.py

Saída 0 só quando todas as condições fecham.
"""
from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# `parents[1]` é a raiz do backend: é dela que `api` e `scripts` são importáveis.
RAIZ_BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_BACKEND))

# O console do Windows é cp1252; sem isto, o primeiro emoji derruba o script.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from api.tutoriais.repositorio import REENVIO  # noqa: E402
from scripts.conferir_portao_t050 import Relatorio, url_do_des  # noqa: E402
from scripts.identificar_banco import _nomear_ambiente  # noqa: E402

C_REENVIO = "(a) o reenvio: o maior passo, o maior tempo de cada passo e a conclusão recalculada"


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


async def conferir() -> int:
    """Roda as condições numa transação só-leitura e devolve o código de saída."""
    url = url_do_des()
    ambiente, explicacao = _nomear_ambiente(url)
    if ambiente != "DES":
        raise SystemExit(f"⛔ o banco não é o `des` ({ambiente}: {explicacao}).")
    print(f"banco: DES ({explicacao}), somente leitura")

    relatorio = Relatorio()
    motor = create_async_engine(url, poolclass=NullPool)
    try:
        async with motor.connect() as conexao:
            # A trava que o banco impõe, e não o script.
            await conexao.execute(text("SET TRANSACTION READ ONLY"))
            await _conferir_reenvio(conexao, relatorio)
    finally:
        await motor.dispose()
    return 0 if relatorio.imprimir() else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(conferir()))
