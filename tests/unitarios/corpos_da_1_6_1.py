"""Os corpos EXATOS que o app 1.6.1 manda à sincronização, e a fotografia do que o
ingestor faz com eles (spec 014, T911, F-23).

Não é arquivo de teste: é a peça comum ao teste (`test_ingestor_1_6_1.py`) e ao
script que fotografa o ingestor da `main` (`scripts/fotografar_ingestor_da_main.py`).
Os dois TÊM de montar os mesmos corpos e gravar os comandos do mesmo jeito, ou a
comparação provaria nada.

O CORPO: `ServicoLogPartida._montarPayload` da `main` do app (a 1.6.1+21,
`lib/core/partidas/servico_log_partida.dart`), com a extensão de cada jogo como
os testes de contrato de cada um a escrevem (`test_contrato_extensao_<jogo>.py`).
A 1.6.1 tem cinco jogos, e cada um sobe com a chave dele.

A FOTOGRAFIA: cada comando SQL que `gravar_evento` executa, com os parâmetros,
numa sessão que anota tudo, e com as dimensões respondidas por uma tabela fixa
(sem banco). O `id_recusa` (um `uuid4` sorteado no ingestor) vira um marcador.
"""

from __future__ import annotations

import json
import re
import zlib
from contextlib import contextmanager
from typing import Any, Iterator

from api.sincronizacao import dimensoes
from tests.unitarios.test_contrato_extensao_damas import EXTENSAO_JOGADA_DAMAS, EXTENSAO_PARTIDA_DAMAS
from tests.unitarios.test_contrato_extensao_quatro import (
    EXTENSAO_JOGADA_CPU as JOGADA_QUATRO,
    EXTENSAO_PARTIDA_QUATRO,
)
from tests.unitarios.test_contrato_extensao_velha import EXTENSAO_PONTINHOS, EXTENSAO_VELHA
from tests.unitarios.test_contrato_extensao_xadrez import (
    EXTENSAO_JOGADA_CPU as JOGADA_XADREZ,
    EXTENSAO_PARTIDA_XADREZ,
)

DONO = "3fc7be86-c396-4167-ad30-8d7048521ad9"

#: Por jogo: (a variante, a extensão da partida ou `None`, a extensão da jogada).
#: Os cinco jogos da 1.6.1, com a chave da extensão de cada um.
JOGOS_DA_1_6_1: dict[str, tuple[str, dict | None, dict]] = {
    "pontinhos": ("4x3", None, EXTENSAO_PONTINHOS),
    "velha": ("3x3", None, EXTENSAO_VELHA),
    "damas": ("brasileira", EXTENSAO_PARTIDA_DAMAS, EXTENSAO_JOGADA_DAMAS),
    "quatro": ("classico", EXTENSAO_PARTIDA_QUATRO, JOGADA_QUATRO),
    "xadrez": ("tradicional", EXTENSAO_PARTIDA_XADREZ, JOGADA_XADREZ),
}


def corpo_da_1_6_1(co_jogo: str) -> dict[str, Any]:
    """O evento de uma partida do [co_jogo], com as chaves e a ordem do
    `_montarPayload` da 1.6.1: as opcionais que o app só manda quando têm valor
    (`co_resultado`, `qt_usos_poder`, `nu_lance`, a vez cancelada) vêm, cada uma,
    no caso em que o app as manda."""
    variante, ext_partida, ext_jogada = JOGOS_DA_1_6_1[co_jogo]
    id_partida = f"0000{zlib.crc32(co_jogo.encode()):08x}-0000-4000-8000-000000000001"
    partida: dict[str, Any] = {
        "id_partida": id_partida,
        "co_jogo": co_jogo,
        "co_variante": variante,
        "co_modo": "vs_cpu",
        "co_dificuldade": "normal",
        "nu_placar_j1": 1,
        "nu_placar_j2": 0,
        "ic_pontua": True,
        "co_status": "concluida",
        "co_resultado": "venceu_j1",
        "co_lote_migracao": None,
        "dh_inicio": "2026-12-08T14:00:00.000Z",
        "dh_fim": "2026-12-08T14:06:00.000Z",
        "nu_offset_minuto_j1": -180,
        "nu_offset_minuto_j2": None,
        "qt_usos_poder": 1,
    }
    if ext_partida is not None:
        partida[co_jogo] = ext_partida
    jogadas = [
        {
            "id_jogada": f"{id_partida[:-1]}2",
            "nu_ordem": 1,
            "nu_jogador": 1,
            "dh_jogada": "2026-12-08T14:00:05.000Z",
            "nu_timer_ms": None,
            "nu_tempo_decisao_ms": 4100,
            "co_origem_decisao": "humano",
            "nu_lance": 1,
            co_jogo: ext_jogada,
        },
        {
            "id_jogada": f"{id_partida[:-1]}3",
            "nu_ordem": 2,
            "nu_jogador": 1,
            "dh_jogada": "2026-12-08T14:00:09.000Z",
            "nu_timer_ms": None,
            "nu_tempo_decisao_ms": 2900,
            "co_origem_decisao": "humano",
            "ic_cancelada": True,
            "co_poder": "voltar_jogada",
            "dh_cancelamento": "2026-12-08T14:00:12.000Z",
            co_jogo: ext_jogada,
        },
    ]
    xp = [
        {"co_tipo_xp": "resultado", "nu_xp": 30, "co_referencia": None},
        {"co_tipo_xp": "vitoria", "nu_xp": 10, "co_referencia": None},
    ]
    return {
        "co_evento": f"ev-1-6-1-{co_jogo}",
        "co_tipo": "partida",
        "payload": {"partida": partida, "jogadas": jogadas, "xp": xp},
    }


