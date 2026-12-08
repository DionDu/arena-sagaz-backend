"""A modalidade-sonda atravessa o jogador do gamão (spec 014, T045; R-19, SC-017).

A sonda é uma modalidade de MENTIRA (`tests/dados/contrato_sonda_gamao.json`,
cópia do contrato de teste do laboratório, T018): o gamão com a reta final de
**5** triângulos e **sem o Tex**. Aqui ela entra pelo mesmo `contrato_gamao` e
pelo mesmo `JogadorGamao` da modalidade de verdade (o parâmetro `contrato`), e
joga uma partida inteira pelo executável. Se fazê-la passar exigisse uma linha de
produção que a citasse, seria o defeito que ela existe para achar: o conserto é
na produção, nunca na sonda.

⚠️ O caso que joga PULA com motivo sem o executável compilado
(`scripts/compilar_motor_gamao.py`), como os do jogador.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from motores.gamao import contrato_gamao as cg
from motores.gamao import jogador_gamao as jg
from motores.nucleo.papeis import NivelDeMotor

RAIZ = Path(__file__).resolve().parents[2]
CONTRATO_DA_SONDA = RAIZ / "tests" / "dados" / "contrato_sonda_gamao.json"

#: O nome da modalidade de mentira, lido do PRÓPRIO contrato de teste (a única
#: que ele declara), e não escrito aqui.
SONDA = next(iter(json.loads(CONTRATO_DA_SONDA.read_text("utf-8"))["por_modalidade"]))

#: A cópia do laboratório, quando os repositórios moram lado a lado.
NO_LABORATORIO = (
    RAIZ.parent / "ia" / "jogos" / "jogo_gamao" / "motor_rust" / "tests" / "dados" / "contrato_sonda_gamao.json"
)

#: Um freio para a partida (uma de gamão tem dezenas de vezes, não milhares).
LIMITE_DE_VEZES = 2_000


def semente_da_vez(mestra: int, ordem: int) -> int:
    """A fórmula do contrato (a mesma do app): ordem a partir de 1."""
    return (mestra + ordem * 2654435761) & 0x7FFFFFFF


@pytest.mark.skipif(not NO_LABORATORIO.is_file(), reason="o laboratorio nao esta ao lado")
def test_a_copia_e_a_do_laboratorio():
    assert CONTRATO_DA_SONDA.read_bytes() == NO_LABORATORIO.read_bytes()


def _primeiros_destinos(motor: jg.JogadorGamao, posicao: str, dados: list[int]) -> list[str]:
    """A vez do lado "de mão": um movimento de cada vez, sempre o 1º destino que a
    operação `movimentos` oferece, até a vez ficar completa (ou não ter jogada)."""
    feitos: list[str] = []
    while True:
        resposta = motor.movimentos(modalidade=SONDA, posicao=posicao, dados=dados, feitos=feitos)
        if resposta["completa"] or resposta["sem_jogada"]:
            return feitos
        # `destinos` é {origem: [{"para": ..., "dados": [...]}, ...]}; a 1ª origem
        # com algum destino.
        origem, lista = next((o, l) for o, l in resposta["destinos"].items() if l)
        feitos.append(f"{origem}-{lista[0]['para']}")


def test_a_sonda_entra_pelo_mesmo_contrato_e_perde_o_tex():
    assert cg.modalidades_declaradas(CONTRATO_DA_SONDA) == (SONDA,)
    assert cg.niveis_disponiveis(SONDA, CONTRATO_DA_SONDA) == (NivelDeMotor.CACAU, NivelDeMotor.PITA)
    with pytest.raises(cg.ContratoGamaoInvalido, match="'tex'"):
        cg.parametros_do_nivel(SONDA, NivelDeMotor.TEX, CONTRATO_DA_SONDA)
    # A reta final é dado: 5 na sonda, e não o 6 de sempre.
    assert cg.tamanho_da_reta_final(SONDA, CONTRATO_DA_SONDA) == 5


def test_uma_partida_inteira_da_sonda_pelo_executavel():
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")

    mestra = 20_261_208
    # O MESMO jogador da produção: abre com `--contrato` apontando para a sonda,
    # e as três travas valem (o SHA-256 que ele anuncia é o dos bytes da sonda).
    with jg.JogadorGamao(contrato=CONTRATO_DA_SONDA) as motor:
        assert motor.abertura["modalidades"] == [SONDA]
        assert motor.abertura["sha256_do_contrato"] == cg.sha256_do_contrato(CONTRATO_DA_SONDA)
        with pytest.raises(jg.MotorGamaoRecusou) as erro:
            motor.pedir_ok(
                "buscar", SONDA, posicao=cg.posicao_inicial(SONDA, CONTRATO_DA_SONDA), dados=[6, 5], nivel="tex", semente=1
            )
        assert erro.value.codigo == "nivel_desconhecido"

        abertura = motor.rolar_abertura(modalidade=SONDA, semente=mestra)
        # O texto da posição termina na vez (`/1` ou `/2`): quem ganhou a abertura.
        posicao = cg.posicao_inicial(SONDA, CONTRATO_DA_SONDA)[:-1] + str(abertura["comeca"])
        dados = abertura["dados"]
        proxima = abertura["proxima_rolada"]
        # ⚠️ Os DOIS lados não podem ser personagens: os pesos da avaliação da
        # sonda são zero, menos o da corrida (ela prova que a modalidade é dado,
        # e não joga bem), e Cacau contra Pita na sonda se come por milhares de
        # vezes (medido em 08/12/2026: de 373 a 5.074; no tradicional, de 46 a
        # 132). Como no teste da sonda do laboratório (`tests/sonda.rs`), o
        # jogador 1 anda o 1º destino legal, passo a passo pela operação
        # `movimentos` (a da tela), e o 2 é a Cacau e a Pita, alternadas.
        niveis = (NivelDeMotor.CACAU, NivelDeMotor.PITA)
        vezes = 0
        padroes = set()
        while True:
            vezes += 1
            assert vezes < LIMITE_DE_VEZES, f"a partida da sonda nao terminou: {posicao}"
            if posicao.endswith("1"):
                movimentos = _primeiros_destinos(motor, posicao, dados)
            else:
                movimentos = motor.buscar(
                    modalidade=SONDA, posicao=posicao, dados=dados, nivel=niveis[vezes % 2],
                    semente=semente_da_vez(mestra, vezes),
                )["movimentos"]
            # A escrita padrão de cada vez também atravessa a sonda.
            padroes.add(motor.padrao(modalidade=SONDA, posicao=posicao, dados=dados, movimentos=movimentos)["gnubg_id"])
            aplicada = motor.aplicar(modalidade=SONDA, posicao=posicao, movimentos=movimentos)
            posicao = aplicada["posicao"]
            if aplicada["fatos"]["fim"] is not None:
                vencedor = aplicada["fatos"]["fim"]["vencedor"]
                break
            dados = motor.rolar(modalidade=SONDA, semente=mestra, numero=proxima)
            proxima += 1

        assert vencedor in (1, 2)
        assert vezes > 20, f"uma partida de gamão tem dezenas de vezes: {vezes}"
        # Cada vez teve uma situação diferente (o ID muda a cada vez).
        assert len(padroes) > 20
        assert motor.estado(modalidade=SONDA, posicao=posicao)["fim"]["vencedor"] == vencedor
