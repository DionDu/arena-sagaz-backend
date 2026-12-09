"""🔒 O portão T050 com `--jogo` (T121 da spec 010, o portão 4a do Quatro, R-24).

O script roda contra o `des` de verdade, e por isso não cabe inteiro num teste.
O que se trava aqui são as peças que decidem O QUE ele confere, cada uma fora da
consulta:

  1. **(a) sem `--jogo` continua cobrando o que cobrava** - Pontinhos e damas,
     nenhum estranho -, e um jogo em adoção publicado deixa de reprová-lo (a
     única mudança, de propósito: o 1º desafio do Quatro no `des` deixaria o
     portão da 009 vermelho para sempre); com `--jogo`, o jogo pedido é exigido;
  2. **(c) confere o dia certo**: o de hoje sem `--jogo` (a mesma consulta de
     antes), o publicado mais próximo do jogo com ele, pela rota certa;
  3. **a partida da escrita**: idêntica à de antes para Pontinhos e damas, e com
     a extensão do Quatro que o contrato fixa;
  4. **as listas escritas à mão** batem com as do job e do app;
  5. **o argumento**: só aceita jogo em adoção, e chega à conferência.
"""

from __future__ import annotations

import inspect
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from job import gerador as gerador_mod  # noqa: E402
from motores.quatro import contrato_quatro  # noqa: E402
from motores.xadrez import contrato_xadrez  # noqa: E402
from scripts import conferir_portao_t050 as portao  # noqa: E402
from tests.unitarios.fakes_desafio import FakeSessaoSQL  # noqa: E402

HOJE = date(2026, 10, 21)


# ═══════════════════════════════════════════════════════════════════════════
# 1. (a) Os jogos publicados
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    ("jogos", "jogo", "passou"),
    [
        ({"pontinhos", "damas"}, None, True),  # o portão de antes
        ({"pontinhos"}, None, False),  # falta um do rodízio
        ({"damas"}, None, False),
        ({"pontinhos", "damas", "velha"}, None, False),  # estranho continua reprovando
        ({"pontinhos", "damas", "quatro"}, None, True),  # ⚠️ a única mudança
        ({"pontinhos", "damas"}, "quatro", False),  # pediu o Quatro e ele não está
        ({"pontinhos", "damas", "quatro"}, "quatro", True),
        ({"pontinhos", "quatro"}, "quatro", False),  # o rodízio continua exigido
        # O xadrez (T082 da spec 012): em adoção, publicado não reprova.
        ({"pontinhos", "damas", "xadrez"}, None, True),
        ({"pontinhos", "damas", "quatro", "xadrez"}, None, True),
        ({"pontinhos", "damas", "quatro"}, "xadrez", False),
        ({"pontinhos", "damas", "quatro", "xadrez"}, "xadrez", True),
    ],
)
def test_os_jogos_publicados(jogos, jogo, passou):
    resultado, texto = portao.julgar_jogos_publicados(set(jogos), jogo=jogo)
    assert resultado is passou
    assert texto.startswith("⛔") is (not passou)


def test_o_formato_de_cada_jogo():
    assert portao.FORMATO_POR_JOGO == {
        "pontinhos": "sequencia_lances",
        "damas": "fen",
        "quatro": "sequencia_lances",
        "xadrez": "fen",
        "gamao": "fen",
    }


def test_a_posicao_do_xadrez_e_cobrada_pela_cor_da_pessoa_e_nao_pelo_vez_de():
    """⚠️ O xadrez não tem `vez_de` (contrato §1); cobrá-lo reprovaria o portão.

    E os outros jogos continuam cobrados pelo `vez_de`: o filtro por jogo vale
    nos dois sentidos.
    """
    sql = " ".join(portao.SQL_POSICOES_INCOMPLETAS.split())
    assert (
        "co_jogo NOT IN ('xadrez', 'gamao') AND NOT jsonb_exists(js_posicao_inicial, 'vez_de')"
        in sql
    )
    assert "co_jogo = 'xadrez' AND NOT jsonb_exists(js_posicao_inicial, 'cor_da_pessoa')" in sql
    assert "js_posicao_inicial IS NULL" in sql
    # O operador `?` partiria o SQL no asyncpg (ver o comentário da constante).
    assert "?" not in sql


