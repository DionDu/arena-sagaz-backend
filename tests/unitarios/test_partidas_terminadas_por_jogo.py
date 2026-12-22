"""O servidor devolve `partidas_terminadas_por_jogo` na progressão (spec 015, T008,
F-12; research R-02 e R-03).

O app convida para o tutorial quem terminou menos de 3 partidas daquele jogo. O
aparelho conta as dele, e este número cobre o que ele não sabe: o outro aparelho, a
reinstalação.

⚠️ O caso que engana é o do desafio. Quem para no objetivo deixa a partida
`em_andamento`, e o job de 7 dias a passa a `abandonada`: pelo status, um desafio
RESOLVIDO e uma tentativa largada são iguais. Quem os separa é a resolução.

Como em `test_vitorias_por_jogo.py`, o SQL do repositório roda de verdade, num SQLite
de memória com os schemas anexados: uma sessão falsa deixaria passar justamente quem
apagasse uma condição.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Optional

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from api.sincronizacao.repositorio import RepositorioSincronizacao

DONO = "63385354-1e03-44bc-b2a3-82fdb8e34547"
OUTRA_PESSOA = "00000000-0000-0000-0000-000000000001"

#: Os campos que a 1.7.0 recebe na saída de quem NÃO tem linha de progressão, com os
#: valores de sempre (as listas e o mapa vazios porque a pessoa destes casos não tem
#: vitória, conquista nem dia resolvido).
SAIDA_SEM_LINHA_DA_1_7_0 = {
    "nu_xp_total": 0,
    "nu_partidas": 0,
    "nu_vitorias": 0,
    "nu_derrotas": 0,
    "nu_empates": 0,
    "nu_sequencia_atual": 0,
    "dt_ultimo_dia_jogado": None,
    "nu_dias_jogados": 0,
    "vitorias_por_jogo": {},
    "dias_desafio_resolvido": [],
    "nu_nivel": 1,
    "co_patente": "aprendiz",
    "conquistas": [],
}


@pytest_asyncio.fixture
async def sessao():
    """SQLite de memória com os três schemas que a progressão lê.

    `StaticPool` mantém uma conexão só: cada conexão nova a um `:memory:` seria um
    banco vazio e diferente, e os `ATTACH` se perderiam.
    """
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with async_sessionmaker(engine, expire_on_commit=False)() as s:
        for comando in (
            "ATTACH DATABASE ':memory:' AS partida",
            "ATTACH DATABASE ':memory:' AS desafio_dia",
            "ATTACH DATABASE ':memory:' AS progressao",
            "CREATE TABLE partida.vw001_partida (id_partida TEXT, id_usuario TEXT, "
            "co_jogo TEXT, co_modo TEXT, co_status TEXT, co_resultado TEXT)",
            "CREATE TABLE desafio_dia.vw001_desafio_dia (id_desafio_dia TEXT, dt_dia TEXT)",
            "CREATE TABLE desafio_dia.vw002_tentativa (id_tentativa TEXT, id_partida TEXT)",
            "CREATE TABLE desafio_dia.vw003_resolucao (id_resolucao TEXT, "
            "id_tentativa TEXT, id_desafio_dia TEXT, id_usuario TEXT)",
            "CREATE TABLE progressao.vw001_progressao_usuario (id_usuario TEXT, "
            "nu_xp_total INTEGER, nu_sequencia_atual INTEGER, dt_ultimo_dia_jogado TEXT)",
            "CREATE TABLE progressao.tb002_conquista_usuario (id_usuario TEXT, co_conquista TEXT)",
        ):
            await s.execute(text(comando))
        yield s
    await engine.dispose()


async def _partida(
    sessao: Any,
    id_partida: str,
    *,
    jogo: str = "damas",
    modo: str = "vs_cpu",
    status: str = "concluida",
    resultado: str = "venceu_j2",
    dono: str = DONO,
    desafio: Optional[bool] = None,
) -> None:
    """Uma partida, por padrão uma derrota contra a CPU.

    [desafio] diz se ela foi uma tentativa do Desafio do Dia: `True` para a que
    resolveu, `False` para a que não, e `None` para uma partida comum.
    """
    await sessao.execute(
        text("INSERT INTO partida.vw001_partida VALUES (:p, :dono, :jogo, :modo, :status, :r)"),
        {"p": id_partida, "dono": dono, "jogo": jogo, "modo": modo, "status": status, "r": resultado},
    )
    if desafio is None:
        return
    await sessao.execute(
        text("INSERT INTO desafio_dia.vw002_tentativa VALUES (:t, :p)"),
        {"t": f"t-{id_partida}", "p": id_partida},
    )
    if desafio:
        await sessao.execute(
            text("INSERT INTO desafio_dia.vw003_resolucao VALUES (:r, :t, :d, :dono)"),
            {"r": f"r-{id_partida}", "t": f"t-{id_partida}", "d": f"d-{id_partida}", "dono": dono},
        )


async def _terminadas(sessao: Any, dono: str = DONO) -> dict[str, int]:
    return await RepositorioSincronizacao(sessao).partidas_terminadas_por_jogo(dono)


async def test_os_tres_modos_contam_e_qualquer_resultado(sessao):
    """Perder, empatar e jogar a dois também é conhecer o jogo."""
    await _partida(sessao, "a", modo="vs_cpu", resultado="venceu_j2")
    await _partida(sessao, "b", modo="pvp_local", resultado="empate")
    await _partida(sessao, "c", modo="desafio", resultado="venceu_j1", desafio=True)
    await _partida(sessao, "d", jogo="velha")

    assert await _terminadas(sessao) == {"damas": 3, "velha": 1}


@pytest.mark.parametrize("status", ["em_andamento", "abandonada"])
async def test_resolvido_e_parado_no_objetivo_conta(sessao, status):
    """`abandonada` é o que o job de 7 dias deixa: o número não pode cair sozinho
    uma semana depois."""
    await _partida(sessao, "a", modo="desafio", status=status, desafio=True)

    assert await _terminadas(sessao) == {"damas": 1}


@pytest.mark.parametrize("status", ["em_andamento", "abandonada"])
async def test_a_tentativa_que_nao_resolveu_nao_conta(sessao, status):
    """RF-TUT-114: a que ouviu "não deu" sobe com o mesmo status da resolvida."""
    await _partida(sessao, "a", modo="desafio", status=status, desafio=False)
    await _partida(sessao, "b", modo="vs_cpu", status=status)

    assert await _terminadas(sessao) == {}


async def test_errar_duas_vezes_e_resolver_na_terceira_conta_uma(sessao):
    """O dia comum do desafio. Existir UMA resolução não pode valer pelas três: é a
    partida da tentativa que resolveu que conta."""
    await _partida(sessao, "a", modo="desafio", status="abandonada", desafio=False)
    await _partida(sessao, "b", modo="desafio", status="abandonada", desafio=False)
    await _partida(sessao, "c", modo="desafio", status="abandonada", desafio=True)

    assert await _terminadas(sessao) == {"damas": 1}


async def test_perder_o_desafio_ate_o_fim_conta(sessao):
    """A partida acabou: não resolveu, mas jogou o jogo inteiro."""
    await _partida(sessao, "a", modo="desafio", status="concluida", desafio=False)

    assert await _terminadas(sessao) == {"damas": 1}


async def test_resolver_e_continuar_ate_o_fim_conta_uma_vez(sessao):
    """As duas condições valem para a mesma linha, e a linha é uma."""
    await _partida(sessao, "a", modo="desafio", status="concluida", desafio=True)

    assert await _terminadas(sessao) == {"damas": 1}


async def test_cada_um_recebe_as_suas(sessao):
    """⚠️ A resolvida da outra pessoa entra pela segunda condição: um `OR` sem os
    parênteses escaparia do filtro de dono, e é ela que o acusa."""
    await _partida(sessao, "a")
    await _partida(sessao, "b", dono=OUTRA_PESSOA)
    await _partida(
        sessao, "c", dono=OUTRA_PESSOA, modo="desafio", status="abandonada", desafio=True
    )

    assert await _terminadas(sessao) == {"damas": 1}
    assert await _terminadas(sessao, OUTRA_PESSOA) == {"damas": 2}


async def test_sem_linha_de_progressao_os_campos_de_hoje_e_o_novo(sessao):
    """Quem só jogou a dois não tem linha de progressão, e já conhece o jogo."""
    await _partida(sessao, "a", modo="pvp_local")

    saida = await RepositorioSincronizacao(sessao).obter_progressao(DONO)

    assert saida.pop("partidas_terminadas_por_jogo") == {"damas": 1}
    assert saida == SAIDA_SEM_LINHA_DA_1_7_0


async def test_com_linha_de_progressao_os_campos_de_hoje_e_o_novo(sessao, monkeypatch):
    """A outra saída: a linha da VIEW, com os campos derivados por cima."""
    await sessao.execute(
        text("INSERT INTO progressao.vw001_progressao_usuario VALUES (:id, 900, 2, '2026-12-01')"),
        {"id": DONO},
    )
    await _partida(sessao, "a", resultado="venceu_j1")
    await _partida(sessao, "b", modo="pvp_local")

    # A chama usa SQL que só o Postgres entende (fuso e janela), e tem os testes dela.
    async def chama(self, id_usuario):
        return (4, date(2026, 12, 21), 9)

    monkeypatch.setattr(RepositorioSincronizacao, "recalcular_chama", chama)
    saida = await RepositorioSincronizacao(sessao).obter_progressao(DONO)

    assert saida.pop("partidas_terminadas_por_jogo") == {"damas": 2}
    assert saida == {
        "id_usuario": DONO,
        "nu_xp_total": 900,
        "nu_sequencia_atual": 4,
        "dt_ultimo_dia_jogado": date(2026, 12, 21),
        "nu_dias_jogados": 9,
        "vitorias_por_jogo": {"damas": 1},
        "dias_desafio_resolvido": [],
        "conquistas": [],
    }


async def test_quem_nao_terminou_nada_recebe_o_mapa_vazio(sessao):
    """Vazio, e não ausente: o app lê a ausência como "servidor antigo, não sei"."""
    saida = await RepositorioSincronizacao(sessao).obter_progressao(DONO)

    assert saida["partidas_terminadas_por_jogo"] == {}
