"""AS TRES LEITURAS DO APLICATIVO — `/v1/desafios/*` (T042).

Conforme `specs/009-desafio-do-dia/contracts/desafio-publicado.md`.

    GET /v1/desafios/hoje       → o desafio de hoje
    GET /v1/desafios/proximos   → o cache invisivel (RF-DES-120)
    GET /v1/desafios/{id}       → o historico

═══════════════════════════════════════════════════════════════════════════
⚠️ CONVIDADO LE, E ISSO E DE PROPOSITO
═══════════════════════════════════════════════════════════════════════════

As tres aceitam `usuario_atual_opcional`: o desafio publicado e o **mesmo** para
todo mundo, e nada na resposta depende de quem pergunta. Exigir login aqui
transformaria "ver o desafio de hoje" num muro antes do primeiro contato — e o
aplicativo tem modo convidado justamente para nao ter esse muro.

⚠️ **Resolver e outra coisa**: enviar resolucao exige conta (T043), porque ai a
resposta passa a ser sobre uma pessoa.

═══════════════════════════════════════════════════════════════════════════
⚠️ "NAO HA DESAFIO HOJE" E 404 COM CODIGO PROPRIO, E NAO 200 COM `null`
═══════════════════════════════════════════════════════════════════════════

E o pior caso operacional da spec (fila vazia **e** sem reprise), e o aplicativo
precisa distinguir tres situacoes que a tela trata de formas diferentes:

    sem rede            → erro de transporte, e o cache entra
    404 sem_desafio_hoje → **ha servidor, e nao ha desafio**: texto honesto
    200                 → joga

Um `200` com corpo vazio confundiria a segunda com a terceira, e a tela mostraria
o esqueleto de um desafio que nao existe.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from api.aparelhos.dependencias import (
    ler_cabecalhos_do_aparelho,
    obter_servico_aparelho,
)
from api.aparelhos.servico import CabecalhosDoAparelho, ServicoAparelho
from api.desafios.modelos_envio import (
    EnvioDeDesafioImpedido,
    EnvioDeDica,
    EnvioDeReacao,
    EnvioDeResolucao,
    RespostaDeResolucao,
)
from api.desafios.modelos_resposta import (
    DesafioPublicado,
    MeuDia,
    ProximosPublicados,
    ResumoDoMes,
)
from api.desafios.publicacao import para_resposta
from api.desafios.repositorio import DIAS_DE_CACHE, RepositorioDesafio
from api.desafios.quadro import RepositorioQuadro
from api.desafios.reacoes import RepositorioReacao, ServicoReacao
from api.desafios.impedido import RepositorioImpedido
from api.desafios.mes import RepositorioMes, ServicoMes, ler_mes
from api.desafios.meu_dia import RepositorioMeuDia, ServicoMeuDia
from api.desafios.repositorio_envio import RepositorioEnvio
from api.desafios.servico_envio import ServicoEnvio
from api.desafios.servico_quadro import ServicoQuadro
from api.nucleo.banco import obter_sessao
from api.nucleo.dependencias import (
    ContextoRequisicao,
    exigir_cabecalhos,
    usuario_atual,
    usuario_atual_opcional,
)
from api.nucleo.dependencias_conta_nuvem import (
    UsuarioAutenticado,
    usuario_autenticado,
    usuario_opcional,
)
from api.nucleo.excecoes import ErroNaoEncontrado
from api.nucleo.log import obter_logger
from api.nucleo.seguranca_firebase import IdentidadeFirebase

log = obter_logger("api.desafios")

router = APIRouter()

#: Quanto tempo uma resposta pode ficar guardada por um intermediario.
#:
#: ⚠️ **Curto de proposito.** O desafio nao muda dentro do dia, mas
#: `agora_no_servidor` sim — e e a **diferenca** entre ele e `encerra_em` que
#: calibra a contagem regressiva no aparelho (RF-DES-008). Uma resposta guardada
#: por meia hora entregaria um `agora` de meia hora atras, e a contagem nasceria
#: adiantada.
CACHE_SEGUNDOS = 30


def obter_repositorio(
    sessao: AsyncSession = Depends(obter_sessao),
) -> RepositorioDesafio:
    """Monta o repositorio ligado a sessao da requisicao.

    Dependencia propria para os testes a trocarem por um duble sem banco.
    """
    return RepositorioDesafio(sessao)


def agora_utc() -> datetime:
    """O instante do servidor, em UTC.

    ⚠️ Funcao com nome — e nao `datetime.now(timezone.utc)` espalhado — para que
    o teste possa fixa-la e para que **um** instante sirva a resposta inteira.
    """
    return datetime.now(timezone.utc)


async def _anotar_visita_do_aparelho(
    servico: ServicoAparelho,
    *,
    contexto: ContextoRequisicao,
    cabecalhos: CabecalhosDoAparelho,
    identidade: Optional[IdentidadeFirebase],
    agora: datetime,
) -> None:
    """Grava a versao do app no dia do aparelho - a amostra da adocao (T118).

    ⚠️ **Nunca derruba a leitura do desafio.** Qualquer falha aqui (o banco
    sem a 0036, uma corrida perdida, um valor que o banco recusou) vira uma
    linha de log e um `rollback`, e o desafio chega igual: perder uma leitura
    da amostra custa um ponto num percentual; perder o desafio do dia custa o
    laco diario de uma pessoa.

    O `rollback` desfaz so o que ESTA anotacao escreveu: a leitura do desafio
    ja terminou quando ela roda, e nada dela fica pendente na sessao.
    """
    try:
        await servico.registrar_visita(
            versao_app=contexto.versao_app,
            plataforma=contexto.plataforma,
            idioma=contexto.idioma,
            cabecalhos=cabecalhos,
            uid=identidade.uid if identidade is not None else None,
            agora=agora,
        )
    except Exception:  # noqa: BLE001 - de proposito: nada aqui pode subir
        log.exception("registro do aparelho falhou; o desafio segue")
        await servico.sessao.rollback()


@router.get("/hoje", response_model=DesafioPublicado)
async def desafio_de_hoje(
    resposta: Response,
    repo: RepositorioDesafio = Depends(obter_repositorio),
    contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    identidade: Optional[IdentidadeFirebase] = Depends(usuario_atual_opcional),
    cabecalhos: CabecalhosDoAparelho = Depends(ler_cabecalhos_do_aparelho),
    servico_aparelho: ServicoAparelho = Depends(obter_servico_aparelho),
) -> DesafioPublicado:
    """O desafio de hoje — a porta principal do laco diario.

    ⚠️ **E e tambem a amostra da adocao gradual** (T118, research R-23): cada
    leitura grava a versao do app no dia LOCAL do aparelho
    (`log.tb004_aparelho_dia`). E esta rota, e nao uma nova, porque o app 1.3
    em campo ja a chama a cada abertura da Home: se a amostra viesse so da
    1.4, as versoes antigas nunca apareceriam, e a adocao leria 100% no dia do
    lancamento. A anotacao vem DEPOIS da leitura e ANTES do 404, porque o dia
    sem desafio tambem e um dia em que o aparelho foi visto.

    Raises:
        ErroNaoEncontrado: nao ha desafio aprovado no ar. Ver a nota no topo
            sobre por que isto e 404 e nao 200 com corpo vazio.
    """
    agora = agora_utc()
    linha = await repo.de_hoje(agora=agora)
    await _anotar_visita_do_aparelho(
        servico_aparelho,
        contexto=contexto,
        cabecalhos=cabecalhos,
        identidade=identidade,
        agora=agora,
    )
    if linha is None:
        raise ErroNaoEncontrado(
            "Nao ha desafio publicado para hoje.", "sem_desafio_hoje"
        )
    resposta.headers["Cache-Control"] = f"public, max-age={CACHE_SEGUNDOS}"
    return para_resposta(linha, agora=agora)


@router.get("/proximos", response_model=ProximosPublicados)
async def proximos_desafios(
    resposta: Response,
    repo: RepositorioDesafio = Depends(obter_repositorio),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    _identidade=Depends(usuario_atual_opcional),
) -> ProximosPublicados:
    """O cache invisivel: os proximos dias, para jogar sem rede (RF-DES-120).

    ⚠️ **"Invisivel" e sobre EXIBIR, e nao sobre ter** (RF-DES-009): o aplicativo
    guarda e nao mostra. ⛔ O servidor nao consegue impedir a tela de exibir o que
    ja baixou — a garantia mora la —, mas nao entrega mais do que o necessario
    para atravessar um fim de semana sem rede.

    ⚠️ **Lista vazia e resposta valida**, e nao 404: nao ter proximos e o estado
    normal de uma fila que acabou de ser consumida, e um erro ai faria o
    aplicativo tratar operacao rotineira como falha.
    """
    agora = agora_utc()
    linhas = await repo.proximos(dt_hoje=agora.date(), limite=DIAS_DE_CACHE)
    resposta.headers["Cache-Control"] = f"public, max-age={CACHE_SEGUNDOS}"
    return ProximosPublicados(
        agora_no_servidor=agora,
        desafios=[para_resposta(linha, agora=agora) for linha in linhas],
    )


def obter_servico_mes(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoMes:
    """Monta o servico do resumo do mes ligado a sessao da requisicao."""
    return ServicoMes(RepositorioMes(sessao))


@router.get("/meu-mes", response_model=ResumoDoMes)
async def meu_mes(
    mes: Annotated[Optional[str], Query()] = None,
    servico: ServicoMes = Depends(obter_servico_mes),
    dono: Optional[UsuarioAutenticado] = Depends(usuario_opcional),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> ResumoDoMes:
    """O resumo de um mes: o calendario, os dias passados e o total.

    [mes] e `AAAA-MM`; sem ele, o mes atual, que e o pedido da 1.7.0 e das
    anteriores. Contrato: `contracts/mes-no-historico.md` (spec 015).

    ⚠️ O [mes] e `str`, e nao `date` nem um padrao no `Query`: a validacao do
    FastAPI responderia um `422` sem `codigo`, no formato dela, e o aplicativo le o
    `codigo` (`mes_invalido`).

    ⚠️ **Esta rota precisa ser declarada ANTES de `/{id_desafio}`**, e a ordem e
    o unico motivo. O FastAPI casa a **primeira** que serve: com `/{id_desafio}`
    na frente, o caminho `/meu-mes` cairia nela, e o `UUID` do parametro
    responderia `422` — um erro de validacao onde ha uma rota perfeitamente
    valida. E o mesmo cuidado que `/hoje` e `/proximos` ja exigiam.

    ⚠️ **O convidado tambem recebe, desde a T085ze** (26/09/2026,
    `DECISOES-do-dono.md` §8ze.3 - *"por que o usuario Convidado nao consegue
    enxergar dentro de todo o conteudo navegavel da aba Historico as mesmas coisas
    que o usuario logado enxerga?"*). Ate entao a rota exigia conta, e a fatia do
    convidado era so um convite. Sem conta, os dias vem todos com
    `resolvido: false` - ⛔ ha resolucao dele no servidor -, e o aplicativo marca
    os que o aparelho resolveu. ⚠️ O calendario (dias, jogos, enunciados) ⛔ e
    dado de pessoa nenhuma: e o que o desafio publicou.
    """
    return ResumoDoMes(
        **await servico.montar(
            id_usuario=dono.id_usuario if dono else None,
            # ⚠️ O dia **UTC**, e ⛔ nao o dia local de quem pergunta: o desafio e
            # do dia UTC (RF-DES-007), e dois fusos veriam calendarios diferentes
            # do mesmo mes.
            dt_hoje=agora_utc().date(),
            # `is None`, e nao "se vazio": `?mes=` chega como texto vazio, e e um
            # pedido errado, nao um pedido pelo mes atual.
            mes=None if mes is None else ler_mes(mes),
        )
    )


@router.get("/{id_desafio}", response_model=DesafioPublicado)
async def desafio_por_id(
    id_desafio: UUID,
    resposta: Response,
    repo: RepositorioDesafio = Depends(obter_repositorio),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    _identidade=Depends(usuario_atual_opcional),
) -> DesafioPublicado:
    """Um desafio publicado, pelo identificador — o caminho do historico.

    ⚠️ **Declarada por ULTIMO de proposito.** O FastAPI casa as rotas na ordem em
    que foram registradas, e `/{id_desafio}` casa com qualquer coisa: declarada
    antes, ela engoliria `/hoje` e `/proximos` — que chegariam aqui como um UUID
    invalido, virando 422 numa rota que existe.

    Raises:
        ErroNaoEncontrado: o desafio nao existe **ou** nao esta aprovado. ⚠️ A
            mesma resposta para os dois casos, de proposito: distinguir "nao
            existe" de "existe e nao foi aprovado" contaria a quem perguntou que
            ha um candidato com aquele identificador.
    """
    agora = agora_utc()
    linha = await repo.por_id(id_desafio)
    if linha is None:
        raise ErroNaoEncontrado("Desafio nao encontrado.", "desafio_inexistente")
    resposta.headers["Cache-Control"] = f"public, max-age={CACHE_SEGUNDOS}"
    return para_resposta(linha, agora=agora)


# ═══════════════════════════════════════════════════════════════════════════
# O ENVIO (T043) — e aqui a conta deixa de ser opcional
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ Ler o desafio de hoje aceita convidado; **resolver, nao**. A partir daqui a
# resposta e sobre uma pessoa: a resolucao aponta para `conta.tb001_usuario`, a
# chave natural da idempotencia e `(desafio, pessoa)`, e o quadro do dia so faz
# sentido com identidade.
#
# ⚠️ **O aplicativo nao espera esta resposta** (RF-DES-030): o veredito ja
# apareceu na tela, e o envio sobe pelo outbox. Por isso o codigo HTTP importa
# mais que o corpo — e o `409` de "a partida ainda nao chegou" e o unico que pede
# reenvio.


def obter_servico_envio(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoEnvio:
    """Monta o servico de escrita ligado a sessao da requisicao."""
    return ServicoEnvio(RepositorioEnvio(sessao))


@router.post("/{id_desafio}/resolucao", response_model=RespostaDeResolucao)
async def enviar_resolucao(
    id_desafio: UUID,
    envio: EnvioDeResolucao,
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    servico: ServicoEnvio = Depends(obter_servico_envio),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> RespostaDeResolucao:
    """Registra a resolucao (ou a tentativa que falhou) e o extrato de XP.

    ⚠️ **`aceita: true` significa "recebi e gravei", nunca "conferi"**
    (RF-DES-036). A validacao roda fora do caminho da requisicao, em lote e com
    atraso: e **auditoria**, nao liberacao. E se ela discordar, ⛔ **vale o
    aplicativo** (RF-DES-032) — a pessoa continua no quadro e a divergencia vira
    linha no painel de curadoria.

    Raises:
        PartidaAindaNaoChegou: 409. ⚠️ **Reenvie**, nao descarte.
        ErroNegocio: 400, dado impossivel (RF-DES-033).
    """
    resultado = await servico.registrar_resolucao(
        id_desafio=id_desafio, id_usuario=dono.id_usuario, envio=envio
    )
    log.info(
        "desafio: resolucao registrada",
        extra={
            "id_desafio": str(id_desafio),
            "veredito": envio.veredito,
            "ja_existia": resultado.resposta.ja_existia,
            "parcelas": resultado.parcelas_gravadas,
            # O que este envio pos no ranking (T082) - e o numero a procurar no
            # log quando alguem disser que resolveu e o XP nao subiu.
            "xp_creditado": resultado.xp_creditado,
        },
    )
    return resultado.resposta


@router.post("/{id_desafio}/dica", status_code=204)
async def registrar_dica(
    id_desafio: UUID,
    envio: EnvioDeDica,
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    servico: ServicoEnvio = Depends(obter_servico_envio),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> None:
    """Registra que a 1a ou a 2a dica foi gasta.

    ⚠️ **Chamada no instante em que o premiado se COMPLETA** — a rede ja esta la
    naquele momento, e e o unico instante em que se sabe que a recompensa foi
    concedida. ⛔ Premiado interrompido **nao consome** (RF-DES-056): quem chama
    esta rota e o callback de recompensa, e nunca a abertura do anuncio.

    ⚠️ **O contador vive no servidor** porque o teto de duas dicas e **por
    desafio** (RF-DES-057), e tentar e ilimitado no dia: fechar o aplicativo
    encerra a tentativa, nao o dia, e um contador local daria dicas infinitas a
    quem reabrisse.

    Responde `204` — nao ha corpo a devolver, e o aplicativo nao espera nada.
    """
    nova = await servico.registrar_dica(
        id_desafio=id_desafio, id_usuario=dono.id_usuario, envio=envio
    )
    log.info(
        "desafio: dica registrada",
        extra={
            "id_desafio": str(id_desafio),
            "grau": envio.grau,
            "nova": nova,
        },
    )


# ═══════════════════════════════════════════════════════════════════════════
# O QUADRO E O REPLAY (T044)
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Exigem rede** (RF-DES-123) — sao dados de outras pessoas. Isso **nao
# impede jogar**: o botao de jogar continua funcionando sem rede, porque o
# desafio ja foi baixado.
#
# ⚠️ **Convidado VE o quadro** e nao tem linha propria nem replays. Ver e social;
# ter linha exige identidade, e reagir tambem (RF-DES-084).


def obter_repositorio_impedido(
    sessao: AsyncSession = Depends(obter_sessao),
) -> RepositorioImpedido:
    """A dependencia do repositorio do dia impedido."""
    return RepositorioImpedido(sessao)


@router.post("/impedido", status_code=204)
async def registrar_desafio_impedido(
    envio: EnvioDeDesafioImpedido,
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    repo: RepositorioImpedido = Depends(obter_repositorio_impedido),
) -> Response:
    """Registra o dia em que o desafio NAO COUBE na versao do aplicativo.

    ⚠️ **O que isto protege e a CHAMA** (RF-DES-024): o dia ⛔ **nao conta contra
    a pessoa**. Como a chama e **derivada** — um conjunto de dias lido do
    historico, e nunca um contador —, a unica forma de proteger o dia e gravar
    mais uma **fonte de dias**, e e o que a linha faz.

    ⚠️ **A rota nao tem `{id_desafio}` no caminho**, e e de proposito: quem cai
    aqui pode nem ter conseguido ler a resposta do desafio. O identificador vai
    no corpo, e e opcional.

    ⚠️ **Versao do aplicativo e plataforma saem dos CABECALHOS**, e nunca do
    corpo: elas ja sao obrigatorias em toda requisicao, e aceita-las tambem no
    corpo daria ao aplicativo dois lugares para errar — com o diagnostico sem
    saber em qual acreditar.

    ⚠️ **204 tanto na primeira vez quanto na repeticao.** O `un001_dia_impedido`
    absorve o reenvio, e um 409 aqui faria a fila do aplicativo tratar um fato
    repetido como falha, reenviando para sempre.
    """
    gravou = await repo.gravar(
        id_usuario=dono.id_usuario,
        envio=envio,
        co_versao_app=dono.contexto.versao_app,
        co_plataforma=dono.contexto.plataforma,
    )
    # ⚠️ **Sem isto a linha ⛔ ficava** (26/09/2026): a sessao da requisicao
    # desfaz o que ⛔ foi confirmado. Confirma-se tambem a repeticao (`gravou`
    # falso) - ⛔ ha o que desfazer ali, e um `if` a mais seria so mais um
    # caminho para errar.
    await repo.confirmar()
    log.info(
        "desafio: dia impedido registrado",
        extra={
            "motivo": envio.motivo,
            "desconhecido": envio.desconhecido,
            "ja_existia": not gravou,
        },
    )
    return Response(status_code=204)


def obter_servico_quadro(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoQuadro:
    """Monta o servico do quadro ligado a sessao da requisicao."""
    return ServicoQuadro(RepositorioQuadro(sessao))


def obter_servico_meu_dia(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoMeuDia:
    """Monta o servico do "meu dia" ligado a sessao da requisicao."""
    return ServicoMeuDia(RepositorioMeuDia(sessao))


@router.get("/{id_desafio}/meu-dia", response_model=MeuDia)
async def meu_dia(
    id_desafio: UUID,
    servico: ServicoMeuDia = Depends(obter_servico_meu_dia),
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> MeuDia:
    """O dia da pessoa neste desafio: tentativas, dicas e a resolucao (T085za).

    E o que faz o OUTRO aparelho mostrar o mesmo que o primeiro - e a conta que
    entra num celular onde outra pessoa jogou comecar do dia DELA
    (`DECISOES-do-dono.md` §8z item 13).

    ⚠️ **Exige conta** (`usuario_autenticado`): o dia e pessoal. O convidado ⛔
    tem servidor - o que ele fez vive no aparelho, com o dono dele, ate o login
    levar a fila para a conta (RF-DES-083).
    """
    return MeuDia(
        **await servico.montar(id_desafio=id_desafio, id_usuario=dono.id_usuario)
    )


#: O `?resolvi=true` do quadro e do replay (T085ze, 26/09/2026).
#:
#: ⚠️ **O aplicativo diz que quem olha ja resolveu o desafio** - e a trava de
#: spoiler abre com isso, como abre com a resolucao gravada. Existe para o
#: CONVIDADO (a resolucao dele espera o login na fila do aparelho) e para quem
#: tem conta com a resolucao ainda na fila. O porque de ⛔ ser um passe assinado
#: esta em `ServicoQuadro.replay`.
#:
#: ⚠️ `False` quando ausente: o aplicativo publicado antes deste parametro ⛔ o
#: manda, e continua tendo a trava de sempre.
RESOLVI = Query(
    default=False,
    description="O aplicativo declara que quem olha ja resolveu este desafio.",
)


@router.get("/{id_desafio}/quadro")
async def quadro_do_dia(
    id_desafio: UUID,
    servico: ServicoQuadro = Depends(obter_servico_quadro),
    dono: Optional[UsuarioAutenticado] = Depends(usuario_opcional),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    resolvi: bool = RESOLVI,
) -> dict:
    """O quadro do dia: os quatro mascotes e quem resolveu.

    ⛔ As quatro regras que a tela nao pode contornar moram no servidor: zero
    nunca aparece, fracao abaixo de 20 tentativas nao e servida, so quem resolveu
    aparece, e `ic_publico` desligado some — inclusive no meio do dia.
    """
    return await servico.montar(
        id_desafio=id_desafio,
        id_usuario=dono.id_usuario if dono else None,
        agora=agora_utc(),
        declarou_resolver=resolvi,
    )


@router.get("/{id_desafio}/replay/{sujeito:path}")
async def replay_do_sujeito(
    id_desafio: UUID,
    sujeito: str,
    servico: ServicoQuadro = Depends(obter_servico_quadro),
    dono: Optional[UsuarioAutenticado] = Depends(usuario_opcional),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    resolvi: bool = RESOLVI,
) -> dict:
    """O Raio-X de um sujeito — `eu` · `jogador/{id}` · `desafio`.

    ⚠️ **`{sujeito:path}` porque `jogador/{id}` tem barra dentro.** O contrato
    escreve o sujeito assim, e um parametro comum pararia na primeira `/` — a
    rota nem casaria, e o erro seria um 404 sem explicacao.

    ⚠️ **A trava de spoiler e resolvida AQUI** (403), e nao na tela: esconder so
    na interface deixaria o dado a um `curl` de distancia, e o quadro viraria
    gabarito.
    """
    # `jogador/<id>` chega inteiro; o que o servico quer e o identificador.
    if sujeito.startswith("jogador/"):
        sujeito = sujeito[len("jogador/") :]

    return await servico.replay(
        id_desafio=id_desafio,
        sujeito=sujeito,
        id_usuario=dono.id_usuario if dono else None,
        agora=agora_utc(),
        declarou_resolver=resolvi,
    )


# ═══════════════════════════════════════════════════════════════════════════
# AS REACOES DO QUADRO (T077)
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Exigem conta** (RF-DES-084): sem identidade ⛔ nao ha como honrar *"uma
# reacao por pessoa, por linha"*. O convidado **ve** o quadro e ⛔ nao reage -
# ver e social; reagir exige saber quem e.
#
# ⚠️ **Sao DOIS verbos, e ⛔ nao um toggle.** `POST` poe (ou troca); `DELETE`
# desfaz. Um `POST` que alternasse apagaria a reacao no segundo toque de um
# duplo toque acidental - e num reenvio da rede, sem ninguem ter tocado duas
# vezes.


def obter_servico_reacao(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoReacao:
    """Monta o servico de reacao ligado a sessao da requisicao."""
    return ServicoReacao(RepositorioReacao(sessao))


@router.post("/{id_desafio}/reacao")
async def reagir_a_uma_linha(
    id_desafio: UUID,
    envio: EnvioDeReacao,
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    servico: ServicoReacao = Depends(obter_servico_reacao),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> dict:
    """Poe - ou **troca** - a minha reacao na linha de outra pessoa.

    ⚠️ **Repetir o mesmo pedido ⛔ nao apaga nada**: ele deixa a reacao onde ela
    ja estava. Desfazer e o `DELETE .../reacao/{id_jogador}`, que e explicito.

    Responde com a contagem **nova** daquela linha e com qual e a minha reacao
    agora - e ⛔ nao `204`: com um `204` a tela teria de somar 1 no que tinha, e
    erraria na troca (em que o total ⛔ nao muda) e sempre que outra pessoa
    tivesse reagido nesse meio-tempo.
    """
    corpo = await servico.reagir(
        id_desafio=id_desafio,
        id_usuario=dono.id_usuario,
        id_jogador=envio.id_jogador,
        co_tipo_reacao=envio.tipo,
        agora=agora_utc(),
    )
    log.info(
        "desafio: reacao gravada",
        extra={
            "id_desafio": str(id_desafio),
            "id_jogador": str(envio.id_jogador),
            "tipo": envio.tipo,
        },
    )
    return corpo


@router.delete("/{id_desafio}/reacao/{id_jogador}")
async def desfazer_reacao(
    id_desafio: UUID,
    id_jogador: UUID,
    dono: UsuarioAutenticado = Depends(usuario_autenticado),
    servico: ServicoReacao = Depends(obter_servico_reacao),
    _contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
) -> dict:
    """Tira a minha reacao da linha daquela pessoa.

    ⚠️ **⛔ Nao reclama se ⛔ nao havia nenhuma** - desfazer duas vezes deixa a
    linha sem reacao das duas vezes, que e o que a pessoa queria.

    ⚠️ **A pessoa vem no CAMINHO, e ⛔ nao num corpo.** Um `DELETE` com corpo e
    legal, mas atravessa mal: ha proxy e cliente que o descartam em silencio, e o
    pedido chegaria aqui sem saber de quem e a linha. ⛔ E ⛔ nao ha `tipo` a
    dizer: ha **uma** reacao minha por linha, entao desfazer ⛔ nao precisa
    escolher qual.
    """
    corpo = await servico.desfazer(
        id_desafio=id_desafio,
        id_usuario=dono.id_usuario,
        id_jogador=id_jogador,
    )
    log.info(
        "desafio: reacao desfeita",
        extra={
            "id_desafio": str(id_desafio),
            "id_jogador": str(id_jogador),
        },
    )
    return corpo