# ═══════════════════════════════════════════════════════════════════════════
# 2. (c) O dia conferido e a rota
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_sem_jogo_o_dia_conferido_e_o_de_hoje():
    sessao = FakeSessaoSQL()
    await portao._dia_conferido(sessao, hoje=HOJE, jogo=None)
    ((sql, parametros),) = sessao.executadas
    assert "WHERE d.dt_dia = :hoje" in sql
    assert "co_jogo = :co_jogo" not in sql
    assert parametros == {"hoje": HOJE}


@pytest.mark.asyncio
async def test_com_jogo_e_o_publicado_mais_proximo_daquele_jogo():
    linha = {"dt_dia": date(2026, 10, 28), "id_desafio": "q", "co_jogo": "quatro"}
    sessao = FakeSessaoSQL(respostas={"v.co_jogo = :co_jogo": [linha]})
    achado = await portao._dia_conferido(sessao, hoje=HOJE, jogo="quatro")
    ((sql, parametros),) = sessao.executadas
    assert "d.dt_dia >= :hoje AND v.co_jogo = :co_jogo" in sql
    assert "ORDER BY d.dt_dia" in sql and "LIMIT 1" in sql
    assert parametros == {"hoje": HOJE, "co_jogo": "quatro"}
    assert achado == linha


def test_a_rota_do_dia_de_hoje_e_a_do_dia_futuro():
    assert portao.rota_do_desafio({"dt_dia": HOJE, "id_desafio": "x"}, hoje=HOJE) == (
        "/v1/desafios/hoje"
    )
    assert portao.rota_do_desafio(
        {"dt_dia": date(2026, 10, 28), "id_desafio": "abc"}, hoje=HOJE
    ) == "/v1/desafios/abc"


# ═══════════════════════════════════════════════════════════════════════════
# 3. A partida da escrita
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("co_jogo", ["pontinhos", "damas"])
def test_a_partida_dos_jogos_de_sempre_e_a_de_antes(co_jogo):
    """Byte a byte o corpo de antes da T121: a variante `pequeno`, sem extensão."""
    assert portao.partida_do_portao({"co_jogo": co_jogo}) == {"co_variante": "pequeno"}


def _dia_do_quatro(lances: list[str], *, como_texto: bool = False) -> dict:
    posicao = {
        "co_formato_posicao": "sequencia_lances",
        "sequencia_lances": lances,
        "co_lances": "".join(lances),
    }
    return {
        "co_jogo": "quatro",
        "co_modalidade": "tradicional",
        "js_posicao_inicial": json.dumps(posicao) if como_texto else posicao,
        "nu_semente": 81234567,
    }


@pytest.mark.parametrize("como_texto", [False, True])
def test_a_partida_do_quatro_leva_a_extensao_do_contrato(como_texto):
    corpo = portao.partida_do_portao(
        _dia_do_quatro(["s3", "s3", "s4", "s4"], como_texto=como_texto)
    )
    assert corpo["co_variante"] == "tradicional"
    extensao = corpo["quatro"]
    # As MESMAS chaves do exemplo do contrato (`extensao-log-quatro.md` §1).
    assert set(extensao) == {
        "co_versao_motor",
        "co_versao_contrato",
        "co_lances_iniciais",
        "nu_jogador_abertura",
        "co_preferencia_abertura",
        "nu_semente_partida",
        "js_extra",
    }
    assert extensao["co_lances_iniciais"] == "s3s3s4s4"  # I-9: a posição publicada
    assert extensao["nu_semente_partida"] == 81234567
    assert extensao["co_versao_contrato"] == contrato_quatro.versao_do_contrato()
    assert extensao["co_versao_motor"] == portao.VERSAO_DO_MOTOR_QUATRO_NO_APP
    # Os dois NOT NULL da `jogo_quatro.tb001_partida`, dentro dos CHECK dela.
    assert extensao["nu_jogador_abertura"] in (1, -1)
    assert extensao["co_preferencia_abertura"] in ("j1", "j2", "alternado")


