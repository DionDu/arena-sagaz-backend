"""T051 (spec 014) - a calibração do desafio do gamão (research R-30).

Os testes conferem a MÁQUINA (a peneira, as 60 partidas, a apuração, o ajuste, a
sequência publicada e o gabarito), com sementes fixas e poucas sequências. A
calibração com as faixas reais do contrato é uma MEDIÇÃO, e não um teste: o
resultado dela (08/12/2026) está na R-30 do `research.md` da spec 014.

⚠️ Os casos que jogam pulam com motivo sem o executável compilado
(`scripts/compilar_motor_gamao.py`); os de lógica pura (a peneira, a apuração e o
ajuste) nunca pulam.
"""

from __future__ import annotations

import dataclasses
import json

import pytest

from job import calibracao_gamao as c
from motores.gamao import contrato_gamao as cg
from motores.gamao import jogador_gamao as jg
from motores.juiz import julgar_desafio
from motores.nucleo.medidor_por_fita import CUMPRIU, NAO_CUMPRIU
from motores.nucleo.papeis import NivelDeMotor

MODALIDADE = cg.modalidades_declaradas()[0]
RETA = cg.tamanho_da_reta_final(MODALIDADE)


def _texto(j1: dict[int, int], j2: dict[int, int], meio=(0, 0), vez: int = 1) -> str:
    """O texto canônico de uma posição (J1 positivo, J2 negativo, por triângulo)."""
    casas = [0] * 24
    for t, n in j1.items():
        casas[t - 1] += n
    for t, n in j2.items():
        casas[t - 1] -= n
    fora1 = 15 - sum(j1.values()) - meio[0]
    fora2 = 15 - sum(j2.values()) - meio[1]
    return f"{','.join(map(str, casas))}/{meio[0]},{meio[1]}/{fora1},{fora2}/{vez}"


J2_INICIAL = {1: 2, 12: 5, 17: 3, 19: 5}
J1_INICIAL = {6: 5, 8: 3, 13: 5, 24: 2}


@pytest.fixture(scope="module")
def motor():
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")
    with jg.JogadorGamao() as m:
        yield m


# ═══════════════════════════════════════════════════════════════════════════
# A semente, a leitura e a peneira (nunca pulam)
# ═══════════════════════════════════════════════════════════════════════════


def test_a_semente_da_vez_e_a_formula_do_contrato():
    """`ordem = 1` na 1ª vez: o índice 0 usa a ordem 1 (o texto do contrato)."""
    assert "ordem = 1 na 1a vez" in json.loads(cg.CAMINHO_DO_CONTRATO.read_text("utf-8"))["formula_da_semente"]
    assert c.semente_da_vez(100, 0) == (100 + 2654435761) & 0x7FFFFFFF
    assert c.semente_da_vez(100, 4) == (100 + 5 * 2654435761) & 0x7FFFFFFF


def test_a_leitura_do_texto():
    lido = c.TabuleiroLido.do_texto(_texto({6: 5}, {19: 2}, meio=(1, 0)))
    assert (lido.do_j1(6), lido.do_j2(19), lido.do_j1(19), lido.meio, lido.fora, lido.vez) == (
        5, 2, 0, (1, 0), (9, 13), 1,
    )


def test_a_peneira_so_aceita_a_vez_da_pessoa():
    for tipo in c.MEDIDA_DO_TIPO:
        assert c.peneirar(tipo, _texto(J1_INICIAL, J2_INICIAL, vez=2), RETA) is None


def test_a_peneira_do_comer():
    # Uma pedra sozinha do adversário no 10, ao alcance das do 13.
    com_alvo = c.peneirar("gamao_comer", _texto(J1_INICIAL, {**J2_INICIAL, 12: 4, 10: 1}), RETA)
    assert com_alvo is not None and (com_alvo.p_inicial, com_alvo.p_minimo, com_alvo.p_maximo) == (1, 1, 15)
    # Na montagem inicial o adversário não tem pedra sozinha.
    assert c.peneirar("gamao_comer", _texto(J1_INICIAL, J2_INICIAL), RETA) is None


def test_a_peneira_do_trancar():
    perto = {1: 1, 3: 2, 5: 2, 7: 3, 8: 2, 9: 2, 13: 3}
    achada = c.peneirar("gamao_trancar", _texto(perto, J2_INICIAL), RETA)
    # Duas pilhas na reta (3 e 5): P começa em 3, e vai até o tamanho da reta.
    assert achada is not None and (achada.p_inicial, achada.p_minimo, achada.p_maximo) == (3, 3, RETA)
    # A montagem inicial (uma pilha só na reta, no 6) não está "quase pronta".
    assert c.peneirar("gamao_trancar", _texto(J1_INICIAL, J2_INICIAL), RETA) is None