class _Resultado:
    def __init__(self, linha: Any, linhas: list[Any] | None = None) -> None:
        self._linha = linha
        self._linhas = list(linhas or [])

    def first(self) -> Any:
        return self._linha

    def all(self) -> list[Any]:
        return self._linhas

    def scalar(self) -> Any:
        return self._linha[0] if self._linha else None


class SessaoQueAnota:
    """Anota cada comando, e responde o mínimo para o `gravar_evento` seguir: a
    partida nova (`RETURNING` com `xmax = 0`), a jogada, e os tipos de XP."""

    def __init__(self) -> None:
        self.comandos: list[tuple[str, dict[str, Any]]] = []

    async def execute(self, comando: Any, parametros: dict[str, Any] | None = None) -> _Resultado:
        sql = str(comando)
        params = dict(parametros or {})
        self.comandos.append((sql, params))
        if "INSERT INTO partida.tb001_partida" in sql:
            return _Resultado((params.get("id_partida"), True))
        if "INSERT INTO partida.tb002_jogada" in sql:
            return _Resultado((params.get("id_jogada"),))
        if "FROM partida.vw902_tipo_xp" in sql:
            return _Resultado(
                None,
                [("resultado", 1), ("sequencia", 2), ("vitoria", 3), ("derrota", 4),
                 ("empate", 5), ("participacao", 6), ("bonus", 7)],
            )
        return _Resultado(None)


@contextmanager
def dimensoes_fixas() -> Iterator[None]:
    """Troca a leitura do banco por uma tabela fixa: cada código vira um número
    estável (o CRC32 dele), e o vazio vira `None`. Os dois ingestores (o da `main`
    e o desta branch) importam o MESMO módulo `dimensoes`, e por isso a troca vale
    para os dois."""
    original = dimensoes.resolver

    async def resolver(_sessao: Any, _dimensao: str, valor: Any):
        if valor is None or valor == "":
            return None, False
        return zlib.crc32(str(valor).encode()) % 900 + 1, False

    dimensoes.resolver = resolver
    try:
        yield
    finally:
        dimensoes.resolver = original


def _normalizar(valor: Any) -> Any:
    """Os parâmetros em JSON comparável (datas em texto, o resto como vier)."""
    return json.loads(json.dumps(valor, default=str, sort_keys=True))


async def fotografar(modulo_repositorio: Any, evento: dict[str, Any]) -> dict[str, Any]:
    """O que o `gravar_evento` de [modulo_repositorio] faz com [evento]: se gravou,
    e cada comando (o SQL com os espaços colapsados, e os parâmetros)."""
    sessao = SessaoQueAnota()
    with dimensoes_fixas():
        gravou = await modulo_repositorio.RepositorioSincronizacao(sessao).gravar_evento(
            id_usuario=DONO, co_evento=evento["co_evento"], payload=evento["payload"]
        )
    comandos = []
    for sql, params in sessao.comandos:
        if "id_recusa" in params:
            params = {**params, "id_recusa": "<uuid4>"}
        comandos.append({"sql": re.sub(r"\s+", " ", sql).strip(), "parametros": _normalizar(params)})
    return {"gravou": gravou, "comandos": comandos}
