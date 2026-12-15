"""T053 (spec 014) - o desafio do gamão na curadoria.

O que se confere:

1. **A leitura da posição** (o desenho dela está em
   `test_desenho_gamao_no_painel.py`, T085).
2. **O gabarito**, um tabuleiro por vez e a lista recolhida, reproduzido pelo executável: os dados que a
   semente dá, a posição depois de cada vez e o juiz confirmando a meta na vez
   marcada; e o que acontece quando algo diverge, ou quando o executável não está
   na máquina (o Railway).
3. **A aprovação adiada** (`DECISOES-do-dono.md` §8zzzz101 item 2): sem botão de
   aprovar para o gamão, e as duas consultas de aprovar o deixam de fora.

⚠️ Os casos que reproduzem pulam com motivo sem o executável compilado.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest

from api.desafios.painel import desenho, gabarito_gamao, pagina
from api.desafios.painel import repositorio as repo_painel
from api.desafios.painel.repositorio import DesafioNoPainel, MedicaoNoPainel
from job import gerador_gamao
from job.tipos_de_desafio import RECEITAS
from motores.gamao import contrato_gamao
from motores.gamao import jogador_gamao as jg

POSICAO = "-2,0,0,0,0,5,0,4,0,0,1,-3,3,0,-1,-1,-2,0,-4,0,-2,0,0,1/1,0/0,0/1"


@pytest.fixture(scope="module")
def motor():
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")
    with jg.JogadorGamao() as m:
        yield m


@pytest.fixture(scope="module")
def candidato(motor):
    """Um desafio de verdade, gerado pelo job com menos repetições."""
    regras = {**contrato_gamao.regras_do_desafio(), "sequencias": 6}
    return gerador_gamao.candidatos_do_gamao(
        date(2026, 12, 20),
        receita=RECEITAS["gamao_comer"],
        co_personagem="pita",
        quantos=1,
        tentativas_por_candidato=6,
        motor=motor,
        regras=regras,
        candidatas=20,
        avisar=lambda _linha: None,
    )[0]


def _no_painel(candidato, *, co_curadoria: str = "candidato") -> DesafioNoPainel:
    """O candidato como a curadoria o lê do banco."""
    return DesafioNoPainel(
        id_desafio=uuid4(),
        co_jogo="gamao",
        co_modalidade="tradicional",
        co_variante="tradicional",
        co_formato_posicao="fen",
        js_posicao_inicial=candidato.js_posicao_inicial,
        co_tipo_desafio="gamao_comer",
        no_tipo_desafio="Comer pedras",
        co_chave_objetivo="desafioObjetivoGamaoComer",
        js_objetivo=candidato.js_objetivo,
        js_solucao=candidato.js_solucao,
        nu_lances_solucao=candidato.nu_lances_solucao,
        co_personagem=candidato.co_personagem,
        nu_semente=candidato.nu_semente,
        co_curadoria=co_curadoria,
        de_motivo_descarte=None,
        ic_reprise=False,
        id_desafio_origem=None,
        dh_geracao=datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc),
        dt_dia=date(2026, 12, 30),
        medicoes=tuple(
            MedicaoNoPainel(p, n, r, "perfil-teste", "gamao-rust-teste") for p, n, r in candidato.regua_da_calibracao
        ),
        js_chegada=candidato.js_chegada,
    )


# ═══════════════════════════════════════════════════════════════════════════
# 1. A leitura da posição
# ═══════════════════════════════════════════════════════════════════════════


def test_a_leitura_do_texto():
    lido = gabarito_gamao.lugares_do_texto(POSICAO)
    assert lido["suas"][:2] == [(6, 5), (8, 4)]
    assert lido["meio"] == (1, 0) and lido["fora"] == (0, 0) and lido["vez"] == "1"
    assert gabarito_gamao.lugares_do_texto("torto") == {}


# ═══════════════════════════════════════════════════════════════════════════
# 2. O gabarito reproduzido
# ═══════════════════════════════════════════════════════════════════════════


def _reproduzir(candidato, motor, **troca):
    dados = {
        "js_posicao_inicial": candidato.js_posicao_inicial,
        "js_solucao": candidato.js_solucao,
        "js_chegada": candidato.js_chegada,
        "nu_semente": candidato.nu_semente,
        "co_modalidade": "tradicional",
        "motor": motor,
    }
    dados.update(troca)
    return gabarito_gamao.reproduzir(**dados)


def test_o_gabarito_do_job_e_reproduzido(motor, candidato):
    resultado = _reproduzir(candidato, motor)
    assert resultado.estado == gabarito_gamao.REPRODUZIDO, resultado.detalhe
    assert [v.n for v in resultado.vezes] == list(range(1, len(resultado.vezes) + 1))
    assert sum(v.chave for v in resultado.vezes) == 1


def test_outra_semente_diverge_nos_dados(motor, candidato):
    resultado = _reproduzir(candidato, motor, nu_semente=candidato.nu_semente ^ 1)
    assert resultado.estado == gabarito_gamao.DIVERGIU
    assert "vez 1" in resultado.detalhe


def test_uma_posicao_gravada_errada_diverge(motor, candidato):
    solucao = {**candidato.js_solucao, "posicoes": [dict(p) for p in candidato.js_solucao["posicoes"]]}
    solucao["posicoes"][0]["fen"] = POSICAO
    resultado = _reproduzir(candidato, motor, js_solucao=solucao)
    assert resultado.estado == gabarito_gamao.DIVERGIU
    assert "outra posição" in resultado.detalhe


def test_sem_executavel_a_lista_e_a_gravada(monkeypatch, candidato):
    """O Railway: a imagem da API não tem o motor, e a curadoria diz isso."""

    def sem_motor():
        raise jg.MotorDartIndisponivel("não está nesta máquina")

    monkeypatch.setattr(jg, "jogador_compartilhado", sem_motor)
    resultado = _reproduzir(candidato, None)
    assert resultado.estado == gabarito_gamao.SEM_EXECUTAVEL
    assert len(resultado.vezes) == candidato.nu_lances_solucao


def test_o_cartao_mostra_P_J_a_lista_e_nao_oferece_aprovar(motor, candidato):
    item = _no_painel(candidato)
    cartao = pagina._cartao_do_desafio(
        item, dt_hoje=date(2026, 12, 9), dt_sugerida=date(2026, 12, 30), dt_fim_janela_baixada=date(2026, 12, 12)
    )
    assert "P e J" in cartao and '<svg class="gamao"' in cartao
    assert pagina.LEGENDA_DO_GAMAO in cartao
    assert "a aprovacao deste jogo espera o tabuleiro desenhado" in cartao.lower()
    assert "/aprovar\"" not in cartao
    fita = pagina._fita_da_solucao(item)
    assert "reproduzido pelo executavel" in fita
    assert "gabarito-gamao" in fita
    # Um tabuleiro por vez e a posição final, com o objetivo marcado num deles.
    assert fita.count('<svg class="gamao"') == candidato.nu_lances_solucao + 1
    assert fita.count("objetivo</figcaption>") == 1


def test_as_marcadas_seguem_o_motor_vez_a_vez(motor):
    """No "escapar", a estrela anda com a pedra: quem diz para onde é o executável."""
    inicio = "-2,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,1,1/0,0/0,0/1"
    semente = 11
    posicao, marcadas, lances, posicoes = inicio, ["24"], [], []
    for n in range(2):
        dados = motor.rolar(modalidade="tradicional", semente=semente, numero=n)
        busca = motor.jogadas(modalidade="tradicional", posicao=posicao, dados=dados)
        # A jogada que mexe na pedra marcada, se houver; senão a primeira.
        escolhida = next(
            (j for j in busca if any(m.startswith(marcadas[0] + "-") for m in j["movimentos"])), busca[0]
        )["movimentos"]
        lances.append({"n": n + 1, "jogador": 1 if n == 0 else -1, "lance": ",".join(escolhida), "dados": dados})
        aplicada = motor.aplicar(modalidade="tradicional", posicao=posicao, movimentos=escolhida, marcadas=marcadas)
        posicao, marcadas = aplicada["posicao"], aplicada["marcadas"]
        posicoes.append({"n": n + 1, "fen": posicao})
    resultado = gabarito_gamao.reproduzir(
        js_posicao_inicial={"jogo": "gamao", "fen": inicio, "marcadas": ["24"]},
        js_solucao={"lances": lances, "posicoes": posicoes, "lance_chave": 1},
        js_chegada={},
        nu_semente=semente,
        co_modalidade="tradicional",
        motor=motor,
    )
    # O juiz não tem meta para julgar aqui; o que importa é o caminho da marcada.
    assert resultado.vezes[0].marcadas == ("24",)
    assert resultado.vezes[1].marcadas is not None and resultado.vezes[1].marcadas != ("24",)


# ═══════════════════════════════════════════════════════════════════════════
# 3. A aprovação adiada, no banco
# ═══════════════════════════════════════════════════════════════════════════


def test_as_duas_aprovacoes_deixam_o_gamao_de_fora():
    assert repo_painel.JOGOS_COM_APROVACAO_ADIADA == ("gamao",)
    for sql in (repo_painel._SQL_APROVAR, repo_painel._SQL_APROVAR_CANDIDATOS):
        assert "AND co_jogo NOT IN ('gamao')" in sql