def test_a_peneira_do_tirar():
    todas_na_reta = {1: 2, 2: 2, 3: 3, 4: 3, 5: 2, 6: 3}
    achada = c.peneirar("gamao_tirar", _texto(todas_na_reta, J2_INICIAL), RETA)
    assert achada is not None and achada.p_maximo == 15
    # Uma pedra fora da reta final: ainda não se tira.
    assert c.peneirar("gamao_tirar", _texto({**todas_na_reta, 6: 2, 8: 1}, J2_INICIAL), RETA) is None


def test_a_peneira_do_escapar_marca_as_expostas():
    achada = c.peneirar("gamao_escapar", _texto({6: 5, 8: 3, 13: 5, 22: 1}, J2_INICIAL, meio=(1, 0)), RETA)
    assert achada is not None and achada.marcadas == ("22", "m")
    # P é o número de marcadas, e não anda.
    assert (achada.p_inicial, achada.p_minimo, achada.p_maximo) == (2, 2, 2)
    assert achada.js_posicao_inicial()["marcadas"] == ["22", "m"]
    # Três expostas: não serve (no máximo duas marcadas).
    assert c.peneirar("gamao_escapar", _texto({6: 4, 8: 3, 13: 5, 22: 1, 20: 1, 18: 1}, J2_INICIAL), RETA) is None


def test_a_peneira_da_pilha_passa_da_maior_que_existe():
    achada = c.peneirar("gamao_pilha", _texto({4: 3, 6: 4, 8: 4, 13: 4}, J2_INICIAL), RETA)
    assert achada is not None and achada.p_minimo == 6
    # Com uma pilha de 5 na posição, não serve (a montagem inicial já a tem).
    assert c.peneirar("gamao_pilha", _texto(J1_INICIAL, J2_INICIAL), RETA) is None


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValueError, match="desconhecido"):
        c.peneirar("gamao_voar", _texto(J1_INICIAL, J2_INICIAL), RETA)


# ═══════════════════════════════════════════════════════════════════════════
# A apuração e o ajuste (nunca pulam)
# ═══════════════════════════════════════════════════════════════════════════

FAIXAS = {"cacau": [0, 350], "pita": [450, 750], "tex": [850, 1000]}
REGRAS = {"j_minimo": 2, "j_maximo": 8}


def _medicao(tex: bool, cacau: int | None = None, n: int = 20) -> c.MedicaoDaSequencia:
    """Uma sequência medida sintética: o Tex cumpriu ou não, e a Cacau com
    [cacau] acertos de [n] (sem repetições quando o Tex não cumpriu)."""
    repeticoes = {} if cacau is None else {"cacau": tuple(c.Tentativa(i < cacau, (), 1) for i in range(n))}
    return c.MedicaoDaSequencia(7, c.Tentativa(tex, (), 1), repeticoes)


@pytest.mark.parametrize(
    "tex,cacau,boa",
    [
        (True, 0, True),
        (True, 7, True),     # 350: o teto da Cacau, incluído
        (True, 8, False),    # 400: a Cacau acerta demais
        (True, 20, False),
        (False, None, False),  # o Tex não cumpre: nunca é boa
    ],
)
def test_a_sequencia_boa(tex, cacau, boa):
    """§8zzzz105: o Tex cumpre e a Cacau acerta até 35% na mesma sequência."""
    assert c.e_boa(_medicao(tex, cacau), FAIXAS) is boa


def test_a_taxa_do_tex_e_tudo_ou_nada():
    assert _medicao(True, 3).taxa_milesimos("tex") == 1000
    assert _medicao(False).taxa_milesimos("tex") == 0
    assert _medicao(True, 3).taxa_milesimos("cacau") == 150


@pytest.mark.parametrize(
    "tex_cumpriu,testadas,veredito",
    [
        (0, 60, c.DIFICIL_DEMAIS),
        (14, 60, c.DIFICIL_DEMAIS),   # 233 milésimos: abaixo de 250
        (15, 60, c.FACIL_DEMAIS),     # 250: o Tex cumpre bastante, a Cacau também
        (60, 60, c.FACIL_DEMAIS),
    ],
)
def test_sem_sequencia_boa_o_veredito_vem_do_tex(tex_cumpriu, testadas, veredito):
    assert c.Busca(None, testadas, tex_cumpriu).veredito() == veredito


