"""O PORTAO T050 — as quatro condicoes, medidas contra o `des` de verdade.

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTE SCRIPT EXISTE
═══════════════════════════════════════════════════════════════════════════

A T050 e o portao de aceite do servidor: ⛔ nenhuma tarefa de tela comeca antes
dela. Ela fecha quando, **no ambiente `des`**, as quatro condicoes valem ao mesmo
tempo — e o texto da tarefa manda **registrar** o resultado.

⚠️ **Registrar a mao envelhece calado.** Um relatorio colado no `quickstart.md`
descreve o banco de um dia; no dia seguinte alguem roda o job, limpa a fila ou
troca uma rota, e o texto continua dizendo que esta tudo certo. Este script existe
para o portao poder ser **refeito** em qualquer momento, e nao apenas lembrado.

═══════════════════════════════════════════════════════════════════════════
O QUE ELE FAZ, E O QUE ELE NAO FINGE
═══════════════════════════════════════════════════════════════════════════

Ele sobe o **aplicativo de verdade** (`api.main:app`) em memoria, por
`ASGITransport` — sem abrir porta, sem depender de o Railway estar no ar —, com a
`DATABASE_URL` apontando para o `des`. As rotas consultadas sao as mesmas que o
aplicativo chama.

⚠️ **Uma unica coisa e substituida: a verificacao do token do Firebase.** O
`usuario_atual` passa a devolver a identidade de uma conta que ja existe no `des`,
escolhida pelo proprio script. ⛔ O que NAO e substituido e o `usuario_autenticado`
— ele continua indo ao banco resolver o dono pelo `co_identidade_externa`, que e a
parte que a condicao (c) quer provar. O que se pula e a assinatura do token, que e
do Firebase e nao deste servidor.

⚠️ **Ele ESCREVE no `des`, e DESFAZ o que escreveu** (desde 07/10/2026). A
condicao (c) exige que `POST /v1/desafios/{id}/resolucao` responda com dado vindo
do banco, e essa rota grava. A escrita roda numa transacao do script, as rotas
commitam em *savepoint* dentro dela, e o `ROLLBACK` do fim apaga tudo; o ultimo
passo confere, por uma conexao nova, que a partida do script nao existe.
⛔ **So no `des`**, nunca no `prd`: a URL usada e sempre `DATABASE_URL_DES`, lida
do catalogo fora do Git, e o script **confere os schemas do banco** antes de
escrever.

⚠️ Ate 06/10/2026 a partida e a resolucao de mentira FICAVAM no `des` (placar
1x0, nenhum lance). A auditoria do job seguinte as marcou como `divergente`, e o
job saiu com codigo 1 - foi assim que o rastro foi descoberto.

⛔ **Nunca imprime a URL nem a senha.** Mesma regra de `consultar_des.py`.

═══════════════════════════════════════════════════════════════════════════
COMO SE USA
═══════════════════════════════════════════════════════════════════════════

    .venv\\Scripts\\python scripts\\conferir_portao_t050.py
    .venv\\Scripts\\python scripts\\conferir_portao_t050.py --sem-escrita
    .venv\\Scripts\\python scripts\\conferir_portao_t050.py --jogo quatro
    .venv\\Scripts\\python scripts\\conferir_portao_t050.py --jogo xadrez
    .venv\\Scripts\\python scripts\\conferir_portao_t050.py --jogo gamao
    .venv\\Scripts\\python scripts\\conferir_portao_t050.py --jogo gamao --com-curadoria

⚠️ **O gamao tem um portao a mais, a condicao (e)** (T054 da spec 014,
`contracts/desafio-gamao.md` §6): as tres taxas da calibracao gravadas e nas
faixas do contrato, o executavel REPRODUZINDO o gabarito com a semente, o
adversario sem repetir o da vespera e nunca o Magno. E o desafio dele nasce
`candidato` (`DECISOES-do-dono.md` §8zzzz101 item 2: a aprovacao espera o
tabuleiro desenhado, fase 3), e a API so serve `aprovado`: por isso, sem
`--com-curadoria` (o portao 2), a leitura e o envio da condicao (c) ficam no dia
de hoje, como sem `--jogo`, e o relatorio diz por que. Com `--com-curadoria` (o
portao 3), (c) le e resolve um desafio de gamao APROVADO, e (e) cobra ao menos um
aprovado de cada tipo no ar.

`--jogo` (T121 da spec 010, o portao 4a do Quatro em Linha, R-24) pede as
quatro condicoes **tambem** para um jogo em adocao: (a) cobra o jogo publicado,
no formato dele; (c) le e resolve o desafio publicado **mais proximo de hoje**
daquele jogo (pelo `GET /v1/desafios/{id}` quando ele nao e o de hoje - o envio
da resolucao nao recusa dia futuro, e tudo e desfeito no fim), com a partida
levando a extensao do jogo; e (d) roda tambem os cadeados dele. Sem o
argumento, as quatro condicoes sao as de antes - com uma unica diferenca, em
(a): um jogo em adocao publicado no `des` (o Quatro, depois da T125) nao
reprova mais o portao, que antes exigia exatamente "pontinhos e damas".

`--sem-escrita` roda so as duas leituras e a condicao (d), sem nem abrir a
transacao de escrita. Desde que a escrita passou a ser desfeita ele nao e mais
necessario para proteger o `des`; serve para quando nem uma transacao desfeita e
bem-vinda. ⚠️ Nesse modo a condicao (c) fica **incompleta**, e o relatorio diz
isso — nao a da por boa.

Saida: um relatorio por condicao, e codigo de saida 0 so quando as quatro fecham.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

#: Os jogos do rodizio, que o portao sempre cobra.
JOGOS_DO_RODIZIO = ("pontinhos", "damas")

#: Os jogos que `--jogo` aceita: os de `job.gerador.JOGOS_EM_ADOCAO`.
#:
#: ⚠️ **Escritos aqui, e nao importados do `job`**: este script troca a
#: `DATABASE_URL` antes de importar a API, e importar o job no topo arriscaria
#: carregar o banco com a URL errada. O teste `test_portao_t050_por_jogo.py`
#: confere que as duas listas sao iguais.
JOGOS_EM_ADOCAO = ("quatro", "xadrez", "gamao")

#: O formato da posicao inicial de cada jogo. ⚠️ Um formato trocado abriria o
#: tabuleiro vazio, e o aplicativo nao tem como denunciar isso.
FORMATO_POR_JOGO = {
    "pontinhos": "sequencia_lances",
    "damas": "fen",
    "quatro": "sequencia_lances",
    # ⚠️ O xadrez tambem e `fen`, mas o FEN dele e o do xadrez (contrato §1 da
    # spec 012), e quem o confere e `posicao_inicial._conferir_xadrez`.
    "xadrez": "fen",
    # O gamao (T052 da spec 014) tambem: o texto da posicao vai na chave `fen`,
    # a que a API serve no `tabuleiro` (T911), e quem o confere e
    # `posicao_inicial._conferir_gamao`.
    "gamao": "fen",
}

#: O `co_versao_motor` que o app grava numa partida do Quatro: `dart_` e a
#: `versaoDoMotorQuatro` de `lib/modulos/jogos/quatro/log/versao_do_motor_quatro.dart`.
#: ⚠️ A versao mora no app (o servidor so tem o carimbo dos hashes), entao ela e
#: escrita aqui, e `test_portao_t050_por_jogo.py` a compara com o arquivo do app.
VERSAO_DO_MOTOR_QUATRO_NO_APP = "dart_1.1.1"

#: Os cadeados de cada jogo em adocao, somados aos do bloco em (d) com `--jogo`:
#: o contrato espelhado, a paridade das regras com o app, as medidas, o
#: executavel que joga no servidor e a extensao do log. ⛔ Nenhum deles pula.
CADEADOS_POR_JOGO = {
    "quatro": [
        "tests/unitarios/test_contrato_quatro.py",
        "tests/unitarios/test_regras_quatro_vetores.py",
        "tests/unitarios/test_feitos_quatro.py",
        "tests/unitarios/test_jogador_dart_quatro.py",
        "tests/unitarios/test_contrato_extensao_quatro.py",
    ],
    # O xadrez (T082 da spec 012): o contrato espelhado, a paridade das regras
    # com o app (os vetores do motor), as medidas e o juiz (`feitos_xadrez`), o
    # executavel que joga no servidor, a extensao do log e a posicao publicada.
    "xadrez": [
        "tests/unitarios/test_contrato_xadrez.py",
        "tests/unitarios/test_vetores_paridade_xadrez.py",
        "tests/unitarios/test_feitos_xadrez.py",
        "tests/unitarios/test_jogador_xadrez.py",
        "tests/unitarios/test_contrato_extensao_xadrez.py",
        "tests/unitarios/test_posicao_inicial_xadrez.py",
    ],
    # O gamao (T052 da spec 014; o resto do portao dele e a T054): o contrato
    # espelhado, as medidas e o juiz (`feitos_gamao`), o executavel, o ingestor
    # da extensao do log, e as receitas com a calibracao, a posicao publicada e
    # a auditoria.
    "gamao": [
        "tests/unitarios/test_contrato_gamao.py",
        "tests/unitarios/test_feitos_gamao.py",
        "tests/unitarios/test_jogador_gamao.py",
        "tests/unitarios/test_ingestor_gamao.py",
        "tests/unitarios/test_calibrar_desafio_gamao.py",
        "tests/unitarios/test_receitas_do_gamao.py",
        # A adocao 0 deixa a fila de 365 dias dos outros jogos identica (T908).
        "tests/unitarios/test_adocao_nao_muda_a_fila.py",
        # A curadoria (T053) e o desafio servido a 1.6.1 (T911).
        "tests/unitarios/test_painel_gamao.py",
        "tests/unitarios/test_gamao_versao_antiga_1_6_1.py",
    ],
}

#: Os jogos cuja leitura e envio pela API (condicao c) sao do portao 3.
#:
#: ⚠️ **So o gamao** (`DECISOES-do-dono.md` §8zzzz101 item 2): o desafio dele nasce
#: `candidato` (`job/gravacao.JOGOS_QUE_NASCEM_CANDIDATOS`), a API so serve
#: `aprovado`, e a aprovacao espera o tabuleiro desenhado (T085). Sem
#: `--com-curadoria`, (c) confere o dia de hoje, e o relatorio diz por que.
JOGOS_COM_CURADORIA_NO_PORTAO_3 = ("gamao",)

#: Os quatro tipos do gamao no ar (o `gamao_tirar` esta fora, §8zzzz105): com
#: `--com-curadoria`, ao menos um aprovado de cada.
TIPOS_DO_GAMAO_NO_AR = ("gamao_comer", "gamao_trancar", "gamao_escapar", "gamao_pilha")

#: Os personagens que a regua do gamao tem de trazer, e o adversario que ele
#: nunca tem (R-18).
PERSONAGENS_DA_REGUA_DO_GAMAO = ("cacau", "pita", "tex")


# `parents[1]` e a raiz do backend; `parents[2]`, a raiz do ecossistema.
RAIZ_BACKEND = Path(__file__).resolve().parents[1]
RAIZ_ECOSSISTEMA = RAIZ_BACKEND.parent
sys.path.insert(0, str(RAIZ_BACKEND))

# ⚠️ O console do Windows e cp1252; sem isto, o primeiro emoji derruba o script no
# meio do trabalho. E o mesmo defeito que matava o job em 15/09/2026.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

#: O catalogo dos dois bancos, fora do Git.
CATALOGO = RAIZ_ECOSSISTEMA / "ferramentas" / "debug-bancos" / "ambientes.env"

#: Os cabecalhos que `exigir_cabecalhos` cobra de toda requisicao.
#:
#: ⚠️ Nao sao enfeite: sem eles a rota responde 400, e o script estaria medindo a
#: propria falta de cabecalho em vez da rota. A versao e a do aplicativo em campo.
CABECALHOS = {
    "X-App-Version": "1.2.0",
    "X-Platform": "android",
    "Accept-Language": "pt-BR",
}


def url_do_des() -> str:
    """A URL do `des`, lida do catalogo do ecossistema.

    ⛔ Sempre `DATABASE_URL_DES`. O arquivo tem as duas lado a lado, e e por isso
    que a leitura e por nome exato: um erro de digitacao apontaria para o `prd`.
    """
    if not CATALOGO.exists():
        raise SystemExit(f"⛔ catalogo nao encontrado: {CATALOGO}")

    for linha in CATALOGO.read_text(encoding="utf-8").splitlines():
        chave, _, valor = linha.partition("=")
        if chave.strip() == "DATABASE_URL_DES":
            bruta = valor.strip().strip('"').strip("'")
            if not bruta:
                raise SystemExit("⛔ DATABASE_URL_DES esta vazia no catalogo.")
            return re.sub(
                r"^postgres(ql)?://", "postgresql+asyncpg://", bruta, count=1
            )

    raise SystemExit(f"⛔ DATABASE_URL_DES nao esta em {CATALOGO}")


class Relatorio:
    """Acumula o que cada condicao provou, e se ela fechou.

    Existe para o script nunca imprimir "OK" sem dizer **de que numero** ele saiu:
    um portao que responde sim ou nao, sem o dado, ensina a confiar nele sem
    conferir — e e o dado que envelhece, nao o veredito.
    """

    def __init__(self) -> None:
        self.condicoes: dict[str, list[tuple[bool, str]]] = {}

    def anotar(self, condicao: str, passou: bool, texto: str) -> None:
        self.condicoes.setdefault(condicao, []).append((passou, texto))

    def fechou(self, condicao: str) -> bool:
        linhas = self.condicoes.get(condicao)
        return bool(linhas) and all(passou for passou, _ in linhas)

    def imprimir(self) -> bool:
        tudo = True
        for condicao, linhas in self.condicoes.items():
            ok = self.fechou(condicao)
            tudo = tudo and ok
            print()
            print(f"{'✅' if ok else '⛔'} {condicao}")
            for passou, texto in linhas:
                print(f"   {'·' if passou else '⛔'} {texto}")
        return tudo


async def conferir(*, com_escrita: bool, jogo: str | None = None, com_curadoria: bool = False) -> int:
    """Roda as quatro condicoes e devolve o codigo de saida.

    Args:
        jogo: um jogo de `JOGOS_EM_ADOCAO` para conferir junto (`--jogo`).
            `None` = o portao de antes.
        com_curadoria: o portao 3 do gamao (`--com-curadoria`): (c) le e
            resolve um desafio de gamao APROVADO, e (e) cobra um aprovado de cada
            tipo. Sem ele, (c) fica no dia de hoje (ver `JOGOS_COM_CURADORIA_NO_PORTAO_3`).
    """
    # ⚠️ A configuracao tem de ser trocada ANTES de `api.main` ser importado: o
    # motor do SQLAlchemy nasce no import de `api.nucleo.banco`, lendo a URL de
    # uma vez so. Trocar depois deixaria o aplicativo falando com outro banco.
    os.environ["DATABASE_URL"] = url_do_des()
    os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

    from httpx import ASGITransport, AsyncClient
    from sqlalchemy import text

    from api.main import app
    # ⚠️ O engine chama-se `engine`, e o script o apelida de `motor` para o
    # texto ficar em portugues como o resto do projeto.
    from api.nucleo.banco import engine as motor
    from api.nucleo.dependencias import usuario_atual
    from api.nucleo.seguranca_firebase import IdentidadeFirebase

    relatorio = Relatorio()

    # ── A trava: e o `des` mesmo? ───────────────────────────────────────────
    #
    # ⛔ O script escreve. Antes de escrever, ele pergunta ao proprio banco quem
    # ele e — e a resposta que importa nao e o nome (os dois se chamam `railway`),
    # e sim a **ausencia dos schemas de producao que o `des` nao tem** e a
    # presenca dos dois schemas do desafio, que so existem no `des` hoje.
    async with motor.connect() as conexao:
        schemas = {
            linha[0]
            for linha in (
                await conexao.execute(
                    text(
                        "SELECT schema_name FROM information_schema.schemata "
                        "WHERE schema_name IN ('desafio', 'desafio_dia')"
                    )
                )
            ).fetchall()
        }
    if schemas != {"desafio", "desafio_dia"}:
        raise SystemExit(
            "⛔ este banco nao tem os schemas `desafio` e `desafio_dia`. "
            "O script nao escreve num banco que nao reconhece."
        )

    transporte = ASGITransport(app=app)
    async with AsyncClient(
        transport=transporte, base_url="http://portao", headers=CABECALHOS
    ) as cliente:
        await _condicao_a_o_job_produz(relatorio, motor, jogo=jogo)
        await _condicao_b_calibracao(relatorio, motor)
        # ⚠️ O gamao sem `--com-curadoria`: (c) confere o dia de hoje (ver
        # `JOGOS_COM_CURADORIA_NO_PORTAO_3`), e o relatorio diz por que.
        jogo_da_c = jogo
        if jogo in JOGOS_COM_CURADORIA_NO_PORTAO_3 and not com_curadoria:
            jogo_da_c = None
            relatorio.anotar(
                "(c) as tres leituras servem dado real",
                True,
                f"⚠️ o {jogo} nasce `candidato` e a API so serve `aprovado` "
                "(§8zzzz101 item 2): a leitura e o envio dele sao do portao 3 "
                "(`--com-curadoria`); aqui (c) confere o dia de hoje",
            )
        await _condicao_c_leituras(cliente, relatorio, motor, jogo=jogo_da_c)
        if com_escrita:
            await _condicao_c_escrita(
                cliente, relatorio, motor, app, usuario_atual, IdentidadeFirebase,
                jogo=jogo_da_c,
            )
        else:
            relatorio.anotar(
                "(c) as tres leituras servem dado real",
                False,
                "⚠️ `--sem-escrita`: o POST /resolucao NAO foi exercido, entao "
                "esta condicao esta INCOMPLETA de proposito",
            )

    # A condicao (d) roda o pytest num processo proprio, e por isso fica FORA
    # do `async with`: ela nao usa o banco, e misturar as duas coisas so faria
    # o motor ficar aberto por mais tempo do que precisa.
    _condicao_d_cadeados(relatorio, jogo=jogo)
    # A condicao (e), so do gamao (T054 da spec 014).
    if jogo == "gamao":
        await _condicao_e_gamao(relatorio, motor, com_curadoria=com_curadoria)

    await motor.dispose()
    return 0 if relatorio.imprimir() else 1


async def _condicao_a_o_job_produz(
    relatorio: Relatorio, motor, *, jogo: str | None = None
) -> None:
    """(a) O job produz nos DOIS jogos, e a posicao inicial esta no formato certo.

    ⚠️ **Dois, e nao tres** — decisao do dono em 10/09/2026 (§8g): *"jogo da velha
    nao teremos no desafio pois ele nao tem muita variacao"*. Cobrar tres aqui
    deixaria o portao vermelho para sempre por um requisito que foi revogado.
    """
    from sqlalchemy import text

    condicao = (
        "(a) o job produz nos dois jogos"
        if jogo is None
        else f"(a) o job produz nos dois jogos e em {jogo}"
    )

    async with motor.connect() as conexao:
        linhas = (
            await conexao.execute(
                text(
                    "SELECT v.co_jogo, v.co_formato_posicao, count(*) AS quantos "
                    "  FROM desafio_dia.vw001_desafio_dia d "
                    "  JOIN desafio.vw001_desafio v ON v.id_desafio = d.id_desafio "
                    " GROUP BY 1, 2 ORDER BY 1"
                )
            )
        ).mappings().all()

        # ⚠️ `vez_de` reconstruido: o texto da tarefa cobra que a posicao inicial
        # esteja **completa**, e nao so presente. Uma posicao sem a vez e ambigua,
        # e o aplicativo abriria o tabuleiro com o lado errado a jogar.
        incompletas = (
            await conexao.execute(text(SQL_POSICOES_INCOMPLETAS))
        ).scalar()

    jogos = {linha["co_jogo"] for linha in linhas}
    relatorio.anotar(condicao, *julgar_jogos_publicados(jogos, jogo=jogo))

    # ⚠️ O formato NAO e livre: `sequencia_lances` no Pontinhos e no Quatro, `fen`
    # nas damas (`FORMATO_POR_JOGO`). Um formato trocado abriria o tabuleiro
    # vazio, e o aplicativo nao tem como denunciar isso — ele so nao desenha nada.
    esperado = FORMATO_POR_JOGO
    for linha in linhas:
        certo = esperado.get(linha["co_jogo"]) == linha["co_formato_posicao"]
        relatorio.anotar(
            condicao,
            certo,
            f"{linha['co_jogo']}: {linha['quantos']} publicado(s) em "
            f"`{linha['co_formato_posicao']}`"
            if certo
            else f"⛔ {linha['co_jogo']} publicado em "
            f"`{linha['co_formato_posicao']}`, e o formato e "
            f"`{esperado.get(linha['co_jogo'])}`",
        )

    relatorio.anotar(
        condicao,
        incompletas == 0,
        "toda posicao inicial diz quem resolve (`vez_de`; no xadrez, `cor_da_pessoa`; "
        "no gamao, `fen` e `gnubg_id`)"
        if incompletas == 0
        else f"⛔ {incompletas} posicao(oes) inicial(is) sem `vez_de` "
        "(ou, no xadrez, sem `cor_da_pessoa`; no gamao, sem `fen` ou `gnubg_id`)",
    )

    # ⚠️ As damas rodiziam as quatro modalidades. Com a fila curta nem todas
    # aparecem, entao o que se cobra e que a modalidade **exista** nas damas — o
    # contrario seria dado incompleto num jogo em que a regra muda com ela.
    # ⚠️ O jogo pedido tem modalidade tambem (o Quatro, `tradicional`), e entra
    # na mesma conferencia.
    for co_jogo in ["damas"] + ([jogo] if jogo else []):
        async with motor.connect() as conexao:
            sem_modalidade = (
                await conexao.execute(
                    text(
                        "SELECT count(*) FROM desafio.vw001_desafio "
                        " WHERE co_jogo = :co_jogo "
                        "   AND (co_modalidade IS NULL OR co_modalidade = '')"
                    ),
                    {"co_jogo": co_jogo},
                )
            ).scalar()
        relatorio.anotar(
            condicao,
            sem_modalidade == 0,
            f"toda linha de {co_jogo} declara a modalidade"
            if sem_modalidade == 0
            else f"⛔ {sem_modalidade} linha(s) de {co_jogo} sem modalidade",
        )


#: As posicoes publicadas que nao dizem quem resolve o desafio.
#:
#: ⚠️ **O xadrez nao tem `vez_de`, e e de proposito** (contrato §1 da spec 012):
#: a posicao dele diz a COR da pessoa (`cor_da_pessoa`), e a pessoa e sempre o
#: `+1` da fita (`posicao_inicial.vez_de_quem_resolve`). Cobrar `vez_de` de todo
#: jogo deixaria o portao da 009 vermelho no 1o desafio de xadrez do `des`.
#:
#: ⚠️ **Nem o gamao** (T054 da spec 014): a vez esta no fim do texto da posicao
#: (`/1`, a pessoa), conferida pelo job (`posicao_inicial._conferir_gamao`); o
#: que se cobra dele e o texto na chave `fen` (a que a API serve no `tabuleiro`,
#: T911) e o GNU Backgammon ID.
#:
#: ⚠️ `jsonb_exists(...)` e nao o operador `?`: o driver asyncpg usa `$1` para
#: parametro e nao escapa `?`, entao o operador chega ao Postgres partido ao
#: meio. A funcao faz exatamente a mesma pergunta.
SQL_POSICOES_INCOMPLETAS = """
SELECT count(*) FROM desafio.vw001_desafio
 WHERE js_posicao_inicial IS NULL
    OR (co_jogo NOT IN ('xadrez', 'gamao') AND NOT jsonb_exists(js_posicao_inicial, 'vez_de'))
    OR (co_jogo = 'xadrez' AND NOT jsonb_exists(js_posicao_inicial, 'cor_da_pessoa'))
    OR (co_jogo = 'gamao' AND NOT (jsonb_exists(js_posicao_inicial, 'fen')
                                   AND jsonb_exists(js_posicao_inicial, 'gnubg_id')))
