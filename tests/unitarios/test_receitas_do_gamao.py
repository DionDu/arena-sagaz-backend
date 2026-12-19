"""T052 (spec 014) - o gamão no job do Desafio do Dia.

O que se confere aqui, do mais barato ao mais caro:

1. **As receitas e o editorial** (lógica pura, nunca pulam): os quatro tipos no
   ar, o `gamao_tirar` fora do rodízio (§8zzzz105), os três personagens sem o
   Magno, a versão mínima 1.7.0, a escada saída do contrato.
2. **A régua e o gabarito** montados a partir de um `Calibrado` feito à mão.
3. **A conferência da posição** (`_conferir_gamao`), que pergunta ao motor.
4. **Um candidato de verdade**: posição, calibração, gabarito e juiz, com menos
   repetições que o contrato, para caber na suíte.
5. **O dia inteiro** (`cobrir_um_dia`) com esse candidato e um banco falso: a
   régua da calibração vai à `tb002_medicao_regua` e a bancada comum nunca é
   chamada.
6. **A auditoria** lê a jogada do gamão e passa a semente ao juiz.

⚠️ Os casos que jogam pulam com motivo sem o executável compilado
(`scripts/compilar_motor_gamao.py`).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from job import __main__ as principal_mod
from job import auditoria as auditoria_mod
from job import gerador_gamao as cg
from job import editorial as editorial_mod
from job import gerador as gerador_mod
from job import posicao_inicial as posicao_mod
from job import sequencia_de_tipos as sequencia_mod
from job.repositorio import RepositorioDoJob
from job.tipos_de_desafio import RECEITAS, RECEITAS_FORA_DO_AR
from job import calibracao_gamao as calibracao
from motores.gamao import contrato_gamao
from motores.gamao import jogador_gamao as jg
from motores.nucleo.chegada import LinhaDeChegada, chegada_encerra_partida
from tests.unitarios.fakes_desafio import FakeSessaoSQL

RAIZ = Path(__file__).resolve().parents[2]
NO_AR = ("gamao_comer", "gamao_trancar", "gamao_escapar", "gamao_pilha")

#: Uma posição real do `gamao_comer` (gerada pelo job em 09/12/2026, dia 20/12),
#: com a pessoa no meio do tabuleiro e duas pedras sozinhas do adversário.
POSICAO_REAL = "-2,0,0,0,0,5,0,4,0,0,1,-3,3,0,-1,-1,-2,0,-4,0,-2,0,0,1/1,0/0,0/1"


@pytest.fixture(scope="module")
def motor():
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")
    with jg.JogadorGamao() as m:
        yield m


#: As regras do contrato com MENOS repetições (a suíte não pode custar o que o
#: job custa): as faixas, J e os ajustes são os de verdade.
REGRAS_DE_TESTE = {**contrato_gamao.regras_do_desafio(), "sequencias": 6}


# ═══════════════════════════════════════════════════════════════════════════
# 1. As receitas e o editorial (nunca pulam)
# ═══════════════════════════════════════════════════════════════════════════


def test_os_quatro_tipos_no_ar_e_o_tirar_fora():
    """§8zzzz105: o `gamao_tirar` sai do rodízio (nenhuma sequência boa na
    medição de 09/12/2026); os outros quatro estão no ar, com frase própria."""
    assert set(gerador_mod.tipos_do_jogo("gamao")) == set(NO_AR)
    assert "gamao_tirar" in RECEITAS_FORA_DO_AR
    assert "gamao_tirar" in editorial_mod.EDITORIAL_FORA_DO_AR
    for co_tipo in NO_AR:
        assert RECEITAS[co_tipo].co_chave_objetivo.startswith("desafioObjetivoGamao"), co_tipo


@pytest.mark.parametrize("co_tipo", NO_AR)
def test_a_receita_monta_a_mesma_chegada_que_a_calibracao(co_tipo):
    """A chegada da receita é a do `Calibrado.js_chegada`, para qualquer P e J: é
    o que o gerador exige antes de aceitar um candidato."""
    posicao = calibracao.PosicaoDoDesafio(co_tipo, POSICAO_REAL, (), 3, 1, 15)
    feito = calibracao.Calibrado(
        posicao=posicao,
        proposta=calibracao.Proposta(3, 5),
        adversario=None,  # type: ignore[arg-type]
        medicao=None,  # type: ignore[arg-type]
        nu_semente=1,
        gabarito=(),
        jogadas_do_gabarito=0,
        execucoes=20,
    )
    assert RECEITAS[co_tipo].montar({"p": 3, "j": 5}) == feito.js_chegada()


@pytest.mark.parametrize("co_tipo", NO_AR)
def test_o_editorial_tem_os_tres_personagens_e_a_versao_minima(co_tipo):
    """Nunca o Magno (R-18), e a versão do app que tem o gamão (RF-GAM-262)."""
    for publicacao in editorial_mod.EDITORIAL[co_tipo]:
        assert tuple(publicacao.co_personagens) == ("cacau", "pita", "tex")
        assert publicacao.co_versao_minima == "1.7.0"


def test_nenhum_tipo_do_gamao_encerra_a_partida():
    """🔒 O desafio fecha no meio, e o app deixa a pessoa continuar jogando
    (`DECISOES-do-dono.md` §8zzzz134). O valor e o que a chegada diz: com limite
    de jogadas, ela nunca encerra (`chegada_encerra_partida`)."""
    publicacoes = {
        **editorial_mod.EDITORIAL,
        **editorial_mod.EDITORIAL_FORA_DO_AR,
    }
    do_gamao = {tipo: p for tipo, p in publicacoes.items() if tipo.startswith("gamao_")}
    assert len(do_gamao) == 5
    for co_tipo, (publicacao,) in do_gamao.items():
        receita = {**RECEITAS, **RECEITAS_FORA_DO_AR}[co_tipo]
        chegada = LinhaDeChegada.de_dado(receita.montar(publicacao.parametros))
        assert publicacao.ic_chegada_encerra_partida is chegada_encerra_partida(chegada)
        assert publicacao.ic_chegada_encerra_partida is False, co_tipo


def test_a_escada_do_gamao_sai_do_contrato():
    """Só a Cacau e o Tex, nas faixas do contrato; a Pita fica sem alvo."""
    faixas = contrato_gamao.regras_do_desafio()["faixas_milesimos"]
    escada = cg.escada_do_gamao()
    assert escada == {
        "cacau": (faixas["cacau"][0] / 1000, faixas["cacau"][1] / 1000),
        "tex": (faixas["tex"][0] / 1000, faixas["tex"][1] / 1000),
    }


def test_o_gamao_tem_perfil_motor_e_carimbo():
    """As três dimensões que a gravação da régua exige (as FKs da
    `tb002_medicao_regua`), e o carimbo decifrável do espelho."""
    from job import motor as motor_mod
    from job import perfil as perfil_mod

    carimbo = gerador_mod.versao_do_motor_de("gamao")
    assert carimbo.startswith("gamao-rust-") and len(carimbo) <= 40
    assert carimbo == contrato_gamao.versao_do_motor_no_espelho()
    linhas_do_motor = [l for l in motor_mod.linhas_da_dimensao() if l["co_jogo"] == "gamao"]
    assert [l["co_versao_motor"] for l in linhas_do_motor] == [carimbo]
    perfis = {l["co_personagem"]: l["js_perfil"] for l in perfil_mod.linhas_da_dimensao() if l["co_jogo"] == "gamao"}
    assert set(perfis) == {"cacau", "pita", "tex", "magno"}
    # O Magno tem a linha (a FK é por jogo e mascote), mas nenhum número.
    assert perfis["magno"] == {}
    assert "tradicional" in perfis["tex"]


# ═══════════════════════════════════════════════════════════════════════════
# 2. A régua e o gabarito, de um Calibrado montado à mão
# ═══════════════════════════════════════════════════════════════════════════


def _tentativa(cumpriu: bool) -> calibracao.Tentativa:
    return calibracao.Tentativa(cumpriu, ("24-21",), 1)


def test_a_regua_da_calibracao_conta_as_repeticoes_e_o_tex_cumpre_todas():
    """A Cacau e a Pita: quantas repetições cumpriram. O Tex joga uma vez (sem
    acaso), e a linha dele diz todas as execuções cumpridas."""
    medicao = calibracao.MedicaoDaSequencia(
        semente=7,
        tex=_tentativa(True),
        repeticoes={
            "cacau": tuple(_tentativa(i < 3) for i in range(20)),
            "pita": tuple(_tentativa(i < 11) for i in range(20)),
        },
    )
    feito = calibracao.Calibrado(
        posicao=calibracao.PosicaoDoDesafio("gamao_comer", POSICAO_REAL, (), 1, 1, 15),
        proposta=calibracao.Proposta(1, 5),
        adversario=None,  # type: ignore[arg-type]
        medicao=medicao,
        nu_semente=7,
        gabarito=("24-21",),
        jogadas_do_gabarito=1,
        execucoes=20,
    )
    assert cg.regua_da_calibracao(feito) == (("cacau", 20, 3), ("pita", 20, 11), ("tex", 20, 20))


def test_a_solucao_guarda_a_rolada_e_o_padrao_de_cada_vez():
    """O gabarito comum, mais os três campos do gamão; o lance-chave é o último
    (a vez em que a meta caiu), e as posições viram a lista do painel."""
    fita = [
        {"jogador": 1, "lance": "24-21,6-4", "dados": [3, 2], "gnubg_id_antes": "A", "jogada_padrao": "24/21 6/4", "fen": "p1"},
        {"jogador": -1, "lance": "", "dados": [6, 6], "gnubg_id_antes": "B", "jogada_padrao": "", "fen": "p2"},
        {"jogador": 1, "lance": "13-8", "dados": [5, 1], "gnubg_id_antes": "C", "jogada_padrao": "13/8", "fen": "p3"},
    ]
    js = cg.montar_solucao(fita)
    assert js["lance_chave"] == 3
    assert [l["lance"] for l in js["lances"]] == ["24-21,6-4", "", "13-8"]
    assert [l["dados"] for l in js["lances"]] == [[3, 2], [6, 6], [5, 1]]
    assert [l["jogada_padrao"] for l in js["lances"]] == ["24/21 6/4", "", "13/8"]
    assert [p["fen"] for p in js["posicoes"]] == ["p1", "p2", "p3"]


# ═══════════════════════════════════════════════════════════════════════════
# 3. A conferência da posição publicada
# ═══════════════════════════════════════════════════════════════════════════


def _publicada(motor) -> dict[str, Any]:
    gnubg_id = motor.padrao(modalidade="tradicional", posicao=POSICAO_REAL)["gnubg_id"]
    return {"jogo": "gamao", "fen": POSICAO_REAL, "gnubg_id": gnubg_id}


def test_a_posicao_certa_passa(motor):
    posicao_mod.conferir("fen", _publicada(motor), co_modalidade="tradicional")


@pytest.mark.parametrize(
    "estrago",
    [
        {"gnubg_id": "mGfFATDg88gBUA:cAkgAAAAAAAA"},  # outro ID
        {"posicao": POSICAO_REAL},  # a chave antiga, que a 1.6.1 não leria (T911)
        {"fen": POSICAO_REAL[:-1] + "2"},  # a vez do adversário
        {"marcadas": ["25"]},  # lugar que não existe
        {"marcadas": ["m", "m"]},  # repetidas
    ],
)
def test_a_posicao_estragada_e_recusada(motor, estrago):
    with pytest.raises(posicao_mod.PosicaoInvalida):
        posicao_mod.conferir("fen", {**_publicada(motor), **estrago}, co_modalidade="tradicional")


def test_a_vez_de_quem_resolve_no_gamao_e_a_pessoa():
    assert posicao_mod.vez_de_quem_resolve({"jogo": "gamao", "fen": POSICAO_REAL}) == 1


# ═══════════════════════════════════════════════════════════════════════════
# 4. Um candidato de verdade
# ═══════════════════════════════════════════════════════════════════════════


@pytest.fixture(scope="module")
def candidato(motor):
    achados = cg.candidatos_do_gamao(
        date(2026, 12, 20),
        receita=RECEITAS["gamao_comer"],
        co_personagem="pita",
        quantos=1,
        tentativas_por_candidato=6,
        motor=motor,
        regras=REGRAS_DE_TESTE,
        candidatas=20,
        avisar=lambda _linha: None,
    )
    assert achados, "nenhuma das 6 posições do dia calibrou"
    return achados[0]


def test_o_candidato_e_coerente(motor, candidato):
    """A posição publicada passa na conferência; a chegada é a dos parâmetros; o
    tamanho do gabarito bate com o JSON; a régua tem os três, o Tex cumprindo."""
    posicao_mod.conferir("fen", candidato.js_posicao_inicial, co_modalidade="tradicional")
    assert candidato.js_chegada == RECEITAS["gamao_comer"].montar(candidato.parametros)
    assert candidato.nu_lances_solucao == len(candidato.js_solucao["lances"])
    assert 0 <= candidato.nu_semente <= 0x7FFFFFFF
    regua = dict((p, (n, r)) for p, n, r in candidato.regua_da_calibracao)
    assert set(regua) == {"cacau", "pita", "tex"}
    assert regua["tex"] == (6, 6)
    assert regua["cacau"][1] * 1000 // 6 <= REGRAS_DE_TESTE["faixas_milesimos"]["cacau"][1]
    assert candidato.js_objetivo["personagem"] == "pita"
    # A fita alterna a partir da pessoa, e o lance-chave é dela.
    sinais = [l["jogador"] for l in candidato.js_solucao["lances"]]
    assert sinais == [1 if i % 2 == 0 else -1 for i in range(len(sinais))]
    assert sinais[candidato.js_solucao["lance_chave"] - 1] == 1


def test_a_rolada_do_gabarito_e_a_da_semente(motor, candidato):
    """Cada vez guarda os dados que a semente publicada dá àquela vez: é o que o
    app rola e o que o juiz confere."""
    for i, lance in enumerate(candidato.js_solucao["lances"]):
        assert lance["dados"] == motor.rolar(modalidade="tradicional", semente=candidato.nu_semente, numero=i)


def test_a_mesma_entrada_da_o_mesmo_candidato(motor, candidato):
    """Duas execuções do job no mesmo dia geram a mesma fila."""
    de_novo = cg.candidatos_do_gamao(
        date(2026, 12, 20),
        receita=RECEITAS["gamao_comer"],
        co_personagem="pita",
        quantos=1,
        tentativas_por_candidato=6,
        motor=motor,
        regras=REGRAS_DE_TESTE,
        candidatas=20,
        avisar=lambda _linha: None,
    )[0]
    assert (de_novo.js_posicao_inicial, de_novo.nu_semente, de_novo.js_solucao, de_novo.regua_da_calibracao) == (
        candidato.js_posicao_inicial,
        candidato.nu_semente,
        candidato.js_solucao,
        candidato.regua_da_calibracao,
    )


# ═══════════════════════════════════════════════════════════════════════════
# 5. O dia inteiro, com o banco falso
# ═══════════════════════════════════════════════════════════════════════════


def _sessao() -> FakeSessaoSQL:
    return FakeSessaoSQL(
        respostas={
            "INSERT INTO desafio.tb001_desafio": [{"id_desafio": "d"}],
            "INSERT INTO desafio.tb002_medicao_regua": [{"id_medicao": "m"}],
            "INSERT INTO desafio.tb003_feito_desafio": [{"id_feito_desafio": "f"}],
            "INSERT INTO desafio_dia.tb001_desafio_dia": [{"id_desafio_dia": "dd"}],
        }
    )


@pytest.mark.asyncio
async def test_o_dia_do_gamao_grava_a_regua_da_calibracao(candidato):
    """A régua que vai ao banco é a da calibração (Cacau, Pita e Tex, com as
    execuções dela), com o carimbo do motor do gamão; e a bancada comum (prova
    de término e régua de novo) nunca é montada."""
    sessao = _sessao()

    def bancada_proibida(_candidato):
        raise AssertionError("o gamão não passa pela bancada comum")

    resposta = await principal_mod.cobrir_um_dia(
        sessao,
        RepositorioDoJob(sessao),
        dt_dia=date(2026, 12, 20),
        relatorio=principal_mod.Relatorio(),
        gerar=lambda *_a, **_k: [candidato],
        bancada_de=bancada_proibida,
        pedido=sequencia_mod.PedidoDoDia("gamao_comer"),
    )
    assert resposta is None
    reguas = [p for sql, p in sessao.executadas if "INSERT INTO desafio.tb002_medicao_regua" in sql]
    assert sorted((p["co_personagem"], p["nu_execucoes"], p["nu_resolveu"]) for p in reguas) == sorted(
        candidato.regua_da_calibracao
    )
    assert {p["co_versao_motor"] for p in reguas} == {gerador_mod.versao_do_motor_de("gamao")}
    desafio = next(p for sql, p in sessao.executadas if "INSERT INTO desafio.tb001_desafio" in sql)
    assert desafio["nu_semente"] == candidato.nu_semente
    assert desafio["co_jogo"] == "gamao"
    # Nasce aprovado, como nos outros jogos (T058, §8zzzz110).
    assert desafio["co_curadoria"] == "aprovado"


def test_nenhum_jogo_nasce_candidato():
    """Um dia de `candidato` fica SEM desafio no app: a API só serve `aprovado`.

    Vale para qualquer jogo, inclusive o próximo: a linha montada é aprovada sem
    olhar o jogo, e o código não traz nenhuma outra escrita do estado.
    """
    import ast
    import inspect

    from job import gravacao

    arvore = ast.parse(inspect.getsource(gravacao.montar_linha))
    (estado,) = [
        no.value for no in ast.walk(arvore) if isinstance(no, ast.keyword) and no.arg == "co_curadoria"
    ]
    # Um literal, e não uma condição por jogo.
    assert isinstance(estado, ast.Constant) and estado.value == "aprovado"


# ═══════════════════════════════════════════════════════════════════════════
# 6. A auditoria
# ═══════════════════════════════════════════════════════════════════════════


def test_a_auditoria_le_a_jogada_do_gamao_e_a_semente():
    assert "jogo_gamao.vw002_jogada" in auditoria_mod.SQL_FITA
    assert "g.co_movimentos" in auditoria_mod.SQL_FITA
    assert "d.nu_semente" in auditoria_mod.SQL_PENDENTES


def test_a_auditoria_confere_um_vetor_do_juiz_do_gamao(motor):
    """Um vetor que cumpre, passado pela auditoria como se viesse do log: ela
    precisa da semente, e sem ela o juiz recusaria julgar."""
    vetores = json.loads((RAIZ / "contratos" / "vetores-juiz-gamao.json").read_text("utf-8"))["vetores"]
    vetor = next(v for v in vetores if v["id"] == "gamao_comer-cumpre")
    linha = {
        "id_desafio": "d",
        "co_jogo": "gamao",
        "co_modalidade": vetor["co_modalidade"],
        "js_posicao_inicial": vetor["js_posicao_inicial"],
        "js_chegada": vetor["js_chegada"],
        "nu_semente": vetor["nu_semente"],
        "nu_lance_cumpre_desafio": vetor["esperado"]["nu_lance_cumpre_desafio"],
    }
    fita = [{"n": l["n"], "jogador": l["jogador"], "lance": l["lance"]} for l in vetor["lances"]]
    veredito = auditoria_mod.auditar(linha=linha, fita=fita)
    assert veredito.co_auditoria == auditoria_mod.CONFERE, veredito