def test_com_sequencia_boa_esta_calibrado():
    assert c.Busca(_medicao(True, 2), 9, 3).veredito() == c.CALIBRADO


def test_as_faixas_do_contrato_sao_as_da_spec():
    """D-22: Cacau ≤ 35%, Pita de 45% a 75%, Tex ≥ 85%, e 20. Desde a §8zzzz105
    os mesmos números têm o sentido novo: o teto da Cacau na sequência publicada,
    o Tex cumprindo, a Pita só registrada, e 20 repetições na mesma sequência."""
    regras = cg.regras_do_desafio()
    assert regras["faixas_milesimos"] == FAIXAS and regras["sequencias"] == 20
    assert (regras["j_minimo"], regras["j_maximo"]) == (2, 8)


def _posicao(p_minimo=1, p_maximo=15, tipo="gamao_comer") -> c.PosicaoDoDesafio:
    return c.PosicaoDoDesafio(tipo, "x", (), p_minimo, p_minimo, p_maximo)


def test_facil_demais_sobe_p_e_no_teto_desce_j():
    assert c.ajustar(c.Proposta(3, 5), c.FACIL_DEMAIS, _posicao(), REGRAS, set()) == c.Proposta(4, 5)
    assert c.ajustar(c.Proposta(15, 5), c.FACIL_DEMAIS, _posicao(), REGRAS, set()) == c.Proposta(15, 4)
    assert c.ajustar(c.Proposta(15, 2), c.FACIL_DEMAIS, _posicao(), REGRAS, set()) is None


def test_dificil_demais_desce_p_e_no_piso_sobe_j():
    assert c.ajustar(c.Proposta(3, 5), c.DIFICIL_DEMAIS, _posicao(), REGRAS, set()) == c.Proposta(2, 5)
    assert c.ajustar(c.Proposta(1, 5), c.DIFICIL_DEMAIS, _posicao(), REGRAS, set()) == c.Proposta(1, 6)
    assert c.ajustar(c.Proposta(1, 8), c.DIFICIL_DEMAIS, _posicao(), REGRAS, set()) is None


def test_o_escapar_so_ajusta_j():
    escapar = _posicao(2, 2, "gamao_escapar")
    assert c.ajustar(c.Proposta(2, 5), c.FACIL_DEMAIS, escapar, REGRAS, set()) == c.Proposta(2, 4)
    assert c.ajustar(c.Proposta(2, 5), c.DIFICIL_DEMAIS, escapar, REGRAS, set()) == c.Proposta(2, 6)


def test_a_proposta_ja_medida_nao_volta():
    """Sem isto, P subiria e desceria entre as mesmas duas até o máximo."""
    tentadas = {c.Proposta(4, 5)}
    assert c.ajustar(c.Proposta(3, 5), c.FACIL_DEMAIS, _posicao(), REGRAS, tentadas) == c.Proposta(3, 4)
    tentadas.add(c.Proposta(3, 4))
    assert c.ajustar(c.Proposta(3, 5), c.FACIL_DEMAIS, _posicao(), REGRAS, tentadas) is None


def test_as_sementes_da_medicao():
    sementes = c.sementes_da_medicao(42, 20)
    assert sementes == c.sementes_da_medicao(42, 20) != c.sementes_da_medicao(43, 20)
    assert len(set(sementes)) == 20 and all(1 <= s < 2**31 for s in sementes)


# ═══════════════════════════════════════════════════════════════════════════
# A máquina pelo executável (pula só sem ele)
# ═══════════════════════════════════════════════════════════════════════════


def test_a_posicao_gerada_serve_e_e_reproduzivel(motor):
    for tipo in c.MEDIDA_DO_TIPO:
        achada = next(
            p for s in range(1, 20) if (p := c.gerar_posicao(motor, tipo=tipo, modalidade=MODALIDADE, semente=s))
        )
        assert achada.tipo == tipo and achada.texto.endswith("/1")
        # A peneira dá a mesma posição; o GNU Backgammon ID vem do motor (T052),
        # e a peneira, que só lê o texto, não o escreve.
        assert dataclasses.replace(c.peneirar(tipo, achada.texto, RETA), gnubg_id=achada.gnubg_id) == achada
        assert achada.gnubg_id == motor.padrao(modalidade=MODALIDADE, posicao=achada.texto)["gnubg_id"]
    # A mesma semente, a mesma posição.
    a = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=3)
    assert a == c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=3)