"""


def julgar_jogos_publicados(
    jogos: set[str], *, jogo: str | None = None
) -> tuple[bool, str]:
    """(a) Os jogos publicados no `des` servem? Devolve `(passou, texto)`.

    ⚠️ **Os do rodizio sempre; o pedido, quando houver; e nenhum estranho.**
    Ate a T121 a conta era `jogos == {"pontinhos", "damas"}`, e o primeiro
    desafio do Quatro publicado no `des` deixaria o portao da 009 vermelho para
    sempre. Um jogo em adocao publicado e permitido; um jogo que nao e de nenhuma
    das duas listas (a velha, revogada em §8g) continua reprovando.

    Funcao pura, fora da consulta, para ser testada sem banco.
    """
    exigidos = set(JOGOS_DO_RODIZIO) | ({jogo} if jogo else set())
    permitidos = set(JOGOS_DO_RODIZIO) | set(JOGOS_EM_ADOCAO)
    # `<=` entre conjuntos e "esta contido em".
    passou = exigidos <= jogos and jogos <= permitidos
    if passou:
        return True, f"os jogos publicados sao {sorted(jogos)}"
    return False, (
        f"⛔ esperava {sorted(exigidos)} (e nada fora de {sorted(permitidos)}); "
        f"achei {sorted(jogos)}"
    )


async def _condicao_b_calibracao(relatorio: Relatorio, motor) -> None:
    """(b) A calibracao esta gravada e confere.

    ⛔ **Esta condicao NAO e sobre o conteudo estar bom.** Ela cobra que a regua
    esteja **gravada e conferindo** — pescaria, escada e remedicao sao qualidade
    de conteudo e correm em paralelo. Confundir as duas coisas travou o portao por
    dias em 16/09/2026, e o dono foi quem cobrou a distincao.
    """
    from sqlalchemy import text

    condicao = "(b) a calibracao esta gravada e confere"

    async with motor.connect() as conexao:
        contagens = (
            await conexao.execute(
                text(
                    "SELECT "
                    " (SELECT count(*) FROM desafio.vw002_medicao_regua) AS regua, "
                    " (SELECT count(*) FROM desafio.vw003_feito_desafio) AS feitos, "
                    " (SELECT count(*) FROM desafio.vw903_perfil_dificuldade) AS perfis, "
                    " (SELECT count(*) FROM desafio.vw904_motor) AS motores, "
                    " (SELECT count(*) FROM desafio.vw902_catalogo_feito) AS catalogo"
                )
            )
        ).mappings().first()

        # ⚠️ Uma linha por mascote, **com a versao do perfil**: sem ela, uma
        # remedicao futura nao teria como dizer qual regua produziu qual numero, e
        # dois historicos viram um so.
        sem_versao = (
            await conexao.execute(
                text(
                    "SELECT count(*) FROM desafio.vw002_medicao_regua "
                    " WHERE co_versao_perfil IS NULL OR co_versao_perfil = ''"
                )
            )
        ).scalar()

        # ⚠️ Todo desafio publicado tem de ter a regua medida. Um sem medicao
        # publicaria uma nota que nada sustenta.
        sem_regua = (
            await conexao.execute(
                text(
                    "SELECT count(*) "
                    "  FROM desafio_dia.vw001_desafio_dia d "
                    " WHERE NOT EXISTS ("
                    "   SELECT 1 FROM desafio.vw002_medicao_regua m "
                    "    WHERE m.id_desafio = d.id_desafio)"
                )
            )
        ).scalar()

    for rotulo, quantos in contagens.items():
        relatorio.anotar(
            condicao,
            quantos > 0,
            f"{rotulo}: {quantos} linha(s)"
            if quantos > 0
            else f"⛔ {rotulo} esta VAZIO",
        )
    relatorio.anotar(
        condicao,
        sem_versao == 0,
        "toda medicao de regua declara `co_versao_perfil`"
        if sem_versao == 0
        else f"⛔ {sem_versao} medicao(oes) sem `co_versao_perfil`",
    )
    relatorio.anotar(
        condicao,
        sem_regua == 0,
        "todo desafio publicado tem a regua medida"
        if sem_regua == 0
        else f"⛔ {sem_regua} desafio(s) publicado(s) sem medicao de regua",
    )


def _condicao_d_cadeados(relatorio: Relatorio, *, jogo: str | None = None) -> None:
    """(d) Os cadeados do bloco estao verdes, e nenhum "pulou com motivo".

    ⛔ **Cadeado que pula conta como VERMELHO** — e o defeito que a RF-DES-143a
    existe para corrigir, e o motivo de este script contar os `skipped` em vez de
    olhar so o codigo de saida do pytest.

    ⚠️ O cadeado 5 (contrato de dificuldade do Pontinhos) e do **frontend**, roda
    no `flutter test` e nao cabe aqui: este processo nao tem Flutter. Ele e
    nomeado no relatorio para ninguem contar quatro e achar que sao cinco.
    """
    import subprocess

    condicao = "(d) os cadeados do bloco estao verdes"

    cadeados = [
        "tests/unitarios/test_espelho_laboratorio.py",
        "tests/unitarios/test_catalogo_feito_paridade.py",
        "tests/unitarios/test_uniao_xp_completa.py",
        "tests/unitarios/test_partida_de_desafio_fechada.py",
        "tests/unitarios/test_uma_fonte_de_lances.py",
    ] + CADEADOS_POR_JOGO.get(jogo, [])
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *cadeados],
        cwd=RAIZ_BACKEND,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    saida = (resultado.stdout or "") + (resultado.stderr or "")
    linhas = [linha for linha in saida.splitlines() if linha.strip()]
    ultima = linhas[-1].strip() if linhas else "(sem saida)"

    passou = resultado.returncode == 0
    relatorio.anotar(
        condicao,
        passou,
        "pytest dos cadeados 4, 6, 7, 8 e 9"
        + (f", e os {len(CADEADOS_POR_JOGO[jogo])} de {jogo}" if jogo else "")
        + f": {ultima}"
        if passou
        else f"⛔ pytest falhou: {ultima}",
    )

    # ⛔ A contagem de pulados e a parte que importa: um `skipped` aqui e vermelho.
    pulou = "skipped" in saida
    relatorio.anotar(
        condicao,
        not pulou,
        "nenhum cadeado pulou"
        if not pulou
        else "⛔ algum cadeado PULOU — e pular conta como vermelho (RF-DES-143a)",
    )
    relatorio.anotar(
        condicao,
        True,
        "⚠️ o cadeado 5 (contrato de dificuldade do Pontinhos) e do frontend: "
        "`flutter test test/modulos/jogos/pontinhos/contrato_dificuldade_test.dart`",
    )


#: O dia que (c) confere. Sem `--jogo`, o de HOJE (UTC); com ele, o publicado mais
#: proximo, de hoje em diante, daquele jogo.
#:
#: ⚠️ **Por que nao exigir que o de hoje seja do jogo pedido.** A fila do `des`
#: anda uma semana a frente, e o 1o desafio do Quatro (T125) nasce no fim dela:
#: o portao esperaria dias por um dado que ja esta gravado. A rota
#: `GET /v1/desafios/{id}` serve o mesmo contrato do `/hoje`, e o envio da
#: resolucao so confere o vinculo desafio-dia (`servico_envio.py`), nao a data.
SQL_DIA_CONFERIDO = """
SELECT d.dt_dia, d.id_desafio, d.id_desafio_dia, v.co_jogo, v.co_tipo_desafio,
       v.co_curadoria, v.co_modalidade, v.js_posicao_inicial, v.nu_semente
  FROM desafio_dia.vw001_desafio_dia d
  JOIN desafio.vw001_desafio v ON v.id_desafio = d.id_desafio
 WHERE {filtro}
 ORDER BY d.dt_dia
 LIMIT 1