@pytest.mark.parametrize(
    ("lances", "abertura"),
    [
        ([], 1),  # tabuleiro vazio: a pessoa abre
        (["s3", "s3", "s4", "s4"], 1),  # par: a pessoa (J1) abriu a sequência
        (["s3", "s3", "s4"], -1),  # ímpar: quem abriu foi o personagem
    ],
)
def test_quem_abriu_a_sequencia_inteira(lances, abertura):
    """§3 do contrato: a cor de quem fez o 1º lance, a posição incluída."""
    corpo = portao.partida_do_portao(_dia_do_quatro(lances))
    assert corpo["quatro"]["nu_jogador_abertura"] == abertura


FEN_DO_XADREZ = "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3"


@pytest.mark.parametrize("como_texto", [False, True])
def test_a_partida_do_xadrez_leva_a_extensao_do_contrato(como_texto):
    posicao = {
        "jogo": "xadrez",
        "modalidade": "tradicional",
        "fen": FEN_DO_XADREZ,
        "cor_da_pessoa": "branca",
        "marcas": {"espia": "f3"},
        "origem": "base_equilibrada",
    }
    corpo = portao.partida_do_portao(
        {
            "co_jogo": "xadrez",
            "co_modalidade": "tradicional",
            "js_posicao_inicial": json.dumps(posicao) if como_texto else posicao,
            "nu_semente": -123456789,
        }
    )
    assert corpo["co_variante"] == "tradicional"
    extensao = corpo["xadrez"]
    # As MESMAS chaves do exemplo do contrato (`extensao-log-xadrez.md` §1),
    # mais o `js_extra`, que o ingestor lê.
    assert set(extensao) == {
        "co_versao_motor",
        "co_versao_contrato",
        "co_inicio",
        "co_fen_inicial",
        "co_cor_j1",
        "co_motivo_fim",
        "nu_semente_partida",
        "recusas",
        "js_extra",
    }
    assert extensao["co_inicio"] == "desafio"
    assert extensao["co_fen_inicial"] == FEN_DO_XADREZ
    # No desafio o J1 é a pessoa, e a cor de regra dela é a da posição.
    assert extensao["co_cor_j1"] == "branca"
    assert extensao["co_motivo_fim"] is None
    assert extensao["nu_semente_partida"] == -123456789
    assert extensao["co_versao_contrato"] == contrato_xadrez.versao_do_contrato()
    assert extensao["recusas"] == []


def test_a_versao_do_motor_do_xadrez_e_a_que_o_app_grava():
    """O app grava `rust_<versão do binário>`, lida do manifesto ao lado dele."""
    manifesto = (
        RAIZ.parent
        / "arena-sagaz-frontend"
        / "android"
        / "app"
        / "src"
        / "main"
        / "jniLibs"
        / "manifesto_motor_xadrez.json"
    )
    versao = json.loads(manifesto.read_text(encoding="utf-8"))["versao"]
    corpo = portao.partida_do_portao(
        {
            "co_jogo": "xadrez",
            "co_modalidade": "tradicional",
            "js_posicao_inicial": {"fen": FEN_DO_XADREZ, "cor_da_pessoa": "preta"},
            "nu_semente": 1,
        }
    )
    assert corpo["xadrez"]["co_versao_motor"] == f"rust_{versao}"


# ═══════════════════════════════════════════════════════════════════════════
# 4. As listas escritas à mão
# ═══════════════════════════════════════════════════════════════════════════