def _julgar(tentativa: c.Tentativa, posicao: c.PosicaoDoDesafio, proposta: c.Proposta, semente: int):
    """O veredito do juiz do servidor sobre a fita de uma tentativa."""
    chegada = {
        "versao": 1,
        "janela": {"tipo": "lances_do_jogador", "n": proposta.j},
        "clausulas": [{"tipo": "medida", "chave": c.MEDIDA_DO_TIPO[posicao.tipo],
                       "comparador": "maior_ou_igual", "valor": proposta.p}],
    }
    return julgar_desafio(
        co_jogo="gamao",
        js_posicao_inicial=posicao.js_posicao_inicial(),
        js_chegada=chegada,
        fita=[{"n": i + 1, "jogador": 1 if i % 2 == 0 else -1, "lance": l} for i, l in enumerate(tentativa.lances)],
        co_modalidade=MODALIDADE,
        nu_semente=semente,
    )


def test_cada_tentativa_tem_o_veredito_do_juiz(motor):
    """A medição e o juiz concordam: a tentativa que a calibração diz cumprida o
    juiz diz cumprida, na mesma vez; a que não cumpriu, ele diz que não."""
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    vistos = set()
    for p in (1, 3):
        proposta = c.Proposta(p, 3)
        for s in c.sementes_da_medicao(5, 6):
            t = c.jogar_tentativa(
                motor, posicao, proposta,
                modalidade=MODALIDADE, pessoa=NivelDeMotor.PITA, adversario=NivelDeMotor.TEX, semente=s,
            )
            julgamento = _julgar(t, posicao, proposta, s)
            assert julgamento.veredito == (CUMPRIU if t.cumpriu else NAO_CUMPRIU)
            if t.cumpriu:
                assert julgamento.nu_lance_cumpre_desafio == len(t.lances)
                assert t.vezes_da_pessoa == (len(t.lances) + 1) // 2 <= proposta.j
            vistos.add(t.cumpriu)
    assert vistos == {True, False}, "a amostra tem de ter os dois vereditos"


def test_a_semente_das_escolhas_muda_so_a_pessoa(motor):
    """A medição por sequência (09/12/2026): a MESMA sequência de dados, com a
    Cacau errando de jeitos diferentes.

    - sem o parâmetro, ou com ele igual à semente dos dados, nada muda;
    - com outra semente, a fita continua julgável com os dados do desafio (os
      dados e o adversário seguem presos à semente publicada), e a Cacau joga de
      jeitos diferentes em pelo menos uma das repetições.
    """
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    proposta = c.Proposta(3, 4)
    s = c.sementes_da_medicao(5, 1)[0]

    def jogar(escolhas):
        return c.jogar_tentativa(
            motor, posicao, proposta, modalidade=MODALIDADE, pessoa=NivelDeMotor.CACAU,
            adversario=NivelDeMotor.PITA, semente=s, semente_das_escolhas=escolhas,
        )

    padrao = jogar(None)
    assert jogar(s) == padrao
    fitas = {padrao.lances}
    for k in range(1, 9):
        t = jogar(s * 31 + k)
        # O juiz reproduz a fita com os dados da semente PUBLICADA: se os dados
        # tivessem mudado, seria dado inválido.
        assert _julgar(t, posicao, proposta, s).veredito == (CUMPRIU if t.cumpriu else NAO_CUMPRIU)
        fitas.add(t.lances)
    assert len(fitas) > 1, "a Cacau jogou igual em todas as repetições: a semente das escolhas não chegou"


