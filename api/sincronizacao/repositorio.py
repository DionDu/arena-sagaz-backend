"""Repositório de sincronização (spec 006 / US1 — T032/T033).

Escrita nas tabelas ``partida.*``/``jogo_pontinhos.*``/``progressao.*`` e leitura
pelas VIEWs, com ``sqlalchemy.text(...)`` e parâmetros nomeados (nunca
interpolação — anti-SQL-injection). Segue o mesmo estilo de ``api/conta/repositorio.py``.

⚠️ TESTES DE INTEGRAÇÃO PENDENTES: este SQL só roda contra o Postgres com a
migração ``0003_conta_nuvem`` aplicada. Os testes de CONTRATO (T023/T024) usam um
repositório FALSO e validam o serviço/rotas sem banco. A validação do SQL real
depende de aplicar a migração (Railway des) e rodar os testes de integração.

Idempotência:
 • ingestão de partida → ``INSERT ... ON CONFLICT (co_evento) DO UPDATE ... WHERE
   co_status = 'em_andamento' RETURNING id_partida, (xmax = 0)``;
 • jogadas → ``INSERT ... ON CONFLICT DO NOTHING RETURNING`` (append-only);
 • merge convidado → ``INSERT ... ON CONFLICT (co_lote_migracao) DO NOTHING RETURNING``.

⚠️ **A ingestão de partida virou ``DO UPDATE`` em 10/09/2026 (T045, RF-DES-213).**
Antes era ``DO NOTHING``, e isso descartava **em silêncio** o segundo envio de uma
partida de desafio — aquela em que a linha de chegada cai antes do fim, a
resolução sobe no instante do objetivo e o resto dos lances sobe depois. A partida
ficava ``em_andamento`` para sempre, sem ``dh_fim`` e sem replay (RF-DES-187).

⛔ **O ``WHERE co_status = 'em_andamento'`` é o que impede isso de virar "o último
envio manda"**: sem ele, um reenvio antigo do outbox reabriria uma partida já
concluída — pior que o defeito que a mudança conserta.
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.desafios.repositorio_envio import SQL_CREDITAR_NA_CONTA
from api.sincronizacao import dimensoes
from api.sincronizacao.bonus_das_conquistas import bonus_da_conquista

logger = logging.getLogger(__name__)

# As chaves de extensao que ESTE backend sabe gravar. Tudo o que nao estiver
# aqui e das chaves genericas da jogada e uma extensao de um jogo que ainda nao
# existe deste lado.
_EXTENSOES_CONHECIDAS = frozenset(
    {"pontinhos", "velha", "damas", "quatro", "xadrez", "gamao"}
)

# A forma de uma casa do xadrez: a coluna de `a` a `h` e a fileira de 1 a 8. E
# o mesmo `CHECK` da `jogo_xadrez.tb003_recusa` (0039); conferir aqui antes do
# INSERT troca um 500 (que travaria a fila do aparelho) por uma recusa a menos.
_CASA_DO_XADREZ = re.compile(r"^[a-h][1-8]$")

# As formas que os `CHECK` da `0042_schema_jogo_gamao` cobram, conferidas AQUI
# antes do INSERT (spec 014, T048). Um texto fora da forma faria o CHECK estourar
# com 500, e o evento ficaria preso na fila do aparelho para sempre; conferido
# antes, o pior caso e perder o detalhe do gamao daquela partida ou daquela vez,
# com aviso (a mesma assimetria da V-5).
#
# · O lugar da recusa, no vocabulario padrao, na numeracao de quem tocou: o
#   triangulo de 1 a 24, `bar` (o meio) na origem e `off` (fora) no destino.
_ORIGEM_DO_GAMAO = re.compile(r"^([1-9]|1[0-9]|2[0-4]|bar)$")
_DESTINO_DO_GAMAO = re.compile(r"^([1-9]|1[0-9]|2[0-4]|off)$")
# · O GNU Backgammon ID: 14 caracteres do Position ID, dois-pontos, 12 do Match
#   ID, do alfabeto do base64.
_GNUBG_ID = re.compile(r"^[A-Za-z0-9+/]{14}:[A-Za-z0-9+/]{12}$")
# · As roladas de abertura: dois digitos de 1 a 6 por rolada, separadas por
#   virgula (`44,26`).
_DADOS_ABERTURA = re.compile(r"^[1-6][1-6](,[1-6][1-6])*$")

# Quantas recusas o servidor aceita por partida.
#
# ⚠️ **O app já conta 50 e para de gravar. Este teto é o SEGUNDO**, e existe
# porque o servidor não pode confiar na contagem do cliente: um defeito em laço
# num app em campo mandaria milhares de linhas, e quem paga a conta do banco é
# este lado. O excedente é DESCARTADO com aviso — nunca faz o evento ser
# rejeitado, pela mesma assimetria da V-5: perder algumas recusas é barato,
# perder a partida inteira não é.
_TETO_DE_RECUSAS_POR_PARTIDA = 50

# Os campos da jogada GENERICA. Precisam ser listados para distinguir "campo da
# jogada" de "extensao de jogo" ao varrer o dicionario recebido.
_CAMPOS_GENERICOS_DA_JOGADA = frozenset(
    {
        "id_jogada",
        "nu_ordem",
        "nu_jogador",
        "dh_jogada",
        "nu_timer_ms",
        "nu_tempo_decisao_ms",
        "co_origem_decisao",
        # O poder "voltar jogada" (T203). ⚠️ Sao GENERICOS, e nao das damas: o
        # poder nasceu em `lib/core/poderes/` e vale para qualquer jogo do hub.
        # Uma jogada desfeita e uma jogada desfeita em qualquer tabuleiro.
        "nu_lance",
        "ic_cancelada",
        "co_poder",
        "dh_cancelamento",
    }
)


# Os campos da PARTIDA generica. Mesmo papel da lista de jogada acima, para o
# nivel de cima: distinguir "campo da partida" de "extensao de jogo".
#
# ⚠️ Esta lista nasceu em 20/08/2026, com as damas, e ela conserta um ponto cego:
# ate entao NENHUM jogo tinha extensao de PARTIDA, entao a varredura so existia
# para a jogada. Um app que mandasse `partida["xadrez"]` nao seria avisado —
# nao daria erro, mas tambem nao deixaria rastro nenhum de que faltava um
# ingestor. O buraco nao era teorico: as damas sao justamente o primeiro caso.
_CAMPOS_GENERICOS_DA_PARTIDA = frozenset(
    {
        "id_partida",
        "co_evento",
        "co_jogo",
        "co_variante",
        "co_modo",
        "id_usuario",
        "id_usuario_j2",
        "co_dificuldade",
        "nu_placar_j1",
        "nu_placar_j2",
        "ic_pontua",
        "co_status",
        "co_lote_migracao",
        "dh_inicio",
        "dh_fim",
        "nu_offset_minuto_j1",
        "nu_offset_minuto_j2",
        # Quantos USOS de poder houve na partida (T204). ⚠️ So chega quando e
        # maior que zero: o app o omite no caso comum, para o payload dos jogos
        # sem poder continuar byte a byte igual ao que ja esta em campo.
        "qt_usos_poder",
        # Resultado explicito da partida do ponto de vista do J1 (T168 da spec
        # 010): 'venceu_j1' | 'venceu_j2' | 'empate'. Opcional: a 1.3.1 em campo
        # nao envia, e uma partida em_andamento na 1a leva tambem nao.
        "co_resultado",
        # Campo de app antigo: a coluna sumiu na migracao 0007 e o valor e
        # ignorado, mas ele ainda chega. Listar aqui evita um warning inutil a
        # cada partida de quem nao atualizou.
        "co_anonimo",
    }
)


def _avisar_extensao_desconhecida(jogada: dict[str, Any]) -> None:
    """Registra (sem rejeitar) uma extensao de jogo que este backend nao conhece.

    ⚠️ **Ignorar e deliberado** — decisao V-5 de
    `specs/007-jogo-da-velha/data-model.md`, e diretriz do dono em 2026-08-06:
    nada do jogo novo pode quebrar quem esta com o app antigo.

    A assimetria e o que decide. Rejeitar faz o app **descartar o evento
    inteiro** (contrato escrito no proprio `validacao.py`), jogando fora a
    **partida completa** do usuario para nao perder um detalhe que este backend
    nao saberia guardar de todo modo. Ignorar perde o detalhe; rejeitar perde a
    partida.

    O `warning` existe para que o silencio nao seja total: e ele que avisa que
    ha um app em campo mais novo que este backend, e que falta um ingestor.
    """
    _avisar(jogada, _CAMPOS_GENERICOS_DA_JOGADA, "jogada")


def _avisar_extensao_de_partida_desconhecida(partida: dict[str, Any]) -> None:
    """O mesmo da funcao acima, um nivel acima: na PARTIDA.

    Existe desde 20/08/2026, quando as damas trouxeram a primeira extensao de
    partida do app. Antes disso a varredura so cobria a jogada, e uma extensao
    de partida desconhecida passava em silencio TOTAL — sem erro e sem rastro.
    """
    _avisar(partida, _CAMPOS_GENERICOS_DA_PARTIDA, "partida")


def _avisar(dado: dict[str, Any], genericos: frozenset[str], onde: str) -> None:
    """O corpo comum das duas funcoes acima.

    ⚠️ **Uma funcao, e nao duas parecidas.** As duas varreduras fazem exatamente
    a mesma coisa sobre dicionarios diferentes; escreve-las duas vezes e o
    caminho conhecido para uma delas ganhar uma correcao que a outra nao recebe.

    Um valor que nao e `dict` nao e extensao — e so um campo solto que este
    backend nao conhece (um campo novo da partida generica, por exemplo), e
    ignora-lo em silencio e o comportamento correto: e exatamente a tolerancia a
    mudancas aditivas que o contrato de versionamento da API exige.
    """
    for chave in dado:
        if chave in genericos or chave in _EXTENSOES_CONHECIDAS:
            continue
        if not isinstance(dado.get(chave), dict):
            continue
        logger.warning(
            "Extensao de %s desconhecida: %r. O evento foi ACEITO e a extensao "
            "ignorada (decisao V-5). Provavel app mais novo que este backend; "
            "falta o ingestor deste jogo.",
            onde,
            chave,
        )


def _data(valor: Any) -> date | None:
    """Converte para ``date`` (coluna ``dt_ultimo_dia_jogado`` é DATE, e o
    asyncpg é estrito: DATE quer ``date``, não ``datetime`` nem ``str``). Aceita
    ``date``/``datetime``/ISO-string; qualquer coisa inválida vira ``None``."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    dt = _dt(valor)
    return dt.date() if dt else None


def _dt(valor: Any) -> datetime | None:
    """Converte uma string ISO-8601 (como o app envia, ex.:
    ``2026-07-04T11:38:00.000``) em ``datetime``.

    ⚠️ CRÍTICO: o ``asyncpg`` é ESTRITO com tipos — ele NÃO aceita ``str`` para
    colunas ``TIMESTAMPTZ`` (espera um ``datetime``), e lança ``DataError`` se
    receber uma string. Sem esta conversão, gravar uma partida estoura com 500 e
    o evento fica "pendente" para sempre no app. ``None`` e ``datetime`` passam
    direto; string inválida vira ``None`` (a coluna NOT NULL então acusa o
    problema de forma clara)."""
    if valor is None or isinstance(valor, datetime):
        return valor
    try:
        # `Z` (UTC) → offset explícito, que o fromisoformat entende.
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00"))
    except ValueError:
        return None


# ── O gamao: os `CHECK` da 0042 conferidos antes do INSERT (T048) ────────────


def _inteiro(valor: Any) -> bool:
    """`True` para um inteiro de verdade. ⚠️ `bool` e subclasse de `int` em
    Python (`True == 1`), e um `true` vindo do JSON nao e um numero de jogador."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def _texto(valor: Any, maximo: int, *, vazio: bool = False) -> bool:
    """`True` para um texto que cabe no `VARCHAR(maximo)` (vazio so se [vazio])."""
    return isinstance(valor, str) and len(valor) <= maximo and (vazio or valor != "")


def _problemas_da_partida_gamao(gamao: dict[str, Any]) -> list[str]:
    """O que, na extensao de partida do gamao, faria um `CHECK` ou um `NOT NULL`
    da `jogo_gamao.tb001_partida` estourar. Lista vazia = pode gravar.

    Cada item espelha uma restricao da 0042 (o nome dela entre parenteses), e o
    cadeado `test_contrato_extensao_gamao.py` confere que cada uma e pega."""
    problemas = []
    if not _texto(gamao.get("co_versao_motor"), 60):
        problemas.append("co_versao_motor ausente ou longo")
    if not _texto(gamao.get("co_versao_contrato"), 20):
        problemas.append("co_versao_contrato ausente ou longo")
    if not _texto(gamao.get("co_posicao_inicial"), 160):
        problemas.append("co_posicao_inicial ausente ou longa")
    gnubg = gamao.get("co_gnubg_id_inicial")
    if not isinstance(gnubg, str) or not _GNUBG_ID.match(gnubg):
        problemas.append("co_gnubg_id_inicial fora da forma (ck_gamao_gnubg_id_inicial)")
    quem = gamao.get("co_quem_comeca")
    if quem not in ("j1", "j2", "sorte"):
        problemas.append("co_quem_comeca fora de j1/j2/sorte (ck_gamao_quem_comeca)")
    roladas = gamao.get("nu_roladas_abertura") or 0
    if not _inteiro(roladas) or roladas < 0:
        problemas.append("nu_roladas_abertura negativa (ck_gamao_roladas_abertura)")
    elif roladas > 0 and quem != "sorte":
        problemas.append("roladas de abertura sem Sorte (ck_gamao_roladas_so_com_sorte)")
    dados = gamao.get("co_dados_abertura")
    if dados is not None and (not isinstance(dados, str) or not _DADOS_ABERTURA.match(dados)):
        problemas.append("co_dados_abertura fora da forma (ck_gamao_dados_abertura)")
    elif (dados is not None) != (quem == "sorte"):
        problemas.append("co_dados_abertura so com Sorte (ck_gamao_abertura_so_com_sorte)")
    elif dados is not None and _inteiro(roladas) and len(dados) != 3 * roladas - 1:
        problemas.append("co_dados_abertura nao bate com as roladas (ck_gamao_abertura_conta)")
    if gamao.get("co_jogador_inicial") not in (1, -1) or not _inteiro(gamao.get("co_jogador_inicial")):
        problemas.append("co_jogador_inicial fora de 1/-1 (ck_gamao_jogador_inicial)")
    if not _inteiro(gamao.get("nu_semente_partida")):
        problemas.append("nu_semente_partida ausente")
    return problemas


#: Os codigos da `tb907_situacao_vez` que a regra "sem jogada <=> nenhum
#: movimento" cobra. Um codigo desconhecido vai ao 9999, que o CHECK isenta.
_SITUACOES_CONHECIDAS_DO_GAMAO = frozenset({"escolheu", "sem_escolha", "sem_jogada"})


def _problemas_da_jogada_gamao(gamao: dict[str, Any]) -> list[str]:
    """O que, na extensao de jogada do gamao, faria um `CHECK` ou um `NOT NULL`
    da `jogo_gamao.tb002_jogada` estourar. Lista vazia = pode gravar."""
    problemas = []
    if gamao.get("co_jogador") not in (1, -1) or not _inteiro(gamao.get("co_jogador")):
        problemas.append("co_jogador fora de 1/-1 (ck_gamao_jogador)")
    if not _texto(gamao.get("co_posicao_antes"), 160):
        problemas.append("co_posicao_antes ausente ou longa")
    gnubg = gamao.get("co_gnubg_id_antes")
    if not isinstance(gnubg, str) or not _GNUBG_ID.match(gnubg):
        problemas.append("co_gnubg_id_antes fora da forma (ck_gamao_gnubg_id_antes)")
    rolada = gamao.get("nu_rolada")
    if not _inteiro(rolada) or rolada < 0:
        problemas.append("nu_rolada ausente ou negativa (ck_gamao_rolada)")
    d1, d2 = gamao.get("nu_dado_1"), gamao.get("nu_dado_2")
    dados_validos = _inteiro(d1) and _inteiro(d2) and 1 <= d1 <= 6 and 1 <= d2 <= 6
    if not dados_validos:
        problemas.append("dados fora de 1 a 6 (ck_gamao_dados)")
    movimentos = gamao.get("co_movimentos") or ""
    padrao = gamao.get("co_jogada_padrao") or ""
    if not _texto(movimentos, 80, vazio=True):
        problemas.append("co_movimentos longo")
    if not _texto(padrao, 40, vazio=True):
        problemas.append("co_jogada_padrao longa")
    if (padrao == "") != (movimentos == ""):
        problemas.append("so uma das escritas da jogada vazia (ck_gamao_jogada_padrao)")
    quantos = gamao.get("qt_movimentos") or 0
    if not _inteiro(quantos) or not 0 <= quantos <= 4:
        problemas.append("qt_movimentos fora de 0 a 4 (ck_gamao_qt_movimentos)")
    elif dados_validos and quantos > (4 if d1 == d2 else 2):
        problemas.append("movimentos demais para a rolada (ck_gamao_movimentos_da_rolada)")
    situacao = gamao.get("co_situacao_vez")
    if situacao in _SITUACOES_CONHECIDAS_DO_GAMAO and _inteiro(quantos):
        if (situacao == "sem_jogada") != (quantos == 0):
            problemas.append("sem jogada <=> nenhum movimento (ck_gamao_sem_jogada)")
    if gamao.get("co_motor_busca") not in (None, "dart", "rust"):
        problemas.append("co_motor_busca fora de dart/rust (ck_gamao_motor_busca)")
    if gamao.get("qt_posicoes_avaliadas") is not None and gamao.get("nu_semente") is None:
        problemas.append("vez da CPU sem a semente (ck_gamao_semente_da_cpu)")
    return problemas


def _offset(valor: Any) -> int | None:
    """Sanitiza o offset de fuso (minutos em relação ao UTC, ex.: −180 = BRT).

    Só aceita inteiro dentro de −840..+840 (UTC−14 a UTC+14, os extremos que
    existem de verdade). Qualquer outra coisa vira ``None`` — assim um valor podre
    do cliente NÃO estoura o CHECK da coluna e derruba a partida inteira com 500.
    A coluna é anulável de propósito (apps antigos não mandam este campo)."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        return None
    return valor if -840 <= valor <= 840 else None