"""


async def _dia_conferido(conexao, *, hoje, jogo: str | None):
    """A linha do dia que (c) confere, ou `None` (ver `SQL_DIA_CONFERIDO`)."""
    from sqlalchemy import text

    if jogo is None:
        filtro, parametros = "d.dt_dia = :hoje", {"hoje": hoje}
    else:
        filtro = "d.dt_dia >= :hoje AND v.co_jogo = :co_jogo"
        parametros = {"hoje": hoje, "co_jogo": jogo}
        if jogo in JOGOS_COM_CURADORIA_NO_PORTAO_3:
            # ⚠️ A API so serve `aprovado`, e o gamao nasce candidato: (c) so o
            # le com `--com-curadoria`, e ai so os que o dono aprovou.
            filtro += " AND v.co_curadoria = 'aprovado'"
    return (
        await conexao.execute(text(SQL_DIA_CONFERIDO.format(filtro=filtro)), parametros)
    ).mappings().first()


def rota_do_desafio(dia, *, hoje) -> str:
    """A rota que serve [dia]: `/hoje` quando ele e o de hoje, senao pelo id."""
    if dia["dt_dia"] == hoje:
        return "/v1/desafios/hoje"
    return f"/v1/desafios/{dia['id_desafio']}"


def partida_do_portao(dia) -> dict[str, Any]:
    """A parte do corpo da partida que depende do JOGO do dia conferido.

    Sem extensao (o Pontinhos e as damas, como sempre foi): a variante
    `pequeno` e nada mais - o corpo de antes da T121, byte a byte.

    ⚠️ **O Quatro leva a extensao dele** (`contracts/extensao-log-quatro.md`):
    ela grava em `jogo_quatro.tb001_partida`, que tem duas colunas `NOT NULL`
    sem padrao, e um corpo sem ela nao exerceria essa escrita - foi um corpo
    minimo demais que escondeu a T049t. O que o app manda de verdade nasce na
    T129; aqui vai o que o contrato fixa:

      * `co_variante` = a modalidade do desafio (`tradicional`);
      * `co_lances_iniciais` = a posicao publicada (I-9);
      * `nu_jogador_abertura` = a cor de quem fez o 1o lance da sequencia
        INTEIRA (§3): a pessoa e o J1 (+1) e joga agora, entao, com um numero
        PAR de lances publicados, foi ela quem abriu; com um impar, o
        personagem (-1);
      * a semente do desafio, o contrato vigente e a versao do motor que o
        app grava (`VERSAO_DO_MOTOR_QUATRO_NO_APP`).
    """
    if dia["co_jogo"] == "xadrez":
        return _partida_do_xadrez(dia)
    if dia["co_jogo"] == "gamao":
        return _partida_do_gamao(dia)
    if dia["co_jogo"] != "quatro":
        return {"co_variante": "pequeno"}

    from motores.quatro import contrato_quatro

    posicao = dia["js_posicao_inicial"]
    # O driver pode devolver o JSONB como texto; nos dois casos vira dicionario.
    if isinstance(posicao, str):
        posicao = json.loads(posicao)
    lances = posicao.get("co_lances") or ""
    publicados = len(posicao.get("sequencia_lances") or [])
    return {
        "co_variante": dia["co_modalidade"],
        "quatro": {
            "co_versao_motor": VERSAO_DO_MOTOR_QUATRO_NO_APP,
            "co_versao_contrato": contrato_quatro.versao_do_contrato(),
            "co_lances_iniciais": lances,
            "nu_jogador_abertura": 1 if publicados % 2 == 0 else -1,
            "co_preferencia_abertura": "j1",
            "nu_semente_partida": dia["nu_semente"],
            "js_extra": None,
        },
    }


def _partida_do_xadrez(dia) -> dict[str, Any]:
    """O corpo da partida de um dia de xadrez (T082 da spec 012).

    ⚠️ **Leva a extensao do xadrez** (`contracts/extensao-log-xadrez.md` §1), pelo
    mesmo motivo do Quatro: ela grava em `jogo_xadrez.tb001_partida`, que tem
    cinco colunas `NOT NULL` (0039), e um corpo sem ela nao exerceria essa
    escrita. O que se manda e o que o app grava numa partida de desafio:

      * `co_variante` = a modalidade (`tradicional`);
      * `co_inicio` = `desafio`, e `co_fen_inicial` = o FEN publicado;
      * `co_cor_j1` = a cor da pessoa (`cor_da_pessoa`): no desafio o J1 e
        sempre ela, e a cor de regra dela e a do FEN;
      * `co_motivo_fim` = `None`: a partida de mentira nao acabou no tabuleiro
        (a coluna e anulavel, e "nao acabou" e a verdade);
      * a semente do desafio, o contrato vigente e a versao do motor no formato
        que o app grava (`rust_<versao do crate>`, a mesma do manifesto do
        binario do app; cadeado em `test_portao_t050_por_jogo.py`).
    """
    from motores.xadrez import contrato_xadrez

    posicao = dia["js_posicao_inicial"]
    # O driver pode devolver o JSONB como texto; nos dois casos vira dicionario.
    if isinstance(posicao, str):
        posicao = json.loads(posicao)
    return {
        "co_variante": dia["co_modalidade"],
        "xadrez": {
            "co_versao_motor": contrato_xadrez.versao_do_motor(),
            "co_versao_contrato": contrato_xadrez.versao_do_contrato(),
            "co_inicio": "desafio",
            "co_fen_inicial": posicao["fen"],
            "co_cor_j1": posicao["cor_da_pessoa"],
            "co_motivo_fim": None,
            "nu_semente_partida": dia["nu_semente"],
            "recusas": [],
            "js_extra": None,
        },
    }


def _partida_do_gamao(dia) -> dict[str, Any]:
    """O corpo da partida de um dia de gamao (T054 da spec 014).

    ⚠️ **Leva a extensao do gamao** (`contracts/extensao-log-gamao.md` §1), pelo
    mesmo motivo do Quatro e do xadrez: ela grava em `jogo_gamao.tb001_partida`,
    e um corpo sem ela nao exerceria essa escrita. O que se manda e o que o app
    grava numa partida de desafio (o caso I-8 do ingestor):
      * `co_inicio` = `desafio`, a posicao publicada e o GNU Backgammon ID dela;
      * a pessoa comeca (`j1`, jogador inicial `+1`), sem rolada de abertura e
        sem `co_dados_abertura` (os dados vem da semente do dia);
      * `co_motivo_fim` = `None`: a partida de mentira nao acabou no tabuleiro;
      * a semente do desafio, o contrato vigente e a versao do motor no formato
        que o app grava (`rust_<versao do crate>`).
    """
    from motores.gamao import contrato_gamao

    posicao = dia["js_posicao_inicial"]
    # O driver pode devolver o JSONB como texto; nos dois casos vira dicionario.
    if isinstance(posicao, str):
        posicao = json.loads(posicao)
    return {
        "co_variante": dia["co_modalidade"],
        "gamao": {
            "co_versao_motor": contrato_gamao.versao_do_motor(),
            "co_versao_contrato": contrato_gamao.versao_do_contrato(),
            "co_inicio": "desafio",
            "co_posicao_inicial": posicao["fen"],
            "co_gnubg_id_inicial": posicao.get("gnubg_id"),
            "co_quem_comeca": "j1",
            "nu_roladas_abertura": 0,
            "co_dados_abertura": None,
            "co_jogador_inicial": 1,
            "co_motivo_fim": None,
            "nu_semente_partida": dia["nu_semente"],
            "recusas": [],
            "js_extra": None,
        },
    }


# ═══════════════════════════════════════════════════════════════════════════
# A condicao (e), so do gamao (T054 da spec 014)
# ═══════════════════════════════════════════════════════════════════════════


def julgar_regua_do_gamao(
    medicoes: list[dict[str, Any]], *, faixas: dict[str, list[int]], sequencias: int
) -> tuple[bool, str]:
    """As tres taxas de UM desafio de gamao: gravadas e nas faixas do contrato?

    Args:
        medicoes: as linhas da `tb002_medicao_regua` dele
            (`co_personagem`, `nu_execucoes`, `nu_resolveu`).
        faixas: `faixas_milesimos` do contrato.
        sequencias: as repeticoes por personagem (`sequencias` do contrato).

    ⚠️ **So a Cacau e o Tex sao exigidos** (§8zzzz105): a Cacau no teto dela, e o
    Tex cumprindo; a Pita e registrada, e o portao so confere que ela esta la. A
    taxa e em milesimos com divisao inteira, a mesma conta da calibracao
    (`MedicaoDaSequencia.taxa_milesimos`). Funcao pura, testada sem banco.
    """
    por_personagem = {m["co_personagem"]: m for m in medicoes}
    if set(por_personagem) != set(PERSONAGENS_DA_REGUA_DO_GAMAO):
        return False, f"⛔ a regua tem {sorted(por_personagem)}, e o gamao pede {list(PERSONAGENS_DA_REGUA_DO_GAMAO)}"
    partes = []
    for personagem in PERSONAGENS_DA_REGUA_DO_GAMAO:
        m = por_personagem[personagem]
        if m["nu_execucoes"] != sequencias:
            return False, f"⛔ {personagem}: {m['nu_execucoes']} execucoes, e o contrato pede {sequencias}"
        milesimos = m["nu_resolveu"] * 1000 // m["nu_execucoes"]
        if personagem in ("cacau", "tex"):
            piso, teto = faixas[personagem]
            if not piso <= milesimos <= teto:
                return False, f"⛔ {personagem} {m['nu_resolveu']}/{m['nu_execucoes']}, fora de [{piso}, {teto}] milesimos"
        partes.append(f"{personagem} {m['nu_resolveu']}/{m['nu_execucoes']}")
    return True, " · ".join(partes)


def julgar_rodizio_do_gamao(dias: list[dict[str, Any]]) -> tuple[bool, str]:
    """O adversario de cada dia de gamao: nunca o Magno, e nao o da vespera.

    Args:
        dias: cada dia de gamao com `dt_dia`, `co_personagem` e
            `co_personagem_vespera` (o adversario do dia anterior, de qualquer
            jogo, ou `None`).

    ⚠️ A vespera e de QUALQUER jogo, como a vizinhanca do job (`job/vizinhanca.py`):
    dois dias seguidos com o mesmo adversario, mesmo em jogos diferentes, e o que
    a regra evita. Funcao pura, testada sem banco.
    """
    for dia in dias:
        if dia["co_personagem"] == "magno":
            return False, f"⛔ {dia['dt_dia']}: o adversario e o Magno, que o gamao nao tem (R-18)"
        if dia["co_personagem"] == dia.get("co_personagem_vespera"):
            return False, f"⛔ {dia['dt_dia']}: o adversario ({dia['co_personagem']}) repete o da vespera"
    return True, f"{len(dias)} dia(s): nenhum Magno, nenhum adversario repetindo a vespera"


def julgar_curadoria_do_gamao(aprovados_por_tipo: dict[str, int]) -> tuple[bool, str]:
    """`--com-curadoria` (o portao 3): ao menos um aprovado de cada tipo no ar."""
    faltam = [t for t in TIPOS_DO_GAMAO_NO_AR if aprovados_por_tipo.get(t, 0) < 1]
    if faltam:
        return False, f"⛔ sem desafio aprovado na curadoria: {faltam}"
    return True, "um aprovado (ou mais) de cada tipo no ar: " + ", ".join(
        f"{t} {aprovados_por_tipo[t]}" for t in TIPOS_DO_GAMAO_NO_AR
    )


#: Os desafios de gamao que tem dia (menos os descartados), com o adversario da
#: vespera (de qualquer jogo) ao lado.
SQL_DESAFIOS_DO_GAMAO = """
SELECT d.dt_dia, v.id_desafio, v.co_tipo_desafio, v.co_curadoria, v.co_personagem,
       v.co_modalidade, v.js_posicao_inicial, v.js_solucao, v.js_chegada, v.nu_semente,
       (SELECT v2.co_personagem
          FROM desafio_dia.vw001_desafio_dia d2
          JOIN desafio.vw001_desafio v2 ON v2.id_desafio = d2.id_desafio
         WHERE d2.dt_dia = d.dt_dia - 1) AS co_personagem_vespera
  FROM desafio_dia.vw001_desafio_dia d
  JOIN desafio.vw001_desafio v ON v.id_desafio = d.id_desafio
 WHERE v.co_jogo = 'gamao'
   AND v.co_curadoria <> 'descartado'
 ORDER BY d.dt_dia
