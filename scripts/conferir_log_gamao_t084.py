r"""UMA PARTIDA DE GAMAO DO APP CHEGA AO SERVIDOR (spec 014, T084) - medido contra o
`des`, sem deixar rastro.

O evento enviado e o que o app gravou (`tests/dados/partida_gamao_do_app.json`,
escrito pelo servico de log de verdade, num teste do frontend). Ele entra pela rota
que o app usa (`POST /v1/sincronizacao/eventos`), com o codigo desta branch, e vai ao
Postgres do `des`: so ele responde se cada `CHECK` e cada chave estrangeira da 0042
aceita a partida.

  (a) a API aceita o evento, sem falha nem rejeicao;
  (b) a partida, cada vez e as recusas estao no `jogo_gamao`, lidas pelas views, e
      nenhum codigo caiu no 9999;
  (c) enviar de novo nao duplica nada;
  (d) depois do ROLLBACK, nada ficou no `des` (lido por conexao nova).

⛔ So no `des`: le `DATABASE_URL_DES` e confere o host antes de abrir a transacao.
Nunca imprime a URL.

    .venv\Scripts\python scripts\conferir_log_gamao_t084.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

RAIZ_BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_BACKEND))

# O console do Windows e cp1252; sem isto, caracteres especiais quebram o print.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from scripts.conferir_portao_t050 import Relatorio, url_do_des  # noqa: E402
from scripts.identificar_banco import _nomear_ambiente  # noqa: E402

AMOSTRA = RAIZ_BACKEND / "tests" / "dados" / "partida_gamao_do_app.json"
CABECALHOS = {"X-App-Version": "1.7.0", "X-Platform": "android", "Accept-Language": "pt-BR"}

C_A = "(a) a API aceita a partida que o app gravou"
C_B = "(b) a partida, as vezes e as recusas no `jogo_gamao`, sem nenhum 9999"
C_C = "(c) o reenvio nao duplica"
C_D = "(d) nada ficou no `des`"


def _evento_novo() -> dict:
    """O evento da amostra com identificadores novos (os dela poderiam ja existir)."""
    evento = json.loads(AMOSTRA.read_text(encoding="utf-8"))
    evento["co_evento"] = str(uuid.uuid4())
    evento["payload"]["partida"]["id_partida"] = str(uuid.uuid4())
    for jogada in evento["payload"]["jogadas"]:
        jogada["id_jogada"] = str(uuid.uuid4())
    return evento


async def conferir() -> int:
    """Roda as quatro condicoes; 0 so se todas passarem."""
    url = url_do_des()
    ambiente, explicacao = _nomear_ambiente(url)
    if ambiente != "DES":
        raise SystemExit(f"⛔ o banco nao e o `des` ({ambiente}: {explicacao}).")
    print(f"banco: DES ({explicacao})")
    os.environ["DATABASE_URL"] = url
    os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

    # Importados so agora: a API le o `DATABASE_URL` ao ser carregada.
    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession

    from api.main import app
    from api.nucleo.banco import engine as motor
    from api.nucleo.banco import obter_sessao
    from api.nucleo.dependencias import usuario_atual
    from api.nucleo.seguranca_firebase import IdentidadeFirebase

    relatorio = Relatorio()
    uid = f"t084-{uuid.uuid4()}"
    evento = _evento_novo()
    id_partida = evento["payload"]["partida"]["id_partida"]
    esperadas = len(evento["payload"]["jogadas"])
    recusas = len(evento["payload"]["partida"]["gamao"]["recusas"])

    async with motor.connect() as conexao:
        transacao = await conexao.begin()

        async def sessao_dentro_da_transacao():
            # Cada "commit" da API vira um ponto de retorno dentro da transacao de
            # fora, que no fim e desfeita inteira.
            async with AsyncSession(
                bind=conexao, join_transaction_mode="create_savepoint", expire_on_commit=False
            ) as sessao:
                yield sessao

        app.dependency_overrides[obter_sessao] = sessao_dentro_da_transacao
        app.dependency_overrides[usuario_atual] = lambda: IdentidadeFirebase(
            uid=uid, provedor="google.com", nome="T084"
        )

        async def contar() -> tuple[int, int, int, int]:
            """(partidas, vezes, recusas, codigos desconhecidos) desta partida."""
            linha = await conexao.execute(
                text(
                    """
                    SELECT (SELECT count(*) FROM jogo_gamao.vw001_partida WHERE id_partida = :id),
                           (SELECT count(*) FROM jogo_gamao.vw002_jogada g
                              JOIN partida.tb002_jogada j USING (id_jogada) WHERE j.id_partida = :id),
                           (SELECT count(*) FROM jogo_gamao.vw003_recusa WHERE id_partida = :id),
                           (SELECT count(*) FROM jogo_gamao.tb002_jogada g
                              JOIN partida.tb002_jogada j USING (id_jogada)
                             WHERE j.id_partida = :id
                               AND 9999 IN (g.nu_situacao_vez, coalesce(g.nu_acao, 0),
                                            coalesce(g.nu_motivo_parada_busca, 0)))
                         + (SELECT count(*) FROM jogo_gamao.tb003_recusa
                             WHERE id_partida = :id AND nu_regra = 9999)
                         + (SELECT count(*) FROM jogo_gamao.tb001_partida
                             WHERE id_partida = :id
                               AND 9999 IN (nu_inicio, coalesce(nu_motivo_fim, 0)))
                    """
                ),
                {"id": id_partida},
            )
            return tuple(linha.one())  # type: ignore[return-value]

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://t084",
                headers={"Authorization": "Bearer t084", **CABECALHOS},
            ) as cliente:
                conta = await cliente.post(
                    "/v1/conta/sessao",
                    json={"no_exibicao": "T084", "ic_idade_minima_declarada": True, "co_idioma_preferido": "pt"},
                )
                resposta = await cliente.post("/v1/sincronizacao/eventos", json={"eventos": [evento]})
                corpo = resposta.json()
                aceita = (
                    conta.status_code == 200
                    and resposta.status_code == 200
                    and not corpo.get("falhas")
                    and not corpo.get("rejeitados")
                )
                relatorio.anotar(C_A, aceita, f"conta {conta.status_code}, evento {resposta.status_code}: {corpo}")

                achado = await contar()
                relatorio.anotar(
                    C_B,
                    achado == (1, esperadas, recusas, 0),
                    "partidas, vezes, recusas, desconhecidos: "
                    f"{achado}; esperado {(1, esperadas, recusas, 0)}",
                )

                await cliente.post("/v1/sincronizacao/eventos", json={"eventos": [evento]})
                de_novo = await contar()
                relatorio.anotar(C_C, de_novo == achado, f"depois do reenvio: {de_novo}")
        finally:
            app.dependency_overrides.clear()
            await transacao.rollback()

    async with motor.connect() as outra:
        ficou = (
            await outra.execute(
                text(
                    "SELECT (SELECT count(*) FROM conta.vw001_usuario WHERE co_identidade_externa = :uid)"
                    " + (SELECT count(*) FROM jogo_gamao.tb001_partida WHERE id_partida = :id)"
                ),
                {"uid": uid, "id": id_partida},
            )
        ).scalar_one()
    relatorio.anotar(C_D, ficou == 0, f"{ficou} linha(s) depois do ROLLBACK")
    await motor.dispose()
    return 0 if relatorio.imprimir() else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(conferir()))