def test_a_calibracao_publica_uma_sequencia_boa_e_o_gabarito_cumpre(motor):
    """Com o teto da Cacau largo (tudo o que o Tex cumpre é bom), a 1ª sequência
    em que o Tex cumpre é a publicada, o gabarito é a partida dele, o juiz o diz
    cumprido, e a régua tem as três taxas, com a Pita medida na publicada."""
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    regras = {
        "sequencias": 3, "maximo_de_ajustes": 3, "j_minimo": 2, "j_maximo": 8,
        "faixas_milesimos": {"cacau": [0, 1000], "pita": [0, 1000], "tex": [850, 1000]},
    }
    r = c.calibrar(
        motor, posicao, modalidade=MODALIDADE, adversario=NivelDeMotor.PITA, semente_da_receita=9,
        regras=regras, candidatas=6,
    )
    assert isinstance(r, c.Calibrado)
    assert r.proposta == c.Proposta(1, 5) and r.historico == ((c.Proposta(1, 5), c.CALIBRADO),)
    # A publicada é a 1ª candidata em que o Tex cumpre.
    candidatas = c.sementes_da_medicao(9, 6)
    for s in candidatas:
        tex = c.jogar_tentativa(
            motor, posicao, r.proposta, modalidade=MODALIDADE, pessoa=NivelDeMotor.TEX,
            adversario=NivelDeMotor.PITA, semente=s,
        )
        if tex.cumpriu:
            assert r.nu_semente == s and r.gabarito == tex.lances
            break
    julgamento = julgar_desafio(
        co_jogo="gamao", js_posicao_inicial=posicao.js_posicao_inicial(), js_chegada=r.js_chegada(),
        fita=[{"n": i + 1, "jogador": 1 if i % 2 == 0 else -1, "lance": l} for i, l in enumerate(r.gabarito)],
        co_modalidade=MODALIDADE, nu_semente=r.nu_semente,
    )
    assert julgamento.veredito == CUMPRIU and r.jogadas_do_gabarito == (len(r.gabarito) + 1) // 2
    taxas = r.taxas_milesimos()
    assert set(taxas) == {"cacau", "pita", "tex"} and taxas["tex"] == 1000 and r.execucoes == 3
    assert len(r.medicao.repeticoes["pita"]) == len(r.medicao.repeticoes["cacau"]) == 3
    # A mesma receita, o mesmo desafio.
    de_novo = c.calibrar(
        motor, posicao, modalidade=MODALIDADE, adversario=NivelDeMotor.PITA, semente_da_receita=9,
        regras=regras, candidatas=6,
    )
    assert (de_novo.nu_semente, de_novo.gabarito, de_novo.taxas_milesimos()) == (r.nu_semente, r.gabarito, taxas)


def test_a_cacau_que_acerta_demais_reprova_a_sequencia(motor):
    """Com o teto da Cacau em zero e uma meta fácil, a Cacau também cumpre: nenhuma
    sequência é boa, o veredito é fácil demais, e o ajuste endurece a proposta
    (sobe P) até descartar."""
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    regras = {
        "sequencias": 2, "maximo_de_ajustes": 1, "j_minimo": 2, "j_maximo": 8,
        "faixas_milesimos": {"cacau": [0, 0], "pita": [0, 1000], "tex": [850, 1000]},
    }
    r = c.calibrar(
        motor, posicao, modalidade=MODALIDADE, adversario=NivelDeMotor.CACAU, semente_da_receita=1,
        regras=regras, candidatas=4,
    )
    assert isinstance(r, c.Descarte)
    assert [p for p, _ in r.historico] == [c.Proposta(1, 5), c.Proposta(2, 5)]
    assert r.historico[0][1] == c.FACIL_DEMAIS
    assert "máximo de ajustes" in r.motivo


def test_a_calibracao_ajusta_e_descarta(motor):
    """Uma faixa do Tex impossível (acima de 1000): nenhuma sequência é boa em
    proposta nenhuma, cada busca dá um veredito de ajuste, e a calibração termina
    em descarte (pelo máximo de ajustes ou por falta de ajuste possível)."""
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    regras = {
        "sequencias": 2, "maximo_de_ajustes": 2, "j_minimo": 2, "j_maximo": 8,
        "faixas_milesimos": {"cacau": [0, 1000], "pita": [0, 1000], "tex": [1001, 1000]},
    }
    r = c.calibrar(
        motor, posicao, modalidade=MODALIDADE, adversario=NivelDeMotor.CACAU, semente_da_receita=1,
        regras=regras, candidatas=3,
    )
    assert isinstance(r, c.Descarte)
    assert "máximo de ajustes" in r.motivo or "sem ajuste" in r.motivo
    assert all(v in (c.FACIL_DEMAIS, c.DIFICIL_DEMAIS) for _, v in r.historico)


def test_o_magno_nunca_e_adversario(motor):
    posicao = c.gerar_posicao(motor, tipo="gamao_comer", modalidade=MODALIDADE, semente=1)
    with pytest.raises(cg.ContratoGamaoInvalido):
        c.jogar_tentativa(
            # Uma meta que não cai na 1ª vez: o adversário chega a jogar.
            motor, posicao, c.Proposta(15, 2),
            modalidade=MODALIDADE, pessoa=NivelDeMotor.PITA, adversario=NivelDeMotor.SAGAZ, semente=1,
        )
