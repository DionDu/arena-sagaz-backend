"""Ponto de entrada do job em batch — o que `python -m job` executa (T049c).

═══════════════════════════════════════════════════════════════════════════
A SEQUENCIA, E POR QUE ELA E ESTA
═══════════════════════════════════════════════════════════════════════════

    1. expirar partidas paradas  →  fecha o que o aplicativo nunca fechou (T046)
    2. gravar o perfil e o motor →  ⛔ **antes de tudo**: a `fk001_perfil` e a
                                    `fk002_motor` recusam o primeiro desafio
                                    sem eles
    3. descobrir os dias a cobrir → a folga de 7 a 30 dias (T038)
    4. por dia descoberto:
         gerar N candidatos  →  provar que a partida termina  →  medir a
         regua  →  escolher o que cai na BANDA  →  gravar
         (e, se nao der para gerar, **reprisar**)
    5. auditar as resolucoes pendentes (T043a)

⚠️ **A auditoria vem por ultimo de proposito.** Ela e a rotina mais cara e a
unica que pode ser adiada sem custo: uma resolucao auditada amanha continua
valendo hoje (⛔ vale o aplicativo — RF-DES-032). Gerar, nao: um dia descoberto
e um dia sem produto.

═══════════════════════════════════════════════════════════════════════════
⚠️ A CONVENCAO DE SAIDA — E POR QUE "TERMINOU BEM" NAO BASTA
═══════════════════════════════════════════════════════════════════════════

    0  →  fez
    1  →  fez, e algo QUEBROU (dia descoberto, resolucao divergente)
    2  →  nem comecou (sem `DATABASE_URL`, banco fora, perfil nao gravou)

⛔ **Calibracao fora da banda NAO e quebra**, e nao sai com 1 — ela e observacao
para a curadoria. ⚠️ Desde 02/10/2026 o desafio fora da banda **vai ao ar
pre-aprovado** (§8zk), e o painel o marca para o dono olhar. Medido em 10/09/2026:
seis dos sete dias de uma execucao saudavel ficavam fora da banda, e o painel
ficaria vermelho todo dia. Sinal que dispara sempre e sinal que ninguem le.

⛔ **Um job que "termina bem" sem gerar nada e indistinguivel, no painel do
Railway, de um job que funcionou** — e a fila de desafios secaria em silencio ate
alguem abrir o aplicativo e ver o dia vazio. E por isso que **dia descoberto sai
com 1**, mesmo que tudo o mais tenha corrido.

⚠️ **`2` e reservado ao que aconteceu ANTES do trabalho.** Um estouro no meio do
quarto dia, com tres ja publicados, nao e "nem comecou": ele vira dia descoberto,
o log diz qual foi o erro, e o codigo e 1. Confundir os dois faria alguem
reiniciar o job achando que nada tinha sido gravado.

═══════════════════════════════════════════════════════════════════════════
⚠️ O QUE ESTE ARQUIVO NAO FAZ
═══════════════════════════════════════════════════════════════════════════

⚠️ **Tudo o que ele grava nasce `aprovado`, desde 02/10/2026** (decisao do dono,
`DECISOES-do-dono.md` §8zk do app). A curadoria virou revisao a posteriori: o
dono descarta no painel o que achar ruim, o dia vira buraco, e a execucao
seguinte tapa primeiro o buraco mais proximo — com a alternancia de jogo,
modalidade e personagem garantida por `job/vizinhanca.py`.
⛔ **Nao fala HTTP.** Sem porta, sem rota, sem `healthcheckPath` — a conversa com
a API acontece pelo Postgres (RF-DES-011a).
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
import traceback
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Optional, Sequence

from . import adocao as adocao_mod
from . import alvo_observado as alvo_mod
from . import auditoria as auditoria_mod
from . import compactar_fila as compactar_mod
from . import editorial as editorial_mod
from . import estado_terminal as terminal_mod
from . import expirar_partidas as expiracao_mod
from . import gerador as gerador_mod
from . import gravacao as gravacao_mod
from . import medidas_de_saida as medidas_mod
from . import motor as motor_mod
from . import perfil as perfil_mod
from . import posicao_inicial as posicao_mod
from . import regua as regua_mod
from . import reprise as reprise_mod
from . import sequencia_de_tipos as sequencia_mod
from . import tipos_de_desafio as tipos_mod
from .banco import BancoNaoConfigurado, abrir_sessao
from .repositorio import RepositorioDoJob

#: As tres saidas possiveis do processo.
CODIGO_FEZ = 0
CODIGO_DIVERGIU = 1
CODIGO_NEM_COMECOU = 2

#: O teto de lances, quando o tipo nao pede outro.
#:
#: ⚠️ **Desde 10/09/2026 ele e POR TIPO**, e mora no editorial: os dois tipos de
#: Pontinhos falharam na primeira execucao real por motivos opostos, e um numero
#: global nao servia para os dois. Ver o comentario de
#: `editorial.MAXIMO_DE_MEIOS_LANCES_PADRAO`.
MAXIMO_DE_MEIOS_LANCES = editorial_mod.MAXIMO_DE_MEIOS_LANCES_PADRAO

#: Quanto tempo se supoe que leva cada lance do gabarito, em milissegundos.
#:
#: ⚠️ **E o numero que reproduz o exemplo do `data-model.md`.** La, o desafio de
#: `nu_lances_solucao = 5` tem `nu_tempo_piso_ms = 10000` e
#: `nu_tempo_teto_ms = 60000` — e 10000/5 = 2000, com o teto saindo da folga de
#: 6x que `medidas_de_saida.regua_de_tempo` aplica.
#:
#: ⚠️ **Era 6000 ate 04/10/2026** (`DECISOES-do-dono.md` §8zs). O
#: `nu_lances_solucao` conta os lances **dos dois lados** (o da pessoa e o da
#: CPU), entao 6 s por lance davam ~12 s a cada jogada da pessoa antes de a
#: parcela comecar a cair: nas 6 resolucoes do `des` o piso foi de 60 a 78 s, e
#: as resolucoes levaram de 14 a 30 s (so uma passou do piso). A parcela de tempo
#: saia cheia para quase todos, e nao separava ninguem.
#:
#: ⚠️ **O piso e o tempo do GABARITO jogado direto**, e nao o tempo esperado de
#: quem resolve: ninguem resolve mais rapido que a propria solucao.
MILISSEGUNDOS_POR_LANCE_DO_GABARITO = 2_000

#: Quantos dias para tras e para frente o rodizio olha.
#:
#: ⚠️ **Os dois lados**, e o lado de frente e o que se esquece: a fila cobre ate
#: 30 dias a frente, e ignorar o que ja esta agendado publicaria o mesmo tipo duas
#: vezes na mesma semana.
JANELA_DO_RODIZIO_EM_DIAS = 30

#: Quantos candidatos gerar por dia, antes de escolher, num jogo sem numero proprio.
#:
#: ⚠️ **O numero mora no gerador desde 21/11/2026** (`gerador.candidatos_por_dia`,
#: com o xadrez em doze): a medicao do editorial precisa do MESMO numero do job, e
#: um segundo lugar com ele seria o primeiro a envelhecer calado. Este nome fica
#: como o padrao, para quem o lia daqui.
CANDIDATOS_POR_DIA = gerador_mod.CANDIDATOS_POR_DIA_PADRAO

#: Quantos dias de historico alimentam o alvo movel da regua.
#:
#: ⚠️ **Trinta dias, e nao "tudo"**: a dificuldade percebida muda com quem esta
#: jogando, e uma media de um ano atras descreveria outra base de jogadores.
JANELA_DA_TAXA_OBSERVADA_EM_DIAS = 30

#: A variavel de ambiente que estica a fila numa execucao avulsa.
#:
#: ⚠️ **Existe para o dono rodar o job na maquina dele** (16/09/2026): *"eventualmente
#: eu posso economizar dinheiro e roda-los na minha maquina. (...) eu deixo minha
#: maquina ligada rodando os desafios dos proximos 14 dias, por exemplo"*.
#:
#: ⛔ **Variavel de ambiente, e nao argumento de linha de comando**, porque o
#: `CMD` do `Dockerfile.job` e `["python", "-m", "job"]` e nao passa argumento
#: nenhum. Um `sys.argv` daria duas formas de configurar a mesma coisa, e a do
#: Railway ficaria sendo a que ninguem testa.
#:
#: ⚠️ Ausente ou invalida, vale `gravacao.DIAS_MINIMOS` — que e o que o cron faz
#: hoje e continua fazendo.
ENV_DIAS_A_COBRIR = "DESAFIO_DIAS_A_COBRIR"


def dias_a_cobrir_configurados() -> Optional[int]:
    """Quantos dias esta execucao deve cobrir, se alguem pediu por ambiente.

    Returns:
        O numero pedido, ou `None` para usar a folga padrao.

    ⚠️ **Valor invalido nao derruba o job: avisa e segue com o padrao.** Um job
    que nao roda por causa de um "14 " com espaco deixaria o dia descoberto, que e
    o unico defeito deste job que a pessoa ve na tela — e o estrago do valor
    ignorado e uma fila mais curta, que a proxima execucao completa.
    """
    bruto = os.environ.get(ENV_DIAS_A_COBRIR, "").strip()
    if not bruto:
        return None
    try:
        quantos = int(bruto)
    except ValueError:
        print(
            f"⚠️ [job] {ENV_DIAS_A_COBRIR}={bruto!r} nao e um numero — usando a "
            "folga padrao.",
            file=sys.stderr,
        )
        return None
    # ⚠️ **O piso e o `DIAS_MINIMOS`, e nao 1**: `conferir_plano` recusa plano
    # mais curto que a folga, e um "3" aqui derrubaria a execucao. Ate
    # 02/10/2026 isso ficava escondido, porque o plano ignorava este numero e
    # recalculava 7 dias (ver `montar_plano`).
    if quantos < gravacao_mod.DIAS_MINIMOS or quantos > gravacao_mod.DIAS_MAXIMOS:
        print(
            f"⚠️ [job] {ENV_DIAS_A_COBRIR}={quantos} fora de "
            f"{gravacao_mod.DIAS_MINIMOS}..{gravacao_mod.DIAS_MAXIMOS} — usando "
            "a folga padrao.",
            file=sys.stderr,
        )
        return None
    return quantos


# ═══════════════════════════════════════════════════════════════════════════
# O relatorio da execucao
# ═══════════════════════════════════════════════════════════════════════════


@dataclass
class Relatorio:
    """O que esta execucao fez — e o que ela **nao** conseguiu fazer.

    ⚠️ **Os numeros sao separados de proposito.** *"Cobri 7 dias"* nao distingue
    "a fila ja estava cheia" de "gerei sete desafios", e as duas situacoes pedem
    reacoes opostas de quem le o log.
    """

    perfis_novos: int = 0

    #: Quantas linhas de `tb904_motor` nasceram nesta execucao (T049e).
    #:
    #: ⚠️ **Zero e o caso comum**: a versao do motor so muda quando o espelho do
    #: laboratorio muda. Um numero diferente de zero e informacao de primeira
    #: ordem — quer dizer que este job mediu com um motor que nunca tinha medido,
    #: e que as taxas de hoje nao se comparam com as de ontem.
    motores_novos: int = 0

    #: Versoes de motor que ja estao em desafios publicados e **nao existem na
    #: dimensao** — `["damas/damas-py-2f8e15cd"]`.
    #:
    #: ⚠️ **Em 29/09/2026 (T095) o exemplo acima deixou de ser hipotetico**: o
    #: prefixo passou de `-py-` a `-dart-`, e todo desafio publicado ANTES daquele
    #: dia carrega a forma antiga. Eles ⛔ sao orfaos — a linha de dimensao de cada
    #: um foi gravada quando ele era vigente, e ⛔ some. Aparecer aqui continua
    #: significando o que sempre significou: alguem publicou com um motor que
    #: nunca foi declarado.
    #:
    #: ⛔ **Nao entra no `codigo_de_saida`**, e a razao e a mesma de
    #: `fora_da_banda`: e uma pendencia herdada da migracao `0022`, que nao
    #: quebra a execucao de hoje. O que ela faz e adiantar uma falha que so
    #: apareceria numa **reprise**, e no pior dia possivel.
    motores_orfaos: list[str] = field(default_factory=list)
    partidas_expiradas: int = 0
    dias_no_plano: int = 0
    ja_publicados: int = 0
    gerados: int = 0
    reprisados: int = 0

    #: Os desafios ja aprovados que DESCERAM para um buraco (T049k).
    #:
    #: ⚠️ **Cada linha aqui e uma geracao que nao precisou acontecer**, e por
    #: isso ela e informacao de custo, e nao so de operacao: um dia gerado custa
    #: minutos de Railway (1.024 s num unico `damas_sobreviver`, em 16/09/2026) e
    #: uma compactacao custa um `UPDATE`.
    remanejados: list[str] = field(default_factory=list)
    descartados: list[str] = field(default_factory=list)
    fora_da_banda: list[str] = field(default_factory=list)
    #: Candidatos recusados por **ja terem sido publicados** (T049i).
    #:
    #: ⛔ **A recusa nao pode sair calada.** Sem esta contagem, o dia em que os
    #: moldes se esgotarem pareceria um dia sem sorte: o log diria "sem
    #: candidato" e a reprise entraria, e ninguem saberia que a causa foi o
    #: acervo ter acabado, e nao o jogo ter ficado dificil.
    repetidos: list[str] = field(default_factory=list)
    nao_cobertos: list[str] = field(default_factory=list)

    #: A sequencia pedida (`--sequencia`/`--jogo`, 27/10/2026): o que saiu em
    #: cada dia (`["2026-10-28: quatro_figura[figura=z]"]`) e o que falhou, com
    #: o motivo. ⚠️ Pedido que falhou NAO e dia descoberto: o dia passa ao
    #: proximo pedido. Mas ele sai com 1 (`codigo_de_saida`), porque quem pediu
    #: aquele tipo precisa saber que ele nao veio.
    sequencia_gerada: list[str] = field(default_factory=list)
    sequencia_falhou: list[str] = field(default_factory=list)
    #: Os pedidos que nem chegaram a ser tentados porque os dias do plano
    #: acabaram antes da lista.
    sequencia_sobrou: list[str] = field(default_factory=list)

    #: A adoção lida nesta execução, uma linha por jogo novo (T120):
    #: `["quatro (>= 1.4.0): 312 de 780 aparelhos -> 1 dia em 4"]`.
    #:
    #: ⚠️ **É o que permite refazer a escolha do jogo de um dia.** A faixa muda
    #: conforme a versão se espalha, e um dia gerado na semana passada saiu com a
    #: faixa daquela semana; sem esta linha no log, ninguém saberia dizer por que o
    #: Quatro caiu (ou não caiu) naquele dia.
    adocao: list[str] = field(default_factory=list)

    #: Quanto durou cada dia gerado, em segundos: `{"2026-09-18": 184.2}`.
    #:
    #: ⚠️ **O tempo e informacao de OPERACAO, e ate 12/09/2026 ele nao existia
    #: em lugar nenhum.** O painel do Railway mostra quanto o *container* viveu,
    #: que e outra coisa: em 12/09 o job fez o trabalho em 3 segundos e o
    #: container so parou 10 h depois — e sem este numero nao ha como separar
    #: "o job demorou" de "o processo nao morreu".
    #:
    #: ⚠️ E o custo do Railway e por tempo de execucao, entao esta e a linha que
    #: diz quanto uma variante nova custa por dia — antes de ela estar no ar.
    segundos_por_dia: dict[str, float] = field(default_factory=dict)
    auditoria: dict[str, int] = field(
        default_factory=lambda: {"conferem": 0, "divergentes": 0, "impossiveis": 0}
    )

    @property
    def codigo_de_saida(self) -> int:
        """`0` fez · `1` fez e algo divergiu.

        ⛔ **Dia descoberto sai com 1 mesmo que tudo o mais tenha corrido.** Um
        buraco na fila e o unico defeito deste job que o aplicativo mostra a
        pessoa, e ele precisa acender uma luz no painel.

        ⚠️ **`impossiveis` tambem conta.** Uma resolucao que a auditoria nao
        consegue reproduzir e sintoma de **desafio publicado quebrado**, e nao de
        alguem trapaceando — e ele continua no ar enquanto ninguem olhar.
        """
        if self.nao_cobertos:
            return CODIGO_DIVERGIU
        # A sequencia pedida que nao veio inteira tambem acende a luz.
        if self.sequencia_falhou or self.sequencia_sobrou:
            return CODIGO_DIVERGIU
        # ⛔ **`fora_da_banda` NAO entra aqui, e isso foi medido.** Ate 10/09/2026
        # ele saia com 1, e a primeira execucao completa mostrou o preco: **seis
        # dos sete dias** ficaram fora da banda numa execucao perfeitamente
        # saudavel. O painel do Railway ficaria vermelho todo dia.
        #
        # ⚠️ **Sinal que dispara sempre e sinal que ninguem le** — a mesma licao
        # que o projeto ja registrou sobre o `--reporter compact`: um portao que
        # acusa regressao inexistente e pior que nenhum, porque ensina a
        # ignora-lo. E o dia em que houver um buraco de verdade na fila, o
        # vermelho nao vai significar nada.
        #
        # ⚠️ **E os dois casos nao tem o mesmo peso:** dia descoberto e o app
        # mostrando dia vazio — quebra de produto. Fora da banda e um desafio
        # mais facil (ou mais dificil) que o alvo, que vai ao ar pre-aprovado
        # desde 02/10/2026 e fica a um descarte do dono de sair. E observacao,
        # nao quebra.
        #
        # ⚠️ Ele continua gritando no log e no resumo: adiar a decisao de
        # calibracao (decisao do dono, 10/09/2026 — so da para julgar jogando) e
        # diferente de esconder o numero.
        if self.auditoria.get("divergentes", 0) or self.auditoria.get("impossiveis", 0):
            return CODIGO_DIVERGIU
        return CODIGO_FEZ

    def resumo(self) -> str:
        """A linha de log da execucao, para o painel do Railway."""
        linhas = [
            f"[job] perfil: {self.perfis_novos} linha(s) nova(s)",
            f"[job] motor: {self.motores_novos} linha(s) nova(s)",
            f"[job] expiracao: {self.partidas_expiradas} partida(s) fechada(s)",
            f"[job] fila: {self.dias_no_plano} dia(s) no plano, "
            f"{self.ja_publicados} ja publicado(s), {self.gerados} gerado(s), "
            f"{self.reprisados} reprisado(s), "
            f"{len(self.remanejados)} remanejado(s)",
            f"[job] auditoria: {self.auditoria}",
        ]
        # ⚠️ **O total vem primeiro e o detalhe depois**: quem le o painel do
        # Railway quer saber "demorou?" antes de "onde?".
        if self.segundos_por_dia:
            total = sum(self.segundos_por_dia.values())
            detalhe = " · ".join(
                f"{dia} {seg:.0f}s" for dia, seg in sorted(self.segundos_por_dia.items())
            )
            linhas.append(f"[job] tempo: {total:.0f}s em {len(self.segundos_por_dia)} dia(s) — {detalhe}")
        for linha in self.adocao:
            # A adocao entra no resumo do fim tambem: e a linha que explica por
            # que um jogo novo apareceu (ou nao) nos dias desta execucao.
            linhas.append(f"[job] adocao: {linha}")
        if self.remanejados:
            # ⚠️ **Nomeia o que andou, e nao so quantos.** Uma linha "2
            # remanejados" nao permite conferir nada depois; com o tipo e as duas
            # datas, o dono confere a fila no painel sem abrir o banco.
            linhas.append(f"[job] remanejados: {self.remanejados}")
        if self.descartados:
            linhas.append(f"[job] descartes: {self.descartados}")
        if self.motores_orfaos:
            linhas.append(
                f"⚠️ [job] MOTOR FORA DA DIMENSAO: {self.motores_orfaos}. Sao "
                "versoes que ja carimbam desafios publicados e nao tem linha em "
                "`tb904_motor` (desafios anteriores a migracao 0022). ⛔ Uma "
                "REPRISE de um deles falha na `fk002_motor` — e a reprise so "
                "acontece no dia em que a fila de aprovados secou."
            )
        if self.repetidos:
            linhas.append(
                f"⚠️ [job] JA PUBLICADOS ANTES: {self.repetidos}. Recusados por "
                "repeticao (T049i). Se isto virar rotina, o acervo de posicoes "
                "daquele tipo esta se esgotando — e nao e falta de sorte."
            )
        if self.fora_da_banda:
            linhas.append(
                f"⚠️ [job] FORA DA BANDA: {self.fora_da_banda}. Publicados "
                "PRE-APROVADOS — confira no painel, e descarte o que nao servir."
            )
        if self.nao_cobertos:
            linhas.append(
                f"⛔ [job] DIAS SEM DESAFIO: {self.nao_cobertos}. A fila tem "
                "buraco, e o aplicativo vai mostrar dia vazio."
            )
        if self.sequencia_gerada:
            linhas.append(f"[job] sequencia gerada: {self.sequencia_gerada}")
        if self.sequencia_falhou:
            linhas.append(
                f"⛔ [job] SEQUENCIA - pedidos que NAO sairam: {self.sequencia_falhou}. "
                "O dia de cada um passou ao pedido seguinte."
            )
        if self.sequencia_sobrou:
            linhas.append(
                f"⛔ [job] SEQUENCIA - pedidos sem dia livre no plano: "
                f"{self.sequencia_sobrou}. Peca mais dias (--dias) ou esvazie o "
                "calendario."
            )
        return "\n".join(linhas)


# ═══════════════════════════════════════════════════════════════════════════
# Cobrir um dia
# ═══════════════════════════════════════════════════════════════════════════


async def ler_frequencias(
    repositorio: RepositorioDoJob,
    *,
    dt_hoje: date,
    relatorio: Relatorio,
) -> dict[str, adocao_mod.Frequencia]:
    """A faixa de adocao de cada jogo de `gerador.JOGOS_EM_ADOCAO` (T120, R-23).

    Le a amostra uma vez (`log.vw004_aparelho_dia`, os 7 dias fechados antes de
    hoje), mede a adocao da versao minima de cada jogo novo e escreve uma linha
    por jogo no log e no [Relatorio].

    ⚠️ Um jogo sem publicacao no ar (o gamao antes da T052) fica em "nao
    aparece", com a linha dele no log: nao ha tipo a gerar, e isso nao e uma
    leitura falhando (`gerador.tem_publicacao_no_ar`).

    ⚠️ **Uma falha aqui NAO e engolida.** Ela sobe como as outras leituras do
    comeco da execucao (perfil, motor, taxa): a tabela existe desde a `0036`, e
    uma leitura quebrada que virasse "adocao zero" calada tiraria o jogo novo do
    ar para sempre, sem ninguem saber por que.
    """
    if not gerador_mod.JOGOS_EM_ADOCAO:
        return {}
    dt_inicio, dt_fim = adocao_mod.janela_da_adocao(dt_hoje)
    avistamentos = await repositorio.avistamentos_da_adocao(
        dt_inicio=dt_inicio, dt_fim=dt_fim
    )
    frequencias: dict[str, adocao_mod.Frequencia] = {}
    for co_jogo in gerador_mod.JOGOS_EM_ADOCAO:
        if not gerador_mod.tem_publicacao_no_ar(co_jogo):
            # ⚠️ Não é uma leitura falhando (essas sobem): é um jogo que entrou
            # na adoção antes do editorial dele (T908 da spec 014). Sem tipo
            # publicável não há o que gerar, e ele fica fora do ar, dito no log.
            frequencias[co_jogo] = adocao_mod.NAO_APARECE
            linha = f"{co_jogo}: sem publicacao no ar -> {adocao_mod.NAO_APARECE.descrever()}"
            relatorio.adocao.append(linha)
            print(f"[job] adocao de {linha}")
            continue
        versao_minima = gerador_mod.versao_minima_do_jogo(co_jogo)
        adocao = adocao_mod.medir_adocao(avistamentos, versao_minima)
        frequencia = adocao_mod.frequencia_do_jogo_novo(adocao)
        frequencias[co_jogo] = frequencia
        # O numero com o denominador, e a consequencia na fila: "312 de 780
        # aparelhos (40,0%) -> 1 dia em 4". A porcentagem sai de uma conta so
        # para exibir; quem decide a faixa e a fracao exata.
        porcento = float(adocao.fracao) * 100
        linha = (
            f"{co_jogo} (>= {versao_minima}): {adocao.adotaram} de "
            f"{adocao.aparelhos} aparelhos ({porcento:.1f}%) entre {dt_inicio} e "
            f"{dt_fim} -> {frequencia.descrever()}"
        )
        relatorio.adocao.append(linha)
        print(f"[job] adocao de {linha}")
    return frequencias


async def cobrir_um_dia(
    sessao: Any,
    repositorio: RepositorioDoJob,
    *,
    dt_dia: date,
    relatorio: Relatorio,
    gerar: Callable[..., Sequence[Any]] = gerador_mod.gerar_candidatos,
    bancada_de: Callable[[Any], Any] = gerador_mod.bancada,
    nu_execucoes_da_regua: int = regua_mod.EXECUCOES_PADRAO,
    alvo: Optional[alvo_mod.Alvo] = None,
    frequencias: Optional[dict[str, adocao_mod.Frequencia]] = None,
    pedido: Optional[sequencia_mod.PedidoDoDia] = None,
) -> Optional[str]:
    """Gera, mede e grava o desafio de um dia. Ou reprisa, se nao der.

    Args:
        sessao: a sessao do banco.
        repositorio: a camada de escrita.
        dt_dia: o dia a cobrir.
        relatorio: acumula o que aconteceu.
        gerar: a funcao de geracao. ⚠️ **Entra por parametro** para o teste poder
            exercitar o encadeamento sem rodar motor nenhum — a geracao de um
            candidato de damas leva ~30 segundos, e a suite inteira nao pode
            depender disso.
        bancada_de: como montar as pecas de medicao. ⚠️ **Pelo mesmo motivo**:
            com a bancada de verdade, medir a regua roda a CNN do Pontinhos tres
            vezes por execucao. O teste do ENCADEAMENTO nao pode custar isso — e
            quem prova que a bancada de verdade funciona e a T034, com geracao
            real.
        nu_execucoes_da_regua: quantas vezes cada mascote tenta.
        frequencias: a faixa de adoção de cada jogo novo, lida UMA vez por
            `executar` (`ler_frequencias`). `None` = nenhum jogo novo, que é o
            rodízio de antes da T120.
        pedido: o que a SEQUENCIA pediu para este dia (`job/sequencia_de_tipos.py`,
            27/10/2026). Com ele, o tipo, a variante e o personagem saem do
            pedido, e nao da data. ⚠️ **E o dia que nao sair NAO e reprisado**:
            quem pediu uma sequencia quer aqueles tipos, e uma reprise no lugar
            tomaria o dia do proximo item. Quem decide o que fazer com a falha e
            `executar` (o proximo pedido tenta o mesmo dia).

    Returns:
        `None` quando o dia foi coberto; o motivo, quando nao foi.

    ⚠️ **A `tipos_recentes` e lida UMA VEZ e usada nas DUAS chamadas** —
    `escolher_tipo` aqui e `gerar_candidatos` la dentro. As duas sao funcoes puras
    da data, mas discordariam se a lista mudasse entre elas, e o desafio sairia
    gravado com os parametros de um tipo e a linha de chegada de outro. ⛔ Nada
    acusaria: as duas linhas seriam validas.
    """
    # ⚠️ Sem alvo declarado vale o FIXO (70-80%) — a mesma resposta que
    # `alvo_para_a_regua` da enquanto nao ha volume de resolucoes reais.
    alvo = alvo or alvo_mod.alvo_para_a_regua()

    # ── A VIZINHANCA: o que ontem e amanha ja usam (02/10/2026) ────────────
    #
    # ⚠️ **Lida UMA vez e passada as duas escolhas** — a do jogo aqui e a do
    # personagem/modalidade dentro de `gerar`. Pela mesma razao da nota acima:
    # se cada lado lesse a fila por conta propria, os dois poderiam discordar.
    #
    # ⚠️ E ela importa so quando o dia e um buraco **no meio** da fila: no fim
    # da fila nao ha vizinho a frente, e o rodizio pela data decide sozinho.
    vizinhos = await repositorio.vizinhanca(dt_dia)
    if pedido is not None:
        # ⚠️ A sequencia escolheu o tipo: o jogo e o dele.
        co_jogo = tipos_mod.receita_de(pedido.co_tipo).co_jogo
    else:
        co_jogo = gerador_mod.escolher_jogo(
            dt_dia, evitar=vizinhos.jogos, frequencias=frequencias
        )
    janela = timedelta(days=JANELA_DO_RODIZIO_EM_DIAS)
    recentes = await repositorio.tipos_recentes(
        co_jogo=co_jogo, dt_inicio=dt_dia - janela, dt_fim=dt_dia + janela
    )

    # ── O TIPO EM DESTAQUE: metade dos dias do jogo (DECISOES §8zzzu) ───────
    #
    # ⚠️ **Lido so quando o jogo TEM destaque no ar**: nos outros jogos as
    # consultas nao rodam, e a execucao deles fica exatamente como era (os
    # testes que leem `executadas` por posicao continuam medindo o mesmo).
    # ⚠️ E, como a `tipos_recentes`, lido UMA vez e passado as tres escolhas que
    # dependem dele: o tipo aqui, o tipo de novo dentro de `gerar`, e a variante.
    tipo_em_destaque = gerador_mod.TIPO_EM_DESTAQUE.get(co_jogo)
    destaque = None
    # ⚠️ Com um pedido, o destaque nao decide nada (o tipo ja veio escolhido), e
    # a consulta nem roda.
    if pedido is None and tipo_em_destaque in gerador_mod.tipos_do_jogo(co_jogo):
        destaque = await repositorio.vizinhos_do_destaque(
            co_jogo=co_jogo, co_tipo_em_destaque=tipo_em_destaque, dt_dia=dt_dia
        )

    if pedido is not None:
        co_tipo = pedido.co_tipo
    else:
        co_tipo = gerador_mod.escolher_tipo(
            co_jogo, dt_dia, tipos_recentes=recentes, destaque=destaque
        )

    # ── A VARIANTE DE PARAMETROS do dia (T049f) ─────────────────────────────
    #
    # ⚠️ **Prioridade do dono, 10/09/2026:** *"e muito importante que estes
    # parametros variem, senao os desafios viram pura repeticao"*. Ate 11/09 a
    # **posicao** variava e a **tarefa**, nao: todo `chegar_ao_placar` era "7
    # caixas".
    #
    # ⛔ **A conta mora em `gerador.escolher_variante`, junto dos dois digitos
    # irmaos do odometro** — e nao aqui. Espalhar os tres por arquivos diferentes
    # seria a receita para o quarto ficar em fase com um deles: o aviso sobre a
    # armadilha precisa estar ao lado de quem a repetiria.
    #
    # ⚠️ E `quantas_variantes` entra por parametro porque o gerador ⛔ **nao
    # conhece o editorial**: ele sabe montar candidatos, nao com que numeros eles
    # vao ao ar.
    variantes = editorial_mod.variantes_de(co_tipo)
    if pedido is not None:
        # ⚠️ A variante do PEDIDO (a primeira que casa com o filtro e com o
        # personagem), e nao a do odometro: ver `sequencia_de_tipos`.
        publicacao = sequencia_mod.variante_do_pedido(pedido)
        print(
            f"[job] {dt_dia}: sequencia pede {pedido.descrever()} "
            f"— {dict(publicacao.parametros)}"
        )
    else:
        nu_variante = gerador_mod.escolher_variante(
            co_jogo,
            dt_dia,
            quantas_variantes=len(variantes),
            # O destaque anda uma variante por aparicao (ver
            # `escolher_variante`); os outros tipos, pelo odometro da data.
            vezes_do_destaque=(
                destaque.vezes_publicado
                if destaque is not None and co_tipo == tipo_em_destaque
                else None
            ),
        )
        publicacao = variantes[nu_variante]
        if len(variantes) > 1:
            print(
                f"[job] {dt_dia}: {co_tipo} variante {nu_variante + 1}/{len(variantes)} "
                f"— {dict(publicacao.parametros)}"
            )

    # ⚠️ O personagem fixado pelo pedido entra como a UNICA possibilidade: o
    # `escolher_personagem` do gerador, com um nome so, devolve esse nome.
    personagens_possiveis = (
        (pedido.co_personagem,)
        if pedido is not None and pedido.co_personagem
        else publicacao.co_personagens
    )
    # ⚠️ O tipo forcado so vai ao `gerar` quando ha pedido: os dubles de teste do
    # rodizio de sempre nao conhecem o argumento, e nao precisam conhecer.
    extras_do_pedido = {"tipo_forcado": co_tipo} if pedido is not None else {}

    # ── ⛔ SOLTAR A CONEXAO ANTES DO TRECHO CARO (T049j) ────────────────────
    #
    # ⚠️ **No Postgres, a transacao comeca na PRIMEIRA consulta e so termina no
    # `commit`/`rollback`.** As leituras acima (`tipos_recentes`, e antes delas o
    # plano e a taxa) abriram uma; a geracao que vem a seguir leva **segundos a
    # minutos** e nao toca no banco. Sem esta linha, a sessao fica
    # `idle in transaction` esse tempo todo.
    #
    # ⛔ **Duas consequencias, e nenhuma delas da erro:**
    #
    #   · `dh_geracao` tem `DEFAULT now()`, e no Postgres `now()` e o instante em
    #     que a **transacao** comecou — nao o do `INSERT`. O painel mostraria
    #     "gerado em" minutos antes do que foi, e os sete dias de uma execucao
    #     sairiam com carimbos quase iguais;
    #   · uma sessao aberta segura o `xmin` e **impede o `VACUUM` de limpar**
    #     linhas mortas em todo o banco, nao so nestas tabelas. E, se o provedor
    #     tiver `idle_in_transaction_session_timeout`, ele **derruba a conexao no
    #     meio** — e ai o trabalho caro ja feito se perde.
    #
    # ⚠️ **`rollback` e nao `commit`, de proposito:** nada foi escrito desde o
    # ultimo `commit`, e o verbo diz isso. Um `commit` aqui gravaria, sem querer,
    # qualquer escrita que alguem viesse a acrescentar acima — e um `commit`
    # silencioso e pior que um `rollback` explicito.
    #
    # ⛔ **E por isso toda escrita anterior tem de se confirmar sozinha.** Ate
    # 02/10/2026 a compactacao da fila (`mover_o_dia`) nao confirmava, e era
    # este `rollback` que a desfazia - ver a docstring de `mover_o_dia`.
    #
    # ⚠️ A pergunta "ja foi publicado?" continua **nao sendo atomica** com o
    # `INSERT`, e nunca foi: entre as duas ha a geracao inteira. Este job roda uma
    # vez por dia, sozinho.
    await sessao.rollback()

    candidatos = gerar(
        dt_dia,
        parametros=publicacao.parametros,
        # ⚠️ **Mais de um, e e a banda que exige isso.** Com um candidato so, a
        # medicao da regua nao tem o que decidir: ou publica o que veio, ou deixa
        # o dia descoberto. Gerar tres da a chance de o proximo cair na banda;
        # o xadrez pede doze (`gerador.CANDIDATOS_POR_JOGO`).
        quantos=gerador_mod.candidatos_por_dia(co_jogo),
        tipos_recentes=recentes,
        # ⚠️ **Os dois botoes vem do TIPO**, e nao de uma constante global — ver
        # `editorial.MAXIMO_DE_MEIOS_LANCES_PADRAO`. Um numero so nao servia: um tipo
        # falhava por falta de horizonte, o outro por falta de tabuleiro.
        maximo_de_meios_lances=publicacao.nu_maximo_de_meios_lances,
        # ⛔ **O piso e o que impede o desafio de 10 segundos.** Sem ele o job
        # fica com o primeiro candidato que cabe na janela, que e sempre o mais
        # curto — ver `editorial.MINIMO_DE_MEIOS_LANCES_PADRAO`.
        minimo_de_meios_lances=publicacao.nu_minimo_de_meios_lances,
        lances_de_preparo=publicacao.nu_lances_de_preparo,
        # ⚠️ **Nem todo tipo cabe contra todo adversario** - ver o campo no
        # editorial. `None` mantem o rodizio dos quatro.
        personagens_possiveis=personagens_possiveis,
        # ⚠️ **O acervo da VARIANTE, quando ela tem um** (30/09/2026). `None`
        # herda o da receita - ver `editorial.Publicacao.moldes`.
        moldes=publicacao.moldes,
        # ⛔ **A MESMA vizinhanca que escolheu o jogo acima.**
        vizinhanca=vizinhos,
        # ⛔ **E a MESMA adocao** (T120): sem ela o gerador escolheria o jogo
        # do dia pelo rodizio antigo, e o tipo do Quatro escolhido aqui iria
        # para uma posicao do Pontinhos.
        frequencias=frequencias,
        # ⛔ **E o MESMO destaque** (§8zzzu): sem ele o gerador recusaria o dia
        # do Quatro (`escolher_tipo` exige a fila), e com outro valor escolheria
        # outro tipo que o daqui.
        destaque=destaque,
        **extras_do_pedido,
    )
    if not candidatos:
        if pedido is not None:
            # ⛔ Sem reprise na sequencia (ver a docstring).
            return f"{co_tipo}: sem candidato"
        return await _tentar_reprisar(
            sessao, dt_dia=dt_dia, relatorio=relatorio, porque=f"{co_tipo}: sem candidato"
        )

    co_versao_perfil = perfil_mod.versao_vigente()
    co_versao_motor = gerador_mod.versao_do_motor_de(candidatos[0].co_jogo)

    escolhido: Optional[tuple[Any, list[regua_mod.Medicao]]] = None
    reserva: Optional[tuple[float, Any, list[regua_mod.Medicao]]] = None

    # ⚠️ **A escada do gamão é outra** (T052 da spec 014, §8zzzz105): só a
    # Cacau (no teto dela) e o Tex (cumpre), lidas das faixas do contrato do
    # gamão, as mesmas que a calibração usou. Os outros jogos seguem com a do
    # alvo. Todos os candidatos de um dia são do mesmo jogo.
    if candidatos[0].co_jogo == "gamao":
        from job import gerador_gamao

        escada_do_dia = gerador_gamao.escada_do_gamao()
    else:
        escada_do_dia = alvo.escada

    for candidato in candidatos:
        # ── ⛔ JA FOI PUBLICADO? (T049i) ────────────────────────────────────
        #
        # ⚠️ **Primeiro de todos os passos, e o motivo e o preco.** Provar o
        # termino custa ate 200 lances e medir a regua custa `3 mascotes x 20
        # execucoes`; esta pergunta custa **um `SELECT` com `LIMIT 1`** numa
        # tabela que cresce uma linha por dia. Gastar a medicao inteira num
        # candidato que sera recusado no fim seria pagar o caro antes do barato.
        #
        # ⚠️ **Contra o historico inteiro** — ver `SQL_ASSINATURA_JA_PUBLICADA`.
        # `tipos_recentes` evita repetir o **tipo**; isto evita repetir o
        # **desafio**, que e outra coisa e ja escapou: a mesma FEN saiu duas
        # vezes em sete dias no `des`, com sementes diferentes.
        #
        # ⛔ **Recusar nao e "deixar o dia descoberto".** Sobram os outros
        # candidatos; e se nenhum servir, a reprise cobre o dia — e ela e
        # **copia com identificador proprio**, entao nao fere esta regra.
        id_anterior = await repositorio.assinatura_ja_publicada(
            co_tipo_desafio=candidato.receita.co_tipo_desafio,
            co_modalidade=candidato.co_modalidade,
            js_posicao_inicial=candidato.js_posicao_inicial,
            js_chegada=candidato.js_chegada,
        )
        if id_anterior is not None:
            relatorio.repetidos.append(
                f"{dt_dia}: {co_tipo} repetiria o desafio {id_anterior}"
            )
            print(
                f"⚠️ [job] {dt_dia}: candidato recusado — este desafio "
                f"({co_tipo}"
                + (f"/{candidato.co_modalidade}" if candidato.co_modalidade else "")
                + f") ja foi publicado como {id_anterior}. "
                "Um desafio vai ao ar uma vez so (T049i).",
                file=sys.stderr,
            )
            continue

        # ⛔ **E de novo aqui** (T049j): a leitura acima abriu transacao, e o que
        # vem a seguir — provar o termino (ate 200 lances) e medir a regua (3
        # mascotes x 20 execucoes) — e o trecho mais caro da execucao inteira,
        # sem uma unica consulta no meio.
        await sessao.rollback()

        # ⚠️ **A posicao publicada e conferida antes de virar linha.** E este
        # passo que faz `vez_de` e `placar` valerem alguma coisa; sem ele seriam
        # anotacao decorativa, e um desafio com a vez errada passaria pelo banco
        # e quebraria no aparelho de quem o jogasse.
        posicao_mod.conferir(
            candidato.co_formato_posicao,
            candidato.js_posicao_inicial,
            co_modalidade=candidato.co_modalidade or "brasileira",
        )

        # ── ⚠️ O GAMÃO JÁ CHEGA MEDIDO (T052 da spec 014) ──────────────────
        #
        # A régua dele é a da CALIBRAÇÃO, na sequência de dados publicada
        # (`Candidato.regua_da_calibracao`): a Cacau e a Pita repetindo-a, o Tex
        # cumprindo. ⛔ Medir de novo aqui, pela régua comum, mediria outra
        # coisa (sequências de dados que não são a do desafio). E a prova de
        # término não se aplica: a partida do desafio do gamão acaba ao cumprir
        # ou ao fim das J jogadas, e o gabarito já foi julgado pelo juiz.
        if candidato.regua_da_calibracao is not None:
            medicoes = [
                regua_mod.Medicao(
                    co_personagem=co_personagem,
                    nu_execucoes=nu_execucoes,
                    nu_resolveu=nu_resolveu,
                    co_versao_perfil=co_versao_perfil,
                    co_versao_motor=co_versao_motor,
                )
                for co_personagem, nu_execucoes, nu_resolveu in candidato.regua_da_calibracao
            ]
            distancia = regua_mod.distancia_da_escada(medicoes, escada=escada_do_dia)
            if distancia == 0.0:
                escolhido = (candidato, medicoes)
                break
            if reserva is None or distancia < reserva[0]:
                reserva = (distancia, candidato, medicoes)
            continue

        bancada = bancada_de(candidato)

        # ── A prova de que a partida chega ao fim (RF-DES-188) ──────────────
        #
        # ⚠️ **Vem ANTES da regua de proposito**: e a recusa mais barata (ate 200
        # lances a 0,5 s) e a mais dura (o candidato nao serve de jeito nenhum).
        # Medir a regua primeiro gastaria `3 mascotes x 20 execucoes` num
        # candidato que seria descartado logo depois.
        prova = terminal_mod.provar_termino(
            jogador=bancada.jogador,
            estado_inicial=bancada.estado_inicial,
            veredito_de=bancada.arbitro.veredito,
            nu_semente=candidato.nu_semente,
        )
        if not prova.tem_fim:
            # ⚠️ **Descartar por nao provar nao e provar que o jogo nao acaba**, e
            # o motivo diz isso. A distincao importa para quem investigar, meses
            # depois, uma fila que ficou curta.
            relatorio.descartados.append(f"{dt_dia}: {prova.de_descarte}")
            continue

        # ── A regua: os TRES mascotes que nao sao o adversario do dia ───────
        medicoes = regua_mod.medir_candidato(
            co_personagem_do_dia=candidato.co_personagem,
            # ⚠️ **E o jogo que decide se as 60 execucoes correm em paralelo**, e
            # nao um numero escolhido aqui: nas damas o trabalho pesado roda fora
            # do Python (um processo do motor por thread), no Pontinhos roda
            # dentro, num interpretador que ⛔ e seguro para threads. A regra mora
            # em `regua.PARALELISMO_POR_JOGO`, num lugar so.
            co_jogo=candidato.co_jogo,
            tentar=regua_mod.tentativa_com_motor(
                jogador=bancada.jogador,
                estado_inicial=bancada.estado_inicial,
                julgar=bancada.julgar,
                nu_semente=candidato.nu_semente,
                # ⚠️ **O MESMO teto da geracao.** Medir com um teto maior faria
                # os mascotes resolverem desafios que o gerador nao conseguiu
                # montar, e a taxa descreveria outra tarefa.
                maximo_de_meios_lances=publicacao.nu_maximo_de_meios_lances,
                # ⚠️ **Quem joga do outro lado e o adversario do DIA**, e nao o
                # mascote que esta sendo medido. Sem isto a regua media 'Cacau
                # contra Cacau', que e uma partida que ninguem joga.
                co_personagem_do_dia=candidato.co_personagem,
                # ⛔ **E quem resolve usa o solucionador do TIPO, quando ha um.**
                # Ate 16/09/2026 a regua chamava sempre o jogador comum, e a
                # `pontinhos_cadeia_longa` era gerada pelo arquiteto e medida
                # pelo Sagaz — 7% contra 43%, medido no proprio registro.
                solucionador=bancada.solucionador,
            ),
            co_versao_perfil=co_versao_perfil,
            co_versao_motor=co_versao_motor,
            nu_execucoes=nu_execucoes_da_regua,
        )

        # ── ⚠️ A BANDA: e aqui que a medicao vira DECISAO ───────────────────
        #
        # ⛔ Ate 10/09/2026 este passo nao existia: a regua era medida, gravada e
        # **ignorada**. `dentro_da_banda` e `alvo_para_a_regua` eram chamadas so
        # pelos proprios testes — codigo morto —, e a primeira execucao real
        # publicou um desafio que os tres mascotes resolveram **20 de 20**.
        #
        # ⛔ **E EM 16/09/2026 QUEM DECIDE PASSOU A SER A ESCADA**, por decisao do
        # dono: a media dos tres exigia que a **Cacau** cumprisse ~70% por
        # acidente, e so um objetivo quase inevitavel faz isso. Ver o bloco
        # `ESCADA_ALVO` em `job/regua.py`.
        #
        # ⚠️ **A prova de que as duas discordam no caso que importa:** o
        # `damas_sobreviver` de 21/09 foi o **unico** dia que a banda aprovou
        # (media 0,80) — e foi o que o dono mais reprovou no painel. Pela escada
        # ele erra os tres degraus de uma vez.
        distancia = regua_mod.distancia_da_escada(medicoes, escada=escada_do_dia)
        if distancia == 0.0:
            escolhido = (candidato, medicoes)
            break

        # ⚠️ Guarda o **menos pior** e continua. Sem isto, a unica resposta
        # possivel seria "nenhum serve", e o dia ficaria descoberto — que e o
        # unico defeito deste job que a pessoa ve na tela.
        if reserva is None or distancia < reserva[0]:
            reserva = (distancia, candidato, medicoes)

    if escolhido is None:
        if reserva is None:
            if pedido is not None:
                # ⛔ Sem reprise na sequencia (ver a docstring).
                return f"{co_tipo}: nenhum candidato chegou a estado terminal"
            return await _tentar_reprisar(
                sessao,
                dt_dia=dt_dia,
                relatorio=relatorio,
                porque="nenhum candidato chegou a estado terminal",
            )
        # ⚠️ **Publica o menos pior, e GRITA.** A alternativa seria deixar o dia
        # vazio, e ⛔ isso e pior: dia vazio e o unico defeito que a pessoa ve.
        # ⚠️ Desde 02/10/2026 o desafio nasce aprovado (§8zk), entao o menos
        # pior VAI AO AR a menos que o dono o descarte no painel. O que nao pode
        # e a calibracao escorregar **em silencio** — por isso a linha no log e
        # a lista `fora_da_banda` do relatorio.
        distancia, candidato, medicoes = reserva
        escolhido = (candidato, medicoes)
        # ⚠️ **`distancia` e o quanto FALTOU, e nao a taxa.** Ate 11/09/2026
        # esta linha dizia *"taxa media 0.10 fora da banda [0.70, 0.80]"*, o que
        # se le como um desafio duríssimo — quando o caso era o oposto: taxa 0.90,
        # dez pontos ACIMA do teto. ⛔ Um relatorio que troca o sinal do problema
        # e pior que um relatorio ausente: manda investigar o lado errado.
        # ⚠️ **A media continua no log, e nao decide mais nada.** Ela e a forma
        # mais curta de dizer a um humano quao dificil o dia ficou; ⛔ quem
        # explica o descarte e a escada, degrau a degrau — uma distancia media de
        # 0,15 pode ser um mascote muito fora ou tres pouco fora, e as duas pedem
        # reacoes opostas (tipo mal escolhido × calibracao).
        taxa_media = regua_mod.taxa_media(medicoes)
        escada = regua_mod.descrever_escada(medicoes, escada=escada_do_dia)
        relatorio.fora_da_banda.append(
            f"{dt_dia}: fora da escada por {distancia:.2f} "
            f"(taxa media {taxa_media:.2f}) — {escada}"
        )
        print(
            f"⚠️ [job] {dt_dia}: nenhum dos {len(candidatos)} candidatos coube na "
            f"ESCADA (erro medio {distancia:.2f}). Publicando o mais proximo "
            f"(pre-aprovado); descarte no painel se nao servir.\n"
            f"           {escada}",
            file=sys.stderr,
        )

    candidato, medicoes = escolhido

    # ── As medidas de saida e a regua de tempo ──────────────────────────────
    # ⚠️ **Os parametros do CANDIDATO, e nao os do editorial.** Nos tipos de alvo
    # fixo os dois sao iguais; em `acima_do_guloso` o alvo e calculado a partir da
    # posicao (`G + k`), e o editorial nem tem a chave que as medidas leem — ⛔
    # `publicacao.parametros` daria `KeyError: 'caixas'` na hora de publicar, e um
    # `vr_max` do editorial pagaria nota cheia por um alvo que a frase nao pediu.
    #
    # ⚠️ **E os lances da SOLUCAO entram nos parametros** (T049t, §8v): e deles
    # que sai a faixa da economia de lances - `L` a `3L`. Contados SO os de quem
    # resolve (`vez_de`), e ⛔ o `nu_lances_solucao`, que soma os dois lados.
    medidas = publicacao.medidas(
        {
            **candidato.parametros,
            medidas_mod.PARAMETRO_LANCES_DA_SOLUCAO: medidas_mod.lances_do_solucionador(
                candidato.js_solucao,
                vez_de=posicao_mod.vez_de_quem_resolve(candidato.js_posicao_inicial),
            ),
        }
    )
    medidas_mod.conferir(medidas)

    piso, teto = medidas_mod.regua_de_tempo(
        nu_tempo_do_gabarito_ms=candidato.nu_lances_solucao
        * MILISSEGUNDOS_POR_LANCE_DO_GABARITO
    )

    linha = gravacao_mod.montar_linha(
        candidato,
        ic_chegada_encerra_partida=publicacao.ic_chegada_encerra_partida,
        nu_tempo_piso_ms=piso,
        nu_tempo_teto_ms=teto,
        co_versao_perfil=co_versao_perfil,
        co_versao_motor=co_versao_motor,
        co_versao_minima=publicacao.co_versao_minima,
        nu_teto_log=publicacao.nu_teto_log,
    )

    gravado = await repositorio.publicar_desafio(
        dt_dia=dt_dia, linha=linha, medicoes=medicoes, medidas=medidas
    )
    if gravado is None:
        # ⚠️ Outra execucao publicou este dia enquanto esta gerava. **Nao e
        # buraco na fila** — o dia esta coberto, so nao por este processo.
        relatorio.ja_publicados += 1
        return None

    relatorio.gerados += 1
    return None


async def _tentar_reprisar(
    sessao: Any, *, dt_dia: date, relatorio: Relatorio, porque: str
) -> Optional[str]:
    """A saida de emergencia: republicar um desafio antigo bem avaliado.

    ⚠️ **A reprise e COPIA, com identificador proprio** — um desafio e publicado
    uma vez so (determinacao do dono, 04/09/2026). Quem faz a copia e
    `job/reprise.py`; aqui so se decide **quando** recorrer a ela.

    Returns:
        `None` se a reprise cobriu o dia; o motivo, se nem ela conseguiu.
    """
    try:
        await reprise_mod.publicar_reprise(sessao, dt_dia=dt_dia)
    except reprise_mod.RepriseImpossivel as erro:
        return f"{porque}; e a reprise tambem nao: {erro}"
    relatorio.reprisados += 1
    return None


# ═══════════════════════════════════════════════════════════════════════════
# A execucao inteira
# ═══════════════════════════════════════════════════════════════════════════


async def _compactar_a_fila(
    repositorio: RepositorioDoJob,
    *,
    dias: Sequence[date],
    dt_hoje: date,
    relatorio: "Relatorio",
) -> None:
    """Puxa os desafios ja aprovados para os buracos mais proximos (T049k).

    ⚠️ **Nasceu de um relato do dono**, em 16/09/2026: *"Se eu rejeitar o
    desafio de amanha e depois de amanha, nenhum outro desafio ja aprovado passa a
    ocupar o 'buraco' que ficou."*

    ⚠️ **O job ja regenerava o buraco** — mas so na execucao seguinte, de
    madrugada. Uma reprovacao as dez da noite deixava o dia seguinte vazio, com um
    desafio **ja aprovado** parado em D+5.

    ⛔ **A decisao mora em `job/compactar_fila.py`, que nao conhece banco.** Aqui
    so se le, se chama e se grava — e e por isso que as regras (nao mover
    candidato, nao mover para a frente, nao encostar tipos iguais) tem teste sem
    nenhuma conexao aberta.
    """
    if not dias:
        return
    fila = await repositorio.fila_com_curadoria(dt_inicio=dias[0], dt_fim=dias[-1])
    # ⛔ O que ja esta nos aparelhos nao desce de data (07/10/2026): ver
    # `api/desafios/janela_baixada.py`. A janela e lida UMA vez, antes de mover:
    # os movimentos so tiram de depois dela, entao nao a mudam.
    dt_fim_janela = await repositorio.fim_da_janela_baixada(dt_hoje)
    mudancas = compactar_mod.remanejar(
        fila,
        dias_do_plano=dias,
        dt_hoje=dt_hoje,
        dt_fim_janela_baixada=dt_fim_janela,
    )
    if not mudancas:
        return

    for mudanca in mudancas:
        moveu = await repositorio.mover_o_dia(
            id_desafio_dia=mudanca.id_desafio_dia,
            dt_para=mudanca.dt_para,
            dt_hoje=dt_hoje,
            dt_fim_janela_baixada=dt_fim_janela,
        )
        if moveu:
            relatorio.remanejados.append(str(mudanca))
        else:
            # ⚠️ Corrida: outra execucao ja mexeu naquele dia. O banco resolveu,
            # e o proximo passo (gerar) cobre o que sobrou.
            print(
                f"⚠️ [job] nao deu para mover {mudanca} — outra execucao chegou "
                "antes. Segue para a geracao.",
                file=sys.stderr,
            )
    if relatorio.remanejados:
        print(f"[job] fila compactada: {compactar_mod.resumo(mudancas)}")


def hoje_utc(agora: Optional[datetime] = None) -> date:
    """O dia corrente **em UTC** - o mesmo dia que o app e o painel chamam de hoje.

    ⚠️ **Nao e `date.today()`**, e o motivo apareceu em 27/10/2026: `date.today()`
    le o relogio no fuso do **computador**. No Railway o fuso e UTC e as duas
    contas coincidem; mas o botao "Gerar desafios" do painel local roda o job no
    PC do dono, em Brasilia (UTC-3), e das 21h a meia-noite o job achava que
    ainda era ONTEM - enquanto o app e o painel (`api/desafios/painel/rotas.py`,
    `hoje_utc`) ja estavam no dia seguinte. O dia do desafio e o dia UTC (ver
    `api/desafios/repositorio.py`), e o job e quem o grava.

    Args:
        agora: o instante a converter, com fuso. `None` le o relogio. ⚠️ Existe
            para o teste fingir "21h30 em Brasilia" sem mexer no relogio do
            processo inteiro.

    Returns:
        A data do instante, vista em UTC.
    """
    # `astimezone(timezone.utc)` reescreve o instante no fuso UTC: 21h30 de 27/10
    # em Brasilia vira 00h30 de 28/10, e o `.date()` pega so o dia dessa leitura.
    momento = agora if agora is not None else datetime.now(timezone.utc)
    return momento.astimezone(timezone.utc).date()


async def executar(
    sessao: Any,
    *,
    dt_hoje: Optional[date] = None,
    gerar: Callable[..., Sequence[Any]] = gerador_mod.gerar_candidatos,
    bancada_de: Callable[[Any], Any] = gerador_mod.bancada,
    nu_execucoes_da_regua: int = regua_mod.EXECUCOES_PADRAO,
    alvo: Optional[alvo_mod.Alvo] = None,
    frequencias_forcadas: Optional[dict[str, adocao_mod.Frequencia]] = None,
    sequencia: Optional[Sequence[sequencia_mod.PedidoDoDia]] = None,
) -> Relatorio:
    """Roda o job inteiro sobre uma sessao ja aberta.

    Args:
        sessao: a sessao do banco.
        dt_hoje: o dia da execucao. `None` usa a data de hoje — ⚠️ **em UTC**
            (`hoje_utc`), que e o fuso que decide `dt_dia`, e nao o do
            computador onde o job roda.
        gerar: a funcao de geracao, injetavel para teste.
        nu_execucoes_da_regua: quantas vezes cada mascote tenta.
        frequencias_forcadas: a faixa de cada jogo novo, no lugar da adocao
            lida (T121). ⛔ **So o `scripts/rodar_job_local.py --forcar-jogo`
            passa isto, e ele recusa o `prd`**: o Railway chama `principal()`
            sem argumento, e nenhuma variavel de ambiente chega aqui - a fila de
            producao nunca sai de uma adocao inventada.
        sequencia: os tipos pedidos, um por dia livre, na ordem
            (`job/sequencia_de_tipos.py`, 27/10/2026). ⛔ So o `rodar_job_local.py`
            passa, e so para o `des`. Com ela:
              · **a fila NAO e compactada**: quem pede uma sequencia quer os
                tipos nos dias LIVRES, e a compactacao puxaria desafios de
                depois para os buracos, empurrando a sequencia para a frente;
              · **a adocao nao e lida**: o jogo de cada dia vem do pedido;
              · **pedido que falha passa o dia ao seguinte** (sem reprise), e
                **acabada a lista, a execucao para de gerar** - os dias livres
                que sobrarem ficam para a execucao normal.

    Returns:
        O [Relatorio], **sempre** — inclusive quando dias falharam.

    Raises:
        Qualquer excecao dos tres primeiros passos (expirar, perfil, plano).
            ⚠️ Elas sao **"nem comecou"** de verdade: sem perfil gravado nenhum
            desafio entra, e sem plano nao ha o que cobrir.

    ⚠️ **O estouro de UM dia nao derruba os outros.** Ele vira dia descoberto com
    o motivo no log, e a execucao segue: seis dias publicados e um com defeito e
    muito melhor que sete dias sem nada porque o quarto tinha uma posicao torta.
    """
    dt_hoje = dt_hoje or hoje_utc()
    relatorio = Relatorio()
    repositorio = RepositorioDoJob(sessao)

    # ── 1. Expirar o que o aplicativo nunca fechou ──────────────────────────
    fechadas = await expiracao_mod.expirar(sessao)
    relatorio.partidas_expiradas = len(fechadas)
    print(expiracao_mod.resumo(fechadas))

    # ── 2. O perfil e o motor, ANTES de qualquer desafio ────────────────────
    #
    # ⛔ **As duas dimensoes vem juntas e vem primeiro**, e nao e arrumacao: a
    # `fk001_perfil` e a `fk002_motor` recusam o primeiro `INSERT` de desafio
    # enquanto as linhas nao existirem — depois de toda a geracao e toda a
    # medicao, que e a parte cara da execucao. Gravar as duas custa a leitura de
    # tres arquivos.
    relatorio.perfis_novos = await repositorio.garantir_perfil(
        perfil_mod.linhas_da_dimensao()
    )
    print(f"[job] perfil vigente: {perfil_mod.resumo()}")

    relatorio.motores_novos = await repositorio.garantir_motor(
        motor_mod.linhas_da_dimensao()
    )
    print(f"[job] motores vigentes: {motor_mod.resumo()}")

    # ⚠️ **A pergunta que adianta uma falha de reprise** (T049e): ha versao de
    # motor carimbando desafio publicado que a dimensao nao conhece? Custa um
    # `SELECT DISTINCT` sobre uma tabela que cresce uma linha por dia, e o que
    # ela evita e a `fk002_motor` estourar no **pior dia operacional**.
    relatorio.motores_orfaos = await repositorio.motores_orfaos()

    # ── 3. Que dias cobrir ──────────────────────────────────────────────────
    # ⚠️ A fila pode ser esticada por ambiente, para uma execucao avulsa na
    # maquina do dono (ver `ENV_DIAS_A_COBRIR`). Sem a variavel, nada muda.
    quantos_dias = dias_a_cobrir_configurados()
    dias = gravacao_mod.dias_a_cobrir(
        dt_hoje=dt_hoje,
        **({"dias_minimos": quantos_dias} if quantos_dias is not None else {}),
    )
    if quantos_dias is not None:
        print(f"[job] fila esticada por {ENV_DIAS_A_COBRIR}: {quantos_dias} dia(s)")
    # ⛔ **COMPACTAR VEM ANTES DE LER OS DIAS PUBLICADOS** (T049k), e a ordem e
    # o ponto: a compactacao muda quais dias estao cobertos, e ler antes faria o
    # job gerar para um dia que ele mesmo acabou de preencher — pagando minutos
    # de Railway por um desafio que seria descartado na gravacao.
    if sequencia is None:
        await _compactar_a_fila(
            repositorio, dias=dias, dt_hoje=dt_hoje, relatorio=relatorio
        )
    else:
        print(
            f"[job] SEQUENCIA de {len(sequencia)} pedido(s): "
            + ", ".join(p.descrever() for p in sequencia)
            + ". A fila NAO e compactada nesta execucao."
        )

    publicados = await repositorio.dias_publicados(
        dt_inicio=dias[0], dt_fim=dias[-1]
    )
    # ⛔ Os MESMOS `dias` da compactacao e da leitura acima: recalcular aqui
    # ignorava o `DESAFIO_DIAS_A_COBRIR` (ver a docstring de `montar_plano`).
    plano = gravacao_mod.montar_plano(
        dt_hoje=dt_hoje, dias_ja_publicados=publicados, dias=dias
    )
    gravacao_mod.conferir_plano(plano)

    relatorio.dias_no_plano = len(plano)
    relatorio.ja_publicados = sum(1 for p in plano if p.ja_publicado)

    # ── 3b. O ALVO da regua, lido UMA VEZ para a execucao inteira ───────────
    #
    # ⚠️ **Uma leitura so, e nao uma por dia**: a taxa observada e a mesma para
    # todos os dias desta safra, e sete consultas dariam sete respostas iguais.
    #
    # ⚠️ **Sem volume ele devolve o alvo FIXO (70-80%)**, e isso nao e caso de
    # erro nem limitacao escondida: a taxa de doze pessoas nao diz nada sobre a
    # dificuldade de um desafio. E o que vai acontecer por muito tempo.
    if alvo is None:
        tentaram, resolveram = await repositorio.taxa_observada(
            dt_inicio=dt_hoje - timedelta(days=JANELA_DA_TAXA_OBSERVADA_EM_DIAS),
            dt_fim=dt_hoje,
        )
        alvo = alvo_mod.alvo_para_a_regua(
            nu_tentaram=tentaram, nu_resolveram=resolveram
        )
    print(
        f"[job] banda alvo da regua: [{alvo.piso:.2f}, {alvo.teto:.2f}] "
        f"({alvo.co_origem}, {alvo.nu_amostras} tentativa(s) de referencia)"
    )

    # ── 3b. A adocao dos jogos novos (T120) ─────────────────────────────────
    #
    # ⚠️ **Lida UMA vez, aqui, e entregue a todos os dias desta execucao** - pela
    # mesma razao da banda acima, e por uma a mais: a idempotencia (T038). Se cada
    # dia lesse a amostra por conta propria, dois dias da mesma execucao poderiam
    # cair em faixas diferentes, e o log nao saberia dizer qual valeu.
    if sequencia is not None:
        # ⚠️ Com a sequencia, o jogo de cada dia vem do pedido: a adocao nao
        # decide nada e nem e lida.
        frequencias = None
    elif frequencias_forcadas is not None:
        # ⚠️ Forcada: nada e lido, e o log diz isso com todas as letras, para
        # ninguem confundir a fila do `des` gerada assim com a adocao real.
        frequencias = frequencias_forcadas
        for co_jogo, frequencia in frequencias.items():
            linha = f"{co_jogo}: FORCADA (--forcar-jogo) -> {frequencia.descrever()}"
            relatorio.adocao.append(linha)
            print(f"[job] adocao de {linha}")
    else:
        frequencias = await ler_frequencias(
            repositorio, dt_hoje=dt_hoje, relatorio=relatorio
        )

    # ── 4. Cobrir dia a dia ─────────────────────────────────────────────────
    async def cobrir_cronometrado(
        dt_dia: date, pedido: Optional[sequencia_mod.PedidoDoDia] = None
    ) -> Optional[str]:
        """Cobre um dia (com o [pedido], se houver), contando o tempo e
        engolindo o estouro. Devolve o motivo, quando o dia nao saiu.

        ⚠️ **O relogio comeca aqui e para no `finally`**, para o dia que
        estourou tambem ser cronometrado: um dia que consome minutos e falha
        custa o mesmo que um que consome minutos e publica. ⚠️ E SOMA: na
        sequencia, o mesmo dia pode ser tentado por mais de um pedido.
        """
        comecou_em = time.monotonic()
        try:
            return await cobrir_um_dia(
                sessao,
                repositorio,
                dt_dia=dt_dia,
                relatorio=relatorio,
                gerar=gerar,
                bancada_de=bancada_de,
                nu_execucoes_da_regua=nu_execucoes_da_regua,
                alvo=alvo,
                frequencias=frequencias,
                pedido=pedido,
            )
        except Exception as erro:  # noqa: BLE001 - ver a docstring de `executar`
            # ⚠️ **Amplo de proposito, e so aqui.** Este laco fala com dois
            # motores, com o juiz e com o banco; enumerar as excecoes deles seria
            # uma lista que envelhece, e a que faltasse derrubaria a execucao
            # inteira por causa de um dia.
            traceback.print_exc()
            # ⚠️ **Desfaz o que o dia deixou pela metade, antes do proximo.**
            # Uma excecao do banco (a `fk001_perfil` do Quatro, no `des` em
            # 21/10/2026) deixa a transacao ABORTADA, e sem o `rollback` o
            # Postgres recusa tudo o que vier depois: os dias seguintes e a
            # auditoria cairam com `InFailedSQLTransactionError`, e um dia ruim
            # virou uma execucao perdida. O que ja foi publicado nao volta: cada
            # dia bom fecha a sua transacao (`publicar_desafio`).
            try:
                await sessao.rollback()
            except Exception:  # noqa: BLE001 - a conexao pode ter caido junto
                traceback.print_exc()
            return f"{type(erro).__name__}: {erro}"
        finally:
            chave = dt_dia.isoformat()
            relatorio.segundos_por_dia[chave] = relatorio.segundos_por_dia.get(
                chave, 0.0
            ) + (time.monotonic() - comecou_em)

    # A fila de pedidos que ainda nao tiveram dia (vazia sem sequencia).
    pendentes = list(sequencia or ())
    for numero, passo in enumerate(plano, start=1):
        if not passo.precisa_gerar:
            continue
        if sequencia is not None and not pendentes:
            # ⚠️ Acabou a lista: os dias livres que sobram ficam para a execucao
            # normal (ver a docstring).
            break

        # ⚠️ **Uma linha ANTES de comecar o dia, e nao so depois.** Gerar e medir
        # um candidato leva minutos: sem este aviso, o log fica parado e um job
        # sadio fica indistinguivel de um pendurado. ⛔ E foi exatamente o que
        # aconteceu na primeira operacao real (10/09/2026) — o painel do Railway
        # mostrava a tela vazia enquanto o container trabalhava.
        print(
            f"[job] dia {numero}/{len(plano)} — {passo.dt_dia}: gerando e medindo…"
        )

        if sequencia is None:
            motivo = await cobrir_cronometrado(passo.dt_dia)
            if motivo:
                relatorio.nao_cobertos.append(f"{passo.dt_dia}: {motivo}")
                print(f"⛔ [job] {passo.dt_dia} sem desafio: {motivo}", file=sys.stderr)
            else:
                print(f"[job] dia {numero}/{len(plano)} — {passo.dt_dia}: pronto ✅")
            continue

        # ── A sequencia: os pedidos tentam ESTE dia ate um sair ─────────────
        while pendentes:
            pedido = pendentes.pop(0)
            motivo = await cobrir_cronometrado(passo.dt_dia, pedido)
            if motivo:
                relatorio.sequencia_falhou.append(
                    f"{passo.dt_dia}: {pedido.descrever()}: {motivo}"
                )
                print(
                    f"⛔ [job] {passo.dt_dia}: {pedido.descrever()} nao saiu "
                    f"({motivo}); o dia passa ao proximo pedido.",
                    file=sys.stderr,
                )
                continue
            relatorio.sequencia_gerada.append(f"{passo.dt_dia}: {pedido.descrever()}")
            print(
                f"[job] dia {numero}/{len(plano)} — {passo.dt_dia}: "
                f"{pedido.descrever()} pronto ✅"
            )
            break

    # Pedidos que os dias do plano nao alcancaram.
    relatorio.sequencia_sobrou.extend(p.descrever() for p in pendentes)

    # ── 5. Auditar as resolucoes pendentes ──────────────────────────────────
    relatorio.auditoria = await auditoria_mod.auditar_lote(sessao)

    return relatorio


async def _executar_com_banco(
    dt_hoje: Optional[date] = None,
    frequencias_forcadas: Optional[dict[str, adocao_mod.Frequencia]] = None,
    sequencia: Optional[Sequence[sequencia_mod.PedidoDoDia]] = None,
) -> Relatorio:
    """Abre a conexao, roda, e fecha a engine ao sair."""
    async with abrir_sessao() as sessao:
        return await executar(
            sessao,
            dt_hoje=dt_hoje,
            frequencias_forcadas=frequencias_forcadas,
            sequencia=sequencia,
        )


def principal(
    dt_hoje: Optional[date] = None,
    *,
    frequencias_forcadas: Optional[dict[str, adocao_mod.Frequencia]] = None,
    sequencia: Optional[Sequence[sequencia_mod.PedidoDoDia]] = None,
) -> int:
    """Roda o job e devolve o codigo de saida do processo.

    Args:
        frequencias_forcadas: ver `executar`. ⛔ So o `rodar_job_local.py`
            passa, e so para o `des`.
        sequencia: ver `executar`. ⛔ Idem.

    ⚠️ **Devolve numero, e nao chama `sys.exit`.** Funcao que encerra o processo
    derruba o pytest junto; quem sai e o `if __name__ == "__main__"` la embaixo.
    """
    try:
        relatorio = asyncio.run(
            _executar_com_banco(dt_hoje, frequencias_forcadas, sequencia)
        )
    except BancoNaoConfigurado as erro:
        # ⚠️ Sem `traceback`: a causa e uma Variable esquecida no console, e o
        # rastro de pilha so afogaria o recado que diz onde arrumar.
        print(f"⛔ [job] {erro}", file=sys.stderr)
        return CODIGO_NEM_COMECOU
    except Exception as erro:  # noqa: BLE001
        # Estouro nos tres primeiros passos — ver a docstring de [executar].
        print(
            f"⛔ [job] a execucao nem comecou: {type(erro).__name__}: {erro}",
            file=sys.stderr,
        )
        traceback.print_exc()
        return CODIGO_NEM_COMECOU

    print(relatorio.resumo())
    return relatorio.codigo_de_saida


if __name__ == "__main__":
    codigo = principal()

    # ═══════════════════════════════════════════════════════════════════════
    # ⛔ POR QUE `os._exit` E NAO `sys.exit`, E POR QUE ISSO E DINHEIRO
    # ═══════════════════════════════════════════════════════════════════════
    #
    # `sys.exit` levanta `SystemExit`, e o interpretador so encerra de verdade
    # **depois que toda thread nao-daemon terminar**. O `ai-edge-litert` deste
    # job abre um threadpool de XNNPACK na primeira inferencia do Pontinhos (a
    # linha `Created TensorFlow Lite XNNPACK delegate for CPU` no log), e esse
    # pool nao e nosso para fechar.
    #
    # ⚠️ **Sintoma medido em 12/09/2026:** o job terminou o trabalho as 06:01:03
    # e o container do Railway so parou as **16:28** — 10 h 27 min de pe para 3
    # segundos de trabalho. ⛔ O Railway cobra por tempo de execucao, entao um
    # container que nao morre e fatura que nao para.
    #
    # ⚠️ **E o engano e simetrico:** as execucoes que so tocam as damas nunca
    # carregam o LiteRT e morrem sozinhas — o defeito aparece **so** nos dias de
    # Pontinhos, que e o pior tipo de intermitencia para diagnosticar.
    #
    # ⛔ **`os._exit` pula os `atexit` e NAO descarrega os buffers**, e por isso
    # os dois `flush` acima dele nao sao zelo: sem eles o resumo da execucao se
    # perderia. Tudo o que precisava de rede ja aconteceu — a sessao fechou e a
    # `engine` fez `dispose()` no `async with` de `_executar_com_banco`.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(codigo)
