"""O QUE O APLICATIVO BAIXA — a resposta de `/v1/desafios/*` (T042).

Espelha `specs/009-desafio-do-dia/contracts/desafio-publicado.md`.

═══════════════════════════════════════════════════════════════════════════
⚠️ ESTE MODELO NAO E A LINHA DO BANCO, E A DIFERENCA E DE SEGURANCA
═══════════════════════════════════════════════════════════════════════════

`modelos_producao.Desafio` e a linha como ela vive em `tb001_desafio` — e ela
carrega `js_solucao`, o **gabarito**. ⛔ Ele **nunca** viaja antes de a pessoa
resolver (RF-DES-076): mandar a linha inteira entregaria o spoiler junto com o
enunciado, e nenhum aviso na tela consertaria isso.

Por isso a resposta e um modelo **proprio**, com os campos escritos um a um.
⛔ Nao troque isto por `Desafio.model_dump()` com uma lista de exclusao: excluir
e uma lista que envelhece calada, e a coluna nova do ano que vem entraria na
resposta sozinha. Incluir e uma lista que, quando envelhece, **falta** um campo —
e faltar da erro na hora, no aplicativo, em teste.

═══════════════════════════════════════════════════════════════════════════
O QUE MAIS FICA DE FORA, E POR QUE (a tabela do contrato)
═══════════════════════════════════════════════════════════════════════════

| ausente | por que |
|---|---|
| a **solucao** | o spoiler de graca (RF-DES-076); chega so em D+1 |
| a **dica** | e poder calculado **no aparelho** (RF-DES-054), nao conteudo publicado |
| os **lances do adversario** | ⛔ publicá-los restringiria o catalogo a finais (RF-DES-200). Quem joga e o motor do aparelho, e a **semente** e que o torna igual para todo mundo |
| a **frase** do objetivo montada | vai a **chave** e os valores, para o aplicativo renderizar no idioma da pessoa (RF-DES-176) |

═══════════════════════════════════════════════════════════════════════════
⚠️ CAMPO SO SE ACRESCENTA — NUNCA SE REMOVE NEM SE RENOMEIA
═══════════════════════════════════════════════════════════════════════════

Varias versoes do aplicativo convivem em campo lendo esta mesma resposta, e uma
delas so sai de circulacao com o force-update. Renomear um campo quebra as que
ja estao instaladas; acrescentar, nao — o cliente e obrigado a ignorar o que nao
conhece (diretriz de versionamento da API).
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field

#: A unica forma de verificacao que existe na v1 (RF-DES-191).
#:
#: ⚠️ **Ela viaja como campo, e nao fica implicita**, e essa e a 3a das cinco
#: conferencias de compatibilidade do contrato: o aplicativo confere se conhece a
#: forma **antes** de montar qualquer widget. Uma forma nova no futuro faria as
#: versoes antigas caírem na tela de atualizar, em vez de tentarem julgar com uma
#: regra que nao entendem.
#:
#: ⚠️ Ela nao e coluna do banco: `js_chegada` com `versao: 1` **e** esta forma.
#: Uma coluna a mais poderia discordar do conteudo do JSON ao lado dela.
FORMA_VERIFICACAO_V1 = "clausulas"

#: O nome da colecao a que este desafio pertence.
#:
#: ⚠️ **O desafio e transversal ao hub; o Desafio do Dia e a primeira colecao**
#: (determinação do dono, 04/09/2026). O campo existe desde ja para que o dia em
#: que um torneio aparecer nao exija versao nova do aplicativo so para dizer de
#: onde aquele desafio veio.
COLECAO_DESAFIO_DO_DIA = "desafio_do_dia"


class ObjetivoPublicado(BaseModel):
    """O enunciado, como **chave de i18n** e valores.

    ⛔ **Nunca a frase pronta** (RF-DES-176): ela viajaria num idioma so, e quem
    baixou o aplicativo em espanhol veria o desafio em portugues. E ⛔ nunca uma
    frase montada por concatenacao no aplicativo — a ordem das palavras muda
    entre idiomas.

    ⚠️ **A chave e a unica razao real de publicar versao nova** (exercicio §8):
    a **regra** e dado (variar `3 → 5` pecas reusa a chave e nao publica nada); o
    **texto** e codigo. Chave desconhecida cai na tela de atualizar.
    """

    chave: str
    valores: dict[str, Any] = Field(default_factory=dict)


class MedidaDeSaidaPublicada(BaseModel):
    """Uma linha de `desafio.tb003_feito_desafio`: o que este desafio pontua.

    ⚠️ **Sao elas que fecham a 4a parcela de `Q` no aparelho** (RF-DES-173): o
    merito vale 0,25, e cada uma tem um peso **relativo dentro desses 0,25** — um
    `0,600` vira `0,150` na conta final. Sem esta lista, o aplicativo mede
    tentativas, tempo e dica sozinho, e o merito fica sem regua.

    ⛔ **A DIRECAO NAO VEM AQUI, de proposito.** Ela ja esta declarada nos dois
    lados, em `tb902_catalogo_feito.co_direcao` e em
    `lib/core/feitos/catalogo_feitos.dart`, e manda-la junto seria escreve-la uma
    segunda vez — no dia em que as duas discordassem ninguem perceberia, porque
    uma parcela na direcao errada **nao da erro**: so paga mais a quem jogou pior.

    ⚠️ **Nem o `nu_feito`**: o identificador numerico e da dimensao do banco, e
    o aplicativo conhece as medidas pela **chave**. Publicar o numero criaria uma
    segunda identidade para a mesma coisa.
    """

    #: A chave no catalogo de feitos. ⚠️ Chave desconhecida do aplicativo e dado
    #: invalido, e nao campo novo a tolerar (RF-DES-033).
    chave: str

    #: O peso **relativo dentro do merito**, de 0 a 1. Os de um desafio somam
    #: `1,000` — conferido na geracao por `job/medidas_de_saida.conferir`.
    peso: float = Field(ge=0.0, le=1.0)

    #: Como a medida crua vira um numero entre 0 e 1.
    #:
    #: ⚠️ `nenhuma` e a medida **exibida e nao pontuada** (peso zero): ela
    #: aparece no Raio-X sem mexer na nota.
    normalizacao: Literal["faixa", "fracao", "nenhuma"]

    #: Os limites da `faixa`; `null` nas outras. ⚠️ O maximo costuma ser o
    #: **proprio alvo do desafio**, e nao o total do tabuleiro: fechar quatro
    #: caixas quando o pedido eram quatro e nota cheia.
    minimo: Optional[float] = None
    maximo: Optional[float] = None

    #: A chave da medida que serve de denominador na `fracao`; `null` nas outras.
    #:
    #: ⚠️ **O denominador e OUTRA medida da mesma partida**, e por isso nao e um
    #: numero do desafio: ele muda a cada resolucao.
    sobre: Optional[str] = None


class ParcelaDaReguaPublicada(BaseModel):
    """Uma parcela da regua da nota, como o app a recebe (T104).

    O detalhe esta em `api/desafios/regua_da_nota.py` e na migracao `0030`.
    """

    #: `tentativas` · `tempo` · `dica` · `merito` - o `co_tipo_xp` da `tb901`.
    #: ⚠️ Parcela que o app nao conhece: ele nao estima (o servidor calcula
    #: mesmo assim, e a resposta do envio traz o numero certo).
    parcela: str
    #: A fatia de `Q`. As de uma regua somam 1,000.
    peso: float = Field(gt=0.0, le=1.0)
    #: `linear` · `hiperbolica` · `merito`. ⚠️ Forma nova exige versao nova do
    #: app (§8zzo, decisao 8); peso e constantes, nao.
    forma: str
    #: Ate onde a medida nao perde nada; `null` no merito.
    x0: Optional[float] = None
    #: Quanto piorar para zerar (linear) ou perder metade (hiperbolica); `null`
    #: no merito e no tempo linear da versao 1 (a regua vai ate o teto).
    escala: Optional[float] = None


class ReguaNotaPublicada(BaseModel):
    """A regua da nota que vale no dia deste desafio (T104, §8zzo decisao 8).

    ⚠️ **E com ela que o app ESTIMA o XP na hora**; o numero que vale e o do
    servidor, que usa a mesma versao (a de maior vigencia ate o `dt_dia`).
    """

    versao: int
    parcelas: list[ParcelaDaReguaPublicada] = Field(min_length=1)


class DesafioPublicado(BaseModel):
    """Um desafio como o aplicativo o recebe.

    ⚠️ **`encerra_em` e `agora_no_servidor` chegam JUNTOS, e sao dois de
    proposito** (RF-DES-008). O aplicativo guarda a **diferenca** contra um
    relogio monotonico (`Stopwatch`) e conta a partir dela — o relogio de parede
    do aparelho nao entra na conta, porque ele pode estar errado, adiantado, ou
    mudar de fuso no meio da partida.

    ⚠️ **E o UTC nao aparece na tela, em lugar nenhum**: nem hora, nem nome de
    fuso, nem "encerra as 21h no seu horario". A pessoa le *"faltam 4h37"* e mais
    nada (decisao do dono, 03/09/2026).
    """

    id_desafio: UUID
    jogo: str
    modalidade: Optional[str] = None
    tipo: str
    forma_verificacao: Literal["clausulas"] = FORMA_VERIFICACAO_V1
    parametros: dict[str, Any]

    # ── A posicao ────────────────────────────────────────────────────────────
    #
    # ⚠️ **EXATAMENTE UM dos dois vem preenchido**, e `formato_posicao` diz qual.
    # O contrato escrito em 04/09/2026 so exemplificava as damas, e por isso so
    # mostrava `tabuleiro`; o Pontinhos nao cabe numa string, porque a posse de
    # uma caixa e **historico** e nao esta no tabuleiro. A precisao entrou no
    # `.md` do contrato junto com esta implementacao.
    #
    # ⛔ Os dois preenchidos ao mesmo tempo seriam duas fontes para a mesma
    # coisa — e a que estivesse errada mandaria.
    formato_posicao: Literal["sequencia_lances", "fen"]
    tabuleiro: Optional[str] = None
    posicao: Optional[dict[str, Any]] = None
    #: ⚠️ **O que a posicao `fen` tem alem da FEN** (desde 21/11/2026, spec 012:
    #: a cor da pessoa, as marcas, as classes e a troca do xadrez). `null` nas
    #: damas e no formato `sequencia_lances`. ⛔ Nunca traz a FEN, que ja vai no
    #: `tabuleiro`. Campo ADITIVO: a 1.4.0 (a versao em campo) o ignora, e por
    #: isso ele existe - a posicao inteira em `posicao`, ao lado do `tabuleiro`,
    #: seria recusada por ela (`publicacao.complemento_publicado`).
    complemento_posicao: Optional[dict[str, Any]] = None

    #: O tamanho do tabuleiro no Pontinhos (`null` nas damas). E o `co_variante`
    #: com o nome que o contrato lhe deu.
    tamanho: Optional[str] = None
    variante: str

    objetivo: ObjetivoPublicado

    #: Quem joga contra — entra no enunciado e escolhe o perfil do motor.
    personagem: str
    #: ⚠️ **O MESMO adversario para todo mundo.** Sem a semente publicada, dois
    #: aparelhos jogariam contra CPUs diferentes e o quadro do dia compararia
    #: partidas que nao sao a mesma.
    semente: int

    versao_minima_app: str
    versao_perfil: str
    teto_log_meios_lances: int

    # ── A regua de tempo (RF-DES-223) ────────────────────────────────────────
    #
    # ⚠️ **Sao o contra o que "rapido" e medido**, e por isso viajam: a parcela
    # `q_tempo` de `Q` e `(teto - t) / (teto - piso)`, cortada em [0, 1]
    # (`data-model.md`, "A direcao: tres parcelas correm ao contrario"), e ela
    # **fecha no aparelho** — SC-002 exige veredito e XP sem rede no caminho
    # critico. Sem os dois campos aqui, o aplicativo teria de arbitrar uma regua
    # propria, e o XP sairia errado **em silencio**.
    #
    # ⚠️ Sao **por desafio**, e nao constantes: o piso e o gabarito jogado
    # direto, o teto e onde a parcela zera. Um final de 3 lances e uma abertura
    # de 12 nao pedem a mesma pressa — uma constante faria os dois pagarem igual.
    #
    # ⛔ **Obrigatorios, sem valor padrao.** As colunas sao `NOT NULL` desde a
    # migracao `0018` e `ck007_regua_tempo` ja garante `0 < piso < teto`. Um
    # padrao aqui (30 s / 180 s) transformaria uma consulta que esquecesse as
    # colunas numa resposta **plausivel e errada**, que e o defeito que
    # RF-DES-223 manda vigiar; faltando, o erro estoura aqui, em teste.
    tempo_piso_ms: int
    tempo_teto_ms: int

    # ── As medidas de saida (RF-DES-173) ─────────────────────────────────────
    #
    # ⚠️ **A 4a parcela de `Q`**, e o segundo buraco achado do mesmo jeito que a
    # regua de tempo: escrevendo o consumidor. As linhas existem em
    # `tb003_feito_desafio` desde a migracao `0018`, o job as grava, e ate
    # 16/09/2026 nenhuma delas chegava ao aplicativo — que, sem elas, nao tem como
    # fechar o merito de `Q` no aparelho (SC-002).
    #
    # ⛔ **Pelo menos uma, e sem valor padrao.** Um desafio sem medida de saida
    # teria o Raio-X vazio e o merito sem do que ser calculado; o `conferir` do
    # job ja recusa publicar assim, e aqui a falta estoura na leitura em vez de
    # virar uma resposta plausivel com merito zero para todo mundo.
    medidas_de_saida: list[MedidaDeSaidaPublicada] = Field(min_length=1)

    # ── A regua da nota (T104, §8zzo decisao 8) ──────────────────────────────
    #
    # ⚠️ **Os pesos e as curvas viajam com o desafio desde 10/10/2026**: mudar
    # um numero e uma versao nova no banco, e nao uma versao nova do app.
    # ⛔ **Obrigatoria, sem valor padrao** no servidor (RF-DES-223); a 1.3.0
    # ignora o campo.
    regua_nota: ReguaNotaPublicada

    encerra_em: datetime
    agora_no_servidor: datetime

    reprise: bool = False
    colecao: str = COLECAO_DESAFIO_DO_DIA

    #: O vinculo dia↔desafio. ⚠️ **E ele que o envio de resolucao carrega**
    #: (`id_desafio_dia` no contrato de envio): a resolucao conta **num evento**,
    #: e nao num desafio solto.
    id_desafio_dia: UUID

    #: ⚠️ **O dia UTC daquele desafio** (`dt_dia`, T085zc, 25/09/2026). O toque
    #: na notificacao de reacoes abre o Raio-X de um dia que passou, e o card do
    #: dia escreve a data - *"21 de setembro"*. Deduzi-la de `encerra_em` no
    #: aplicativo o amarraria a regra de `encerramento_do_dia`, que e do job.
    #: ⚠️ Campo ADITIVO e opcional: aplicativo antigo o ignora.
    dia: Optional[date] = None


class ProximosPublicados(BaseModel):
    """O cache invisivel: os desafios dos proximos dias (RF-DES-120).

    ⚠️ **"Invisivel" e sobre EXIBIR, e nao sobre ter** (RF-DES-009). O
    pre-carregamento existe para que o metro sem rede nao tire o desafio de
    ninguem; o que o aplicativo nao pode e **exibir, prever ou sinalizar** um
    desafio futuro — nem *"amanha tem damas"*, nem contador de quantos estao
    prontos.

    ⛔ A garantia mora no aplicativo, e nao aqui: o servidor nao tem como impedir
    a tela de mostrar o que ja baixou. O que o servidor faz e **nao dar mais do
    que o necessario** — a lista e curta, e cada item so vale a partir do seu
    proprio `encerra_em`.
    """

    agora_no_servidor: datetime
    desafios: list[DesafioPublicado]


class DiaDoCalendario(BaseModel):
    """Um dia publicado do mes corrente, para o calendario e para o card.

    ⚠️ **So os dias que JA CHEGARAM.** A fila tem dias futuros publicados, e eles
    ⛔ nao entram: servir um dia que ainda nao aconteceu daria ao aplicativo o que
    a RF-DES-009 o proibe de mostrar.

    ⛔ **Sem XP, sem posicao e sem quadro.** O que a pessoa fez naquele dia, medida
    a medida, e o Raio-X (RF-DES-078), e ele tem rota propria — trazer o numero
    para ca faria a mesma informacao existir em dois lugares, com duas chances de
    discordar.
    """

    dia: date
    id_desafio: UUID
    jogo: str
    #: ⚠️ `None` no Pontinhos, que ⛔ nao tem modalidade. ⛔ Nao e string vazia: a
    #: ausencia e a verdade, e a tela decide ⛔ nao desenhar a pilula.
    modalidade: Optional[str] = None
    reprise: bool
    resolvido: bool
    #: ⚠️ **O adversario e o enunciado daquele dia** (T085zc): o card de um dia
    #: passado mostra o rosto e a frase, como a aba Hoje. ⚠️ Opcionais so para a
    #: resposta continuar valida se um dia faltarem - o SQL sempre os traz.
    personagem: Optional[str] = None
    objetivo: Optional[ObjetivoPublicado] = None


class FeitoDaResolucao(BaseModel):
    """O retrato da resolucao (`tb003_resolucao.js_feito`, T085za)."""

    #: As medidas de tabuleiro do instante do objetivo, pela chave do catalogo.
    medidas: dict[str, float] = Field(default_factory=dict)
    #: Quanto da janela foi gasto (os *"2 turnos"*), ou `null`.
    janela_gasta: Optional[int] = None


class PrimeiraResolucaoDoDia(BaseModel):
    """A resolucao que vale - a primeira, definitiva (RF-DES-004a)."""

    #: O `n` que entrou na nota - o que o aplicativo mandou.
    na_tentativa: int
    pontuacao: int
    tempo_ms: int
    #: ⚠️ `null` na resolucao anterior a `0027`: a tela cai em "Objetivo
    #: cumprido", que continua verdadeiro.
    feito: Optional[FeitoDaResolucao] = None
    #: As parcelas que o servidor GRAVOU e que somam [pontuacao] (T111,
    #: `DECISOES-do-dono.md` §8zzs): `{"base": 12.0, "tentativas": 9.0, ...}`,
    #: pelo `co_tipo_xp`, com o merito somado. O aplicativo troca a conta que
    #: ele estimou por esta, e o extrato continua fechando com o total.
    #: ⚠️ Campo ADITIVO: a 1.3.0 o ignora.
    parcelas: Optional[dict[str, float]] = None


class MeuDia(BaseModel):
    """O dia da pessoa num desafio - `GET /{id}/meu-dia` (T085za).

    ⚠️ **O aplicativo JUNTA isto com o que o aparelho sabe**, e ⛔ troca: a fila
    pode ainda ⛔ ter subido a ultima tentativa, e o servidor ⛔ a conhece.
    """

    id_desafio_dia: UUID
    #: Tentativas FECHADAS - ⛔ conta a linha que so uma dica criou.
    tentativas: int
    dicas: int
    resolveu: bool
    primeira: Optional[PrimeiraResolucaoDoDia] = None
    #: O consolo do dia (os 10 de quem tentou e nao resolveu) ja foi pago? (T110)
    #:
    #: ⚠️ Desde que a partida ABANDONADA conta como tentativa e nao paga consolo
    #: (§8zzo, decisao 5), o aparelho nao consegue mais deduzir isso de
    #: `tentativas`. Campo ADITIVO: a 1.3.0 o ignora.
    consolo: bool = False


class ResumoDoMes(BaseModel):
    """Um mes de uma pessoa (RF-DES-067): o atual, ou o que ela pediu.

    ⚠️ **O total zera todo mes**, e e de proposito: todos recomecam juntos no dia 1.
    O acumulado de longo prazo ja tem dono (RF-DES-068) — o ranking geral por XP.

    ⚠️ **`resolvidos: 0` e resposta valida**, ao contrario do zero do quadro
    (RF-DES-064): la o numero conta sobre o tamanho da base; aqui ele e sobre a
    propria pessoa, e a tela o traduz em convite.
    """

    #: O mes RESPONDIDO, `AAAA-MM`.
    mes: str
    dias: list[DiaDoCalendario]
    resolvidos: int
    #: O mes do primeiro desafio publicado, `AAAA-MM`: ate onde da para voltar.
    #: ⚠️ Campo ADITIVO (spec 015): a 1.7.0 o ignora. Vai em toda resposta.
    primeiro_mes: str
