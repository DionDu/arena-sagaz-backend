"""O MOSTRADOR DA SAFRA: com que numeros cada tipo vai ao ar (T049c).

═══════════════════════════════════════════════════════════════════════════
⚠️ RECEITA E EDITORIAL SAO COISAS DIFERENTES, E O CORTE E ESTE
═══════════════════════════════════════════════════════════════════════════

    `tipos_de_desafio.py`  → a RECEITA: como um tipo vira linha de chegada
                             ("fechar caixas" e uma clausula de medida sobre a
                             chave `caixas_fechadas`, numa janela de turnos)

    este arquivo           → o EDITORIAL: com QUE NUMEROS ele vai ao ar hoje
                             (quatro caixas em dois turnos), o que ele MEDE, que
                             versao de aplicativo EXIGE e qual e o teto do log

⚠️ **Trocar 4 por 6 e mudanca de DADO** (SC-027): nao toca `.arb`, nao toca
codigo do aplicativo e nao muda `co_versao_minima`. E por isso que os numeros
moram separados da receita — se estivessem dentro dela, mexer na dificuldade de
um desafio pareceria mexer na regra que o julga.

⛔ **E nao cabia em `gravacao.py`**, que e sobre a fila: quantos dias cobrir e
quando parar de gerar nao tem relacao com quantas caixas o desafio pede.

═══════════════════════════════════════════════════════════════════════════
⚠️ OS PESOS SAO `Decimal` E SOMAM 1,000 — E ISSO E CONFERIDO ANTES DE GRAVAR
═══════════════════════════════════════════════════════════════════════════

`medidas_de_saida.conferir()` recusa um conjunto que nao feche. ⚠️ E os pesos
sao `Decimal` porque `0.6 + 0.4` em ponto flutuante **nao da** `1.0` — um
conjunto correto seria reprovado pela aritmetica, e alguem "consertaria" o teste
afrouxando a comparacao, que e como uma regra vira decoracao.

═══════════════════════════════════════════════════════════════════════════
⚠️ TODO TIPO TEM UMA MEDIDA DE PESO ZERO, E ELA NAO E DESPERDICIO
═══════════════════════════════════════════════════════════════════════════

*"Quantas caixas voce deixou o adversario fechar"* interessa em **qualquer**
desafio de Pontinhos, e aparece no Raio-X; mas so e **merito** num desafio cujo
objetivo seja nao entrega-las. Peso zero e exatamente isso: medido e exibido,
nao pontuado. O `ck003_faixa` da migracao amarra os dois.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from .medidas_de_saida import (
    PARAMETRO_LANCES_DA_SOLUCAO,
    linha_da_economia_de_lances,
    linha_de_faixa,
    linha_so_medida,
)
# ⚠️ O unico acervo POR VARIANTE de hoje. As FENs moram em `tipos_de_desafio.py`
# com todos os outros moldes, e o editorial so aponta para elas.
from .tipos_de_desafio import MOLDES_DA_CAPTURA_DE_DUAS_EM_OITO
from . import figuras_quatro as figuras_quatro_mod
from .banco_forcavel_quatro import MINIMO_DE_LANCES_JOGADOS as _PREPARO_DO_BANCO

#: A versao do aplicativo que estreia o Desafio do Dia.
#:
#: ⚠️ **Ela e o numero que `contracts/desafio-publicado.md` documenta**, e nao um
#: palpite: o aplicativo compara `versao_minima_app` com a sua e cai na tela de
#: atualizar quando nao alcanca (RF-DES-020 a 029).
#:
#: ⚠️ **Tipo novo sobe este numero**, e e assim que o ciclo fecha sem release
#: para *parametro* e com release para *texto*: a chave `.arb` do enunciado de um
#: tipo novo so existe a partir da versao que a trouxe, e um aplicativo mais
#: antigo precisa cair na tela de atualizar em vez de mostrar a chave crua.
VERSAO_MINIMA_DOS_TIPOS_FUNDADORES = "1.3.0"

#: A versao do aplicativo que traz o Quatro em Linha (spec 010, R-22).
#:
#: ⚠️ **Os dez tipos do jogo saem com ela, todos**, mesmo os que ainda nao tiverem
#: passado na regua (§8zzz): o jogo, o predicado `quatro_perdeu`, as sete medidas
#: e os textos do objetivo so existem a partir dela. ⛔ Um aplicativo 1.3 que
#: recebesse um desafio do Quatro cairia na tela de atualizar - e e para isso que
#: o numero existe. A T134 confere que o `pubspec.yaml` sobe para o mesmo numero.
VERSAO_MINIMA_DO_QUATRO = "1.4.0"

#: A versao do aplicativo que traz o Xadrez (spec 012, RF-XDR-187).
#:
#: ⚠️ **Os onze tipos saem com ela, todos**, pelo mesmo motivo do Quatro: o
#: jogo, as dezenove medidas e os textos do objetivo (T071) so existem a partir
#: dela. Um aplicativo mais antigo (a 1.4.0, a versao em campo) que receba um
#: desafio do xadrez cai na tela de atualizar, e o dia nao conta contra a chama
#: (T080 confere o corpo da 1.4.0, `tests/unitarios/test_xadrez_num_app_1_4.py`).
VERSAO_MINIMA_DO_XADREZ = "1.6.0"

#: A versao do aplicativo que traz o Gamao (spec 014, RF-GAM-239).
#:
#: ⚠️ Os quatro tipos no ar saem com ela, pelo mesmo motivo do xadrez: o jogo,
#: as medidas e os textos do objetivo so existem a partir dela. A 1.6.1 (a
#: versao em campo) que receba um desafio do gamao cai na tela de atualizar, e o
#: dia nao conta contra a chama (T911, `tests/unitarios/test_gamao_versao_antiga_1_6_1.py`).
#: ⚠️ O app so chega a ela na T111a (`DECISOES-do-dono.md` §8zzzz101 item 4).
VERSAO_MINIMA_DO_GAMAO = "1.7.0"

#: Os adversarios do gamao: os tres personagens, nunca o Magno (o gamao nao o
#: tem, R-18 da spec 014). O rodizio e a vizinhanca do job fazem o resto: o
#: adversario muda de um dia para o outro (RF-GAM-202).
PERSONAGENS_DO_GAMAO = ("cacau", "pita", "tex")

#: O teto de jogadas do gamao (o J maximo do contrato, `regras_do_desafio`): a
#: partida do desafio tem no maximo 2J vezes, as da pessoa e as do adversario.
JOGADAS_MAXIMAS_DO_GAMAO = 8

#: Os adversarios das variantes do "Forme a figura" que so ficam na escada sem
#: a Cacau (DECISOES §8zzzt, 23/10/2026). ⚠️ E restricao POR VARIANTE, e nao do
#: tipo: nas figuras aprovadas com os quatro, a Cacau continua no rodizio.
_FIGURA_SEM_A_CACAU = ("pita", "tex", "magno")

#: As casas do tabuleiro da modalidade `tradicional` (7 x 6): o maximo de lances
#: de uma partida, e portanto o que um teto "ate o fim" precisa cobrir.
#:
#: ⚠️ Aqui no topo, e nao ao lado do `EDITORIAL_FORA_DO_AR` onde nasceu: o
#: `EDITORIAL` e montado na importacao, e a publicacao da virada (promovida na
#: T124b) le este numero.
CASAS_DO_TRADICIONAL = 42

#: Quantos meios-lances o log de uma partida de desafio pode ter.
#:
#: ⚠️ **Acima do teto e DADO INVALIDO, e nao "log grande"** (T057): o replay nao
#: se monta, e ⚠️ **o veredito que a pessoa viu permanece** — truncar o log nao
#: desfaz a resolucao nem o XP.
#:
#: 120 e o numero do `data-model.md`. Ele e folgado para os dois jogos de hoje —
#: o Pontinhos pequeno tem 31 tracos ao todo, e uma partida de damas de desafio
#: comeca de um molde, ja perto do fim.
TETO_DE_LOG_PADRAO = 120

# ── Os dois botoes da GERACAO, e por que eles sao por tipo ───────────────────
#
# ⚠️ **Medido em 10/09/2026, depois de a primeira execucao real nao gerar NENHUM
# desafio de Pontinhos em quatro dias.** Os dois tipos falhavam, e por motivos
# opostos:
#
#     pontinhos_fechar_caixas    → 0 candidatos com preparo 8; **1 com preparo 14**
#     pontinhos_chegar_ao_placar → 0 candidatos com teto 12;   **1 com teto 34**
#
# ⛔ Um numero global nao serve para os dois. *"Feche 4 caixas em 2 turnos"* falha
# porque um tabuleiro com so 8 tracos **nao tem cadeia de 4 caixas para fechar** —
# nao adianta procurar por mais tempo, a posicao nao existe. Ja *"chegue a 7 de
# 12 caixas"* tem a janela da **partida inteira**, e 12 lances nao chegam la de
# jeito nenhum: a solucao medida usa 22.
#
# ⚠️ E o mesmo `nu_maximo_de_meios_lances` vale para a REGUA. Medir com um teto maior
# que o da geracao faria os mascotes resolverem desafios que o gerador nao
# conseguiu montar, e a taxa descreveria uma tarefa diferente da publicada.
#
# ═══════════════════════════════════════════════════════════════════════════
# ⚠️ A PALAVRA "LANCE" VALE DUAS COISAS AQUI, E O NOME DIZ QUAL
# ═══════════════════════════════════════════════════════════════════════════
#
# **Meio-lance** e uma entrada da fita: o laco de `_resolver` anda uma volta por
# lance, seja de quem for. **Lance do jogador** e so a vez de quem resolve.
#
#     nu_maximo_de_meios_lances  → MEIOS-lances (os dois lados)  ← este
#     nu_meios_lances_solucao    → MEIOS-lances (o tamanho do gabarito)
#     js_chegada["lances"]       → lances DO JOGADOR (o que a pessoa le)
#
# ⛔ **Nas damas a alternancia e estrita, entao 12 meios-lances sao ~6 lances de
# quem joga.** No Pontinhos nem isso: quem fecha caixa joga de novo, e 12
# meios-lances podem ser 9 de um lado e 3 do outro.
#
# ⚠️ **O nome era `nu_maximo_de_lances` ate 12/09/2026**, e a confusao era real:
# o dono leu "teto de 12" como "doze lances do usuario" — o dobro do que e —, e
# eu ja tinha caido na mesma armadilha em 11/09 lendo a solucao media. Renomear
# custou um `sed`; a ambiguidade ja custou duas leituras erradas.
#: ⛔ **20 desde 26/09/2026, e o numero e a metade de cima da FAIXA DO HUB** —
#: ver `MINIMO_DE_MEIOS_LANCES_PADRAO` logo abaixo, onde a decisao esta contada.
#: Era **12**, e o 12 nao vinha de decisao nenhuma: era o padrao que cada tipo
#: novo herdava sem medir. ⚠️ Subir o teto **afrouxa** (admite gabarito mais
#: longo), entao ele nao cria dia descoberto — quem cria e o piso.
MAXIMO_DE_MEIOS_LANCES_PADRAO = 20

#: O PISO do gabarito, em meios-lances. ⛔ **Zero quer dizer "sem piso"**, que e
#: o comportamento de sempre.
#:
#: ⛔ **Ele existe porque o teto sozinho nunca alongou desafio nenhum**, e essa
#: licao custou tres tentativas. O dono relatou em 11/09/2026:
#:
#: > *"Todos sao resolviveis em 3 lances no total. O usuario entra pra resolver
#: > um desafio e nao joga praticamente nada. Consegue resolve-los em uns 10
#: > segundos e sai do App?"*
#:
#: ⚠️ **As duas primeiras correcoes mexeram no ACERVO** — cortaram os moldes
#: curtos da lista — e as duas reincidiram. O motivo e aritmetico: o gerador pede
#: 3 candidatos e fica com o primeiro que cabe na janela, e **o mais curto cabe
#: sempre**. Cortar a lista so muda qual e o mais curto que sobrou. Em 16/09/2026
#: o acervo do `damas_coroar` foi trocado inteiro e **42% dele ainda resolvia em
#: 2 lances do jogador**.
#:
#: ⚠️ **E aumentar `js_chegada["lances"]` tambem nao alonga** — medido em 11/09:
#: as linhas de 6, 8 e 10 lances sairam identicas **inclusive no tempo de
#: geracao**, porque o gerador nao descarta candidato nenhum por causa delas. Sao
#: a mesma tarefa com um numero maior escrito na frase.
#:
#: ⛔ **DEIXOU DE SER ZERO EM 26/09/2026: A FAIXA E DO HUB, E NAO DE UM TIPO.**
#:
#: O piso nasceu em 16/09 e foi declarado **em um tipo so** (`damas_coroar`),
#: porque cada variante precisava ser medida antes. Em 26/09 o dono corrigiu a
#: leitura de que o pedido fosse do `damas_coroar`:
#:
#: > *"eu falei no geral, em qualquer jogo ou modalidade. O que eu quis dizer e
#: > que os desafios devem ser longos o suficiente para prender minimamente o
#: > usuario no App. Entrar no App para ficar 10 segundos vai gastar mais tempo
#: > iniciando o App do que jogando em si. Tambem nao pode ser tao longo quanto
#: > uma partida cheia."*
#:
#: ✅ **A faixa escolhida por ele e de 5 a 10 lances do jogador** — nas damas,
#: **9 a 20 meios-lances**, que sao este piso e o teto acima. Ela vale para todo
#: desafio do hub; tipo que queira ser mais estreito declara o seu (o
#: `damas_coroar` tem pisos 12 e 16), e ⛔ ninguem declara mais **frouxo** sem
#: medicao ao lado.
#:
#: ⚠️ **A escolha foi medida, e nao estimada.** A maratona do gerador (18 a
#: 26/09) varreu 4.881 posicoes por tipo; nesta faixa sobram **2.324 a 2.911**
#: moldes por variante do `damas_sacrificio` e **237** do `capturar_multipla`, e
#: o `damas_sobreviver` nao e afetado — a solucao dele cai sempre em 15
#: meios-lances, porque *"sobreviva N lances"* cumpre no lance exato e em nenhum
#: outro. A medicao inteira esta em `docs/historico_decisoes.md`, 2026-09-26 (4).
#:
#: ⛔ **O Pontinhos NAO herda este piso** — ver `SEM_PISO_NO_PONTINHOS` abaixo.
MINIMO_DE_MEIOS_LANCES_PADRAO = 9

#: ⛔ **O PONTINHOS FICA FORA DO PISO, POR DECISAO DO DONO (26/09/2026).** O `0`
#: tem nome para nao passar por esquecimento.
#:
#: ⚠️ **O motivo e observacao dele, e nao uma pendencia de medicao:**
#:
#: > *"deixe os Pontinhos da forma que esta hoje. La os desafios estao sendo
#: > gerados de uma forma mais interessante. Nao tenho visto tantos problemas la.
#: > Como o tabuleiro ainda e pequeno os desafios nao ficam extremamente longos e
#: > tambem nao tem saido muito curtos."*
#:
#: ✅ **O tabuleiro pequeno ja faz o trabalho que o piso faria.** O 4x3 tem 31
#: lances possiveis ao todo: nao ha espaco para o desafio de dez segundos de um
#: lado nem para a partida cheia do outro. O piso existe para o problema que as
#: damas tem, e o Pontinhos nao tem.
#:
#: ⚠️ **E duas razoes tecnicas dizem o mesmo, se um dia alguem quiser ligar:**
#:
#: 1. ⛔ **Aqui a conversao meio-lance → lance do jogador NAO e 2:1.** Quem fecha
#:    caixa joga de novo, entao quatro caixas em quatro lances seguidos sao um
#:    turno so. A faixa do dono esta em **lances do jogador**, e traduzi-la exige
#:    saber quantos lances extras o fechamento dara — que nao e constante.
#: 2. ⛔ **Duas variantes nao caberiam por aritmetica**, e o cadeado
#:    `test_o_piso_nunca_passa_da_JANELA_DA_FRASE` acusa: `pontinhos_nao_entregar`
#:    promete 4 lances (no maximo 7 meios-lances) e `pontinhos_paciencia` promete
#:    3 (no maximo 5). Com piso 9 elas **nunca** gerariam candidato, e o log diria
#:    so *"sem candidato"* — ⚠️ que e um buraco na fila que a pessoa ve na tela,
#:    como a variante de seis lances do `damas_coroar` em 18/09.
#:
#: ⛔ **Nao se liga o piso aqui sem medir com
#: `scripts/medir_variantes_do_editorial.py`** e sem o dono voltar atras no que
#: disse acima. As duas coisas, e nao uma.
SEM_PISO_NO_PONTINHOS = 0

#: ⛔ **E o TETO de hoje do Pontinhos, pela mesma decisao e pelo mesmo motivo.**
#:
#: ⚠️ **Sem esta linha, "deixar como esta" teria mudado o Pontinhos em silencio.**
#: O teto padrao subiu de 12 para 20 em 26/09 junto com o piso; os tipos do
#: Pontinhos que **nao declaravam teto** herdariam o 20 e passariam a admitir
#: gabarito mais longo do que o que o dono disse estar bom. Fixar o 12 aqui e o
#: que faz a mudanca ser das damas, e so delas.
#:
#: ⚠️ **`pontinhos_cadeia_longa` e `pontinhos_chegar_ao_placar` nao usam esta
#: constante**: as duas ja declaram **34**, de proposito (a cadeia longa precisa da
#: partida quase inteira para existir). Elas ficam como estao.
MAXIMO_DE_HOJE_NO_PONTINHOS = 12

LANCES_DE_PREPARO_PADRAO = 8


@dataclass(frozen=True, slots=True)
class Publicacao:
    """Como um tipo vai ao ar nesta safra.

    Atributos:
        parametros: os numeros que a receita consome (`{"caixas": 4}`).
        ic_chegada_encerra_partida: cumprir o objetivo **acaba o jogo**?
        co_versao_minima: a versao de aplicativo que sabe desenhar este tipo.
        nu_teto_log: o teto de meios-lances do log.
        medidas: `(parametros) -> linhas de tb003_feito_desafio`.
        co_personagens: a que adversarios o tipo se restringe.
    """

    parametros: Mapping[str, Any]
    ic_chegada_encerra_partida: bool
    medidas: Callable[[Mapping[str, Any]], list[dict[str, Any]]]
    co_versao_minima: str = VERSAO_MINIMA_DOS_TIPOS_FUNDADORES
    nu_teto_log: int = TETO_DE_LOG_PADRAO
    nu_maximo_de_meios_lances: int = MAXIMO_DE_MEIOS_LANCES_PADRAO

    #: O piso do gabarito, em MEIOS-lances. Zero = sem piso.
    #:
    #: ⚠️ **E o irmao do teto, e os dois se leem na mesma unidade:** `9` aqui sao
    #: ~5 lances de quem resolve, porque nas damas a alternancia e estrita.
    #: ⛔ Um piso ACIMA do teto nunca gera — ha cadeado para isso.
    nu_minimo_de_meios_lances: int = MINIMO_DE_MEIOS_LANCES_PADRAO

    nu_lances_de_preparo: int = LANCES_DE_PREPARO_PADRAO

    #: A que adversarios este tipo se restringe. `None` = o rodizio dos quatro.
    #:
    #: ⛔ **Existe porque nem todo desafio cabe contra todo mundo**, e isso so
    #: apareceu com a cadeia longa (12/09/2026): contra o Magno ela e
    #: **impossivel** — medido, 0 de 30 posicoes —, porque vencer no Pontinhos e
    #: partir o tabuleiro em cadeias curtas, o oposto do que o desafio pede.
    #:
    #: ⚠️ **Restringir nao e enfraquecer o adversario**: o personagem publicado
    #: continua jogando no nivel dele, com a semente publicada. O que muda e de
    #: qual lista o rodizio do dia sorteia.
    co_personagens: tuple[str, ...] | None = None

    #: O acervo de moldes PROPRIO desta variante. `None` = o da receita.
    #:
    #: ⚠️ **`None` e o caminho normal**, e nao uma ausencia: a variante que so
    #: troca um numero da mesma tarefa usa o acervo da receita
    #: (`tipos_de_desafio.Receita.moldes`), e nada muda para ela.
    #:
    #: ⛔ **Existe porque um acervo so nem sempre serve as variantes de um tipo**
    #: (decisao do dono, 30/09/2026). No `damas_capturar_multipla`, na faixa de 9 a
    #: 20 meios-lances, a maratona deu 237 moldes para duas pecas e 2 para tres:
    #: o acervo que alonga uma variante esvazia a outra.
    #:
    #: ⚠️ **So vale para tipo que usa molde** (as damas). O Pontinhos parte de
    #: autoplay e ignoraria a lista calado - por isso ha cadeado recusando acervo
    #: proprio em tipo cuja receita nao tem moldes.
    moldes: tuple[str, ...] | None = None


# ═══════════════════════════════════════════════════════════════════════════
# OS ALVOS QUE NAO VEM DAQUI: `acima_do_guloso` e o material das damas
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Sao dois mecanismos com a mesma forma, e um deles e novo (14/09/2026).**
# O editorial publica uma variante escrita em vocabulario **relativo**, e quem a
# traduz para numero absoluto e quem tem a posicao na mao — o gerador.
#
#     acima_do_guloso: 2   →   caixas: G + 2          (mede-se o guloso)
#     capturar: 3          →   resta_ao_adversario: A - 3   (contam-se as pecas)
#     entregar: 1          →   resta_a_voce:        M - 1   (idem)
#
# ⛔ **Por que o segundo precisou existir.** O `damas_sacrificio` pede *"troque
# uma peca por tres"*, e isso e uma afirmacao sobre **quanto sobrou dos dois
# lados**. Escrever `material_restante <= 4` a mao no editorial valeria para um
# molde e mentiria em todos os outros: os moldes pescados de partidas reais tem
# material de 5 a 12 pecas por lado, entao um teto fixo publicaria ora um desafio
# impossivel, ora um que ja nasce cumprido. ⚠️ **E nenhum dos dois daria erro** —
# o impossivel vira dia descoberto semanas depois, e o cumprido vira desafio de
# um toque.

#: A chave cujo numero e **relativo a posicao**, e nao absoluto.
#:
#: ⚠️ **Vocabulario interno.** O que vai na frase e sempre o numero absoluto
#: (*"capture 7 ou mais"*); quem joga nunca ve a palavra "guloso", que seria
#: ininteligivel — ele nao sabe o que um jogador guloso faria naquela posicao.
CHAVE_RELATIVA_AO_GULOSO = "acima_do_guloso"

#: Quantas pecas do adversario o desafio pede que se tire do tabuleiro.
#:
#: ⚠️ **Tambem e vocabulario interno**, e pela mesma razao: a frase diz *"capture
#: 3 de Pita"*, e a clausula diz `material_do_adversario <= A - 3`. Quem joga ve
#: o que fez; o juiz conta o que sobrou.
CHAVE_CAPTURAR = "capturar"

#: Quantas pecas **proprias** o desafio admite perder — e, no sacrificio, EXIGE.
#:
#: ⛔ **E ela que faz o sacrificio ser sacrificio.** Sem esta clausula o tipo e
#: `damas_capturar_multipla` com outro nome: capturar tres sem dar nada e o
#: desafio que ja esta no ar desde 12/09/2026.
CHAVE_ENTREGAR = "entregar"

#: Um `G` plausivel, para as conferencias que rodam SEM uma posicao.
#:
#: ⚠️ **Nao e um padrao de producao.** Ele existe so para que um teste consiga
#: perguntar *"as medidas desta variante fecham em 1000?"* sem ter de gerar um
#: candidato de verdade. ⛔ O valor publicado nunca passa por aqui: ele sai do
#: guloso medido na propria posicao.
GULOSO_DE_EXEMPLO = 5

#: Um material plausivel, pelo mesmo motivo e com a mesma ressalva.
#:
#: ⚠️ **E o tabuleiro CHEIO (12 x 12), de proposito**, e nao a media dos moldes.
#: O cadeado que mais depende deste numero e o de *"ninguem cumpre sem jogar"*
#: (`test_tipos_propostos.py`), e ele avalia a chegada contra as medidas de quem
#: ainda nao fez um lance — onde o material tambem esta cheio. ⛔ Com dois numeros
#: diferentes o teste continuaria verde, mas por comparar duas posicoes que nao
#: existem juntas: passaria a provar menos do que o nome dele promete.
MATERIAL_DE_EXEMPLO = (12, 12)

#: Um `L` plausivel - os lances de quem resolve na solucao oficial - para as
#: mesmas conferencias SEM posicao (T049t). ⛔ Como os dois de cima, nunca vai a
#: producao: o job o conta na solucao do candidato
#: (`medidas_de_saida.lances_do_solucionador`).
LANCES_DA_SOLUCAO_DE_EXEMPLO = 5

#: Quantas pecas encostadas A MAIS a variante do `quatro_encostadas` pede.
#:
#: ⚠️ **Vocabulario interno, como `capturar`**: a frase diz *"venca com 9 pecas
#: encostadas"* (o absoluto), e o editorial escreve so o `a_mais`. O absoluto e
#: o que ja esta encostado na posicao publicada mais isto (R-22, regra 3 do
#: catalogo) - um 9 fixo nasceria cumprido numa posicao com 9 encostadas, e
#: impossivel numa com 2.
CHAVE_A_MAIS_ENCOSTADAS = "a_mais"

#: A chave, nos parametros efetivos, com as pecas encostadas DE QUEM RESOLVE na
#: posicao publicada. Os tipos do Quatro a usam como o piso da faixa de
#: `pecas_encostadas` (ver `_medidas_do_quatro`).
ENCOSTADAS_NA_POSICAO = "encostadas_na_posicao"

#: Quantas pecas encostadas a mais, sobre as da posicao, dao a parcela cheia de
#: `pecas_encostadas` nos tipos do Quatro que nao pedem um numero delas.
#:
#: ⚠️ **E um ponto de partida, e nao uma medicao** (T115, 20/10/2026): numa
#: vitoria de cinco lances a pessoa poe cinco pecas, e quatro encostadas a mais
#: e jogar junto quase todo lance. A regua da T117 nao mexe nele (ela mede se o
#: desafio e resolvivel, e nao o XP); quem o recalibra e a leitura dos extratos
#: depois que o tipo for ao ar.
ENCOSTADAS_PARA_NOTA_CHEIA = 4

#: Um `E` plausivel - as encostadas de quem resolve na posicao - para as
#: conferencias SEM posicao. ⛔ Como os de cima, nunca vai a producao: o job o
#: conta na posicao do candidato.
ENCOSTADAS_DE_EXEMPLO = 4

#: A chave, nos parametros efetivos, com a distancia da figura na posicao
#: publicada (`figuras_quatro.distancia`). Fica ao lado do prazo que saiu dela,
#: para o Raio-X e a regua lerem de onde o M veio.
DISTANCIA_DA_FIGURA = "distancia_da_figura"

#: Uma distancia plausivel para as conferencias SEM posicao. ⛔ Nunca vai a
#: producao: o job a mede na posicao do candidato.
DISTANCIA_DE_EXEMPLO = 4


def alvo_sai_da_posicao(parametros: Mapping[str, Any]) -> bool:
    """Esta variante calcula o alvo a partir da posicao?"""
    return CHAVE_RELATIVA_AO_GULOSO in parametros


def alvo_sai_do_material(parametros: Mapping[str, Any]) -> bool:
    """Esta variante calcula o alvo contando as pecas do tabuleiro?"""
    return CHAVE_CAPTURAR in parametros or CHAVE_ENTREGAR in parametros


def alvo_sai_das_encostadas(parametros: Mapping[str, Any]) -> bool:
    """Esta variante calcula o alvo contando as pecas encostadas da posicao?"""
    return CHAVE_A_MAIS_ENCOSTADAS in parametros


def alvo_sai_da_figura(parametros: Mapping[str, Any]) -> bool:
    """Esta variante calcula o PRAZO pela distancia da figura na posicao?"""
    return figuras_quatro_mod.CHAVE_FOLGA_DA_FIGURA in parametros


class MaterialInsuficiente(ValueError):
    """A posicao nao tem pecas suficientes para o que a variante pede.

    ⚠️ **Nao e defeito: e uma posicao que nao serve.** Pedir *"capture 3"* num
    molde onde o adversario tem duas pecas produziria a clausula
    `material_do_adversario <= -1`, que nenhuma partida cumpre — e o sintoma
    chegaria como **dia descoberto**, semanas depois, sem uma linha de log
    apontando para a causa.

    ⛔ Por isso ela sobe, e quem chama decide: o gerador **descarta a tentativa**
    e tenta outro molde (ha centenas), e o script de pescaria conta o descarte
    como motivo, em vez de o confundir com *"o Sagaz nao resolveu"*.
    """


def parametros_efetivos(
    parametros: Mapping[str, Any],
    *,
    guloso: int | None = None,
    material: tuple[int, int] | None = None,
    encostadas: int | None = None,
    distancia: int | None = None,
) -> dict[str, Any]:
    """Os numeros que a **receita** consome, com o alvo ja resolvido.

    Args:
        parametros: os do editorial.
        guloso: quantas caixas um jogador que nunca recusa uma caixa faz nesta
            posicao (`G`). So e lido nas variantes de `acima_do_guloso`.
        material: `(minhas_pecas, pecas_do_adversario)` na posicao publicada. So
            e lido nas variantes de `capturar`/`entregar`.
        encostadas: as pecas encostadas de quem resolve na posicao publicada
            (`E`), so no Quatro em Linha. Quando vem, entra nos parametros como
            [ENCOSTADAS_NA_POSICAO] (o piso da faixa das medidas de saida); nas
            variantes de `a_mais`, e tambem o que vira o alvo absoluto `pecas`.
        distancia: a distancia da figura na posicao publicada
            (`figuras_quatro.distancia`), so no "Forme a figura". Vira o prazo:
            `lances = distancia + folga`.

    Returns:
        Um dicionario com os numeros **absolutos** que `Receita.montar` espera.

    Raises:
        MaterialInsuficiente: a posicao nao comporta o que a variante pede.
        TypeError: a variante e relativa e o valor de referencia nao veio.
        ValueError: a variante de `a_mais` pede menos de uma peca a mais - o
            desafio nasceria cumprido na posicao publicada.

    ⛔ **A traducao mora aqui, e num lugar so.** Ela era uma linha solta no laco
    do gerador; quando as medidas de saida passaram a precisar do mesmo numero,
    havia duas contas para manter iguais — e uma discordancia entre elas
    publicaria uma frase pedindo 7 com a nota calibrada para outro alvo, sem erro
    nenhum.
    """
    if alvo_sai_da_posicao(parametros):
        if guloso is None:
            raise TypeError(
                "esta variante e relativa ao guloso e nenhum `guloso=` foi dado"
            )
        return {"caixas": guloso + parametros[CHAVE_RELATIVA_AO_GULOSO]}

    if alvo_sai_do_material(parametros):
        if material is None:
            raise TypeError(
                "esta variante e relativa ao material e nenhum `material=` foi dado"
            )
        meu, do_adversario = material
        # ⚠️ Os relativos ficam no dicionario **junto** com os absolutos: e deles
        # que a frase se serve (*"troque 1 por 3"*), enquanto a clausula consome
        # os absolutos. Apagar os relativos aqui deixaria o enunciado sem numero.
        saida = dict(parametros)
        if CHAVE_CAPTURAR in parametros:
            quantas = parametros[CHAVE_CAPTURAR]
            if do_adversario < quantas:
                raise MaterialInsuficiente(
                    f"a variante pede capturar {quantas}, e o adversario tem "
                    f"{do_adversario} peca(s)"
                )
            saida["resta_ao_adversario"] = do_adversario - quantas
        if CHAVE_ENTREGAR in parametros:
            quantas = parametros[CHAVE_ENTREGAR]
            # ⛔ **O piso e 1, e nao 0.** Com `resta_a_voce: 0` a clausula seria
            # cumprida por quem ficou sem pecas — ou seja, por quem **perdeu a
            # partida**. Um desafio nao se cumpre perdendo.
            if meu - quantas < 1:
                raise MaterialInsuficiente(
                    f"a variante pede entregar {quantas}, e voce tem {meu} peca(s): "
                    "sobraria menos de uma"
                )
            saida["resta_a_voce"] = meu - quantas
        return saida

    saida = dict(parametros)
    # ⚠️ Daqui para baixo so o Quatro em Linha: as variantes do Pontinhos e das
    # damas nunca passam `encostadas`, e para elas a saida e a de sempre.
    if alvo_sai_das_encostadas(parametros):
        if encostadas is None:
            raise TypeError(
                "esta variante e relativa as pecas encostadas e nenhum "
                "`encostadas=` foi dado"
            )
        a_mais = parametros[CHAVE_A_MAIS_ENCOSTADAS]
        # ⛔ Zero a mais seria "venca com as encostadas que voce ja tem": a
        # clausula de pecas valeria antes do primeiro lance, e o desafio viraria
        # "venca" com outra frase.
        if a_mais < 1:
            raise ValueError(f"a variante pede {a_mais} peca(s) encostada(s) a mais")
        saida["pecas"] = encostadas + a_mais
    if alvo_sai_da_figura(parametros):
        if distancia is None:
            raise TypeError(
                "esta variante e relativa a distancia da figura e nenhuma "
                "`distancia=` foi dada"
            )
        # ⚠️ O prazo e ABSOLUTO na frase (*"forme a figura em ate 6 lances"*), e
        # a folga fica nos parametros so como registro de qual variante foi.
        saida["lances"] = distancia + parametros[figuras_quatro_mod.CHAVE_FOLGA_DA_FIGURA]
        saida[DISTANCIA_DA_FIGURA] = distancia
    if encostadas is not None:
        saida[ENCOSTADAS_NA_POSICAO] = encostadas
    return saida


#: As pecas que a POSICAO do xadrez poria nos parametros (T073: `espia`,
#: `espia2`, `alvo`, `come`, `comida`, `peca`), um codigo de exemplo em cada
#: espaco, so para a conferencia sem posicao (como o `L` de exemplo). ⚠️ No job
#: quem as poe e `job/posicoes_xadrez.py`, e o editorial nunca as guarda: elas
#: sao da posicao do dia. Desde a T078 (21/11/2026) os onze do xadrez estao no
#: ar, e os cadeados genericos de [EDITORIAL] montam a chegada e a frase de cada
#: um com estes parametros.
PECAS_DO_XADREZ_DE_EXEMPLO: dict[str, str] = {
    "espia": "cavalo",
    "espia2": "torre",
    "alvo": "bispo",
    "come": "cavalo",
    "comida": "peao",
    "peca": "peao",
    "minha": "bispo",
    "dele": "cavalo",
}


def parametros_para_conferencia(parametros: Mapping[str, Any]) -> dict[str, Any]:
    """Os parametros de uma variante quando nao ha posicao — so para conferir.

    ⚠️ As pecas do xadrez de exemplo ([PECAS_DO_XADREZ_DE_EXEMPLO]) entram por
    BAIXO: um parametro do editorial com o mesmo nome venceria. Nos outros
    jogos elas sobram, e nenhuma receita as le.
    """
    return {
        **PECAS_DO_XADREZ_DE_EXEMPLO,
        **parametros_efetivos(
            parametros,
            guloso=GULOSO_DE_EXEMPLO,
            material=MATERIAL_DE_EXEMPLO,
            encostadas=ENCOSTADAS_DE_EXEMPLO,
            distancia=DISTANCIA_DE_EXEMPLO,
        ),
        # ⚠️ O job poe `L` nos parametros na hora de publicar (T049t); a
        # conferencia sem posicao precisa de um tambem.
        PARAMETRO_LANCES_DA_SOLUCAO: LANCES_DA_SOLUCAO_DE_EXEMPLO,
    }


class TipoSemEditorial(ValueError):
    """O tipo tem receita e vetor, mas ninguem disse com que numeros publica-lo.

    ⚠️ **Falha alto de proposito.** Um padrao aqui — *"se nao souber, use 3"* —
    poria no ar um desafio cuja dificuldade ninguem escolheu, e ele pareceria
    igual aos outros na tela.
    """


# ═══════════════════════════════════════════════════════════════════════════
# As quatro linhas da safra de hoje
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Sao quatro porque sao quatro os tipos publicaveis** (receita E vetor). Os
# onze propostos em T049 entram aqui quando tiverem linha na dimensao, chave de
# i18n e vetor — e ha cadeado que falha se alguem os importar antes.


def _medidas_do_pontinhos_fechar_caixas(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """As tres linhas do exemplo do `data-model.md`, com o alvo por parametro.

    ⚠️ **`vr_max` e o proprio alvo do desafio**, e nao o total do tabuleiro:
    fechar quatro caixas quando o pedido eram quatro e nota cheia. Normalizar
    sobre as doze caixas do tabuleiro pagaria um terco a quem cumpriu o objetivo
    inteiro.
    """
    return [
        linha_de_faixa(
            "caixas_fechadas",
            nu_ordem=1,
            vr_peso="0.600",
            vr_min=0,
            vr_max=p["caixas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.400"),
        linha_so_medida("caixas_do_adversario", nu_ordem=3),
    ]


def _medidas_do_pontinhos_placar(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Chegar ao placar: o merito e o placar, e a economia de lances pesa menos."""
    return [
        linha_de_faixa(
            "caixas_fechadas",
            nu_ordem=1,
            vr_peso="0.700",
            vr_min=0,
            vr_max=p["caixas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.300"),
        linha_so_medida("caixas_do_adversario", nu_ordem=3),
    ]


def _medidas_da_cadeia_longa(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Cadeia longa: o merito e a MAIOR cadeia, e o placar aparece sem pontuar.

    ⚠️ **`vr_max` e o proprio alvo**, como nos outros tipos: capturar seis quando
    se pediam seis e nota cheia. ⛔ Normalizar sobre as doze caixas do tabuleiro
    pagaria metade a quem cumpriu o objetivo inteiro.

    ⚠️ **`caixas_fechadas` entra sem peso**, de proposito. Ela e o placar da
    partida, e este desafio **nao e sobre o placar** — quem faz nove caixas em
    cadeias de duas nao cumpriu nada. Ela fica no extrato porque o Raio-X a
    mostra, e porque e ela que explica a diferenca entre as duas coisas.
    """
    return [
        linha_de_faixa(
            "maior_cadeia_capturada",
            nu_ordem=1,
            vr_peso="0.700",
            vr_min=0,
            vr_max=p["caixas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.300"),
        linha_so_medida("caixas_fechadas", nu_ordem=3),
    ]


# ═══════════════════════════════════════════════════════════════════════════
# ⚠️ OS QUATRO TIPOS DE PONTINHOS DE 14/09, E A ARMADILHA DA DIRECAO
# ═══════════════════════════════════════════════════════════════════════════
#
# ⛔ **A direcao de cada feito e GLOBAL, e vem do catalogo** — `lances_do_jogador`
# e `menor_melhor` para o app inteiro, porque em quase todo desafio economizar
# lance e merito.
#
# ⚠️ **Nos dois tipos de "aguente" isso se INVERTE**, e a inversao nao tem como
# ser escrita: em `nao_entregar` e `paciencia`, quem resiste **mais** lances joga
# **melhor**. Pontuar `lances_do_jogador` ali pagaria mais a quem aguentou menos.
#
# ✅ **A saida e nao pontua-la nesses dois** (`linha_so_medida`, peso zero): ela
# continua no extrato e no Raio-X, que e onde ela explica o que aconteceu, e o
# peso inteiro vai para a medida que **e** o objetivo.
#
# ⛔ **A alternativa — mudar `co_direcao` no catalogo — esta descartada**, e o
# motivo e que ela quebraria os cinco tipos em que economizar lance e merito de
# verdade. A direcao e do FEITO, nao do desafio.


def _medidas_do_pontinhos_nao_entregar(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Nao entregar: o merito e o zero do adversario, e so ele pontua.

    ⚠️ **A faixa vai de 0 ate o numero de lances pedidos**, e nao ate as doze
    caixas do tabuleiro: em `lances` lances o adversario nao teria como fechar
    doze, e normalizar por um maximo inalcancavel faria quase todo mundo tirar
    nota quase cheia — inclusive quem entregou tudo o que dava.
    """
    return [
        linha_de_faixa(
            "caixas_do_adversario",
            nu_ordem=1,
            vr_peso="1.000",
            vr_min=0,
            vr_max=p["lances"],
        ),
        # ⛔ Peso zero, e nao esquecimento — ver o bloco acima sobre a direcao.
        linha_so_medida("lances_do_jogador", nu_ordem=2),
        linha_so_medida("caixas_fechadas", nu_ordem=3),
    ]


def _medidas_do_pontinhos_economia(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Economia de lances: aqui `lances_do_jogador` pontua, e pesado.

    ⚠️ **E o unico tipo em que a economia E o objetivo**, entao ela leva mais
    peso que nos outros (0,500 contra os 0,300/0,400 habituais). ⛔ O alvo de
    caixas continua pontuando: sem ele, quem nao fechasse nada tiraria nota
    cheia por ter gasto zero lance.
    """
    return [
        linha_de_faixa(
            "caixas_fechadas",
            nu_ordem=1,
            vr_peso="0.500",
            vr_min=0,
            vr_max=p["caixas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.500"),
        linha_so_medida("caixas_do_adversario", nu_ordem=3),
    ]


def _medidas_do_pontinhos_troca(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Troca favoravel: as DUAS metades do objetivo pontuam, e em partes iguais.

    ⚠️ **E o unico tipo em que `caixas_do_adversario` tem peso ao lado de outra
    medida**, e e isso que descreve a tarefa: fechar muito cedendo pouco. ⛔ Dar
    o peso so ao que se fecha faria o tipo virar `chegar_ao_placar`.

    ⚠️ **O teto da faixa do que se cede e `ceder + 1`**, e nao `ceder`: com o
    teto no proprio alvo, quem cedesse exatamente o permitido tiraria **zero**
    naquela parcela, e ele **cumpriu** o desafio. O `+1` poe o zero da nota uma
    caixa depois do limite, que e onde o desafio de fato falha.
    """
    return [
        linha_de_faixa(
            "caixas_fechadas",
            nu_ordem=1,
            vr_peso="0.500",
            vr_min=0,
            vr_max=p["ganhar"],
        ),
        linha_de_faixa(
            "caixas_do_adversario",
            nu_ordem=2,
            vr_peso="0.500",
            vr_min=0,
            vr_max=p["ceder"] + 1,
        ),
        linha_so_medida("lances_do_jogador", nu_ordem=3),
    ]


def _medidas_do_pontinhos_paciencia(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Paciencia: as duas medidas do objetivo tem direcao INVERTIDA aqui.

    ⛔ **Nenhuma das duas pode pontuar, e por motivos opostos:**

      · `caixas_fechadas` e `maior_melhor` no catalogo, e aqui fechar caixa
        **quebra** o desafio — pontua-la pagaria exatamente o erro;
      · `lances_do_jogador` e `menor_melhor`, e aqui aguentar mais e melhor.

    ✅ Sobra `caixas_do_adversario`, que e a unica cuja direcao do catalogo
    coincide com a do desafio: nao ceder e melhor, aqui e em toda parte.

    ⚠️ **Peso 1,000 numa medida so nao e preguica**: este desafio e binario por
    natureza — ou voce atravessou os lances sem mexer no placar, ou nao. A
    gradacao que existe e *quanto* se cedeu ao falhar, e e ela que a faixa mede.
    """
    return [
        linha_de_faixa(
            "caixas_do_adversario",
            nu_ordem=1,
            vr_peso="1.000",
            vr_min=0,
            vr_max=p["lances"],
        ),
        linha_so_medida("caixas_fechadas", nu_ordem=2),
        linha_so_medida("lances_do_jogador", nu_ordem=3),
    ]


def _medidas_do_damas_coroar(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Coroar: o merito e a dama, e o material que sobrou aparece sem pontuar."""
    return [
        linha_de_faixa(
            "damas_coroadas",
            nu_ordem=1,
            vr_peso="0.600",
            vr_min=0,
            vr_max=p["damas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.400"),
        linha_so_medida("material_do_adversario", nu_ordem=3),
    ]


def _medidas_do_damas_captura(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Captura multipla: o merito e o tamanho da maior captura.

    ⚠️ `capturas_extras` entra com peso zero e nao por acaso: ela e a medida
    **irma**, e mostra-la ao lado explica a nota — *"voce fez uma de tres e mais
    duas simples"* — sem que a nota dependa dela.
    """
    return [
        linha_de_faixa(
            "maior_captura",
            nu_ordem=1,
            vr_peso="0.700",
            vr_min=0,
            vr_max=p["pecas"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.300"),
        linha_so_medida("capturas_extras", nu_ordem=3),
    ]


def _medidas_do_damas_sacrificio(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Sacrificio: o merito e o que sumiu do adversario.

    ⛔ **`material_restante` NAO PODE PONTUAR AQUI, e a razao e a mesma da
    `pontinhos_paciencia`: a direcao do catalogo esta VIRADA em relacao a do
    desafio.** No catalogo ela e `maior_melhor` — em quase todo desafio de damas
    conservar peca e bom. ⚠️ **Neste tipo perder peca e EXIGIDO**: e ela que faz o
    sacrificio ser sacrificio, e pontua-la pagaria exatamente a quem nao
    sacrificou nada.

    ⚠️ **A faixa vai do estado de PARTIDA ao ALVO, e nao de zero ao alvo.** As
    outras faixas do editorial comecam em zero porque medem coisa que so cresce
    (caixas fechadas, damas coroadas); esta mede o que **sobrou** do adversario,
    que comeca cheio e diminui:

        vr_min = resta_ao_adversario   →  cumpriu o pedido       nota 1,0
        vr_max = resta + capturar = A  →  nao comeu nada         nota 0,0

    ⚠️ `menor_melhor` inverte a conta em `extrato_xp`, e comer **mais** do que o
    pedido cai fora da faixa pelo lado bom — o `_clamp` segura em 1,0.

    ⛔ **E `A` sai dos parametros, nunca de um numero escrito aqui:** quem publica
    e o gerador, com `resta_ao_adversario` ja calculado na posicao do dia.
    """
    return [
        linha_de_faixa(
            "material_do_adversario",
            nu_ordem=1,
            vr_peso="0.700",
            vr_min=p["resta_ao_adversario"],
            vr_max=p["resta_ao_adversario"] + p["capturar"],
        ),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.300"),
        linha_so_medida("material_restante", nu_ordem=3),
    ]


def _medidas_do_damas_sobreviver(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Sobreviver: o merito e o material que ficou de pe.

    ⛔ **AS OUTRAS DUAS MEDIDAS FICAM COM PESO ZERO, e cada uma por um motivo
    diferente — nenhum deles e falta de ideia:**

      · `lances_do_jogador` e `menor_melhor` no catalogo, e aqui **aguentar mais
        e melhor**. E a direcao virada da `pontinhos_paciencia`, no outro jogo;

      · `material_do_adversario` e `menor_melhor`, e a direcao ate **coincide** —
        comer peca nao quebra este desafio. ⛔ **Mas pontua-la pagaria pelo
        comportamento que faz falhar.** Foi o que a regua mostrou em 15/09/2026:
        quem joga para vencer troca pecas, e trocar pecas estando atras e como se
        perde. ⚠️ *"Resistir nao e vencer"* — e o XP nao pode dizer o contrario
        do enunciado.

    ✅ Sobra `material_restante`, que e `maior_melhor` no catalogo e aqui tambem.
    Peso 1,000 numa medida so nao e preguica: como a paciencia, este desafio e
    **binario por natureza** — ou voce aguentou os lances dentro do teto de
    perdas, ou nao. A gradacao que existe e *quanto* material sobrou.

    ⚠️ **E o topo da faixa e o PISO do desafio** (`resta_a_voce = M - entregar`),
    como o alvo e o topo em `damas_coroar`: quem cumpre leva a parcela cheia, e
    quem fica abaixo gradua entre 0 e 1. ⛔ Nao adianta pedir mais que o piso —
    o `_clamp` segura em 1,0, e o desafio ja estaria cumprido de qualquer jeito.
    """
    return [
        linha_de_faixa(
            "material_restante",
            nu_ordem=1,
            vr_peso="1.000",
            vr_min=0,
            vr_max=p["resta_a_voce"],
        ),
        linha_so_medida("lances_do_jogador", nu_ordem=2),
        linha_so_medida("material_do_adversario", nu_ordem=3),
    ]


def _faixa_das_encostadas(p: Mapping[str, Any], *, vr_peso: str) -> dict[str, Any]:
    """A parcela de `pecas_encostadas`: o merito visivel do Quatro (contrato §4).

    ⚠️ **A faixa parte do que JA estava encostado na posicao publicada**
    ([ENCOSTADAS_NA_POSICAO]), e nao de zero: uma posicao de meio de jogo ja tem
    pecas juntas, e uma faixa a partir de zero pagaria a quem nao fez nada a
    parte que o gerador ja trouxe pronta. E o mesmo raciocinio da faixa do
    `damas_capturar_multipla`, que vai do estado de partida ao alvo.

    O topo e o alvo da frase no `quatro_encostadas` (`pecas`, que o editorial
    calcula como `E + a_mais`); nos outros tipos, `E` mais
    [ENCOSTADAS_PARA_NOTA_CHEIA].

    ⚠️ No Pop Out uma peca pode sair do tabuleiro, e a pessoa pode terminar com
    MENOS encostadas que a posicao tinha: a nota fica em zero (o `_clamp` do
    extrato segura), e nao negativa.
    """
    piso = p[ENCOSTADAS_NA_POSICAO]
    topo = p["pecas"] if "pecas" in p else piso + ENCOSTADAS_PARA_NOTA_CHEIA
    return linha_de_faixa(
        "pecas_encostadas", nu_ordem=1, vr_peso=vr_peso, vr_min=piso, vr_max=topo
    )


def _medidas_do_quatro(
    criterio: str | None,
) -> Callable[[Mapping[str, Any]], list[dict[str, Any]]]:
    """As medidas de saida de um tipo do Quatro em Linha que nao e o `vencer_em_n`.

    Args:
        criterio: a medida que e o criterio da frase daquele tipo
            (`vitoria_diagonal` no "venca com uma diagonal"), exibida com peso
            zero. `None` nos tipos cujo criterio e o predicado `quatro_perdeu` ou
            so a vitoria: predicado nao e medida, e nao vai ao Raio-X.

    ⛔ **SO `pecas_encostadas` PONTUA, e cada uma das outras fica em zero por um
    motivo** (contrato §4, R-22):

      · `pecas_encostadas_do_adversario` - pelo mesmo motivo do
        `material_do_adversario` no `damas_sobreviver`: pontua-la pagaria o
        comportamento errado (desmanchar o jogo do adversario em vez de
        construir o seu);
      · `lances_do_jogador` - so e merito no `vencer_em_n`, em que a economia e
        a propria frase;
      · o criterio do tipo - ele ja decide se o desafio foi cumprido; pontua-lo
        tambem pagaria duas vezes a mesma coisa. ⚠️ No `quatro_sem_o_meio` ele e
        ate perigoso: `lances_na_coluna_central` e `maior_melhor` no catalogo, e
        com peso pagaria a quem jogou no meio, o contrario da frase.

    ⚠️ No `quatro_encostadas` o criterio E `pecas_encostadas`: ela pontua (e a
    faixa tem o alvo da frase como topo), e nao aparece duas vezes.
    """

    def medidas(p: Mapping[str, Any]) -> list[dict[str, Any]]:
        linhas = [
            _faixa_das_encostadas(p, vr_peso="1.000"),
            linha_so_medida("pecas_encostadas_do_adversario", nu_ordem=2),
            linha_so_medida("lances_do_jogador", nu_ordem=3),
        ]
        if criterio is not None and criterio != "pecas_encostadas":
            linhas.append(linha_so_medida(criterio, nu_ordem=4))
        return linhas

    return medidas


def _medidas_do_quatro_vencer_em_n(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Vencer em N: as encostadas pontuam, e a economia de lances tambem.

    ⚠️ **E o unico tipo do Quatro em que `lances_do_jogador` pesa**, porque aqui
    ele e a frase (contrato §4). A parcela e a de sempre do hub
    (`linha_da_economia_de_lances`, de `L` a `3L`), e nao uma faixa ate `N`: a
    pessoa so cumpre com `lances_do_jogador <= N`, entao toda resolucao ja caberia
    na faixa ate `N`, e a parcela nao separaria ninguem.

    ⚠️ **As encostadas continuam sendo o peso principal (0,6)**: vencer rapido e
    a condicao; vencer construindo e o merito que o tabuleiro mostra.
    """
    return [
        _faixa_das_encostadas(p, vr_peso="0.600"),
        linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.400"),
        linha_so_medida("pecas_encostadas_do_adversario", nu_ordem=3),
    ]


def _medidas_do_xadrez(
    criterio: str, chave_do_alvo: str | None
) -> Callable[[Mapping[str, Any]], list[dict[str, Any]]]:
    """As medidas de saida de um tipo do xadrez que se cumpre DENTRO da janela
    (T072 da spec 012; palpite de partida, a confirmar na regua).

    Args:
        criterio: a medida da frase (`capturas_da_espia`, `trocas_feitas`...).
        chave_do_alvo: o parametro com o K da frase (`capturas`, `xeques`), nos
            tipos de CONTAGEM; `None` nos de MARCO (chegar ao outro lado, comer
            o alvo, a troca, o mate), em que o criterio vale 0 ou 1.

    ⚠️ **O molde e o das damas** (`_medidas_do_damas_coroar`):

      · nos tipos de contagem, o numero do objetivo pesa 0,6 (faixa de 0 a K)
        e a economia de lances 0,4 (de `L` a `3L`, a parcela de sempre do hub);
      · nos de marco, o criterio nao separa ninguem que cumpriu (vale 1 para
        todos), e so a economia pesa; ele aparece com peso zero, no Raio-X.
    """

    def medidas(p: Mapping[str, Any]) -> list[dict[str, Any]]:
        if chave_do_alvo is None:
            return [
                linha_da_economia_de_lances(p, nu_ordem=1, vr_peso="1.000"),
                linha_so_medida(criterio, nu_ordem=2),
            ]
        return [
            linha_de_faixa(
                criterio,
                nu_ordem=1,
                vr_peso="0.600",
                vr_min=0,
                vr_max=p[chave_do_alvo],
            ),
            linha_da_economia_de_lances(p, nu_ordem=2, vr_peso="0.400"),
        ]

    return medidas


def _medidas_do_gamao(criterio: str) -> Callable[[Mapping[str, Any]], list[dict[str, Any]]]:
    """As medidas de saida de um tipo do gamao (spec 014, T052).

    ⚠️ **O molde e o dos tipos de MARCO do xadrez** (`_medidas_do_xadrez` com
    `chave_do_alvo=None`): o desafio fecha na vez em que se cumpre, e por isso a
    medida do tipo vale P para quase todo mundo que cumpriu e nao separa
    ninguem. O que separa e o merito do contrato
    (`contracts/desafio-gamao.md` §5): as jogadas usadas, menos e melhor - a
    economia de lances, de L (as do gabarito) a 3L, com peso 1. A medida do tipo
    aparece com peso zero, no Raio-X.
    """

    def medidas(p: Mapping[str, Any]) -> list[dict[str, Any]]:
        return [
            linha_da_economia_de_lances(p, nu_ordem=1, vr_peso="1.000"),
            linha_so_medida(criterio, nu_ordem=2),
        ]

    return medidas


def _publicacao_do_gamao(criterio: str, p_de_referencia: int) -> Publicacao:
    """A publicacao de um tipo do gamao.

    ⚠️ **P e J NAO saem daqui**: quem os escolhe e a calibracao, posicao a
    posicao (`job/calibracao_gamao.py`, `DECISOES-do-dono.md`
    §8zzzz105). Os parametros abaixo sao a REFERENCIA (a proposta que mais
    calibrou na medicao de 09/12/2026, com J = 5, o meio da faixa do contrato):
    servem aos cadeados que montam a chegada com os numeros do editorial, e
    nunca vao ao ar como tal.
    """
    return Publicacao(
        parametros={"p": p_de_referencia, "j": 5},
        nu_maximo_de_meios_lances=2 * JOGADAS_MAXIMAS_DO_GAMAO,
        # O desafio fecha no meio, e o app deixa a pessoa continuar a partida
        # (`DECISOES-do-dono.md` §8zzzz134). Ate 19/12/2026 era TRUE.
        ic_chegada_encerra_partida=False,
        medidas=_medidas_do_gamao(criterio),
        co_versao_minima=VERSAO_MINIMA_DO_GAMAO,
        co_personagens=PERSONAGENS_DO_GAMAO,
    )


def _medidas_do_xadrez_binario(
    clausula: str,
) -> Callable[[Mapping[str, Any]], list[dict[str, Any]]]:
    """As medidas de saida dos "Passe N lances" do xadrez (proteger a espia e
    sem levar xeque): a propria clausula que nao volta atras, com peso 1.

    ⚠️ **Binarios por natureza, como a Paciencia e o Sobreviva**: a pessoa joga
    a janela inteira (a economia de lances nao existe: todo mundo joga N), e ou
    a espia sobreviveu, ou nao. `espia_comida` e `xeques_recebidos` sao
    `menor_melhor` no catalogo, e aqui tambem: a faixa de 0 a 1 da a nota cheia
    a quem cumpriu. `lances_do_jogador` aparece com peso zero, e de proposito:
    ele e `menor_melhor`, e aqui aguentar mais e o pedido.
    """

    def medidas(p: Mapping[str, Any]) -> list[dict[str, Any]]:
        return [
            linha_de_faixa(clausula, nu_ordem=1, vr_peso="1.000", vr_min=0, vr_max=1),
            linha_so_medida("lances_do_jogador", nu_ordem=2),
        ]

    return medidas


def _medidas_do_xadrez_nao_perder(p: Mapping[str, Any]) -> list[dict[str, Any]]:
    """O `xadrez_nao_perder`: binario como os outros "Passe N", sobre a medida do
    tipo de peca que a posicao escolheu (`pecas_perdidas_<peca>`, T073)."""
    return _medidas_do_xadrez_binario(f"pecas_perdidas_{p['peca']}")(p)


#: ⚠️ **CADA TIPO TEM UMA LISTA DE VARIANTES, e nao um dicionario so** (T049f).
#:
#: > *"E muito importante que estes parametros variem, senao os desafios viram
#: > pura repeticao."* — o dono, 10/09/2026
#:
#: Ate 11/09/2026 havia **uma** publicacao por tipo: todo `chegar_ao_placar` era
#: "7 caixas", todo `coroar` era "1 dama em 6 lances". A **posicao** variava; a
#: **tarefa**, nao.
#:
#: ⚠️ **A escolha e do odometro, e nao sorteada** — `gerador.escolher_variante()`.
#: Sortear faria a idempotencia de T038 depender de sorte: duas execucoes do job
#: para o mesmo dia gerariam desafios diferentes.
#:
#: ⛔ **NENHUMA VARIANTE ENTRA SEM SER MEDIDA**, e o rotulo anotado ao lado de
#: cada uma diz como ela se saiu no **dia mais fraco** da amostra, medido por
#: `scripts/medir_variantes_do_editorial.py` — quantos candidatos sairam no dia
#: em que sairam menos. ⚠️ **A media esconderia o que importa:** uma variante com
#: 3 candidatos num dia e 0 no outro publica **dia descoberto** a cada duas
#: aparicoes, e a media de 1,5 pareceria saudavel.
#:
#: ⚠️ **Os rotulos, e o que cada um quer dizer na fila** (o job pede 3 candidatos
#: por dia e publica UM: o primeiro que cai na banda de dificuldade):
#:
#:     FOLGA        3 de 3  sobra candidato; o job escolhe o mais bem calibrado
#:     APERTADO     2 de 3  ja publica, com menos escolha
#:     NO LIMITE    1 de 3  publica o unico que houver, calibrado ou nao
#:     SEM DESAFIO  0 de 3  a fila fica com um dia vazio, e a pessoa ve na tela
#:
#: ⚠️ **A palavra era `pior N` ate 12/09/2026**, e saiu a pedido do dono: *"tem
#: hora que eu acho que entendi, mas depois de um tempo nao lembro mais o que
#: isso significa"*. ⛔ E o incomodo era justo — `pior 3` era **bom** e `pior 1`
#: era **ruim**, o contrario do que a palavra sugere a quem le de passagem.
#:
#: ⛔ **E NENHUM rotulo e garantia.** A amostra e de 3 dias; o ano tem 365. Em
#: 2026-09-18 a `{caixas: 5}` do `chegar_ao_placar`, medida **NO LIMITE**, deu
#: **zero** na execucao real: 18 posicoes tentadas, 18 recusadas por erro do
#: adversario, e a fila ficou com um dia descoberto. E o que `TENTATIVAS_POR_JOGO`
#: (em `job/gerador.py`) passou a atacar.
#:
#: ⚠️ E o erro nao aparece cedo: uma variante ruim vira dia descoberto **duas
#: semanas depois** de entrar, e o log diz so *"sem candidato"* — sintoma, e nao
#: causa. Foi assim que a primeira execucao real passou quatro dias sem gerar
#: Pontinhos nenhum.
EDITORIAL: dict[str, tuple[Publicacao, ...]] = {
    "pontinhos_fechar_caixas": (
        # ⛔ **`{caixas: 4, turnos: 2}` SAIU em 12/09/2026, e a licao e sobre
        # REMEDIR.** Ela entrou em 11/09 com **APERTADO** (2 de 3), medido antes de a
        # regra de recusa por erro do adversario existir. Remedida com a regra
        # ligada: **0** (2, 0, 0) — dia descoberto na fila a cada aparicao.
        #
        # ⚠️ **Medicao nao e selo vitalicio.** O numero descreve a variante *com
        # o gerador daquele dia*; mudou o gerador, o numero venceu. Quem nao
        # remede publica um ⛔ achando que publica um ✅, e o log so dira "sem
        # candidato" duas semanas depois.
        Publicacao(
            # A mais facil da familia: tres caixas na janela apertada de dois
            # turnos. ⚠️ Dois turnos e apertado de proposito — quem fecha caixa
            # joga de novo, entao as caixas so cabem num turno so quando a cadeia
            # esta armada.
            #
            # Medido 12/09/2026, **com a regra de recusa**: **NO LIMITE** (1 de 3) ·
            # solucao 6,0 lances. (Era 3 antes da regra.)
            parametros={"caixas": 3, "turnos": 2},
            # Tres de doze deixam o jogo em aberto.
            ic_chegada_encerra_partida=False,
            # ⚠️ **Preparo 14, e nao 8** — medido: com 8 tracos o tabuleiro nao
            # tem cadeia formada, e procurar por mais tempo nao inventa uma.
            nu_lances_de_preparo=14,
            medidas=_medidas_do_pontinhos_fechar_caixas,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
        Publicacao(
            # ⚠️ **O mesmo alvo, com um turno a mais** — e a variante que muda a
            # *forma* da tarefa sem mudar o numero: da para chegar la sem a
            # cadeia armada, montando-a.
            # Medido 12/09/2026, com a regra de recusa: **FOLGA** (3 de 3) ·
            # solucao 9,9 lances. ⚠️ **A unica da familia que a regra nao derruba**
            # — o turno a mais da folga para o gabarito contornar um lance recusado.
            parametros={"caixas": 4, "turnos": 3},
            ic_chegada_encerra_partida=False,
            nu_lances_de_preparo=14,
            medidas=_medidas_do_pontinhos_fechar_caixas,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
        Publicacao(
            # A mais dura que gera com folga.
            # ⛔ Medidas e **recusadas**: `{"caixas": 5, "turnos": 2}` deu
            # **SEM DESAFIO** (0 de 3, nos dias 2/0/2) e `{"caixas": 6, "turnos": 3}`
            # deu **NO LIMITE** (1 de 3) — nenhuma das duas entra.
            # Medido 12/09/2026, com a regra de recusa: **NO LIMITE** (1 de 3) ·
            # solucao 10,3 lances. (Era 3 antes da regra.)
            parametros={"caixas": 5, "turnos": 3},
            ic_chegada_encerra_partida=False,
            nu_lances_de_preparo=14,
            medidas=_medidas_do_pontinhos_fechar_caixas,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
    ),
    "pontinhos_cadeia_longa": (
        Publicacao(
            # ── ⚠️ A IDEIA E DO DONO, 12/09/2026 ─────────────────────────────
            #
            # > *"Deixa o usuario conectar tracos de tal forma que consiga montar
            # > uma cadeia extremamente longa, e depois captura-la, ao inves do
            # > adversario."*
            #
            # A frase: *"Capture 6 ou mais caixas em sequencia"*.
            #
            # ⛔ **SEIS, e nao quatro nem cinco.** Medido em 30 posicoes, as
            # mesmas para os dois lados: quem joga para **vencer** (a CNN no
            # nivel Magno) chega a seis caixas seguidas em **7%** delas; quem
            # joga para a **cadeia**, em 43%. Com quatro, o desafio sairia
            # cumprido por acidente por quem nao fez nada de diferente.
            #
            # Medido 12/09/2026: **FOLGA** (3 de 3) · solucao 20,6 lances (~10 lances
            # do jogador). ⚠️ E a tarefa mais longa do Pontinhos hoje.
            parametros={"caixas": 6},
            # ⚠️ Seis de doze nao encerra a partida — sobram caixas.
            ic_chegada_encerra_partida=False,
            # ⛔ **O TABULEIRO COMECA QUASE VAZIO**, e isto e o contrario dos
            # outros tipos de Pontinhos (que usam 14). Cadeia longa se
            # **constroi**: com o tabuleiro ja cheio nao ha o que moldar, e o
            # desafio viraria "capture o que ja esta la".
            nu_lances_de_preparo=4,
            # A janela e a partida inteira, e construir leva tempo.
            nu_maximo_de_meios_lances=34,
            # ⛔ **NUNCA contra o Magno**: medido, 0 de 30 posicoes. Ele parte o
            # tabuleiro em cadeias curtas e controla a paridade — vencer, no
            # Pontinhos, e o oposto do que este desafio pede. Contra o Tex ja cai
            # para 20%; a Cacau (57%) e a Pita (67%) sao onde o tipo vive.
            co_personagens=("cacau", "pita"),
            medidas=_medidas_da_cadeia_longa,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
        Publicacao(
            # A versao dura: sete caixas numa corrida so.
            # Medido 12/09/2026: **FOLGA** (3 de 3) · solucao 21,4 lances.
            #
            # ⛔ **E `{caixas: 5}` ficou de FORA, apesar de tambem medir FOLGA.**
            # O criterio nao e gerar, e **separar**: quem joga para vencer chega a
            # cinco caixas seguidas em 33% das posicoes, contra 7% em seis. Com
            # cinco, um terco dos dias seria cumprido por quem nao fez nada de
            # diferente — e o desafio deixaria de ensinar o que existe para
            # ensinar.
            parametros={"caixas": 7},
            ic_chegada_encerra_partida=False,
            nu_lances_de_preparo=4,
            nu_maximo_de_meios_lances=34,
            co_personagens=("cacau", "pita"),
            medidas=_medidas_da_cadeia_longa,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
    ),
    "pontinhos_chegar_ao_placar": (
        Publicacao(
            # Sete de doze e a maioria: quem chega la **ja venceu**.
            # Medido 12/09/2026, com a regra de recusa: **NO LIMITE** (1 de 3) ·
            # solucao 22,0 lances. (Era 3 antes da regra.)
            parametros={"caixas": 7},
            # ⚠️ E ainda assim `False`: a partida esta DECIDIDA, e nao terminada
            # — sobram tracos no tabuleiro, e ⛔ o aplicativo nao interrompe quem
            # quiser continuar (RF-DES-213/214).
            ic_chegada_encerra_partida=False,
            # ⚠️ **A janela e a PARTIDA INTEIRA**, e por isso o teto e outro: a
            # solucao medida usa 22 lances, e com 12 nunca se chega a sete caixas.
            nu_maximo_de_meios_lances=34,
            medidas=_medidas_do_pontinhos_placar,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
        Publicacao(
            # Seis de doze e o empate: quem chega la **nao perdeu**.
            # Medido 12/09/2026, com a regra de recusa: **NO LIMITE** (1 de 3) ·
            # solucao 21,3 lances. (Era 3 antes da regra.)
            parametros={"caixas": 6},
            ic_chegada_encerra_partida=False,
            nu_maximo_de_meios_lances=34,
            medidas=_medidas_do_pontinhos_placar,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
        Publicacao(
            # ⚠️ **Cinco nao e maioria**, e a frase nao promete que seja: o
            # objetivo e um placar, e nao a vitoria. A `vr_max` das medidas sai
            # do proprio parametro, entao a nota continua cheia em cinco de cinco.
            # ⛔ Medidas e **recusadas**: `{"caixas": 8}` deu **SEM DESAFIO**
            # (0 de 3, nos dias 0/0/1) e `{"caixas": 9}` nao gerou **nada**.
            # Medido 12/09/2026, com a regra de recusa: **NO LIMITE** (1 de 3) ·
            # solucao 19,8 lances. (Era 3 antes da regra.)
            parametros={"caixas": 5},
            ic_chegada_encerra_partida=False,
            nu_maximo_de_meios_lances=34,
            medidas=_medidas_do_pontinhos_placar,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
        Publicacao(
            # ── O ALVO SAI DA POSICAO, E NAO DAQUI (desenho do dono, 11/09) ──
            #
            # > *"Se ele capturar de forma gulosa ele fecha o jogo com 5 caixas.
            # > Se capturar usando double dealing ele fecha o jogo com 7. Neste
            # > exemplo o desafio seria: capture 7 ou mais caixas."*
            #
            # ⚠️ **`acima_do_guloso` e vocabulario INTERNO.** O gerador mede
            # quantas caixas um jogador que nunca recusa uma caixa faria naquela
            # posicao (`G`), soma este `1`, e e o numero **absoluto** que vai na
            # frase — quem joga nunca ve a palavra "guloso".
            #
            # ⛔ **Quem so captura nao resolve**, e essa e a diferenca de fundo
            # para as tres publicacoes acima: a solucao ingenua fica excluida
            # **por construcao**, e nao porque alguem julgou que era facil demais.
            # A habilidade cobrada e o *double dealing* — recusar as duas ultimas
            # caixas da cadeia para manter a vez.
            #
            # ⛔ **Preparo 14, e nao o 8 padrao**: com 8 tracos o tabuleiro e
            # comeco de jogo, sem cadeia formada, e sem cadeia nao ha o que
            # recusar. Medido em 60 posicoes reais do `prd` com 14 tracos: 27%
            # rendem um alvo acima do guloso, com diferencas de +1 a +5.
            #
            # ⚠️ **E aqui a regra de recusa por erro do adversario NAO se
            # aplica** (decisao do dono, 12/09/2026): `G` e medido na mesma
            # posicao e contra o mesmo personagem, entao um erro dele levanta os
            # dois lados da conta e se cancela. Com a regra ligada esta variante
            # dava **SEM DESAFIO** (0 de 3); sem ela, **FOLGA** (3 de 3).
            #
            # Medido 12/09/2026: **FOLGA** (3 de 3) · solucao 15,6 lances.
            parametros={"acima_do_guloso": 1},
            # ⚠️ O alvo e um placar, e nao o fim do jogo — como nas irmas.
            ic_chegada_encerra_partida=False,
            nu_maximo_de_meios_lances=34,
            nu_lances_de_preparo=14,
            # ⚠️ As medidas leem `caixas`, e recebem os parametros do
            # **candidato** (`G + 1`), nao os daqui — ver `job/__main__.py`.
            medidas=_medidas_do_pontinhos_placar,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
        Publicacao(
            # ── ✅ MEDIDA COM AS 20 TENTATIVAS, EM 14/09/2026 ────────────────
            #
            #     {acima_do_guloso: 1}   FOLGA (3 de 3)   15,6 meios-lances   12s
            #     {acima_do_guloso: 2}   FOLGA (3 de 3)   16,1 meios-lances   16s
            #
            # ⚠️ **As duas dao folga cheia, e a de 2 e mais longa.** Ela entra
            # porque o tipo precisava de uma segunda variante de alvo variavel:
            # as quatro de caixas fixas ficaram todas em **NO LIMITE** na mesma
            # rodada (`[3,1,3]`), e um tipo cujo odometro so passa por variantes
            # apertadas publica dia descoberto mais cedo ou mais tarde.
            #
            # ⛔ **E `acima_do_guloso: 3` NAO foi medida**, entao nao entra. O
            # salto de 1 para 2 custou 0,5 meio-lance; supor que o de 2 para 3
            # custe o mesmo e a extrapolacao que este editorial existe para
            # impedir.
            parametros={"acima_do_guloso": 2},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_placar,
            nu_maximo_de_meios_lances=34,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
        ),
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # ⛔ TUDO O QUE ESTA MEDIDO ABAIXO DESCREVE UM ACERVO QUE JA SAIU (16/09)
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⛔ **Nenhum numero deste bloco vale para o `damas_coroar` de hoje**, e sao
    # DOIS motivos independentes, cada um bastando sozinho:
    #
    # 1. **O acervo foi trocado**, nao somado: os 515 moldes que produziram estas
    #    linhas sairam inteiros e entraram 133 outros, com material medio 16,1
    #    contra 7,3 e a pedra a 3+ fileiras da coroacao (§8k-13). ⚠️ A tarefa
    #    mudou de tamanho — e era esse o objetivo do dono, nao um efeito colateral.
    # 2. **A regua deixou de ser a MEDIA e passou a ser a ESCADA** (§8k-15): o
    #    criterio de aceite agora e *quase nenhum para a Cacau, poucos para a
    #    Pita, mais da metade para o Tex, quase sempre o Magno*. ⛔ Uma taxa
    #    uniforme NUNCA passa numa escada, entao "FOLGA (3 de 3)" aqui nao diz
    #    mais se a variante entra.
    #
    # ⚠️ **O historico fica, e fica de proposito.** Ele e a unica forma de ver que
    # a variante de 4 lances vinha perdendo aperto a cada acervo (4,3 → 6,1) e que
    # a de duas damas media escassez enquanto todo mundo lia dificuldade. ⛔ O que
    # nao se pode e **usa-lo como se fosse a medida de agora**.
    #
    # ⏳ **O que destrava:** a remedicao com a escada, que e comando do dono —
    # `scripts/medir_variantes_do_editorial.py no-ar-damas --com-regua` (~2h20).
    # Ate ela chegar, as variantes abaixo continuam publicando, porque tira-las
    # deixaria dia descoberto; o que muda e que **nenhuma decisao nova se apoia
    # nestes numeros**.
    #
    # ⚠️ **AS DAMAS AINDA TEM UMA VARIANTE SO, e isso e pendencia declarada.**
    # Uma geracao de damas custa ~26 s (medido em 11/09/2026), entao medir as
    # candidatas e trabalho de outra janela — o comando esta no cabecalho de
    # `scripts/medir_variantes_do_editorial.py`, e as candidatas ja estao
    # escritas la, em `A_MEDIR`.
    #
    # ⛔ **Ate o numero chegar, elas nao entram.** Uma variante de damas nao
    # medida e pior que nenhuma: os moldes foram escritos e validados contra
    # *"coroar em 6 lances"*, e uma janela mais curta pode nao ser alcancavel a
    # partir de nenhum deles — o que viraria dia descoberto, e nao erro.
    # ⚠️ **MEDIDO em 11/09/2026**, depois da limpeza dos moldes triviais
    # (`scripts/medir_variantes_do_editorial.py damas`, tres dias por candidata):
    #
    #     {damas:1, lances: 4}   FOLGA       (3 de 3)     solucao media 4.3 meios-lances   210s
    #     {damas:1, lances: 6}   FOLGA       (3 de 3)     solucao media 6.8 meios-lances   117s
    #     {damas:1, lances: 8}   FOLGA       (3 de 3)     solucao media 6.8 meios-lances   117s
    #     {damas:1, lances:10}   FOLGA       (3 de 3)     solucao media 6.8 meios-lances   117s
    #
    # ⛔ **So as duas primeiras entraram, e o motivo esta nos numeros iguais.**
    # `lances` e a janela em **lances do jogador**; `nu_lances_solucao` conta
    # **meios-lances** (a fita do gabarito inclui o adversario). Entao 6,8
    # meios-lances sao ~3,4 lances do jogador — e a janela de 6 ja nao aperta
    # nada. As linhas de 6, 8 e 10 saem identicas **inclusive no tempo de
    # geracao** porque o gerador nao descarta candidato nenhum por causa delas:
    # sao a mesma tarefa com um numero maior escrito na frase.
    #
    # ⚠️ **A de 4 aperta de verdade**, e a prova e o custo: 210s contra 117s, com
    # a solucao caindo para 4,3 — o gerador teve de recusar candidatos e procurar
    # mais. E ela que torna a fila variada em DIFICULDADE, e nao so no texto.
    #
    # ⏳ **A variacao que falta medir e a do OUTRO parametro** (`damas: 2`), que
    # muda a tarefa em vez da folga — esta escrita em `A_MEDIR` do script.
    #
    # ═══════════════════════════════════════════════════════════════════════
    # ✅ REMEDIDO EM 12/09/2026, DEPOIS DE O ACERVO IR DE 330 PARA 515 MOLDES
    # ═══════════════════════════════════════════════════════════════════════
    #
    #     {damas:1, lances: 6}   FOLGA       (3 de 3)     solucao media 6.8 meios-lances   103s
    #     {damas:1, lances: 4}   FOLGA       (3 de 3)     solucao media 6.1 meios-lances   176s
    #     {damas:2, lances: 8}   NO LIMITE   (1 de 3)     solucao media 9.6 meios-lances   525s
    #     {damas:2, lances:10}   NO LIMITE   (1 de 3)     solucao media 9.6 meios-lances   532s
    #
    # ✅ **A variante de controle nao se moveu** — FOLGA, solucao 6,8, e ate um pouco
    # mais rapida. O acervo cresceu 56% e a tarefa que esta no ar continua do
    # mesmo tamanho: era exatamente o que se queria da SOMA (185 moldes reais
    # entraram sem deslocar os 330 que ja funcionavam).
    #
    # ✅ **`lances:10` continua sendo `lances:8` com outro numero na frase** —
    # 9,6 contra 9,6, `[1,3,3]` contra `[1,3,3]`. A decisao de 11/09 se confirma
    # no acervo novo, e nao por inercia.
    #
    # ⚠️ **Mas a de 4 deixou de apertar tanto, e isso enfraquece a justificativa
    # dela.** Ela entrou porque apertava: a solucao caia de 6,8 para 4,3. Hoje
    # cai para **6,1** — sete decimos de meio-lance. O custo ainda sinaliza
    # aperto (176 s contra 103 s: o gerador segue recusando candidato), mas o que
    # a pessoa **joga** quase nao difere. ⏳ Nao e motivo para tira-la agora; e
    # motivo para olha-la de novo na proxima mudanca de acervo.
    # ═══════════════════════════════════════════════════════════════════════
    # ⛔ 16/09/2026 — O PISO ENTRA, E O TETO SOBE DE 12 PARA 20
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⛔ **O dono cobrou isto por semanas, e as duas "correcoes" anteriores nao
    # atacaram a causa.** As duas cortaram moldes curtos do acervo; nenhuma
    # impediu o gerador de escolher o mais curto que sobrou.
    #
    # > *"3 meios lances e muito ruim. O usuario entra no App e em 10 segundos
    # > conclui o desafio. Se colocar um teto de 20 meio-lances e um piso de 9
    # > meio-lances, por exemplo, nao resolveria?"*
    #
    # ✅ **Resolve, e os dois numeros sao dele.** O teto de 12 vinha do padrao, e
    # o `damas_coroar` era o ULTIMO tipo ainda nele: o Pontinhos usa 34, o
    # `capturar_multipla` 16 e 20, o `sobreviver` 18.
    #
    # ⛔ **O teto de 12 nao "limitava a dificuldade": ele produzia o acervo
    # banal.** A peneira da pescaria usa o mesmo numero, entao toda posicao que
    # demorasse mais de 6 lances do jogador para coroar era descartada com
    # `nao_cumpriu_no_teto` — **3.674 das 4.096** na pescaria de 16/09. ⚠️ E o
    # proprio `cacar_moldes_damas.py` avisa que esse motivo e *"indistinguivel de
    # 'o jogo nao permite'"*. Sobravam so as posicoes com a pedra quase coroando,
    # que sao exatamente as que o dono reprovou em 17/09.
    #
    # ⚠️ **9 meios-lances sao ~5 lances de quem resolve** (nas damas a
    # alternancia e estrita). Contra os ~3,5 de hoje.
    #
    # ⏳ **O acervo ainda nao acompanha, e isso e declarado:** com piso 9, apenas
    # **20 dos 133 moldes** de hoje qualificam — eles foram pescados com o teto
    # de 12 e estao truncados nele. A repescagem com `--teto 20` e o que enche o
    # acervo; ate la a variante gera pouco, e a medicao dira quanto.
    "damas_coroar": (
        # ── ✅ AS DUAS VARIANTES MEDIDAS EM 18/09/2026 ───────────────────────
        #
        # ⛔ **A de SEIS lances saiu, e o motivo e o pior possivel: ela media um
        # DIA VAZIO.** Ela esteve no ar desde 16/09 e o relatorio de 18/09 a
        # reprovou com `SEM DESAFIO` — `dias [3, 0, 3]`, e num dos tres o job nao
        # produziu candidato nenhum. ⚠️ Dia sem candidato nao e "desafio mais
        # facil": e um buraco na fila, que a pessoa ve na tela.
        #
        # ⚠️ **O dono havia aprovado `p >= 6` para X=1** (17/09), e a medicao
        # mostrou que o 6 exato nao sobrevive: o piso de 9 meios-lances quase nao
        # deixa espaco dentro de uma janela de 11. E o 8 sobrevive com folga.
        #
        #     X  p  piso  faixa      dia mais fraco  pior erro de escada
        #     1  6     9   9..11     0 de 3  ⛔       um dia VAZIO
        #     1  8    12  12..15     3 de 3  ✅       0.03
        #     1 10    16  16..19     2 de 3  ⚠️       0.05
        #
        # ⚠️ **As duas que ficaram NAO se sobrepoem** — 12..15 e 16..19 — e e isso
        # que as faz duas tarefas, e nao a mesma com a frase mais folgada. ⛔ Cada
        # variante e um PAR `(piso, p)`: so trocar `p` mantendo o piso publica o
        # mesmo molde com um numero maior escrito no enunciado, e isso ja foi
        # medido em 11/09 (as linhas de 6, 8 e 10 lances sairam identicas ate no
        # tempo de geracao).
        #
        # ⚠️ **O erro de escada residual e de 0,02 a 0,05 em dois dias de tres, e
        # aparece nas CINCO candidatas** — o Magno parando em 0,70 onde a escada
        # pede 0,75. Um desvio que nao distingue variante nenhuma e sinal da
        # REGUA, e nao delas; quem responde isso e a remedicao geral das damas.
        Publicacao(
            # Uma dama em oito lances, com piso de 12: a unica das cinco que
            # mediu `FOLGA` nos tres dias.
            parametros={"damas": 1, "lances": 8},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_coroar,
            nu_maximo_de_meios_lances=20,
            nu_minimo_de_meios_lances=12,
        ),
        Publicacao(
            # A mesma tarefa, mais longa: piso de 16 poe a solucao em 8 a 10
            # lances de quem resolve, acima de tudo o que as damas publicam hoje.
            parametros={"damas": 1, "lances": 10},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_coroar,
            nu_maximo_de_meios_lances=20,
            nu_minimo_de_meios_lances=16,
        ),
        # ── ⛔ A JANELA DE 4 LANCES SAIU EM 17/09/2026: ELA NAO PODIA GERAR ───
        #
        # ⚠️ **Ela esteve no ar por um dia sem conseguir produzir um candidato
        # sequer**, e o texto que estava aqui quase disse isso:
        #
        # > *"Com o piso de 9 esta variante ficou quase impossivel, e por
        # > aritmetica: a janela de 4 lances do jogador sao **8** meios-lances no
        # > melhor caso, e o piso pede 9. Ela so fecha quando o adversario gasta
        # > meios-lances sem que o jogador precise de mais que 4 — o que existe,
        # > mas e raro."*
        #
        # ⛔ **Sao 7, e nao 8** — o p-esimo lance do jogador e o meio-lance
        # `2p - 1`, porque ele joga nos impares e o adversario responde nos pares.
        # Com 7, a conclusao nao e *"raro"*: e **impossivel**, e nenhum adversario
        # gastando meios-lances muda isso, porque os meios-lances dele ja estao
        # contados nos 7. ⚠️ Um erro de UMA unidade virou a diferenca entre
        # *"raro"* e *"nunca"*, e foi por isso que a variante ficou publicada.
        #
        # ⛔ **E o gerador NAO tenta outra variante quando a do dia falha:** ela e
        # escolhida por odometro (`gerador.escolher_variante`). Em metade dos dias
        # em que o rodizio caia no `damas_coroar`, o tipo nao tinha como produzir
        # nada — e o log diria *"sem candidato"*, que e o que ele diz quando o
        # acervo e pequeno ou o jogo nao permite.
        #
        # ✅ **O conserto na raiz e um cadeado**, e nao esta linha apagada:
        # `tests/unitarios/test_piso_de_meios_lances.py` passou a conferir o piso
        # contra a **janela da frase**, e nao so contra o teto. Qualquer variante
        # nova que prometa uma frase curta demais para o proprio piso cai antes de
        # ser publicada.
        #
        # ✅ **A MEDICAO CHEGOU EM 18/09/2026**, e as duas variantes acima sao o
        # que ela aprovou.
        #
        # ── ⛔ DUAS DAMAS: MEDIDO E REPROVADO EM 18/09/2026 ───────────────────
        #
        # ⚠️ **Este bloco existe para o X=2 nao voltar a mesa uma quarta vez.** Ele
        # ja foi aposentado em 16/09, reaberto pelo dono em 17/09 e medido em
        # 18/09; o que segue e o numero de cada tentativa.
        #
        #     {damas:2, lances:10} piso 12   0 de 3 dias na escada   pior erro 0.17
        #     {damas:2, lances:10} piso  9   0 de 3 dias na escada   pior erro 0.17
        #
        # ⚠️ **As duas mediram IDENTICO** — mesma solucao (17,8 meios-lances),
        # mesmos dias, mesmas escadas. Piso 9 e piso 12 com `p=10` sao a mesma
        # variante: o odometro do gerador pegou os mesmos moldes. ⛔ A escolha
        # entre elas nunca existiu.
        #
        # ⛔ **E o pior dia foi o pior numero de todo o relatorio**: em 03/10 a
        # Pita fez 0,00 e o Tex 0,00 — ninguem abaixo do Magno resolveu. Com 26
        # moldes, todo dia cai perto do mesmo lugar.
        #
        # ── ⚠️ A HIPOTESE DO DONO, E POR QUE ELA NAO SALVOU O X=2 ────────────
        #
        # Ele perguntou (18/09): *"sera que o Coroar 2 Damas nao esta morrendo
        # porque o personagem, apos coroar a primeira dama, prefere jogar com a
        # primeira dama coroada ao inves de tentar coroar a segunda?"*
        #
        # ✅ **O mecanismo existe, e nao era impressao dele.** `damas_coroar` nao
        # tem entrada em `gerador.SOLUCIONADOR_POR_TIPO`, entao quem resolve joga
        # com `motor.escolher_lance(..., SAGAZ, ...)` — e **o objetivo do desafio
        # nao entra na escolha do lance**, nem na regua nem na pescaria.
        #
        # ⚠️ **Isso reinterpreta a licao de 16/09.** Registrou-se entao que os
        # unicos moldes que comportavam duas coroacoes eram os de tabuleiro vazio
        # (material 7,3), e leu-se isso como "escassez e facilidade sao a mesma
        # coisa". A causa era outra: e so no tabuleiro vazio que **vencer e coroar
        # sao a mesma jogada**.
        #
        # ⛔ **E ainda assim o efeito e pequeno demais** (`medir_perseguir_vs_vencer.py`,
        # 300 posicoes, 18/09):
        #
        #     modo         X=1 (CONTROLE)   X=2
        #     sagaz                    99     3
        #     guloso                   79     3   <-- reprova no controle
        #     ponderado                79     3   <-- reprova no controle
        #     defensivo                94     6   OK
        #
        # O solucionador que persegue a coroacao acha o DOBRO de moldes de duas
        # damas — 5 posicoes que o Sagaz nao acha —, mas sao **6 em 300**, e a
        # diferenca de tres casos ainda cabe no acaso. Extrapolado, o acervo iria
        # de 37 para talvez 70, contra 307 do X=1.
        #
        # ⛔ **E trocar o solucionador nao e um interruptor:** `SOLUCIONADOR_POR_TIPO`
        # e por TIPO, e X=1 e X=2 sao o mesmo `damas_coroar`. Um solucionador sem
        # nivel joga igual para Cacau e para Magno (limitacao declarada em
        # `job/regua.py`), entao liga-lo aqui mataria a escada do X=1, **que hoje
        # funciona**. Se um dia entrar, tem de enxergar mais longe conforme o
        # nivel, e ser escolhido por VARIANTE e nao por tipo.
        #
        # ── ⛔ A REPESCAGEM FOI FEITA, E ENCERRA O ASSUNTO (18/09/2026) ───────
        #
        # O dono mandou repescar as 4.881 posicoes com `--perseguir` antes de
        # decidir. ⚠️ **O resultado nao e "pouco": e MENOS do que ja havia.**
        #
        #     peneira perseguindo o objetivo:  96 posicoes com solucao
        #        5L:5  7L:3  9L:3  11L:12  13L:15  15L:18  17L:15  19L:25
        #     medidas (o piso as cortou):      40  ->  16 viraram molde (40%)
        #
        #     extrapolando a taxa de 40% para os pisos que nao chegaram a medicao:
        #        piso  9:  88 elegiveis  ->  ~35 moldes
        #        piso 12:  73 elegiveis  ->  ~29 moldes
        #     contra os 37 que o SAGAZ ja achava, com teto 26.
        #
        # ⛔ **O solucionador que persegue o objetivo nao ampliou o acervo de duas
        # damas.** A medicao pareada ja dizia isso (6 contra 3 em 300), e a
        # pescaria inteira confirmou no tamanho real. ⚠️ O criterio de ~40 moldes
        # foi escrito ANTES do numero sair, e nenhum caminho o alcanca.
        #
        # ⛔ **O X=2 esta encerrado.** Nao por falta de tentativa: foi aposentado
        # em 16/09, reaberto em 17/09, medido em 18/09 (0 de 3 dias na escada), e
        # a unica hipotese que o explicaria foi testada duas vezes — de forma
        # pareada e por pescaria completa. ⚠️ Reabri-lo pede um fato novo, e nao
        # uma ideia nova.
        # ── ⚠️ DUAS DAMAS: a variante que o dono pediu, e a mais longa ────────
        #
        # ⚠️ **Pedido dele, olhando a curadoria** (11/09/2026): *"esta solucao me
        # parece extremamente banal. Ate um macaco treinado conseguiria resolver.
        # **Se fosse ao menos coroar 2 damas**, talvez fizesse sentido"*.
        #
        # ✅ **MEDIDO no mesmo dia**, e o resultado da razao a ele:
        #
        #     {damas:1, lances: 6}   FOLGA       (3 de 3)     solucao media 7.4 meios-lances    88s
        #     {damas:1, lances: 4}   FOLGA       (3 de 3)     solucao media 5.2 meios-lances   132s
        #     {damas:2, lances: 8}   FOLGA       (3 de 3)     solucao media 9.7 meios-lances   314s
        #     {damas:2, lances:10}   FOLGA       (3 de 3)     solucao media 9.4 meios-lances   265s
        #
        # ⚠️ **9,7 meios-lances sao ~5 lances do jogador**, contra ~3,7 da melhor
        # variante de uma dama so. E a tarefa mais longa que as damas tem hoje.
        #
        # ⛔ **So a de 8 entrou, e o motivo e o de sempre:** 9,7 e 9,4 sao o mesmo
        # numero, entao `lances: 10` e a mesma tarefa com uma folga maior escrita
        # na frase. Publicar as duas seria a repeticao que a variacao existe para
        # acabar.
        #
        # ⚠️ **O preco e tempo de geracao**: ~105 s por dia contra ~29 s da
        # variante de uma dama. O job acorda uma vez por dia, entao cabe — mas e
        # o numero a olhar se a execucao no Railway comecar a se arrastar.
        #
        # ⚠️ **12/09/2026: esta variante caiu de FOLGA para NO LIMITE.** Na
        # remedicao com o acervo de 515 moldes ela deu **1 candidato dos 3
        # pedidos** (9,6 meios-lances, 525 s), e a suspeita na hora foi a maquina
        # dividida com a suite do aplicativo.
        #
        # ✅ **MEDIDA DE NOVO no mesmo dia, ~2 h depois, e a suspeita caiu:**
        # `[1, 3, 3]` virou `[1, 2, 3]`, **sem trocar de rotulo**, e a rodada
        # "livre" foi ate mais LENTA (636 s contra 525 s). As duas linhas de uma
        # dama sairam identicas ao digito nas duas rodadas.
        #
        # ⛔ **Entao e o acervo, e nao o relogio.** NO LIMITE ainda publica, mas e
        # folga ZERO: o proximo degrau e o dia descoberto.
        #
        # ⏳ **E a alavanca provavel e o TETO, nao a janela.** A solucao media
        # (9,3) esta colada nos 12 meios-lances, e as janelas de 8 e de 10 medem
        # identico justamente porque nenhuma das duas chega a ser exercida — o
        # gerador para antes. Ha candidata escrita em
        # `scripts/medir_variantes_do_editorial.py` para medir isso com teto 16.
        # ── ⛔ APOSENTADA EM 16/09/2026, POR DECISAO DO DONO ─────────────────
        #
        # > *"Entao vamos abandonar por hora o coroar 2 damas."*
        #
        # ⚠️ **E ele chegou nisso pelo caminho contrario do que este comentario
        # registrava.** Tudo acima diz que a variante era DURA (NO LIMITE nas tres
        # medicoes, folga zero de candidato). ⛔ Olhando o desafio publicado em
        # 17/09 no painel, o dono viu que ela e **FACIL**:
        #
        # > *"Ele e extremamente facil. Ele e simplesmente empurrar as 2 pecas
        # > azuis para frente. Nao ha desafio algum nisso. Nao ha barreiras de
        # > pecas."*
        #
        # ⚠️ **As duas coisas eram verdade ao mesmo tempo**, e e isso que torna o
        # caso instrutivo: era dificil de GERAR (poucos moldes comportam duas
        # coroacoes na janela) e trivial de RESOLVER (os moldes que comportam sao
        # justamente os de tabuleiro vazio). ⛔ O rotulo NO LIMITE media a
        # escassez, e ninguem leu que escassez e facilidade eram a mesma coisa.
        #
        # ⚠️ **E a regua nao podia avisar:** ela deu 0,05 nos tres mascotes, e a
        # causa nao era dificuldade — os mascotes coroam a primeira dama e depois
        # jogam com ELA, porque usar a dama e o melhor lance *da partida*. Medido
        # em 20 execucoes por mascote: `coroou 0 damas` deu **zero** nos tres.
        #
        # ⛔ **O codigo dela nao se perde** — esta neste historico e no Git. O que
        # falta para ela voltar e um acervo de tabuleiro cheio, e ai a pergunta
        # muda: atravessar o tabuleiro DUAS vezes com oposicao provavelmente nao
        # cabe em 8 lances. ⚠️ A variante vive de uma faixa estreita que talvez
        # nao exista, e e por isso que a volta dela depende de medicao, e nao de
        # vontade.
    ),
    # ⚠️ **MEDIDO no mesmo dia, e o resultado foi UMA variante so:**
    #
    #     {pecas:2, lances:4}   FOLGA       (3 de 3)     solucao media 2.8 meios-lances   116s
    #     {pecas:2, lances:6}   FOLGA       (3 de 3)     solucao media 2.8 meios-lances   116s
    #     {pecas:2, lances:8}   FOLGA       (3 de 3)     solucao media 2.8 meios-lances   116s
    #
    # ⛔ **Os tres numeros sao o mesmo numero.** A captura encadeada cai em ~1,4
    # lances do jogador; qualquer janela de 4 para cima e folga pura, e as tres
    # linhas descrevem a mesma geracao. Publicar as tres seria a "pura repeticao"
    # que esta tarefa existe para acabar, com tres rotulos diferentes.
    #
    # ⚠️ **E a medicao ANTERIOR deste tipo estava contaminada**: ela deu `[3,2,1]`
    # com solucao media 2,0 porque rodou sobre 5 moldes, **tres deles entregando
    # o objetivo no primeiro lance** (T049g). Com os 9 moldes limpos, os mesmos
    # parametros dao `[3,3,3]` — a fragilidade era dos moldes, nao do tipo.
    #
    # ✅ **A janela APERTADA foi medida em 11/09/2026, e nao muda nada:**
    #
    #     {pecas:2, lances:4}   FOLGA       (3 de 3)     solucao media 3.0 meios-lances   69s
    #     {pecas:2, lances:3}   FOLGA       (3 de 3)     solucao media 3.0 meios-lances   70s
    #     {pecas:2, lances:2}   FOLGA       (3 de 3)     solucao media 3.0 meios-lances   70s
    #
    # ⛔ **Tres numeros iguais, e desta vez ate o tempo e igual.** A captura
    # encadeada cai **sempre** em 3 meios-lances — dois lances do jogador —, e
    # nenhuma janela de 2 para cima chega perto disso. O tipo e estruturalmente
    # curto, e ⛔ **isso nao se conserta com parametro**: e o que a posicao pede.
    #
    # ⚠️ **O dono reclamou exatamente disto** (*"o usuario entra pra resolver um
    # desafio e nao joga praticamente nada"*), e a resposta honesta e que a saida
    # esta nos **moldes**, nao aqui: os de hoje foram cacados com o alvo *"o
    # objetivo cai no lance 3"*, que e o piso do script (`LANCE_MINIMO = 3`).
    # Moldes mais distantes do alvo dariam capturas que exigem preparo — e e a
    # cacada de 1.000 candidatas que pode revela-los, escolhendo pelo topo da
    # ordenacao (ela ja ordena pelo objetivo que demora mais a cair).
    #
    # ═══════════════════════════════════════════════════════════════════════
    # ✅ REMEDIDO EM 12/09/2026, COM O ACERVO REAL — E O PARAGRAFO ACIMA CAIU
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ Tudo o que esta escrito acima descreve os **9 moldes sinteticos**. Eles
    # sairam: o acervo foi TROCADO por 295 moldes pescados de partidas humanas
    # do `prd` (material 17,3 contra ~7). Os mesmos parametros, acervo novo:
    #
    #     {pecas:2, lances:4}   NO LIMITE   (1 de 3)     solucao media  3.7 meios-lances   603s
    #     {pecas:2, lances:3}   NO LIMITE   (1 de 3)     solucao media  3.7 meios-lances   602s
    #     {pecas:2, lances:2}   NO LIMITE   (1 de 3)     solucao media  3.0 meios-lances   671s
    #     {pecas:3, lances:4}   SEM DESAFIO (0 de 3)     ⛔ NAO ENTRA                      696s
    #     {pecas:3, lances:6}   NO LIMITE   (1 de 3)     solucao media 10.3 meios-lances   691s
    #
    # ⚠️ **A janela de 2 virou variante de verdade.** Em 11/09 as tres davam o
    # mesmo numero **e o mesmo tempo** — assinatura de janela que nao descarta
    # nada. Hoje `lances:2` se separa (3,0 contra 3,7, com 70 s a mais): ela
    # passou a recusar candidato, que e o unico criterio para merecer linha
    # propria aqui.
    #
    # ⚠️ **E o "2 pecas" pode virar 3 — mas so com janela 6.** Era pergunta do
    # dono (*"este 2 e fixo ou varia?"*). Com `lances:4` da **zero nos tres
    # dias**; com `lances:6` da **NO LIMITE**, e a solucao sobe para 10,3 meios-lances
    # (~5,2 lances do jogador) — a tarefa **mais longa** que as damas tem, mais
    # longa ate que o coroar de duas damas. ⛔ **O aperto tem nome:** 10,3 contra
    # um teto de geracao de **12**, margem de menos de dois meios-lances.
    #
    # ═══════════════════════════════════════════════════════════════════════
    # ✅ MEDIDO DE NOVO NO MESMO DIA — AS CINCO LINHAS SAIRAM IGUAIS
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ A rodada acima dividiu o computador com a suite do aplicativo, e isso
    # punha em duvida o **10,3** e o **0 de 3**. A segunda rodada, ~2 h depois,
    # devolveu as cinco linhas **identicas digito a digito** — inclusive os
    # tempos, dentro de 3 s. ⛔ A leitura e do acervo, e nao do relogio.
    #
    # ⚠️ **E o log diz ONDE esta o aperto.** Das 18 posicoes tentadas por dia, so
    # **tres** aparecem descartadas por *"o objetivo cai no lance 1"*. As outras
    # ~14 morrem em `_resolver`: e o Sagaz **nao achando a captura de tres dentro
    # dos 12 meios-lances de teto**. As que passam vem com solucao 10,3, colada
    # nele.
    #
    # ⛔ **Para `{pecas: 3, lances: 6}` a janela e o teto sao o MESMO limite** —
    # 6 lances do jogador sao 12 meios-lances, exatamente o teto —, entao subir
    # so um nao traz candidato nenhum de volta. A janela de 4 prova a direcao
    # contraria: mesmo acervo, mesma posicao, **0 de 3**.
    #
    # ⏳ **Nenhuma das duas entrou ainda, e a proxima medicao e a que decide.**
    # O dono autorizou subir o teto por qualidade (12/09/2026,
    # `DECISOES-do-dono.md` §8k-5); ha candidatas escritas em
    # `scripts/medir_variantes_do_editorial.py` com teto 16 e 20, mais o controle
    # de duas pecas no mesmo teto. ⚠️ **Se `{pecas: 3}` subir para FOLGA, ela e a
    # melhor variante que as damas tem**: a mais longa de todas (10,3 contra 3,0
    # a 9,6) e a unica que ampliaria este tipo, que hoje tem uma variante so.
    # Detalhe em `docs/historico_decisoes.md`, 12/09/2026.
    # ═══════════════════════════════════════════════════════════════════════
    # ✅ 14/09/2026: O TETO ERA O QUE APERTAVA, E O CONTROLE PROVOU
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ **A medicao com teto maior foi desenhada para responder sobre TRES
    # pecas, e quem deu a melhor resposta foi o CONTROLE de duas:**
    #
    #     {pecas:2, lances:4}  teto 12   NO LIMITE (1 de 3)   [3,1,2]   3,7 meios-lances
    #     {pecas:2, lances:8}  teto 16   ✅ FOLGA  (3 de 3)   [3,3,3]   9,0 meios-lances
    #     {pecas:3, lances:8}  teto 16   NO LIMITE (1 de 3)   [1,1,1]  10,3 meios-lances
    #     {pecas:3, lances:10} teto 20   NO LIMITE (1 de 3)   [3,1,1]  13,8 meios-lances
    #
    # ⛔ **A variante que estava no ar era a mais curta do catalogo por causa do
    # TETO, e nao do tipo.** Com 12 meios-lances o gerador so achava as capturas
    # que caem em 3,7; com 16 ele acha as de 9,0 — a **mesma tarefa**, duas
    # vezes e meia mais longa, e com folga de candidato em vez de nenhuma.
    #
    # ⚠️ **Isso e o criterio 6 do dono em cheio** (§8k-0: *"de preferencia muitos
    # lances ate chegar a conclusao do desafio"*), e ele custou zero: nao ha tipo
    # novo, nem migracao, nem chave de i18n. So dois numeros.
    "damas_capturar_multipla": (
        Publicacao(
            # ⛔ **APOSENTOU a `{pecas: 2, lances: 4}`**, que estava aqui desde a
            # primeira safra e media 3,7 meios-lances em NO LIMITE. A decisao de
            # aposentar esta na §8k-7 (*"quando a de 3 pecas entrar"*); o que
            # mudou e que quem a substitui e a **mesma tarefa com teto maior**, e
            # nao a de tres pecas.
            parametros={"pecas": 2, "lances": 8},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_captura,
            nu_maximo_de_meios_lances=16,
            # ✅ **ENTROU NA FAIXA DO HUB EM 30/09/2026, com ACERVO PROPRIO.**
            #
            # ⚠️ **Ate aqui ela era a unica variante de damas fora da faixa**, com
            # `nu_minimo_de_meios_lances=0` escrito: o acervo era o da RECEITA,
            # compartilhado com a de tres pecas, e os 87 moldes dele foram cacados
            # para o alvo antigo (`pecas: 2, lances: 4`) - anotam de 4 a 7
            # meios-lances, abaixo do piso de 9. Trocar o acervo da receita pelos
            # moldes da maratona resolveria esta e quebraria a de tres pecas (237
            # moldes na faixa para duas pecas, 2 para tres).
            #
            # ✅ **O dono escolheu separar o acervo por variante** (30/09/2026,
            # `docs/historico_decisoes.md`, 2026-09-26 (5) e 2026-09-30). Esta
            # variante leva os 105 moldes da maratona que cabem de 9 a 15
            # meios-lances - a janela da frase *"em ate 8 lances"* -, e a de tres
            # pecas continua no acervo da receita, que mede 13,8.
            #
            # ⚠️ **Por isso o piso deixou de ser escrito aqui:** ela herda o 9 do
            # padrao, como toda variante de damas.
            #
            # ✅ **MEDIDA com o acervo novo em 30/09/2026** (com regua, dias
            # 01, 03 e 05/10): ⚠️ APERTADO, dias `[3, 2, 3]`, solucao media
            # **12,8 meios-lances** - era 5,9 com o acervo da receita, na mesma
            # manha. A tarefa mais que dobrou, e a escada continua em 1 dia de 3,
            # como antes; os dias fora dela agora erram para o lado DIFICIL
            # (0,03 e 0,15), e nao mais para o facil.
            moldes=MOLDES_DA_CAPTURA_DE_DUAS_EM_OITO,
        ),
        # ── ⛔ APOSENTADA EM 30/09/2026: `{pecas: 3, lances: 10}`, teto 20 ───────
        #
        # Entrou em 14/09 como NO LIMITE `[3, 1, 1]`, 13,8 meios-lances - uma
        # medicao SEM regua e SEM piso. ⛔ **A primeira medicao com os dois a
        # reprovou nos dois criterios** (`logs/regua-no-ar-2026-09-30.log`):
        #
        #     SEM DESAFIO   dias [1, 0, 1]   solucao 11,0   NENHUM dia na escada
        #     01/10: magno resolveu 2 de 10   05/10: magno resolveu 0 de 10
        #
        # ⚠️ **Falta de candidato e excesso de dificuldade ao mesmo tempo.** O
        # acervo da receita tem 96% de moldes curtos para tres pecas, que o piso
        # de 9 descarta; os que sobram sao os que nem o Magno resolve. O criterio
        # do dono de 12/09 (§8k-0) pede desafio *"resolvivel, nao muito dificil"*.
        #
        # ⛔ **E o acervo proprio nao salva esta variante**, como salvou a de duas:
        # a maratona do gerador, em 4.881 FENs reais, achou **2** moldes de tres
        # pecas na faixa do hub. Nao ha o que pescar ali.
        #
        # ⚠️ **O codigo dela nao se perde:** continua em `A_MEDIR`, no medidor
        # (`scripts/medir_variantes_do_editorial.py`), e volta com um acervo
        # proprio de tres pecas - que precisa de uma pescaria dirigida, e nao da
        # maratona. Detalhe em `docs/historico_decisoes.md`, 2026-09-30 (3).
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # OS DOIS TIPOS NOVOS DE DAMAS — MEDIDOS COM REGUA EM 16/09/2026
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ **ESTA FOI A PRIMEIRA MEDICAO QUE OLHOU A REGUA, E ELA RESPONDE OUTRA
    # PERGUNTA.** Ate 15/09/2026 o script dizia *"a variante gera?"* — quantos
    # candidatos saem no dia mais fraco. ⛔ **O job nao publica qualquer
    # candidato:** ele percorre os tres e publica o **primeiro que cai na banda**
    # de dificuldade `[0,70; 0,80]`. Sao perguntas diferentes, e as seis variantes
    # abaixo deram `✅ FOLGA 3 de 3` na primeira **e** tiveram dia fora da banda
    # na segunda.
    #
    # ⚠️ **Entao cada linha daqui leva DOIS numeros**, e o segundo e novo:
    #
    #     FOLGA 3 de 3          → sempre houve candidato (a pergunta antiga)
    #     banda 2 de 3 dias     → em 2 dos 3 dias algum deles estava calibrado
    #
    # ⛔ **Um dia fora da banda NAO deixa a fila vazia** — o job publica o
    # candidato mais proximo, e o relatorio diz por quanto ele erra. Dia
    # descoberto continua sendo `0 de 3` na primeira pergunta, e nenhuma destas
    # seis chegou perto disso.
    #
    # ⚠️ **A rodada inteira custou 5.005 segundos**, e e o preco de medir os dois
    # eixos: por variante, 3 dias x 3 candidatos x 3 mascotes x 10 execucoes.
    "damas_sacrificio": (
        Publicacao(
            # ✅ FOLGA (3 de 3) · banda em 2 de 3 dias · solucao 6,1 meios-lances · 498s
            #     01/10 ✅ candidato 2 → 0,77   ·   03/10 ✅ candidato 3 → 0,73
            #     05/10 ⛔ nenhum dos 3 (0,83 · 1,00 · 0,57) — erra por **0,03**
            #
            # ⚠️ **E a mais bem calibrada das tres, e por isso abre a lista:** o
            # unico dia em que ela escapa da banda escapa por 0,03 — menos que um
            # passo da grade de 10 execucoes, que e 0,10.
            parametros={"capturar": 2, "entregar": 1},
            # ⚠️ Sobram pecas dos dois lados: a partida continua depois da troca.
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_sacrificio,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · banda em 2 de 3 dias · solucao 6,3 meios-lances · 602s
            #     01/10 ✅ candidato 2 → 0,77   ·   05/10 ✅ candidato 1 → 0,73
            #     03/10 ⛔ nenhum dos 3 (1,00 · 0,90 · 0,97) — erra por 0,10
            #
            # ⚠️ **E a frase que da nome ao tipo** — *"troque 1 peca por 3"* —, e o
            # dia em que ela escapa escapa **para o lado facil**: os tres
            # candidatos daquele dia eram banais. ⛔ Banal e pior para o produto do
            # que duro, e e o que esta linha registra para quem remedir.
            parametros={"capturar": 3, "entregar": 1},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_sacrificio,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · banda em 2 de 3 dias · solucao 7,7 meios-lances · 805s
            #     01/10 ✅ candidato 2 → 0,77   ·   05/10 ✅ candidato 1 → 0,73
            #     03/10 ⛔ nenhum dos 3 (1,00 · 0,87 · 0,13) — erra por 0,07
            #
            # ⚠️ **A mais longa das tres** (7,7 contra 6,1), e o criterio 6 do dono
            # — *"de preferencia muitos lances"* — e o que a mantem aqui apesar de
            # ela ser tambem a mais cara de gerar.
            parametros={"capturar": 3, "entregar": 2},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_sacrificio,
        ),
    ),
    "damas_sobreviver": (
        Publicacao(
            # ✅ FOLGA (3 de 3) · **banda nos 3 de 3 dias** · solucao 15,0 · 557s
            #     01/10 ✅ candidato 1 → 0,80   ·   03/10 ✅ candidato 1 → 0,73
            #     05/10 ✅ candidato 2 → 0,70
            #
            # ✅ **A UNICA VARIANTE DO CATALOGO QUE ACERTOU A BANDA NOS TRES DIAS**,
            # e ela chegou aqui por correcao: a primeira versao pedia
            # `material_restante >= 1` — *"voce ainda esta de pe"* —, e a Cacau
            # resolvia **30 de 30**, com a escada do produto invertida. ⚠️ O piso
            # relativo (`M - 2`) e o que cobra habilidade.
            parametros={"lances": 8, "entregar": 2},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_sobreviver,
            # ⛔ **O TETO E O BOTAO DESTE TIPO, e nao o enunciado.** `lances: 8`
            # sao 16 meios-lances no minimo aritmetico (os dois lados alternam), e
            # o teto padrao era **12** quando esta linha entrou — publicar com ele
            # devolveria zero candidato
            # por aritmetica, sem erro nenhum no log.
            nu_maximo_de_meios_lances=18,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · banda em 2 de 3 dias · solucao 15,0 · 1.136s
            #     01/10 ✅ candidato 3 → 0,70   ·   05/10 ✅ candidato 1 → 0,77
            #     03/10 ⛔ nenhum dos 3 (0,57 · 0,37 · 0,40) — erra por 0,13
            #
            # ⚠️ **Aperta o MATERIAL sem mexer no tempo**, e o dia que ela perde
            # perde para o lado **duro** — o oposto do dia ruim do sacrificio.
            # ✅ E e a rede da de cima: com duas variantes, um dia fraco de uma nao
            # deixa o tipo sem candidato.
            parametros={"lances": 8, "entregar": 1},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_damas_sobreviver,
            nu_maximo_de_meios_lances=18,
        ),
        # ⛔ **`{lances: 10, entregar: 2}` NAO ENTRA, e foi a REGUA que a barrou.**
        #
        # ✅ FOLGA (3 de 3) na pergunta antiga — ela gera candidato todo dia —, e
        # ⛔ **banda em 1 de 3 dias**: 01/10 (0,37 · 0,47 · 0,23, erro 0,23) e
        # 03/10 (0,63 · 0,47 · 0,17, erro 0,07) sairiam **duros**, e cinco dos seis
        # candidatos desses dois dias ficaram abaixo da banda.
        #
        # ⚠️ **Dois lances a mais de resistencia mudam o degrau, e nao so o
        # numero**: 19,0 meios-lances contra 15,0, com teto 22 e 1.407s de geracao
        # — a mais cara de todas as variantes do catalogo.
        #
        # ⛔ **Ela e o unico ⛔ desta rodada, e e o que prova que a regua serve
        # para alguma coisa:** pela pergunta antiga as seis eram iguais.
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # OS QUATRO TIPOS NOVOS DE PONTINHOS — MEDIDOS EM 14/09/2026
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ **A rodada inteira custou 254 segundos** (`em-avaliacao`, 3 dias, 20
    # tentativas por candidato). Os numeros de cada variante estao na linha dela.
    #
    # ⛔ **O que NAO entrou, e por que:**
    #
    #   · `{turnos: 6}` e `{turnos: 8}` do `nao_entregar` — **SEM DESAFIO nos
    #     tres dias**. ⚠️ A sondagem de UM dia tinha apontado o 6 (11 meios-lances
    #     numa amostra), e a rodada de tres dias desmentiu. Mesma licao do dia
    #     2026-09-18, e o motivo de a medicao ter tres dias.
    #   · `{turnos: 6}` do `paciencia` — idem, zero nos tres.
    #   · `{ganhar: 5, ceder: 1}` do `troca_favoravel` — NO LIMITE, e ha duas
    #     variantes melhores do mesmo tipo.
    "pontinhos_nao_entregar": (
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 6,6 meios-lances · 7s
            #
            # ⚠️ **Uma variante so, e e o que a medicao permite.** Este tipo vive
            # numa faixa estreita: 4 da folga cheia, 6 e 8 dao zero. ⛔ Nao ha
            # segunda variante para publicar, e inventar uma sem medida e o que
            # este editorial existe para impedir.
            parametros={"lances": 4},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_nao_entregar,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
    ),
    "pontinhos_economia_de_lances": (
        # ⚠️ **O tipo mais generoso do catalogo**: FOLGA (3 de 3) nas TRES
        # variantes medidas, com solucoes de 9,0 a 10,1 meios-lances. Nao houve
        # variante ruim para descartar.
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 10,1 meios-lances · 20s
            parametros={"caixas": 5, "lances": 8},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_economia,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 10,1 meios-lances · 20s
            #
            # ⚠️ **Mesma solucao media da de cima, e mesmo assim ela entra:** o
            # que muda e a promessa na tela — sete lances contra oito para as
            # mesmas cinco caixas —, e e a promessa que a pessoa le. ⛔ Os dois
            # numeros iguais aqui querem dizer *"o gerador acha as mesmas
            # solucoes"*, e nao *"a tarefa e a mesma"*.
            parametros={"caixas": 5, "lances": 7},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_economia,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 9,0 meios-lances · 12s
            # A mais facil das tres, e a que abre o tipo para quem nunca o viu.
            parametros={"caixas": 4, "lances": 6},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_economia,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
    ),
    "pontinhos_troca_favoravel": (
        Publicacao(
            # ⚠️ APERTADO (2 de 3) · dias [3,3,2] · 10,0 meios-lances · 20s
            #
            # ⛔ **Entra APERTADO de proposito, e a conta e explicita:** 10,0
            # meios-lances contra os 7,6 da variante folgada. ⚠️ APERTADO ainda
            # publica com escolha (dois candidatos no pior dia), e o criterio 6
            # do dono (*"de preferencia muitos lances"*) decide o empate.
            parametros={"ganhar": 5, "ceder": 2},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_troca,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 7,6 meios-lances · 18s
            # ⚠️ **E a rede da de cima:** com duas variantes, um dia fraco da
            # apertada nao deixa o tipo sem candidato.
            parametros={"ganhar": 4, "ceder": 2},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_troca,
            nu_lances_de_preparo=14,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
    ),
    "pontinhos_paciencia": (
        Publicacao(
            # ✅ FOLGA (3 de 3) · dias [3,3,3] · 5,0 meios-lances · 6s
            #
            # ⚠️ **E o mais curto dos quatro** (5,0 contra 10,1), e isso e
            # sabido. ⛔ Ele entra assim mesmo porque a tarefa dele **nao existe
            # em nenhum outro tipo**: e o unico em que o acerto e nao jogar o
            # lance obvio, e variedade de TAREFA e o criterio 1 do dono.
            #
            # ⏳ `{lances: 4}` mediu NO LIMITE (1 de 3, 7,0 meios-lances) e ficou
            # de fora: um tipo de variante unica nao sobrevive a um dia fraco.
            parametros={"lances": 3},
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_pontinhos_paciencia,
            # ⛔ O Pontinhos fica fora da faixa do hub — ver
            # `SEM_PISO_NO_PONTINHOS`: a decisao e do dono, e o tabuleiro
            # pequeno ja evita os dois extremos aqui.
            nu_minimo_de_meios_lances=SEM_PISO_NO_PONTINHOS,
            # ⛔ O teto que o Pontinhos ja tinha: sem esta linha ele herdaria o
            # padrao novo (20) — ver `MAXIMO_DE_HOJE_NO_PONTINHOS`.
            nu_maximo_de_meios_lances=MAXIMO_DE_HOJE_NO_PONTINHOS,
        ),
    ),
    # ── Quatro em Linha ────────────────────────────────────────────────────
    # ⚠️ **O primeiro tipo do Quatro no ar** (T124b da spec 010, 20/10/2026): a
    # regua dos dez tipos (T117) aprovou tres, e o dono segurou dois deles
    # (`DECISOES-do-dono.md` §8zzzl) - a unica coluna foi aposentada e as
    # encostadas esperam um resolvedor proprio (T124c). Os outros dois abaixo
    # dela, o *"venca em ate 7"* e o Segure, subiram na T124c (21/10), depois da
    # remedicao com o preparo 22 e 40 tentativas por candidato. ⛔ Estar
    # aqui NAO faz o job gerar desafio do Quatro: o jogo entra pela ADOCAO
    # (`gerador.JOGOS_EM_ADOCAO`, T120), e so toma dias quando algum aparelho
    # tiver a versao minima - ou pelo `--forcar-jogo` do `des` (T121).
    "quatro_virada": (
        Publicacao(
            # ✅ Medida em 20/10/2026 (`medir_variantes_do_editorial.py quatro
            # --com-regua`): FOLGA `[3, 3, 3]`, na escada nos TRES dias, solucao
            # de 14,8 meios-lances. ⚠️ A regua mede a virada de verdade porque o
            # objetivo e vencer, que e o que os personagens tentam.
            # A prova nao limita a distancia da vitoria: o teto e o que resta
            # do tabuleiro.
            # ⚠️ **A medicao acima e da prova ANTIGA** (so a heuristica abaixo
            # de zero). Desde 27/10/2026 a virada pede ameaca a mais do
            # adversario e heuristica de uma ameaca (historico do backend,
            # "2026-10-27 (11)"); as posicoes aprovadas mudaram, e a regua
            # precisa ser refeita antes de confiar no `[3, 3, 3]`.
            # ⚠️ **Preparo 16, e nao 12, desde a prova nova** (historico,
            # "2026-10-27 (13)"): com 12 a 18 lances jogados quase ninguem
            # ameaca nada ainda, e o dia 28/10 ficou sem desafio. Medido em 18
            # dias, sem regua, junto das 120 tentativas do tipo
            # (`gerador.TENTATIVAS_POR_TIPO`): preparo 12 deixou 2 dias vazios;
            # 16, nenhum, com solucoes de 9 a 25 meios-lances (mediana 13).
            parametros={},
            nu_lances_de_preparo=16,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 16,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro(None),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_vencer_em_n": (
        # ⛔ **`{lances: 5}` e `{lances: 6}` NAO SUBIRAM em 21/10/2026** (T124c),
        # remedidas com o preparo 22 (historico do backend, "2026-10-21 (7)").
        # Ficam aqui comentadas, com a medicao, para quem pensar em reabri-las:
        # o problema da 5 nao e falta de posicao, e o gabarito contra quem erra
        # vencer abaixo do piso - mais tentativas nao o resolvem.
        # Publicacao(
        #     # ⛔ Medida em 20/10: SEM DESAFIO `[0, 0, 0]` (sem vitoria forcada em
        #     # exatamente N). Gabarito de 9 meios-lances: o piso da faixa do hub.
        #     # ⚠️ Preparo 22, e nao 12 (T124c, 21/10/2026): a suposicao "a vitoria
        #     # em 5 e coisa de meio de jogo" estava errada. Com 12 a 18 lances
        #     # jogados, as vitorias forcadas que a busca prova estao a 14-23
        #     # meios-lances, e so 3 de 560 posicoes do acervo passam em N=5;
        #     # com 22 a 28, 39 de 560 (7%). Medido com
        #     # `scripts/medir_fases_das_posicoes_quatro.py` (historico do backend,
        #     # "2026-10-21 (7)").
        #     # ⛔ Remedida em 21/10 com o preparo 22: `[0, 3, 3]`. A posicao passou
        #     # a existir (7 passaram na prova no dia 1), mas o gabarito contra o
        #     # adversario do dia, que erra, vence em 2 a 4 lances, abaixo do piso.
        #     parametros={"lances": 5},
        #     nu_lances_de_preparo=22,
        #     ic_chegada_encerra_partida=True,
        #     medidas=_medidas_do_quatro_vencer_em_n,
        #     co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        # ),
        # Publicacao(
        #     # ⛔ Medida em 20/10: SEM DESAFIO `[1, 0, 0]`, e facil (Cacau 0,70).
        #     # 11 meios-lances; a rede da de cima. Preparo 22 pela mesma medicao
        #     # da variante acima: com 22 a 28 lances, 42 de 560 passam em N=6 (eram 9).
        #     # ⛔ Remedida em 21/10 com o preparo 22: APERTADO `[3, 2, 3]`, mas na
        #     # escada so em 1 de 3 dias (errou por 0,02 nos outros dois).
        #     parametros={"lances": 6},
        #     nu_lances_de_preparo=22,
        #     ic_chegada_encerra_partida=True,
        #     medidas=_medidas_do_quatro_vencer_em_n,
        #     co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        # ),
        Publicacao(
            # ⚠️ Nova em 21/10/2026 (T124c): com o preparo 22, o `{lances: 5}`
            # tem posicao, mas o gabarito contra o adversario do dia (que erra)
            # vence em 3 ou 4 lances, abaixo do piso de 9 meios-lances. Com N=7
            # (13 meios-lances) a vitoria contra quem erra ainda tende a ficar
            # acima do piso. ✅ Medida em 21/10: FOLGA `[3, 3, 3]`, na escada nos
            # TRES dias (o 1º candidato de cada um), solucao de 11,7 meios-lances.
            # E a unica das tres que passa (`{5}`: `[0, 3, 3]`; `{6}`: 1 de 3 na
            # escada, errando por 0,02 duas vezes).
            parametros={"lances": 7},
            nu_lances_de_preparo=22,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro_vencer_em_n,
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_segurar_magno": (
        Publicacao(
            # ⛔ Medida em 20/10: SEM DESAFIO `[3, 0, 0]` (falta o empate provado).
            # ✅ Remedida em 21/10, com 40 tentativas por candidato (eram 20):
            # APERTADO `[3, 2, 2]`, na escada em 2 de 3 dias (o 1º errou por 0,02),
            # solucao de 18,1 meios-lances. Passa no criterio e sobe.
            # ⛔ Contra o Magno e so ele: e o nome do tipo.
            # Preparo 22: o empate so se PROVA com o fim ao alcance da busca.
            parametros={},
            nu_lances_de_preparo=22,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 22,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro(None),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
            co_personagens=("magno",),
        ),
    ),
    "quatro_vencer_diagonal": (
        Publicacao(
            # ✅ **No ar desde 21/10/2026** (T124c, defeito 1): com o perseguidor do
            # objetivo como solucionador (`gerador.SOLUCIONADOR_POR_TIPO`, v3), a
            # regua deu FOLGA `[3, 3, 3]` e escada em 2 de 3 dias (o 3o errou por
            # 0,02). Historico do backend, "2026-10-21 (9)".
            # Antes, em 20/10, sem o perseguidor: FOLGA e 1 de 3 na escada - a regua
            # nao media este tipo. Preparo 10: a diagonal precisa de tabuleiro livre.
            parametros={},
            nu_lances_de_preparo=10,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 10,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("vitoria_diagonal"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_encostadas": (
        Publicacao(
            # ✅ **No ar desde 21/10/2026** (T124c, defeito 1): com o perseguidor do
            # objetivo como solucionador (`gerador.SOLUCIONADOR_POR_TIPO`, v3), a
            # regua deu FOLGA `[3, 3, 3]` e escada em 2 de 3 dias (o 3o errou por
            # 0,02). Historico do backend, "2026-10-21 (9)".
            # Antes, em 20/10, sem o perseguidor: FOLGA e 3 de 3 na escada, mas por
            # acaso - o personagem nao perseguia o objetivo (§8zzzl). O alvo e o
            # que ja esta encostado mais tres.
            parametros={CHAVE_A_MAIS_ENCOSTADAS: 3},
            nu_lances_de_preparo=10,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 10,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("pecas_encostadas"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_golpe_duplo": (
        Publicacao(
            # ✅ **No ar desde 21/10/2026** (T124c): com a posicao do BANCO pescado
            # (`banco_forcavel_quatro`) e o perseguidor, a regua deu FOLGA `[3, 3, 3]`
            # e escada em 3 de 3 dias. Historico do backend, "2026-10-21 (13)".
            # ⛔ Medida em 20/10: SEM DESAFIO `[0, 0, 2]` (T124c), por falta de
            # posicao. ⚠️ Desde 21/10 a posicao vem do BANCO pescado
            # (`banco_forcavel_quatro`, §8zzzn): o "preparo" e o comprimento
            # minimo de uma posicao do banco, e o teto cobre o tabuleiro inteiro
            # a partir dela. Duas linhas com a mesma peca: o nome do tipo.
            parametros={"linhas": 2},
            nu_lances_de_preparo=_PREPARO_DO_BANCO,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - _PREPARO_DO_BANCO,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("linhas_no_lance_final"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_linha_de_cinco": (
        Publicacao(
            # ✅ **No ar desde 21/10/2026** (T124c): com a posicao do BANCO pescado
            # (`banco_forcavel_quatro`) e o perseguidor, a regua deu FOLGA `[3, 3, 3]`
            # e escada em 2 de 3 dias (o 1o errou por 0,05). Historico do backend,
            # "2026-10-21 (13)".
            # ⛔ Medida em 20/10: SEM DESAFIO `[0, 2, 3]` (T124c), por falta de
            # posicao. ⚠️ Desde 21/10 a posicao vem do BANCO pescado (ver o golpe
            # duplo, acima). Cinco: um a mais que o alinhar da modalidade de hoje.
            parametros={"tamanho": 5},
            nu_lances_de_preparo=_PREPARO_DO_BANCO,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - _PREPARO_DO_BANCO,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("maior_linha"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_sem_o_meio": (
        Publicacao(
            # ✅ **No ar desde 22/10/2026** (T124c): com o piso de 9 lances da
            # pessoa (§8zzzq) e sem a Cacau (abaixo), a regua de 18 dias deu
            # FOLGA `[3] x 18` e escada em 13 de 18 dias (criterio 12; os cinco
            # de fora erraram por 0,02 a 0,12). Historico "2026-10-22 (3)".
            # ⛔ Medida em 20/10: SEM DESAFIO `[1, 1, 0]`, curto e facil (T124c).
            # ⚠️ Desde 21/10 a posicao vem do BANCO pescado (ver o golpe duplo,
            # acima), com a vitoria sem o meio a pelo menos 7 lances da pessoa -
            # *"resolver o desafio em tao poucos lances do jogador humano e muito
            # ruim"* (o dono, §8zzzn). O teto deixou de ser o da prova (8 lances):
            # o banco tem vitorias de ate 12, e o teto cobre o tabuleiro inteiro.
            # So em modalidade de largura impar (o banco so tem o tradicional).
            parametros={},
            nu_lances_de_preparo=_PREPARO_DO_BANCO,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - _PREPARO_DO_BANCO,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("lances_na_coluna_central"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
            # ⛔ **Nunca contra a Cacau** (decisao do dono, 22/10/2026). Remedido
            # em 18 dias sem esta restricao: contra a Cacau, 0 de 4 dias na
            # escada, e nos 12 candidatos a Pita venceu de 6 a 10 em 10 - ela
            # defende tao mal que vencer sem o meio deixa de separar os niveis.
            # Precedente: a cadeia longa do Pontinhos, que pelo motivo inverso
            # nunca e contra o Magno.
            co_personagens=("pita", "tex", "magno"),
        ),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    # "Encoste N pecas em ate M lances" (T143, §8zzzr): o primeiro tipo do Quatro
    # que fecha NO MEIO da partida.
    #
    # ⚠️ **A grade e M de 5 a 7, e nao de 3 a 5 como a proposta dizia**: o piso
    # do gabarito e de 9 meios-lances (`MINIMO_DE_MEIOS_LANCES_PADRAO`, a regra
    # do dono de 11/09 contra o desafio resolvido em 3 lances), e com M = 3 ou 4
    # a solucao inteira caberia em 5 ou 7 meios-lances - nenhum candidato
    # passaria. Com M = 5 o gabarito tem de usar os cinco lances.
    #
    # O `a_mais` e `M + k`: k = 1 ou 2 pecas SOLTAS a juntar alem de jogar
    # colado (a prova recusa a posicao com menos de k soltas). O teto do
    # gabarito e `2M - 1`: depois do M-esimo lance da pessoa a janela fechou, e
    # mais meios-lances nao mudariam o veredito.
    #
    # ⛔ `ic_chegada_encerra_partida=False`: sem `vitoria` na chegada, o desafio
    # fecha no instante em que o alvo e alcancado, e a partida continua (o
    # cartao "Desafio resolvido" da T129). Preparo 10, o do `quatro_encostadas`.
    #
    # ✅ Triagem com regua em 9 dias (22/10/2026, historico do backend
    # "2026-10-22 (4)"), criterio 6 de 9 dias na escada. As seis em FOLGA (3 de
    # 3 todos os dias); na escada:
    #
    #     M5 k1  5/9  ⛔ sai (a Pita fica alta: o pareado ja dava 0,77)
    #     M5 k2  8/9  ✅
    #     M6 k1  6/9  ✅
    #     M6 k2  6/9  ✅
    #     M7 k1  6/9  ✅
    #     M7 k2  5/9  ⛔ sai
    #
    # ✅ **No ar desde 22/10/2026** (T143): as quatro que ficaram foram aos 18
    # dias (DECISOES §8zzzr item 12; os dias 10 a 18 com o medidor retomavel,
    # historico "2026-10-22 (6)"), criterio 12 de 18 dias na escada:
    #
    #     M5 k2  8 + 4 = 12/18  ✅ no limite (fora em 5 dos 9 novos; 4 deles faceis demais)
    #     M6 k1  6 + 6 = 12/18  ✅
    #     M6 k2  6 + 6 = 12/18  ✅
    #     M7 k1  6 + 7 = 13/18  ✅
    #
    # FOLGA `[3] x 18` nas quatro; os dias fora erraram por 0,02 a 0,12.
    "quatro_encoste": tuple(
        Publicacao(
            parametros={"lances": lances, CHAVE_A_MAIS_ENCOSTADAS: lances + juntar},
            nu_lances_de_preparo=10,
            nu_maximo_de_meios_lances=2 * lances - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_quatro("pecas_encostadas"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        )
        # Os pares (M, k) que passaram na triagem; (5, 1) e (7, 2) sairam.
        for lances, juntar in ((5, 2), (6, 1), (6, 2), (7, 1))
    ),
    # ─────────────────────────────────────────────────────────────────────────
    # "Forme a figura" (T147, §8zzzr): a segunda forma que fecha no meio, e a
    # prioridade do dono (*"sera o mais legal do App"*, item 7).
    #
    # Uma variante por FIGURA do catalogo e por FOLGA: `{"figura": "t",
    # "folga": 2}`. O prazo publicado e `distancia + folga`, medido na posicao
    # (`parametros_efetivos`), e por isso o teto do gabarito daqui e o do maior
    # prazo possivel; o gerador o aperta para `2M - 1` em cada candidato.
    #
    # ⛔ `ic_chegada_encerra_partida=False`, como no Encoste: a figura formada
    # fecha o desafio, e a partida continua. Preparo 10, o do Encoste.
    #
    # ✅ Triagem com regua em 9 dias (23/10/2026, historico do backend
    # "2026-10-23 (4)"), criterio 6 de 9 dias na escada (o do Encoste). Dias na
    # escada por folga 1 · 2 · 3 (✅ = passou):
    #
    #     t         5 · 6✅ · 7✅        losango   7✅ · 6✅ · 5
    #     mais      5 · 4  · 4          c         6✅ · 5  · 6✅
    #     z         4 · 4  · 6✅        i         3  · 6✅ · 6✅
    #     igual     6✅ · 7✅ · 5        quadrado  3  · 7✅ · 7✅
    #     l         4 · 5  · 4          v_grande  4  · 4  · 4
    #     xis       5 · 5  · 7✅
    #
    # Ficam 14 variantes de 8 figuras. ⚠️ Duas com pouca sobra de candidatos no
    # dia mais fraco: losango folga 1 (2 de 3) e i folga 2 (1 de 3, "no
    # limite"); passaram pela escada, que e o criterio. O mais, o L e o V
    # grande saem nas tres folgas; ⚠️ nao e o caso "so na escada contra os
    # fracos" da §8zzzr item 7: nos 9 dias os dias fora se concentram com a
    # Cacau e a Pita de ADVERSARIO, e nao com o Tex e o Magno (2 ou 3 dias por
    # adversario, pouco para afirmar mais). As figuras continuam no catalogo
    # (`figuras_quatro.FIGURAS_QUATRO`); sai so a variante do editorial.
    #
    # ✅ As 14 foram aos 18 dias (23/10/2026; os dias 10 a 18 com o medidor
    # retomavel, historico "2026-10-23 (5)"), criterio 12 de 18 dias na escada.
    # Triagem + dias 10 a 18:
    #
    #     z 3         6 + 6 = 12  ✅ no limite
    #     igual 1     6 + 8 = 14  ✅ (um dia com 1 candidato so)
    #     igual 2     7 + 8 = 15  ✅
    #     i 2         6 + 8 = 14  ✅
    #     i 3         6 + 8 = 14  ✅
    #     quadrado 2  7 + 8 = 15  ✅
    #     quadrado 3  7 + 6 = 13  ✅
    #     xis 3       7 + 6 = 13  ✅
    #     t 2 · t 3   10 · 11     ⛔ saem
    #     losango 1 · 2   9 · 10  ⛔ saem
    #     c 1 · c 3   10 · 10     ⛔ saem
    #
    # Ficam 8 variantes de 5 figuras. ⚠️ Nos 18 dias, com a CACAU de
    # adversario, 12 das 14 ficaram na escada em 0 a 2 dias de 4 (o quadrado,
    # em 4 e 3); com o Magno, 2 a 4 de 4. A §8zzzr item 7 previa o contrario.
    #
    # ⚠️ **A grade voltou a ser a COMPLETA** (23/10/2026, DECISOES §8zzzs): o
    # dono pediu as dezenove figuras validas da proposta (as onze acima e as oito
    # do segundo lote) numa medicao so, com 36 dias, em vez de lote a lote. Os
    # numeros acima ficam como o registro das rodadas de 9 e de 18 dias.
    #
    # ✅ **Os 36 dias das 57 variantes** (23/10/2026, historico do backend
    # "2026-10-23 (7)"), criterio 24 de 36 dias na escada. Passam 12 variantes,
    # de 7 figuras, com os quatro adversarios:
    #
    #     igual 1 · 2 · 3     29 · 29 · 28      quadrado 2 · 3   30 · 26
    #     i 2 · 3             27 · 27           i_longo 2 · 3    26 · 25
    #     igual_sanduiche 3   28                z 3 · xis 3      24 · 24 (no limite)
    #
    # ⚠️ **Contra a CACAU de adversario a regua nao certifica a figura**: nesses
    # dias os substitutos FORTES resolvem menos do que a faixa deles (o Magno
    # ficou abaixo 258 vezes, o Tex 183, somando as 57 variantes). Lendo os
    # mesmos dias sem os da Cacau (criterio 18 de 27), oito variantes que
    # ficaram fora se salvariam:
    #
    #     t 1 · 2 · 3   18 · 20 · 22     piramide 1         21
    #     i_longo 1     19               igual_sanduiche 2  19
    #     losango 1     18               v_grande 3         18
    #
    # ⛔ **Essa conta e uma RELEITURA, e nao uma medicao**: com a restricao o
    # rodizio de adversarios cai em outros dias. Por isso as oito entram aqui
    # SEM A CACAU e vao a uma rodada de confirmacao propria (decisao do dono,
    # 23/10/2026, DECISOES §8zzzt). O criterio e o mesmo, 24 de 36. As doze
    # aprovadas continuam com os quatro adversarios: nelas a Cacau funciona.
    # Saem nas tres folgas, mesmo sem a Cacau: mais, c, l, t_invertido, u, v,
    # escada e n (continuam no catalogo; sai so a variante).
    #
    # ✅ **A confirmacao do resgate** (23/10/2026, historico do backend
    # "2026-10-23 (8)"), as 20 variantes em 36 dias. As doze de controle
    # repetiram os numeros de cima, uma a uma. Das oito sem a Cacau, passam DUAS:
    #
    #     losango 1   29          i_longo 1   26
    #
    # e saem as outras seis, que ficaram abaixo dos 24 de 36:
    #
    #     t 1 · 2 · 3   23 · 20 · 23     piramide 1         20
    #     v_grande 3    23               igual_sanduiche 2  22
    #
    # ⚠️ A releitura errou para os dois lados (o losango, 18 de 27 lido, mediu
    # 29 de 36; o t 3, 22 de 27, mediu 23): o rodizio em outros dias pesa mais
    # do que a conta previa, e e por isso que a confirmacao existiu.
    #
    # ✅ **No ar desde 27/10/2026** (T150, depois da T149): as variantes que a
    # regua aprovou sairam de `EDITORIAL_FORA_DO_AR` para ca (promover e mover).
    #
    # ⚠️ **A ORDEM daqui e a ordem em que as figuras aparecem** (DECISOES
    # §8zzzu): o "Forme a figura" e o tipo em destaque do Quatro e anda UMA
    # variante por aparicao (`gerador.escolher_variante`, `vezes_do_destaque`),
    # e nao pelo odometro da data. Por isso a lista INTERCALA as figuras: as "em
    # pe" (i, i longo) se alternam com as outras, e duas casas
    # vizinhas nunca tem a mesma figura - nem a ultima com a primeira, porque a
    # volta recomeca. Cadeado: `test_receitas_do_quatro.py`
    # (`test_figuras_vizinhas_no_editorial_sao_diferentes`).
    "quatro_figura": tuple(
        Publicacao(
            parametros={
                figuras_quatro_mod.CHAVE_FIGURA: nome,
                figuras_quatro_mod.CHAVE_FOLGA_DA_FIGURA: folga,
            },
            nu_lances_de_preparo=10,
            nu_maximo_de_meios_lances=2
            * (figuras_quatro_mod.DISTANCIA_MAXIMA_DA_FIGURA + folga)
            - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_quatro(None),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
            # `None` = os quatro adversarios; a tupla = so esses.
            co_personagens=personagens,
        )
        # ⚠️ A variante 0 continua o Z com folga 3: e dela que saem os botoes de
        # referencia do medidor e do teste do teto (17).
        #
        # As doze aprovadas nos 36 dias jogam contra os quatro adversarios; as
        # duas do resgate (i_longo 1 e losango 1), sem a Cacau.
        #
        # A exclamacao (DECISOES §8zzzu item 3) foi medida em 27/10/2026 e NAO
        # entrou: 11, 19 e 21 de 36 dias na escada nas folgas 1, 2 e 3 (o
        # criterio e 24). Na mesma rodada as 14 daqui, medidas de novo como
        # controle, repetiram os numeros da confirmacao de 23/10. Ela continua
        # no catalogo (`figuras_quatro.py`), como o T e o "+".
        for nome, folga, personagens in (
            ("z", 3, None),
            ("i_longo", 2, None),
            ("igual", 1, None),
            ("quadrado", 2, None),
            ("i", 2, None),
            ("losango", 1, _FIGURA_SEM_A_CACAU),
            ("i_longo", 3, None),
            ("igual", 2, None),
            ("igual_sanduiche", 3, None),
            ("i", 3, None),
            ("xis", 3, None),
            ("i_longo", 1, _FIGURA_SEM_A_CACAU),
            ("quadrado", 3, None),
            ("igual", 3, None),
        )
    ),
    # ═════════════════════════════════════════════════════════════════════
    # Xadrez (T072 da spec 012): os onze tipos, NO AR desde 21/11/2026 (T078,
    # depois da regua da T077; a troca ficou em [EDITORIAL_FORA_DO_AR])
    # ═════════════════════════════════════════════════════════════════════
    # ⚠️ **Os numeros sao PALPITE, e a 1a rodada da regua os reprovou** (T077,
    # 21/11/2026; historico do backend "2026-11-21 (3)"). A regra do `EDITORIAL`
    # continua valendo: nenhuma variante vai ao ar sem a rodada da regua anotada
    # ao lado, e a promocao (T078) MOVEU os onze de `EDITORIAL_FORA_DO_AR` para
    # ca. ✅ Na 6a e na 7a reguas (historico "2026-11-21 (10)" e "(11)") todos
    # ficaram em 6 de 9 dias ou mais, com os numeros que estao abaixo. Os K ficam os da T072 (2
    # nas contagens, 3 nos xeques seguidos, no maximo 4, PRD §8.4): baixar para 1
    # foi RECUSADO pelo dono, "deixara o desafio muito trivial". O que mudou foi
    # o N, a 2a leitura (`DECISOES-do-dono.md` §8zzzz61, "mais lances"):
    #   · os tres "Passe N" (a Cacau cumpria 0,40 a 0,60, a Pita 0,70): 10 -> 15
    #     no proteger e no sem levar xeque, 8 -> 12 no nao perder. Cada lance a
    #     mais e mais uma chance de errar;
    #   · os cinco de captura e de xeque (nem o Magno passava de 0,40, e o dia
    #     ficava sem candidato): 8 -> 12, junto com a nota do perseguidor que olha
    #     um lance adiante;
    #   · o atravessar (APERTADO, o Magno em 0,40 a 0,70): 8 -> 10;
    #   · o mate: 5 -> 3, e e o tamanho do PROBLEMA que manda (o sorteio so pega
    #     mate em N ou menos). Medido em 21/11/2026, 12 problemas por tamanho,
    #     5 execucoes por personagem: mate em 2 = Cacau 0,25 / Pita 0,43 / Tex
    #     0,76 / Magno 1,00; em 3 = 0,09 / 0,36 / 0,42 / 1,00; em 4 = 0,06 / 0,00
    #     / 0,09 / 1,00; em 5 = 0,00 / 0,09 / 0,00 / 0,98. So o 2 e o 3 cabem na
    #     escada (o Tex desaba no 4).
    #   · a troca fica (a unica na escada, 2 de 3 dias).
    #   A 2a regua (historico "2026-11-21 (5)") pos na escada a troca, o mate, o
    #   atravessar e o "coma 2 com a espia" (2 de 3 dias cada), e todos os tipos
    #   passaram a ter candidato. Nos tres em que o Magno ficou abaixo do piso
    #   dele (0,75) nos dias que erraram, o N sobe de novo, 12 -> 15: o xeque com
    #   a espia (0,50 a 0,70), os xeques seguidos (0,60) e o comer com a classe
    #   (0,50 a 0,70). Os outros ficam: erraram por 0,02 a 0,08, para lados
    #   diferentes em dias diferentes, e com 10 execucoes por mascote isso e uma
    #   partida a mais ou a menos; a 3a rodada mede em 9 dias.
    #   A 3a regua (9 dias, historico "2026-11-21 (6)") deixou so o "coma 2 com a
    #   espia" no criterio (6 de 9). O dono pos o TETO EM 20 LANCES
    #   (`DECISOES-do-dono.md` §8zzzz63), e a alavanca sobe onde o erro tem lado:
    #   os faceis demais (proteger 15 -> 20, nao perder 12 -> 15) e os dificeis
    #   demais (atravessar 10 -> 12, xeque com a espia e xeques seguidos 15 ->
    #   18, troca 8 -> 10). O mate (dificil: a Pita e o Tex baixos) vai a 2: so
    #   o mate em 2 (Cacau 0,25 / Pita 0,43 / Tex 0,76 / Magno 1,00 na medida
    #   por tamanho). Sem lado (sem levar xeque, comer com a classe, comer o
    #   alvo), o N fica; nos dois ultimos o defeito era a POSICAO (o alvo e a
    #   classe comida fora do alcance, `posicoes_xadrez.PECAS_LONGE_DO_ALCANCE`).
    #   O comer com a classe vai ao teto, 15 -> 20: mesmo com a posicao e o
    #   filtro da peca que come, o Magno perseguindo ficava em 0,19 (a maioria
    #   das janelas acabava com UMA captura).
    #   A 4a regua (historico "2026-11-21 (8)") pos tres no criterio (comer com
    #   a classe, coma 2 com a espia, nao perder: 6 de 9). Os dois de xeque erram
    #   para o lado dificil (o Magno em 0,40 a 0,70 nos xeques seguidos, o Tex
    #   em 0,00 a 0,40 no xeque com a espia) e vao ao teto, 18 -> 20. Os outros
    #   ficam: erravam para os dois lados, e 18 dos 47 dias reprovados erravam
    #   so pela borda de 0,05 que as 10 execucoes da sonda nao alcancavam (a
    #   sonda passou as 20 do job, e o xadrez a 6 candidatos por dia).
    #   A 5a regua (historico "2026-11-21 (9)") pos seis no criterio. Dos que
    #   faltam, dois erram para o lado FACIL nos dias reprovados e descem um
    #   lance: atravessar 12 -> 11 (a Pita em 0,55 e 0,60, a Cacau e o Tex 0,05
    #   acima) e sem levar xeque 15 -> 14 (a Pita em 0,50 e 0,65). O comer o alvo
    #   erra para os dois lados (fica), e os xeques seguidos ja estao no teto.
    #
    # ⚠️ **As pecas (espia, alvo, classes, par da troca) nao estao aqui**: sao da
    # posicao do dia (`job/posicoes_xadrez.py`, T073), que as acrescenta aos
    # parametros. O editorial guarda so os numeros.
    #
    # ⚠️ **Os botoes da geracao tambem sao palpite.** O teto do gabarito e a
    # janela inteira (`2N - 1` meios-lances: N da pessoa e N - 1 do adversario,
    # porque o xadrez alterna estritamente); o piso e o padrao (9, ~5 lances),
    # menos no mate, cujo piso e o do problema mais curto do banco do Lichess
    # (mate em 2 = 3 meios-lances, T074). O preparo e o padrao: no xadrez a
    # posicao nao sai de autoplay, e quem decide o que ele quer dizer e a T073.
    #
    # ⚠️ **Os pesos das medidas de saida seguem o molde das damas** (ver
    # `_medidas_do_xadrez`): o numero do objetivo 0,6 e a economia de lances
    # 0,4 nos tipos com contagem; a economia sozinha nos de marco; e, nos tres
    # "Passe N", a propria clausula que nao volta atras, com peso 1 (binarios
    # por natureza, como a Paciencia e o Sobreviva).
    "xadrez_espia_comer": (
        Publicacao(
            parametros={"capturas": 2, "lances": 12},
            nu_maximo_de_meios_lances=2 * 12 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("capturas_da_espia", "capturas"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_espia_proteger": (
        Publicacao(
            parametros={"lances": 20},
            nu_maximo_de_meios_lances=2 * 20 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez_binario("espia_comida"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_espia_atravessar": (
        Publicacao(
            parametros={"lances": 11},
            nu_maximo_de_meios_lances=2 * 11 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("espia_na_ultima_fileira", None),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_espia_xeque": (
        Publicacao(
            parametros={"xeques": 2, "lances": 20},
            nu_maximo_de_meios_lances=2 * 20 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("xeques_da_espia", "xeques"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_espia_alvo": (
        Publicacao(
            parametros={"lances": 12},
            nu_maximo_de_meios_lances=2 * 12 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("alvo_comido_pela_espia", None),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_comer_com": (
        Publicacao(
            parametros={"capturas": 2, "lances": 20},
            nu_maximo_de_meios_lances=2 * 20 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("capturas_da_classe_marcada", "capturas"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_nao_perder": (
        Publicacao(
            parametros={"lances": 15},
            nu_maximo_de_meios_lances=2 * 15 - 1,
            ic_chegada_encerra_partida=False,
            # ⚠️ A medida e a do tipo de peca que a POSICAO escolheu
            # (`pecas_perdidas_<peca>`), lida dos parametros na hora.
            medidas=_medidas_do_xadrez_nao_perder,
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_xeques_seguidos": (
        Publicacao(
            parametros={"xeques": 3, "lances": 20},
            nu_maximo_de_meios_lances=2 * 20 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("maior_sequencia_de_xeques", "xeques"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_sem_levar_xeque": (
        Publicacao(
            parametros={"lances": 14},
            nu_maximo_de_meios_lances=2 * 14 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez_binario("xeques_recebidos"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    "xadrez_dar_mate": (
        Publicacao(
            parametros={"lances": 2},
            nu_maximo_de_meios_lances=2 * 2 - 1,
            # Mate em 2 (o mais curto que a T074 guarda) = 3 meios-lances. Com
            # o N em 2, o sorteio so pega mate em 2 (`provas_xadrez`).
            nu_minimo_de_meios_lances=3,
            # O unico do xadrez que encerra a partida: `vitoria` so vale no fim.
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_xadrez("vitoria", None),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    # As duas espias, no lugar da troca (21/11/2026, `DECISOES-do-dono.md`
    # §8zzzz64). ⚠️ **Duas variantes, de proposito**: nao ha medida ainda, e a
    # 7a regua mede as duas de uma vez. O ponto de partida e o `espia_comer`
    # (2 pecas em 12 lances, 9 de 9 dias na 6a regua): com duas pecas comendo,
    # a mesma janela fica mais facil, e a variante 1 pede uma peca a mais; a 2
    # pede as mesmas duas em menos lances. A que nao passar sai daqui.
    "xadrez_duas_espias": (
        Publicacao(
            parametros={"capturas": 3, "lances": 12},
            nu_maximo_de_meios_lances=2 * 12 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("capturas_da_espia", "capturas"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
        Publicacao(
            parametros={"capturas": 2, "lances": 10},
            nu_maximo_de_meios_lances=2 * 10 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("capturas_da_espia", "capturas"),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    # ═════════════════════════════════════════════════════════════════════════
    # O GAMAO (spec 014, T052): uma publicacao por tipo, com P e J da calibracao
    # (ver `_publicacao_do_gamao`). O `gamao_tirar` esta fora do ar (§8zzzz105).
    # ═════════════════════════════════════════════════════════════════════════
    "gamao_comer": (_publicacao_do_gamao("pedras_comidas", 2),),
    "gamao_trancar": (_publicacao_do_gamao("pilhas_na_reta_final", 4),),
    "gamao_escapar": (_publicacao_do_gamao("marcadas_a_salvo", 1),),
    "gamao_pilha": (_publicacao_do_gamao("maior_pilha", 6),),
}


# ═══════════════════════════════════════════════════════════════════════════
# O EDITORIAL FORA DO AR: os numeros dos tipos que ainda nao sao publicaveis
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **E o irmao de `tipos_de_desafio.RECEITAS_FORA_DO_AR`**, e mora separado
# pela mesma razao: `EDITORIAL` so aceita tipo que tem receita no ar (cadeado
# `test_o_editorial_NAO_publica_tipo_sem_receita`). Quando um tipo do Quatro for
# promovido (vetor, frase declarada e a regua), as variantes dele saem daqui e
# entram em `EDITORIAL` na mesma resposta em que a receita entra em `RECEITAS`.
#
# ⚠️ **AS VARIANTES DAQUI FORAM MEDIDAS EM 20/10/2026, e NAO PASSARAM** (a
# rodada da T117; tabela no `historico_decisoes.md`, entrada "2026-10-20 (5)").
# Nos tipos que pedem um jeito de vencer, a regua nao mede (o personagem nao
# persegue o objetivo); nos outros, faltou candidato. O que fazer com cada um e a
# T124c, e a falta de candidato ja foi atacada nela (preparo e orcamento, 21/10):
# o Segure e o *"venca em ate 7"* passaram na remedicao e sairam daqui para o
# `EDITORIAL`. A regra do `EDITORIAL` continua valendo: nenhuma variante vai ao ar sem
# a rodada de `scripts/medir_variantes_do_editorial.py` anotada ao lado. Os
# numeros abaixo sao o palpite de partida, escolhido pela FAIXA DO HUB:
#
#   · o Quatro alterna estritamente, como as damas, entao a faixa de 5 a 10
#     lances do jogador e a de 9 a 20 meios-lances, e os tipos herdam o piso e
#     o teto padrao (sem a excecao do Pontinhos);
#   · por isso o `vencer_em_n` comecou em 5 (e, depois da remedicao, so o 7
#     ficou; ver o `EDITORIAL`): *"venca em ate 5 lances"* tem
#     gabarito de exatamente 9 meios-lances (5 seus e 4 do adversario, e a
#     geracao prova que nao se vence em 4), que e o piso. *"Em 3"* caberia em 5
#     meios-lances, abaixo do piso, e nunca geraria candidato.
#
# ⚠️ **Os botoes de GERACAO (preparo e teto), escolhidos na T117** - palpite de
# partida, tambem a medir:
#
#   · o PREPARO e o inicio de uma faixa de seis lances (`gerador.
#     JANELA_DO_PREPARO_QUATRO`), sorteada das partidas Magno × Tex;
#   · ⛔ **os tipos julgados no FIM da partida** - os tres de "nao perca"
#     (Segure, Unica coluna, Bloqueie) e os que pedem uma FORMA de vencer
#     (diagonal, golpe duplo, linha de cinco, encostadas, virada) - nao cabem
#     no teto padrao de 20 meios-lances: o predicado `quatro_perdeu` so responde
#     com a partida acabada, a vitoria vem quando vier, e de uma posicao com 10
#     lances jogados ainda restam ate 32. Com 20, o gabarito muitas vezes nao
#     chegaria ao fim, e o tipo sairia SEM DESAFIO por um botao, e nao por ele.
#     O teto deles e `CASAS_DO_TRADICIONAL - preparo`: tudo o que pode faltar.
#     Ficam de fora o `vencer_em_n` (a prova fixa a distancia em 9 ou 11
#     meios-lances, e o teto padrao de 20 cobre) e o `sem_o_meio` (o teto e o
#     da prova, 8 lances).

#: ⚠️ `CASAS_DO_TRADICIONAL` mora no topo do arquivo desde a T124b: a virada,
#: no `EDITORIAL`, ja o le na montagem do dicionario.
# ⚠️ **Os tipos sem numero na frase tem `parametros` vazio**, e e verdade: em
# *"segure o Magno"* nao ha o que variar alem da posicao. ⛔ O cadeado do
# `EDITORIAL` que exige parametros (`test_principal_do_job.py`) precisa aprender
# isso no dia da promocao - com o piso e o teto como o botao desses tipos -, e
# nao ganhar um numero de enfeite.
#
# ⚠️ **`ic_chegada_encerra_partida` e TRUE nos dez**, e a razao e a mesma em
# todos: cada chegada tem `vitoria` ou o predicado `quatro_perdeu`, e os dois so
# respondem com a partida terminada. ⛔ `chegada_encerra_partida()` (que deriva o
# valor) ainda nao sabe disso do predicado - ela so conhece os marcos `vitoria`
# e `empate` - e o teste deste editorial confere os dez pela leitura da chegada.

EDITORIAL_FORA_DO_AR: dict[str, tuple[Publicacao, ...]] = {
    "quatro_unica_coluna": (
        Publicacao(
            # ⛔ APOSENTADA (§8zzzl). Preparo 14: cada coluna precisa de desfecho
            # provado.
            parametros={},
            nu_lances_de_preparo=14,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 14,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro(None),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    "quatro_bloquear": (
        Publicacao(
            # ⛔ APOSENTADA (§8zzzo, 21/10/2026). O diagnostico pelo caminho da
            # regua (`scripts/diagnosticar_bloquear_quatro.py`) deu Cacau 0,00 ·
            # Pita 0,01 · Tex 0,04 · Magno 0,17: o adversario cria 1 a 2 ameacas
            # tapaveis por partida, e com 1 ou 2 ameacas o Magno tambem nao chega.
            # Tres ameacas: o numero do enunciado aprovado (§8zzz).
            parametros={"ameacas": 3},
            # Preparo 8: as ameacas a bloquear estao no resto da partida.
            nu_lances_de_preparo=8,
            nu_maximo_de_meios_lances=CASAS_DO_TRADICIONAL - 8,
            ic_chegada_encerra_partida=True,
            medidas=_medidas_do_quatro("ameacas_bloqueadas"),
            co_versao_minima=VERSAO_MINIMA_DO_QUATRO,
        ),
    ),
    # ═════════════════════════════════════════════════════════════════════
    # Xadrez: a troca, que saiu da 1.6.0 (21/11/2026, §8zzzz64). Os outros
    # onze foram ao ar na T078 ([EDITORIAL]), com a historia das reguas.
    # ═════════════════════════════════════════════════════════════════════
    # ⛔ A troca SAIU da 1.6.0 (21/11/2026, `DECISOES-do-dono.md` §8zzzz64): em
    # seis reguas nenhum N separou os niveis, porque quem decide se a troca
    # acontece e o adversario. A entrada fica (nada e apagado, e a regua a
    # remede se o dono a reabrir); a promocao (T078) nao a leva para o ar.
    "xadrez_troca": (
        Publicacao(
            parametros={"lances": 10},
            nu_maximo_de_meios_lances=2 * 10 - 1,
            ic_chegada_encerra_partida=False,
            medidas=_medidas_do_xadrez("trocas_feitas", None),
            co_versao_minima=VERSAO_MINIMA_DO_XADREZ,
        ),
    ),
    # ⛔ Fora do rodizio desde 09/12/2026 (`DECISOES-do-dono.md` §8zzzz105):
    # tirar pedras com os dados dados e quase so sorte. Nada e apagado.
    "gamao_tirar": (_publicacao_do_gamao("pedras_tiradas", 4),),
}


def variantes_de(co_tipo_desafio: str) -> tuple[Publicacao, ...]:
    """Todas as variantes daquele tipo, na ordem do odometro.

    Raises:
        TipoSemEditorial: sempre que o tipo nao estiver em [EDITORIAL].

    ⚠️ **Nunca devolve tupla vazia**: um tipo sem nenhuma variante seria um tipo
    sem numeros, e e exatamente o que `TipoSemEditorial` existe para recusar.
    """
    if co_tipo_desafio not in EDITORIAL:
        raise TipoSemEditorial(
            f"o tipo {co_tipo_desafio!r} nao tem editorial. ⛔ Ele tem receita "
            "(sabe-se COMO julga-lo), mas ninguem disse com QUE NUMEROS publica-lo "
            "— e um padrao aqui poria no ar um desafio cuja dificuldade ninguem "
            f"escolheu. Os que tem editorial hoje: {sorted(EDITORIAL)}"
        )

    variantes = EDITORIAL[co_tipo_desafio]
    if not variantes:
        raise TipoSemEditorial(
            f"o tipo {co_tipo_desafio!r} esta no editorial com **zero** variantes. "
            "⛔ Isso e o mesmo que nao ter editorial, so que mais dificil de ver: "
            "a lista existe, e esta vazia."
        )
    return variantes


def publicacao_de(co_tipo_desafio: str, nu_variante: int) -> Publicacao:
    """A variante `nu_variante` daquele tipo.

    Args:
        co_tipo_desafio: o tipo.
        nu_variante: o indice que `gerador.escolher_variante()` devolveu.
            ⛔ **Obrigatorio, e sem valor padrao.** Um padrao `0` faria uma
            chamada esquecida publicar a **primeira** variante para sempre — a
            fila voltaria a repetir a mesma tarefa todo dia, e ⚠️ **nada
            denunciaria**: o desafio sairia bem formado, so que sempre igual. E o
            mesmo motivo pelo qual `RegrasXp.calcularGanho` exige o perfil do jogo
            sem padrao.

    Raises:
        TipoSemEditorial: se o tipo nao tiver editorial.
        IndexError: se o indice nao existir. ⚠️ Falhar alto e melhor que dar a
            volta com `% len(...)` aqui: o resto so esconderia um odometro
            calculado com o numero errado de variantes.
    """
    return variantes_de(co_tipo_desafio)[nu_variante]


def codigos_das_figuras_no_ar() -> tuple[str, ...]:
    """Os codigos das figuras que o "Forme a figura" do Quatro poe no ar.

    Sao os nomes do catalogo (`figuras_quatro.FIGURAS_QUATRO`) que alguma
    variante de `EDITORIAL["quatro_figura"]` publica, sem repeticao e em ordem
    alfabetica. ⚠️ So as do ar: as de `EDITORIAL_FORA_DO_AR` e as que ficaram so
    no catalogo (o T, o "+", a exclamacao) nao entram.

    E a lista do manifesto `contratos/figuras_quatro_no_ar.json` (T152,
    `DECISOES-do-dono.md` §8zzzw), que o app copia: o cadeado de la exige o NOME
    de cada uma nos tres `.arb`. ⛔ O cadeado mora no app, e nao aqui - travar o
    job impediria publicar a figura antes da versao nova; sem o nome, o app
    mostra a frase generica.
    """
    return tuple(
        sorted(
            {
                str(p.parametros[figuras_quatro_mod.CHAVE_FIGURA])
                for p in EDITORIAL.get("quatro_figura", ())
            }
        )
    )


__all__ = [
    "EDITORIAL",
    "EDITORIAL_FORA_DO_AR",
    "LANCES_DE_PREPARO_PADRAO",
    "MAXIMO_DE_MEIOS_LANCES_PADRAO",
    "MINIMO_DE_MEIOS_LANCES_PADRAO",
    "TETO_DE_LOG_PADRAO",
    "VERSAO_MINIMA_DOS_TIPOS_FUNDADORES",
    "VERSAO_MINIMA_DO_QUATRO",
    "Publicacao",
    "codigos_das_figuras_no_ar",
    "TipoSemEditorial",
    "publicacao_de",
    "variantes_de",
]
