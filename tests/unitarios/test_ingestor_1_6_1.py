"""O ingestor e a 1.6.1 em campo: nada muda (spec 014, T911, F-23, SC-016).

⚠️ A T048 pôs o ingestor do gamão em `api/sincronizacao/repositorio.py`, que é
código publicado: o `prd` recebe, todo dia, as partidas da 1.6.1 (os cinco jogos
de hoje). Este arquivo prova, por diferença, que elas continuam tendo o MESMO
destino:

1. **O corpo exato da 1.6.1** (`corpos_da_1_6_1.py`, montado como o
   `_montarPayload` da `main` do app), passado ao ingestor desta branch, executa
   os MESMOS comandos SQL, com os MESMOS parâmetros e na mesma ordem, que o
   ingestor da `main` executou (`tests/dados/ingestor_1_6_1_na_main.json`,
   gerado por `scripts/fotografar_ingestor_da_main.py`). A resposta (`gravou`)
   também é a mesma.
2. **A outra travessia:** uma partida de gamão de um app mais novo, chegando a um
   backend que ainda não conhece o gamão (o da `main`), é gravada sem o detalhe,
   com um `warning` por extensão, e nunca é recusada. A fotografia guarda isso.
3. **E neste backend** a mesma partida de gamão passa pela validação de sempre e
   não gera aviso de extensão desconhecida.

⚠️ Falhou o item 1? Leia o diff antes de mexer. Se a `main` mudou o ingestor de
propósito (um merge), refaça a fotografia
(`.venv\\Scripts\\python scripts\\fotografar_ingestor_da_main.py`) e confira que o
commit gravado nela é o da `main` nova. Se a mudança veio desta branch, é
exatamente o que a T911 existe para pegar.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from api.sincronizacao import repositorio as modulo_repositorio
from api.sincronizacao.repositorio import (
    _avisar_extensao_de_partida_desconhecida,
    _avisar_extensao_desconhecida,
)
from api.sincronizacao.validacao import validar_evento
from scripts.fotografar_ingestor_da_main import corpo_de_gamao
from tests.unitarios.corpos_da_1_6_1 import JOGOS_DA_1_6_1, corpo_da_1_6_1, fotografar

FOTOGRAFIA = Path(__file__).resolve().parents[1] / "dados" / "ingestor_1_6_1_na_main.json"


@pytest.fixture(scope="module")
def da_main() -> dict:
    """A fotografia do ingestor da `main`. Ausência é falha, e não motivo para pular."""
    assert FOTOGRAFIA.is_file(), (
        f"falta {FOTOGRAFIA}: rode scripts/fotografar_ingestor_da_main.py"
    )
    return json.loads(FOTOGRAFIA.read_text(encoding="utf-8"))


def test_a_fotografia_cobre_os_cinco_jogos_da_1_6_1(da_main):
    """🔒 Nenhum jogo da 1.6.1 fica de fora da comparação."""
    assert set(da_main["corpos"]) == set(JOGOS_DA_1_6_1) == {
        "pontinhos", "velha", "damas", "quatro", "xadrez",
    }
    # E cada corpo tocou a tabela do próprio jogo na main (o detalhe chegou lá).
    for co_jogo, foto in da_main["corpos"].items():
        assert foto["gravou"] is True, co_jogo
        assert any(f"jogo_{co_jogo}." in c["sql"] for c in foto["comandos"]), co_jogo


@pytest.mark.parametrize("co_jogo", sorted(JOGOS_DA_1_6_1))
async def test_o_corpo_exato_da_1_6_1_tem_o_mesmo_destino_que_na_main(co_jogo, da_main):
    """🔒 Os mesmos comandos, com os mesmos parâmetros, na mesma ordem."""
    agora = await fotografar(modulo_repositorio, corpo_da_1_6_1(co_jogo))
    antes = da_main["corpos"][co_jogo]
    assert agora["gravou"] == antes["gravou"]
    assert len(agora["comandos"]) == len(antes["comandos"]), (
        f"{co_jogo}: {len(antes['comandos'])} comandos na main, {len(agora['comandos'])} aqui"
    )
    for indice, (a, b) in enumerate(zip(antes["comandos"], agora["comandos"])):
        assert b["sql"] == a["sql"], f"{co_jogo}, comando {indice}: o SQL mudou"
        assert b["parametros"] == a["parametros"], f"{co_jogo}, comando {indice}: os parâmetros mudaram"


def test_no_backend_da_main_a_partida_de_gamao_sobe_sem_o_detalhe(da_main):
    """A partida de um app mais novo é ACEITA, sem tocar em `jogo_gamao`, com um
    aviso por extensão (a da partida e a de cada uma das duas vezes)."""
    gamao = da_main["gamao_no_backend_da_main"]
    assert gamao["gravou"] is True
    assert not any(t.startswith("jogo_gamao.") for t in gamao["tabelas_tocadas"])
    assert "partida.tb001_partida" in gamao["tabelas_tocadas"]
    assert len(gamao["avisos_de_extensao"]) == 3
    assert all("ACEITO" in aviso for aviso in gamao["avisos_de_extensao"])


def test_neste_backend_a_partida_de_gamao_passa_na_validacao_e_e_conhecida(caplog):
    """O outro sentido: a validação de sempre a aceita, e aqui não há aviso."""
    evento = corpo_de_gamao()
    assert validar_evento(evento) is None
    with caplog.at_level(logging.WARNING):
        _avisar_extensao_de_partida_desconhecida(evento["payload"]["partida"])
        for jogada in evento["payload"]["jogadas"]:
            _avisar_extensao_desconhecida(jogada)
    assert caplog.records == []


def test_o_corpo_da_1_6_1_nao_traz_chave_que_a_1_6_1_nao_manda():
    """🔒 O corpo do teste é o da 1.6.1, e não um maior: só as chaves do
    `_montarPayload` dela (mais a extensão do jogo)."""
    chaves_da_partida = {
        "id_partida", "co_jogo", "co_variante", "co_modo", "co_dificuldade",
        "nu_placar_j1", "nu_placar_j2", "ic_pontua", "co_status", "co_resultado",
        "co_lote_migracao", "dh_inicio", "dh_fim", "nu_offset_minuto_j1",
        "nu_offset_minuto_j2", "qt_usos_poder",
    }
    chaves_da_jogada = {
        "id_jogada", "nu_ordem", "nu_jogador", "dh_jogada", "nu_timer_ms",
        "nu_tempo_decisao_ms", "co_origem_decisao", "nu_lance", "ic_cancelada",
        "co_poder", "dh_cancelamento",
    }
    for co_jogo in JOGOS_DA_1_6_1:
        payload = corpo_da_1_6_1(co_jogo)["payload"]
        assert set(payload) == {"partida", "jogadas", "xp"}
        assert set(payload["partida"]) - {co_jogo} <= chaves_da_partida
        for jogada in payload["jogadas"]:
            assert set(jogada) - {co_jogo} <= chaves_da_jogada