"""

#: A regua de um desafio.
SQL_REGUA_DO_DESAFIO = """
SELECT co_personagem, nu_execucoes, nu_resolveu
  FROM desafio.vw002_medicao_regua
 WHERE id_desafio = :id_desafio
"""


async def _condicao_e_gamao(relatorio: Relatorio, motor, *, com_curadoria: bool) -> None:
    """(e) O desafio do gamao: calibrado, reproduzido e no rodizio (T054).

    ⚠️ **Todo desafio de gamao com dia (menos os descartados)**, e nao um so: a
    reproducao e barata (segundos), e um gabarito torto num dia que ninguem olhou
    e exatamente o que o portao existe para pegar.
    """
    from sqlalchemy import text

    from api.desafios.painel import gabarito_gamao
    from motores.gamao import contrato_gamao

    condicao = "(e) o desafio do gamao: calibrado, reproduzido e no rodizio"
    regras = contrato_gamao.regras_do_desafio()
    async with motor.connect() as conexao:
        dias = [dict(l) for l in (await conexao.execute(text(SQL_DESAFIOS_DO_GAMAO))).mappings().all()]
        reguas = {
            d["id_desafio"]: [
                dict(l)
                for l in (
                    await conexao.execute(text(SQL_REGUA_DO_DESAFIO), {"id_desafio": d["id_desafio"]})
                ).mappings().all()
            ]
            for d in dias
        }
    if not dias:
        relatorio.anotar(
            condicao,
            False,
            "⛔ o `des` nao tem desafio de gamao com dia (gere com "
            "`rodar_job_local.py --forcar-jogo gamao`, ou com `--sequencia`)",
        )
        return
    relatorio.anotar(
        condicao, True, f"{len(dias)} desafio(s) de gamao com dia, de {dias[0]['dt_dia']} a {dias[-1]['dt_dia']}"
    )

    def _json(valor):
        # O driver pode devolver o JSONB como texto; nos dois casos vira dicionario.
        return json.loads(valor) if isinstance(valor, str) else valor

    for dia in dias:
        rotulo = f"{dia['dt_dia']} {dia['co_tipo_desafio']} ({dia['co_curadoria']}, contra {dia['co_personagem']})"
        passou, texto = julgar_regua_do_gamao(
            reguas[dia["id_desafio"]], faixas=regras["faixas_milesimos"], sequencias=regras["sequencias"]
        )
        relatorio.anotar(condicao, passou, f"{rotulo}: a regua {texto}")
        # O gabarito, REPRODUZIDO pelo executavel com a semente (o mesmo codigo da
        # curadoria, `painel/gabarito_gamao.py`).
        reproducao = gabarito_gamao.reproduzir(
            js_posicao_inicial=_json(dia["js_posicao_inicial"]),
            js_solucao=_json(dia["js_solucao"]),
            js_chegada=_json(dia["js_chegada"]),
            nu_semente=dia["nu_semente"],
            co_modalidade=dia["co_modalidade"],
        )
        relatorio.anotar(
            condicao,
            reproducao.estado == gabarito_gamao.REPRODUZIDO,
            f"{rotulo}: o gabarito {reproducao.estado} ({reproducao.detalhe})",
        )

    relatorio.anotar(condicao, *julgar_rodizio_do_gamao(dias))

    if com_curadoria:
        aprovados: dict[str, int] = {}
        for dia in dias:
            if dia["co_curadoria"] == "aprovado":
                aprovados[dia["co_tipo_desafio"]] = aprovados.get(dia["co_tipo_desafio"], 0) + 1
        relatorio.anotar(condicao, *julgar_curadoria_do_gamao(aprovados))
    else:
        relatorio.anotar(
            condicao,
            True,
            "a curadoria do gamao e do portao 3 (`--com-curadoria`, §8zzzz101 item 2): "
            "aqui ela nao e cobrada",
        )


async def _condicao_c_leituras(
    cliente, relatorio: Relatorio, motor, *, jogo: str | None = None
) -> None:
    """`GET /hoje` (ou `/{id}`, com `--jogo`) e `GET /{id}/quadro`, contra o banco."""
    from sqlalchemy import text

    condicao = "(c) as tres leituras servem dado real"

    # ── O que o BANCO diz que e o desafio de hoje ───────────────────────────
    #
    # ⚠️ A pergunta e feita ao banco ANTES da rota, e de proposito: comparar a
    # resposta da rota com ela mesma nao prova nada. O dia e o **UTC**, que e a
    # unidade do produto (um desafio por dia UTC, igual para todos).
    hoje = datetime.now(timezone.utc).date()
    async with motor.connect() as conexao:
        linha = await _dia_conferido(conexao, hoje=hoje, jogo=jogo)

        descartados = (
            await conexao.execute(
                text(
                    "SELECT id_desafio FROM desafio.vw001_desafio "
                    " WHERE co_curadoria <> 'aprovado' LIMIT 1"
                )
            )
        ).scalar()

    if linha is None:
        relatorio.anotar(
            condicao,
            False,
            f"o banco nao tem desafio para o dia UTC {hoje}"
            if jogo is None
            else f"o banco nao tem desafio de {jogo} de {hoje} em diante "
            "(gere um com `rodar_job_local.py --forcar-jogo`)",
        )
        return

    relatorio.anotar(
        condicao,
        True,
        f"o banco tem o dia {linha['dt_dia']}: {linha['co_jogo']}/"
        f"{linha['co_tipo_desafio']} ({linha['co_curadoria']})",
    )

    # ── GET /v1/desafios/hoje (ou /{id}, quando o dia conferido nao e hoje) ──
    rota = rota_do_desafio(linha, hoje=hoje)
    resposta = await cliente.get(rota)
    ok = resposta.status_code == 200
    relatorio.anotar(condicao, ok, f"GET {rota} → {resposta.status_code}")
    if not ok:
        return

    corpo = resposta.json()
    # ⚠️ O que se confere e a **identidade da linha**, nao a forma do JSON: um
    # contrato bem montado servindo dado inventado passaria numa conferencia de
    # forma, e e exatamente o que esta condicao existe para descartar.
    mesmo = str(corpo.get("id_desafio")) == str(linha["id_desafio"])
    relatorio.anotar(
        condicao,
        mesmo,
        "a rota serviu a MESMA linha do banco"
        if mesmo
        else f"a rota serviu {corpo.get('id_desafio')}, e o banco tem "
        f"{linha['id_desafio']}",
    )

    # ⚠️ Os nomes sao os do CONTRATO (`contracts/desafio-publicado.md`), e nao os
    # das colunas do banco: a resposta fala `jogo`, `formato_posicao` e `tipo`
    # onde a tabela tem `co_jogo`, `co_formato_posicao` e `co_tipo_desafio`. A
    # traducao e a rota que faz, e conferir pelos nomes da tabela deixaria o
    # portao vermelho justamente por a rota estar certa.
    for campo in (
        "id_desafio",
        "id_desafio_dia",
        "jogo",
        "tipo",
        "forma_verificacao",
        "parametros",
        "formato_posicao",
        "objetivo",
        "personagem",
        "semente",
        "encerra_em",
        "agora_no_servidor",
    ):
        relatorio.anotar(
            condicao,
            campo in corpo,
            f"a resposta traz `{campo}`"
            if campo in corpo
            else f"⛔ falta `{campo}` na resposta de /hoje",
        )

    # ⚠️ A posicao vem num de DOIS campos, e o `formato_posicao` diz em qual: as
    # damas em `tabuleiro` (FEN) e o Pontinhos em `posicao`. O outro vem `null`.
    # ⛔ Servir os dois, ou nenhum, deixaria o aplicativo adivinhando.
    campo_da_posicao = (
        "tabuleiro" if corpo.get("formato_posicao") == "fen" else "posicao"
    )
    tem_posicao = corpo.get(campo_da_posicao) is not None
    relatorio.anotar(
        condicao,
        tem_posicao,
        f"a posicao inicial veio em `{campo_da_posicao}` "
        f"(formato `{corpo.get('formato_posicao')}`)"
        if tem_posicao
        else f"⛔ `formato_posicao` diz `{corpo.get('formato_posicao')}` e "
        f"`{campo_da_posicao}` veio vazio",
    )

    # ⛔ O objetivo e CHAVE de i18n, nunca frase pronta — a mesma regra que o
    # empate das damas acabou de cumprir (T003). Uma frase aqui faria o servidor
    # escolher o idioma de quem joga.
    objetivo = corpo.get("objetivo") or {}
    tem_chave = isinstance(objetivo, dict) and bool(objetivo.get("chave"))
    relatorio.anotar(
        condicao,
        tem_chave,
        f"o objetivo veio como CHAVE (`{objetivo.get('chave')}`), nao como frase"
        if tem_chave
        else f"⛔ o objetivo nao trouxe `chave`: {objetivo}",
    )

    # ⛔ Serve so o aprovado. A prova e pedir o descartado pelo id e nao receber.
    if descartados is not None:
        r = await cliente.get(f"/v1/desafios/{descartados}")
        recusou = r.status_code == 404
        relatorio.anotar(
            condicao,
            recusou,
            "um desafio DESCARTADO pelo dono nao e servido (404)"
            if recusou
            else f"⛔ um descartado foi servido com {r.status_code}",
        )
    else:
        relatorio.anotar(
            condicao,
            False,
            "⚠️ nao ha desafio descartado no `des` para provar o filtro da curadoria",
        )

    # ── GET /v1/desafios/{id}/quadro ────────────────────────────────────────
    r = await cliente.get(f"/v1/desafios/{linha['id_desafio']}/quadro")
    ok = r.status_code == 200
    relatorio.anotar(
        condicao, ok, f"GET /v1/desafios/{{id}}/quadro → {r.status_code}"
    )
    if ok:
        quadro = r.json()
        # ⚠️ Os campos sao os de `contracts/quadro-do-dia.md`. ⛔ A regua dos
        # quatro mascotes NAO e um campo proprio: ela vem dentro de `linhas`,
        # como itens de `sujeito: "mascote"` misturados aos jogadores e na mesma
        # ordem de XP — e e isso que faz a frase "voce passou o Tex" sair de uma
        # comparacao, e nao de um rotulo.
        for campo in (
            "linhas",
            "minha_linha",
            "fracao",
            "texto_vazio",
            "replays_liberados",
        ):
            relatorio.anotar(
                condicao,
                campo in quadro,
                f"o quadro traz `{campo}`"
                if campo in quadro
                else f"⛔ falta `{campo}` no quadro",
            )

        mascotes = {
            linha.get("chave")
            for linha in quadro.get("linhas", [])
            if linha.get("sujeito") == "mascote"
        }
        # ⚠️ **Sao TRES, e nao quatro** — e isto e desenho, nao falta. O mascote
        # do dia e o **adversario**, e `regua.medir` o pula de proposito
        # (RF-DES-204): ele nao joga contra si mesmo. Quem falta na regua e
        # exatamente quem esta do outro lado do tabuleiro.
        adversario = corpo.get("personagem")
        # ⚠️ No gamao sao os DOIS que nao sao o adversario, sem o Magno (R-18):
        # e o que a T931 (fase 5) poe no quadro dele.
        esperados = (
            {"cacau", "pita", "tex"} - {adversario}
            if corpo.get("jogo") == "gamao"
            else {"cacau", "pita", "tex", "magno"} - {adversario}
        )
        certo = mascotes == esperados
        relatorio.anotar(
            condicao,
            certo,
            f"a regua traz os tres mascotes que nao sao o adversario "
            f"({sorted(mascotes)}; o do dia e `{adversario}`)"
            if certo
            else f"⛔ a regua veio com {sorted(mascotes)}, e com o adversario "
            f"`{adversario}` de fora deveria ser {sorted(esperados)}",
        )

        # ⛔ Nunca uma fracao abaixo de 20 tentativas. Com o `des` quase vazio, o
        # certo e `null` — e um numero aqui seria a regra furada, nao um bonus.
        poucas = quadro.get("fracao") is None
        relatorio.anotar(
            condicao,
            poucas,
            "`fracao` veio `null`, como manda a regra das 20 tentativas"
            if poucas
            else f"⚠️ `fracao` = {quadro.get('fracao')}; confira se ja ha 20 "
            "tentativas no `des`",
        )


async def _condicao_c_escrita(
    cliente,
    relatorio: Relatorio,
    motor,
    app,
    usuario_atual,
    IdentidadeFirebase,
    *,
    jogo: str | None = None,
) -> None:
    """`POST /{id}/resolucao`, com a partida subindo antes, pelo mesmo caminho.

    ⚠️ **A partida vem primeiro, e nao e detalhe:** a resolucao aponta para uma
    partida que o aplicativo ja enviou (`co_evento_partida`), e o servidor
    **segura** a resolucao que chega antes dela. Mandar so a resolucao provaria o
    409, nao a rota.

    ⚠️ **E nada do que ela grava fica no `des`**: tudo roda numa transacao
    desfeita no fim (ver o comentario logo abaixo da escolha da conta).
    """
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession

    from api.nucleo.banco import obter_sessao

    condicao = "(c) as tres leituras servem dado real"

    # ── Uma conta que ja existe no `des` ────────────────────────────────────
    async with motor.connect() as conexao:
        conta = (
            await conexao.execute(
                text(
                    "SELECT id_usuario, co_usuario, co_identidade_externa "
                    "  FROM conta.vw001_usuario "
                    " WHERE co_identidade_externa IS NOT NULL "
                    " ORDER BY dh_criacao LIMIT 1"
                )
            )
        ).mappings().first()

        # ⚠️ O MESMO dia das leituras (`_dia_conferido`): com `--jogo`, o
        # publicado mais proximo daquele jogo.
        dia = await _dia_conferido(
            conexao, hoje=datetime.now(timezone.utc).date(), jogo=jogo
        )

    if conta is None or dia is None:
        relatorio.anotar(
            condicao,
            False,
            "⛔ falta conta provisionada ou desafio de hoje no `des`"
            if jogo is None
            else f"⛔ falta conta provisionada ou desafio de {jogo} no `des`",
        )
        return

    # ⚠️ **TUDO o que esta condicao grava e DESFEITO no fim** (desde 07/10/2026).
    #
    # Ate essa data a partida e a resolucao de mentira FICAVAM no `des`. Em
    # 06/10/2026 o assistente rodou o script num roteiro que o chamava de "so
    # leitura", e no dia seguinte a auditoria do job achou a resolucao sem
    # nenhum lance no log: `divergentes: 1`, e o job saiu com codigo 1. A
    # auditoria estava certa. O defeito era o script deixar rastro.
    #
    # Agora a prova roda numa **transacao do script**, e o `rollback` do
    # `finally` desfaz tudo de uma vez - o mesmo padrao do
    # `conferir_merge_convidado_t079a.py`. As rotas continuam gravando de
    # verdade, com o `commit` delas: so que esse `commit` fecha um *savepoint*
    # dentro da transacao do script, e nao a transacao.
    #
    # ⚠️ **A prova de que a rota COMMITA continua valendo.** Com
    # `join_transaction_mode="create_savepoint"`, a sessao que fecha SEM `commit`
    # volta ao savepoint e perde o que gravou; entao, se a leitura de volta (o
    # passo 3) acha a linha, foi porque a rota commitou.
    co_evento: str | None = None
    async with motor.connect() as conexao:
        transacao = await conexao.begin()

        async def sessao_dentro_da_transacao():
            """A sessao de cada requisicao, presa a transacao do script.

            O `commit()` da rota vira "libera o savepoint", e o `rollback()` dela,
            "volta ao savepoint" - a transacao de fora continua aberta, e so o
            script a encerra.
            """
            async with AsyncSession(
                bind=conexao,
                join_transaction_mode="create_savepoint",
                expire_on_commit=False,
            ) as sessao:
                yield sessao

        app.dependency_overrides[obter_sessao] = sessao_dentro_da_transacao
        # ⚠️ So a verificacao do token e substituida. `usuario_autenticado`
        # continua indo ao banco pelo `co_identidade_externa` - e e essa ida que
        # se quer provar.
        app.dependency_overrides[usuario_atual] = lambda: IdentidadeFirebase(
            uid=conta["co_identidade_externa"]
        )
        try:
            co_evento = await _escrever_e_ler_de_volta(
                cliente, relatorio, conexao, conta, dia, app, IdentidadeFirebase
            )
        finally:
            app.dependency_overrides.pop(obter_sessao, None)
            app.dependency_overrides.pop(usuario_atual, None)
            await transacao.rollback()

    # ── 7. E nada ficou ─────────────────────────────────────────────────────
    #
    # ⚠️ Por uma CONEXAO NOVA: a de cima enxergaria a propria transacao, e a
    # pergunta e o que o resto do mundo (o job, o painel, o app) ve.
    if co_evento is None:
        return
    async with motor.connect() as outra:
        sobrou = (
            await outra.execute(
                text(
                    "SELECT count(*) FROM partida.tb001_partida "
                    " WHERE co_evento = :co_evento"
                ),
                {"co_evento": co_evento},
            )
        ).scalar_one()
    # A partida e a raiz: a tentativa aponta para ela, e a resolucao para a
    # tentativa. Sem a partida, as outras duas nao podem existir (chave
    # estrangeira) - contar a raiz basta.
    relatorio.anotar(
        condicao,
        sobrou == 0,
        "depois do ROLLBACK a partida e a resolucao do script nao existem "
        "(0 linhas) - o `des` ficou como estava"
        if sobrou == 0
        else f"⛔ a partida do script continua no `des` ({sobrou} linha)",
    )


async def _escrever_e_ler_de_volta(
    cliente, relatorio: Relatorio, conexao, conta, dia, app, IdentidadeFirebase
) -> str:
    """Os seis passos da escrita, dentro da transacao que o chamador desfaz.

    Args:
        conexao: a conexao com a transacao do script aberta. ⚠️ A leitura de
            volta (passo 3) e feita POR ELA: uma conexao nova nao enxergaria
            nada, porque nada e commitado de verdade.

    Returns:
        O `co_evento` da partida enviada, para o chamador conferir que ela
        sumiu depois do `rollback`.
    """
    from fastapi import Depends
    from sqlalchemy import text

    from api.nucleo.banco import obter_sessao
    from api.nucleo.dependencias import exigir_cabecalhos
    from api.nucleo.dependencias_conta_nuvem import (
        usuario_autenticado,
        usuario_opcional,
    )

    condicao = "(c) as tres leituras servem dado real"

    # ⚠️ O `co_evento` e UUID, e nao um texto livre: a coluna e `uuid` no
    # banco. Um prefixo legivel ("portao-t050-...") parece inofensivo e
    # cai como `falha_processamento` — ⚠️ com 200 na resposta, porque o
    # lote nao pode ser derrubado por um evento. Foi assim que este
    # script errou na primeira execucao, em 16/09/2026.
    co_evento = str(uuid.uuid4())

    # ── 1. A partida, pelo outbox de sempre ─────────────────────────────
    #
    # ⚠️ `co_modo='desafio'` e `ic_pontua=False`: a resolucao e uma partida, e
    # o anti-farm do `pvp_local` e o mesmo daqui. ⛔ Nao existe log de lances
    # proprio do desafio.
    evento = {
        "co_evento": co_evento,
        "co_tipo": "partida",
        "payload": {
            "partida": {
                "id_partida": str(uuid.uuid4()),
                "co_jogo": dia["co_jogo"],
                "co_modo": "desafio",
                "nu_placar_j1": 1,
                "nu_placar_j2": 0,
                "ic_pontua": False,
                "co_status": "concluida",
                "dh_inicio": datetime.now(timezone.utc).isoformat(),
                # A variante e, no Quatro, a extensao: o que depende do jogo.
                **partida_do_portao(dia),
            },
            "jogadas": [],
            "xp": [],
        },
    }
    r = await cliente.post(
        "/v1/sincronizacao/eventos", json={"eventos": [evento]}
    )
    aceita = r.status_code == 200 and co_evento in r.json().get("aceitos", [])
    relatorio.anotar(
        condicao,
        aceita,
        f"a partida do desafio subiu pelo outbox ({r.status_code})"
        if aceita
        else f"⛔ a partida nao subiu: {r.status_code} {r.text[:200]}",
    )
    if not aceita:
        return co_evento

    # ── 2. A resolucao ──────────────────────────────────────────────────
    envio: dict[str, Any] = {
        "id_desafio_dia": str(dia["id_desafio_dia"]),
        "veredito": "resolvido",
        "tentativas": 1,
        "tempo_ms": 48210,
        "dicas_usadas": 0,
        "qualidade": 0.7325,
        "pontuacao": 26,
        "co_evento_partida": co_evento,
        "nu_lance_cumpre_desafio": 1,
        # ⛔ MEDIDAS, nunca XP. Quem converte medida em nota e a colecao.
        "feitos": [
            {"chave": "tempo_ate_resolver", "valor": 48210},
            {"chave": "tentativas", "valor": 1},
        ],
        "versao_catalogo_feitos": 1,
        "resolvido_em": datetime.now(timezone.utc).isoformat(),
        "origem": {"tipo": "conta"},
    }
    r = await cliente.post(
        f"/v1/desafios/{dia['id_desafio']}/resolucao", json=envio
    )
    ok = r.status_code == 200 and r.json().get("aceita") is True
    relatorio.anotar(
        condicao,
        ok,
        f"POST /v1/desafios/{{id}}/resolucao → {r.status_code}, "
        f"aceita={r.json().get('aceita') if r.status_code == 200 else '—'}"
        if r.status_code == 200
        else f"⛔ POST /resolucao: {r.status_code} {r.text[:300]}",
    )
    if not ok:
        return co_evento
    id_resolucao = r.json().get("id_resolucao")

    # ── 3. A linha existe MESMO no banco ────────────────────────────────
    #
    # ⚠️ `aceita: true` significa "recebi e gravei". Aqui se confere a segunda
    # metade: que gravou. Uma rota que responde 200 sem gravar passaria em
    # tudo acima.
    #
    # ⚠️ Lida pela `conexao` da transacao do script, e nao por uma nova: nada e
    # commitado de verdade, entao so ela enxerga a linha. E a linha so esta la
    # se a rota deu `commit` - sem ele, a sessao da rota voltaria ao savepoint
    # ao fechar e levaria a linha junto.
    gravada = (
        await conexao.execute(
            text(
                "SELECT id_resolucao FROM desafio_dia.vw003_resolucao "
                " WHERE id_resolucao = :id"
            ),
            {"id": id_resolucao},
        )
    ).scalar()
    relatorio.anotar(
        condicao,
        gravada is not None,
        "a resolucao esta no banco, lida de volta pela view"
        if gravada is not None
        else "⛔ a rota respondeu 200 e a linha nao esta no banco",
    )

    # ── 4. Reenviar o MESMO evento nao duplica ──────────────────────────
    #
    # ⚠️ O aplicativo nao espera a resposta: o outbox reenvia. Sem
    # idempotencia, cada reenvio viraria uma linha nova no quadro.
    r2 = await cliente.post(
        f"/v1/desafios/{dia['id_desafio']}/resolucao", json=envio
    )
    repetiu = (
        r2.status_code == 200
        and r2.json().get("id_resolucao") == id_resolucao
    )
    relatorio.anotar(
        condicao,
        repetiu,
        "o reenvio devolveu a MESMA resolucao, sem duplicar"
        if repetiu
        else f"⛔ o reenvio criou outra linha: {r2.status_code} {r2.text[:200]}",
    )

    # ── 5. E o quadro passou a ter gente ────────────────────────────────
    #
    # ⚠️ **Esta e a prova que fecha o circulo:** o POST gravou, e a leitura
    # que a tela faz ja enxerga o que ele gravou. Sem ela, o portao provaria
    # duas rotas que nao se falam.
    r3 = await cliente.get(f"/v1/desafios/{dia['id_desafio']}/quadro")
    corpo = r3.json() if r3.status_code == 200 else {}
    # ⛔ A linha de jogador expoe `id` e `nome`, nunca `co_usuario` nem
    # e-mail — o quadro e publico, e o codigo da conta nao e dado de tela.
    meu = [
        linha
        for linha in corpo.get("linhas", [])
        if linha.get("sujeito") == "jogador"
        and str(linha.get("id")) == str(conta["id_usuario"])
    ]
    relatorio.anotar(
        condicao,
        bool(meu),
        f"quem resolveu aparece no quadro do dia (xp={meu[0].get('xp')}, "
        f"nome={meu[0].get('nome')!r})"
        if meu
        else "⚠️ quem resolveu nao aparece no quadro — confira "
        "`ic_visivel_placar` e `ic_idade_minima_declarada` da conta",
    )
    # ⚠️ **A chamada acima foi como CONVIDADO**, e por isso `minha_linha` veio
    # `null`: o `usuario_opcional` le o cabecalho `Authorization` por conta
    # propria, sem passar pelo `usuario_atual` que este script substituiu.
    # ⛔ Isso nao e limitacao do teste — e a resposta certa para quem nao diz
    # quem e, e vale a pena estar provada.
    sem_dono = corpo.get("minha_linha") is None
    relatorio.anotar(
        condicao,
        sem_dono,
        "como convidado, `minha_linha` vem `null` (o quadro publico e o mesmo)"
        if sem_dono
        else f"⛔ o convidado recebeu `minha_linha` = {corpo.get('minha_linha')}",
    )

    # ── 6. E com dono, a propria posicao aparece ────────────────────────
    #
    # ⛔ Quem se escondeu do quadro continua vendo a **propria** linha:
    # `ic_publico` esconde a pessoa dos outros, nunca dela mesma.
    #
    # ⚠️ O override abaixo troca so o caminho do token, e mantem a ida ao
    # banco: ele chama o `usuario_autenticado` de verdade, que resolve o dono
    # pelo `co_identidade_externa`. Substituir por um objeto pronto pularia
    # justamente a parte que esta condicao quer provar.
    async def _dono_pelo_banco(
        contexto=Depends(exigir_cabecalhos),
        sessao=Depends(obter_sessao),
    ):
        return await usuario_autenticado(
            identidade=IdentidadeFirebase(uid=conta["co_identidade_externa"]),
            contexto=contexto,
            sessao=sessao,
        )

    app.dependency_overrides[usuario_opcional] = _dono_pelo_banco
    try:
        r4 = await cliente.get(f"/v1/desafios/{dia['id_desafio']}/quadro")
        minha = r4.json().get("minha_linha") if r4.status_code == 200 else None
    finally:
        app.dependency_overrides.pop(usuario_opcional, None)

    relatorio.anotar(
        condicao,
        isinstance(minha, dict) and minha.get("xp") is not None,
        f"com a conta identificada, `minha_linha` traz a propria posicao "
        f"({minha})"
        if isinstance(minha, dict)
        else f"⛔ `minha_linha` veio {minha!r} depois de a pessoa resolver",
    )
    return co_evento


def main() -> int:
    analisador = argparse.ArgumentParser(
        description="Confere as quatro condicoes do portao T050 contra o `des`."
    )
    analisador.add_argument(
        "--sem-escrita",
        action="store_true",
        help="roda so as leituras; a condicao (c) fica incompleta de proposito",
    )
    analisador.add_argument(
        "--jogo",
        choices=JOGOS_EM_ADOCAO,
        default=None,
        help=(
            "confere tambem um jogo em adocao (o portao 4a do Quatro: `--jogo quatro`; "
            "o 2 do xadrez: `--jogo xadrez`; o 2 do gamao: `--jogo gamao`)"
        ),
    )
    analisador.add_argument(
        "--com-curadoria",
        action="store_true",
        help=(
            "o portao 3 do gamao: (c) le e resolve um desafio APROVADO, e (e) cobra "
            "um aprovado de cada tipo no ar"
        ),
    )
    argumentos = analisador.parse_args()
    if argumentos.com_curadoria and argumentos.jogo not in JOGOS_COM_CURADORIA_NO_PORTAO_3:
        analisador.error("--com-curadoria so existe com `--jogo gamao`")

    print("⚠️ PORTAO T050 — medido contra o ambiente `des`.")
    print("   (a) e (b) sao conferidas por consulta; (d), pelos cadeados do pytest.")
    if argumentos.jogo:
        print(f"   --jogo {argumentos.jogo}: as quatro condicoes cobram tambem este jogo.")
    return asyncio.run(
        conferir(
            com_escrita=not argumentos.sem_escrita,
            jogo=argumentos.jogo,
            com_curadoria=argumentos.com_curadoria,
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