def test_as_listas_do_portao_sao_as_do_job():
    assert portao.JOGOS_EM_ADOCAO == gerador_mod.JOGOS_EM_ADOCAO
    assert portao.JOGOS_DO_RODIZIO == gerador_mod.JOGOS_DO_RODIZIO
    # Todo jogo em adoção tem formato e cadeados.
    for co_jogo in portao.JOGOS_EM_ADOCAO:
        assert co_jogo in portao.FORMATO_POR_JOGO
        assert portao.CADEADOS_POR_JOGO[co_jogo]


@pytest.mark.parametrize("co_jogo", ["quatro", "xadrez", "gamao"])
def test_os_cadeados_de_cada_jogo_existem(co_jogo):
    for caminho in portao.CADEADOS_POR_JOGO[co_jogo]:
        assert (RAIZ / caminho).is_file(), caminho


def test_a_versao_do_motor_e_a_que_o_app_grava():
    arquivo = (
        RAIZ.parent
        / "arena-sagaz-frontend"
        / "lib"
        / "modulos"
        / "jogos"
        / "quatro"
        / "log"
        / "versao_do_motor_quatro.dart"
    )
    casou = re.search(
        r"const String versaoDoMotorQuatro = '([^']+)';", arquivo.read_text(encoding="utf-8")
    )
    assert casou is not None
    assert portao.VERSAO_DO_MOTOR_QUATRO_NO_APP == f"dart_{casou.group(1)}"


# ═══════════════════════════════════════════════════════════════════════════
# 5. O argumento
# ═══════════════════════════════════════════════════════════════════════════


def _rodar_main(monkeypatch, argumentos: list[str]) -> dict:
    """Roda o `main` do portão com a conferência trocada por um espião."""
    recebido: dict = {}

    async def conferir_espiao(**kwargs):
        recebido.update(kwargs)
        return 0

    monkeypatch.setattr(portao, "conferir", conferir_espiao)
    monkeypatch.setattr(sys, "argv", ["conferir_portao_t050.py", *argumentos])
    assert portao.main() == 0
    return recebido


def test_sem_argumento_a_conferencia_e_a_de_antes(monkeypatch):
    assert _rodar_main(monkeypatch, []) == {
        "com_escrita": True,
        "jogo": None,
        "com_curadoria": False,
    }


def test_o_jogo_chega_a_conferencia(monkeypatch):
    assert _rodar_main(monkeypatch, ["--jogo", "quatro", "--sem-escrita"]) == {
        "com_escrita": False,
        "jogo": "quatro",
        "com_curadoria": False,
    }


def test_o_xadrez_chega_a_conferencia(monkeypatch):
    assert _rodar_main(monkeypatch, ["--jogo", "xadrez"]) == {
        "com_escrita": True,
        "jogo": "xadrez",
        "com_curadoria": False,
    }


@pytest.mark.parametrize("jogo", ["pontinhos", "velha", "mancala"])
def test_so_jogo_em_adocao_e_aceito(monkeypatch, jogo):
    with pytest.raises(SystemExit):
        _rodar_main(monkeypatch, ["--jogo", jogo])


def test_o_espiao_e_assincrono_como_a_conferencia():
    """O `main` chama `asyncio.run(conferir(...))`: o espião tem de ser corrotina."""
    assert inspect.iscoroutinefunction(portao.conferir)


def test_os_cadeados_do_quatro_sao_os_cinco():
    """Por extenso: tirar um da lista não pode passar calado."""
    assert portao.CADEADOS_POR_JOGO["quatro"] == [
        "tests/unitarios/test_contrato_quatro.py",
        "tests/unitarios/test_regras_quatro_vetores.py",
        "tests/unitarios/test_feitos_quatro.py",
        "tests/unitarios/test_jogador_dart_quatro.py",
        "tests/unitarios/test_contrato_extensao_quatro.py",
    ]


