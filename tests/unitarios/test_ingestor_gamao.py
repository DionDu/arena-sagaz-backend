"""O INGESTOR DA EXTENSAO DO GAMAO, do lado do servidor (spec 014, T048).

O app manda a partida pela sincronizacao de sempre, e o jogo entra como a chave
`gamao`, na partida (com as recusas dentro) e em cada jogada, que no gamao e uma
VEZ inteira (`arena-sagaz-frontend/specs/014-jogo-gamao/contracts/extensao-log-gamao.md`).
Este arquivo confere o que o SERVIDOR faz com ela, no molde de
`test_contrato_extensao_xadrez.py`:

- **G-1, app ANTIGO x backend NOVO**: a 1.6.1 nunca manda `gamao`; o evento dela
  continua valendo. (O corpo exato da 1.6.1 e a T911.)
- **G-2, a chave e CONHECIDA**: `gamao` nao gera o aviso de extensao desconhecida.
- **G-3, as dimensoes sao DO GAMAO**: leem pelas views do `jogo_gamao`.
- **G-4, o que o ingestor grava**, com uma sessao que anota cada comando.
- **G-5, nada que o app mande derruba o evento**: cada `CHECK` da 0042 e
  conferido ANTES do INSERT; o que nao cabe perde o detalhe, com aviso.
- **AS INVARIANTES I-1 a I-12** do contrato do log, uma por teste, numa partida
  INTEIRA jogada pelo executavel e montada como o app a monta (`partida_do_app`).
  A I-2 pergunta a rolada ao executavel, a I-4 reaplica as vezes, a I-11 pergunta
  o GNU Backgammon ID e a jogada padrao, e a I-12, a abertura.

Estes testes sao de UNIDADE: nao ha Postgres. Os que jogam pulam com motivo sem o
executavel compilado (`scripts/compilar_motor_gamao.py`).
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import pytest

from api.sincronizacao import dimensoes
from api.sincronizacao import repositorio as modulo_repositorio
from api.sincronizacao.repositorio import (
    _EXTENSOES_CONHECIDAS,
    RepositorioSincronizacao,
    _avisar_extensao_de_partida_desconhecida,
    _avisar_extensao_desconhecida,
    _problemas_da_jogada_gamao,
    _problemas_da_partida_gamao,
)
from api.sincronizacao.validacao import validar_evento
from motores.gamao import contrato_gamao as cg
from motores.gamao import jogador_gamao as jg
from motores.gamao import vetores_gamao as vg
from motores.nucleo.papeis import NivelDeMotor
from tests.unitarios.leitura_de_migracao import sql_do_upgrade, tabelas_do_sql

RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "migrations" / "versions" / "0042_schema_jogo_gamao.py"
SQL_DA_0042 = sql_do_upgrade(MIGRACAO)
TABELAS_DA_0042 = tabelas_do_sql(SQL_DA_0042)
MODALIDADE = cg.modalidades_declaradas()[0]

DIMENSOES_DO_GAMAO = (
    "regra_recusa_gamao",
    "motivo_parada_gamao",
    "inicio_gamao",
    "motivo_fim_gamao",
    "acao_gamao",
    "situacao_vez_gamao",
)


def _linhas_das_dimensoes() -> dict[str, dict[str, int]]:
    """O que cada dimensao do banco responderia: as linhas da 0042, lidas do SQL
    que o `upgrade` executa (e nao copiadas a mao aqui)."""
    linhas: dict[str, dict[str, int]] = {}
    for dimensao in DIMENSOES_DO_GAMAO:
        tabela = dimensoes._DIMENSOES[dimensao][0].replace(".vw", ".tb")
        inicio = SQL_DA_0042.index(f"INSERT INTO {tabela}")
        trecho = SQL_DA_0042[inicio : SQL_DA_0042.index("CREATE TABLE", inicio)]
        linhas[dimensao] = {c: int(n) for n, c in re.findall(r"\(\s*(\d+)\s*,\s*'([a-z_0-9]+)'", trecho)}
    return linhas


LINHAS_DA_0042 = _linhas_das_dimensoes()


# ── Amostras fieis ao contrato (extensao-log-gamao.md §1-§2) ────────────────

POSICAO_INICIAL = cg.posicao_inicial(MODALIDADE)

#: Uma recusa com destino e uma sem (o toque numa pedra, sem destino).
RECUSAS = [
    {"nu_ordem": 7, "nu_sequencia": 1, "co_origem": "13", "co_destino": "7",
     "co_regra": "triangulo_trancado", "dh_recusa": "2026-12-08T12:00:00.000Z"},
    {"nu_ordem": 9, "nu_sequencia": 1, "co_origem": "bar", "co_destino": None,
     "co_regra": "pedra_do_meio_primeiro", "dh_recusa": "2026-12-08T12:01:00.000Z"},
]

EXTENSAO_PARTIDA: dict[str, Any] = {
    "co_versao_motor": "rust_0.7.0",
    "co_versao_contrato": "1.0.0",
    "co_inicio": "tradicional",
    "co_posicao_inicial": POSICAO_INICIAL,
    "co_gnubg_id_inicial": "4HPwATDgc/ABMA:cAkgAAAAAAAE",
    "co_quem_comeca": "sorte",
    "nu_roladas_abertura": 2,
    "co_dados_abertura": "44,26",
    "co_jogador_inicial": -1,
    "co_motivo_fim": "tirou_as_15",
    "nu_semente_partida": 1834471023,
    "js_extra": None,
    "recusas": RECUSAS,
}

#: Uma vez da CPU: a telemetria inteira, com a semente da vez.
EXTENSAO_JOGADA_CPU: dict[str, Any] = {
    "co_jogador": -1,
    "co_posicao_antes": POSICAO_INICIAL[:-1] + "2",
    "co_gnubg_id_antes": "4HPwATDgc/ABMA:MAE7AAAAAAAE",
    "nu_rolada": 4,
    "nu_dado_1": 6, "nu_dado_2": 6,
    "co_movimentos": "1-7,1-7,12-18,12-18",
    "co_jogada_padrao": "24/18 24/18 13/7 13/7",
    "qt_movimentos": 4,
    "co_situacao_vez": "escolheu",
    "qt_pedras_comidas": 0, "qt_entradas_do_meio": 0, "qt_pedras_tiradas": 0,
    "co_acao": "busca_melhor",
    "qt_posicoes_avaliadas": 4873, "nu_profundidade_atingida": 2,
    "co_motivo_parada_busca": "profundidade",
    "nu_tempo_busca_ms": 41, "nu_avaliacao_j1": 35, "nu_semente": 977120443,
    "co_motor_busca": "rust",
    "js_extra": None,
}

#: Uma vez da pessoa SEM JOGADA: texto vazio nas duas escritas, telemetria nula.
EXTENSAO_JOGADA_SEM_JOGADA: dict[str, Any] = {
    **EXTENSAO_JOGADA_CPU,
    "co_jogador": 1,
    "co_movimentos": "", "co_jogada_padrao": "", "qt_movimentos": 0,
    "co_situacao_vez": "sem_jogada",
    "co_acao": None, "qt_posicoes_avaliadas": None, "nu_profundidade_atingida": None,
    "co_motivo_parada_busca": None, "nu_tempo_busca_ms": None, "nu_avaliacao_j1": None,
    "nu_semente": None, "co_motor_busca": None,
}


def _jogada(**extras: Any) -> dict[str, Any]:
    """Uma jogada generica valida, com o que os extras acrescentarem."""
    base = {
        "id_jogada": "33333333-3333-3333-3333-333333333333",
        "nu_ordem": 1,
        "nu_jogador": 1,
        "dh_jogada": "2026-12-08T10:00:00.000",
        "nu_tempo_decisao_ms": 900,
        "co_origem_decisao": "humano",
    }
    base.update(extras)
    return base


def _partida(**extras: Any) -> dict[str, Any]:
    base = {"co_jogo": "gamao", "co_variante": MODALIDADE, "nu_placar_j1": 1, "nu_placar_j2": 0}
    base.update(extras)
    return base


def _evento(jogadas: list[dict[str, Any]], partida: dict[str, Any]) -> dict[str, Any]:
    return {
        "co_evento": "ev-gamao",
        "co_tipo": "partida",
        "payload": {"partida": partida, "jogadas": jogadas, "xp": [{"co_tipo_xp": "resultado", "nu_xp": 75}]},
    }


# ── A sessao que anota, e as dimensoes lidas da 0042 ────────────────────────


class _Resultado:
    def __init__(self, linha: Any) -> None:
        self._linha = linha

    def first(self) -> Any:
        return self._linha


class _SessaoQueAnota:
    """Anota cada comando, sem banco."""

    def __init__(self) -> None:
        self.comandos: list[tuple[str, dict[str, Any]]] = []

    async def execute(self, comando: Any, parametros: dict[str, Any] | None = None):
        sql = str(comando)
        self.comandos.append((sql, parametros or {}))
        if "INSERT INTO partida.tb002_jogada" in sql:
            return _Resultado(("id",))
        return _Resultado(None)

    def parametros_de(self, tabela: str) -> list[dict[str, Any]]:
        """Os parametros de cada INSERT em [tabela], na ordem."""
        return [p for sql, p in self.comandos if f"INSERT INTO {tabela}" in sql]


@pytest.fixture
def dimensoes_da_0042(monkeypatch):
    """Troca a leitura do banco pelas linhas da 0042: o codigo conhecido vira o
    numero dele, o desconhecido vira 9999, e o vazio vira `None`."""

    async def resolver(_sessao, dimensao: str, valor: Any):
        if valor is None or valor == "":
            return None, False
        numero = LINHAS_DA_0042.get(dimensao, {}).get(str(valor))
        if numero is None:
            return dimensoes.NU_DESCONHECIDO, True
        return numero, False

    monkeypatch.setattr(modulo_repositorio.dimensoes, "resolver", resolver)


def _repo(sessao: _SessaoQueAnota) -> RepositorioSincronizacao:
    return RepositorioSincronizacao(sessao)  # type: ignore[arg-type]


# ═══════════════════════════════════════════════════════════════════════════
# G-1 a G-3: o evento, a chave e as dimensoes
# ═══════════════════════════════════════════════════════════════════════════


def test_G1_partida_sem_gamao_continua_valida():
    assert validar_evento(_evento([_jogada()], partida=_partida(co_jogo="xadrez"))) is None


def test_G1_partida_do_gamao_com_as_extensoes_e_valida():
    evento = _evento([_jogada(gamao=EXTENSAO_JOGADA_CPU)], partida=_partida(gamao=EXTENSAO_PARTIDA))
    assert validar_evento(evento) is None


def test_G2_gamao_e_conhecido_e_nao_gera_aviso(caplog):
    assert "gamao" in _EXTENSOES_CONHECIDAS
    with caplog.at_level(logging.WARNING):
        _avisar_extensao_de_partida_desconhecida(_partida(gamao=EXTENSAO_PARTIDA))
        _avisar_extensao_desconhecida(_jogada(gamao=EXTENSAO_JOGADA_CPU))
    assert caplog.records == []


@pytest.mark.parametrize("dimensao", DIMENSOES_DO_GAMAO)
def test_G3_as_dimensoes_leem_pela_view_do_gamao_e_as_colunas_existem(dimensao):
    view, codigo, chave = dimensoes._DIMENSOES[dimensao]
    assert view.startswith("jogo_gamao.vw"), view
    colunas = dict(TABELAS_DA_0042[view.replace(".vw", ".tb")]["colunas"])  # type: ignore[arg-type]
    assert codigo in colunas and chave in colunas


def test_G3_as_dimensoes_nao_colidem_com_as_dos_outros_jogos():
    do_gamao = {dimensoes._DIMENSOES[d][0] for d in DIMENSOES_DO_GAMAO}
    dos_outros = {v[0] for n, v in dimensoes._DIMENSOES.items() if n not in DIMENSOES_DO_GAMAO}
    assert do_gamao.isdisjoint(dos_outros)


# ═══════════════════════════════════════════════════════════════════════════
# G-4: o que o ingestor grava
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_G4_a_partida_vai_inteira_com_os_codigos_traduzidos(dimensoes_da_0042):
    sessao = _SessaoQueAnota()
    await _repo(sessao)._gravar_partida_gamao("p1", EXTENSAO_PARTIDA)
    [p] = sessao.parametros_de("jogo_gamao.tb001_partida")
    assert p == {
        "id_partida": "p1",
        "co_versao_motor": "rust_0.7.0",
        "co_versao_contrato": "1.0.0",
        "nu_inicio": 1,
        "co_posicao_inicial": POSICAO_INICIAL,
        "co_gnubg_id_inicial": "4HPwATDgc/ABMA:cAkgAAAAAAAE",
        "co_quem_comeca": "sorte",
        "nu_roladas_abertura": 2,
        "co_dados_abertura": "44,26",
        "co_jogador_inicial": -1,
        "nu_motivo_fim": 1,
        "nu_semente_partida": 1834471023,
        "js_extra": None,
    }


@pytest.mark.asyncio
async def test_G4_as_recusas_vao_com_e_sem_destino_no_vocabulario_padrao(dimensoes_da_0042):
    sessao = _SessaoQueAnota()
    await _repo(sessao)._gravar_partida_gamao("p1", EXTENSAO_PARTIDA)
    recusas = sessao.parametros_de("jogo_gamao.tb003_recusa")
    regras = LINHAS_DA_0042["regra_recusa_gamao"]
    assert [(r["nu_ordem"], r["co_origem"], r["co_destino"], r["nu_regra"]) for r in recusas] == [
        (7, "13", "7", regras["triangulo_trancado"]),
        (9, "bar", None, regras["pedra_do_meio_primeiro"]),
    ]
    assert recusas[0]["dh_recusa"].year == 2026


@pytest.mark.asyncio
async def test_G4_origem_fora_da_forma_descarta_e_destino_fora_vira_nulo(dimensoes_da_0042, caplog):
    sessao = _SessaoQueAnota()
    recusas = [
        {**RECUSAS[0], "co_origem": "meio", "nu_sequencia": 1},  # a lingua interna, nao a padrao
        {**RECUSAS[0], "co_destino": "fora", "nu_sequencia": 2},
        {**RECUSAS[0], "co_origem": "25", "nu_sequencia": 3},
    ]
    with caplog.at_level(logging.WARNING):
        await _repo(sessao)._gravar_recusas_gamao("p1", recusas)
    gravadas = sessao.parametros_de("jogo_gamao.tb003_recusa")
    assert [(r["nu_sequencia"], r["co_origem"], r["co_destino"]) for r in gravadas] == [(2, "13", None)]
    assert len([r for r in caplog.records if "origem" in r.getMessage()]) == 2


@pytest.mark.asyncio
async def test_G4_a_vez_da_cpu_e_a_vez_sem_jogada(dimensoes_da_0042):
    sessao = _SessaoQueAnota()
    await _repo(sessao)._gravar_jogada_gamao("j1", EXTENSAO_JOGADA_CPU)
    await _repo(sessao)._gravar_jogada_gamao("j2", EXTENSAO_JOGADA_SEM_JOGADA)
    cpu, sem = sessao.parametros_de("jogo_gamao.tb002_jogada")
    assert cpu["nu_situacao_vez"] == LINHAS_DA_0042["situacao_vez_gamao"]["escolheu"]
    assert cpu["nu_acao"] == LINHAS_DA_0042["acao_gamao"]["busca_melhor"]
    assert cpu["nu_motivo_parada_busca"] == LINHAS_DA_0042["motivo_parada_gamao"]["profundidade"]
    assert cpu["co_jogada_padrao"] == "24/18 24/18 13/7 13/7"
    assert sem["nu_situacao_vez"] == LINHAS_DA_0042["situacao_vez_gamao"]["sem_jogada"]
    assert (sem["co_movimentos"], sem["co_jogada_padrao"], sem["qt_movimentos"]) == ("", "", 0)
    assert sem["nu_acao"] is None and sem["qt_posicoes_avaliadas"] is None


@pytest.mark.asyncio
async def test_G4_inicio_ausente_e_codigos_desconhecidos_vao_ao_9999_com_o_texto_cru(dimensoes_da_0042):
    sessao = _SessaoQueAnota()
    partida = {k: v for k, v in EXTENSAO_PARTIDA.items() if k != "co_inicio"}
    partida["co_motivo_fim"] = "desistencia"
    await _repo(sessao)._gravar_partida_gamao("p1", partida)
    [p] = sessao.parametros_de("jogo_gamao.tb001_partida")
    assert p["nu_inicio"] == dimensoes.NU_DESCONHECIDO
    assert p["nu_motivo_fim"] == dimensoes.NU_DESCONHECIDO
    # O inicio AUSENTE vai ao 9999 sem texto cru (nao ha texto a guardar); o
    # motivo DESCONHECIDO guarda o texto, que e a pista do que cadastrar.
    assert json.loads(p["js_extra"]) == {"co_motivo_fim_desconhecido": "desistencia"}


# ═══════════════════════════════════════════════════════════════════════════
# G-5: nada que o app mande derruba o evento
# ═══════════════════════════════════════════════════════════════════════════

#: Uma corrupcao de cada `CHECK` da partida, com o nome dele (a mensagem cita).
CORRUPCOES_DA_PARTIDA = [
    ({"co_gnubg_id_inicial": "4HPwATDgc/ABMA"}, "ck_gamao_gnubg_id_inicial"),
    ({"co_quem_comeca": "cara_ou_coroa"}, "ck_gamao_quem_comeca"),
    ({"nu_roladas_abertura": -1}, "ck_gamao_roladas_abertura"),
    ({"co_quem_comeca": "j1", "co_dados_abertura": None}, "ck_gamao_roladas_so_com_sorte"),
    ({"co_dados_abertura": "47,26"}, "ck_gamao_dados_abertura"),
    ({"co_quem_comeca": "j2", "nu_roladas_abertura": 0}, "ck_gamao_abertura_so_com_sorte"),
    ({"co_dados_abertura": "26"}, "ck_gamao_abertura_conta"),
    ({"co_jogador_inicial": 2}, "ck_gamao_jogador_inicial"),
    ({"nu_semente_partida": None}, "nu_semente_partida"),
]

#: Uma corrupcao de cada `CHECK` da jogada.
CORRUPCOES_DA_JOGADA = [
    ({"co_jogador": 0}, "ck_gamao_jogador"),
    ({"co_gnubg_id_antes": "x"}, "ck_gamao_gnubg_id_antes"),
    ({"nu_rolada": -2}, "ck_gamao_rolada"),
    ({"nu_dado_1": 7}, "ck_gamao_dados"),
    ({"co_jogada_padrao": ""}, "ck_gamao_jogada_padrao"),
    ({"qt_movimentos": 5}, "ck_gamao_qt_movimentos"),
    ({"nu_dado_1": 6, "nu_dado_2": 5, "qt_movimentos": 3}, "ck_gamao_movimentos_da_rolada"),
    ({"co_situacao_vez": "sem_jogada"}, "ck_gamao_sem_jogada"),
    ({"co_motor_busca": "python"}, "ck_gamao_motor_busca"),
    ({"nu_semente": None}, "ck_gamao_semente_da_cpu"),
]


def test_G5_cada_check_da_0042_tem_uma_corrupcao_aqui():
    """O controle: as tabelas de corrupcao cobrem todo `CHECK` das duas tabelas de
    fato (o da recusa e o do lugar, conferido pela forma, em G-4)."""
    nomeados = {n for _, n in CORRUPCOES_DA_PARTIDA + CORRUPCOES_DA_JOGADA}
    for tabela in ("jogo_gamao.tb001_partida", "jogo_gamao.tb002_jogada"):
        checks = {n for n, e in TABELAS_DA_0042[tabela]["constraints"].items() if e == "CHECK"}  # type: ignore[union-attr]
        assert checks <= nomeados, checks - nomeados


@pytest.mark.parametrize("corrupcao,check", CORRUPCOES_DA_PARTIDA, ids=[c for _, c in CORRUPCOES_DA_PARTIDA])
def test_G5_a_partida_corrompida_e_pega(corrupcao, check):
    assert _problemas_da_partida_gamao(EXTENSAO_PARTIDA) == []
    problemas = _problemas_da_partida_gamao({**EXTENSAO_PARTIDA, **corrupcao})
    assert any(check in p for p in problemas), problemas


@pytest.mark.parametrize("corrupcao,check", CORRUPCOES_DA_JOGADA, ids=[c for _, c in CORRUPCOES_DA_JOGADA])
def test_G5_a_jogada_corrompida_e_pega(corrupcao, check):
    assert _problemas_da_jogada_gamao(EXTENSAO_JOGADA_CPU) == []
    assert _problemas_da_jogada_gamao(EXTENSAO_JOGADA_SEM_JOGADA) == []
    problemas = _problemas_da_jogada_gamao({**EXTENSAO_JOGADA_CPU, **corrupcao})
    assert any(check in p for p in problemas), problemas


@pytest.mark.asyncio
async def test_G5_a_partida_que_nao_cabe_perde_o_detalhe_e_guarda_as_recusas(dimensoes_da_0042, caplog):
    sessao = _SessaoQueAnota()
    with caplog.at_level(logging.WARNING):
        await _repo(sessao)._gravar_partida_gamao("p1", {**EXTENSAO_PARTIDA, "co_gnubg_id_inicial": "?"})
    assert sessao.parametros_de("jogo_gamao.tb001_partida") == []
    assert len(sessao.parametros_de("jogo_gamao.tb003_recusa")) == 2
    assert any("NAO foi gravado" in r.getMessage() for r in caplog.records)


@pytest.mark.asyncio
async def test_G5_a_vez_que_nao_cabe_perde_o_detalhe(dimensoes_da_0042, caplog):
    sessao = _SessaoQueAnota()
    with caplog.at_level(logging.WARNING):
        await _repo(sessao)._gravar_jogada_gamao("j1", {**EXTENSAO_JOGADA_CPU, "nu_dado_2": 0})
    assert sessao.parametros_de("jogo_gamao.tb002_jogada") == []
    assert any("ck_gamao_dados" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("coluna,campo,tabela", [
    ("co_posicao_inicial", "co_posicao_inicial", "jogo_gamao.tb001_partida"),
    ("co_posicao_antes", "co_posicao_antes", "jogo_gamao.tb002_jogada"),
    ("co_movimentos", "co_movimentos", "jogo_gamao.tb002_jogada"),
    ("co_jogada_padrao", "co_jogada_padrao", "jogo_gamao.tb002_jogada"),
])
def test_G5_o_tamanho_que_o_ingestor_confere_e_o_da_coluna(coluna, campo, tabela):
    """O teto de cada texto no ingestor e o `VARCHAR(n)` da 0042: um texto de n
    passa, um de n + 1 e pego."""
    tipo = dict(TABELAS_DA_0042[tabela]["colunas"])[coluna]  # type: ignore[arg-type]
    n = int(re.search(r"VARCHAR\((\d+)\)", tipo).group(1))
    if tabela.endswith("tb001_partida"):
        conferir, base = _problemas_da_partida_gamao, EXTENSAO_PARTIDA
    else:
        conferir, base = _problemas_da_jogada_gamao, EXTENSAO_JOGADA_CPU
    assert not [p for p in conferir({**base, campo: "1" * n}) if campo in p]
    assert [p for p in conferir({**base, campo: "1" * (n + 1)}) if campo in p]


# ═══════════════════════════════════════════════════════════════════════════
# AS INVARIANTES I-1 a I-12, numa partida inteira montada como o app a monta
# ═══════════════════════════════════════════════════════════════════════════


def _ou_pula() -> None:
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")


@pytest.fixture(scope="module")
def motor():
    _ou_pula()
    with jg.JogadorGamao() as m:
        yield m


def _semente_da_vez(mestra: int, ordem: int) -> int:
    """A formula do contrato (a mesma do app): ordem a partir de 1."""
    return (mestra + ordem * 2654435761) & 0x7FFFFFFF


def _situacao(motor: jg.JogadorGamao, posicao: str, dados: list[int]) -> str:
    """O que a vez permitia, pela operacao `movimentos` (a da tela)."""
    resposta = motor.movimentos(modalidade=MODALIDADE, posicao=posicao, dados=dados)
    if resposta["sem_jogada"]:
        return "sem_jogada"
    return "sem_escolha" if resposta["sem_escolha"] else "escolheu"


#: Uma partida inteira GRAVADA PELO APP (T084): quem a escreve e
#: `log_gamao_contrato_test.dart`, do frontend, pelo servico de log de verdade. E a
#: copia que pega uma divergencia entre o que o app manda e o que este arquivo
#: imagina que ele manda. Para regravar, ver o fim daquele teste.
PARTIDA_GRAVADA_PELO_APP = RAIZ / "tests" / "dados" / "partida_gamao_do_app.json"


@pytest.fixture(scope="module", params=["montada aqui", "gravada pelo app"])
def partida_do_app(request, motor) -> dict[str, Any]:
    """Uma partida inteira de gamao como o app a envia, de duas fontes: montada
    aqui pelo executavel, e gravada pelo app. Todas as invariantes rodam nas duas."""
    if request.param == "montada aqui":
        return _partida_montada(motor)
    payload = json.loads(PARTIDA_GRAVADA_PELO_APP.read_text(encoding="utf-8"))["payload"]
    vezes = [j["gamao"] for j in payload["jogadas"]]
    ultima = vezes[-1]
    final = motor.aplicar(
        modalidade=MODALIDADE, posicao=ultima["co_posicao_antes"], movimentos=ultima["co_movimentos"].split(",")
    )["posicao"]
    return {"partida": payload["partida"]["gamao"], "vezes": vezes, "posicao_final": final}


def _partida_montada(motor) -> dict[str, Any]:
    """Uma partida INTEIRA com "Sorte", montada como o app a monta: a pessoa (J1)
    joga pela jogada automatica (uma jogada legal sorteada pela semente da vez) e
    o Tex (J2) pela busca. Cada vez leva as duas escritas, pedidas ao motor, e os
    fatos do `aplicar`. Devolve `{"partida": ..., "vezes": [...]}`."""
    mestra = 20_261_208
    abertura = motor.rolar_abertura(modalidade=MODALIDADE, semente=mestra)
    roladas = abertura["roladas"]
    jogador_inicial = 1 if abertura["comeca"] == 1 else -1
    posicao_inicial = POSICAO_INICIAL[:-1] + str(abertura["comeca"])
    partida = {
        "co_versao_motor": cg.versao_do_motor(),
        "co_versao_contrato": cg.versao_do_contrato(),
        "co_inicio": "tradicional",
        "co_posicao_inicial": posicao_inicial,
        "co_gnubg_id_inicial": motor.padrao(modalidade=MODALIDADE, posicao=posicao_inicial)["gnubg_id"],
        "co_quem_comeca": "sorte",
        "nu_roladas_abertura": len(roladas),
        "co_dados_abertura": ",".join(f"{a}{b}" for a, b in roladas),
        "co_jogador_inicial": jogador_inicial,
        "co_motivo_fim": None,
        "nu_semente_partida": mestra,
        "js_extra": None,
        "recusas": [],
    }
    vezes = []
    posicao, dados, rolada = posicao_inicial, abertura["dados"], len(roladas) - 1
    for ordem in range(1, 500):
        da_cpu = posicao.endswith("2")
        situacao = _situacao(motor, posicao, dados)
        semente = _semente_da_vez(mestra, ordem)
        if da_cpu:
            busca = motor.buscar(
                modalidade=MODALIDADE, posicao=posicao, dados=dados, nivel=NivelDeMotor.TEX, semente=semente
            )
            movimentos = busca["movimentos"]
        else:
            busca = None
            movimentos = motor.jogada_automatica(modalidade=MODALIDADE, posicao=posicao, dados=dados, semente=semente)
        padrao = motor.padrao(modalidade=MODALIDADE, posicao=posicao, dados=dados, movimentos=movimentos)
        aplicada = motor.aplicar(modalidade=MODALIDADE, posicao=posicao, movimentos=movimentos)
        fatos = aplicada["fatos"]
        vezes.append({
            "co_jogador": -1 if da_cpu else 1,
            "co_posicao_antes": posicao,
            "co_gnubg_id_antes": padrao["gnubg_id"],
            "nu_rolada": rolada,
            "nu_dado_1": dados[0], "nu_dado_2": dados[1],
            "co_movimentos": ",".join(movimentos),
            "co_jogada_padrao": padrao["jogada"],
            "qt_movimentos": len(movimentos),
            "co_situacao_vez": situacao,
            "qt_pedras_comidas": len(fatos["comidas"]),
            "qt_entradas_do_meio": fatos["entradas_do_meio"],
            "qt_pedras_tiradas": fatos["tiradas"],
            "co_acao": busca["acao"] if busca else None,
            "qt_posicoes_avaliadas": busca["posicoes_avaliadas"] if busca else None,
            "nu_profundidade_atingida": busca["profundidade"] if busca else None,
            "co_motivo_parada_busca": busca["parada"] if busca else None,
            "nu_tempo_busca_ms": busca["tempo_ms"] if busca else None,
            "nu_avaliacao_j1": busca["avaliacao_j1"] if busca else None,
            "nu_semente": semente if busca else None,
            "co_motor_busca": "rust" if busca else None,
            "js_extra": None,
        })
        posicao = aplicada["posicao"]
        if fatos["fim"] is not None:
            partida["co_motivo_fim"] = "tirou_as_15"
            break
        rolada += 1
        dados = motor.rolar(modalidade=MODALIDADE, semente=mestra, numero=rolada)
    assert partida["co_motivo_fim"], "a partida de exemplo nao terminou"
    return {"partida": partida, "vezes": vezes, "posicao_final": posicao}


@pytest.fixture(scope="module")
def gravado(partida_do_app) -> dict[str, Any]:
    """A partida de exemplo passada pelo ingestor: o que ele mandaria ao banco."""
    import asyncio

    async def resolver(_sessao, dimensao: str, valor: Any):
        if valor is None or valor == "":
            return None, False
        numero = LINHAS_DA_0042.get(dimensao, {}).get(str(valor))
        return (dimensoes.NU_DESCONHECIDO, True) if numero is None else (numero, False)

    original = modulo_repositorio.dimensoes.resolver
    modulo_repositorio.dimensoes.resolver = resolver
    try:
        sessao = _SessaoQueAnota()
        repo = _repo(sessao)

        async def gravar():
            await repo._gravar_partida_gamao("p1", partida_do_app["partida"])
            for i, vez in enumerate(partida_do_app["vezes"], 1):
                await repo._gravar_jogada_gamao(f"j{i}", vez)

        asyncio.run(gravar())
    finally:
        modulo_repositorio.dimensoes.resolver = original
    [partida] = sessao.parametros_de("jogo_gamao.tb001_partida")
    return {"partida": partida, "vezes": sessao.parametros_de("jogo_gamao.tb002_jogada")}


def test_a_partida_de_exemplo_cabe_inteira_na_0042(partida_do_app, gravado):
    """Nenhuma vez de uma partida real perde o detalhe: todas vao ao banco."""
    assert _problemas_da_partida_gamao(partida_do_app["partida"]) == []
    assert len(gravado["vezes"]) == len(partida_do_app["vezes"]) > 20


@pytest.mark.asyncio
async def test_o_evento_gravado_pelo_app_passa_inteiro_pelo_ingestor(dimensoes_da_0042, caplog):
    """O evento como sai da fila do app, do envelope a ultima vez: valido, sem
    aviso nenhum, com a partida, cada vez e as duas recusas gravadas."""
    evento = json.loads(PARTIDA_GRAVADA_PELO_APP.read_text(encoding="utf-8"))
    assert validar_evento(evento) is None
    partida, jogadas = evento["payload"]["partida"], evento["payload"]["jogadas"]
    sessao = _SessaoQueAnota()
    with caplog.at_level(logging.WARNING):
        _avisar_extensao_de_partida_desconhecida(partida)
        await _repo(sessao)._gravar_partida_gamao(partida["id_partida"], partida["gamao"])
        for jogada in jogadas:
            await _repo(sessao)._gravar_jogada(partida["id_partida"], jogada)
    assert caplog.records == []
    assert len(sessao.parametros_de("jogo_gamao.tb001_partida")) == 1
    assert len(sessao.parametros_de("jogo_gamao.tb002_jogada")) == len(jogadas) > 20
    assert len(sessao.parametros_de("jogo_gamao.tb003_recusa")) == 2


def test_I1_texto_do_app_vira_numero_da_dimensao(gravado):
    situacoes = LINHAS_DA_0042["situacao_vez_gamao"]
    assert {v["nu_situacao_vez"] for v in gravado["vezes"]} <= set(situacoes.values()) - {9999}
    assert gravado["partida"]["nu_motivo_fim"] == LINHAS_DA_0042["motivo_fim_gamao"]["tirou_as_15"]


def test_I2_os_dados_de_cada_vez_sao_a_rolada_da_semente(motor, gravado, partida_do_app):
    semente = partida_do_app["partida"]["nu_semente_partida"]
    for vez in gravado["vezes"]:
        dados = motor.rolar(modalidade=MODALIDADE, semente=semente, numero=vez["nu_rolada"])
        assert [vez["nu_dado_1"], vez["nu_dado_2"]] == dados, vez["nu_rolada"]


def test_I3_o_numero_da_rolada_segue_a_abertura(gravado, partida_do_app):
    roladas = partida_do_app["partida"]["nu_roladas_abertura"]
    for i, vez in enumerate(gravado["vezes"], 1):
        assert vez["nu_rolada"] == roladas - 1 + (i - 1)


def test_I4_a_posicao_antes_e_a_anterior_com_a_jogada_aplicada(motor, gravado, partida_do_app):
    vezes = gravado["vezes"]
    seguintes = [v["co_posicao_antes"] for v in vezes[1:]] + [partida_do_app["posicao_final"]]
    for vez, seguinte in zip(vezes, seguintes):
        movimentos = vez["co_movimentos"].split(",") if vez["co_movimentos"] else []
        aplicada = motor.aplicar(modalidade=MODALIDADE, posicao=vez["co_posicao_antes"], movimentos=movimentos)
        assert aplicada["posicao"] == seguinte


def test_I5_sem_jogada_se_e_so_se_nenhum_movimento(gravado):
    sem_jogada = LINHAS_DA_0042["situacao_vez_gamao"]["sem_jogada"]
    for vez in gravado["vezes"]:
        assert (vez["nu_situacao_vez"] == sem_jogada) == (vez["qt_movimentos"] == 0)


def test_I6_telemetria_so_na_vez_da_cpu(gravado):
    for vez in gravado["vezes"]:
        da_cpu = vez["co_jogador"] == -1
        telemetria = (vez["qt_posicoes_avaliadas"], vez["nu_acao"], vez["nu_semente"], vez["co_motor_busca"])
        assert all(x is not None for x in telemetria) if da_cpu else all(x is None for x in telemetria)


@pytest.mark.asyncio
async def test_I7_a_vez_desfeita_e_a_rejogada_tem_a_mesma_rolada_e_os_mesmos_dados(
    motor, dimensoes_da_0042, partida_do_app
):
    """O "Voltar jogada": a vez desfeita sobe com `ic_cancelada` (campo GENERICO),
    e a rejogada tem o mesmo `nu_rolada` e os mesmos dados. As duas extensoes
    vao ao banco, e os dados das duas sao a rolada da semente."""
    vez = next(v for v in partida_do_app["vezes"] if v["co_jogador"] == 1 and v["qt_movimentos"] > 0)
    rejogada = dict(vez)
    sessao = _SessaoQueAnota()
    await _repo(sessao)._gravar_jogada_gamao("desfeita", vez)
    await _repo(sessao)._gravar_jogada_gamao("rejogada", rejogada)
    desfeita, nova = sessao.parametros_de("jogo_gamao.tb002_jogada")
    assert (desfeita["nu_rolada"], desfeita["nu_dado_1"], desfeita["nu_dado_2"]) == (
        nova["nu_rolada"], nova["nu_dado_1"], nova["nu_dado_2"]
    )
    semente = partida_do_app["partida"]["nu_semente_partida"]
    assert [nova["nu_dado_1"], nova["nu_dado_2"]] == motor.rolar(
        modalidade=MODALIDADE, semente=semente, numero=nova["nu_rolada"]
    )
    # `ic_cancelada` e `co_poder` sao campos da jogada GENERICA (todo jogo).
    assert {"ic_cancelada", "co_poder"} <= modulo_repositorio._CAMPOS_GENERICOS_DA_JOGADA


def test_I8_a_partida_do_desafio(motor):
    """No desafio: `desafio`, a pessoa comeca (`j1`), zero roladas de abertura e
    sem `co_dados_abertura`. A mesma partida com roladas e reprovada."""
    posicao = POSICAO_INICIAL
    desafio = {
        **EXTENSAO_PARTIDA,
        "co_inicio": "desafio",
        "co_quem_comeca": "j1",
        "nu_roladas_abertura": 0,
        "co_dados_abertura": None,
        "co_jogador_inicial": 1,
        "co_gnubg_id_inicial": motor.padrao(modalidade=MODALIDADE, posicao=posicao)["gnubg_id"],
    }
    assert _problemas_da_partida_gamao(desafio) == []
    assert _problemas_da_partida_gamao({**desafio, "nu_roladas_abertura": 1})
    assert LINHAS_DA_0042["inicio_gamao"]["desafio"] == 3


@pytest.mark.asyncio
async def test_I9_ate_50_recusas_por_partida(dimensoes_da_0042, caplog):
    sessao = _SessaoQueAnota()
    muitas = [{**RECUSAS[0], "nu_ordem": 1, "nu_sequencia": i + 1} for i in range(70)]
    with caplog.at_level(logging.WARNING):
        await _repo(sessao)._gravar_recusas_gamao("p1", muitas)
    assert len(sessao.parametros_de("jogo_gamao.tb003_recusa")) == 50
    assert any("DESCARTADAS" in r.getMessage() for r in caplog.records)


def test_I10_vitoria_na_cara_tem_parada_decidido(gravado):
    """Nos vetores de paridade (os 528 pedidos `buscar` e `jogada_ideal` do
    laboratorio) e na partida de exemplo."""
    casos = [c["resposta"] for c in vg.ler("paridade")["casos"]]
    finais = [r for r in casos if r.get("acao") == "vitoria_na_cara"]
    assert finais and all(r["parada"] == "decidido" for r in finais)
    acao = LINHAS_DA_0042["acao_gamao"]["vitoria_na_cara"]
    decidido = LINHAS_DA_0042["motivo_parada_gamao"]["decidido"]
    for vez in gravado["vezes"]:
        if vez["nu_acao"] == acao:
            assert vez["nu_motivo_parada_busca"] == decidido


def test_I11_as_escritas_padrao_sao_as_do_motor(motor, gravado, partida_do_app):
    """O `gnubg_id` e a jogada padrao gravados = o que o motor escreve para a
    posicao, os dados e os movimentos; o inicial, sem dados e com a vez de quem
    comecou."""
    for vez in gravado["vezes"]:
        movimentos = vez["co_movimentos"].split(",") if vez["co_movimentos"] else []
        padrao = motor.padrao(
            modalidade=MODALIDADE,
            posicao=vez["co_posicao_antes"],
            dados=[vez["nu_dado_1"], vez["nu_dado_2"]],
            movimentos=movimentos,
        )
        assert (vez["co_gnubg_id_antes"], vez["co_jogada_padrao"]) == (padrao["gnubg_id"], padrao["jogada"])
        assert (vez["co_jogada_padrao"] == "") == (vez["co_movimentos"] == "")
    inicial = gravado["partida"]
    assert inicial["co_gnubg_id_inicial"] == motor.padrao(
        modalidade=MODALIDADE, posicao=inicial["co_posicao_inicial"]
    )["gnubg_id"]
    # A vez do texto inicial e a de quem comecou (`/1` = J1 = +1).
    assert inicial["co_posicao_inicial"].endswith("1" if inicial["co_jogador_inicial"] == 1 else "2")


def test_I12_os_dados_da_abertura_sao_as_roladas_da_semente(motor, gravado):
    partida = gravado["partida"]
    abertura = motor.rolar_abertura(modalidade=MODALIDADE, semente=partida["nu_semente_partida"])
    assert partida["co_dados_abertura"] == ",".join(f"{a}{b}" for a, b in abertura["roladas"])
    assert partida["nu_roladas_abertura"] == len(abertura["roladas"])
