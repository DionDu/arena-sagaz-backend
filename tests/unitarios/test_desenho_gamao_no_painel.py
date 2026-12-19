"""T085 (spec 014) - o tabuleiro do gamão desenhado na Gestão do Desafio do Dia.

O que se confere:

1. **O desenho é o do aplicativo**: as medidas e as cores daqui são as dos arquivos
   Dart, lidos um a um. Mudou lá e não aqui, este arquivo reprova.
2. **O que a posição diz** aparece: as pilhas, o meio, as tiradas, as marcadas.
3. **A fita**: um tabuleiro por vez, com os dados, o caminho de cada pedra e o × da
   comida; a vez que passou conta; o que não se sabe não se desenha.
4. **A partida gravada pelo aplicativo** (a amostra da T084) vira fita inteira.
5. **Os outros jogos não mudaram**: damas e xadrez seguem pelo caminho deles.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from api.desafios.painel import desenho, desenho_gamao

RAIZ = Path(__file__).resolve().parents[2]
APP = RAIZ.parent / "arena-sagaz-frontend" / "lib"
AMOSTRA = RAIZ / "tests" / "dados" / "partida_gamao_do_app.json"

#: A montagem inicial do gamão.
INICIAL = "-2,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,0,2/0,0/0,0/1"


def _do_app(caminho: str) -> str:
    """O texto de um arquivo do aplicativo; pula quando ele não está ao lado."""
    arquivo = APP / caminho
    if not arquivo.exists():
        pytest.skip("o repositório arena-sagaz-frontend não está ao lado deste.")
    return arquivo.read_text(encoding="utf-8")


# ═══════════════════════════════════════════════════════════════════════════
# 1. O mesmo tabuleiro do aplicativo
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    ("no_app", "aqui"),
    [
        ("alturaDaFileiraGamao", desenho_gamao.ALTURA_DA_FILEIRA),
        ("comprimentoDaFileiraGamao", desenho_gamao.COMPRIMENTO_DA_FILEIRA),
        ("vaoEntreAsColunasGamao", desenho_gamao.VAO_ENTRE_AS_COLUNAS),
        ("alturaDoMeioGamao", desenho_gamao.ALTURA_DO_MEIO),
        ("alturaDaBandejaGamao", desenho_gamao.ALTURA_DA_BANDEJA),
        ("diametroDaPedraGamao", desenho_gamao.DIAMETRO_DA_PEDRA),
    ],
)
def test_as_medidas_sao_as_do_aplicativo(no_app: str, aqui: float) -> None:
    fonte = _do_app("modulos/jogos/gamao/logica/geometria_do_tabuleiro_gamao.dart")
    achado = re.search(rf"const double {no_app} = ([\d.]+);", fonte)
    assert achado, f"`{no_app}` mudou de nome no aplicativo"
    assert float(achado.group(1)) == aqui


@pytest.mark.parametrize(
    ("no_app", "aqui"),
    [
        ("damasCasaVaziaClaro", desenho_gamao.CAMPO),
        ("damasCasaDeJogoClaro", desenho_gamao.TRIANGULO_IMPAR),
        ("gamaoTrianguloParClaro", desenho_gamao.TRIANGULO_PAR),
        ("gamaoMeioClaro", desenho_gamao.MEIO),
        ("gamaoBandejaClaro", desenho_gamao.BANDEJA),
        ("ia", desenho_gamao.AZUL),
        ("humano", desenho_gamao.VERMELHO),
    ],
)
def test_as_cores_sao_as_do_tema_claro(no_app: str, aqui: str) -> None:
    fonte = _do_app("core/tema/app_colors.dart")
    achado = re.search(rf"static const {no_app} = Color\(0xFF([0-9A-F]{{6}})\)", fonte, re.IGNORECASE)
    assert achado, f"`{no_app}` mudou de nome no aplicativo"
    assert "#" + achado.group(1).upper() == aqui


def test_os_dois_lados_terminam_embaixo_cada_um_no_seu() -> None:
    """O azul termina embaixo à direita (triângulo 1); o vermelho, à esquerda (24)."""
    x1, y1 = desenho_gamao.centro_da_pedra(1, 0, 1)
    x24, y24 = desenho_gamao.centro_da_pedra(24, 0, 1)
    assert x1 > desenho_gamao.LARGURA / 2 > x24
    assert y1 == y24 > desenho_gamao.ALTURA / 2
    # E a travessia é no alto: 12 e 13 na primeira fileira.
    assert desenho_gamao.centro_da_pedra(12, 0, 1)[1] == desenho_gamao.centro_da_pedra(13, 0, 1)[1] < y1


def test_quinze_pedras_cabem_na_fileira() -> None:
    x_da_borda, _ = desenho_gamao.centro_da_pedra(1, 0, 15)
    x_de_cima, _ = desenho_gamao.centro_da_pedra(1, 14, 15)
    raio = desenho_gamao.DIAMETRO_DA_PEDRA / 2
    assert x_da_borda - x_de_cima + 2 * raio <= desenho_gamao.COMPRIMENTO_DA_FILEIRA


# ═══════════════════════════════════════════════════════════════════════════
# 2. A posição
# ═══════════════════════════════════════════════════════════════════════════


def _pedras(svg: str, cor: str) -> int:
    """Quantas pedras daquela cor o desenho tem (a pedra é o único disco de raio 16,3)."""
    return len(re.findall(rf'<circle [^>]*r="16\.3" fill="{cor}"', svg))


def test_a_posicao_inicial_tem_quinze_de_cada_lado() -> None:
    svg = desenho.posicao("fen", {"jogo": "gamao", "fen": INICIAL}, maior=True)
    assert svg.startswith('<svg class="gamao"')
    assert _pedras(svg, desenho_gamao.AZUL) == 15
    assert _pedras(svg, desenho_gamao.VERMELHO) == 15
    assert 'class="tirada"' not in svg


def test_o_meio_as_tiradas_e_o_numero_da_pilha() -> None:
    # 7 azuis no triângulo 6, 2 no meio e 6 fora; 12 vermelhas no 19, 3 fora.
    texto = "0,0,0,0,0,7,0,0,0,0,0,0,0,0,0,0,0,0,-12,0,0,0,0,0/2,0/6,3/1"
    svg = desenho_gamao.tabuleiro(texto)
    assert _pedras(svg, desenho_gamao.AZUL) == 9
    assert _pedras(svg, desenho_gamao.VERMELHO) == 12
    assert svg.count('class="tirada"') == 9
    assert ">7</text>" in svg and ">12</text>" in svg
    assert ">2</text>" not in svg  # duas no meio se contam de relance


def test_as_marcadas_ganham_a_estrela_so_onde_ha_pedra_azul() -> None:
    texto = "0,0,0,1,0,0,0,0,0,-2,0,0,0,0,0,0,0,0,0,0,0,0,0,0/1,0/13,13/1"
    svg = desenho_gamao.tabuleiro(texto, marcadas=["m", "4", "10", "20"])
    # O 10 é do adversário e o 20 está vazio.
    assert svg.count('class="marcada"') == 2


def test_a_marcada_coberta_tem_a_estrela_na_altura_dela() -> None:
    # Três azuis no 4: a estrela na de cima, e na que tem duas por cima. A tirada
    # não tem estrela.
    texto = "0,0,0,3,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0/0,0/12,15/1"
    lido = desenho_gamao.lugares_do_texto(texto)
    assert desenho_gamao._centros_das_marcadas(lido, ["4", "4+2", "f"]) == [
        desenho_gamao.centro_da_pedra(4, 2, 3),
        desenho_gamao.centro_da_pedra(4, 0, 3),
    ]


def test_texto_torto_vira_aviso_e_nao_erro() -> None:
    assert "ilegivel" in desenho.posicao("fen", {"jogo": "gamao", "fen": "torto"})


# ═══════════════════════════════════════════════════════════════════════════
# 3. A fita
# ═══════════════════════════════════════════════════════════════════════════

#: O azul tem uma pedra no 8; o vermelho, uma sozinha no 5. O 8-5 come a do 5.
ANTES = "0,0,0,0,-1,2,0,1,0,0,0,0,0,0,0,0,0,0,-2,0,0,0,0,0/0,0/12,12/1"
DEPOIS = "0,0,0,0,1,2,0,0,0,0,0,0,0,0,0,0,0,0,-2,0,0,0,0,0/0,1/12,12/2"


def test_a_comida_sai_das_duas_posicoes_gravadas() -> None:
    assert desenho_gamao.comidas_na_vez(ANTES, DEPOIS, 1, ["8-5"]) == ("5",)
    # Sem a posição de depois, não se sabe, e não se marca.
    assert desenho_gamao.comidas_na_vez(ANTES, None, 1, ["8-5"]) == ()


def test_o_titulo_diz_a_vez_em_palavras() -> None:
    titulo = desenho_gamao.titulo_da_vez
    assert titulo((3, 1), ["8-5", "5-4"], ["5"]) == "3 e 1: 2 movimentos, comeu 1"
    assert titulo((6, 6), ["6-f"], []) == "6 e 6: 1 movimento, tirou 1"
    assert titulo((4, 2), [], []) == "4 e 2: sem jogada, a vez passou"


def test_a_mesma_pedra_que_anda_duas_vezes_continua_de_onde_parou() -> None:
    lido = desenho_gamao.lugares_do_texto(ANTES)
    primeira, segunda = desenho_gamao._pontas_dos_movimentos(lido, 1, ["8-5", "5-4"])
    assert primeira[1] == segunda[0]
    assert (primeira[2], segunda[2]) == (True, False)


def test_duas_pedras_do_mesmo_lugar_saem_de_pontos_diferentes() -> None:
    lido = desenho_gamao.lugares_do_texto(INICIAL)
    a, b = desenho_gamao._pontas_dos_movimentos(lido, 1, ["13-8", "13-8"])
    assert a[0] != b[0] and a[1] != b[1]


def test_a_fita_do_gabarito_tem_um_tabuleiro_por_vez_e_o_final() -> None:
    quadros = desenho.fita_da_solucao(
        "fen",
        {"jogo": "gamao", "fen": ANTES},
        {
            "lances": [
                {"n": 1, "jogador": 1, "lance": "8-5", "dados": [3, 3]},
                {"n": 2, "jogador": -1, "lance": "", "dados": [6, 6]},
            ],
            "posicoes": [{"n": 1, "fen": DEPOIS}, {"n": 2, "fen": DEPOIS[:-1] + "1"}],
            "lance_chave": 1,
        },
    )
    assert [q["tipo"] for q in quadros] == ["lance", "lance", "final"]
    assert [q["de_quem"] for q in quadros] == ["voce", "adversario", None]
    assert [q["chave"] for q in quadros] == [True, False, False]
    assert 'class="comida"' in quadros[0]["svg"]
    assert quadros[0]["svg"].count('class="dado"') == 4  # dados iguais: quatro na mesa
    # A vez que passou aparece, com os dados e sem caminho nenhum.
    assert "a vez passou" in quadros[1]["titulo"]
    assert 'class="caminho"' not in quadros[1]["svg"]
    assert 'class="dado"' not in quadros[2]["svg"]


def test_gabarito_sem_as_posicoes_nao_desenha_meia_solucao() -> None:
    solucao = {"lances": [{"n": 1, "jogador": 1, "lance": "8-5", "dados": [3, 3]}]}
    assert desenho.fita_da_solucao("fen", {"jogo": "gamao", "fen": ANTES}, solucao) == []


# ═══════════════════════════════════════════════════════════════════════════
# 4. A partida gravada pelo aplicativo
# ═══════════════════════════════════════════════════════════════════════════


def test_a_partida_do_aplicativo_vira_fita_inteira() -> None:
    evento = json.loads(AMOSTRA.read_text(encoding="utf-8"))["payload"]
    # As linhas como a `SQL_LANCES` e a consulta dos dados as devolvem.
    log = [
        {
            "nu_ordem": j["nu_ordem"],
            "nu_jogador": j["nu_jogador"],
            "co_lance": j["gamao"]["co_movimentos"],
            "co_fen_antes": j["gamao"]["co_posicao_antes"],
            "dados": (j["gamao"]["nu_dado_1"], j["gamao"]["nu_dado_2"]),
        }
        for j in evento["jogadas"]
    ]
    quadros = desenho.fita_da_partida(
        "fen", {"jogo": "gamao", "fen": evento["partida"]["gamao"]["co_posicao_inicial"]}, log
    )
    # Um quadro por vez, inclusive as que passaram; o último não tem "depois", e
    # por isso a fita não inventa um quadro final.
    assert len(quadros) == len(log)
    assert any(not linha["co_lance"] for linha in log), "a amostra precisa ter uma vez que passou"
    for linha, quadro in zip(log, quadros):
        movimentos = [m for m in linha["co_lance"].split(",") if m]
        assert quadro["svg"].count('class="caminho"') == len(movimentos)
        assert _pedras(quadro["svg"], desenho_gamao.AZUL) <= 15
    # As comidas desenhadas são as que o MOTOR contou no log (menos a última vez).
    for jogada, quadro in list(zip(evento["jogadas"], quadros))[:-1]:
        assert quadro["svg"].count('class="comida"') == jogada["gamao"]["qt_pedras_comidas"], jogada["nu_ordem"]


# ═══════════════════════════════════════════════════════════════════════════
# 5. Os outros jogos
# ═══════════════════════════════════════════════════════════════════════════


def test_damas_e_xadrez_nao_passam_pelo_gamao(monkeypatch: pytest.MonkeyPatch) -> None:
    def nunca(*_args, **_kwargs):
        raise AssertionError("outro jogo passou pelo desenho do gamão")

    monkeypatch.setattr(desenho_gamao, "tabuleiro", nunca)
    monkeypatch.setattr(desenho_gamao, "quadros", nunca)
    assert "<svg" in desenho.posicao("fen", {"fen": "W:W18,24,27:B12,16,K22"})
    xadrez = {"jogo": "xadrez", "fen": "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1", "cor_da_pessoa": "branca"}
    assert "<svg" in desenho.posicao("fen", xadrez)
    # E o lance vazio continua fora da fita deles.
    log = [
        {"nu_jogador": 1, "co_lance": "e2e4", "co_fen_antes": xadrez["fen"]},
        {"nu_jogador": 2, "co_lance": "", "co_fen_antes": None},
    ]
    assert len(desenho.fita_da_partida("fen", xadrez, log)) == 1
