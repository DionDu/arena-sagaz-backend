"""O jogador do gamão: o executável Rust, com as três travas, e os vetores do
laboratório refeitos por ele (spec 014, T045; SC-002, a 3ª ponta).

O que se confere:
  - o executável saiu do crate do espelho (o carimbo), leu o contrato do espelho
    (o SHA-256) e é da versão do `Cargo.toml` espelhado;
  - o carimbo divergente, o contrato divergente e a versão divergente são
    RECUSADOS na abertura;
  - as operações respondem pelo executável, e a recusa vira `MotorGamaoRecusou`
    com o código;
  - o Magno: o `buscar` o recusa ANTES do pedido, e o executável, pedido cru,
    responde `nivel_desconhecido`;
  - os três arquivos de vetores (dados, paridade, escrita padrão) dão, caso a
    caso, o que o laboratório gravou;
  - o portão da imagem (`scripts/conferir_motor_gamao.py`) passa, e o script de
    compilar usa os caminhos do jogador.

⚠️ Os casos com o executável PULAM com motivo quando ele não está compilado
(`scripts/compilar_motor_gamao.py`). Na imagem do job ele é compilado no build
(T909), e o portão confere sem pular.

⚠️ A modalidade não é escrita aqui: vem do contrato (R-19).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from motores.gamao import contrato_gamao as cg
from motores.gamao import jogador_gamao as jg
from motores.gamao import vetores_gamao as vg
from motores.nucleo.papeis import NivelDeMotor

MODALIDADE = cg.modalidades_declaradas()[0]
INICIAL = cg.posicao_inicial(MODALIDADE)


def _ou_pula() -> Path:
    try:
        return jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")


@pytest.fixture(scope="module")
def jogador():
    _ou_pula()
    with jg.JogadorGamao() as motor:
        yield motor


def test_o_executavel_saiu_do_crate_do_contrato_e_da_versao_do_espelho(jogador):
    assert jogador.resumo_do_motor == jg.resumo_dos_fontes()
    assert jogador.abertura["jogo"] == "gamao"
    assert jogador.abertura["sha256_do_contrato"] == cg.sha256_do_contrato()
    assert jogador.abertura["versao"] == cg.versao_do_crate()
    assert MODALIDADE in jogador.abertura["modalidades"]


def test_a_abertura_e_os_dados_seguem_a_semente(jogador):
    abertura = jogador.rolar_abertura(modalidade=MODALIDADE, semente=7)
    # A abertura acaba na 1ª rolada sem dados iguais, e ela é a vez 0.
    assert abertura["roladas"][-1] == abertura["dados"]
    assert abertura["dados"][0] != abertura["dados"][1]
    assert abertura["comeca"] in (1, 2)
    # A rolada é função pura da semente e do número.
    numero = abertura["proxima_rolada"]
    um = jogador.rolar(modalidade=MODALIDADE, semente=7, numero=numero)
    assert um == jogador.rolar(modalidade=MODALIDADE, semente=7, numero=numero)
    assert all(1 <= d <= 6 for d in um)


def test_o_buscar_joga_uma_jogada_legal_em_cada_nivel(jogador):
    legais = {
        tuple(j["movimentos"]) for j in jogador.jogadas(modalidade=MODALIDADE, posicao=INICIAL, dados=[6, 5])
    }
    assert legais
    assert jogador.contar(modalidade=MODALIDADE, posicao=INICIAL, dados=[6, 5]) == len(legais)
    for nivel in cg.niveis_disponiveis(MODALIDADE):
        resposta = jogador.buscar(modalidade=MODALIDADE, posicao=INICIAL, dados=[6, 5], nivel=nivel, semente=12345)
        # A jogada é uma das completas (a mesma posição final, na mesma escrita).
        aplicada = jogador.aplicar(modalidade=MODALIDADE, posicao=INICIAL, movimentos=resposta["movimentos"])
        finais = {
            jogador.aplicar(modalidade=MODALIDADE, posicao=INICIAL, movimentos=list(m))["posicao"] for m in legais
        }
        assert aplicada["posicao"] in finais, nivel


def test_a_mesma_semente_da_a_mesma_jogada(jogador):
    pedido = dict(modalidade=MODALIDADE, posicao=INICIAL, dados=[4, 2], nivel=NivelDeMotor.CACAU, semente=99)
    assert jogador.buscar(**pedido) == jogador.buscar(**pedido)


def test_o_aplicar_e_o_padrao_e_a_recusa_com_o_codigo(jogador):
    padrao = jogador.padrao(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1], movimentos=["8-5", "6-5"])
    # A montagem inicial no GNU Backgammon ID (medido no gnubg, T043a).
    assert padrao["gnubg_id"].startswith("4HPwATDgc/ABMA:")
    assert padrao["jogada"] == "8/5 6/5"
    # O movimento de uma pedra que não é sua: a regra e os lugares no padrão.
    recusa = jogador.recusa(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1], feitos=[], de="1")
    assert recusa["regra"] == "nao_e_sua_pedra"
    # O gesto que VALE é recusado como pergunta: `movimento_aceito`.
    with pytest.raises(jg.MotorGamaoRecusou) as erro:
        jogador.recusa(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1], feitos=[], de="8", para="5")
    assert erro.value.codigo == "movimento_aceito"


def test_o_estado_e_a_jogada_ideal(jogador):
    estado = jogador.estado(modalidade=MODALIDADE, posicao=INICIAL)
    assert estado["fim"] is None
    ideal = jogador.jogada_ideal(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1])
    assert ideal["movimentos"]
    automatica = jogador.jogada_automatica(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1], semente=5)
    assert len(automatica) == 2


def test_o_magno_e_recusado_antes_do_pedido_e_pelo_executavel(jogador):
    with pytest.raises(cg.ContratoGamaoInvalido, match="Magno"):
        jogador.buscar(modalidade=MODALIDADE, posicao=INICIAL, dados=[3, 1], nivel=NivelDeMotor.SAGAZ, semente=1)
    # Pedido cru: a recusa do executável, lendo o contrato que recebeu.
    resposta = jogador.pedir(
        {"operacao": "buscar", "modalidade": MODALIDADE, "posicao": INICIAL, "dados": [3, 1], "nivel": "magno", "semente": 1}
    )
    assert resposta["ok"] is False and resposta["erro"] == "nivel_desconhecido"


@pytest.mark.parametrize("apelido", list(vg.ARQUIVOS))
def test_os_vetores_do_laboratorio_batem_pelo_executavel(jogador, apelido):
    """A 3ª ponta de SC-002: os mesmos dados, as mesmas jogadas, a mesma escrita."""
    documento = vg.ler(apelido)
    assert not vg.problemas_do_cabecalho(documento)
    if apelido == "dados":
        divergencias = vg.conferir_dados(jogador, documento)
    else:
        divergencias = vg.conferir_pedidos(jogador, documento)
    assert not divergencias, "\n".join(divergencias[:10])
    # Um arquivo que encolhesse para quase nada passaria sem provar nada.
    assert vg.total_de_casos(apelido) >= 50


def test_os_vetores_reprovam_o_que_divergiu(jogador):
    """O controle da conferência: um vetor adulterado é acusado."""
    documento = vg.ler("padrao")
    documento["casos"] = documento["casos"][:3]
    documento["casos"][0]["resposta"]["gnubg_id"] = "outro"
    assert len(vg.conferir_pedidos(jogador, documento)) == 1
    dados = vg.ler("dados")
    dados["roladas"] = dados["roladas"][:2]
    dados["aberturas"] = []
    dados["roladas"][1]["dados"] = [0, 0]
    assert len(vg.conferir_dados(jogador, dados)) == 1


def test_vetores_de_outra_versao_sao_acusados_pelo_cabecalho():
    assert vg.problemas_do_cabecalho({"versao_do_motor": "0.0.1"})


def test_o_carimbo_divergente_e_recusado(tmp_path):
    _ou_pula()
    # Uma cópia do crate com um fonte mudado: o mesmo executável deixa de ser o
    # motor "destes" fontes.
    copia = tmp_path / "motor_rust"
    shutil.copytree(jg.FONTES_DO_MOTOR, copia)
    padrao = copia / "src" / "padrao.rs"
    padrao.write_bytes(padrao.read_bytes() + b"\n// outro motor\n")
    with pytest.raises(jg.MotorDartDivergente, match="padrao.rs|recebido"):
        jg.JogadorGamao(fontes=copia)


def test_o_contrato_divergente_e_recusado(monkeypatch):
    _ou_pula()
    monkeypatch.setattr(cg, "sha256_do_contrato", lambda caminho=None: "0" * 64)
    with pytest.raises(jg.MotorDartDivergente, match="outro contrato"):
        jg.JogadorGamao()


def test_a_versao_divergente_e_recusada(monkeypatch):
    _ou_pula()
    monkeypatch.setattr(cg, "versao_do_crate", lambda caminho=None: "9.9.9")
    with pytest.raises(jg.MotorDartDivergente, match="9.9.9"):
        jg.JogadorGamao()


def test_o_portao_da_imagem_passa():
    _ou_pula()
    from scripts import conferir_motor_gamao

    assert conferir_motor_gamao.main() == 0


def test_o_script_de_compilar_usa_os_caminhos_do_jogador():
    # Uma cópia dos caminhos no script poderia compilar num lugar e o jogador
    # procurar em outro.
    from scripts import compilar_motor_gamao as cmg

    assert cmg.CRATE_NO_ESPELHO == jg.FONTES_DO_MOTOR
    assert cmg.PASTA_DA_COMPILACAO == jg.PASTA_DA_COMPILACAO
    assert cmg.carimbo() == jg.resumo_dos_fontes()
