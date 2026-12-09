"""Fotografa o que o ingestor da `main` (o que o `prd` roda) faz com os corpos da
1.6.1 (spec 014, T911, F-23).

═══════════════════════════════════════════════════════════════════════════
POR QUE UMA FOTOGRAFIA DA MAIN, E NÃO UM TESTE DE FORMA
═══════════════════════════════════════════════════════════════════════════

A promessa da T048 é "nada muda para a 1.6.1". A prova mais forte é diferencial:
o ingestor da `main` e o desta branch, diante do MESMO corpo, executam os MESMOS
comandos SQL com os MESMOS parâmetros. Este script lê `api/sincronizacao/
repositorio.py` da `origin/main` pelo `git show`, carrega-o como um módulo à parte
(os imports dele resolvem para o código daqui, que só mudou por adição), roda os
corpos de `tests/unitarios/corpos_da_1_6_1.py`, e grava o resultado em
`tests/dados/ingestor_1_6_1_na_main.json`. O teste (`test_ingestor_1_6_1.py`)
compara o ingestor desta branch com o arquivo, sem precisar do `git` (no CI a
`main` pode nem estar no clone).

E, de quebra, a outra travessia: uma partida de GAMÃO de um app mais novo chegando
ao backend da `main`, que não conhece o jogo. A fotografia guarda que ele grava a
partida sem o detalhe, e quantos avisos de extensão desconhecida dá.

COMO SE USA (~2 s; refaça quando a `main` mudar o ingestor)

    .venv\\Scripts\\python scripts\\fotografar_ingestor_da_main.py
"""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
import sys
import types
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from tests.unitarios.corpos_da_1_6_1 import JOGOS_DA_1_6_1, corpo_da_1_6_1, fotografar  # noqa: E402
from tests.unitarios.test_ingestor_gamao import (  # noqa: E402
    EXTENSAO_JOGADA_CPU as JOGADA_GAMAO,
    EXTENSAO_PARTIDA as PARTIDA_GAMAO,
)

DESTINO = RAIZ / "tests" / "dados" / "ingestor_1_6_1_na_main.json"
REFERENCIA = "origin/main"
ARQUIVO = "api/sincronizacao/repositorio.py"


def repositorio_da_main() -> tuple[types.ModuleType, str]:
    """O `repositorio.py` da `origin/main`, carregado como módulo, e o commit."""
    commit = subprocess.run(
        ["git", "rev-parse", "--short=9", REFERENCIA], cwd=RAIZ, capture_output=True, text=True, check=True
    ).stdout.strip()
    fonte = subprocess.run(
        ["git", "show", f"{REFERENCIA}:{ARQUIVO}"], cwd=RAIZ, capture_output=True, check=True
    ).stdout.decode("utf-8")
    modulo = types.ModuleType("api.sincronizacao._repositorio_da_main")
    # `__package__` faz os imports relativos (se houver) resolverem como os do
    # módulo de verdade.
    modulo.__package__ = "api.sincronizacao"
    exec(compile(fonte, f"{REFERENCIA}:{ARQUIVO}", "exec"), modulo.__dict__)
    return modulo, commit


def corpo_de_gamao() -> dict:
    """Uma partida de gamão de um app mais novo (a 1.7.0), no corpo de sempre."""
    evento = corpo_da_1_6_1("xadrez")
    evento["co_evento"] = "ev-1-7-0-gamao"
    partida = evento["payload"]["partida"]
    partida.pop("xadrez")
    partida.update(co_jogo="gamao", co_variante="tradicional", gamao=PARTIDA_GAMAO)
    for jogada in evento["payload"]["jogadas"]:
        jogada.pop("xadrez")
        jogada["gamao"] = JOGADA_GAMAO
    return evento


class _ContaAvisos(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.mensagens: list[str] = []

    def emit(self, registro: logging.LogRecord) -> None:
        self.mensagens.append(registro.getMessage())


async def principal() -> dict:
    modulo, commit = repositorio_da_main()
    corpos = {}
    for co_jogo in JOGOS_DA_1_6_1:
        corpos[co_jogo] = await fotografar(modulo, corpo_da_1_6_1(co_jogo))
    avisos = _ContaAvisos()
    logging.getLogger().addHandler(avisos)
    try:
        gamao = await fotografar(modulo, corpo_de_gamao())
    finally:
        logging.getLogger().removeHandler(avisos)
    return {
        "de_documento": (
            "O que o ingestor da origin/main faz com os corpos da 1.6.1 (spec 014, T911). "
            "GERADO por scripts/fotografar_ingestor_da_main.py - nao edite a mao."
        ),
        "commit_da_main": commit,
        "corpos": corpos,
        "gamao_no_backend_da_main": {
            "gravou": gamao["gravou"],
            "tabelas_tocadas": sorted({c["sql"].split(" INTO ")[1].split()[0]
                                       for c in gamao["comandos"] if " INTO " in c["sql"]}),
            "avisos_de_extensao": [m for m in avisos.mensagens if "'gamao'" in m],
        },
    }


def main() -> int:
    documento = asyncio.run(principal())
    DESTINO.write_text(json.dumps(documento, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    total = sum(len(c["comandos"]) for c in documento["corpos"].values())
    print(f"escrito: {DESTINO} (main {documento['commit_da_main']}, {total} comandos em "
          f"{len(documento['corpos'])} jogos; gamao: {len(documento['gamao_no_backend_da_main']['avisos_de_extensao'])} avisos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