def _inteiro_nao_negativo(valor: Any, *, teto: int = 999) -> int:
    """Sanitiza uma CONTAGEM que vem do cliente (hoje: ``qt_usos_poder``).

    Devolve ``0`` para qualquer coisa que nao seja um inteiro dentro de
    ``0..teto`` — inclusive ``None``, que e o caso comum: o app so envia a chave
    quando ela e maior que zero, para o payload dos jogos sem poder continuar
    identico ao que ja esta em campo.

    ⚠️ **Por que sanitizar em vez de confiar.** A coluna e ``SMALLINT NOT NULL``
    com ``CHECK (qt_usos_poder >= 0)``. Um valor podre do cliente — negativo, uma
    string, um numero absurdo — estouraria o CHECK ou o tipo e derrubaria a
    **partida inteira** com 500; e a partida da pessoa ficaria presa para sempre
    na fila de sincronizacao daquele aparelho. E a mesma assimetria da decisao
    V-5, e a mesma escolha de :func:`_offset`: perder um numero de telemetria e
    barato, perder a partida nao e.

    ⚠️ ``bool`` e ``int`` em Python (``True == 1``), e por isso ele e recusado
    explicitamente: ``"qt_usos_poder": true`` viraria "um uso" em silencio.

    O teto de 999 nao e uma regra de jogo — os limites por personagem vivem no
    Remote Config e mudam sem migracao. Ele so barra o absurdo.
    """
    if isinstance(valor, bool) or not isinstance(valor, int):
        return 0
    return valor if 0 <= valor <= teto else 0


#: Os três únicos valores aceitos por ``ck_partida_resultado`` (migração 0038),
#: sempre do ponto de vista do Jogador 1 (azul; humano em ``vs_cpu``).
RESULTADOS_VALIDOS_PARTIDA = frozenset({"venceu_j1", "venceu_j2", "empate"})


def normalizar_resultado_partida(valor: Any) -> str | None:
    """Sanitiza ``co_resultado`` do payload da partida antes de ir ao SQL.

    Devolve o código somente quando [valor] é uma ``str`` pertencente a
    :data:`RESULTADOS_VALIDOS_PARTIDA`. Qualquer outra coisa — chave ausente,
    ``None``, caixa diferente (``"EMPATE"``), espaço sobrando, número, booleano
    ou estrutura — vira ``None``.

    ⚠️ **Por que sanitizar em vez de recusar ou confiar no CHECK do banco.**
    Se um valor fora dos três chegasse ao ``INSERT``, ``ck_partida_resultado``
    explodiria dentro do ``SAVEPOINT`` do lote, o evento cairia em ``falhas``
    (``falha_processamento``) e o app **apagaria** a partida da fila de envio
    para sempre. E recusar na validação teria o mesmo efeito (``rejeitados``
    também é descartado pelo app). Gravando ``None``, a partida é preservada e
    a contagem cai na dedução pelo placar, exatamente como na 1.3.1.
    """
    if isinstance(valor, str) and valor in RESULTADOS_VALIDOS_PARTIDA:
        return valor
    return None


def desfecho_da_partida(partida: dict[str, Any]) -> tuple[int, int, int]:
    """Devolve ``(vit, der, emp)`` do ponto de vista do J1 para a progressão.

    Regra da T168 (spec 010):

    * Quando ``co_resultado`` vem válido, o servidor **confia** nele sem cruzar
      com o placar. Nas damas o placar é o número de peças restantes no fim da
      partida, então um empate legítimo por repetição ou lances sem captura com
      5×3 peças precisa contar como ``empate`` (``(0, 0, 1)``), igual ao que o
      próprio app contou em ``ProgressaoProvider.registrarPartida``. Não há
      vetor de fraude de XP aqui: ``co_resultado`` só move o contador V/D/E,
      enquanto o XP vem das parcelas validadas em ``validacao.py``.
    * Quando ``co_resultado`` não vem (app 1.3.1 e anteriores) ou é descartado
      por inválido, vale a comparação de ``nu_placar_j1`` e ``nu_placar_j2``,
      dando exatamente os mesmos números de hoje (§8zzzz10).

    A soma da tupla devolvida é sempre ``1``.
    """
    informado = normalizar_resultado_partida(partida.get("co_resultado"))
    if informado == "venceu_j1":
        return (1, 0, 0)
    if informado == "venceu_j2":
        return (0, 1, 0)
    if informado == "empate":
        return (0, 0, 1)

    j1 = int(partida.get("nu_placar_j1", 0))
    j2 = int(partida.get("nu_placar_j2", 0))
    return (
        1 if j1 > j2 else 0,
        1 if j1 < j2 else 0,
        1 if j1 == j2 else 0,
    )


def bloco_contadores_consistente(
    partidas: int, vitorias: int, derrotas: int, empates: int
) -> bool:
    """``True`` quando o bloco ``(partidas, V, D, E)`` fecha a soma exigida por
    ``validacao.py``: contadores não-negativos e ``V + D + E <= partidas``."""
    return (
        partidas >= 0
        and vitorias >= 0
        and derrotas >= 0
        and empates >= 0
        and (vitorias + derrotas + empates) <= partidas
    )


def escolher_bloco_contadores_reconciliacao(
    *,
    atual: tuple[int, int, int, int],
    recebido: tuple[int, int, int, int],
) -> tuple[int, int, int, int]:
    """Escolhe o bloco ``(nu_partidas, nu_vitorias, nu_derrotas, nu_empates)``
    de UM lado só na reconciliação do servidor (T170 da spec 010).

    Até 30/10/2026 ``reconciliar_progressao`` aplicava ``GREATEST`` campo a
    campo: dois retratos que fechavam a soma sozinhos (ex.: servidor ``152 / 56 /
    90 / 6`` pelo placar das damas e aparelho ``152 / 54 / 90 / 8`` pelo empate)
    viravam ``152 / 56 / 90 / 8`` (soma ``154 > 152``), fabricando linha
    inconsistente no servidor.

    O ``recebido`` chega aqui depois de passar por ``validar_reconciliacao``
    (portanto sempre fecha a soma ``V + D + E <= partidas``). O servidor adota o
    bloco ``recebido`` inteiro quando:

    1. o aparelho conhece MAIS partidas que o servidor (``rec_part > atu_part``:
       algum evento de partida se perdeu antes de chegar); OU
    2. a linha atual do servidor já está inconsistente
       (``atu_vit + atu_der + atu_emp > atu_part``) — auto-reparo mesmo quando o
       aparelho manda igual ou menor número de partidas.

    Caso contrário (servidor consistente e ``atu_part >= rec_part``), preserva o
    bloco atual do servidor inteiro, sem misturar campos.
    """
    atu_part, atu_vit, atu_der, atu_emp = atual
    rec_part, _, _, _ = recebido
    atual_fecha = bloco_contadores_consistente(
        atu_part, atu_vit, atu_der, atu_emp
    )
    if rec_part > atu_part or not atual_fecha:
        return recebido
    return atual


def calcular_sequencia_de_dias(dias: list[date]) -> int:
    """Calcula a "chama" (sequência) a partir da lista de **dias LOCAIS distintos**
    em que o jogador jogou, em ordem CRESCENTE.

    É a MESMA regra "gentil" do app (``ProgressaoProvider._atualizarSequencia``),
    reproduzida aqui para o servidor ser a fonte autoritativa:

    - primeiro dia → 1;
    - jogou no dia seguinte (gap = 1) → **+1**;
    - faltou alguns dias (gap > 1) → **decai** ``gap-1``, nunca abaixo de 1
      (não zera: a chama é gentil).

    Como os dias são DISTINTOS e ORDENADOS, o gap é sempre ≥ 1 (não há o caso
    "relógio voltou" daqui). Lista vazia → 0 (nunca jogou)."""
    seq = 0
    anterior: date | None = None
    for dia in dias:
        if anterior is None:
            seq = 1
        else:
            gap = (dia - anterior).days
            if gap == 1:
                seq += 1
            elif gap > 1:
                seq = max(1, seq - (gap - 1))
        anterior = dia
    return seq


def _versoes_do_motor(bruto: Any) -> Any:
    """Normaliza `co_versao_motor` para a forma composta `dart_X[|rust_Y]`.

    Desde a migracao `0014` a coluna guarda as versoes dos DOIS motores:
    `dart_1.1.0|rust_0.2.0`, ou `dart_1.1.0` quando o aparelho nao tinha o
    binario nativo.

    (!) **Isto existe para a invariante nao depender de qual build sincronizou.**
    Uma build anterior a 27/08/2026 manda `1.1.0` — a versao do Dart, sem
    prefixo. Deixa-la passar daria DUAS formas na mesma coluna, e todo
    `split_part` teria de adivinhar qual esta lendo. Prefixando aqui, a regra
    *"toda linha e `dart_X` ou `dart_X|rust_Y`"* vale sempre.

    Nao e reescrever o que o app disse: aquela build so conhecia o motor Dart, e
    `dart_1.1.0` diz exatamente isso, por extenso.
    """
    if not isinstance(bruto, str) or not bruto:
        return bruto
    # Ja composto? O prefixo do primeiro pedaco denuncia.
    if bruto.split("|", 1)[0].startswith("dart_"):
        return bruto
    return f"dart_{bruto}"


