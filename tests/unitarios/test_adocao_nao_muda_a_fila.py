"""🔒 O jogo novo só TOMA dias; a fila do Pontinhos e das damas não muda (T120, F-7).

═══════════════════════════════════════════════════════════════════════════
⚠️ POR QUE ESTE ARQUIVO EXISTE
═══════════════════════════════════════════════════════════════════════════

A T120 mexe em código de PRODUÇÃO: `gerador.escolher_jogo` decide o jogo de
todo dia do Desafio do Dia, e o backend publica a cada push. A promessa da
R-23 (item 4) é que a adoção decide **só os dias do jogo novo**: nos outros, a
resposta é exatamente a de antes, e o rodízio de tipos (`dias // 2`) não muda de
fase. Se mudasse, a variedade de tipos de que o dono reclamou em 10/09/2026
voltaria por outro caminho, e nada daria erro.

Por isso as duas funções de ANTES estão **copiadas aqui**, com a tupla e o
divisor escritos por extenso, e não importadas: um teste que compara o gerador
com ele mesmo passa com qualquer mudança.

O que se trava:

  1. com o jogo novo fora do ar (nenhum aparelho na versão) ou sem adoção
     nenhuma, **365 dias seguidos** dão o mesmo jogo e o mesmo tipo de antes -
     inclusive com vizinhos;
  2. com o jogo novo no ar, todo dia que **não** é dele sai igual ao de antes,
     e o tipo de cada jogo antigo nos dias dele também;
  3. a vizinhança vale para o jogo novo, e um jogo do rodízio não entra pela
     adoção;
  4. a idempotência: a mesma data e a mesma faixa dão o mesmo jogo;
  5. a ligação no job: a amostra é lida UMA vez por execução, vai ao log, e a
     MESMA faixa chega às duas escolhas do jogo (a de `cobrir_um_dia` e a de
     `gerar_candidatos`).
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta
from typing import Any

import pytest

from job import __main__ as principal_mod
from job import gerador as gerador_mod
from job.adocao import NAO_APARECE, Frequencia
from job import editorial as editorial_mod
from job.editorial import EDITORIAL
from job.gerador import EPOCA_DO_RODIZIO, escolher_jogo, escolher_tipo, tipos_do_jogo
from job.repositorio import SQL_AVISTAMENTOS_DA_ADOCAO, RepositorioDoJob
from job.vizinhanca import preferir
from tests.unitarios.fakes_desafio import FakeSessaoSQL
from tests.unitarios.test_principal_do_job import _rodar, _sessao_feliz

#: O 1º dia do ano de referência: o dia seguinte ao da T120.
INICIO = date(2026, 10, 22)

#: Um ano de dias seguidos.
UM_ANO = [INICIO + timedelta(days=n) for n in range(365)]

#: Os vizinhos que a fila pode ter, para o desvio também ser comparado.
VIZINHOS_POSSIVEIS = [(), ("pontinhos",), ("damas",), ("pontinhos", "damas")]


# ═══════════════════════════════════════════════════════════════════════════
# As funções de ANTES da T120, copiadas (21/10/2026, backend `cea8a5f39`)
# ═══════════════════════════════════════════════════════════════════════════


def _escolher_jogo_de_antes(dt_dia: date, *, evitar: tuple[str, ...] = ()) -> str:
    """`gerador.escolher_jogo` como era: o rodízio dos dois jogos pela data."""
    dias = (dt_dia - date(2026, 1, 1)).days
    return preferir(("pontinhos", "damas"), indice_do_rodizio=dias, evitar=evitar)


def _escolher_tipo_de_antes(co_jogo: str, dt_dia: date) -> str:
    """`gerador.escolher_tipo` como era, sem `tipos_recentes` (que não muda a conta).

    ⚠️ O divisor `2` é o `len(JOGOS_DO_RODIZIO)` de antes, escrito por extenso:
    se alguém pusesse o jogo novo naquela tupla, este caso acusaria.
    """
    disponiveis = tipos_do_jogo(co_jogo)
    dias = (dt_dia - date(2026, 1, 1)).days
    return disponiveis[(dias // 2) % len(disponiveis)]


def test_a_epoca_do_rodizio_e_a_da_copia():
    assert EPOCA_DO_RODIZIO == date(2026, 1, 1)


def test_o_rodizio_ainda_e_dos_dois_jogos():
    """⛔ O jogo novo nunca entra nesta tupla (a fase dos tipos dela depende)."""
    assert gerador_mod.JOGOS_DO_RODIZIO == ("pontinhos", "damas")
    # ⚠️ O gamão é o último (T908 da spec 014): um dia disputado fica com quem vem antes.
    assert gerador_mod.JOGOS_EM_ADOCAO == ("quatro", "xadrez", "gamao")
    assert not set(gerador_mod.JOGOS_EM_ADOCAO) & set(gerador_mod.JOGOS_DO_RODIZIO)


# ═══════════════════════════════════════════════════════════════════════════
# 1. Fora do ar: a fila de um ano é a de antes
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "frequencias",
    [
        None,
        {},
        {"quatro": NAO_APARECE},
        # ⚠️ T079 da spec 012: os DOIS jogos em adoção, nenhum aparelho em
        # nenhuma das duas versões - é o `prd` no dia em que o backend da
        # 1.6.0 vai ao ar antes de o app chegar às lojas.
        {"quatro": NAO_APARECE, "xadrez": NAO_APARECE},
        {"xadrez": NAO_APARECE},
        # ⚠️ T908 da spec 014 (F-17): os TRÊS em adoção, nenhum aparelho.
        {"quatro": NAO_APARECE, "xadrez": NAO_APARECE, "gamao": NAO_APARECE},
        {"gamao": NAO_APARECE},
    ],
)
@pytest.mark.parametrize("evitar", VIZINHOS_POSSIVEIS)
def test_com_adocao_zero_365_dias_dao_a_mesma_fila(frequencias, evitar):
    for dia in UM_ANO:
        jogo = escolher_jogo(dia, evitar=evitar, frequencias=frequencias)
        assert jogo == _escolher_jogo_de_antes(dia, evitar=evitar), dia
        assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia


# ═══════════════════════════════════════════════════════════════════════════
# 2. No ar: o jogo novo toma dias, e só isso
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("n", [6, 4, 3])
@pytest.mark.parametrize("evitar", VIZINHOS_POSSIVEIS)
def test_com_o_jogo_novo_no_ar_o_resto_da_fila_e_o_de_antes(n, evitar):
    frequencias = {"quatro": Frequencia(um_dia_em=n)}
    tomados = 0
    for dia in UM_ANO:
        jogo = escolher_jogo(dia, evitar=evitar, frequencias=frequencias)
        if jogo == "quatro":
            tomados += 1
            continue
        assert jogo == _escolher_jogo_de_antes(dia, evitar=evitar), dia
        # E o tipo do jogo antigo, no dia dele, também é o de antes.
        assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia
    # O jogo novo tomou a parte dele do ano (com folga de quatro dias).
    assert abs(tomados - 365 / n) <= 4


def test_o_jogo_novo_toma_dias_dos_dois_jogos_antigos():
    """⚠️ Se tomasse só dos dias pares, o Pontinhos pagaria o jogo novo sozinho."""
    frequencias = {"quatro": Frequencia(um_dia_em=6)}
    perdidos = {"pontinhos": 0, "damas": 0}
    for dia in UM_ANO:
        if escolher_jogo(dia, frequencias=frequencias) == "quatro":
            perdidos[_escolher_jogo_de_antes(dia)] += 1
    assert perdidos["pontinhos"] > 0 and perdidos["damas"] > 0
    assert abs(perdidos["pontinhos"] - perdidos["damas"]) <= 6


# ═══════════════════════════════════════════════════════════════════════════
# 3. Vizinhança e recusa
# ═══════════════════════════════════════════════════════════════════════════


def _um_dia_do_quatro(frequencias: dict[str, Frequencia]) -> date:
    return next(d for d in UM_ANO if escolher_jogo(d, frequencias=frequencias) == "quatro")


def test_o_jogo_novo_desvia_do_vizinho_que_ja_e_dele():
    frequencias = {"quatro": Frequencia(um_dia_em=3)}
    dia = _um_dia_do_quatro(frequencias)
    assert escolher_jogo(dia, evitar=("quatro",), frequencias=frequencias) == (
        _escolher_jogo_de_antes(dia, evitar=("quatro",))
    )


@pytest.mark.parametrize("co_jogo", ["pontinhos", "damas"])
def test_jogo_do_rodizio_nao_entra_pela_adocao(co_jogo):
    with pytest.raises(ValueError):
        escolher_jogo(INICIO, frequencias={co_jogo: Frequencia(um_dia_em=6)})


# ═══════════════════════════════════════════════════════════════════════════
# 4. Idempotência
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("n", [6, 4, 3])
def test_duas_execucoes_no_mesmo_dia_escolhem_o_mesmo_jogo(n):
    for dia in UM_ANO:
        assert escolher_jogo(dia, frequencias={"quatro": Frequencia(um_dia_em=n)}) == (
            escolher_jogo(dia, frequencias={"quatro": Frequencia(um_dia_em=n)})
        )


# ═══════════════════════════════════════════════════════════════════════════
# 5. A ligação no job
# ═══════════════════════════════════════════════════════════════════════════


def test_a_versao_minima_do_quatro_vem_do_editorial():
    assert gerador_mod.versao_minima_do_jogo("quatro") == "1.4.0"
    # E é a menor das publicações no ar do jogo (hoje, todas pedem a 1.4.0).
    versoes = {
        publicacao.co_versao_minima
        for co_tipo in tipos_do_jogo("quatro")
        for publicacao in EDITORIAL[co_tipo]
    }
    assert versoes == {"1.4.0"}


def test_jogo_sem_publicacao_no_ar_nao_tem_versao_minima():
    with pytest.raises(ValueError):
        gerador_mod.versao_minima_do_jogo("velha")


def test_a_amostra_nao_filtra_as_linhas_legadas():
    """⛔ Sem o app 1.3 na amostra, a adoção leria 100% no dia do lançamento."""
    assert "ic_legado" not in SQL_AVISTAMENTOS_DA_ADOCAO
    assert "log.vw004_aparelho_dia" in SQL_AVISTAMENTOS_DA_ADOCAO
    assert "BETWEEN :dt_inicio AND :dt_fim" in SQL_AVISTAMENTOS_DA_ADOCAO


def _linhas_de_aparelho(adotaram: int, total: int) -> list[dict[str, Any]]:
    """`total` aparelhos na amostra, `adotaram` deles na 1.4.0."""
    return [
        {
            "id_aparelho": uuid.UUID(int=i + 1),
            "co_versao_app": "1.4.0+17" if i < adotaram else "1.3.1",
        }
        for i in range(total)
    ]


@pytest.mark.asyncio
async def test_ler_frequencias_le_a_janela_e_escreve_no_log(capsys):
    sessao = FakeSessaoSQL(
        respostas={"log.vw004_aparelho_dia": _linhas_de_aparelho(2, 5)}
    )
    relatorio = principal_mod.Relatorio()

    frequencias = await principal_mod.ler_frequencias(
        RepositorioDoJob(sessao), dt_hoje=date(2026, 10, 21), relatorio=relatorio
    )

    # ⚠️ O xadrez entra na mesma leitura (T079 da spec 012): nenhum aparelho
    # na 1.6.0, e ele não aparece. E o gamão (T908 da spec 014), com publicação
    # desde a T052: nenhum aparelho na 1.7.0, e ele também não aparece.
    assert frequencias == {"quatro": Frequencia(um_dia_em=4), "xadrez": NAO_APARECE, "gamao": NAO_APARECE}
    leituras = [p for sql, p in sessao.executadas if "log.vw004_aparelho_dia" in sql]
    assert leituras == [{"dt_inicio": date(2026, 10, 14), "dt_fim": date(2026, 10, 20)}]
    # O número com o denominador e a consequência na fila.
    assert relatorio.adocao == [
        "quatro (>= 1.4.0): 2 de 5 aparelhos (40.0%) entre 2026-10-14 e "
        "2026-10-20 -> 1 dia em 4",
        "xadrez (>= 1.6.0): 0 de 5 aparelhos (0.0%) entre 2026-10-14 e "
        "2026-10-20 -> não aparece",
        "gamao (>= 1.7.0): 0 de 5 aparelhos (0.0%) entre 2026-10-14 e "
        "2026-10-20 -> não aparece",
    ]
    assert "[job] adocao de quatro (>= 1.4.0): 2 de 5" in capsys.readouterr().out


@pytest.mark.asyncio
async def test_amostra_vazia_tira_o_jogo_novo_do_ar():
    relatorio = principal_mod.Relatorio()
    frequencias = await principal_mod.ler_frequencias(
        RepositorioDoJob(FakeSessaoSQL()), dt_hoje=date(2026, 10, 21), relatorio=relatorio
    )
    assert frequencias == {"quatro": NAO_APARECE, "xadrez": NAO_APARECE, "gamao": NAO_APARECE}
    assert relatorio.adocao[0].endswith("0 de 0 aparelhos (0.0%) entre 2026-10-14 e 2026-10-20 -> não aparece")


@pytest.mark.asyncio
async def test_a_execucao_le_a_adocao_uma_vez_e_entrega_a_mesma_a_todo_dia(monkeypatch):
    sessao = _sessao_feliz()
    sessao.respostas["log.vw004_aparelho_dia"] = _linhas_de_aparelho(4, 5)
    recebidas: list[Any] = []

    async def cobrir_espiao(*_a: Any, **kwargs: Any) -> None:
        recebidas.append(kwargs["frequencias"])
        return None

    monkeypatch.setattr(principal_mod, "cobrir_um_dia", cobrir_espiao)
    relatorio = await _rodar(sessao)

    leituras = [sql for sql, _ in sessao.executadas if "log.vw004_aparelho_dia" in sql]
    assert len(leituras) == 1
    assert len(recebidas) >= 2  # o plano tem vários dias
    esperado = {
        "quatro": Frequencia(um_dia_em=3, rodizio_pleno=True),
        "xadrez": NAO_APARECE,
        "gamao": NAO_APARECE,
    }
    assert all(f == esperado for f in recebidas)
    # O MESMO objeto, e não uma releitura por dia.
    assert all(f is recebidas[0] for f in recebidas)
    assert "[job] adocao: quatro (>= 1.4.0): 4 de 5 aparelhos" in relatorio.resumo()


@pytest.mark.asyncio
async def test_cobrir_um_dia_entrega_a_mesma_adocao_as_duas_escolhas(monkeypatch):
    """⛔ Se só um lado recebesse a faixa, o tipo do Quatro iria a uma posição de outro jogo."""
    frequencias = {"quatro": Frequencia(um_dia_em=3)}
    dia = _um_dia_do_quatro(frequencias)
    vistos: list[dict[str, Any]] = []

    def gerar_espiao(dt_dia: date, **kwargs: Any) -> list[Any]:
        vistos.append(kwargs)
        return []  # sem candidato: o dia cai na reprise, que aqui não importa

    sessao = FakeSessaoSQL()
    await principal_mod.cobrir_um_dia(
        sessao,
        RepositorioDoJob(sessao),
        dt_dia=dia,
        relatorio=principal_mod.Relatorio(),
        gerar=gerar_espiao,
        frequencias=frequencias,
    )

    assert len(vistos) == 1
    assert vistos[0]["frequencias"] is frequencias
    # E o jogo escolhido por fora já foi o Quatro: é com ele que o rodízio de
    # tipos é consultado.
    # ⚠️ Tres consultas, todas do Quatro: a janela dos tipos recentes e, desde
    # a §8zzzu, os dois vizinhos do tipo em destaque (o dia anterior e o
    # seguinte do jogo na fila).
    jogos_consultados = [
        p["co_jogo"] for sql, p in sessao.executadas if p and "d.co_jogo = :co_jogo" in sql
    ]
    assert jogos_consultados == ["quatro", "quatro", "quatro"]
    # E o que a fila disse do destaque chega a geracao (o banco falso esta
    # vazio: nenhum vizinho, nenhuma vez).
    assert vistos[0]["destaque"] == gerador_mod.VizinhosDoDestaque()


def test_o_gerador_escolhe_o_jogo_com_a_adocao_que_recebe(monkeypatch):
    """O outro lado: `gerar_candidatos` passa a faixa ao `escolher_jogo` de dentro."""
    frequencias = {"quatro": Frequencia(um_dia_em=3)}
    dia = _um_dia_do_quatro(frequencias)
    escolhidos: list[str] = []

    def receita_espia(co_tipo: str):
        escolhidos.append(co_tipo)
        raise gerador_mod.SemCandidato("parar aqui")

    monkeypatch.setattr(gerador_mod, "receita_de", receita_espia)
    # ⚠️ Um dia de "nao" para o destaque (§8zzzu): o Quatro tem a figura no
    # ar, e `escolher_tipo` exige a fila.
    destaque = gerador_mod.VizinhosDoDestaque(anterior_e_destaque=True)
    with pytest.raises(gerador_mod.SemCandidato):
        gerador_mod.gerar_candidatos(
            dia, parametros={}, frequencias=frequencias, destaque=destaque
        )
    # ⚠️ O tipo e o que o rodizio escolhe NAQUELE dia: desde a T124c ha varios
    # tipos do Quatro no ar, e o caso so prova que o jogo do dia foi o Quatro.
    assert escolhidos == [escolher_tipo("quatro", dia, destaque=destaque)]
    assert escolhidos[0].startswith("quatro_")


def test_dois_jogos_novos_ao_mesmo_tempo_dividem_os_dias():
    """O Quatro e o xadrez em adoção juntos: cada um fica com a parte dele.

    ⚠️ Sem o deslocamento os dois teriam as MESMAS janelas, e o 1º da ordem
    ficaria com todos os dias - o 2º nunca sairia, sem erro nenhum.
    """
    frequencias = {"quatro": Frequencia(um_dia_em=6), "xadrez": Frequencia(um_dia_em=6)}
    jogos = [escolher_jogo(dia, frequencias=frequencias) for dia in UM_ANO]
    assert abs(jogos.count("quatro") - 365 / 6) <= 4
    assert abs(jogos.count("xadrez") - 365 / 6) <= 4


# ═══════════════════════════════════════════════════════════════════════════
# 6. O xadrez em adoção (T079 da spec 012)
# ═══════════════════════════════════════════════════════════════════════════

#: As faixas que cada jogo novo pode ter (`None` = não aparece).
FAIXAS = [None, 6, 4, 3]


def _faixa(n: int | None) -> Frequencia:
    return NAO_APARECE if n is None else Frequencia(um_dia_em=n)


def test_cada_jogo_em_adocao_tem_o_seu_deslocamento():
    """⛔ Um jogo novo sem deslocamento cairia nas janelas de outro."""
    assert set(gerador_mod.DESLOCAMENTO_DA_ADOCAO) == set(gerador_mod.JOGOS_EM_ADOCAO)
    # O Quatro continua em 0: o deslocamento que ele tinha sozinho (`0 / 1`).
    assert gerador_mod.DESLOCAMENTO_DA_ADOCAO["quatro"] == 0.0
    assert gerador_mod.DESLOCAMENTO_DA_ADOCAO["xadrez"] == 0.5
    assert gerador_mod.DESLOCAMENTO_DA_ADOCAO["gamao"] == 2 / 3


def test_jogo_novo_sem_deslocamento_e_recusado():
    with pytest.raises(ValueError, match="deslocamento"):
        escolher_jogo(INICIO, frequencias={"mancala": Frequencia(um_dia_em=6)})


@pytest.mark.parametrize("n_quatro", [6, 4, 3])
@pytest.mark.parametrize("n_xadrez", FAIXAS)
@pytest.mark.parametrize("evitar", VIZINHOS_POSSIVEIS)
def test_o_xadrez_em_adocao_nao_muda_os_dias_do_quatro(n_quatro, n_xadrez, evitar):
    """⚠️ Os dias do Quatro, com o xadrez em qualquer faixa, são os de hoje.

    "Hoje" é o Quatro sozinho em adoção (antes da T079). O caso vale nos dois
    sentidos: nenhum dia do Quatro some, e nenhum dia novo vira do Quatro.
    """
    so_o_quatro = {"quatro": Frequencia(um_dia_em=n_quatro)}
    os_dois = {"quatro": Frequencia(um_dia_em=n_quatro), "xadrez": _faixa(n_xadrez)}
    for dia in UM_ANO:
        antes = escolher_jogo(dia, evitar=evitar, frequencias=so_o_quatro)
        agora = escolher_jogo(dia, evitar=evitar, frequencias=os_dois)
        assert (antes == "quatro") == (agora == "quatro"), dia
        if agora != "xadrez":
            # Dia que o xadrez não tomou: a resposta inteira é a de antes,
            # e o tipo do jogo antigo também.
            assert agora == antes, dia
            if agora != "quatro":
                assert escolher_tipo(agora, dia) == _escolher_tipo_de_antes(agora, dia), dia


@pytest.mark.parametrize("n_quatro", [6, 4, 3])
@pytest.mark.parametrize("n_xadrez", [6, 4, 3])
def test_as_janelas_do_quatro_e_do_xadrez_nunca_se_tocam(n_quatro, n_xadrez):
    """Sozinhos, os dias de um nunca são dias do outro: a ordem da tupla não decide nada."""
    dias_do_quatro = {
        d for d in UM_ANO if escolher_jogo(d, frequencias={"quatro": Frequencia(um_dia_em=n_quatro)}) == "quatro"
    }
    dias_do_xadrez = {
        d for d in UM_ANO if escolher_jogo(d, frequencias={"xadrez": Frequencia(um_dia_em=n_xadrez)}) == "xadrez"
    }
    assert dias_do_quatro and dias_do_xadrez
    assert not dias_do_quatro & dias_do_xadrez


@pytest.mark.parametrize("n", [6, 4, 3])
def test_o_xadrez_no_ar_toma_a_parte_dele_e_o_resto_e_o_de_antes(n):
    frequencias = {"quatro": NAO_APARECE, "xadrez": Frequencia(um_dia_em=n)}
    tomados = 0
    for dia in UM_ANO:
        jogo = escolher_jogo(dia, frequencias=frequencias)
        if jogo == "xadrez":
            tomados += 1
            continue
        assert jogo == _escolher_jogo_de_antes(dia), dia
        assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia
    assert abs(tomados - 365 / n) <= 4


def test_o_xadrez_desvia_do_vizinho_que_ja_e_dele():
    frequencias = {"xadrez": Frequencia(um_dia_em=3)}
    dia = next(d for d in UM_ANO if escolher_jogo(d, frequencias=frequencias) == "xadrez")
    assert escolher_jogo(dia, evitar=("xadrez",), frequencias=frequencias) == (
        _escolher_jogo_de_antes(dia, evitar=("xadrez",))
    )


def test_a_versao_minima_e_a_menor_por_numero(monkeypatch):
    """`1.9.0` vem antes de `1.10.0` - o texto diria o contrário."""

    class _Publicacao:
        def __init__(self, versao: str) -> None:
            self.co_versao_minima = versao

    monkeypatch.setattr(gerador_mod, "tipos_do_jogo", lambda _j: ["t1", "t2"])
    monkeypatch.setattr(
        gerador_mod.editorial_mod,
        "EDITORIAL",
        {"t1": (_Publicacao("1.10.0"),), "t2": (_Publicacao("1.9.0"), _Publicacao("1.12.0"))},
    )
    assert gerador_mod.versao_minima_do_jogo("qualquer") == "1.9.0"


@pytest.mark.asyncio
async def test_a_faixa_forcada_pula_a_leitura_e_vai_ao_log(monkeypatch):
    """T121: o `--forcar-jogo` do `des` entrega a faixa; nada é lido do banco."""
    sessao = _sessao_feliz()
    sessao.respostas["log.vw004_aparelho_dia"] = _linhas_de_aparelho(0, 5)
    recebidas: list[Any] = []

    async def cobrir_espiao(*_a: Any, **kwargs: Any) -> None:
        recebidas.append(kwargs["frequencias"])
        return None

    monkeypatch.setattr(principal_mod, "cobrir_um_dia", cobrir_espiao)
    forcadas = {"quatro": Frequencia(um_dia_em=1)}
    relatorio = await principal_mod.executar(
        sessao,
        dt_hoje=date(2026, 9, 20),
        frequencias_forcadas=forcadas,
        nu_execucoes_da_regua=1,
    )

    assert not [sql for sql, _ in sessao.executadas if "log.vw004_aparelho_dia" in sql]
    assert recebidas and all(f is forcadas for f in recebidas)
    assert relatorio.adocao == ["quatro: FORCADA (--forcar-jogo) -> 1 dia em 1"]
    assert "[job] adocao: quatro: FORCADA" in relatorio.resumo()


def test_o_principal_entrega_a_faixa_forcada(monkeypatch):
    recebido: list[Any] = []

    async def executar_com_banco_espiao(dt_hoje, frequencias_forcadas, sequencia=None):
        recebido.append(frequencias_forcadas)
        return principal_mod.Relatorio()

    monkeypatch.setattr(principal_mod, "_executar_com_banco", executar_com_banco_espiao)
    forcadas = {"quatro": Frequencia(um_dia_em=1)}
    principal_mod.principal(frequencias_forcadas=forcadas)
    principal_mod.principal()
    assert recebido == [forcadas, None]


# ═══════════════════════════════════════════════════════════════════════════
# O gamão (T908 da spec 014, F-17)
# ═══════════════════════════════════════════════════════════════════════════

#: As faixas em que um jogo pode estar: "não aparece" e 1 em 6, 4 e 3.
FAIXAS_DO_GAMAO = [None, 6, 4, 3]


@pytest.mark.parametrize("n_quatro", FAIXAS_DO_GAMAO)
@pytest.mark.parametrize("n_xadrez", FAIXAS_DO_GAMAO)
def test_com_o_gamao_fora_do_ar_a_fila_de_um_ano_e_a_de_antes(n_quatro, n_xadrez):
    """⚠️ O cadeado da F-17: com a adoção do gamão em 0, a fila de 365 dias dos
    outros jogos (o jogo e o tipo de cada dia) sai idêntica, com o Quatro e o
    xadrez em qualquer faixa."""
    antes = {"quatro": _faixa(n_quatro), "xadrez": _faixa(n_xadrez)}
    agora = {**antes, "gamao": NAO_APARECE}
    for dia in UM_ANO:
        jogo = escolher_jogo(dia, frequencias=agora)
        assert jogo == escolher_jogo(dia, frequencias=antes), dia
        # O tipo de um jogo do rodízio é a conta de antes (o do Quatro e o do
        # xadrez dependem da fila do destaque, e não da adoção).
        if jogo in gerador_mod.JOGOS_DO_RODIZIO:
            assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia


@pytest.mark.parametrize("n_quatro", FAIXAS_DO_GAMAO)
@pytest.mark.parametrize("n_xadrez", FAIXAS_DO_GAMAO)
@pytest.mark.parametrize("n_gamao", [6, 4, 3])
def test_o_gamao_em_adocao_nao_toma_dia_do_quatro_nem_do_xadrez(n_quatro, n_xadrez, n_gamao):
    """Com o gamão em qualquer faixa, os dias do Quatro e do xadrez são os de
    antes; e o dia que o gamão não toma tem a resposta inteira de antes."""
    antes = {"quatro": _faixa(n_quatro), "xadrez": _faixa(n_xadrez)}
    agora = {**antes, "gamao": Frequencia(um_dia_em=n_gamao)}
    for dia in UM_ANO:
        de_antes = escolher_jogo(dia, frequencias=antes)
        jogo = escolher_jogo(dia, frequencias=agora)
        if de_antes in ("quatro", "xadrez"):
            assert jogo == de_antes, dia
        elif jogo != "gamao":
            assert jogo == de_antes, dia
            assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia


@pytest.mark.parametrize("n_quatro", [6, 4, 3])
@pytest.mark.parametrize("n_xadrez", [6, 4, 3])
def test_na_faixa_de_1_em_6_a_janela_do_gamao_nao_toca_nenhuma(n_quatro, n_xadrez):
    """A janela do gamão em 1 em 6 é `[1/3; 1/2)` da volta: entre o maior pedaço do
    Quatro e o começo do xadrez. Sozinhos, os dias dele não são de nenhum dos dois."""

    def dias_de(co_jogo: str, n: int) -> set[date]:
        frequencias = {co_jogo: Frequencia(um_dia_em=n)}
        return {d for d in UM_ANO if escolher_jogo(d, frequencias=frequencias) == co_jogo}

    do_gamao = dias_de("gamao", 6)
    assert do_gamao
    assert not do_gamao & dias_de("quatro", n_quatro)
    assert not do_gamao & dias_de("xadrez", n_xadrez)


@pytest.mark.parametrize("n", [6, 4, 3])
def test_o_gamao_no_ar_toma_a_parte_dele_e_o_resto_e_o_de_antes(n):
    frequencias = {"quatro": NAO_APARECE, "xadrez": NAO_APARECE, "gamao": Frequencia(um_dia_em=n)}
    tomados = 0
    for dia in UM_ANO:
        jogo = escolher_jogo(dia, frequencias=frequencias)
        if jogo == "gamao":
            tomados += 1
            continue
        assert jogo == _escolher_jogo_de_antes(dia), dia
        assert escolher_tipo(jogo, dia) == _escolher_tipo_de_antes(jogo, dia), dia
    assert abs(tomados - 365 / n) <= 4


def test_jogo_em_adocao_sem_publicacao_nao_tem_versao_minima_e_nao_aparece(monkeypatch):
    """O gamão entre a T908 e a T052: sem tipo publicável. O job não pede a versão
    mínima dele (que levantaria), e o deixa fora do ar.

    ⚠️ **O editorial do gamão é tirado de mentira**, e não lido como está: até a
    T054 o caso consultava o editorial de verdade e PULAVA quando o gamão já tinha
    publicação (desde a T052) - e um cadeado que pula reprova o portão
    (RF-DES-143a). Assim ele vale para sempre, para qualquer jogo que entrar na
    tupla antes do editorial dele.
    """
    assert gerador_mod.tem_publicacao_no_ar("quatro") and gerador_mod.tem_publicacao_no_ar("xadrez")
    # `setattr` no próprio módulo do editorial: é o dicionário que o gerador lê.
    sem_o_gamao = {
        co_tipo: publicacoes
        for co_tipo, publicacoes in editorial_mod.EDITORIAL.items()
        if co_tipo not in gerador_mod.tipos_do_jogo("gamao")
    }
    monkeypatch.setattr(editorial_mod, "EDITORIAL", sem_o_gamao)
    assert not gerador_mod.tem_publicacao_no_ar("gamao")
    with pytest.raises(ValueError, match="publicacao"):
        gerador_mod.versao_minima_do_jogo("gamao")
    # E os outros continuam com a versão mínima deles.
    assert gerador_mod.versao_minima_do_jogo("quatro")


def test_o_gamao_declara_o_formato_da_posicao():
    from job.posicao_inicial import FORMATO_FEN, formato_do_jogo

    assert formato_do_jogo("gamao") == FORMATO_FEN