def test_os_cadeados_do_xadrez_sao_os_seis():
    """Por extenso, como os do Quatro."""
    assert portao.CADEADOS_POR_JOGO["xadrez"] == [
        "tests/unitarios/test_contrato_xadrez.py",
        "tests/unitarios/test_vetores_paridade_xadrez.py",
        "tests/unitarios/test_feitos_xadrez.py",
        "tests/unitarios/test_jogador_xadrez.py",
        "tests/unitarios/test_contrato_extensao_xadrez.py",
        "tests/unitarios/test_posicao_inicial_xadrez.py",
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 6. O gamão (T054 da spec 014): a condição (e) e o portão 3
# ═══════════════════════════════════════════════════════════════════════════

#: As faixas e as repetições do contrato do gamão, lidas dele (e não copiadas):
#: se o contrato mudar, o teste acompanha.
from motores.gamao import contrato_gamao  # noqa: E402

REGRAS_DO_GAMAO = contrato_gamao.regras_do_desafio()


def _regua(cacau: int, pita: int, tex: int, execucoes: int = 20) -> list[dict]:
    """As três linhas da `tb002_medicao_regua` de um desafio de gamão."""
    return [
        {"co_personagem": nome, "nu_execucoes": execucoes, "nu_resolveu": quantas}
        for nome, quantas in (("cacau", cacau), ("pita", pita), ("tex", tex))
    ]


def _julgar_regua(medicoes):
    return portao.julgar_regua_do_gamao(
        medicoes,
        faixas=REGRAS_DO_GAMAO["faixas_milesimos"],
        sequencias=REGRAS_DO_GAMAO["sequencias"],
    )


def test_a_regua_do_gamao_na_faixa_passa():
    """Cacau 6/20 (300 milésimos, teto 350) e Tex 20/20: passa, e diz os números."""
    passou, texto = _julgar_regua(_regua(6, 2, 20))
    assert passou
    assert texto == "cacau 6/20 · pita 2/20 · tex 20/20"


def test_a_pita_nao_e_cobrada():
    """§8zzzz105: a regra não exige nada da Pita; ela só tem de estar gravada.
    0/20 e 20/20 passam (a Pita abaixo da Cacau aconteceu na calibração)."""
    assert _julgar_regua(_regua(6, 0, 20))[0]
    assert _julgar_regua(_regua(6, 20, 20))[0]


@pytest.mark.parametrize(
    "cacau, tex",
    [
        (8, 20),   # Cacau 400 milésimos: acima do teto de 350
        (6, 16),   # Tex 800 milésimos: abaixo do piso de 850
    ],
)
def test_a_regua_fora_da_faixa_reprova(cacau, tex):
    passou, texto = _julgar_regua(_regua(cacau, 3, tex))
    assert not passou
    assert "fora de" in texto


def test_a_cacau_no_teto_exato_passa():
    """7/20 = 350 milésimos, o teto exato da Cacau: a faixa é fechada."""
    assert _julgar_regua(_regua(7, 3, 20))[0]


def test_a_regua_sem_um_personagem_ou_com_o_magno_reprova():
    sem_pita = [m for m in _regua(6, 2, 20) if m["co_personagem"] != "pita"]
    assert not _julgar_regua(sem_pita)[0]
    com_magno = _regua(6, 2, 20) + [
        {"co_personagem": "magno", "nu_execucoes": 20, "nu_resolveu": 20}
    ]
    assert not _julgar_regua(com_magno)[0]


def test_a_regua_com_outro_numero_de_repeticoes_reprova():
    """A régua do gamão é a da calibração: 20 repetições por personagem."""
    assert not _julgar_regua(_regua(3, 1, 10, execucoes=10))[0]


def _dia(dt: str, personagem: str, vespera: str | None) -> dict:
    return {
        "dt_dia": date.fromisoformat(dt),
        "co_personagem": personagem,
        "co_personagem_vespera": vespera,
    }


def test_o_rodizio_do_gamao_sem_magno_e_sem_repetir_a_vespera_passa():
    dias = [_dia("2026-12-10", "tex", "cacau"), _dia("2026-12-14", "pita", None)]
    passou, texto = portao.julgar_rodizio_do_gamao(dias)
    assert passou
    assert texto.startswith("2 dia(s)")


def test_o_rodizio_do_gamao_com_o_magno_reprova():
    passou, texto = portao.julgar_rodizio_do_gamao([_dia("2026-12-10", "magno", "tex")])
    assert not passou
    assert "Magno" in texto


def test_o_rodizio_do_gamao_repetindo_a_vespera_reprova():
    """A véspera é de QUALQUER jogo: o mesmo adversário dois dias seguidos reprova."""
    passou, texto = portao.julgar_rodizio_do_gamao([_dia("2026-12-10", "tex", "tex")])
    assert not passou
    assert "vespera" in texto


def test_a_curadoria_pede_um_aprovado_de_cada_tipo_no_ar():
    todos = {tipo: 1 for tipo in portao.TIPOS_DO_GAMAO_NO_AR}
    assert portao.julgar_curadoria_do_gamao(todos)[0]
    sem_pilha = {**todos, "gamao_pilha": 0}
    passou, texto = portao.julgar_curadoria_do_gamao(sem_pilha)
    assert not passou
    assert "gamao_pilha" in texto


def test_o_tirar_nao_e_cobrado_na_curadoria():
    """§8zzzz105: o `gamao_tirar` está fora do ar, e o portão 3 não o pede."""
    assert "gamao_tirar" not in portao.TIPOS_DO_GAMAO_NO_AR
    assert set(portao.TIPOS_DO_GAMAO_NO_AR) == {
        "gamao_comer",
        "gamao_trancar",
        "gamao_escapar",
        "gamao_pilha",
    }


def test_a_posicao_do_gamao_e_cobrada_pelo_texto_e_pelo_gnubg_id():
    """O gamão não tem `vez_de` (a vez está no texto): cobra-se `fen` e `gnubg_id`."""
    sql = " ".join(portao.SQL_POSICOES_INCOMPLETAS.split())
    assert "co_jogo = 'gamao' AND NOT (jsonb_exists(js_posicao_inicial, 'fen')" in sql
    assert "jsonb_exists(js_posicao_inicial, 'gnubg_id')" in sql


def test_a_consulta_do_gamao_deixa_os_descartados_de_fora():
    sql = " ".join(portao.SQL_DESAFIOS_DO_GAMAO.split())
    assert "v.co_jogo = 'gamao'" in sql
    assert "v.co_curadoria <> 'descartado'" in sql
    # A véspera é o dia anterior, de qualquer jogo (sem filtro de co_jogo).
    assert "WHERE d2.dt_dia = d.dt_dia - 1" in sql


@pytest.mark.parametrize("como_texto", [False, True])
def test_a_partida_do_gamao_passa_no_ingestor(como_texto):
    """O corpo do portão é o de uma partida de desafio que o ingestor aceita (I-8):
    `desafio`, a pessoa começa, sem rolada de abertura, com a versão do motor que
    o app grava. Com o JSONB chegando como texto também."""
    from api.sincronizacao.repositorio import _problemas_da_partida_gamao

    modalidade = contrato_gamao.modalidades_declaradas()[0]
    posicao = {
        "fen": contrato_gamao.posicao_inicial(modalidade),
        "gnubg_id": "4HPwATDgc/ABMA:cAkgAAAAAAAE",
    }
    dia = {
        "co_jogo": "gamao",
        "co_modalidade": modalidade,
        "js_posicao_inicial": json.dumps(posicao) if como_texto else posicao,
        "nu_semente": 1834471023,
    }
    corpo = portao.partida_do_portao(dia)
    assert corpo["co_variante"] == modalidade
    gamao = corpo["gamao"]
    assert _problemas_da_partida_gamao(gamao) == []
    assert gamao["co_inicio"] == "desafio"
    assert gamao["co_posicao_inicial"] == posicao["fen"]
    assert gamao["co_jogador_inicial"] == 1
    assert gamao["nu_roladas_abertura"] == 0
    assert gamao["co_dados_abertura"] is None
    assert gamao["co_versao_motor"] == contrato_gamao.versao_do_motor()
    assert gamao["co_versao_motor"].startswith("rust_")


def test_o_gamao_chega_a_conferencia(monkeypatch):
    assert _rodar_main(monkeypatch, ["--jogo", "gamao"]) == {
        "com_escrita": True,
        "jogo": "gamao",
        "com_curadoria": False,
    }


def test_o_portao_3_do_gamao_chega_a_conferencia(monkeypatch):
    assert _rodar_main(monkeypatch, ["--jogo", "gamao", "--com-curadoria"]) == {
        "com_escrita": True,
        "jogo": "gamao",
        "com_curadoria": True,
    }


@pytest.mark.parametrize("argumentos", [["--com-curadoria"], ["--jogo", "xadrez", "--com-curadoria"]])
def test_com_curadoria_so_existe_com_o_gamao(monkeypatch, argumentos):
    with pytest.raises(SystemExit):
        _rodar_main(monkeypatch, argumentos)


def test_o_gamao_e_o_unico_com_curadoria_no_portao_3():
    """§8zzzz101 item 2: só o gamão nasce candidato (a mesma lista do job)."""
    from job import gravacao

    assert portao.JOGOS_COM_CURADORIA_NO_PORTAO_3 == ("gamao",)
    assert set(portao.JOGOS_COM_CURADORIA_NO_PORTAO_3) == set(
        gravacao.JOGOS_QUE_NASCEM_CANDIDATOS
    )


def test_os_cadeados_do_gamao_sao_os_nove():
    """Por extenso, como os do Quatro e os do xadrez."""
    assert portao.CADEADOS_POR_JOGO["gamao"] == [
        "tests/unitarios/test_contrato_gamao.py",
        "tests/unitarios/test_feitos_gamao.py",
        "tests/unitarios/test_jogador_gamao.py",
        "tests/unitarios/test_ingestor_gamao.py",
        "tests/unitarios/test_calibrar_desafio_gamao.py",
        "tests/unitarios/test_receitas_do_gamao.py",
        "tests/unitarios/test_adocao_nao_muda_a_fila.py",
        "tests/unitarios/test_painel_gamao.py",
        "tests/unitarios/test_gamao_versao_antiga_1_6_1.py",
    ]


# ── A condição (e) inteira, contra um banco falso e o executável de verdade ──


class _MotorFalso:
    """O `engine` do SQLAlchemy, só no que a condição (e) usa: `connect()`.

    Devolve sempre a MESMA `FakeSessaoSQL`, que responde por trecho de SQL.
    `asynccontextmanager` transforma a função geradora num `async with`.
    """

    def __init__(self, sessao: FakeSessaoSQL) -> None:
        self.sessao = sessao

    def connect(self):
        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def _conexao():
            yield self.sessao

        return _conexao()


@pytest.fixture(scope="module")
def desafio_do_gamao():
    """Um desafio de gamão de verdade, gerado pelo job (com menos repetições, o
    mesmo atalho do `test_painel_gamao.py`), como o portão o lê do banco."""
    from job import gerador_gamao
    from job.tipos_de_desafio import RECEITAS
    from motores.gamao import jogador_gamao as jg

    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")
    regras = {**REGRAS_DO_GAMAO, "sequencias": 6}
    with jg.JogadorGamao() as motor:
        candidato = gerador_gamao.candidatos_do_gamao(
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
    return {
        "dt_dia": date(2026, 12, 20),
        "id_desafio": "g1",
        "co_tipo_desafio": "gamao_comer",
        "co_curadoria": "candidato",
        "co_personagem": candidato.co_personagem,
        "co_modalidade": "tradicional",
        # Como texto, como o driver às vezes devolve o JSONB.
        "js_posicao_inicial": json.dumps(candidato.js_posicao_inicial),
        "js_solucao": json.dumps(candidato.js_solucao),
        "js_chegada": json.dumps(candidato.js_chegada),
        "nu_semente": candidato.nu_semente,
        "co_personagem_vespera": "tex",
    }


async def _rodar_condicao_e(dias, regua, *, com_curadoria=False) -> portao.Relatorio:
    sessao = FakeSessaoSQL(
        respostas={
            "v.co_jogo = 'gamao'": dias,
            "FROM desafio.vw002_medicao_regua": regua,
        }
    )
    relatorio = portao.Relatorio()
    await portao._condicao_e_gamao(relatorio, _MotorFalso(sessao), com_curadoria=com_curadoria)
    return relatorio


CONDICAO_E = "(e) o desafio do gamao: calibrado, reproduzido e no rodizio"


@pytest.mark.asyncio
async def test_a_condicao_e_fecha_com_um_desafio_de_verdade(desafio_do_gamao):
    """A régua nas faixas, o gabarito REPRODUZIDO pelo executável e o rodízio."""
    relatorio = await _rodar_condicao_e([desafio_do_gamao], _regua(5, 3, 20))
    assert relatorio.fechou(CONDICAO_E), relatorio.condicoes[CONDICAO_E]
    textos = [texto for _, texto in relatorio.condicoes[CONDICAO_E]]
    assert any("o gabarito reproduzido" in t for t in textos), textos


@pytest.mark.asyncio
async def test_a_condicao_e_reprova_um_gabarito_com_outra_semente(desafio_do_gamao):
    """Outra semente = outros dados: o gabarito gravado não se reproduz."""
    torto = {**desafio_do_gamao, "nu_semente": desafio_do_gamao["nu_semente"] ^ 1}
    relatorio = await _rodar_condicao_e([torto], _regua(5, 3, 20))
    assert not relatorio.fechou(CONDICAO_E)


@pytest.mark.asyncio
async def test_a_condicao_e_com_curadoria_pede_os_quatro_tipos_aprovados(desafio_do_gamao):
    """Um só aprovado (o comer) não fecha o portão 3: faltam os outros três."""
    aprovado = {**desafio_do_gamao, "co_curadoria": "aprovado"}
    relatorio = await _rodar_condicao_e([aprovado], _regua(5, 3, 20), com_curadoria=True)
    assert not relatorio.fechou(CONDICAO_E)
    reprovado = [t for passou, t in relatorio.condicoes[CONDICAO_E] if not passou]
    assert len(reprovado) == 1 and "gamao_trancar" in reprovado[0]


@pytest.mark.asyncio
async def test_a_condicao_e_sem_desafio_de_gamao_reprova():
    """O `des` ainda sem o gamão: (e) reprova, e o portão sai diferente de 0."""
    relatorio = await _rodar_condicao_e([], [])
    assert not relatorio.fechou(CONDICAO_E)


@pytest.mark.asyncio
async def test_o_dia_conferido_do_gamao_e_so_o_aprovado():
    """A API só serve `aprovado`: no portão 3, (c) lê um gamão aprovado."""
    sessao = FakeSessaoSQL()
    await portao._dia_conferido(sessao, hoje=HOJE, jogo="gamao")
    ((sql, _),) = sessao.executadas
    assert "v.co_curadoria = 'aprovado'" in sql
    # E os outros jogos em adoção continuam como antes (prova da F-27).
    sessao = FakeSessaoSQL()
    await portao._dia_conferido(sessao, hoje=HOJE, jogo="xadrez")
    ((sql, _),) = sessao.executadas
    assert "co_curadoria = 'aprovado'" not in sql