class RepositorioSincronizacao:
    """Acesso a partidas/jogadas/XP/progressão para a sincronização.

    Recebe a [AsyncSession] da requisição. Faz `flush` (para o RETURNING) mas
    NÃO faz `commit` — quem orquestra a transação é a rota (tudo atômico).
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self.sessao = sessao

    # ── Ingestão de um evento de partida (idempotente por co_evento) ──────────

    async def gravar_evento(
        self,
        *,
        id_usuario: str,
        co_evento: str,
        payload: dict[str, Any],
    ) -> bool:
        """Grava a partida + jogadas + extensão Pontinhos + XP e incrementa a
        progressão, tudo na transação da requisição. Idempotente: se o
        ``co_evento`` já existe, não faz nada e devolve ``False``.

        ⚠️ O app **ainda pode enviar** ``co_anonimo`` no payload da partida, mas a
        coluna **não existe mais** (migração 0007) e o campo é **ignorado**. Quem
        identifica o dono é o ``id_usuario`` do token — e ele já é um pseudônimo
        (a exclusão de conta ANONIMIZA a linha, não a deleta). Apps antigos em
        campo continuam funcionando: o campo extra do payload simplesmente não é
        lido.
        """
        partida = payload.get("partida") or {}

        # 1) Partida (raiz do evento). O `ON CONFLICT (co_evento)` garante o
        #    dedupe. O id_usuario é SEMPRE o do token (ignora o valor do cliente).
        #
        # ⚠️ **`DO UPDATE`, e não `DO NOTHING` — a correção de T045 (RF-DES-213).**
        #    Quando a linha de chegada de um desafio cai ANTES do fim da partida,
        #    o app sobe a partida ainda `em_andamento` (para a resolução poder ser
        #    gravada no instante do objetivo) e a completa depois. Com
        #    `DO NOTHING`, o segundo envio era **descartado em silêncio**: a
        #    partida ficava `em_andamento` para sempre, sem replay (RF-DES-187) e
        #    sem `dh_fim`.
        #
        # ⛔ **E o `WHERE co_status = 'em_andamento'` NÃO é detalhe.** Sem ele, a
        #    idempotência do `co_evento` viraria "o último envio manda", e um
        #    reenvio antigo do outbox **reabriria** uma partida já concluída — o
        #    que é pior que o defeito que isto conserta. Com ele, a mudança é de
        #    mão única: `em_andamento → concluida/abandonada`, e nunca de volta.
        #
        # ⚠️ **`xmax = 0` distingue INSERT de UPDATE.** É o truque do Postgres: na
        #    linha recém-inserida `xmax` é zero; na atualizada, carrega a
        #    transação que a travou. Sem isso não daria para saber se este envio
        #    é o primeiro (grava tudo) ou a completação (grava só o que falta) — e
        #    gravar tudo de novo duplicaria o XP da partida.
        # Sanitiza `co_resultado` (T168) antes do SQL: qualquer valor fora dos
        # três permitidos pelo CHECK vira NULL, registrando aviso sem nunca
        # derrubar nem recusar a partida. Ausência/None (caso da 1.3.1 e da 1ª
        # leva `em_andamento`) é normal e não gera aviso.
        bruto_resultado = partida.get("co_resultado")
        co_resultado = normalizar_resultado_partida(bruto_resultado)
        if bruto_resultado is not None and co_resultado is None:
            logger.warning(
                "co_resultado invalido na partida %r: %r. Gravado como NULL "
                "(contagem cai no placar) para nao estourar o CHECK nem perder "
                "a partida.",
                partida.get("id_partida"),
                bruto_resultado,
            )

        sql_partida = text(
            """
            INSERT INTO partida.tb001_partida
              (id_partida, co_evento, co_jogo, co_variante, co_modo, id_usuario,
               id_usuario_j2, co_dificuldade, nu_placar_j1,
               nu_placar_j2, ic_pontua, co_status, co_lote_migracao,
               dh_inicio, dh_fim, nu_offset_minuto_j1, nu_offset_minuto_j2,
               qt_usos_poder, co_resultado)
            VALUES
              (:id_partida, :co_evento, :co_jogo, :co_variante, :co_modo,
               :id_usuario, :id_usuario_j2, :co_dificuldade,
               :nu_placar_j1, :nu_placar_j2, :ic_pontua, :co_status,
               :co_lote_migracao, :dh_inicio, :dh_fim,
               :nu_offset_minuto_j1, :nu_offset_minuto_j2,
               :qt_usos_poder, :co_resultado)
            ON CONFLICT (co_evento) DO UPDATE
               SET co_status     = EXCLUDED.co_status,
                   dh_fim        = EXCLUDED.dh_fim,
                   nu_placar_j1  = EXCLUDED.nu_placar_j1,
                   nu_placar_j2  = EXCLUDED.nu_placar_j2,
                   qt_usos_poder = EXCLUDED.qt_usos_poder,
                   co_resultado  = EXCLUDED.co_resultado
             WHERE partida.tb001_partida.co_status = 'em_andamento'
            RETURNING id_partida, (xmax = 0) AS ic_inserida
            """
        )
        resultado = await self.sessao.execute(
            sql_partida,
            {
                "id_partida": partida.get("id_partida"),
                "co_evento": co_evento,
                "co_jogo": partida.get("co_jogo"),
                "co_variante": partida.get("co_variante"),
                "co_modo": partida.get("co_modo"),
                "id_usuario": id_usuario,
                "id_usuario_j2": partida.get("id_usuario_j2"),
                "co_dificuldade": partida.get("co_dificuldade"),
                "nu_placar_j1": partida.get("nu_placar_j1", 0),
                "nu_placar_j2": partida.get("nu_placar_j2", 0),
                "ic_pontua": partida.get("ic_pontua", False),
                "co_status": partida.get("co_status", "concluida"),
                "co_lote_migracao": partida.get("co_lote_migracao"),
                # asyncpg exige datetime (não string ISO) para timestamptz.
                "dh_inicio": _dt(partida.get("dh_inicio")),
                "dh_fim": _dt(partida.get("dh_fim")),
                # Fuso do jogador no momento da partida (offset UTC em MINUTOS).
                # OPCIONAIS: o app só passa a enviá-los na próxima versão, e as
                # versões já publicadas continuam funcionando (viram NULL).
                # Necessários porque `timestamptz` guarda o INSTANTE, não o fuso
                # de origem — sem eles não dá para saber que a partida foi jogada
                # "às 21h da noite do jogador".
                "nu_offset_minuto_j1": _offset(partida.get("nu_offset_minuto_j1")),
                "nu_offset_minuto_j2": _offset(partida.get("nu_offset_minuto_j2")),
                # Quantos USOS de poder houve nesta partida (T204).
                #
                # ⚠️ **`0` no default, e nao `None`.** A coluna e `NOT NULL
                # DEFAULT 0`, e a ausencia da chave significa exatamente zero: o
                # app que nao a envia e o app que nao tem o recurso. E `0` e o
                # que faz `qt_usos_poder = 0` ser um filtro utilizavel para a
                # reputacao do Magno (T208) sem `COALESCE` em toda consulta.
                #
                # ⚠️ **Conta USOS, e nao jogadas canceladas** — um uso de
                # "voltar jogada" desfaz duas jogadas, e um poder futuro pode nao
                # desfazer nenhuma.
                "qt_usos_poder": _inteiro_nao_negativo(partida.get("qt_usos_poder")),
                # Resultado informado pelo app (T168): 'venceu_j1' | 'venceu_j2' |
                # 'empate', ou None quando o app não informou (1.3.1 ou partida
                # ainda aberta).
                "co_resultado": co_resultado,
            },
        )
        linha = resultado.first()
        if linha is None:
            # O `WHERE` do `DO UPDATE` barrou: a partida já existe **e já está
            # fechada**. É o retry no-op de sempre — e agora ele significa
            # exatamente isso, em vez de esconder um envio que completava.
            return False

        # `ic_inserida` diz qual dos dois caminhos este envio é.
        ic_inserida = bool(linha[1])
        id_partida = partida.get("id_partida")

        if not ic_inserida:
            # ── A COMPLETAÇÃO (RF-DES-213) ───────────────────────────────────
            #
            # A partida acabou de sair de `em_andamento`. O que falta gravar são
            # os lances que vieram depois do objetivo — e **só eles**.
            #
            # ⚠️ As jogadas entram com `ON CONFLICT DO NOTHING` na chave natural
            # `(id_partida, nu_ordem)`: o app reenvia a fita inteira, e as que já
            # estavam ficam como estão. É append-only de verdade.
            #
            # ⛔ **O XP e a progressão NÃO se regravam por padrão.** Duas
            # gravações dobrariam o XP da partida, e `tb003_xp_partida` não tem
            # chave natural que impeça isso. A sentinela é a própria ausência:
            # se ainda não há parcela nenhuma, este é o envio que as traz.
            for jogada in payload.get("jogadas", []):
                await self._gravar_jogada(id_partida, jogada)

            if not await self._ja_tem_xp(id_partida):
                for parcela in payload.get("xp", []):
                    await self._gravar_xp(id_partida, id_usuario, parcela)
                await self._incrementar_progressao(
                    id_usuario, partida, payload.get("xp", [])
                )
            return True

        # 1b) Extensão de PARTIDA, quando o jogo tiver uma.
        #
        # ⚠️ **As damas são o PRIMEIRO caso do app.** Até 20/08/2026 nenhum jogo
        # tinha extensão de partida — Pontinhos e velha só estendem a *jogada* —,
        # e é por isso que este bloco não existia. Ele vem **depois** do INSERT
        # da partida genérica porque a FK aponta para ela, e **antes** das
        # jogadas porque as recusas (que viajam dentro dele) referenciam a
        # partida, não a jogada.
        damas_da_partida = partida.get("damas")
        if damas_da_partida:
            await self._gravar_partida_damas(id_partida, damas_da_partida)

        # O Quatro em Linha (spec 010) é o segundo jogo com extensão de partida.
        quatro_da_partida = partida.get("quatro")
        if quatro_da_partida:
            await self._gravar_partida_quatro(id_partida, quatro_da_partida)

        # O Xadrez (spec 012) e o terceiro, e o segundo com recusas (que viajam
        # dentro do objeto, como nas damas).
        xadrez_da_partida = partida.get("xadrez")
        if xadrez_da_partida:
            await self._gravar_partida_xadrez(id_partida, xadrez_da_partida)

        # O Gamão (spec 014) e o quarto, e o terceiro com recusas.
        gamao_da_partida = partida.get("gamao")
        if gamao_da_partida:
            await self._gravar_partida_gamao(id_partida, gamao_da_partida)

        # Uma extensão de partida que não é nenhuma das conhecidas: registra e
        # segue. Mesma regra da jogada (V-5) — ignorar perde o detalhe, rejeitar
        # perderia a partida.
        _avisar_extensao_de_partida_desconhecida(partida)

        # 2) Jogadas (genéricas) + extensão do Pontinhos, na ordem recebida.
        for jogada in payload.get("jogadas", []):
            await self._gravar_jogada(id_partida, jogada)

        # 3) Parcelas de XP da partida.
        for parcela in payload.get("xp", []):
            await self._gravar_xp(id_partida, id_usuario, parcela)

        # 4) Incrementa a progressão (só se a partida pontua).
        await self._incrementar_progressao(id_usuario, partida, payload.get("xp", []))
        return True

    async def _ja_tem_xp(self, id_partida: str) -> bool:
        """A partida já tem parcelas de XP gravadas?

        ⚠️ É a sentinela da completação (T045): `tb003_xp_partida` não tem chave
        natural, então nada no banco impede gravar as mesmas parcelas duas vezes
        — e o efeito seria **XP dobrado**, sem erro nenhum.

        ⚠️ `LIMIT 1`, e não `COUNT(*)`: a pergunta é "existe alguma?", e contar
        todas para responder isso varre o índice à toa.
        """
        resultado = await self.sessao.execute(
            text(
                """
                SELECT 1
                  FROM partida.tb003_xp_partida
                 WHERE id_partida = :id_partida
                 LIMIT 1
                """
            ),
            {"id_partida": id_partida},
        )
        return resultado.first() is not None

    async def _gravar_jogada(self, id_partida: str, jogada: dict[str, Any]) -> None:
        # O app envia a STRING (`'cpu'`); a coluna guarda o NÚMERO. A dimensão faz
        # a tradução. Código que não existe vira 9999 (em vez de estourar a FK com
        # 500 e travar a fila de sincronização do aparelho para sempre).
        nu_origem, _ = await dimensoes.resolver(
            self.sessao,
            "origem_decisao",
            jogada.get("co_origem_decisao", "humano"),
        )
        resultado_jogada = await self.sessao.execute(
            text(
                """
                INSERT INTO partida.tb002_jogada
                  (id_jogada, id_partida, nu_ordem, nu_jogador, dh_jogada,
                   nu_timer_ms, nu_tempo_decisao_ms, nu_origem_decisao,
                   nu_lance, ic_cancelada, co_poder, dh_cancelamento)
                VALUES
                  (:id_jogada, :id_partida, :nu_ordem, :nu_jogador, :dh_jogada,
                   :nu_timer_ms, :nu_tempo_decisao_ms, :nu_origem_decisao,
                   :nu_lance, :ic_cancelada, :co_poder, :dh_cancelamento)
                ON CONFLICT DO NOTHING
                RETURNING id_jogada
                """
            ),
            {
                "id_jogada": jogada.get("id_jogada"),
                "id_partida": id_partida,
                "nu_ordem": jogada.get("nu_ordem"),
                "nu_jogador": jogada.get("nu_jogador"),
                "dh_jogada": _dt(jogada.get("dh_jogada")),
                "nu_timer_ms": jogada.get("nu_timer_ms"),
                "nu_tempo_decisao_ms": jogada.get("nu_tempo_decisao_ms", 0),
                "nu_origem_decisao": nu_origem,
                # ── O poder "voltar jogada" (T203) ─────────────────────────
                #
                # ⚠️ **`nu_lance` NAO e `nu_ordem`, e a coluna fica NULA quando o
                # app nao a manda.** `nu_ordem` e sequencia continua de EVENTOS
                # (nunca recua, nunca repete — a tabela tem `UNIQUE (id_partida,
                # nu_ordem)`); `nu_lance` e o numero do lance no TABULEIRO, que
                # recua junto com o desfazer. Nos jogos sem poder os dois sao
                # iguais, e a view entrega `COALESCE(nu_lance, nu_ordem)` pronto
                # em `nu_lance_efetivo`.
                #
                # Preencher aqui com `nu_ordem` seria tentador e errado: passaria
                # a afirmar que o app **disse** qual era o lance, quando ele nao
                # disse — e no dia em que um jogo enviasse os dois diferentes
                # ninguem saberia distinguir o valor real do inventado.
                "nu_lance": jogada.get("nu_lance"),
                # As tres do cancelamento chegam JUNTAS ou nenhuma — o app tem o
                # mesmo `assert`, e a tabela tem o CHECK
                # `ck_jogada_cancelamento_completo`. Aqui o default e o caso
                # comum: a jogada nao foi desfeita.
                "ic_cancelada": bool(jogada.get("ic_cancelada", False)),
                "co_poder": jogada.get("co_poder"),
                "dh_cancelamento": _dt(jogada.get("dh_cancelamento")),
            },
        )
        if resultado_jogada.first() is None:
            # ⚠️ **A jogada já estava gravada** — é o reenvio da fita inteira na
            # completação de uma partida de desafio (T045). Gravar a extensão
            # agora estouraria a PK dela (`id_jogada` é a chave da 1:1), e o
            # evento inteiro seria rejeitado por um detalhe que **já está lá**.
            #
            # ⛔ `ON CONFLICT DO NOTHING` sem nomear a constraint, e não
            # `(id_partida, nu_ordem)`: o app reenvia com o MESMO `id_jogada`, e
            # esse conflito é na **chave primária** — nomear só a outra deixaria
            # o erro passar.
            return

        # Extensão específica do JOGO (1:1), quando presente no payload.
        #
        # ⚠️ **Chave desconhecida é IGNORADA, nunca rejeitada** (decisão V-5 de
        # `specs/007-jogo-da-velha/data-model.md`, e diretriz do dono em
        # 2026-08-06: nada do jogo novo pode quebrar quem está com o app antigo).
        #
        # O motivo é assimétrico e é o que decide: rejeitar faz o app
        # **descartar o evento inteiro** — contrato escrito no próprio
        # `validacao.py` — jogando fora a **partida completa** do usuário para
        # não perder um detalhe que este backend não saberia guardar de todo
        # modo. Ignorar perde o detalhe; rejeitar perde a partida.
        pontinhos = jogada.get("pontinhos")
        if pontinhos:
            await self._gravar_jogada_pontinhos(jogada.get("id_jogada"), pontinhos)

        velha = jogada.get("velha")
        if velha:
            await self._gravar_jogada_velha(jogada.get("id_jogada"), velha)

        damas = jogada.get("damas")
        if damas:
            await self._gravar_jogada_damas(jogada.get("id_jogada"), damas)

        quatro = jogada.get("quatro")
        if quatro:
            await self._gravar_jogada_quatro(jogada.get("id_jogada"), quatro)

        xadrez = jogada.get("xadrez")
        if xadrez:
            await self._gravar_jogada_xadrez(jogada.get("id_jogada"), xadrez)

        gamao = jogada.get("gamao")
        if gamao:
            await self._gravar_jogada_gamao(jogada.get("id_jogada"), gamao)

        # Uma extensão que não é nenhuma das conhecidas: registra e segue.
        _avisar_extensao_desconhecida(jogada)

    async def _gravar_jogada_pontinhos(
        self, id_jogada: Any, pontinhos: dict[str, Any]
    ) -> None:
        """Telemetria do Pontinhos (1:1 com a jogada genérica).

        ⚠️ O app **ainda envia** `ar_tabuleiro_antes`/`ar_tabuleiro_apos`, mas essas
        colunas **não existem mais** (migração 0006). Nós as **ignoramos em
        silêncio**: o tabuleiro é RECONSTRUÍDO da sequência de arestas
        (`reconstrutor_partida_pontinhos.py`), e guardá-lo era pagar disco por algo
        derivável (~316 B por lance — o maior corte de espaço do redesenho).
        Ignorar em vez de rejeitar é o que permite este backend subir ANTES do app.
        """
        nu_acao, acao_desconhecida = await dimensoes.resolver(
            self.sessao, "acao", pontinhos.get("co_acao")
        )
        nu_situacao, situacao_desconhecida = await dimensoes.resolver(
            self.sessao, "situacao", pontinhos.get("co_situacao")
        )

        # Se o código não existe na dimensão, a coluna guarda 9999 — mas a string
        # CRUA não pode se perder: é a única pista do que precisa ser cadastrado.
        js_extra = pontinhos.get("js_extra")
        if acao_desconhecida or situacao_desconhecida:
            js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
            if acao_desconhecida:
                js_extra["co_acao_desconhecido"] = pontinhos.get("co_acao")
            if situacao_desconhecida:
                js_extra["co_situacao_desconhecido"] = pontinhos.get("co_situacao")

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_pontinhos.tb002_jogada
                  (id_jogada, co_jogador, co_aresta, nu_caixas_fechadas,
                   nu_acao, nu_situacao, ar_probabilidade_cnn, ar_score_busca,
                   nu_profundidade, js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :co_aresta, :nu_caixas,
                   :nu_acao, :nu_situacao, :ar_prob, :ar_score,
                   :nu_prof, :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # ±1: valores CONTRATUAIS (aparecem na matriz da CNN). Não mexer.
                "co_jogador": pontinhos.get("co_jogador"),
                # Sem as matrizes, ESTA é a coluna mais crítica da tabela: é dela
                # que o tabuleiro inteiro é reconstruído.
                "co_aresta": pontinhos.get("co_aresta"),
                "nu_caixas": pontinhos.get("nu_caixas_fechadas", 0),
                "nu_acao": nu_acao,
                "nu_situacao": nu_situacao,
                "ar_prob": pontinhos.get("ar_probabilidade_cnn"),
                "ar_score": pontinhos.get("ar_score_busca"),
                "nu_prof": pontinhos.get("nu_profundidade"),
                # ⚠️ asyncpg quer uma STRING JSON para JSONB (não um dict Python) —
                # passar o dict cru levanta DataError e vira 500.
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_jogada_velha(self, id_jogada: Any, velha: dict) -> None:
        """Extensao do Jogo da Velha (1:1 com a jogada generica).

        Muito menor que a irma do Pontinhos, e de proposito: **nao ha treino**
        (RF-VLH-007). A velha e minimax exato no proprio aparelho, nao CNN, entao
        nao existe softmax, score de busca nem profundidade a guardar. O que
        sobra e o que permite AUDITAR:

        - **`ic_otimo`** — dele depende o XP (RF-VLH-045/046). Um numero que
          decide recompensa e nao e verificavel no servidor e a palavra do
          aparelho.
        - **`co_celula` + `nu_ordem`** — com os dois, a partida inteira se
          remonta para o suporte.

        ⚠️ `ic_otimo` chega `None` para lances da CPU, e a coluna e anulavel de
        proposito (V-4): `False` significaria "a CPU jogou mal" e falsearia
        qualquer analise de qualidade feita sobre esta tabela.
        """
        # ⚠️ A dimensao e a **da velha**, nao a generica `"acao"`. Usar a antiga
        # faria toda acao deste jogo ser procurada na tabela do Pontinhos, cair
        # no sentinela 9999, e a telemetria do jogo novo nascer cega.
        nu_acao, acao_desconhecida = await dimensoes.resolver(
            self.sessao, "acao_velha", velha.get("co_acao")
        )

        # Codigo fora da dimensao: a coluna guarda 9999, mas a string CRUA nao
        # pode se perder — e a unica pista do que precisa ser cadastrado.
        js_extra = velha.get("js_extra")
        if acao_desconhecida:
            js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
            js_extra["co_acao_desconhecido"] = velha.get("co_acao")

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_velha.tb002_jogada
                  (id_jogada, co_jogador, co_celula, ic_otimo, nu_acao, js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :co_celula, :ic_otimo, :nu_acao,
                   :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # +1 / -1: o SINAL, como no Pontinhos. O generico usa 1/2.
                "co_jogador": velha.get("co_jogador"),
                "co_celula": velha.get("co_celula"),
                "ic_otimo": velha.get("ic_otimo"),
                "nu_acao": nu_acao,
                # asyncpg quer uma STRING JSON para JSONB (nao um dict Python) —
                # passar o dict cru levanta DataError e vira 500.
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_partida_damas(self, id_partida: Any, damas: dict) -> None:
        """Extensao de PARTIDA das damas — a primeira do app (RF-DAM-115g).

        **Por que uma partida precisa de extensao, se as outras nao precisaram.**
        Porque o replay das damas depende de saber COM QUAL MOTOR ela foi jogada.
        Uma regra corrigida muda a lista de lances legais; um replay rodado com
        motor diferente reconstroi uma partida que **nunca aconteceu**, e nada no
        dado denuncia. `co_versao_motor` e `co_versao_contrato` sao o carimbo que
        impede isso.

        **As recusas viajam DENTRO deste objeto** (decisao D-23), e nao como
        chave de raiz do payload: a raiz nao e do jogo. Se fosse, ou o nucleo
        aprenderia o que e uma recusa — que nem todo jogo tem —, ou uma extensao
        poderia sobrescrever `partida`, `jogadas` ou `xp` sem que nada acusasse.
        """
        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_damas.tb001_partida
                  (id_partida, co_versao_motor, co_versao_contrato,
                   co_fen_inicial, co_cor_j1, nu_semente_partida, js_extra)
                VALUES
                  (:id_partida, :co_versao_motor, :co_versao_contrato,
                   :co_fen_inicial, :co_cor_j1, :nu_semente_partida, :js_extra)
                """
            ),
            {
                "id_partida": id_partida,
                "co_versao_motor": _versoes_do_motor(damas.get("co_versao_motor")),
                "co_versao_contrato": damas.get("co_versao_contrato"),
                "co_fen_inicial": damas.get("co_fen_inicial"),
                # ⚠️ O banco fala 'branca'/'preta', nunca 'azul'/'vermelho'. A
                # cor do tema muda; a cor das damas nao muda ha duzentos anos.
                "co_cor_j1": damas.get("co_cor_j1"),
                "nu_semente_partida": damas.get("nu_semente_partida"),
                # asyncpg quer uma STRING JSON para JSONB (nao um dict Python) —
                # passar o dict cru levanta DataError e vira 500.
                "js_extra": (
                    json.dumps(damas["js_extra"])
                    if damas.get("js_extra") is not None
                    else None
                ),
            },
        )

        await self._gravar_recusas_damas(id_partida, damas.get("recusas") or [])

    async def _gravar_recusas_damas(self, id_partida: Any, recusas: list) -> None:
        """As tentativas que a REGRA barrou (RF-DAM-115j/115k/115l).

        **Por que uma tabela propria.** Uma recusa nao tem ordem propria — varias
        acontecem antes de um unico lance efetivado — e `partida.tb002_jogada`
        tem `UNIQUE (id_partida, nu_ordem)`. Enfia-las ali quebraria a chave.

        ⚠️ **A recusa pode ser ORFA, por construcao.** O `nu_ordem` dela aponta
        para um lance que ainda nao existe quando ela e gravada, e que pode nunca
        existir — se a pessoa abandonar a partida logo depois. Por isso a FK e
        para a PARTIDA, e por isso um `JOIN` com as jogadas precisa ser `LEFT`.
        E sao exatamente essas recusas orfas as mais interessantes: recusa
        seguida de abandono e o sintoma mais forte de recusa **indevida**.
        """
        if len(recusas) > _TETO_DE_RECUSAS_POR_PARTIDA:
            logger.warning(
                "Partida %s enviou %d recusas; o teto e %d. As excedentes foram "
                "DESCARTADAS (o evento segue aceito). O app ja conta o proprio "
                "teto: receber mais que isso sugere defeito em laco na tela.",
                id_partida,
                len(recusas),
                _TETO_DE_RECUSAS_POR_PARTIDA,
            )
            recusas = recusas[:_TETO_DE_RECUSAS_POR_PARTIDA]

        for recusa in recusas:
            # O app manda a STRING (`'captura_obrigatoria'`); a coluna guarda o
            # NUMERO. Codigo que este backend nao conhece vira 9999 em vez de
            # estourar a FK com 500 e travar a fila do aparelho para sempre.
            nu_regra, _ = await dimensoes.resolver(
                self.sessao, "regra_recusa_damas", recusa.get("co_regra")
            )
            await self.sessao.execute(
                text(
                    """
                    INSERT INTO jogo_damas.tb003_recusa
                      (id_recusa, id_partida, nu_ordem, nu_sequencia,
                       nu_casa_origem, nu_casa_destino, nu_regra, dh_recusa)
                    VALUES
                      (:id_recusa, :id_partida, :nu_ordem, :nu_sequencia,
                       :nu_casa_origem, :nu_casa_destino, :nu_regra, :dh_recusa)
                    ON CONFLICT (id_partida, nu_ordem, nu_sequencia) DO NOTHING
                    """
                ),
                {
                    # ⚠️ O `id_recusa` e gerado AQUI: o payload nao o traz, porque
                    # a recusa nao precisa de identidade no aparelho — ela nunca
                    # e referenciada por nada. Gerar em Python (e nao com
                    # `gen_random_uuid()`) evita depender de extensao do Postgres.
                    "id_recusa": str(uuid.uuid4()),
                    "id_partida": id_partida,
                    "nu_ordem": recusa.get("nu_ordem"),
                    "nu_sequencia": recusa.get("nu_sequencia"),
                    "nu_casa_origem": recusa.get("nu_casa_origem"),
                    "nu_casa_destino": recusa.get("nu_casa_destino"),
                    "nu_regra": nu_regra or dimensoes.NU_DESCONHECIDO,
                    "dh_recusa": _dt(recusa.get("dh_recusa")),
                },
            )

    async def _gravar_jogada_damas(self, id_jogada: Any, damas: dict) -> None:
        """Extensao de JOGADA das damas — uma linha por LANCE (RF-DAM-114/115e).

        ⚠️ **Por LANCE, nao por salto.** Uma captura tripla e UM lance, e o
        caminho inteiro cabe em `co_lance` (`18x9x2`). Quem come tres pecas pousa
        em tres casas — o `x` separa as CASAS por onde a peca passou, nao as
        pecas capturadas.

        ⚠️ **A telemetria chega `None` no lance HUMANO**, e as colunas sao
        anulaveis de proposito. Nao ha busca a medir, e um zero gravado falsearia
        qualquer media feita sobre esta tabela. `NULL` significa "nao se aplica",
        que e a verdade — mesma logica do `ic_otimo` da velha.
        """
        # A dimensao e a **das damas**. Usar a de outro jogo faria todo motivo de
        # parada ser procurado na tabela errada e cair no sentinela — a
        # telemetria nasceria cega, sem erro e sem log de falha.
        nu_motivo, motivo_desconhecido = await dimensoes.resolver(
            self.sessao, "motivo_parada_damas", damas.get("co_motivo_parada_busca")
        )

        # Codigo fora da dimensao: a coluna guarda 9999, mas a string CRUA nao
        # pode se perder — e a unica pista do que precisa ser cadastrado.
        js_extra = damas.get("js_extra")
        if motivo_desconhecido:
            js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
            js_extra["co_motivo_parada_busca_desconhecido"] = damas.get(
                "co_motivo_parada_busca"
            )

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_damas.tb002_jogada
                  (id_jogada, co_jogador, co_lance, co_fen_antes,
                   qt_captura_pedra, qt_captura_dama, ic_promoveu,
                   co_tipo_peca_inicio, qt_nos_visitados,
                   nu_profundidade_atingida, nu_motivo_parada_busca,
                   nu_tempo_busca_ms, nu_avaliacao_brancas, nu_semente,
                   co_motor_busca, qt_consultas_base, qt_acertos_base,
                   js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :co_lance, :co_fen_antes,
                   :qt_captura_pedra, :qt_captura_dama, :ic_promoveu,
                   :co_tipo_peca_inicio, :qt_nos_visitados,
                   :nu_profundidade_atingida, :nu_motivo_parada_busca,
                   :nu_tempo_busca_ms, :nu_avaliacao_brancas, :nu_semente,
                   :co_motor_busca, :qt_consultas_base, :qt_acertos_base,
                   :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # +1 / -1: o SINAL, como no Pontinhos e na velha. O generico
                # usa 1/2. Sao convencoes diferentes de proposito.
                "co_jogador": damas.get("co_jogador"),
                "co_lance": damas.get("co_lance"),
                # Qual motor escolheu o lance: 'dart' ou 'rust'.
                #
                # ⚠️ Nao ha `.get(..., "dart")` aqui, e e de proposito: um padrao
                # faria toda jogada de um app antigo — que nao manda o campo —
                # ser gravada como Dart, o que por acaso ate seria verdade hoje.
                # No dia em que deixasse de ser, a gestao de defeitos estaria
                # olhando um dado inventado sem nada denunciar. `None` significa
                # "este app nao disse", que e a verdade.
                "co_motor_busca": damas.get("co_motor_busca"),
                "co_fen_antes": damas.get("co_fen_antes"),
                # ⚠️ Decompostas (V-8), e nunca um total com um subconjunto:
                # somar duas colunas e trivial, separar depois e impossivel.
                "qt_captura_pedra": damas.get("qt_captura_pedra", 0),
                "qt_captura_dama": damas.get("qt_captura_dama", 0),
                "ic_promoveu": damas.get("ic_promoveu", False),
                # O que a peca ERA ao COMECAR o lance. Uma pedra que come tres e
                # coroa no ultimo salto grava 'pedra' + ic_promoveu=true.
                "co_tipo_peca_inicio": damas.get("co_tipo_peca_inicio"),
                "qt_nos_visitados": damas.get("qt_nos_visitados"),
                "nu_profundidade_atingida": damas.get("nu_profundidade_atingida"),
                "nu_motivo_parada_busca": nu_motivo,
                "nu_tempo_busca_ms": damas.get("nu_tempo_busca_ms"),
                # ⚠️ Centesimos de pedra, no referencial das BRANCAS sempre —
                # quando quem move e preto, o app ja manda o valor invertido
                # (invariante I-12). E e a nota da BUSCA, nao a avaliacao
                # estatica da posicao de `co_fen_antes` (V-11).
                "nu_avaliacao_brancas": damas.get("nu_avaliacao_brancas"),
                # Sem ela o replay nao reproduz — e e justamente nos niveis que
                # ERRAM DE PROPOSITO que a semente decide o resultado.
                "nu_semente": damas.get("nu_semente"),
                # O *probing* da base de finais: quantas vezes a busca perguntou
                # a base neste lance, e quantas dessas perguntas tiveram
                # resposta. E a RAZAO entre os dois que diz se consultar durante
                # a busca se paga.
                #
                # ⚠️ **Sem default, e `None` nao e `0`.** `None` = "nao houve
                # busca" (lance do humano, lance unico, lance vindo pronto da
                # base); `0` = "houve busca e ela nao consultou uma vez sequer",
                # que e o estado normal com o probing desligado. Um `.get(..., 0)`
                # aqui apagaria a distincao e faria toda media incluir lances em
                # que busca nenhuma aconteceu.
                "qt_consultas_base": damas.get("qt_consultas_base"),
                "qt_acertos_base": damas.get("qt_acertos_base"),
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_partida_quatro(self, id_partida: Any, quatro: dict) -> None:
        """Extensao de PARTIDA do Quatro em Linha (spec 010, RF-QTR-181).

        Pelo mesmo motivo das damas: o replay precisa saber COM QUAL motor e
        contrato a partida foi jogada, e DE ONDE ela partiu. A posicao inicial
        vem como SEQUENCIA de lances (`co_lances_iniciais`, vazia numa partida
        comum e a posicao publicada num desafio), e nao como desenho do
        tabuleiro: ela diz tambem a ordem, e serve ao Pop Out sem mudar.

        ⚠️ **Sem recusas** (as damas tem): a coluna cheia e recusa de interface,
        e nao ha o que diagnosticar.
        """
        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_quatro.tb001_partida
                  (id_partida, co_versao_motor, co_versao_contrato,
                   co_lances_iniciais, nu_jogador_abertura,
                   co_preferencia_abertura, nu_semente_partida, js_extra)
                VALUES
                  (:id_partida, :co_versao_motor, :co_versao_contrato,
                   :co_lances_iniciais, :nu_jogador_abertura,
                   :co_preferencia_abertura, :nu_semente_partida, :js_extra)
                """
            ),
            {
                "id_partida": id_partida,
                # A mesma forma composta das damas (`dart_X[|rust_Y]`): o app ja
                # manda com o prefixo, e a normalizacao so garante a regra.
                "co_versao_motor": _versoes_do_motor(quatro.get("co_versao_motor")),
                "co_versao_contrato": quatro.get("co_versao_contrato"),
                # ⚠️ `or ""`: a coluna e `NOT NULL DEFAULT ''`, e um `None`
                # explicito no payload passaria por cima do DEFAULT e estouraria
                # o NOT NULL. Vazio e o que "partida comum" significa.
                "co_lances_iniciais": quatro.get("co_lances_iniciais") or "",
                # +1 / -1: quem fez o 1o lance. Num jogo resolvido, quem abre
                # decide a partida - e o recorte de toda analise do Magno.
                "nu_jogador_abertura": quatro.get("nu_jogador_abertura"),
                # 'j1' | 'j2' | 'alternado': o que a pessoa escolheu no seletor.
                "co_preferencia_abertura": quatro.get("co_preferencia_abertura"),
                "nu_semente_partida": quatro.get("nu_semente_partida"),
                # asyncpg quer uma STRING JSON para JSONB, e nao um dict.
                "js_extra": (
                    json.dumps(quatro["js_extra"])
                    if quatro.get("js_extra") is not None
                    else None
                ),
            },
        )

    async def _gravar_jogada_quatro(self, id_jogada: Any, quatro: dict) -> None:
        """Extensao de JOGADA do Quatro em Linha: uma linha por lance (RF-QTR-181).

        O lance e `{tipo, coluna}`: o tipo pela dimensao (hoje so `soltar`), a
        coluna 1-based, como a pessoa le o tabuleiro.

        ⚠️ **A telemetria chega `None` no lance do HUMANO e na jogada automatica
        do relogio** (invariantes I-4 e I-6 do contrato do log), e as colunas sao
        anulaveis de proposito: um zero gravado falsearia qualquer media.
        """
        # As TRES dimensoes sao do Quatro. Usar a de outro jogo faria todo
        # codigo cair no sentinela, e a telemetria nasceria cega.
        nu_tipo, tipo_desconhecido = await dimensoes.resolver(
            self.sessao, "tipo_lance_quatro", quatro.get("co_tipo_lance")
        )
        nu_acao, acao_desconhecida = await dimensoes.resolver(
            self.sessao, "acao_quatro", quatro.get("co_acao")
        )
        nu_motivo, motivo_desconhecido = await dimensoes.resolver(
            self.sessao, "motivo_parada_quatro", quatro.get("co_motivo_parada_busca")
        )

        # Codigo fora da dimensao: a coluna guarda 9999, mas a string CRUA nao
        # pode se perder - e a unica pista do que precisa ser cadastrado.
        js_extra = quatro.get("js_extra")
        crus = {
            "co_tipo_lance_desconhecido": (tipo_desconhecido, "co_tipo_lance"),
            "co_acao_desconhecido": (acao_desconhecida, "co_acao"),
            "co_motivo_parada_busca_desconhecido": (
                motivo_desconhecido,
                "co_motivo_parada_busca",
            ),
        }
        for chave, (desconhecido, campo) in crus.items():
            if desconhecido:
                js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
                js_extra[chave] = quatro.get(campo)

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_quatro.tb002_jogada
                  (id_jogada, co_jogador, nu_tipo_lance, nu_coluna, nu_acao,
                   qt_nos_visitados, nu_profundidade_atingida,
                   nu_motivo_parada_busca, nu_tempo_busca_ms, nu_avaliacao_j1,
                   nu_semente, co_motor_busca, js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :nu_tipo_lance, :nu_coluna, :nu_acao,
                   :qt_nos_visitados, :nu_profundidade_atingida,
                   :nu_motivo_parada_busca, :nu_tempo_busca_ms, :nu_avaliacao_j1,
                   :nu_semente, :co_motor_busca, :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # +1 / -1: o SINAL, como nos outros jogos (o generico usa 1/2).
                "co_jogador": quatro.get("co_jogador"),
                # ⚠️ A coluna e NOT NULL. Um tipo AUSENTE (defeito do app) vira o
                # sentinela em vez de estourar o NOT NULL com 500 e travar a fila
                # do aparelho para sempre: a mesma assimetria da V-5.
                "nu_tipo_lance": nu_tipo or dimensoes.NU_DESCONHECIDO,
                "nu_coluna": quatro.get("nu_coluna"),
                "nu_acao": nu_acao,
                "qt_nos_visitados": quatro.get("qt_nos_visitados"),
                "nu_profundidade_atingida": quatro.get("nu_profundidade_atingida"),
                "nu_motivo_parada_busca": nu_motivo,
                "nu_tempo_busca_ms": quatro.get("nu_tempo_busca_ms"),
                # A nota da BUSCA, sempre no referencial do J1 (o app ja inverte
                # quando quem busca e o J2).
                "nu_avaliacao_j1": quatro.get("nu_avaliacao_j1"),
                # Sem ela o replay do lance da CPU nao reproduz (o CHECK
                # `ck_quatro_semente_da_cpu` cobra no banco).
                "nu_semente": quatro.get("nu_semente"),
                # Sem padrao, como nas damas: `None` e "este app nao disse".
                "co_motor_busca": quatro.get("co_motor_busca"),
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_partida_xadrez(self, id_partida: Any, xadrez: dict) -> None:
        """Extensao de PARTIDA do Xadrez (spec 012, RF-XDR-231, migracao 0039).

        Pelo mesmo motivo das damas e do Quatro: o replay precisa saber COM QUAL
        motor e contrato a partida foi jogada, e DE ONDE ela partiu. Aqui a
        origem e o FEN inicial (`co_fen_inicial`) mais o INICIO (`tradicional`,
        `adiantado` ou `desafio`), e a cor do J1 varia de verdade (o J1 joga de
        pretas quando o adversario abre).

        ⚠️ **`co_versao_motor` vai como veio** (`rust_0.10.0`), e NAO passa por
        `_versoes_do_motor`: aquela normalizacao prefixa `dart_` no que nao tem
        prefixo, porque nas damas o motor sem nome era o Dart. O xadrez nunca
        teve motor Dart, e nenhum app sem o prefixo manda o objeto `xadrez`.

        ⚠️ **Codigo fora da dimensao vai ao 9999 com o texto cru em
        `js_extra`** (I-1): o inicio e o motivo do fim. O inicio e NOT NULL, e
        um inicio AUSENTE (defeito do app) tambem vira 9999 em vez de estourar
        com 500 e travar a fila do aparelho para sempre.
        """
        nu_inicio, inicio_desconhecido = await dimensoes.resolver(
            self.sessao, "inicio_xadrez", xadrez.get("co_inicio")
        )
        nu_fim, fim_desconhecido = await dimensoes.resolver(
            self.sessao, "motivo_fim_xadrez", xadrez.get("co_motivo_fim")
        )

        js_extra = xadrez.get("js_extra")
        crus = {
            "co_inicio_desconhecido": (inicio_desconhecido, "co_inicio"),
            "co_motivo_fim_desconhecido": (fim_desconhecido, "co_motivo_fim"),
        }
        for chave, (desconhecido, campo) in crus.items():
            if desconhecido:
                js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
                js_extra[chave] = xadrez.get(campo)

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_xadrez.tb001_partida
                  (id_partida, co_versao_motor, co_versao_contrato, nu_inicio,
                   co_fen_inicial, co_cor_j1, nu_motivo_fim,
                   nu_semente_partida, js_extra)
                VALUES
                  (:id_partida, :co_versao_motor, :co_versao_contrato,
                   :nu_inicio, :co_fen_inicial, :co_cor_j1, :nu_motivo_fim,
                   :nu_semente_partida, :js_extra)
                """
            ),
            {
                "id_partida": id_partida,
                "co_versao_motor": xadrez.get("co_versao_motor"),
                "co_versao_contrato": xadrez.get("co_versao_contrato"),
                "nu_inicio": nu_inicio or dimensoes.NU_DESCONHECIDO,
                "co_fen_inicial": xadrez.get("co_fen_inicial"),
                # ⚠️ 'branca'/'preta', nunca 'azul'/'vermelho' (o CHECK cobra).
                "co_cor_j1": xadrez.get("co_cor_j1"),
                # `None` quando a partida nao acabou no tabuleiro: a coluna e
                # anulavel, e "nao acabou" e a verdade.
                "nu_motivo_fim": nu_fim,
                "nu_semente_partida": xadrez.get("nu_semente_partida"),
                # asyncpg quer uma STRING JSON para JSONB, e nao um dict.
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

        await self._gravar_recusas_xadrez(id_partida, xadrez.get("recusas") or [])

    async def _gravar_recusas_xadrez(self, id_partida: Any, recusas: list) -> None:
        """As tentativas que a REGRA barrou no xadrez (RF-XDR-231).

        O molde e `_gravar_recusas_damas`, com tres diferencas:

        * as casas sao o NOME do xadrez (`e1`, `g1`), em texto, e nao um numero;
        * **o destino pode faltar** (decisao do dono, 19/11/2026, §8zzzz41 do
          app): o toque numa peca sem lance nenhum nao tem destino, e `None`
          vira `NULL` (a coluna e anulavel desde a 0039);
        * uma casa fora da forma (`^[a-h][1-8]$`) faria o CHECK estourar com 500
          e travar a fila do aparelho: a ORIGEM ruim descarta a recusa (com
          aviso), e o DESTINO ruim vira `NULL` (a recusa continua dizendo qual
          regra barrou qual peca).

        ⚠️ A recusa pode ser ORFA (a pessoa desiste depois dela): a FK aponta
        para a PARTIDA, e um `JOIN` com as jogadas precisa ser `LEFT`.
        """
        if len(recusas) > _TETO_DE_RECUSAS_POR_PARTIDA:
            logger.warning(
                "Partida %s enviou %d recusas de xadrez; o teto e %d. As "
                "excedentes foram DESCARTADAS (o evento segue aceito).",
                id_partida,
                len(recusas),
                _TETO_DE_RECUSAS_POR_PARTIDA,
            )
            recusas = recusas[:_TETO_DE_RECUSAS_POR_PARTIDA]

        for recusa in recusas:
            origem = recusa.get("co_casa_origem")
            if not isinstance(origem, str) or not _CASA_DO_XADREZ.match(origem):
                logger.warning(
                    "Partida %s: recusa de xadrez com a origem %r fora da forma "
                    "de uma casa; descartada (o evento segue aceito).",
                    id_partida,
                    origem,
                )
                continue
            destino = recusa.get("co_casa_destino")
            if destino is not None and (
                not isinstance(destino, str) or not _CASA_DO_XADREZ.match(destino)
            ):
                destino = None

            # O app manda a STRING (`'roque_atravessa_casa_atacada'`); a coluna
            # guarda o NUMERO. Codigo que este backend nao conhece vira 9999 (a
            # tabela de recusas nao tem `js_extra`: o texto cru fica no aviso
            # do log do servidor, como nas damas).
            nu_regra, _ = await dimensoes.resolver(
                self.sessao, "regra_recusa_xadrez", recusa.get("co_regra")
            )
            await self.sessao.execute(
                text(
                    """
                    INSERT INTO jogo_xadrez.tb003_recusa
                      (id_recusa, id_partida, nu_ordem, nu_sequencia,
                       co_casa_origem, co_casa_destino, nu_regra, dh_recusa)
                    VALUES
                      (:id_recusa, :id_partida, :nu_ordem, :nu_sequencia,
                       :co_casa_origem, :co_casa_destino, :nu_regra, :dh_recusa)
                    ON CONFLICT (id_partida, nu_ordem, nu_sequencia) DO NOTHING
                    """
                ),
                {
                    # Gerado aqui: a recusa nao tem identidade no aparelho.
                    "id_recusa": str(uuid.uuid4()),
                    "id_partida": id_partida,
                    "nu_ordem": recusa.get("nu_ordem"),
                    "nu_sequencia": recusa.get("nu_sequencia"),
                    "co_casa_origem": origem,
                    "co_casa_destino": destino,
                    "nu_regra": nu_regra or dimensoes.NU_DESCONHECIDO,
                    "dh_recusa": _dt(recusa.get("dh_recusa")),
                },
            )

    async def _gravar_jogada_xadrez(self, id_jogada: Any, xadrez: dict) -> None:
        """Extensao de JOGADA do Xadrez: uma linha por lance (RF-XDR-231).

        O lance na notacao do motor (`e7e8q`), o FEN de ANTES (nao ha arbitro de
        xadrez em Python: sem ele nenhuma consulta saberia a posicao) e os fatos
        do lance como o motor os deu: a peca que andou, a comida, a promocao, o
        roque ou o en passant e o xeque.

        ⚠️ **A telemetria chega `None` no lance do HUMANO e no do relogio**
        (I-2), e as colunas sao anulaveis de proposito: um zero gravado
        falsearia qualquer media. A nota vem no referencial das BRANCAS (I-8),
        como o motor a devolve: aqui ela passa sem conta.
        """
        # As duas dimensoes sao DO XADREZ: usar a de outro jogo mandaria tudo
        # ao sentinela, e a telemetria nasceria cega.
        nu_acao, acao_desconhecida = await dimensoes.resolver(
            self.sessao, "acao_xadrez", xadrez.get("co_acao")
        )
        nu_motivo, motivo_desconhecido = await dimensoes.resolver(
            self.sessao, "motivo_parada_xadrez", xadrez.get("co_motivo_parada_busca")
        )

        # Codigo fora da dimensao: a coluna guarda 9999, mas a string CRUA nao
        # pode se perder - e a unica pista do que precisa ser cadastrado.
        js_extra = xadrez.get("js_extra")
        crus = {
            "co_acao_desconhecido": (acao_desconhecida, "co_acao"),
            "co_motivo_parada_busca_desconhecido": (
                motivo_desconhecido,
                "co_motivo_parada_busca",
            ),
        }
        for chave, (desconhecido, campo) in crus.items():
            if desconhecido:
                js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
                js_extra[chave] = xadrez.get(campo)

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_xadrez.tb002_jogada
                  (id_jogada, co_jogador, co_lance, co_fen_antes,
                   co_peca_movida, co_peca_comida, co_promocao,
                   co_lance_especial, ic_xeque, nu_acao, qt_nos_visitados,
                   nu_profundidade_atingida, nu_motivo_parada_busca,
                   nu_tempo_busca_ms, nu_avaliacao_brancas, nu_semente,
                   co_motor_busca, js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :co_lance, :co_fen_antes,
                   :co_peca_movida, :co_peca_comida, :co_promocao,
                   :co_lance_especial, :ic_xeque, :nu_acao, :qt_nos_visitados,
                   :nu_profundidade_atingida, :nu_motivo_parada_busca,
                   :nu_tempo_busca_ms, :nu_avaliacao_brancas, :nu_semente,
                   :co_motor_busca, :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # +1 / -1: o SINAL do app (J1 = +1), como nos outros jogos.
                "co_jogador": xadrez.get("co_jogador"),
                "co_lance": xadrez.get("co_lance"),
                "co_fen_antes": xadrez.get("co_fen_antes"),
                # As pecas no vocabulario do motor ('peao', 'cavalo', ...). Os
                # CHECK da 0039 cobram o rei nunca comido (I-6), so o peao
                # promovendo (I-4) e o roque do rei / en passant de peao (I-5).
                "co_peca_movida": xadrez.get("co_peca_movida"),
                "co_peca_comida": xadrez.get("co_peca_comida"),
                "co_promocao": xadrez.get("co_promocao"),
                "co_lance_especial": xadrez.get("co_lance_especial"),
                # NOT NULL DEFAULT FALSE: um `None` explicito passaria por cima
                # do DEFAULT e estouraria o NOT NULL.
                "ic_xeque": bool(xadrez.get("ic_xeque") or False),
                "nu_acao": nu_acao,
                "qt_nos_visitados": xadrez.get("qt_nos_visitados"),
                "nu_profundidade_atingida": xadrez.get("nu_profundidade_atingida"),
                "nu_motivo_parada_busca": nu_motivo,
                "nu_tempo_busca_ms": xadrez.get("nu_tempo_busca_ms"),
                "nu_avaliacao_brancas": xadrez.get("nu_avaliacao_brancas"),
                # Sem ela o replay do lance da CPU nao reproduz (o CHECK
                # `ck_xadrez_semente_da_cpu` cobra, I-3).
                "nu_semente": xadrez.get("nu_semente"),
                # Sem padrao, como nas damas: `None` e "este app nao disse".
                "co_motor_busca": xadrez.get("co_motor_busca"),
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_partida_gamao(self, id_partida: Any, gamao: dict) -> None:
        """Extensao de PARTIDA do Gamao (spec 014, RF-GAM-261, migracao 0042).

        O molde e o do xadrez, com o que o gamao precisa para a partida se
        REPRODUZIR vez a vez (`data-model.md` §2.0): a posicao inicial no nosso
        texto e no GNU Backgammon ID, quem comecou e como (`co_quem_comeca`,
        `nu_roladas_abertura`, `co_dados_abertura`, `co_jogador_inicial`) e a
        semente dos dados, obrigatoria (sem ela nao ha dados, RF-GAM-041).

        ⚠️ **Codigo fora da dimensao vai ao 9999 com o texto cru em `js_extra`**
        (I-1): o inicio e o motivo do fim, como no xadrez.

        ⚠️ **Forma fora dos `CHECK` da 0042: o detalhe da partida nao e gravado**,
        com aviso, e o evento segue aceito. Gravar faria o CHECK estourar com 500
        e travar a fila do aparelho; o que se perde e esta linha (as recusas, que
        so precisam da partida generica, seguem gravadas).
        """
        problemas = _problemas_da_partida_gamao(gamao)
        if problemas:
            logger.warning(
                "Partida %s: a extensao de gamao nao cabe na 0042 (%s); o detalhe "
                "da partida NAO foi gravado (o evento segue aceito).",
                id_partida,
                "; ".join(problemas),
            )
        else:
            nu_inicio, inicio_desconhecido = await dimensoes.resolver(
                self.sessao, "inicio_gamao", gamao.get("co_inicio")
            )
            nu_fim, fim_desconhecido = await dimensoes.resolver(
                self.sessao, "motivo_fim_gamao", gamao.get("co_motivo_fim")
            )
            js_extra = gamao.get("js_extra")
            crus = {
                "co_inicio_desconhecido": (inicio_desconhecido, "co_inicio"),
                "co_motivo_fim_desconhecido": (fim_desconhecido, "co_motivo_fim"),
            }
            for chave, (desconhecido, campo) in crus.items():
                if desconhecido:
                    js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
                    js_extra[chave] = gamao.get(campo)

            await self.sessao.execute(
                text(
                    """
                    INSERT INTO jogo_gamao.tb001_partida
                      (id_partida, co_versao_motor, co_versao_contrato, nu_inicio,
                       co_posicao_inicial, co_gnubg_id_inicial, co_quem_comeca,
                       nu_roladas_abertura, co_dados_abertura, co_jogador_inicial,
                       nu_motivo_fim, nu_semente_partida, js_extra)
                    VALUES
                      (:id_partida, :co_versao_motor, :co_versao_contrato,
                       :nu_inicio, :co_posicao_inicial, :co_gnubg_id_inicial,
                       :co_quem_comeca, :nu_roladas_abertura, :co_dados_abertura,
                       :co_jogador_inicial, :nu_motivo_fim, :nu_semente_partida,
                       :js_extra)
                    """
                ),
                {
                    "id_partida": id_partida,
                    # Como veio (`rust_0.7.0`): o gamao nunca teve motor Dart.
                    "co_versao_motor": gamao.get("co_versao_motor"),
                    "co_versao_contrato": gamao.get("co_versao_contrato"),
                    # O inicio e NOT NULL: ausente (defeito do app) vira 9999.
                    "nu_inicio": nu_inicio or dimensoes.NU_DESCONHECIDO,
                    "co_posicao_inicial": gamao.get("co_posicao_inicial"),
                    "co_gnubg_id_inicial": gamao.get("co_gnubg_id_inicial"),
                    "co_quem_comeca": gamao.get("co_quem_comeca"),
                    # NOT NULL DEFAULT 0: um `None` explicito passaria por cima do
                    # DEFAULT e estouraria o NOT NULL.
                    "nu_roladas_abertura": int(gamao.get("nu_roladas_abertura") or 0),
                    "co_dados_abertura": gamao.get("co_dados_abertura"),
                    "co_jogador_inicial": gamao.get("co_jogador_inicial"),
                    # `None` quando a partida nao acabou no tabuleiro.
                    "nu_motivo_fim": nu_fim,
                    "nu_semente_partida": gamao.get("nu_semente_partida"),
                    # asyncpg quer uma STRING JSON para JSONB, e nao um dict.
                    "js_extra": json.dumps(js_extra) if js_extra is not None else None,
                },
            )

        await self._gravar_recusas_gamao(id_partida, gamao.get("recusas") or [])

    async def _gravar_recusas_gamao(self, id_partida: Any, recusas: list) -> None:
        """Os movimentos que a REGRA barrou no gamao (RF-GAM-261).

        O molde e `_gravar_recusas_xadrez`. O lugar e o do vocabulario padrao, na
        numeracao de quem tocou (`13`, `bar`, `off`), como o motor o devolve na
        `recusa` (`de_padrao`, `para_padrao`). Uma ORIGEM fora da forma descarta a
        recusa (com aviso); um DESTINO fora da forma vira `NULL` (a recusa continua
        dizendo qual regra barrou qual pedra). Teto de 50 por partida (I-9).

        ⚠️ A recusa pode ser ORFA (a pessoa desiste depois dela): a FK aponta para
        a PARTIDA, e um `JOIN` com as jogadas precisa ser `LEFT`.
        """
        if len(recusas) > _TETO_DE_RECUSAS_POR_PARTIDA:
            logger.warning(
                "Partida %s enviou %d recusas de gamao; o teto e %d. As "
                "excedentes foram DESCARTADAS (o evento segue aceito).",
                id_partida,
                len(recusas),
                _TETO_DE_RECUSAS_POR_PARTIDA,
            )
            recusas = recusas[:_TETO_DE_RECUSAS_POR_PARTIDA]

        for recusa in recusas:
            origem = recusa.get("co_origem")
            if not isinstance(origem, str) or not _ORIGEM_DO_GAMAO.match(origem):
                logger.warning(
                    "Partida %s: recusa de gamao com a origem %r fora da forma de "
                    "um lugar; descartada (o evento segue aceito).",
                    id_partida,
                    origem,
                )
                continue
            destino = recusa.get("co_destino")
            if destino is not None and (
                not isinstance(destino, str) or not _DESTINO_DO_GAMAO.match(destino)
            ):
                destino = None

            nu_regra, _ = await dimensoes.resolver(
                self.sessao, "regra_recusa_gamao", recusa.get("co_regra")
            )
            await self.sessao.execute(
                text(
                    """
                    INSERT INTO jogo_gamao.tb003_recusa
                      (id_recusa, id_partida, nu_ordem, nu_sequencia,
                       co_origem, co_destino, nu_regra, dh_recusa)
                    VALUES
                      (:id_recusa, :id_partida, :nu_ordem, :nu_sequencia,
                       :co_origem, :co_destino, :nu_regra, :dh_recusa)
                    ON CONFLICT (id_partida, nu_ordem, nu_sequencia) DO NOTHING
                    """
                ),
                {
                    # Gerado aqui: a recusa nao tem identidade no aparelho.
                    "id_recusa": str(uuid.uuid4()),
                    "id_partida": id_partida,
                    "nu_ordem": recusa.get("nu_ordem"),
                    "nu_sequencia": recusa.get("nu_sequencia"),
                    "co_origem": origem,
                    "co_destino": destino,
                    "nu_regra": nu_regra or dimensoes.NU_DESCONHECIDO,
                    "dh_recusa": _dt(recusa.get("dh_recusa")),
                },
            )

    async def _gravar_jogada_gamao(self, id_jogada: Any, gamao: dict) -> None:
        """Extensao de JOGADA do Gamao: uma linha por VEZ (RF-GAM-261).

        ⚠️ No gamao uma jogada do log e a vez inteira (a rolada e os 0 a 4
        movimentos). Vao a posicao antes nas duas escritas (o nosso texto e o GNU
        Backgammon ID, com os dados que cairam), o numero da rolada e os dados, os
        movimentos nas duas escritas (`13-8,8-5` e `13/8 8/5`), a situacao da vez
        e as contagens dos fatos do motor.

        ⚠️ **A telemetria chega `None` na vez da pessoa** (I-6), e as colunas sao
        anulaveis de proposito: um zero gravado falsearia qualquer media.

        ⚠️ Como na partida: forma fora dos `CHECK` da 0042 nao grava o detalhe
        DESTA vez, com aviso, e o evento segue aceito.
        """
        problemas = _problemas_da_jogada_gamao(gamao)
        if problemas:
            logger.warning(
                "Jogada %s: a extensao de gamao nao cabe na 0042 (%s); o detalhe "
                "da vez NAO foi gravado (o evento segue aceito).",
                id_jogada,
                "; ".join(problemas),
            )
            return

        # As tres dimensoes sao DO GAMAO: usar a de outro jogo mandaria tudo ao
        # sentinela (ou a um numero que diz outra coisa).
        nu_situacao, situacao_desconhecida = await dimensoes.resolver(
            self.sessao, "situacao_vez_gamao", gamao.get("co_situacao_vez")
        )
        nu_acao, acao_desconhecida = await dimensoes.resolver(
            self.sessao, "acao_gamao", gamao.get("co_acao")
        )
        nu_motivo, motivo_desconhecido = await dimensoes.resolver(
            self.sessao, "motivo_parada_gamao", gamao.get("co_motivo_parada_busca")
        )

        # Codigo fora da dimensao: a coluna guarda 9999, mas a string CRUA nao
        # pode se perder - e a unica pista do que precisa ser cadastrado.
        js_extra = gamao.get("js_extra")
        crus = {
            "co_situacao_vez_desconhecido": (situacao_desconhecida, "co_situacao_vez"),
            "co_acao_desconhecido": (acao_desconhecida, "co_acao"),
            "co_motivo_parada_busca_desconhecido": (
                motivo_desconhecido,
                "co_motivo_parada_busca",
            ),
        }
        for chave, (desconhecido, campo) in crus.items():
            if desconhecido:
                js_extra = dict(js_extra) if isinstance(js_extra, dict) else {}
                js_extra[chave] = gamao.get(campo)

        await self.sessao.execute(
            text(
                """
                INSERT INTO jogo_gamao.tb002_jogada
                  (id_jogada, co_jogador, co_posicao_antes, co_gnubg_id_antes,
                   nu_rolada, nu_dado_1, nu_dado_2, co_movimentos,
                   co_jogada_padrao, qt_movimentos, nu_situacao_vez,
                   qt_pedras_comidas, qt_entradas_do_meio, qt_pedras_tiradas,
                   nu_acao, qt_posicoes_avaliadas, nu_profundidade_atingida,
                   nu_motivo_parada_busca, nu_tempo_busca_ms, nu_avaliacao_j1,
                   nu_semente, co_motor_busca, js_extra)
                VALUES
                  (:id_jogada, :co_jogador, :co_posicao_antes, :co_gnubg_id_antes,
                   :nu_rolada, :nu_dado_1, :nu_dado_2, :co_movimentos,
                   :co_jogada_padrao, :qt_movimentos, :nu_situacao_vez,
                   :qt_pedras_comidas, :qt_entradas_do_meio, :qt_pedras_tiradas,
                   :nu_acao, :qt_posicoes_avaliadas, :nu_profundidade_atingida,
                   :nu_motivo_parada_busca, :nu_tempo_busca_ms, :nu_avaliacao_j1,
                   :nu_semente, :co_motor_busca, :js_extra)
                """
            ),
            {
                "id_jogada": id_jogada,
                # +1 / -1: o SINAL do app (J1 = +1), como nos outros jogos.
                "co_jogador": gamao.get("co_jogador"),
                "co_posicao_antes": gamao.get("co_posicao_antes"),
                "co_gnubg_id_antes": gamao.get("co_gnubg_id_antes"),
                "nu_rolada": gamao.get("nu_rolada"),
                "nu_dado_1": gamao.get("nu_dado_1"),
                "nu_dado_2": gamao.get("nu_dado_2"),
                # NOT NULL: a vez sem jogada manda o texto VAZIO, e nao `None`.
                "co_movimentos": gamao.get("co_movimentos") or "",
                "co_jogada_padrao": gamao.get("co_jogada_padrao") or "",
                "qt_movimentos": int(gamao.get("qt_movimentos") or 0),
                # NOT NULL: a situacao ausente (defeito do app) vira 9999.
                "nu_situacao_vez": nu_situacao or dimensoes.NU_DESCONHECIDO,
                # NOT NULL DEFAULT 0: `None` explicito estouraria o NOT NULL.
                "qt_pedras_comidas": int(gamao.get("qt_pedras_comidas") or 0),
                "qt_entradas_do_meio": int(gamao.get("qt_entradas_do_meio") or 0),
                "qt_pedras_tiradas": int(gamao.get("qt_pedras_tiradas") or 0),
                "nu_acao": nu_acao,
                "qt_posicoes_avaliadas": gamao.get("qt_posicoes_avaliadas"),
                "nu_profundidade_atingida": gamao.get("nu_profundidade_atingida"),
                "nu_motivo_parada_busca": nu_motivo,
                "nu_tempo_busca_ms": gamao.get("nu_tempo_busca_ms"),
                "nu_avaliacao_j1": gamao.get("nu_avaliacao_j1"),
                # A semente DA VEZ (nao a da partida): sem ela a vez da CPU nao se
                # reproduz (o CHECK `ck_gamao_semente_da_cpu` cobra).
                "nu_semente": gamao.get("nu_semente"),
                "co_motor_busca": gamao.get("co_motor_busca"),
                "js_extra": json.dumps(js_extra) if js_extra is not None else None,
            },
        )

    async def _gravar_xp(
        self,
        id_partida: str,
        id_usuario: str,
        parcela: dict[str, Any],
    ) -> None:
        # String do app → chave numérica da dimensão (9999 se não existir).
        nu_tipo_xp, _ = await dimensoes.resolver(
            self.sessao, "tipo_xp", parcela.get("co_tipo_xp")
        )
        await self.sessao.execute(
            text(
                """
                INSERT INTO partida.tb003_xp_partida
                  (id_xp_partida, id_partida, id_usuario, nu_tipo_xp,
                   nu_xp, co_referencia, dh_registro)
                VALUES
                  (gen_random_uuid(), :id_partida, :id_usuario,
                   :nu_tipo_xp, :nu_xp, :co_referencia, now())
                """
            ),
            {
                "id_partida": id_partida,
                "id_usuario": id_usuario,
                # A coluna é NOT NULL: se a parcela vier sem tipo, 9999 preserva o
                # XP (que é o dado que importa) em vez de derrubar a partida.
                "nu_tipo_xp": nu_tipo_xp or dimensoes.NU_DESCONHECIDO,
                "nu_xp": parcela.get("nu_xp", 0),
                "co_referencia": parcela.get("co_referencia"),
            },
        )

    async def _incrementar_progressao(
        self,
        id_usuario: str,
        partida: dict[str, Any],
        xp: list[dict[str, Any]],
    ) -> None:
        # Partidas que NÃO pontuam (pvp_local) não mexem em XP/contadores.
        if not partida.get("ic_pontua"):
            return
        xp_ganho = sum(int(p.get("nu_xp", 0)) for p in xp)
        # T168: usa `co_resultado` quando válido; senão, deduz do placar como a
        # 1.3.1 em campo espera.
        vit, der, emp = desfecho_da_partida(partida)
        # Dia da partida (da data de fim, ou início): avança dt_ultimo_dia_jogado
        # sem nunca retroceder (GREATEST). Mantém a coluna "fresca" a cada partida
        # sincronizada, mesmo sem a reconciliação rodar.
        dia = _data(partida.get("dh_fim") or partida.get("dh_inicio"))
        # Upsert por id_usuario (única). NOTA: a "chama" (nu_sequencia_atual) NÃO
        # é recomputada aqui (depende de datas) — fica para o merge/reconciliação;
        # o app é a fonte da sequência até lá.
        # `AS prog`: alias do alvo para referenciar o valor ANTIGO no DO UPDATE
        # (o Postgres não aceita schema.tabela.coluna nesse contexto — precisa do
        # nome/alias da tabela).
        await self.sessao.execute(
            text(
                """
                INSERT INTO progressao.tb001_progressao_usuario AS prog
                  (id_progressao, id_usuario, nu_xp_total,
                   nu_partidas, nu_vitorias, nu_derrotas, nu_empates,
                   dt_ultimo_dia_jogado, dh_atualizacao)
                VALUES
                  (gen_random_uuid(), :id_usuario, :xp, 1, :vit,
                   :der, :emp, :dia, now())
                ON CONFLICT (id_usuario) DO UPDATE SET
                  nu_xp_total = prog.nu_xp_total + EXCLUDED.nu_xp_total,
                  nu_partidas = prog.nu_partidas + 1,
                  nu_vitorias = prog.nu_vitorias + EXCLUDED.nu_vitorias,
                  nu_derrotas = prog.nu_derrotas + EXCLUDED.nu_derrotas,
                  nu_empates = prog.nu_empates + EXCLUDED.nu_empates,
                  -- GREATEST ignora NULL: nunca regride a última data jogada.
                  dt_ultimo_dia_jogado = GREATEST(
                      prog.dt_ultimo_dia_jogado, EXCLUDED.dt_ultimo_dia_jogado),
                  dh_atualizacao = now()
                """
            ),
            {
                "id_usuario": id_usuario,
                "xp": xp_ganho,
                "vit": vit,
                "der": der,
                "emp": emp,
                "dia": dia,
            },
        )

    # ── Merge convidado→conta (idempotente por co_lote_migracao) ──────────────

    async def aplicar_merge_se_novo(
        self,
        *,
        id_usuario: str,
        co_lote_migracao: str,
        progressao_convidado: dict[str, Any],
    ) -> bool:
        """Carimba o lote e, se for novo, soma a progressão do convidado à conta
        (XP/contadores somam; sequência fica a MAIOR; conquistas união).

        A identidade do convidado NÃO participa disto: o app manda o
        ``co_lote_migracao`` (que dá a idempotência) e os TOTAIS. O dono do
        resultado é sempre o ``id_usuario`` do token.
        """
        # 1) Registra o lote (idempotência). Se já existia, não aplica de novo.
        lote = await self.sessao.execute(
            text(
                """
                INSERT INTO progressao.tb003_lote_migracao
                  (co_lote_migracao, id_usuario, dh_aplicado)
                VALUES (:lote, :id_usuario, now())
                ON CONFLICT (co_lote_migracao) DO NOTHING
                RETURNING co_lote_migracao
                """
            ),
            {"lote": co_lote_migracao, "id_usuario": id_usuario},
        )
        if lote.first() is None:
            return False  # lote já aplicado → no-op

        r = progressao_convidado
        await self.sessao.execute(
            text(
                """
                INSERT INTO progressao.tb001_progressao_usuario AS prog
                  (id_progressao, id_usuario, nu_xp_total,
                   nu_partidas, nu_vitorias, nu_derrotas, nu_empates,
                   nu_sequencia_atual, dh_atualizacao)
                VALUES
                  (gen_random_uuid(), :id_usuario, :xp, :part, :vit,
                   :der, :emp, :seq, now())
                ON CONFLICT (id_usuario) DO UPDATE SET
                  nu_xp_total = prog.nu_xp_total + EXCLUDED.nu_xp_total,
                  nu_partidas = prog.nu_partidas + EXCLUDED.nu_partidas,
                  nu_vitorias = prog.nu_vitorias + EXCLUDED.nu_vitorias,
                  nu_derrotas = prog.nu_derrotas + EXCLUDED.nu_derrotas,
                  nu_empates = prog.nu_empates + EXCLUDED.nu_empates,
                  -- a "chama" não soma: fica a MAIOR das duas.
                  nu_sequencia_atual = GREATEST(
                      prog.nu_sequencia_atual, EXCLUDED.nu_sequencia_atual),
                  dh_atualizacao = now()
                """
            ),
            {
                "id_usuario": id_usuario,
                "xp": int(r.get("nu_xp_total", 0)),
                "part": int(r.get("nu_partidas", 0)),
                "vit": int(r.get("nu_vitorias", 0)),
                "der": int(r.get("nu_derrotas", 0)),
                "emp": int(r.get("nu_empates", 0)),
                "seq": int(r.get("nu_sequencia_atual", 0)),
            },
        )

        # Conquistas: união (a chave única id_usuario+co_conquista evita duplicar).
        for co_conquista in r.get("conquistas", []) or []:
            resultado = await self.sessao.execute(
                text(
                    """
                    INSERT INTO progressao.tb002_conquista_usuario
                      (id_conquista_usuario, id_usuario, co_conquista,
                       dh_desbloqueio)
                    VALUES (gen_random_uuid(), :id_usuario, :co_conquista, now())
                    ON CONFLICT (id_usuario, co_conquista) DO NOTHING
                    RETURNING co_conquista
                    """
                ),
                {"id_usuario": id_usuario, "co_conquista": co_conquista},
            )
            # ⚠️ **O bônus da conquista entra aqui também** (o do desafio desde
            # 05/10/2026; o dos jogos desde a T167 da spec 010, 30/10/2026).
            # A migração do convidado roda ANTES de a fila dele subir
            # (`migrarConvidado` no app: merge, depois sincroniza): se só o evento
            # creditasse, ele chegaria depois desta linha, acharia a conquista já
            # gravada e não pagaria nada - e o bônus que o convidado viu na
            # celebração nunca chegaria ao ranking. `RETURNING` só devolve linha
            # numa inserção nova (`DO NOTHING` não devolve), então o crédito
            # continua sendo um só, venha ela por onde vier. Conquista que a
            # CONTA já tinha não é paga de novo: o app também não a soma duas
            # vezes (o re-key local fica com a linha de maior XP, sem somar).
            if resultado.first() is not None:
                await self._creditar_bonus_da_conquista(id_usuario, co_conquista)
        return True

    async def _creditar_bonus_da_conquista(
        self, id_usuario: str, co_conquista: object
    ) -> None:
        """Soma ao XP da conta o bônus de uma conquista que ACABOU de ser
        inserida - ver ``bonus_das_conquistas.py``.

        Até a T167 da spec 010 (30/10/2026) só as conquistas do Desafio do Dia
        pagavam aqui, e um comentário dizia que o bônus das dos jogos "já veio
        na partida". ⚠️ Não vinha: ele só chegava pela reconciliação, e quando
        ela era recusada (422) não chegava nunca. Agora toda conquista da tabela
        paga; código desconhecido (de um app mais novo) dá zero e não toca no
        banco.

        ⚠️ **Só quem inseriu chama isto.** A reconciliação (``reconciliar_progressao``)
        de propósito não chama: ela aplica ``GREATEST`` com o total do aparelho,
        que JÁ inclui o bônus - somar depois disso passaria do número certo.

        O SQL é o mesmo do crédito da resolução do desafio
        (``SQL_CREDITAR_NA_CONTA``): ele cria a linha de progressão de quem só
        joga o desafio e nunca pontuou numa partida - um ``UPDATE`` sozinho
        perderia esse bônus em silêncio.
        """
        bonus = bonus_da_conquista(co_conquista)
        if bonus <= 0:
            return
        await self.sessao.execute(
            text(SQL_CREDITAR_NA_CONTA), {"id_usuario": id_usuario, "xp": bonus}
        )

    # ── Evento de CONQUISTA (idempotente por id_usuario + co_conquista) ───────

    async def gravar_conquista(
        self,
        *,
        id_usuario: str,
        co_evento: str,
        payload: dict[str, Any],
    ) -> bool:
        """Grava UMA conquista desbloqueada. Idempotente pela chave natural
        ``(id_usuario, co_conquista)`` — reenviar o mesmo desbloqueio não duplica.
        Devolve ``True`` se inseriu.

        ⚠️ **É na INSERÇÃO desta linha que o servidor credita o bônus da
        conquista** - ver ``bonus_das_conquistas.py``. As do Desafio do Dia desde
        05/10/2026; as dos jogos desde a T167 da spec 010 (30/10/2026): o evento
        de partida nunca levou parcela de conquista, e o bônus delas só chegava
        pela reconciliação, que em algumas contas é recusada."""
        conquista = payload.get("conquista") or {}
        # Conflito: mantém a MENOR data de desbloqueio (a PRIMEIRA vez que o humano
        # a atingiu, em qualquer aparelho) — não a primeira a CHEGAR ao servidor.
        # `RETURNING (xmax = 0)`: xmax=0 só numa INSERÇÃO nova → distingue
        # "inseriu agora" (aceito) de "já existia/atualizou a data" (ignorado).
        resultado = await self.sessao.execute(
            text(
                """
                INSERT INTO progressao.tb002_conquista_usuario AS tb
                  (id_conquista_usuario, id_usuario, co_conquista, dh_desbloqueio)
                VALUES
                  (gen_random_uuid(), :id_usuario, :co_conquista,
                   COALESCE(:dh, now()))
                ON CONFLICT (id_usuario, co_conquista) DO UPDATE SET
                  dh_desbloqueio = LEAST(tb.dh_desbloqueio, EXCLUDED.dh_desbloqueio)
                RETURNING (xmax = 0) AS inserido
                """
            ),
            {
                "id_usuario": id_usuario,
                "co_conquista": conquista.get("co_conquista"),
                "dh": _dt(conquista.get("dh_desbloqueio")),
            },
        )
        inserido = bool(resultado.scalar())
        # Só na inserção nova: o reenvio do mesmo evento (ou a mesma conquista
        # vinda de um segundo aparelho) cai no `DO UPDATE` da data, devolve
        # `inserido = False`, e não paga o bônus outra vez.
        if inserido:
            await self._creditar_bonus_da_conquista(
                id_usuario, conquista.get("co_conquista")
            )
        return inserido

    # ── Reconciliação de progressão (fallback autoritativo — app é a verdade) ──

    async def reconciliar_progressao(
        self,
        *,
        id_usuario: str,
        snapshot: dict[str, Any],
    ) -> None:
        """Aplica o snapshot AUTORITATIVO do app como REPARO: contadores sobem por
        ``GREATEST`` (nunca regridem — fecham o buraco de eventos perdidos sem
        duplicar), a "chama"/última data idem, e as conquistas entram por união.
        Roda quando a outbox está sem pendências, então o servidor já tem os
        eventos confirmados e o ``GREATEST`` é no-op quando nada se perdeu.

        Desde a T170 da spec 010 (30/10/2026), ``(nu_partidas, nu_vitorias,
        nu_derrotas, nu_empates)`` entram **em bloco de um lado só** (ver
        :func:`escolher_bloco_contadores_reconciliacao`): ``EXCLUDED`` substitui
        o bloco inteiro quando tem mais partidas ou quando a linha atual do
        servidor já está inconsistente (``V + D + E > partidas``)."""
        r = snapshot
        await self.sessao.execute(
            text(
                """
                INSERT INTO progressao.tb001_progressao_usuario AS prog
                  (id_progressao, id_usuario, nu_xp_total,
                   nu_partidas, nu_vitorias, nu_derrotas, nu_empates,
                   nu_sequencia_atual, dt_ultimo_dia_jogado, dh_atualizacao)
                VALUES
                  (gen_random_uuid(), :id_usuario, :xp, :part, :vit,
                   :der, :emp, :seq, :dia, now())
                ON CONFLICT (id_usuario) DO UPDATE SET
                  nu_xp_total = GREATEST(prog.nu_xp_total, EXCLUDED.nu_xp_total),
                  -- T170 (spec 010): (partidas, V, D, E) em bloco de UM lado só.
                  -- No Postgres e no SQLite todas as expressões do SET leem os
                  -- valores de prog.* de antes da atualização.
                  nu_partidas = CASE
                      WHEN EXCLUDED.nu_partidas > prog.nu_partidas
                        OR (prog.nu_vitorias + prog.nu_derrotas + prog.nu_empates) > prog.nu_partidas
                      THEN EXCLUDED.nu_partidas
                      ELSE prog.nu_partidas
                  END,
                  nu_vitorias = CASE
                      WHEN EXCLUDED.nu_partidas > prog.nu_partidas
                        OR (prog.nu_vitorias + prog.nu_derrotas + prog.nu_empates) > prog.nu_partidas
                      THEN EXCLUDED.nu_vitorias
                      ELSE prog.nu_vitorias
                  END,
                  nu_derrotas = CASE
                      WHEN EXCLUDED.nu_partidas > prog.nu_partidas
                        OR (prog.nu_vitorias + prog.nu_derrotas + prog.nu_empates) > prog.nu_partidas
                      THEN EXCLUDED.nu_derrotas
                      ELSE prog.nu_derrotas
                  END,
                  nu_empates = CASE
                      WHEN EXCLUDED.nu_partidas > prog.nu_partidas
                        OR (prog.nu_vitorias + prog.nu_derrotas + prog.nu_empates) > prog.nu_partidas
                      THEN EXCLUDED.nu_empates
                      ELSE prog.nu_empates
                  END,
                  nu_sequencia_atual = GREATEST(
                      prog.nu_sequencia_atual, EXCLUDED.nu_sequencia_atual),
                  dt_ultimo_dia_jogado = GREATEST(
                      prog.dt_ultimo_dia_jogado, EXCLUDED.dt_ultimo_dia_jogado),
                  dh_atualizacao = now()
                """
            ),
            {
                "id_usuario": id_usuario,
                "xp": int(r.get("nu_xp_total", 0)),
                "part": int(r.get("nu_partidas", 0)),
                "vit": int(r.get("nu_vitorias", 0)),
                "der": int(r.get("nu_derrotas", 0)),
                "emp": int(r.get("nu_empates", 0)),
                "seq": int(r.get("nu_sequencia_atual", 0)),
                "dia": _data(r.get("dt_ultimo_dia_jogado")),
            },
        )
        # Conquistas: união idempotente (mesma chave do merge).
        # ⛔ **Sem crédito de bônus aqui, de propósito, nem quando a conquista é
        # nova**: o `nu_xp_total` acima já é o GREATEST com o total do
        # aparelho, que inclui o bônus; creditar também pagaria duas vezes
        # (risco R2 da T167, `bonus_das_conquistas.py`).
        for co_conquista in r.get("conquistas", []) or []:
            await self.sessao.execute(
                text(
                    """
                    INSERT INTO progressao.tb002_conquista_usuario
                      (id_conquista_usuario, id_usuario, co_conquista,
                       dh_desbloqueio)
                    VALUES (gen_random_uuid(), :id_usuario, :co_conquista, now())
                    ON CONFLICT (id_usuario, co_conquista) DO NOTHING
                    """
                ),
                {"id_usuario": id_usuario, "co_conquista": co_conquista},
            )

    # ── Arquivo de eventos NÃO aplicados (diagnóstico) ───────────────────────

    # Teto do dump guardado no log: o payload é dado não-confiável; truncamos para
    # o log não virar vetor de inchaço do banco do servidor.
    _MAX_JS_LOG = 20_000

    async def arquivar_evento_rejeitado(
        self,
        *,
        id_usuario: str,
        co_evento: str | None,
        co_tipo: str | None,
        co_motivo: str,
        de_codigo: str | None,
        payload: Any,
    ) -> None:
        """Grava em ``log.tb001_evento_sync_rejeitado`` um evento que NÃO pôde ser
        aplicado (``co_motivo`` = ``rejeitado_contrato`` ou ``falha_processamento``).
        É append-only: nunca falha por duplicidade. O ``payload`` é serializado em
        texto e truncado (dado não-confiável).

        Desde 30/10/2026 (T166 da spec 010) recebe também a recusa da
        reconciliação e do merge do convidado (``co_tipo = 'reconciliacao'`` ou
        ``'merge_convidado'``), e quem confirma essa linha é o serviço, antes do
        422 - ver ``ServicoSincronizacao._arquivar_recusa``."""
        import json

        try:
            js = payload if isinstance(payload, str) else json.dumps(
                payload, ensure_ascii=False, default=str
            )
        except (TypeError, ValueError):
            # Payload bizarro que nem serializa: guarda a representação crua.
            js = repr(payload)
        js = js[: self._MAX_JS_LOG]
        de_codigo = de_codigo[:200] if isinstance(de_codigo, str) else de_codigo
        await self.sessao.execute(
            text(
                """
                INSERT INTO log.tb001_evento_sync_rejeitado
                  (id_log, id_usuario, co_evento, co_tipo, co_motivo,
                   de_codigo, js_payload, dh_registro)
                VALUES
                  (gen_random_uuid(), :id_usuario, :co_evento,
                   :co_tipo, :co_motivo, :de_codigo, :js_payload, now())
                """
            ),
            {
                "id_usuario": id_usuario,
                "co_evento": co_evento[:64] if isinstance(co_evento, str) else co_evento,
                "co_tipo": co_tipo[:30] if isinstance(co_tipo, str) else co_tipo,
                "co_motivo": co_motivo,
                "de_codigo": de_codigo,
                "js_payload": js,
            },
        )

    # ── Leitura (pela VIEW) ───────────────────────────────────────────────────

    async def registrar_atividade(self, id_usuario: str) -> None:
        """Carimba ``conta.tb001_usuario.dh_ultimo_acesso = now()`` a cada
        sincronização de partidas (``POST /eventos``). É o sinal CONFIÁVEL de
        "último acesso": o app reabre restaurando a sessão de forma ASSÍNCRONA e
        esse caminho nem sempre rechama ``/sessao`` — então depender só do login
        deixava a coluna parada (às vezes NULL) mesmo para quem joga todo dia."""
        await self.sessao.execute(
            text(
                "UPDATE conta.tb001_usuario SET dh_ultimo_acesso = now() "
                "WHERE id_usuario = :id"
            ),
            {"id": id_usuario},
        )

    async def recalcular_chama(
        self, id_usuario: str
    ) -> tuple[int, date | None, int]:
        """Recalcula a "chama" (sequência), o último dia jogado e o TOTAL de dias
        jogados de forma **AUTORITATIVA**, a partir dos DIAS LOCAIS distintos das
        partidas concluídas que pontuam (``vs_cpu``), **das partidas de desafio**
        (``co_modo = 'desafio'``, RF-DES-048 — o desafio conta para a chama, T082)
        e **dos dias em que o desafio não coube na versão do app**
        (``tb007_desafio_impedido``, RF-DES-024 — o dia não conta contra quem não
        pôde participar). Persiste sequência e data
        (SOBRESCREVE — não ``GREATEST`` — pois é a verdade derivada do histórico)
        e devolve ``(sequencia, ultimo_dia, total_de_dias)``.

        O **total de dias** é simplesmente ``len(dias)`` — a mesma lista que a
        sequência já usa, então sai de graça. Ele existe por causa do relato de
        12/08/2026: a conquista "10 Dias na Arena" nunca saía porque o contador
        equivalente do app (``diasJogadosTotal``) vive só no aparelho, dentro de
        ``js_estado_local``, e se perde quando o rascunho local é sobrescrito.
        Um número que o servidor sabe recalcular do histórico é reconstruível; um
        contador que só incrementa no aparelho, não. O app adota este por
        ``GREATEST`` e volta a merecer a conquista sem rejogar nada.

        É a **correção definitiva** do bug da chama: antes o "dia jogado" saía de
        ``dh_fim`` lido em **UTC**, então uma partida das 21h–23h no Brasil (BRT,
        UTC−3) caía no **dia seguinte** e a sequência nunca crescia. Aqui o dia é o
        dia do **relógio do jogador**, reconstruído com o offset gravado em cada
        partida (``nu_offset_minuto_j1``): ``(dh em UTC) + offset``.

        Se o jogador ainda não tem dia nenhum (nem partida que pontua, nem
        desafio, nem dia impedido), **NÃO** mexe na linha (para não zerar uma
        sequência vinda de merge de convidado cujas partidas ainda não subiram) e
        devolve ``(0, None, 0)``."""
        resultado = await self.sessao.execute(
            text(
                """
                -- ⚠️ DUAS fontes de dias, unidas. A segunda entrou em
                -- 10/09/2026 (RF-DES-024): o dia em que o desafio NAO COUBE na
                -- versao do aplicativo ⛔ nao pode contar contra a pessoa. Como
                -- a chama e DERIVADA e nunca incrementada, a unica forma de
                -- proteger o dia e ele ser mais uma linha de historico.
                --
                -- `UNION` (e nao `UNION ALL`) ja elimina o dia repetido: quem
                -- visitou e depois jogou no mesmo dia tem UM dia, nao dois.
                --
                -- ⚠️ E a partida de DESAFIO entra na primeira fonte desde
                -- 22/09/2026 (RF-DES-048, T082): ela ⛔ pontua (`ic_pontua` e
                -- FALSE - o XP do desafio e parcela de conta), e sem o `OR`
                -- quem so resolveu o desafio num dia perdia a chama dele.
                -- ⚠️ Em QUALQUER status: a tentativa que parou no objetivo
                -- fica `em_andamento` (RF-DES-213), a que saiu pela seta fica
                -- `abandonada` - e as duas foram uma visita de verdade. O dia
                -- sai do mesmo relogio local das outras.
                SELECT dia FROM (
                  SELECT ((COALESCE(dh_fim, dh_inicio) AT TIME ZONE 'UTC')
                           + make_interval(mins => COALESCE(nu_offset_minuto_j1, 0)))::date
                           AS dia
                    FROM partida.tb001_partida
                   WHERE id_usuario = :id
                     AND ((ic_pontua = true AND co_status = 'concluida')
                          OR co_modo = 'desafio')
                  UNION
                  SELECT dt_dia_local AS dia
                    FROM desafio_dia.vw007_desafio_impedido
                   WHERE id_usuario = :id
                ) AS dias_da_chama
                ORDER BY dia
                """
            ),
            {"id": id_usuario},
        )
        dias = [linha[0] for linha in resultado.all()]
        if not dias:
            return (0, None, 0)
        seq = calcular_sequencia_de_dias(dias)
        ultimo = dias[-1]
        # Dias DIFERENTES jogados (dedicação). A consulta já traz DISTINCT, então
        # o tamanho da lista é o total — nada de consulta extra.
        total_dias = len(dias)
        # SOBRESCREVE (a verdade é o histórico). A linha existe: partidas que
        # pontuam sempre criam/atualizam a progressão em `_incrementar_progressao`,
        # e o envio do desafio a cria no crédito (T082). ⚠️ Quem só tem a partida
        # de desafio, com a resolução ainda na fila, pode não ter linha - e o
        # UPDATE simplesmente não acha nada: a sequência devolvida continua certa,
        # e a próxima leitura grava.
        await self.sessao.execute(
            text(
                """
                UPDATE progressao.tb001_progressao_usuario
                SET nu_sequencia_atual = :seq,
                    dt_ultimo_dia_jogado = :dia,
                    dh_atualizacao = now()
                WHERE id_usuario = :id
                """
            ),
            {"id": id_usuario, "seq": seq, "dia": ultimo},
        )
        # O total de dias NÃO é persistido de propósito: ele é derivado do log e
        # recalculado a cada leitura, como a sequência. Guardá-lo exigiria uma
        # migração em produção para ganhar nada — e criaria uma segunda cópia da
        # mesma verdade, que é justamente a origem do defeito que isto conserta.
        return (seq, ultimo, total_dias)

    async def vitorias_por_jogo(self, id_usuario: str) -> dict[str, int]:
        """Quantas vitórias a pessoa tem **em cada jogo**, derivadas do log.

        ⚠️ **Por que isto existe** (30/09/2026, T098). O total de vitórias
        (``nu_vitorias``) é coluna aqui e chega a qualquer aparelho novo; o
        detalhe por jogo morava só no rascunho local do app
        (``js_estado_local``), que não sobe para o servidor. Numa instalação
        nova o total chegava **sem carimbo de jogo**, e o app adivinhava por
        subtração - *"o que está no total e não está atribuído a jogo nenhum só
        pode ser do Pontinhos"*, verdade em 08/2026, quando havia um jogo só.
        Foi assim que a conta do dono, com 11 vitórias no Pontinhos e 104 no
        total, recebeu a conquista de **100 vitórias no Pontinhos** ao vencer uma
        partida de damas. O conserto é o carimbo viajar junto com o número.

        ⚠️ **Derivado a cada leitura, sem coluna nova** - o mesmo molde do
        ``nu_dias_jogados`` (13/08/2026), e pela mesma razão: guardá-lo criaria
        uma segunda cópia da mesma verdade, que é justamente a origem do defeito
        que isto conserta.

        Os filtros, um a um:

        * ``co_modo = 'vs_cpu'`` - deixa de fora o **desafio** (ele não
          incrementa vitórias no app: as telas saem antes de avaliar conquistas,
          e o dono precisou disso em ``docs/DECISOES-do-dono.md`` §8k-9) e o
          **pvp_local** (que nunca pagou XP nem contou vitória - duas pessoas no
          mesmo aparelho combinariam o vencedor). Não filtramos por
          ``ic_pontua``: ele já é consequência do modo, e depender dele aqui
          criaria uma segunda regra para a mesma coisa.
        * ``co_status = 'concluida'`` - o mesmo recorte de [recalcular_chama].
          Contra a CPU a partida só sobe terminada, mas nas partidas sem
          ``co_resultado`` explícito (app 1.3.1 ou partida em andamento) a VIEW
          deduz ``co_resultado`` do placar (migração 0038, T168): uma linha em
          andamento com o humano à frente contaria como vitória, e o filtro
          fecha essa porta antes de ela existir.
        * ``co_resultado = 'venceu_j1'`` - contra a CPU **o humano é sempre o
          J1** (regra canônica do projeto: J1 = azul = humano).

        Devolve ``{}`` para quem ainda não venceu nada - e o app lê o mapa vazio
        como "o servidor não conhece vitória nenhuma", nunca como "apague o que
        você tem": lá a adoção é por GREATEST, chave a chave."""
        resultado = await self.sessao.execute(
            text(
                """
                SELECT co_jogo, count(*) AS nu
                  FROM partida.vw001_partida
                 WHERE id_usuario = :id
                   AND co_modo = 'vs_cpu'
                   AND co_status = 'concluida'
                   AND co_resultado = 'venceu_j1'
                 GROUP BY co_jogo
                """
            ),
            {"id": id_usuario},
        )
        return {linha[0]: int(linha[1]) for linha in resultado.all()}

    async def partidas_terminadas_por_jogo(self, id_usuario: str) -> dict[str, int]:
        """Quantas partidas a pessoa TERMINOU em cada jogo, derivadas do log.

        É o que diz ao app se a pessoa ainda é nova naquele jogo: o convite do
        tutorial aparece para quem terminou menos de 3 (spec 015, RF-TUT-020). Sem o
        número do servidor, quem troca de aparelho seria convidado de novo a
        aprender um jogo que joga há meses.

        ⚠️ **Não é a consulta de [vitorias_por_jogo] sem um filtro.** Aqui valem os
        três modos (contra a CPU, 2 jogadores e desafio) e qualquer resultado: perder
        também é ter jogado. Conta a partida que está:

        * ``concluida``, em qualquer modo; ou
        * num desafio que ela **resolveu**, seja qual for o status. Quem para no
          objetivo deixa a partida ``em_andamento``, e o job de 7 dias a passa a
          ``abandonada``: pelo status, um desafio resolvido parece partida largada.

        O desafio que ela tentou e não resolveu não conta (RF-TUT-114).

        ⚠️ O desafio entra por ``EXISTS``, e não por ``JOIN``: o ``JOIN`` repetiria a
        partida a cada linha que casasse, e quem resolve e joga até o fim contaria
        duas vezes. Com ``EXISTS``, cada partida é uma linha só.

        Derivado a cada leitura, sem coluna nova, pelo mesmo motivo das vitórias.
        Devolve ``{}`` para quem não terminou nada."""
        resultado = await self.sessao.execute(
            text(
                """
                SELECT p.co_jogo, count(*) AS nu
                  FROM partida.vw001_partida p
                 WHERE p.id_usuario = :id
                   AND (p.co_status = 'concluida'
                        OR EXISTS (SELECT 1
                                     FROM desafio_dia.vw003_resolucao r
                                     JOIN desafio_dia.vw002_tentativa t
                                       ON t.id_tentativa = r.id_tentativa
                                    WHERE t.id_partida = p.id_partida))
                 GROUP BY p.co_jogo
                """
            ),
            {"id": id_usuario},
        )
        return {linha[0]: int(linha[1]) for linha in resultado.all()}

    async def dias_com_desafio_resolvido(self, id_usuario: str) -> list[str]:
        """Os dias (``AAAA-MM-DD``) em que a pessoa resolveu o Desafio do Dia,
        em ordem crescente - a base das conquistas do desafio (05/10/2026).

        ⚠️ **Por que DIAS, e não um contador.** O app junta esta lista com os dias
        que ele mesmo viu resolver (uma resolução ainda na fila, um convidado) e
        conta a UNIÃO. Unir conjuntos de dias é idempotente: o mesmo dia vindo do
        servidor e do aparelho conta uma vez. Um contador não tem como saber se o
        "+1" do aparelho já está no número do servidor - somaria duas vezes;
        e o ``GREATEST`` dos contadores perderia o dia resolvido no OUTRO
        aparelho. É também a lista que a "semana completa" e o "mês completo"
        precisam: as duas são perguntas sobre QUAIS dias, não quantos.

        ⚠️ **O dia é o do DESAFIO** (``dt_dia``, o dia UTC em que ele foi
        publicado), e não o da resolução: o mesmo critério da fita da Home e do
        histórico do mês, que o app desenha com estes mesmos dias.

        ⚠️ **Derivado a cada leitura, sem coluna nova** - o mesmo molde do
        ``nu_dias_jogados`` e das ``vitorias_por_jogo``: guardar o número criaria
        uma segunda cópia da mesma verdade. A fonte é a resolução
        (``un001_resolucao``: uma por pessoa por desafio), então ``DISTINCT`` só
        protege contra uma reprise caindo no mesmo dia - que o ``un001_dia`` do
        ``tb001_desafio_dia`` já proíbe.

        ⚠️ **A auditoria não filtra** (``co_auditoria``): ela ``não pune
        ninguém`` por decisão de projeto (ver a migração 0019) - uma resolução
        marcada ``divergente`` continua resolvida até alguém investigar.

        O tamanho cresce um dia por dia resolvido: três anos jogando todo dia são
        ~1.100 datas, ~13 KB na resposta. Medido o custo, ficou a lista inteira:
        qualquer recorte faria a contagem do Perfil depender de um número a mais
        para ficar certa."""
        resultado = await self.sessao.execute(
            text(
                """
                SELECT DISTINCT d.dt_dia
                  FROM desafio_dia.vw003_resolucao r
                  JOIN desafio_dia.vw001_desafio_dia d
                    ON d.id_desafio_dia = r.id_desafio_dia
                 WHERE r.id_usuario = :id
                 ORDER BY d.dt_dia
                """
            ),
            {"id": id_usuario},
        )
        # O Postgres devolve `date`; o SQLite dos testes devolve o texto que foi
        # gravado. `isoformat()` e `str` dão o mesmo `AAAA-MM-DD` nos dois.
        return [
            linha[0].isoformat() if isinstance(linha[0], date) else str(linha[0])
            for linha in resultado.all()
        ]

    async def obter_progressao(self, id_usuario: str) -> dict[str, Any]:
        """Progressão atual (com nu_nivel/co_patente calculados pela VIEW) +
        a lista de conquistas. É o que o app PUXA para reconciliar o banco local
        (convergência multi-dispositivo). Se o usuário ainda não tem linha,
        devolve zeros (mas ainda lê as conquistas, que podem existir sem linha).

        A **chama** é recomputada aqui de forma autoritativa (ver
        [recalcular_chama]) para todo mundo se auto-corrigir na próxima leitura —
        inclusive retroativamente."""
        conquistas = await self._conquistas_de(id_usuario)
        # O detalhe por jogo é derivado do LOG, e o log existe mesmo quando a
        # linha de progressão ainda não existe (partida de desafio com a
        # resolução na fila, por exemplo). Por isso ele é lido aqui, antes do
        # desvio de "usuário sem linha", e vai nas duas saídas.
        por_jogo = await self.vitorias_por_jogo(id_usuario)
        # As partidas terminadas por jogo, também do log: quem só joga a dois ou só
        # o desafio não tem linha de progressão, e já conhece o jogo.
        terminadas = await self.partidas_terminadas_por_jogo(id_usuario)
        # Os dias com desafio resolvido, pelo mesmo motivo: a resolução existe
        # mesmo para quem nunca pontuou numa partida (quem só joga o desafio).
        dias_desafio = await self.dias_com_desafio_resolvido(id_usuario)
        resultado = await self.sessao.execute(
            text(
                "SELECT * FROM progressao.vw001_progressao_usuario "
                "WHERE id_usuario = :id"
            ),
            {"id": id_usuario},
        )
        linha = resultado.mappings().first()
        if linha is None:
            return {
                "nu_xp_total": 0,
                "nu_partidas": 0,
                "nu_vitorias": 0,
                "nu_derrotas": 0,
                "nu_empates": 0,
                "nu_sequencia_atual": 0,
                "dt_ultimo_dia_jogado": None,
                # Sem linha de progressão = sem partida que pontua = zero dias.
                "nu_dias_jogados": 0,
                "vitorias_por_jogo": por_jogo,
                "dias_desafio_resolvido": dias_desafio,
                "partidas_terminadas_por_jogo": terminadas,
                "nu_nivel": 1,
                "co_patente": "aprendiz",
                "conquistas": conquistas,
            }
        saida = dict(linha)
        saida["conquistas"] = conquistas
        # Chama autoritativa (recomputa dos dias LOCAIS de jogo e sobrescreve).
        # A `saida` foi lida da VIEW ANTES do update, então refletimos aqui os
        # valores novos. Só sobrescreve quando há histórico (ultimo != None).
        seq, ultimo, total_dias = await self.recalcular_chama(id_usuario)
        # `nu_dias_jogados` é campo ADITIVO (2026-08-13): apps antigos em campo o
        # ignoram, como manda a diretriz de versionamento da API. Vai sempre —
        # inclusive zero — para o app não ter de distinguir "ausente" de "zero".
        saida["nu_dias_jogados"] = total_dias
        # `vitorias_por_jogo` é campo ADITIVO (30/09/2026, T098), pelo mesmo
        # contrato: app antigo em campo ignora o que não conhece, e app novo
        # falando com servidor antigo lê a AUSÊNCIA como "não sei" - nunca como
        # "zero em tudo". Vai sempre, inclusive vazio.
        saida["vitorias_por_jogo"] = por_jogo
        # `dias_desafio_resolvido` é campo ADITIVO (05/10/2026), pelo mesmo
        # contrato: app antigo ignora, e app novo lê a AUSÊNCIA como "não sei" -
        # nunca como "nenhum dia". Vai sempre, inclusive vazio.
        saida["dias_desafio_resolvido"] = dias_desafio
        # `partidas_terminadas_por_jogo` é campo ADITIVO (22/12/2026, spec 015), pelo
        # mesmo contrato: app antigo ignora, e app novo lê a AUSÊNCIA como "não sei".
        # Vai sempre, inclusive vazio.
        saida["partidas_terminadas_por_jogo"] = terminadas
        if ultimo is not None:
            saida["nu_sequencia_atual"] = seq
            saida["dt_ultimo_dia_jogado"] = ultimo
        return saida

    async def _conquistas_de(self, id_usuario: str) -> list[str]:
        """Ids das conquistas do usuário (ordenados, para resposta estável)."""
        resultado = await self.sessao.execute(
            text(
                "SELECT co_conquista FROM progressao.tb002_conquista_usuario "
                "WHERE id_usuario = :id ORDER BY co_conquista"
            ),
            {"id": id_usuario},
        )
        return [r[0] for r in resultado]
