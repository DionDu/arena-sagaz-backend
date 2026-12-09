"""T049f - mede se uma VARIANTE DE PARAMETROS gera desafio antes de publica-la.

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTE SCRIPT EXISTE
═══════════════════════════════════════════════════════════════════════════

⚠️ **Prioridade do dono, 10/09/2026:** *"e muito importante que estes parametros
variem, senao os desafios viram pura repeticao"*. Hoje o `EDITORIAL` tem **um**
dicionario por tipo: todo `chegar_ao_placar` e "7 caixas", todo `coroar` e "1
dama em 6 lances". A posicao varia; a **tarefa**, nao.

⛔ **E nenhuma variante entra sem ser medida.** A licao esta escrita no proprio
editorial, e custou quatro dias descobertos na primeira execucao real:

    pontinhos_fechar_caixas    → 0 candidatos com preparo 8;  1 com preparo 14
    pontinhos_chegar_ao_placar → 0 candidatos com teto 12;    1 com teto 34

Nada disso aparece antes de a variante virar **dia descoberto**, duas semanas
depois de entrar — e ai o log diz "sem candidato", que e sintoma e nao causa.

═══════════════════════════════════════════════════════════════════════════
COMO RODAR
═══════════════════════════════════════════════════════════════════════════

    cd D:\\Desenvolvimento\\arena-sagaz\\arena-sagaz-backend
    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py pontinhos
    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py damas
    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py damas_capturar_multipla

⚠️ **Os tipos do Quatro, ainda FORA DO AR (T117)**, se medem pelo jogo ou pelo
nome, com os botoes do `EDITORIAL_FORA_DO_AR`, e o selo de "em avaliacao":

    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py quatro --com-regua

⚠️ **O alvo pode ser um JOGO, `todos`, ou UM TIPO** (a terceira linha). O tipo
existe porque a rodada `damas` inteira custa **80 minutos** (medido em
12/09/2026): investigar um botao de um tipo nao deve pagar a medicao dos outros.

⚠️ **E `--com-botao-proprio` mede so as candidatas que mexem em PREPARO ou
TETO** - as que estao sob investigacao:

    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py damas --com-botao-proprio

⛔ **Ele dispensa a REIMPRESSAO, nunca a primeira medida.** Uma variante nova sem
botao proprio continua precisando da rodada cheia; o que este atalho evita e
pagar ~55 minutos para reimprimir linhas que ja sairam identicas duas vezes.

═══════════════════════════════════════════════════════════════════════════
⛔ E `--com-regua` RESPONDE A OUTRA PERGUNTA — a que decide
═══════════════════════════════════════════════════════════════════════════

    .venv\\Scripts\\python -u scripts\\medir_variantes_do_editorial.py em-avaliacao --com-regua

⚠️ **Sem ela, este script mede se a variante GERA — e nao se ela e para alguem.**
O job pede 3 candidatos e publica **o primeiro que cai na banda de dificuldade**;
uma variante pode dar `✅ FOLGA` nos tres dias e publicar **sempre fora da banda**.

⛔ **Isso ja aconteceu duas vezes, e a segunda foi cara.** Em 15/09/2026 os dois
tipos novos de damas sairam `FOLGA 3 de 3` nas **seis** variantes; a regua mostrou
que um era **duro demais** (taxa 0,37 contra a banda [0,70; 0,80]) e o outro
**banal, com a escada do produto INVERTIDA** — a Cacau resolvendo 30 de 30 onde o
Magno fazia 7 de 10, porque *"resistir"* nao e *"vencer"* e quem joga ao acaso so
empurra pedra. ⚠️ E no job de 13/09/2026, **6 dos 7 dias** foram publicados fora
da banda: nada no fluxo de medicao podia ter avisado.

⚠️ **Ela custa caro** (3 mascotes x 10 execucoes por candidato, por dia), e por
isso e bandeira e nao padrao. A regra pratica: a rodada padrao para escolher a
FAIXA de numeros; a com regua antes de promover.

⚠️ **E a medicao e REPRODUTIVEL, o que da peso ao numero.** As damas foram
medidas duas vezes em 12/09/2026, com ~2 h entre as rodadas: **sete das nove**
linhas sairam identicas digito a digito, e as duas que variaram (`{damas: 2}`)
mudaram de `[1, 3, 3]` para `[1, 2, 3]` sem trocar de rotulo. ⛔ O que varia e a
**regua** (3 mascotes x 20 execucoes, com sorteio); as **posicoes** nao variam,
porque a semente sai do dia.

⚠️ **O Pontinhos leva segundos; as damas, minutos.** Uma geracao de damas custa
~26 s (medido em 11/09/2026), e a medicao roda cada variante em varios dias
diferentes — sao posicoes de partida diferentes, e uma variante que so funciona
num molde nao serve para a fila.

⚠️ **Rode com `-u`**: sem ele o Python bufferiza o `stdout` redirecionado e o
arquivo de saida fica vazio ate o fim.

═══════════════════════════════════════════════════════════════════════════
⚠️ COM `--com-regua` A RODADA E RETOMAVEL, EM PROCESSOS, E GRAVA ARQUIVO
═══════════════════════════════════════════════════════════════════════════

Desde 22/10/2026 (`DECISOES-do-dono.md` §8zzzm e §8zzzr item 12): a rodada com
regua passa de 20 minutos com facilidade, e ganhou as tres coisas da regra:

- **diario** `medicoes/medir_variantes_do_editorial/diario.jsonl`, uma linha por
  UNIDADE (uma variante num dia), gravada assim que a unidade acaba. Ctrl+C a
  qualquer momento; rodar o MESMO comando pula o que ja esta no diario;
- **processos**: uma unidade por processo, `--processos=N` (padrao: os nucleos
  logicos menos um). Dentro de cada processo a regua roda em serie - senao seriam
  15 processos x 8 threads, cada uma com o seu motor;
- **relatorio** `relatorio_<alvo>.txt` na mesma pasta, reescrito no fim a partir
  do diario inteiro, com o caminho impresso no comeco e no fim.

⚠️ `--do-dia=N` mede so a partir do N-esimo dia (1 = o primeiro): com
`--dias=18 --do-dia=10`, os dias 10 a 18, quando os 9 primeiros ja foram medidos
por outra rodada. Os dias sao sempre os mesmos (`DIA_BASE`), entao o 10o dia
daqui e o 10o de qualquer rodada de 18.

⛔ **A linha do diario leva a impressao do codigo** (`impressao_do_codigo`, os
`.py` de `job/` e `motores/`): mudou o gerador, o editorial ou a regua, as linhas
antigas deixam de valer e a unidade e medida de novo - um diario que devolvesse
o numero de antes da mudanca seria pior que nenhum.

Sem `--com-regua` a rodada continua a de sempre: serial e so na tela (ela leva
segundos ou poucos minutos).

═══════════════════════════════════════════════════════════════════════════
COMO LER O RESULTADO
═══════════════════════════════════════════════════════════════════════════

Uma linha por variante, com quantos candidatos sairam em cada dia medido e o
tamanho medio da solucao. ⚠️ **O numero que decide e o PIOR dia, e nao a media:**
uma variante que gera 3 candidatos num dia e 0 no outro publica um dia descoberto
a cada duas aparicoes, e a media de 1,5 esconderia isso.

⛔ Este script **nao escreve no editorial**. Quem decide o que entra e quem le o
numero — e a decisao fica registrada em `docs/historico_decisoes.md`.
"""

from __future__ import annotations

import hashlib
import json
import multiprocessing
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

# ⚠️ Um script em `scripts/` nao e pacote: sem isto, `from job import ...` falha.
# `parents[1]` sobe de `scripts/este_arquivo.py` para a raiz do backend.
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

# ⛔ **O console do Windows fala cp1252, e este arquivo fala UTF-8.** Sem estas
# duas linhas, o primeiro `═` do cabecalho derruba a medicao inteira com
# `UnicodeEncodeError` — depois de minutos de geracao de damas, e por causa de um
# enfeite. `errors="replace"` e a rede: um caractere que o terminal nao saiba
# desenhar vira `?`, e nao uma excecao.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from job import editorial as editorial_mod  # noqa: E402
from job import gerador as gerador_mod  # noqa: E402
from job import regua as regua_do_job_mod  # noqa: E402
from job import tipos_de_desafio as tipos_de_desafio_mod  # noqa: E402
from motores.nucleo import recursos_por_thread  # noqa: E402

#: Onde a rodada retomavel grava o diario e o relatorio (§8zzzm). Fora do Git:
#: `medicoes/` esta no `.gitignore`, porque e derivada - o que entra no Git e a
#: decisao, no historico.
PASTA_DAS_MEDICOES = RAIZ / "medicoes" / "medir_variantes_do_editorial"

#: Quantos candidatos pedir por dia, num jogo sem numero proprio — o mesmo do job.
#:
#: ⚠️ **Medir com um numero diferente do job daria uma taxa que descreve outra
#: execucao.** E a mesma razao pela qual a regua usa o teto de lances da geracao.
#: ⚠️ Desde 21/11/2026 o numero e POR JOGO (`gerador.candidatos_por_dia`: o
#: xadrez pede doze), e e de la que `medir_um_dia` e o relatorio o leem; este
#: nome fica como o padrao.
QUANTOS_POR_DIA = gerador_mod.CANDIDATOS_POR_DIA_PADRAO

#: Em quantos dias diferentes cada variante e medida.
#:
#: ⚠️ **Dias diferentes sao POSICOES DE PARTIDA diferentes** (a semente sai do
#: dia), e e disso que se precisa: uma variante que so funciona a partir de um
#: molde especifico geraria bem hoje e nada no mes que vem.
DIAS_MEDIDOS = 3

#: O primeiro dia da medicao. Qualquer um serve; fixo para a medicao ser
#: repetivel.
DIA_BASE = date(2026, 10, 1)

#: A marca de "a candidata nao declarou adversarios": herda os da publicacao de
#: referencia. ⚠️ **Nao pode ser `None`**, porque `None` ja quer dizer outra
#: coisa em `co_personagens` - "os quatro, sem restricao". Uma variante do
#: editorial sem restricao (`None`) ao lado de outra que tem (a variante 0)
#: herdaria a restricao da vizinha se as duas palavras fossem a mesma.
HERDA_OS_PERSONAGENS = "herda"

@dataclass(frozen=True, slots=True)
class Candidata:
    """Uma variante a medir, com os botoes de geracao que ela precisa.

    Atributos:
        parametros: os numeros que a receita consome (`{"caixas": 7}`).
        nu_lances_de_preparo: quantos lances a posicao de partida ja traz. `None`
            herda o da publicacao no ar.
        nu_maximo_de_meios_lances: o teto de meios-lances do gabarito. `None` herda.
        nu_minimo_de_meios_lances: o PISO de meios-lances do gabarito. `None`
            herda; `0` e um piso legitimo (desligado), e e por isso que o valor
            que herda e `None`, e nao zero.
        moldes: o acervo PROPRIO da variante (`Publicacao.moldes`). `None` usa
            o da receita. ⚠️ Medir com o acervo da receita uma variante que tem
            o seu descreveria uma execucao que o job nao faz (30/09/2026).
        personagens: os adversarios da VARIANTE (`Publicacao.co_personagens`):
            `None` = os quatro, a tupla = so esses, e [HERDA_OS_PERSONAGENS] (o
            padrao, das candidatas de estudo) = os da publicacao de referencia.
            ⚠️ Ate 23/10/2026 o medidor lia sempre os da variante 0, o que
            estava certo enquanto nenhum tipo tinha restricao so em parte das
            variantes; o resgate do "Forme a figura" sem a Cacau (§8zzzt) e o
            primeiro.

    ⛔ **Os dois botoes precisam ser POR CANDIDATA, e descobrir isso custou uma
    execucao.** Ate 12/09/2026 eles saiam sempre da publicacao no ar, o que estava
    certo enquanto toda candidata era a mesma tarefa com outro numero. Deixou de
    estar no dia em que `acima_do_guloso` apareceu: ele exige **preparo 14** (com
    8 tracos nao ha cadeia formada, e nao ha double dealing sem cadeia), e medi-lo
    com o preparo 8 da publicacao no ar devolveria **0 de 3 no dia mais fraco** — um ⛔ merecido pela
    medicao errada, e nao pela variante.
    """

    parametros: Mapping[str, Any]
    nu_lances_de_preparo: int | None = None
    nu_maximo_de_meios_lances: int | None = None
    nu_minimo_de_meios_lances: int | None = None
    moldes: tuple[str, ...] | None = None
    personagens: tuple[str, ...] | None | str = HERDA_OS_PERSONAGENS


#: As variantes a medir, por tipo. ⚠️ **A primeira de cada lista e a que esta no
#: ar hoje** — ela entra na medicao de proposito, como linha de comparacao: sem
#: ela nao ha como saber se um numero baixo e da variante ou do tipo.
A_MEDIR: dict[str, tuple[Candidata, ...]] = {
    "pontinhos_cadeia_longa": (
        # ⚠️ Preparo 4: cadeia longa se CONSTROI, e com o tabuleiro cheio nao ha
        # o que moldar. E o unico tipo de Pontinhos que nao usa 14.
        Candidata({"caixas": 6}),
        Candidata({"caixas": 5}),
        Candidata({"caixas": 7}),
    ),
    "pontinhos_fechar_caixas": (
        Candidata({"caixas": 4, "turnos": 2}),
        Candidata({"caixas": 3, "turnos": 2}),
        Candidata({"caixas": 5, "turnos": 2}),
        Candidata({"caixas": 4, "turnos": 3}),
        # ⚠️ Tambem esta no ar e faltava aqui, como a `{caixas: 5}` do outro tipo.
        Candidata({"caixas": 5, "turnos": 3}),
        Candidata({"caixas": 6, "turnos": 3}),
    ),
    "pontinhos_chegar_ao_placar": (
        Candidata({"caixas": 7}),
        Candidata({"caixas": 6}),
        # ⚠️ **Tambem esta no ar** (entrou em 11/09) e faltava aqui — uma variante
        # publicada fora da lista deixa de ser remedida quando o gerador muda, que
        # e exatamente quando o numero dela pode ter mudado.
        Candidata({"caixas": 5}),
        Candidata({"caixas": 8}),
        Candidata({"caixas": 9}),
        # ── A variante em que o ALVO SAI DA POSICAO, e nao daqui (11/09/2026) ──
        #
        # O editorial publica *"supere o guloso em N"*; o gerador calcula quantas
        # caixas um jogador que nunca recusa uma caixa faria naquela posicao, soma
        # N, e e esse numero absoluto que vai na frase. ⚠️ **Quem so captura nao
        # resolve** — a solucao ingenua fica excluida por construcao, e nao por
        # alguem ter julgado que era facil demais.
        #
        # ⛔ **Preparo 14, e nao o 8 da publicacao no ar.** Com 8 tracos o
        # tabuleiro e comeco de jogo, sem cadeia formada — e sem cadeia nao ha
        # double dealing a cobrar. Medido em 60 posicoes reais do `prd` com 14
        # tracos: 27% delas rendem `D > G`, com diferencas de +1 a +5.
        Candidata({"acima_do_guloso": 1}, nu_lances_de_preparo=14),
        Candidata({"acima_do_guloso": 2}, nu_lances_de_preparo=14),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    # ⚠️ **AS TRES QUE SUBIRAM EM 14/09**, agora medidas como o que sao: tipos no
    # ar. ⛔ **O preparo 14 nao e detalhe**: com 8 tracos o tabuleiro 4x3 esta
    # quase vazio, e os mesmos parametros passam de 0 para 3 de 3. Ele sai do
    # editorial, como manda a regra desta tabela.
    #
    # ⚠️ **`pontinhos_nao_entregar` fica de fora, e nao por esquecimento:** ele tem
    # **uma** variante publicada (`lances: 4`), e as de 6 e 8 que a sonda tentou
    # deram **SEM DESAFIO** — medi-las de novo gastaria maquina para reconfirmar
    # um zero. `pontinhos_paciencia` esta no mesmo caso (`lances: 3` sozinha, com
    # a de 4 em NO LIMITE e a de 6 em SEM DESAFIO).
    "pontinhos_troca_favoravel": (
        Candidata({"ganhar": 5, "ceder": 2}, nu_lances_de_preparo=14),
        Candidata({"ganhar": 4, "ceder": 2}, nu_lances_de_preparo=14),
    ),
    "pontinhos_economia_de_lances": (
        Candidata({"caixas": 5, "lances": 8}, nu_lances_de_preparo=14),
        Candidata({"caixas": 5, "lances": 7}, nu_lances_de_preparo=14),
        Candidata({"caixas": 4, "lances": 6}, nu_lances_de_preparo=14),
    ),
    # ⚠️ **O QUE A RODADA DE 11/09/2026 ENSINOU, e vale para escrever candidata
    # nova:** `lances` e a janela em **lances do jogador**, e a solucao media que
    # este script imprime conta **meios-lances** (a fita do gabarito inclui o
    # adversario). Coroar cai em ~6,8 meios-lances = ~3,4 lances do jogador, entao
    # ⛔ **toda janela de 6 para cima e folga pura**: 6, 8 e 10 sairam identicas,
    # inclusive no tempo de geracao, porque o gerador nao descarta nada por causa
    # delas. So a de 4 apertou (210s contra 117s, solucao caindo para 4,3).
    #
    # ⛔ **Candidata que so afrouxa a janela nao e variante** — e a mesma tarefa
    # com outro numero na frase, que e a "pura repeticao" que T049f existe para
    # acabar. As de baixo mexem no que **muda a tarefa**.
    # ⚠️ **E o ACERVO MUDOU em 12/09**: 185 moldes reais entraram, e o do coroar
    # foi de 330 para 515, agora com solucoes de ate 11 lances. ⛔ Os numeros
    # acima, medidos em 11/09, descrevem o acervo ANTERIOR — medicao nao e selo
    # vitalicio.
    #
    # ✅ **REMEDIDO em 12/09**, com o acervo novo (77 min a rodada inteira):
    #
    #     {damas:1, lances: 6}   FOLGA       (3 de 3)     6.8   103s   ← no ar, e a linha de controle
    #     {damas:1, lances: 4}   FOLGA       (3 de 3)     6.1   176s   ← no ar
    #     {damas:2, lances: 8}   NO LIMITE   (1 de 3)     9.6   525s   ← no ar
    #     {damas:2, lances:10}   NO LIMITE   (1 de 3)     9.6   532s
    #
    # ⚠️ O controle nao se moveu; `{damas:2}` caiu de **3 de 3 no dia mais fraco** para **1 de 3 no dia mais fraco**.
    #
    # ✅ **E a SEGUNDA RODADA, ~2 h depois, desempatou as duas hipoteses:**
    #
    #     {damas:1, lances: 6}   FOLGA       (3 de 3)     6.8   103s   identica
    #     {damas:1, lances: 4}   FOLGA       (3 de 3)     6.1   177s   identica
    #     {damas:2, lances: 8}   NO LIMITE   (1 de 3)     9.3   636s   [1,3,3] → [1,2,3]
    #     {damas:2, lances:10}   NO LIMITE   (1 de 3)     9.3   636s   [1,3,3] → [1,2,3]
    #
    # ⛔ **Nao era a maquina dividida: e o acervo.** O rotulo nao mudou em
    # nenhuma das quatro, e as duas de uma dama sairam identicas ao digito. ⚠️ A
    # rodada "livre" foi ate **mais lenta** (636s contra 525s), o que derruba de
    # vez a hipotese do relogio.
    #
    # ⚠️ **O que varia entre rodadas e a REGUA, e nao a posicao.** As posicoes
    # saem da semente do dia e sao as mesmas sempre; a banda de dificuldade e
    # medida com 3 mascotes x 20 execucoes sorteadas, e e dai que vem a diferenca
    # de um candidato num dia.
    # ── ⏳ A ESCOLHA DO `p`, com o acervo repescado de 17/09/2026 ────────────
    #
    # ⚠️ **Estas cinco linhas foram ESCOLHIDAS PELO DONO em 17/09/2026**, depois de
    # ver quantos moldes cada combinacao renderia: *"o p >= 6 para X=1 e o p >= 8
    # para X=2 estao perfeitos"*. Elas respondem a pergunta que ele abrira no dia
    # anterior: *"eu imaginei que o teto de 20 meios lances nos daria uma liberdade
    # para escolher este `p` da frase do desafio"*. ✅ A pescaria de teto 26 deu a
    # liberdade; a medicao diz quais dos pares comprar.
    #
    # ⛔ **CADA VARIANTE E UM PAR `(piso, p)`, e nao um `p` solto.** A janela
    # sozinha nao alonga desafio — isso ja foi medido em 11/09, quando as linhas de
    # 6, 8 e 10 lances sairam identicas ate no tempo de geracao. O gerador fica com
    # o primeiro molde que cabe, e o mais curto cabe sempre; quem alonga e o
    # **piso**, e a janela e o que **deixa o molde longo sair**.
    #
    # ⚠️ **E e o par que faz duas variantes serem TAREFAS diferentes**, em vez da
    # mesma tarefa com a frase mais folgada — que e a repeticao que a variacao de
    # parametros existe para acabar. Cada linha publica os moldes cuja solucao cai
    # na faixa `[piso, 2p - 1]`:
    #
    #     X  piso   p    a pessoa joga     moldes
    #     1     9   6    5 a 6 lances          67
    #     1    12   8    6 a 8 lances          95
    #     1    16  10    8 a 10 lances         93
    #     2    12  10    6 a 10 lances         22
    #     2     9  10    5 a 10 lances         26
    #
    # ⚠️ **As duas ultimas sao alternativas, e a medicao escolhe.** O dono nao
    # escolheu entre elas de proposito; medir as duas custa ~12 min e evita um
    # segundo turno. ⛔ **Nao publique as duas** — elas se sobrepoem (a de piso 9
    # contem a de piso 12) e sao a mesma tarefa com folga diferente.
    #
    # ⚠️ **O que olhar no resultado, e nao e o rotulo FOLGA:** e em quantos dias a
    # regua caiu na banda. Em 15/09 seis variantes deram `FOLGA 3 de 3` e a regua
    # achou uma dura demais e outra com a **escada invertida**. ⛔ E custo de
    # geracao se relata, nao decide (§8k-0).
    "damas_coroar": (
        # ── X = 1: as tres faixas nao se sobrepoem, e por isso as tres podem
        #    entrar juntas. Cada uma e um tamanho de tarefa.
        Candidata({"damas": 1, "lances": 6}, nu_minimo_de_meios_lances=9),
        Candidata({"damas": 1, "lances": 8}, nu_minimo_de_meios_lances=12),
        Candidata({"damas": 1, "lances": 10}, nu_minimo_de_meios_lances=16),
        # ── X = 2: o acervo tem 37 moldes, e cabe UMA variante so.
        #
        # ⛔ **Esta variante foi APOSENTADA pelo dono em 16/09 e reaberta por ele
        # em 17/09**, e o motivo da volta e o acervo: ele a reprovou olhando o
        # desafio publicado (*"e simplesmente empurrar as 2 pecas azuis para
        # frente. Nao ha barreiras de pecas"*), e naquele acervo o material medio
        # era **7,3** — tabuleiro quase vazio. O de hoje e **14,7**.
        #
        # ⚠️ **E a licao de la vale aqui:** o rotulo NO LIMITE media a ESCASSEZ, e
        # os moldes que comportavam duas coroacoes eram justamente os vazios.
        # Escassez e facilidade eram a mesma coisa. ⛔ Se estas duas linhas
        # derem NO LIMITE de novo, a pergunta nao e *"gerou?"* — e *"gerou a partir
        # de que moldes?"*.
        Candidata({"damas": 2, "lances": 10}, nu_minimo_de_meios_lances=12),
        Candidata({"damas": 2, "lances": 10}, nu_minimo_de_meios_lances=9),
        # ⚠️ **O que as de duas damas mediram ANTES, com o acervo antigo** (as
        # janelas de entao, sem piso, teto 12):
        #
        #     {damas:2, lances: 8}   NO LIMITE   (1 de 3)   9,7 meios-lances   314s
        #     {damas:2, lances:10}   NO LIMITE   (1 de 3)   9,4 meios-lances   265s
        #
        # ⛔ **Estes numeros NAO servem de comparacao com as linhas de hoje**: o
        # acervo e outro (material 7,3 → 14,7), o teto e outro e agora ha piso. Tres
        # botoes mudaram de uma vez, e uma diferenca no resultado nao diria qual
        # deles a produziu.
        #
        # ⛔ **A variante `{damas: 1, lances: 4}` saiu da tabela e do editorial**, e
        # essa por aritmetica: a frase promete 4 lances do jogador (7 meios-lances)
        # e o piso pede 9. Ela esteve NO AR de 16 a 17/09 sem poder gerar um
        # candidato sequer. Ver `tests/unitarios/test_piso_de_meios_lances.py`.
    ),
    "damas_capturar_multipla": (
        Candidata({"pecas": 2, "lances": 4}),
        # ✅ MEDIDA em 12/09, e a resposta MUDOU com o acervo real: `lances: 2`
        # agora aperta de verdade (3,0 contra 3,7, com 70 s a mais de geracao).
        # Nos 9 moldes sinteticos as tres janelas eram indistinguiveis.
        Candidata({"pecas": 2, "lances": 2}),
        Candidata({"pecas": 2, "lances": 3}),
        # ── ⚠️ `pecas: 3` VOLTOU A MESA em 12/09/2026 ────────────────────────
        #
        # Ate hoje este comentario dizia que tres em sequencia *"contra um Sagaz
        # quase nao acontece — 185 de 295 candidatas nem as duas conseguiram"*.
        # ⛔ **Esse numero e da T049g, e foi medido no acervo SINTETICO** — o
        # mesmo cuja premissa caiu nesta manha: as candidatas nasciam de
        # tabuleiros quase vazios (material ~7), onde nao ha pecas para uma
        # cadeia de tres existir. O acervo de hoje tem material **17,3**.
        #
        # ⚠️ A pergunta e do dono: *"o capture 2 pecas num so lance, este 2 e
        # fixo ou varia?"*. Hoje e fixo, e e uma variante so. Estas duas linhas
        # respondem se pode deixar de ser.
        #
        # ✅ **RESPONDIDO no mesmo dia: varia, e a JANELA decide.**
        #
        #     {pecas:3, lances:4}   SEM DESAFIO (0 de 3)     ⛔ NAO ENTRA            696s
        #     {pecas:3, lances:6}   NO LIMITE   (1 de 3)     solucao media 10.3     691s
        #
        # ⚠️ 10,3 meios-lances sao ~5,2 lances do jogador — a tarefa mais longa
        # que as damas tem, mais longa ate que o coroar de duas damas (9,6).
        # ⛔ E ela encosta no teto: 10,3 contra um `teto_de_lances` de **12**.
        Candidata({"pecas": 3, "lances": 4}),
        Candidata({"pecas": 3, "lances": 6}),
        # ── ⛔ E A SEGUNDA RODADA DISSE ONDE ESTA O APERTO: NO TETO ──────────
        #
        # ✅ **Medida de novo em 12/09/2026, com ~2 h de intervalo**, e as cinco
        # linhas deste tipo sairam **identicas digito a digito** — inclusive o
        # `0 de 3` da janela de 4 e o `10.3` da janela de 6. ⛔ Isso encerra a
        # duvida da "maquina dividida": a leitura e do acervo, e nao do relogio.
        #
        # ⚠️ **E o log mostra POR QUE `{pecas: 3}` fica em 1 de 3.** Das 18
        # posicoes tentadas por dia, so **tres** aparecem descartadas por
        # "objetivo no lance 1". As outras ~14 morrem em `_resolver`, que e o
        # Sagaz **nao achando a captura de tres dentro do teto de 12
        # meios-lances** — e as que passam vem com solucao media **10,3**,
        # colada no teto.
        #
        # ⛔ **Entao subir a janela sozinha nao traz candidato de volta**, e a
        # janela de 4 contra a de 6 ja provou isso na direcao contraria: 0 de 3
        # contra 1 de 3, mesma posicao, mesmo acervo.
        #
        # ✅ **O dono autorizou subir o teto por qualidade** (12/09/2026, §8k-5
        # de `DECISOES-do-dono.md`): *"se precisarmos subir o teto de lances para
        # comportar desafios mais interessantes e de maior qualidade, eu nao vejo
        # problema algum"*. ⚠️ **Janela e teto sobem JUNTOS** — a janela e o que a
        # pessoa le, o teto e o que o gerador procura, e subir so um deixa o
        # gerador achando solucao que a frase nao aceita.
        #
        # ⏳ **Estas quatro linhas respondem se o teto e mesmo o que aperta.**
        # Se `{pecas:3, lances:8, teto:16}` subir para FOLGA, esta e a melhor
        # variante que as damas tem: a mais longa (10,3 contra 3,0 a 9,6 de todas
        # as outras) e a unica que ampliaria o tipo, que hoje e uma so.
        Candidata({"pecas": 3, "lances": 8}, nu_maximo_de_meios_lances=16),
        Candidata({"pecas": 3, "lances": 10}, nu_maximo_de_meios_lances=20),
        # ⛔ **A de 10 lances foi ao ar em 14/09 e SAIU em 30/09/2026**: a
        # primeira medicao com regua e piso deu SEM DESAFIO, sem dia nenhum na
        # escada (ver o editorial). ⚠️ Ela continua aqui para voltar a ser medida
        # no dia em que houver um acervo proprio de TRES pecas - com
        # `moldes=...` nesta linha, porque `None` aqui mede o acervo da receita.
        # ⚠️ **O controle**: a variante de DUAS pecas com o mesmo teto maior. Sem
        # ela, uma melhora em `{pecas: 3}` poderia ser do teto beneficiando tudo,
        # e nao da tarefa de tres pecas passando a caber.
        Candidata({"pecas": 2, "lances": 8}, nu_maximo_de_meios_lances=16),
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # OS DOIS QUE SUBIRAM EM 16/09/2026 — e o que a regua disse de cada um
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⚠️ **As que estao NO AR entram aqui pela regra desta tabela**: variante
    # publicada fora da lista deixa de ser remedida quando o gerador muda — que e
    # exatamente quando o numero dela pode ter mudado.
    #
    # ⛔ **E remedir estes dois importa mais que os outros**, porque o alvo deles
    # sai da POSICAO e nao do editorial: `{capturar: 3}` vira
    # `material_do_adversario <= A - 3`, com `A` contado na posicao do dia. Mudou
    # o acervo, mudou o `A`, e o numero envelheceu sem ninguem tocar no editorial.
    "damas_sacrificio": (
        # ✅ Banda em 2 de 3 dias, erro 0,03 no dia que escapa — a melhor das tres.
        Candidata({"capturar": 2, "entregar": 1}),
        # ✅ Banda em 2 de 3 dias; o dia que escapa escapa para o lado BANAL
        # (1,00 · 0,90 · 0,97), que e o pior lado para o produto.
        Candidata({"capturar": 3, "entregar": 1}),
        # ✅ Banda em 2 de 3 dias · a mais longa (7,7 meios-lances) e a mais cara.
        Candidata({"capturar": 3, "entregar": 2}),
    ),
    "damas_sobreviver": (
        # ✅ **A unica do catalogo que caiu na banda nos TRES dias** (0,80 · 0,73 ·
        # 0,70). ⛔ O teto de 18 nao e enfeite: `lances: 8` sao 16 meios-lances no
        # minimo, e com o teto padrao de 12 ela devolve zero por aritmetica.
        Candidata({"lances": 8, "entregar": 2}, nu_maximo_de_meios_lances=18),
        # ✅ Banda em 2 de 3 dias; o dia que escapa escapa para o lado DURO.
        Candidata({"lances": 8, "entregar": 1}, nu_maximo_de_meios_lances=18),
        # ⛔ **RECUSADA em 16/09/2026** — banda em 1 de 3 dias (erros 0,23 e 0,07),
        # 19,0 meios-lances e 1.407s de geracao. ⚠️ Fica na lista de proposito: se
        # um dia o acervo do sobreviver crescer, e ela que diz se dois lances a
        # mais voltaram a caber.
        Candidata({"lances": 10, "entregar": 2}, nu_maximo_de_meios_lances=22),
    ),
}


# ═══════════════════════════════════════════════════════════════════════════
# OS TIPOS EM AVALIACAO — os que ainda NAO estao no ar
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Medir vem antes de publicar, e esta tabela e essa ordem.** Um tipo de
# `job/tipos_propostos.py` precisa de tres coisas para ir ao ar, e nenhuma e
# barata: linha na `tb901` (migracao), chave nos tres `.arb` (versao nova do
# aplicativo) e vetor de verificacao (prova de que Dart e Python leem a mesma
# regra). ⛔ **Gastar isso num tipo que talvez nao gere candidato nenhum e a
# ordem errada** — a pergunta barata vem primeiro, e ela e uma medicao.
#
# ⛔ **O que sai daqui NAO e publicavel**, e o gerador diz isso em toda linha do
# log. O que se obtem e o numero que permite ao dono escolher **quais** tipos
# merecem a migracao, a release e o vetor.
#
# ⚠️ **So o Pontinhos esta aqui, e o motivo e estrutural:** as propostas de damas
# precisam de MOLDES proprios (posicoes de onde aquele objetivo e alcancavel), e
# moldes sao pescaria — trabalho de codigo, nao de relogio. As do Pontinhos
# nascem do autoplay que ja esta no disco, entao elas so precisam de maquina.
#
# ⚠️ **Os parametros sao o primeiro palpite, e sao TRES por tipo**, do mais
# frouxo ao mais apertado. O objetivo desta primeira rodada nao e escolher o
# numero final: e descobrir se o tipo **existe** — se ha alguma faixa em que ele
# de FOLGA. Um tipo que der SEM DESAFIO nas tres esta morto ate alguem mudar a
# geracao, e isso e resposta tao util quanto a outra.
EM_AVALIACAO: dict[str, tuple[Candidata, ...]] = {
    # ⛔ **AS QUATRO PROPOSTAS DE PONTINHOS SAIRAM DAQUI EM 15/09/2026**, e a
    # razao e a mesma que rege `tipos_propostos.PROMOVIDAS`: **promover e MOVER**.
    #
    # ⚠️ Elas subiram para `RECEITAS` em 14/09 e continuaram nesta tabela, e isso
    # nao era so desarrumacao — era um defeito com tres sintomas:
    #
    #   1. `pontinhos_nao_entregar_nada` **mudou de nome ao subir** (virou
    #      `pontinhos_nao_entregar`, o tipo 2 que ja existia na `0018`). O nome
    #      velho nao esta em `PROPOSTAS` nem em `RECEITAS`, entao
    #      `medir_variantes_do_editorial.py em-avaliacao` **quebrava** com
    #      `TipoSemReceita` no meio da rodada;
    #   2. as outras tres ainda seriam medidas — mas com o selo
    #      *"⚠️ EM AVALIACAO, NAO PUBLICAVEL"* na tela, que ⛔ **e mentira**: elas
    #      estao no ar desde 14/09;
    #   3. e com a `Publicacao` vazia dos tipos em avaliacao, e nao com o preparo
    #      **14** que tres delas exigem — devolvendo uma taxa que descreve uma
    #      execucao que nao existe.
    #
    # ✅ As tres publicaveis foram para `A_MEDIR`, com os parametros do editorial;
    # o historico das sondagens de 12/09 foi junto. Cadeado novo em
    # `test_medidor_de_variantes.py`.
    # ⛔ **`pontinhos_escada_em_um_turno` NAO esta aqui, e nao e esquecimento:**
    # a sonda mostrou que ele e **duplicata do `pontinhos_cadeia_longa`**, que ja
    # esta no ar. Ver o aviso na receita dele, em `job/tipos_propostos.py`.
    #
    # ⛔ **OS DOIS DE DAMAS SAIRAM DAQUI EM 16/09/2026** — `damas_sacrificio` (5)
    # e `damas_sobreviver` (9) foram para `RECEITAS` e para o editorial, e por
    # isso as candidatas deles estao em `A_MEDIR`, com os botoes de la.
    #
    # ⚠️ **Deixa-los aqui seria repetir o defeito de 15/09**, quando as quatro
    # propostas de Pontinhos subiram e a tabela nao acompanhou: o script media com
    # o selo *"⚠️ EM AVALIACAO, NAO PUBLICAVEL"* — que ja era mentira — e com a
    # `Publicacao` vazia, devolvendo uma taxa que descreve uma execucao que nao
    # existe. ⛔ Cadeados em `test_medidor_de_variantes.py`.
    #
    # ⚠️ **E a tabela ficou VAZIA, o que e um estado legitimo:** quer dizer que
    # nao ha proposta aguardando medicao — as que sobram em `tipos_propostos.py`
    # esperam por **acervo**, e acervo e pescaria, nao relogio.
}


def receita_em_avaliacao_de(co_tipo: str):
    """A receita proposta daquele tipo, ou `None` se ele ja estiver no ar.

    ⚠️ **`None` e o sinal de "siga pelo caminho normal"**, com vetor e editorial.
    """
    from job import tipos_propostos

    propostas = {
        **tipos_propostos.PROPOSTAS_PONTINHOS,
        **tipos_propostos.PROPOSTAS_DAMAS,
        # ⚠️ Os dez do Quatro (T117) tambem sao "em avaliacao": tem receita
        # escrita, mas ainda nao estao em `RECEITAS` (falta o vetor, a frase e
        # esta regua). E a regua que decide quais sobem na T124b.
        **tipos_de_desafio_mod.RECEITAS_FORA_DO_AR,
    }
    return propostas.get(co_tipo)


def candidatas_fora_do_ar(co_tipo: str) -> tuple["Candidata", ...]:
    """As variantes de um tipo FORA DO AR, com os botoes do editorial dele.

    ⚠️ Le `editorial.EDITORIAL_FORA_DO_AR` na hora, como `candidatas_do_editorial`
    le o publicado: o palpite de preparo e teto de cada variante e o que se mede,
    e copia-lo para ca daria duas fontes para o mesmo botao.
    """
    return tuple(
        candidata_da_publicacao(publicacao)
        for publicacao in editorial_mod.EDITORIAL_FORA_DO_AR.get(co_tipo, ())
    )


def candidata_da_publicacao(publicacao) -> "Candidata":
    """A candidata que mede uma variante do editorial com TODOS os botoes dela.

    ⚠️ **Uma funcao so para o editorial no ar e o fora do ar.** Eram duas copias,
    e a correcao dos adversarios (23/10/2026) entrou numa so: o "Forme a figura",
    que esta fora do ar, continuaria medido com os da variante 0.
    """
    return Candidata(
        publicacao.parametros,
        nu_lances_de_preparo=publicacao.nu_lances_de_preparo,
        nu_maximo_de_meios_lances=publicacao.nu_maximo_de_meios_lances,
        nu_minimo_de_meios_lances=publicacao.nu_minimo_de_meios_lances,
        moldes=publicacao.moldes,
        # Os adversarios DESTA variante (inclusive o `None`, "os quatro"), e
        # nunca os da variante 0.
        personagens=publicacao.co_personagens,
    )


def _dias_do_jogo(co_jogo: str, quantos: int) -> list[date]:
    """Os primeiros `quantos` dias em que aquele jogo e o jogo do rodizio.

    ⚠️ **Nao adianta medir num dia do outro jogo:** `gerar_candidatos` decide o
    jogo pela data, e pedir damas num dia de Pontinhos geraria Pontinhos com os
    parametros das damas — sem erro, e com um numero que nao quer dizer nada.

    ⚠️ **Jogo FORA do rodizio (o Quatro, que entra pela adocao - T120) mede em
    dias seguidos.**
    Ele nunca e o jogo do dia, e o laco abaixo nao terminaria; e nem precisa:
    tipo em avaliacao vem com a receita, e o tipo no ar vai forcado
    (`tipo_forcado`), entao `gerar_candidatos` tira o jogo do tipo, e nao da
    data. O dia so muda a semente - e e isso que da posicoes diferentes.
    """
    if co_jogo not in gerador_mod.JOGOS_DO_RODIZIO:
        return [DIA_BASE + timedelta(days=passo) for passo in range(quantos)]
    dias: list[date] = []
    passo = 0
    while len(dias) < quantos:
        dia = DIA_BASE + timedelta(days=passo)
        if gerador_mod.escolher_jogo(dia) == co_jogo:
            dias.append(dia)
        passo += 1
    return dias


def quanto_falta(segundos: float) -> str:
    """Uma duracao em texto curto: `45s`, `7m`, `1h20m`.

    ⚠️ **Existe porque o dono nao tinha como planejar a janela dele.** Ate
    16/09/2026 este script so imprimia o tempo **depois** de cada variante
    terminar: quem rodava a medicao de damas ficava duas horas sem saber se
    faltavam dez minutos ou uma hora, e a unica saida era esperar ou matar o
    processo. ⛔ Processo longo sem previsao e processo que ninguem consegue
    encaixar no dia.
    """
    segundos = max(0.0, segundos)
    if segundos < 90:
        return f"{segundos:.0f}s"
    minutos = segundos / 60
    if minutos < 90:
        return f"{minutos:.0f}m"
    return f"{int(minutos // 60)}h{int(minutos % 60):02d}m"


def _como_ler(dia_mais_fraco: int, quantos_por_dia: int = QUANTOS_POR_DIA) -> tuple[str, str]:
    """Traduz o numero do dia mais fraco em algo que se le sem decorar.

    ⚠️ **A pedido do dono, 12/09/2026:** *"consegue mudar essas expressoes 'pior
    1', '3 de 3 no dia mais fraco'? Isso e confuso demais. Tem hora que eu acho que entendi, mas
    depois de um tempo nao lembro mais o que isso significa"*.

    ⛔ E ele tem razao: **3 de 3 no dia mais fraco** era **bom** e **1 de 3 no dia mais fraco** era **ruim**, o oposto do
    que a palavra "pior" sugere a quem le de passagem. O numero sozinho tambem
    nao dizia de quantos era — 1 de 3 e 1 de 10 sao situacoes diferentes.

    O que cada faixa quer dizer, em termos do que acontece na fila:

      FOLGA       sobra candidato, e o job escolhe o mais bem calibrado
      APERTADO    ja publica, com menos escolha
      NO LIMITE   publica o unico que houver, calibrado ou nao
      SEM DESAFIO a fila fica com um dia vazio — e a pessoa ve isso na tela
    """
    if dia_mais_fraco <= 0:
        return "⛔", "SEM DESAFIO"
    if dia_mais_fraco == 1:
        return "⚠️", "NO LIMITE"
    # ⚠️ "Todos os pedidos" depende do jogo: 3 de 3 nos outros, 12 de 12 no xadrez.
    if dia_mais_fraco < quantos_por_dia:
        return "⚠️", "APERTADO"
    return "✅", "FOLGA"


def so_as_de_botao_proprio(candidatas: Sequence["Candidata"]) -> list["Candidata"]:
    """As candidatas que mexem num BOTAO DE GERACAO, e nao so num numero da frase.

    ⚠️ **Botao de geracao** e `nu_lances_de_preparo` ou `nu_maximo_de_meios_lances`:
    os dois que mudam **o que o gerador procura**. Os `parametros` mudam o que a
    **frase pede**, e toda candidata tem os seus.

    ⛔ **Este filtro existe por aritmetica de relogio.** Medir
    `damas_capturar_multipla` inteiro custa ~100 minutos, e cinco das oito linhas
    ja foram medidas DUAS vezes com resultado identico ao digito (12/09/2026).
    Reimprimi-las cobra ~55 minutos por nada.

    ⚠️ **E o filtro NAO serve para publicar.** Uma variante sem botao proprio que
    nunca foi medida continua precisando da rodada cheia - o que este atalho
    dispensa e a **reimpressao**, nunca a primeira medida.
    """
    return [
        c
        for c in candidatas
        if c.nu_lances_de_preparo is not None or c.nu_maximo_de_meios_lances is not None
    ]


def _receita_e_publicacao(co_tipo: str):
    """A receita, a publicacao de referencia e a receita em avaliacao de um tipo.

    Returns:
        `(receita, publicacao, em_avaliacao)`. A publicacao e a de onde saem os
        botoes que a candidata nao declara; `em_avaliacao` e `None` para o tipo
        que ja esta no ar.

    ⚠️ **Uma funcao so para os dois caminhos** (o serial e o retomavel): se cada
    um decidisse a publicacao por conta propria, as duas rodadas poderiam medir
    a mesma variante com botoes diferentes, sem erro nenhum.
    """
    # ⚠️ **Tipo em avaliacao nao tem editorial, e nao poderia ter:** o editorial
    # diz com que numeros o tipo VAI AO AR, e este ainda nao vai. Os botoes dele
    # sao os padroes, que e exatamente a pergunta que a medicao responde -
    # *"com a geracao de sempre, este tipo da desafio?"*.
    em_avaliacao = receita_em_avaliacao_de(co_tipo)
    if em_avaliacao is not None and co_tipo in editorial_mod.EDITORIAL_FORA_DO_AR:
        # ⚠️ **Tipo fora do ar COM editorial escrito** (o Quatro, T117): os
        # botoes que valem sao os de la - a variante 0, como no caminho
        # publicado -, porque e com eles que o tipo vai ao ar se passar.
        return em_avaliacao, editorial_mod.EDITORIAL_FORA_DO_AR[co_tipo][0], em_avaliacao
    if em_avaliacao is not None:
        vazia = editorial_mod.Publicacao(
            parametros={},
            ic_chegada_encerra_partida=False,
            medidas=lambda p: [],
        )
        return em_avaliacao, vazia, em_avaliacao
    # ⚠️ Os dois botoes da geracao (preparo e teto) saem da variante **que
    # esta no ar hoje**, e nao de numeros escritos aqui: medir com outros
    # botoes daria uma taxa que descreve uma execucao que nao existe.
    return gerador_mod.receita_de(co_tipo), editorial_mod.publicacao_de(co_tipo, 0), None


def botoes_da_candidata(candidata: "Candidata", publicacao) -> dict[str, Any]:
    """Os botoes de geracao com que a candidata e medida, ja resolvidos.

    ⚠️ **Um `dict` de valores simples (numero, lista, `None`), e nao objetos**:
    ele viaja para outro processo (o `pickle` do `multiprocessing`) e entra na
    chave do diario (o `json`). Uma tupla viraria lista no JSON e a chave de
    ontem nao bateria com a de hoje; por isso as listas ja saem listas daqui.
    """
    # ⚠️ `None` herda o botao da publicacao no ar — que e o certo para toda
    # candidata que so troca um numero da mesma tarefa.
    preparo = candidata.nu_lances_de_preparo or publicacao.nu_lances_de_preparo
    teto = candidata.nu_maximo_de_meios_lances or publicacao.nu_maximo_de_meios_lances
    # ⚠️ `or` nao serve aqui: o piso legitimo pode ser 0 (desligado), e
    # `0 or X` devolveria X. A pergunta e se a candidata DECLAROU um piso.
    piso = (
        publicacao.nu_minimo_de_meios_lances
        if getattr(candidata, "nu_minimo_de_meios_lances", None) is None
        else candidata.nu_minimo_de_meios_lances
    )
    # ⚠️ O acervo da candidata, e so dele: `None` quer dizer o da RECEITA,
    # exatamente como no job (`Publicacao.moldes`). ⛔ **Nunca "herdar da
    # publicacao no ar", como os outros botoes.** `publicacao` aqui e a VARIANTE
    # 0 do tipo, e a variante 0 do `damas_capturar_multipla` tem acervo proprio:
    # herdar dela fez a de TRES pecas ser medida em 30/09/2026 com os moldes da
    # de DUAS - uma execucao que o job nao faz. `getattr`, e nao o campo direto:
    # as candidatas em estudo de `EM_AVALIACAO` podem ser de outra forma.
    moldes = getattr(candidata, "moldes", None)
    # ⚠️ A mesma restricao de adversario com que o job publica ESTA variante:
    # medir contra um adversario que ela nao publica descreveria outra execucao.
    # A candidata de estudo nao declara (herda a da publicacao de referencia,
    # como antes); a do editorial traz a da variante dela, inclusive o `None`.
    personagens = getattr(candidata, "personagens", HERDA_OS_PERSONAGENS)
    if personagens == HERDA_OS_PERSONAGENS:
        personagens = publicacao.co_personagens
    return {
        "preparo": preparo,
        "teto": teto,
        "piso": piso,
        "moldes": None if moldes is None else list(moldes),
        "personagens": None if personagens is None else list(personagens),
    }


def medir_um_dia(
    co_tipo: str,
    parametros: Mapping[str, Any],
    botoes: Mapping[str, Any],
    dia: date,
    *,
    com_regua: bool,
) -> dict[str, Any]:
    """Uma variante num dia: gera os candidatos e, com regua, mede-os.

    ⚠️ **E a UNIDADE de trabalho dos dois caminhos.** O serial chama em laco; o
    retomavel chama uma por processo e grava o resultado no diario. Um so lugar
    que gera e mede e o que garante que as duas rodadas respondem a mesma
    pergunta.

    Returns:
        `candidatos` (quantos sairam), `lances_da_solucao` (de cada um),
        `na_escada` (`True`/`False` com regua e candidato; `None` sem regua ou
        sem candidato) e `regua` (a linha do relatorio, ou `None`).
    """
    receita, _publicacao, em_avaliacao = _receita_e_publicacao(co_tipo)
    # ⛔ **O tipo do dia tem de ser ESTE tipo.** `gerar_candidatos` reescolhe
    # o tipo pela data, e num dia em que ele escolher o outro tipo do jogo a
    # medicao estaria medindo o vizinho — com os parametros errados, e sem
    # erro nenhum. `tipos_recentes` e o unico botao que forca a escolha:
    # marcar os OUTROS como recentes deixa so este "fresco".
    outros = [t for t in gerador_mod.tipos_do_jogo(receita.co_jogo) if t != co_tipo]
    # ⛔ **E o tipo em destaque tem um botao proprio** (DECISOES §8zzzu): num
    # jogo com destaque no ar, `escolher_tipo` exige a fila. Medindo o destaque,
    # a fila "sem vizinhos" o escolhe; medindo outro tipo, "ontem foi o
    # destaque" o tira, e a `tipos_recentes` acima escolhe este.
    destaque = None
    tipo_em_destaque = gerador_mod.TIPO_EM_DESTAQUE.get(receita.co_jogo)
    if tipo_em_destaque in gerador_mod.tipos_do_jogo(receita.co_jogo):
        destaque = gerador_mod.VizinhosDoDestaque(
            anterior_e_destaque=co_tipo != tipo_em_destaque
        )
    moldes = botoes["moldes"]
    personagens = botoes["personagens"]
    # ⚠️ O tipo no ar de jogo fora do rodizio (o Quatro) vai FORCADO: sem isto o
    # gerador tiraria o jogo da data, e mediria outro jogo (ver
    # `no_ar_e_fora_do_rodizio`). Com ele, `tipos_recentes` e `destaque` nao
    # escolhem nada, e o gerador exige o vetor como no job.
    tipo_forcado = co_tipo if no_ar_e_fora_do_rodizio(co_tipo) else None
    candidatos = gerador_mod.gerar_candidatos(
        dia,
        parametros=parametros,
        # O numero do JOGO, como no job (o xadrez pede doze).
        quantos=gerador_mod.candidatos_por_dia(receita.co_jogo),
        tipos_recentes=outros,
        maximo_de_meios_lances=botoes["teto"],
        # ⛔ **O mesmo piso da publicacao.** Medir sem ele diria que a
        # variante gera com folga, e o job publicaria bem menos — que e
        # a diferenca entre "gera" e "gera o que a gente quer".
        minimo_de_meios_lances=botoes["piso"],
        lances_de_preparo=botoes["preparo"],
        # A lista volta a ser tupla: e a forma que o gerador e o job usam.
        personagens_possiveis=None if personagens is None else tuple(personagens),
        moldes=None if moldes is None else tuple(moldes),
        # ⚠️ `None` para tudo o que ja esta no ar - e ai o gerador
        # escolhe o tipo pelo dia e **exige o vetor**, como sempre.
        receita_em_avaliacao=em_avaliacao,
        destaque=destaque,
        tipo_forcado=tipo_forcado,
    )
    resultado: dict[str, Any] = {
        "candidatos": len(candidatos),
        "lances_da_solucao": [c.nu_lances_solucao for c in candidatos],
        "na_escada": None,
        "regua": None,
    }
    # ⚠️ **A regua mede os candidatos do dia como o job faz** (o primeiro que
    # cai na escada encerra o dia). Dia sem candidato fica `None`: na producao
    # ele e um dia descoberto, e o relatorio o conta como fora da escada.
    if com_regua and candidatos:
        na_escada, linha = _regua_do_dia(candidatos, teto=botoes["teto"], dia=dia.isoformat())
        resultado["na_escada"] = na_escada
        resultado["regua"] = linha
    return resultado


def _linha_da_variante(
    parametros: Mapping[str, Any],
    por_dia: Sequence[int],
    lances_da_solucao: Sequence[int],
    segundos: float,
    proprios: str,
    quantos_por_dia: int = QUANTOS_POR_DIA,
) -> str:
    """A linha de uma variante no relatorio (o rotulo, os dias, a solucao).

    `quantos_por_dia` e o numero de candidatos que o job pede naquele jogo
    (`gerador.candidatos_por_dia`): e dele que sai o "de N" da linha.
    """
    dia_mais_fraco = min(por_dia) if por_dia else 0
    media_da_solucao = (
        sum(lances_da_solucao) / len(lances_da_solucao) if lances_da_solucao else 0.0
    )
    # ⚠️ **O DIA MAIS FRACO manda, e nao a media.** Uma variante com 3 num dia
    # e 0 no outro publica dia descoberto a cada duas aparicoes, e a media de
    # 1,5 esconderia isso.
    selo, rotulo = _como_ler(dia_mais_fraco, quantos_por_dia)
    return (
        f"  {selo} {rotulo:<12} {str(dict(parametros)):<32} "
        f"no dia mais fraco: {dia_mais_fraco} de {quantos_por_dia} · "
        f"dias {list(por_dia)} · "
        f"solucao {media_da_solucao:.1f} meios-lances · "
        f"{segundos:.0f}s{proprios}"
    )


def _botoes_proprios(botoes: Mapping[str, Any], publicacao) -> str:
    """Os botoes que DIFEREM da publicacao de referencia, para a linha.

    ⚠️ Os botoes entram na linha **so quando diferem**: repeti-los em toda
    linha esconderia justamente a que e diferente.
    """
    proprios = ""
    if botoes["preparo"] != publicacao.nu_lances_de_preparo:
        proprios += f" preparo={botoes['preparo']}"
    if botoes["teto"] != publicacao.nu_maximo_de_meios_lances:
        proprios += f" teto={botoes['teto']}"
    return proprios


def dias_da_rodada(co_jogo: str, nu_dias: int, do_dia: int = 1) -> list[date]:
    """Os dias medidos: os `nu_dias` primeiros do jogo, a partir do `do_dia`-esimo.

    ⚠️ **O corte e DEPOIS de escolher os dias, e nao um `DIA_BASE` deslocado.**
    No Pontinhos e nas damas os dias pulam (sao os do rodizio); o 10o dia de uma
    rodada de 18 so e o mesmo 10o de outra se as duas contarem da mesma lista.
    """
    return _dias_do_jogo(co_jogo, nu_dias)[do_dia - 1:]


def medir(
    co_tipo: str,
    variantes: Sequence["Candidata"],
    *,
    com_regua: bool = False,
    nu_dias: int = DIAS_MEDIDOS,
    do_dia: int = 1,
) -> float:
    """Mede cada variante de um tipo em serie e imprime o resultado, linha a linha.

    Args:
        co_tipo: o tipo a medir.
        variantes: as candidatas da tabela.
        com_regua: tambem roda os tres mascotes nos candidatos de cada dia.
            ⛔ **E a unica pergunta que decide o que vai ao ar** — ver
            `BANDEIRA_COM_REGUA`. ⚠️ `principal` manda a rodada com regua para
            `medir_retomavel`; aqui ela continua valendo para quem chama direto.
        nu_dias: em quantos dias medir (`PREFIXO_DOS_DIAS`). Os primeiros dias
            sao sempre os mesmos: pedir 9 remede os 3 de sempre e mais 6.
        do_dia: o primeiro dia medido, contando de 1 (`PREFIXO_DO_PRIMEIRO_DIA`).
    """
    if not variantes:
        return 0.0

    # ⚠️ Devolvido para a previsao da rodada inteira, em `principal`.
    comeco_do_tipo = time.time()

    receita, publicacao, em_avaliacao = _receita_e_publicacao(co_tipo)
    dias = dias_da_rodada(receita.co_jogo, nu_dias, do_dia)

    print()
    print("═" * 75)
    selo_do_tipo = " ⚠️ EM AVALIACAO, NAO PUBLICAVEL" if em_avaliacao else ""
    print(f"{co_tipo}  ({receita.co_jogo}){selo_do_tipo}")
    print(
        f"  preparo={publicacao.nu_lances_de_preparo}  "
        f"teto_de_lances={publicacao.nu_maximo_de_meios_lances}  "
        f"piso={publicacao.nu_minimo_de_meios_lances or 'sem'}  "
        f"(padrao do tipo; candidata com botao proprio aparece na linha dela)  "
        f"dias={[d.isoformat() for d in dias]}"
    )
    print("═" * 75)

    for nu_candidata, candidata in enumerate(variantes, start=1):
        parametros = candidata.parametros
        botoes = botoes_da_candidata(candidata, publicacao)

        por_dia: list[int] = []
        lances_da_solucao: list[int] = []
        linhas_da_regua: list[str] = []
        inicio = time.time()
        # ⚠️ **A previsao sai do que JA foi medido nesta variante**, e nao de um
        # numero escrito aqui: o custo por dia varia com o acervo (o do
        # `damas_coroar` sextuplicou na troca de 16/09/2026), entao qualquer
        # estimativa fixa envelheceria calada.
        print(
            f"  ⏳ candidata {nu_candidata}/{len(variantes)} {parametros} — "
            f"{len(dias)} dias, medindo...",
            flush=True,
        )
        for nu_dia, dia in enumerate(dias, start=1):
            resultado = medir_um_dia(co_tipo, parametros, botoes, dia, com_regua=com_regua)
            por_dia.append(resultado["candidatos"])
            lances_da_solucao.extend(resultado["lances_da_solucao"])
            if resultado["regua"] is not None:
                linhas_da_regua.append(resultado["regua"])

            # ⚠️ `flush=True` **nao e enfeite no Windows**: sem ele a linha fica
            # no buffer e a previsao so apareceria no fim — que e exatamente o
            # problema que ela veio resolver.
            gasto = time.time() - inicio
            faltam = gasto / nu_dia * (len(dias) - nu_dia)
            print(
                f"     dia {nu_dia}/{len(dias)} ({dia}) — {quanto_falta(gasto)} "
                f"gastos · faltam ~{quanto_falta(faltam)} nesta candidata",
                flush=True,
            )

        print(
            _linha_da_variante(
                parametros,
                por_dia,
                lances_da_solucao,
                time.time() - inicio,
                _botoes_proprios(botoes, publicacao),
                gerador_mod.candidatos_por_dia(receita.co_jogo),
            )
        )
        # ⚠️ **Depois da linha da variante, e uma por dia.** Elas nao entram na
        # linha principal de proposito: a taxa de um dia nao resume os tres, e
        # uma media esconderia justamente o dia que sai fora da banda — o mesmo
        # motivo pelo qual o dia mais fraco manda sobre a media de candidatos.
        for linha in linhas_da_regua:
            print(linha)

    # ⚠️ Devolvido para a previsao da rodada inteira, em `principal`.
    return time.time() - comeco_do_tipo


#: O alvo que mede **o que esta publicado**, e nao uma lista escrita a mao.
#:
#: ⛔ **NASCEU DO JOB DE 15/09/2026**, em que 6 dos 7 dias sairam fora da banda —
#: e a investigacao esbarrou numa lacuna da propria ferramenta: `A_MEDIR` e uma
#: tabela **paralela** ao editorial, e as duas ja tinham divergido.
#: `pontinhos_paciencia` e `pontinhos_nao_entregar` estao no ar desde 14/09 e nao
#: estao em `A_MEDIR` — ⚠️ **elas nunca seriam remedidas**, que e exatamente o
#: defeito que o comentario de `A_MEDIR` avisa e que ninguem viu acontecer.
#:
#: ⚠️ **E as duas tabelas respondem perguntas diferentes, entao nenhuma some:**
#:
#:     A_MEDIR   as candidatas em ESTUDO — inclui as recusadas, que ficam para
#:               o dia em que o acervo ou o gerador mudarem
#:     no-ar     as variantes PUBLICADAS, lidas do editorial na hora
#:
#: ⛔ **E aqui os botoes saem de cada publicacao, e nao da variante 0.** `medir()`
#: usa `publicacao_de(co_tipo, 0)` para os botoes de todas as candidatas, o que
#: vale enquanto elas compartilham botao — e ⛔ **nao vale no editorial**, onde
#: `acima_do_guloso` pede preparo 14 e `damas_sobreviver` pede teto 18. Medi-las
#: com os botoes da variante 0 devolveria uma taxa que descreve uma execucao que
#: o job nao faz.
ALVO_NO_AR = "no-ar"

#: Os tres alvos que leem o editorial, e de que jogo cada um le.
#:
#: ⚠️ O filtro por jogo existe por **preco**: a rodada com regua das 10 variantes
#: de damas custa ~2h, e a das 17 de Pontinhos ~1h.
ALVOS_NO_AR: Mapping[str, str | None] = {
    ALVO_NO_AR: None,
    f"{ALVO_NO_AR}-damas": "damas",
    f"{ALVO_NO_AR}-pontinhos": "pontinhos",
}

#: O alvo que le o editorial de UM tipo so: `no-ar:damas_capturar_multipla`.
#:
#: ⚠️ **Existe por preco, como os dois de cima** (30/09/2026). O alvo com o nome
#: do tipo, sem prefixo, mede as candidatas de ESTUDO (`A_MEDIR`), e nao as
#: publicadas; para remedir uma variante que acabou de mudar no editorial, a
#: unica saida era `no-ar-damas`, que custa ~3h para reimprimir oito linhas ja
#: decididas.
PREFIXO_NO_AR_DE_UM_TIPO = f"{ALVO_NO_AR}:"


def e_alvo_no_ar(alvo: str) -> bool:
    """O alvo le o EDITORIAL (o publicado), e nao a tabela de estudo?"""
    return alvo in ALVOS_NO_AR or alvo.startswith(PREFIXO_NO_AR_DE_UM_TIPO)


def candidatas_do_editorial(co_tipo: str) -> tuple["Candidata", ...]:
    """As variantes publicadas daquele tipo, com os botoes de cada uma.

    ⚠️ Le `editorial.variantes_de` **na hora**: variante que entrar no editorial
    amanha entra nesta medicao sem ninguem copiar numero nenhum.
    """
    return tuple(
        candidata_da_publicacao(publicacao)
        for publicacao in editorial_mod.variantes_de(co_tipo)
    )


def no_ar_e_fora_do_rodizio(co_tipo: str) -> bool:
    """O tipo esta em `RECEITAS`, e o JOGO dele ainda nao e sorteado pelo job?

    ⚠️ **Esse tipo so se mede com o tipo FORCADO** (`medir_um_dia` passa
    `tipo_forcado` ao gerador). No caminho normal o gerador tira o jogo da DATA
    (`escolher_jogo`, que so conhece `gerador.JOGOS_DO_RODIZIO`), e o Quatro
    nunca entra nele (desde a T120 ele toma dias pela adocao,
    `gerador.JOGOS_EM_ADOCAO`): sem o tipo forcado, a rodada mediria um desafio
    de Pontinhos ou de damas com o nome do tipo - sem erro, e com um numero que
    nao quer dizer nada.

    ⚠️ Ate 27/10/2026 a resposta aqui era recusar, e nenhum tipo do Quatro no ar
    podia ser remedido. O dono esbarrou nisso ao remedir a virada depois da
    prova nova (historico do backend, "2026-10-27 (13)"). O `tipo_forcado`
    nasceu no mesmo dia, para a geracao em sequencia, e serve aqui sem mudar.

    ⛔ **O alvo `no-ar` (todos os jogos) continua sem eles**, por preco: o
    Quatro se remede pelo tipo, com `no-ar:<tipo>`.
    """
    receita = tipos_de_desafio_mod.RECEITAS.get(co_tipo)
    return receita is not None and receita.co_jogo not in gerador_mod.JOGOS_DO_RODIZIO


def tipos_do_alvo(alvo: str) -> list[str]:
    """Quais tipos de `A_MEDIR` o argumento da linha de comando seleciona.

    ⚠️ **O alvo aceita TRES granularidades**, e a do meio foi acrescentada em
    12/09/2026 por um motivo medido: a rodada `damas` inteira custa **80
    minutos**, e uma investigacao que so mexe num botao de `capturar_multipla`
    pagava os 80 para reimprimir cinco linhas ja decididas.

    ⛔ E o desperdicio nao e so de relogio: enquanto a medicao roda, a maquina
    fica ocupada, e foi exatamente a **maquina dividida** que pos em duvida a
    leitura de `{damas: 2}` na primeira rodada (ver o comentario de `A_MEDIR`).

    ⚠️ **Esta funcao existe separada de `principal` para poder ser testada.**
    Testar a selecao de dentro de `principal` obrigaria a **rodar a medicao**, que
    leva minutos — e um cadeado que ninguem aguenta rodar nao e cadeado.

      `todos`                    → todos os tipos
      `damas`                    → os tipos daquele JOGO
      `damas_capturar_multipla`  → so aquele tipo
      qualquer outra coisa       → lista vazia (quem chama avisa e sai com 2)
    """
    # ⛔ **`todos` NAO inclui os tipos em avaliacao, e isso e deliberado.** Eles
    # custam horas e respondem outra pergunta; quem quer medi-los pede por nome
    # ou por `em-avaliacao`. Um `todos` que crescesse sozinho faria a rodada de
    # rotina dobrar de tamanho sem ninguem ter pedido.
    if alvo == "em-avaliacao":
        return list(EM_AVALIACAO)

    # ⚠️ **Os tipos saem de `RECEITAS`, e nao de `A_MEDIR`** — e e esse o ponto
    # do alvo: medir o que esta no ar, inclusive o que a tabela paralela esqueceu.
    if alvo.startswith(PREFIXO_NO_AR_DE_UM_TIPO):
        co_tipo = alvo[len(PREFIXO_NO_AR_DE_UM_TIPO):]
        # ⛔ Tipo sem variante publicada devolve vazio, e quem chama sai com 2 -
        # um nome digitado errado nao pode virar uma rodada que nao mede nada.
        # ⚠️ O tipo de jogo fora do rodizio (o Quatro) entra: `medir_um_dia`
        # forca o tipo no gerador (ver `no_ar_e_fora_do_rodizio`).
        if co_tipo in tipos_de_desafio_mod.RECEITAS and editorial_mod.variantes_de(co_tipo):
            return [co_tipo]
        return []

    if alvo in ALVOS_NO_AR:
        # ⚠️ `no-ar-damas` e `no-ar-pontinhos` existem por PRECO, e nao por
        # arrumacao: a rodada com regua das variantes de damas custa ~2h e a das
        # 17 de Pontinhos ~1h. ⛔ Um alvo unico obrigaria a pagar as duas para
        # investigar uma.
        #
        # ⚠️ **Eram 10 variantes de damas ate 16/09; hoje sao 9** — a de duas
        # damas saiu (§8k-13). ⛔ Mas nao conte com a rodada mais curta: o acervo
        # novo do `damas_coroar` tem tabuleiro CHEIO e a pedra mais longe da
        # coroacao, entao o gerador recusa mais candidato e cada dia custa mais.
        # O numero acima e o piso, e nao a estimativa.
        so_do_jogo = ALVOS_NO_AR[alvo]
        return [
            co_tipo
            for co_tipo in sorted(tipos_de_desafio_mod.RECEITAS)
            if editorial_mod.variantes_de(co_tipo)
            # ⛔ Ver `no_ar_e_fora_do_rodizio`: fora por preco, e o Quatro se
            # remede pelo tipo (`no-ar:<tipo>`).
            and not no_ar_e_fora_do_rodizio(co_tipo)
            and (
                so_do_jogo is None
                or tipos_de_desafio_mod.RECEITAS[co_tipo].co_jogo == so_do_jogo
            )
        ]

    # ⚠️ **Os tipos FORA DO AR com editorial escrito (o Quatro, T117)**: o alvo
    # e o JOGO (`quatro`) ou o tipo pelo nome. Nao entram no `todos`, pela mesma
    # razao dos tipos em avaliacao: respondem outra pergunta, e custam.
    fora_do_ar = tipos_de_desafio_mod.RECEITAS_FORA_DO_AR
    if alvo in fora_do_ar:
        return [alvo]
    if alvo in {receita.co_jogo for receita in fora_do_ar.values()}:
        return sorted(
            co_tipo for co_tipo, receita in fora_do_ar.items() if receita.co_jogo == alvo
        )

    tabela = {**A_MEDIR, **EM_AVALIACAO}
    return [
        co_tipo
        for co_tipo in tabela
        if (alvo == "todos" and co_tipo in A_MEDIR)
        or alvo == co_tipo
        or (co_tipo in A_MEDIR and gerador_mod.receita_de(co_tipo).co_jogo == alvo)
    ]


BANDEIRA_BOTAO_PROPRIO = "--com-botao-proprio"

#: Mede tambem a REGUA DOS MASCOTES, e nao so se a variante gera.
#:
#: ⛔ **ESTE SCRIPT RESPONDE A PERGUNTA ERRADA SOZINHO, e isso custou caro.** Ele
#: mede *"a variante gera candidato?"*; ⚠️ **quem decide o que vai ao ar e outra
#: coisa**: o job pede 3 candidatos e publica **o primeiro que cai na banda de
#: dificuldade** (`job/__main__.py`). Uma variante pode dar `✅ FOLGA` nos tres
#: dias e publicar **sempre fora da banda** — e o relatorio diria que ela esta
#: otima.
#:
#: ⛔ **Nao e hipotese: aconteceu duas vezes.** Em 15/09/2026 os dois tipos novos
#: de damas saíram `FOLGA 3 de 3` nas seis variantes, e a regua mostrou que um
#: era **duro demais** (taxa 0,37, banda [0,70; 0,80]) e o outro **banal, com a
#: escada do produto INVERTIDA** — a Cacau resolvendo 30 de 30 onde o Magno fazia
#: 7 de 10. ⚠️ E no job de 13/09/2026, **6 dos 7 dias** foram publicados fora da
#: banda, com taxas de 0,02 a 1,00: nada no fluxo de medicao podia ter avisado.
#:
#: ⚠️ **Fica como bandeira, e nao como padrao, por PRECO**: a regua roda 3
#: mascotes x N execucoes por candidato, e isso multiplica a rodada. O padrao
#: responde *"gera?"* em minutos; esta bandeira responde *"e para quem?"* em
#: dezenas de minutos.
BANDEIRA_COM_REGUA = "--com-regua"

#: Mede em N dias, e nao nos `DIAS_MEDIDOS` de sempre: `--dias=9`.
#:
#: ⚠️ **Existe para o tipo que caiu PERTO do criterio** (T124c, 21/10/2026: o
#: "sem o meio" do Quatro na escada em 1 de 3 dias, errando por 0,03 e 0,02, e
#: para lados OPOSTOS). A medicao e deterministica - a semente sai do dia -, e
#: rodar de novo os mesmos 3 dias devolveria o mesmo 1 de 3. Mais dias e mais
#: posicoes, e o criterio fica a mesma proporcao (2 de 3 = 6 de 9).
#: ⚠️ Com `=`, e nao como argumento separado: um `9` solto seria lido como o
#: ALVO da rodada (os posicionais sao o que nao comeca com `-`).
PREFIXO_DOS_DIAS = "--dias="


def dias_pedidos(argumentos: Sequence[str]) -> int | None:
    """Os dias pedidos com `--dias=N`, `DIAS_MEDIDOS` sem ele, `None` se invalido.

    ⚠️ `None` e recusa, e nao "o padrao": um `--dias=nove` medindo 3 dias em
    silencio daria ao dono o 1 de 3 de sempre achando que eram nove.
    """
    pedidos = [a for a in argumentos if a.startswith(PREFIXO_DOS_DIAS)]
    if not pedidos:
        return DIAS_MEDIDOS
    texto = pedidos[-1][len(PREFIXO_DOS_DIAS):]
    return _inteiro_positivo(texto)


def _inteiro_positivo(texto: str) -> int | None:
    """O texto como inteiro maior que zero, ou `None` se nao for um."""
    # `isdigit` recusa sinal, virgula e vazio; o `> 0` recusa o zero.
    if not texto.isdigit() or int(texto) <= 0:
        return None
    return int(texto)


#: Mede a partir do N-esimo dia, e nao do primeiro: `--do-dia=10`.
#:
#: ⚠️ **Nasceu do "Encoste" do Quatro** (22/10/2026, `DECISOES-do-dono.md`
#: §8zzzr item 12): a triagem de 9 dias ja tinha sido medida, e os 18 dias
#: so precisavam dos dias 10 a 18. Remedir os nove primeiros custaria metade da
#: rodada para reimprimir numeros que estao no historico.
PREFIXO_DO_PRIMEIRO_DIA = "--do-dia="


def primeiro_dia_pedido(argumentos: Sequence[str]) -> int | None:
    """O primeiro dia pedido com `--do-dia=N` (contando de 1), 1 sem ele, `None` se invalido."""
    pedidos = [a for a in argumentos if a.startswith(PREFIXO_DO_PRIMEIRO_DIA)]
    if not pedidos:
        return 1
    return _inteiro_positivo(pedidos[-1][len(PREFIXO_DO_PRIMEIRO_DIA):])


#: Quantos processos a rodada retomavel usa: `--processos=4`.
#:
#: ⚠️ Com `=`, como o `--dias=`: um `4` solto seria lido como o ALVO.
PREFIXO_DOS_PROCESSOS = "--processos="


def processos_padrao() -> int:
    """Os nucleos logicos menos um (§8zzzm): sobra um para quem usa o computador."""
    return max(1, (os.cpu_count() or 2) - 1)


def processos_pedidos(argumentos: Sequence[str]) -> int | None:
    """Os processos pedidos com `--processos=N`, o padrao sem ele, `None` se invalido."""
    pedidos = [a for a in argumentos if a.startswith(PREFIXO_DOS_PROCESSOS)]
    if not pedidos:
        return processos_padrao()
    return _inteiro_positivo(pedidos[-1][len(PREFIXO_DOS_PROCESSOS):])


#: Quantas vezes cada mascote tenta, na medicao com regua: as MESMAS do job.
#:
#: ⛔ **Eram 10 ate 21/11/2026, metade das 20 do job**, com a ideia de que aqui
#: a pergunta era so *"a taxa esta perto da banda?"*. Valia enquanto a pergunta
#: era essa; deixou de valer quando o relatorio passou a decidir **se um tipo
#: entra** pela escada dia a dia (o xadrez, T077). Com 10 execucoes a taxa anda
#: de 0,10 em 0,10, e as bordas da escada (0,05, 0,45, 0,75, 0,85) ficam
#: inalcancaveis: um Tex em 0,45, que o job aceita (9 de 20), aqui sai 0,40 ou
#: 0,50, e a escada encolhe 0,05 de cada lado. Na 4a regua do xadrez, 18 dos 47
#: dias reprovados erravam so por isso (um mascote 0,05 fora, os outros dentro).
#: ⚠️ O preco e a rodada levar o dobro na parte da regua.
EXECUCOES_DA_SONDA_DE_REGUA = regua_do_job_mod.EXECUCOES_PADRAO


def _linha_da_regua(candidatos: Sequence[Any], *, teto: int, dia) -> str:
    """So a linha de `_regua_do_dia` (os casos antigos leem o texto)."""
    return _regua_do_dia(candidatos, teto=teto, dia=dia)[1]


def _regua_do_dia(candidatos: Sequence[Any], *, teto: int, dia) -> tuple[bool, str]:
    """Mede os candidatos do dia **como o job faz**: o veredito e a linha do relatorio.

    ⚠️ **O veredito sai daqui como `bool`, e nao lido de volta do texto** (22/10/2026,
    rodada retomavel): o relatorio conta "na escada em X de N dias" a partir do
    diario, e procurar um `✅` na linha faria um enfeite trocado mudar a conta.

    ⛔ **ATE 16/09/2026 ESTA FUNCAO MEDIA SO O PRIMEIRO CANDIDATO, e isso
    respondia a pergunta errada.** O job pede 3 e **escolhe**: percorre os
    candidatos na ordem e publica **o primeiro que cai na banda**
    (`job/__main__.py`). Medir so o primeiro trata como reprovada uma variante
    cujo segundo candidato encaixaria — e o relatorio da rodada de 15/09 ficou
    pessimista sem que nada o dissesse.

    ⚠️ **E o custo NAO triplica**, pela mesma razao que o job nao paga triplo:
    quando o primeiro cai na banda, os outros nem sao medidos. O preco sobe so
    nos dias ruins — que sao exatamente os que precisam ser investigados.

    Args:
        candidatos: os do dia, na ordem em que o job os veria.
        teto: o teto de meios-lances **com que foram gerados**. ⛔ Ele entra por
            parametro porque o `Candidato` nao o carrega, e adivinha-lo aqui —
            pelo padrao, digamos — mediria os mascotes numa tarefa diferente da
            que o gerador montou: com teto maior eles resolveriam o que o gerador
            nao conseguiu, e a taxa descreveria outro desafio.
        dia: so para a linha do relatorio.

    ⚠️ **Monta a bancada pelo mesmo caminho do job** (`gerador.bancada`), e nao
    por um motor montado aqui: uma segunda forma de montar seria uma segunda
    fonte da verdade, e a taxa passaria a descrever uma partida que o job nao
    joga.

    Returns:
        `(na_escada, linha)`: se algum candidato caiu na escada, e a linha do
        dia, dizendo **qual** candidato encaixou — ou, quando nenhum encaixou,
        a escada do menos pior, que e o que aponta a causa.
    """
    from job import alvo_observado as alvo_mod
    from job import regua as regua_mod

    alvo = alvo_mod.alvo_para_a_regua()
    tentados: list[tuple[float, str]] = []

    for ordem, candidato in enumerate(candidatos, start=1):
        # ⚠️ **O gamão já chega medido, como no job** (T052 da spec 014): a régua
        # é a da calibração, na sequência de dados publicada, e a escada é a do
        # contrato (só a Cacau e o Tex, §8zzzz105). Medir pela bancada comum
        # mediria outras sequências de dados, e o número descreveria um desafio
        # que o job não publica.
        if candidato.regua_da_calibracao is not None:
            from job import gerador_gamao

            escada = gerador_gamao.escada_do_gamao()
            medicoes = [
                regua_mod.Medicao(p, n, r, "sonda", "sonda")
                for p, n, r in candidato.regua_da_calibracao
            ]
            # ⚠️ "(contra X)": no gamão a régua mede os três, inclusive o
            # adversário do dia, e é por esta marca que `adversario_da_linha` o
            # acha (pelo mascote que falta, daria sempre o Magno).
            detalhe = " · ".join(
                f"{m.co_personagem} {m.nu_resolveu}/{m.nu_execucoes}" for m in medicoes
            ) + f" (contra {candidato.co_personagem})"
            if regua_mod.distancia_da_escada(medicoes, escada=escada) == 0.0:
                return True, (
                    f"      {dia}: ✅ candidato {ordem} de {len(candidatos)} "
                    f"NA ESCADA — {detalhe} → P={candidato.parametros['p']} J={candidato.parametros['j']}"
                )
            tentados.append(
                (
                    regua_mod.distancia_da_escada(medicoes, escada=escada),
                    regua_mod.descrever_escada(medicoes, escada=escada) + f" (contra {candidato.co_personagem})",
                )
            )
            continue
        bancada = gerador_mod.bancada(candidato)
        medicoes = regua_mod.medir_candidato(
            co_personagem_do_dia=candidato.co_personagem,
            # ⚠️ **O jogo decide o paralelismo, como no job** (T117). Sem ele a
            # regua rodava em SERIE aqui ate para as damas e o Quatro, e o
            # resultado era o mesmo, so que oito vezes mais lento: 55 s num
            # candidato do Quatro que em paralelo leva poucos segundos.
            co_jogo=candidato.co_jogo,
            tentar=regua_mod.tentativa_com_motor(
                jogador=bancada.jogador,
                estado_inicial=bancada.estado_inicial,
                julgar=bancada.julgar,
                nu_semente=candidato.nu_semente,
                # ⚠️ **O MESMO teto da geracao**, como no job: medir com um teto
                # maior faria os mascotes resolverem uma tarefa que o gerador nao
                # montou.
                maximo_de_meios_lances=teto,
                co_personagem_do_dia=candidato.co_personagem,
                # ⛔ O mesmo solucionador com que o candidato foi GERADO.
                solucionador=bancada.solucionador,
            ),
            co_versao_perfil="sonda",
            co_versao_motor="sonda",
            nu_execucoes=EXECUCOES_DA_SONDA_DE_REGUA,
        )
        taxa = regua_mod.taxa_media(medicoes)
        # ⛔ **A ESCADA, e nao a banda** — desde 16/09/2026 e ela que decide, e
        # este relatorio existe para prever o que o job fara. Medir aqui por um
        # criterio e publicar por outro daria um numero que descreve uma execucao
        # que ninguem roda — exatamente o defeito que o `solucionador` corrigiu na
        # propria regua, quatro dias antes.
        distancia = regua_mod.distancia_da_escada(medicoes, escada=alvo.escada)
        detalhe = " · ".join(
            f"{m.co_personagem} {m.nu_resolveu}/{m.nu_execucoes}" for m in medicoes
        )
        if distancia == 0.0:
            # ⚠️ **Para aqui, como o job para.** Os candidatos seguintes nem sao
            # gerados na producao — medi-los daria um numero que nenhuma execucao
            # real produz.
            return True, (
                f"      {dia}: ✅ candidato {ordem} de {len(candidatos)} "
                f"NA ESCADA — {detalhe} → media {taxa:.2f}"
            )
        # ⚠️ **QUAL degrau errou, e nao so quanto.** Uma distancia media de 0,15
        # pode ser um mascote muito fora ou tres pouco fora, e as duas pedem
        # reacoes opostas: a primeira e um tipo mal escolhido, a segunda e
        # calibracao. O texto da escada e o que separa as duas.
        tentados.append((distancia, regua_mod.descrever_escada(medicoes, escada=alvo.escada)))

    # ⛔ **Nenhum encaixou: e aqui que o dia sai fora da banda na producao.** O job
    # publica o **menos pior** — entao o relatorio diz de quanto foi o erro DELE,
    # e nao so que houve erro. ⚠️ `distancia_da_banda` ja e essa conta, e reusa-la
    # e o que garante que o numero impresso aqui e o mesmo que o job registraria.
    menor_erro = min(distancia for distancia, _ in tentados)
    # ⚠️ **So a escada do MENOS PIOR**, e nao as tres. E ele que o job publicaria,
    # e imprimir as outras duas enterraria a linha que importa no meio de ruido.
    _, escada_do_menos_pior = min(tentados, key=lambda par: par[0])
    return False, (
        f"      {dia}: ⛔ NENHUM dos {len(tentados)} na escada — o job publicaria "
        f"errando por {menor_erro:.2f}\n"
        f"         {escada_do_menos_pior}"
    )


# ═══════════════════════════════════════════════════════════════════════════
# A RODADA RETOMAVEL (com regua): diario, processos e relatorio em arquivo
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **A regra e do dono** (`DECISOES-do-dono.md` §8zzzm, 21/10/2026): medicao
# que possa passar de ~20 minutos e interrompivel e retomavel, usa todos os
# nucleos e grava o relatorio num arquivo. A rodada com regua deste script passa
# disso com facilidade (a triagem do "Encoste" em 9 dias levou 30 minutos), e
# entrou na regra quando o dono pediu os 18 dias (§8zzzr item 12).


def impressao_do_codigo() -> str:
    """Um resumo (SHA-256, 16 hexas) dos `.py` de `job/` e `motores/` e dos dados do xadrez.

    ⛔ **Entra em toda linha do diario, e uma linha de outra impressao nao vale.**
    O diario existe para nao medir de novo o que ja foi medido; mas se o gerador,
    a prova, o editorial ou a regua mudaram, o numero antigo descreve outro
    codigo - e um diario que o devolvesse calado faria o dono decidir em cima de
    uma medicao que ninguem mais roda.

    ⚠️ **O que ela NAO ve:** o executavel compilado do motor Dart (ele nao mora
    em `motores/`). A troca do motor vem sempre com uma mudanca no `.py` que o
    abre (a versao carimbada), mas se um dia vier sozinha, apague a pasta do
    diario antes de medir.
    """
    resumo = hashlib.sha256()
    for pasta in ("job", "motores"):
        # `sorted` fixa a ordem: `rglob` devolve na ordem do sistema de arquivos,
        # e a mesma arvore daria resumos diferentes em maquinas diferentes.
        for arquivo in sorted((RAIZ / pasta).rglob("*.py")):
            # O caminho entra junto do conteudo: renomear um arquivo muda o codigo.
            resumo.update(arquivo.relative_to(RAIZ).as_posix().encode("utf-8"))
            resumo.update(arquivo.read_bytes())
    # ⚠️ **E os DADOS que a geracao le** (21/11/2026): o acervo de problemas de
    # mate e a calibracao dele (`provas_xadrez.CALIBRACAO_DO_MATE`) decidem que
    # posicao o job sorteia, sem mudar uma linha de `.py`. Uma calibracao nova
    # com o diario antigo mediria o acervo de antes.
    for arquivo in sorted((RAIZ / "dados" / "jogo_xadrez").glob("*.json")):
        resumo.update(arquivo.relative_to(RAIZ).as_posix().encode("utf-8"))
        resumo.update(arquivo.read_bytes())
    return resumo.hexdigest()[:16]


def unidades_da_rodada(
    por_tipo: Sequence[tuple[str, Sequence["Candidata"]]],
    *,
    nu_dias: int,
    do_dia: int,
    com_regua: bool,
    versao: str,
) -> list[dict[str, Any]]:
    """As unidades de trabalho da rodada: cada variante em cada dia.

    ⚠️ **A unidade e um `dict` de valores simples** (ver `botoes_da_candidata`):
    ela vai para outro processo e vira a chave do diario.
    """
    unidades: list[dict[str, Any]] = []
    for co_tipo, candidatas in por_tipo:
        receita, publicacao, _ = _receita_e_publicacao(co_tipo)
        dias = dias_da_rodada(receita.co_jogo, nu_dias, do_dia)
        for nu_candidata, candidata in enumerate(candidatas):
            botoes = botoes_da_candidata(candidata, publicacao)
            for dia in dias:
                unidades.append(
                    {
                        "co_tipo": co_tipo,
                        # A ordem so serve para agrupar o relatorio; ela NAO entra
                        # na chave (tirar uma variante da grade muda a ordem das
                        # outras, e as medidas delas continuam valendo).
                        "nu_candidata": nu_candidata,
                        "parametros": dict(candidata.parametros),
                        "botoes": botoes,
                        "dia": dia.isoformat(),
                        "com_regua": com_regua,
                        "versao": versao,
                    }
                )
    return unidades


def chave_da_unidade(unidade: Mapping[str, Any]) -> str:
    """A identidade da unidade no diario: o que ela mede, e com que codigo.

    ⚠️ **Deterministica**: `sort_keys` fixa a ordem das chaves, e a semente sai
    do dia - medir a mesma chave de novo daria as mesmas posicoes. E por isso
    que "ja feito" pode ser comparacao exata de texto.
    """
    return json.dumps(
        {k: unidade[k] for k in ("co_tipo", "parametros", "botoes", "dia", "com_regua", "versao")},
        sort_keys=True,
        ensure_ascii=False,
    )


def ler_diario(diario: Path) -> list[dict[str, Any]]:
    """As linhas ja gravadas (vazio na 1a execucao).

    ⚠️ **Uma linha que nao e JSON e pulada, e nao derruba a leitura:** um Ctrl+C
    no meio de um `write` pode deixar a ultima linha cortada. A unidade dela
    simplesmente volta a ser medida.
    """
    if not diario.is_file():
        return []
    linhas: list[dict[str, Any]] = []
    for texto in diario.read_text(encoding="utf-8").splitlines():
        try:
            linhas.append(json.loads(texto))
        except json.JSONDecodeError:
            continue
    return linhas


def _preparar_processo() -> None:
    """Roda uma vez em cada processo do pool, antes da primeira unidade.

    ⚠️ **A regua em SERIE dentro do processo.** Ela abre ate 8 threads por
    candidato no Quatro e nas damas (`regua.trabalhadores_para`), cada uma com o
    seu motor; com 15 processos seriam 120 motores disputando 16 nucleos. Um
    processo por unidade ja ocupa a maquina.
    """
    from job import regua as regua_mod

    os.environ[regua_mod.ENV_PARALELA] = "1"


def _medir_unidade(unidade: Mapping[str, Any]) -> dict[str, Any]:
    """Mede uma unidade e devolve a linha do diario (a unidade + o resultado).

    ⚠️ **Numa thread propria que morre no fim**, como em
    `diagnosticar_bloquear_quatro.py`: o motor Dart e um por THREAD, e com a
    thread morta `liberar_de_threads_mortas` fecha o processo dele. Sem isso
    cada processo do pool guardaria os seus motores ate o fim, e um Ctrl+C os
    deixaria orfaos (memoria "pool fechado deixa os processos").
    """
    inicio = time.time()
    with ThreadPoolExecutor(max_workers=1) as uma_thread:
        resultado = uma_thread.submit(
            medir_um_dia,
            unidade["co_tipo"],
            unidade["parametros"],
            unidade["botoes"],
            date.fromisoformat(unidade["dia"]),
            com_regua=unidade["com_regua"],
        ).result()
    recursos_por_thread.liberar_de_threads_mortas()
    return {
        "chave": chave_da_unidade(unidade),
        **unidade,
        **resultado,
        "segundos": round(time.time() - inicio, 1),
    }


def _resultados(faltam: Sequence[Mapping[str, Any]], processos: int) -> Iterator[dict[str, Any]]:
    """As linhas do diario, na ordem em que as unidades terminam.

    ⚠️ **Com um processo so, roda aqui mesmo, sem pool** - e a regua mantem as
    threads dela. E o caminho dos testes, e o de quem quiser comparar com uma
    rodada antiga sem paralelismo.
    """
    if processos <= 1:
        for unidade in faltam:
            yield _medir_unidade(unidade)
        return
    # `imap_unordered` entrega cada resultado assim que ele fica pronto, e nao na
    # ordem do pedido: e o que deixa gravar no diario sem esperar a unidade mais
    # lenta. O `with` termina os processos no fim - ou no Ctrl+C.
    with multiprocessing.Pool(
        min(processos, len(faltam)), initializer=_preparar_processo
    ) as pool:
        yield from pool.imap_unordered(_medir_unidade, faltam)


def nome_do_relatorio(alvo: str) -> str:
    """O nome do arquivo do relatorio daquele alvo (`no-ar:x` vira `no-ar_x`)."""
    # Troca tudo o que nao e letra, numero, `-` ou `_` por `_`: o `:` do
    # `no-ar:<tipo>` nao e aceito em nome de arquivo no Windows.
    return f"relatorio_{re.sub(r'[^0-9A-Za-z_-]', '_', alvo)}.txt"


#: Os quatro mascotes, na ordem da escada (`job/regua.py`, `ESCADA_ALVO`). ⚠️
#: Escritos aqui, e nao importados: a regua e importada so dentro da medicao (ela
#: puxa os motores), e o relatorio tem de sair sem eles. O cadeado
#: `test_os_mascotes_do_relatorio_sao_os_da_escada` confere que sao os mesmos.
MASCOTES = ("cacau", "pita", "tex", "magno")


def adversario_da_linha(regua: str | None) -> str | None:
    """O adversario do dia, lido da linha da regua; `None` se nao der para ler.

    ⚠️ **A regua NAO mede o adversario do dia** (`regua.medir_candidato`: quem
    enfrenta nao se mede contra si). Entao a linha cita tres mascotes, e o que
    falta e o adversario. E isso que permite separar o resultado por adversario
    sem gravar nada a mais no diario, inclusive nas linhas antigas.
    """
    if not regua:
        return None
    # ⚠️ O gamão (T052 da spec 014) mede os três, inclusive o adversário, e a
    # linha dele diz contra quem foi: "(contra pita)".
    marcado = re.search(r"\(contra (\w+)\)", regua)
    if marcado and marcado.group(1) in MASCOTES:
        return marcado.group(1)
    # `\b` e a fronteira de palavra da regex: "pita" nao casa dentro de outra
    # palavra.
    citados = [m for m in MASCOTES if re.search(rf"\b{m}\b", regua)]
    faltam = [m for m in MASCOTES if m not in citados]
    return faltam[0] if len(faltam) == 1 else None


def por_adversario(resultados: Sequence[Mapping[str, Any]]) -> dict[str, tuple[int, int]]:
    """Por adversario do dia: (dias na escada, dias medidos).

    Dia sem candidato nao tem linha de regua, e por isso nao tem adversario:
    fica fora desta conta (no total ele continua contando como fora).
    """
    contas = {m: [0, 0] for m in MASCOTES}
    for resultado in resultados:
        adversario = adversario_da_linha(resultado.get("regua"))
        if adversario is None:
            continue
        contas[adversario][1] += 1
        if resultado.get("na_escada") is True:
            contas[adversario][0] += 1
    return {m: (dentro, total) for m, (dentro, total) in contas.items()}


def _texto_por_adversario(contas: Mapping[str, tuple[int, int]]) -> str:
    """`cacau 1/4 · pita 3/5 · tex 3/5 · magno 4/4`."""
    return " · ".join(f"{m} {dentro}/{total}" for m, (dentro, total) in contas.items())


def relatorio_da_rodada(
    unidades: Sequence[Mapping[str, Any]],
    feitas: Mapping[str, Mapping[str, Any]],
    *,
    alvo: str,
    nu_dias: int,
    do_dia: int,
    ignoradas: int,
) -> str:
    """O relatorio da rodada, montado do DIARIO (inclusive o que veio de antes).

    ⚠️ **"Na escada em X de N dias" e o numero que decide** (o criterio de
    promocao e uma proporcao dele: 2 de 3, 6 de 9, 12 de 18). Dia sem candidato
    conta como fora: na producao ele e um dia descoberto.
    """
    linhas: list[str] = [
        f"medir_variantes_do_editorial · alvo {alvo} · dias {do_dia} a {nu_dias}",
    ]
    if ignoradas:
        linhas.append(
            f"⚠️ {ignoradas} linha(s) do diario sao de outra versao do codigo e "
            "foram ignoradas (medidas de novo)."
        )

    # Agrupa as unidades por (tipo, variante), mantendo a ordem da grade.
    grupos: dict[tuple[str, int], list[Mapping[str, Any]]] = {}
    for unidade in unidades:
        grupos.setdefault((unidade["co_tipo"], unidade["nu_candidata"]), []).append(unidade)

    # Uma linha por variante para o QUADRO do fim: o total e o por adversario.
    quadro: list[str] = []
    tipo_anterior = None
    for (co_tipo, _), do_grupo in grupos.items():
        if co_tipo != tipo_anterior:
            receita, publicacao, em_avaliacao = _receita_e_publicacao(co_tipo)
            selo_do_tipo = " ⚠️ EM AVALIACAO, NAO PUBLICAVEL" if em_avaliacao else ""
            linhas += ["", "═" * 75, f"{co_tipo}  ({receita.co_jogo}){selo_do_tipo}", "═" * 75]
            tipo_anterior = co_tipo
        # Os dias em ordem de calendario: o diario os guarda na ordem em que
        # terminaram, que com varios processos e qualquer uma.
        resultados = sorted(
            (feitas[chave_da_unidade(u)] for u in do_grupo), key=lambda r: r["dia"]
        )
        linhas.append(
            _linha_da_variante(
                do_grupo[0]["parametros"],
                [r["candidatos"] for r in resultados],
                [n for r in resultados for n in r["lances_da_solucao"]],
                sum(r["segundos"] for r in resultados),
                _botoes_proprios(do_grupo[0]["botoes"], publicacao),
                gerador_mod.candidatos_por_dia(receita.co_jogo),
            )
        )
        if do_grupo[0]["com_regua"]:
            na_escada = sum(1 for r in resultados if r["na_escada"] is True)
            linhas.append(
                f"     NA ESCADA em {na_escada} de {len(resultados)} dias "
                f"(dias {do_dia} a {nu_dias}; dia sem candidato conta como fora)"
            )
            contas = por_adversario(resultados)
            linhas.append(f"     por adversario do dia: {_texto_por_adversario(contas)}")
            linhas += [r["regua"] for r in resultados if r["regua"] is not None]
            # ✅ quando passa no criterio de sempre, 2 de 3 dias (12 de 18, 24 de 36).
            passou = "✅" if 3 * na_escada >= 2 * len(resultados) else "  "
            # Sem a Cacau de adversario: o que sobraria se o tipo a excluisse
            # (`co_personagens`, como o "sem o meio"). ⚠️ E uma leitura dos MESMOS
            # dias, e nao uma medicao com a restricao: com ela, o rodizio de
            # adversarios mudaria de dia.
            sem_cacau = [contas[m] for m in MASCOTES if m != "cacau"]
            dentro_sem_cacau = sum(d for d, _ in sem_cacau)
            total_sem_cacau = sum(t for _, t in sem_cacau)
            quadro.append(
                f"  {passou} {json.dumps(dict(do_grupo[0]['parametros']), ensure_ascii=False):34}"
                f" {na_escada:>3}/{len(resultados):<3}  {_texto_por_adversario(contas)}"
                f"   sem a Cacau: {dentro_sem_cacau}/{total_sem_cacau}"
            )

    if quadro:
        linhas += [
            "",
            "═" * 75,
            "QUADRO: dias na escada por variante, e por adversario do dia",
            "  (✅ = 2 de 3 dias ou mais; o adversario e o mascote que a regua nao mede)",
            "═" * 75,
            *quadro,
        ]

    linhas += [
        "",
        "COMO LER ESTE RELATORIO",
        f"  O job pede {gerador_mod.CANDIDATOS_POR_DIA_PADRAO} candidatos por dia "
        f"(o xadrez, {gerador_mod.candidatos_por_dia('xadrez')}) e publica UM: o primeiro",
        "  que cai na escada dos mascotes. O numero que decide e o NA ESCADA",
        "  (quantos dias), e o do DIA MAIS FRACO diz se sobra candidato para escolher.",
        "  Os rotulos abaixo estao com 3; no xadrez, leia o numero dele no lugar.",
        "",
        "  ✅ FOLGA         3 de 3  sobra candidato; o job escolhe o mais bem calibrado",
        "  ⚠️ APERTADO      2 de 3  ja publica, com menos escolha",
        "  ⚠️ NO LIMITE     1 de 3  publica o unico que houver, calibrado ou nao",
        "  ⛔ SEM DESAFIO   0 de 3  a fila fica com um dia vazio, e a pessoa ve na tela",
    ]
    return "\n".join(linhas) + "\n"


def medir_retomavel(
    por_tipo: Sequence[tuple[str, Sequence["Candidata"]]],
    *,
    alvo: str,
    nu_dias: int,
    do_dia: int,
    com_regua: bool,
    processos: int,
    pasta: Path = PASTA_DAS_MEDICOES,
) -> int:
    """Mede o que falta no diario, em processos, e escreve o relatorio. Devolve 0.

    ⚠️ **Rodar o mesmo comando de novo e o "retomar"**: as unidades ja no diario
    (mesma chave, mesma impressao do codigo) sao puladas, e o relatorio sai do
    diario inteiro - inclusive do que foi medido antes do Ctrl+C.
    """
    pasta.mkdir(parents=True, exist_ok=True)
    diario = pasta / "diario.jsonl"
    relatorio = pasta / nome_do_relatorio(alvo)
    print(f"📄 diario:    {diario}")
    print(f"📄 relatorio: {relatorio}")

    versao = impressao_do_codigo()
    unidades = unidades_da_rodada(
        por_tipo, nu_dias=nu_dias, do_dia=do_dia, com_regua=com_regua, versao=versao
    )
    do_diario = ler_diario(diario)
    # Um dicionario chave → linha: se a mesma unidade aparecer duas vezes (duas
    # rodadas interrompidas no mesmo ponto), vale a ultima. ⚠️ A linha de outra
    # versao do codigo fica no dicionario, mas nunca e achada: a versao faz parte
    # da CHAVE (`chave_da_unidade`), e e ela, e so ela, que a invalida.
    feitas = {linha["chave"]: linha for linha in do_diario}
    # So para o aviso do relatorio.
    ignoradas = sum(1 for linha in do_diario if linha.get("versao") != versao)
    faltam = [u for u in unidades if chave_da_unidade(u) not in feitas]
    print(
        f"⏳ {len(unidades)} unidade(s) (variante x dia): {len(unidades) - len(faltam)} ja "
        f"no diario, {len(faltam)} a medir em {min(processos, max(1, len(faltam)))} "
        "processo(s). Ctrl+C a qualquer momento; o mesmo comando retoma.",
        flush=True,
    )

    if faltam:
        print("   ⚠️ a previsao aparece depois da primeira unidade medida", flush=True)
        inicio = time.time()
        with open(diario, "a", encoding="utf-8") as saida:
            for feitas_agora, linha in enumerate(_resultados(faltam, processos), start=1):
                # ⚠️ Gravada e descarregada NA HORA: e o que torna a rodada
                # retomavel se a janela fechar no meio.
                saida.write(json.dumps(linha, ensure_ascii=False) + "\n")
                saida.flush()
                feitas[linha["chave"]] = linha
                # A previsao pela VAZAO (unidades por segundo da rodada inteira),
                # e nao pelo tempo de uma unidade: com varios processos, cada
                # uma leva o tempo dela, mas elas terminam juntas.
                gasto = time.time() - inicio
                restantes = len(faltam) - feitas_agora
                print(
                    f"   [{feitas_agora}/{len(faltam)}] {linha['co_tipo']} "
                    f"{linha['parametros']} {linha['dia']} · {linha['segundos']:.0f}s · "
                    f"{quanto_falta(gasto)} gastos · faltam "
                    f"~{quanto_falta(gasto / feitas_agora * restantes)}",
                    flush=True,
                )

    texto = relatorio_da_rodada(
        unidades, feitas, alvo=alvo, nu_dias=nu_dias, do_dia=do_dia, ignoradas=ignoradas
    )
    relatorio.write_text(texto, encoding="utf-8")
    print()
    print(texto)
    print(f"📄 relatorio gravado em {relatorio}")
    return 0


def principal(argumentos: Sequence[str]) -> int:
    """Mede os tipos de um jogo, de um tipo so, ou todos. Devolve o codigo de saida."""
    so_botao_proprio = BANDEIRA_BOTAO_PROPRIO in argumentos
    com_regua = BANDEIRA_COM_REGUA in argumentos
    nu_dias = dias_pedidos(argumentos)
    if nu_dias is None:
        print(f"⛔ {PREFIXO_DOS_DIAS}N pede um inteiro maior que zero (ex.: --dias=9).")
        return 2
    do_dia = primeiro_dia_pedido(argumentos)
    # ⛔ Primeiro dia depois do ultimo e recusa, e nao rodada vazia: "mediu zero
    # dias" sairia com cara de resultado.
    if do_dia is None or do_dia > nu_dias:
        print(
            f"⛔ {PREFIXO_DO_PRIMEIRO_DIA}N pede um inteiro de 1 ate o {PREFIXO_DOS_DIAS} "
            f"({nu_dias}); ex.: --dias=18 --do-dia=10."
        )
        return 2
    processos = processos_pedidos(argumentos)
    if processos is None:
        print(f"⛔ {PREFIXO_DOS_PROCESSOS}N pede um inteiro maior que zero (ex.: --processos=8).")
        return 2
    posicionais = [a for a in argumentos if not a.startswith("-")]
    alvo = posicionais[0] if posicionais else "todos"

    tipos = tipos_do_alvo(alvo)
    pedido = alvo[len(PREFIXO_NO_AR_DE_UM_TIPO):] if alvo.startswith(PREFIXO_NO_AR_DE_UM_TIPO) else alvo
    if not tipos and no_ar_e_fora_do_rodizio(pedido):
        # O nome sem o prefixo: e o caminho das candidatas de ESTUDO, e o tipo
        # do Quatro no ar se mede pelo que esta publicado.
        print(
            f"⛔ {pedido} esta no ar: meca o que esta publicado com "
            f"`{PREFIXO_NO_AR_DE_UM_TIPO}{pedido}`."
        )
        return 2
    if not tipos:
        print(f"⛔ nada a medir para {alvo!r}.")
        print(
            "   Use um JOGO (pontinhos · damas · quatro), `todos`, `em-avaliacao`, um "
            "TIPO, ou o que esta PUBLICADO: `no-ar` · `no-ar-damas` · "
            "`no-ar-pontinhos` · `no-ar:<tipo>`:"
        )
        for co_tipo in A_MEDIR:
            print(f"     {co_tipo}")
        return 2

    if so_botao_proprio:
        print(
            f"⚠️ {BANDEIRA_BOTAO_PROPRIO}: medindo so as candidatas que mexem num "
            "botao de geracao (preparo ou teto). As demais ficam de fora."
        )

    inicio = time.time()
    tabela = {**A_MEDIR, **EM_AVALIACAO}

    # ⛔ **As candidatas sao escolhidas ANTES de medir, e nao durante.** Sem isto
    # nao ha denominador, e sem denominador nao ha previsao: o dono so saberia o
    # tamanho da rodada quando ela acabasse (16/09/2026).
    por_tipo: list[tuple[str, tuple]] = []
    for co_tipo in tipos:
        # ⛔ No alvo `no-ar` as candidatas **nao saem da tabela**: saem do
        # editorial, com os botoes de cada publicacao (ver `ALVO_NO_AR`).
        if e_alvo_no_ar(alvo):
            candidatas = candidatas_do_editorial(co_tipo)
        elif co_tipo in tipos_de_desafio_mod.RECEITAS_FORA_DO_AR:
            # ⚠️ Fora do ar: as variantes saem do `EDITORIAL_FORA_DO_AR` (T117).
            candidatas = candidatas_fora_do_ar(co_tipo)
        else:
            candidatas = tabela[co_tipo]
        if so_botao_proprio:
            candidatas = tuple(so_as_de_botao_proprio(candidatas))
        por_tipo.append((co_tipo, tuple(candidatas)))

    total_de_candidatas = sum(len(c) for _, c in por_tipo)

    # ⛔ Zero linhas com a bandeira ligada nao e "tudo certo": e a bandeira
    # aplicada a um alvo que nao tem nenhuma candidata de botao proprio, e sem
    # este aviso o relatorio sairia vazio e silencioso.
    if not total_de_candidatas:
        print()
        print(
            f"⛔ nenhuma candidata de {alvo!r} mexe num botao de geracao. "
            f"Rode sem {BANDEIRA_BOTAO_PROPRIO}."
        )
        return 2

    # ⚠️ **Com regua, a rodada e a retomavel** (§8zzzm): diario, processos e
    # relatorio em arquivo. Sem regua ela leva segundos ou poucos minutos, e
    # segue serial e so na tela, como sempre.
    if com_regua:
        return medir_retomavel(
            por_tipo,
            alvo=alvo,
            nu_dias=nu_dias,
            do_dia=do_dia,
            com_regua=com_regua,
            processos=processos,
        )

    print()
    print(
        f"⏳ {total_de_candidatas} candidata(s) em {len(por_tipo)} tipo(s), "
        f"dias {do_dia} a {nu_dias}"
    )
    # ⛔ **Nenhuma previsao de tempo antes da primeira medida.** O custo por
    # candidata varia de segundos a mais de dez minutos conforme o acervo, e
    # um numero inventado aqui seria pior que a ausencia dele: o dono
    # planejaria a janela em cima de um chute.
    print("   ⚠️ a previsao aparece depois da primeira candidata medida")

    ja_medidas = 0
    for co_tipo, candidatas in por_tipo:
        medir(co_tipo, candidatas, com_regua=com_regua, nu_dias=nu_dias, do_dia=do_dia)
        ja_medidas += len(candidatas)

        se_faltam = total_de_candidatas - ja_medidas
        if se_faltam:
            gasto = time.time() - inicio
            print()
            print(
                f"⏳ {ja_medidas}/{total_de_candidatas} candidatas · "
                f"{quanto_falta(gasto)} gastos · faltam "
                f"~{quanto_falta(gasto / ja_medidas * se_faltam)}",
                flush=True,
            )

    print()
    print(f"total: {time.time() - inicio:.0f}s")
    print()
    print("COMO LER ESTE RELATORIO")
    print("  O job pede 3 candidatos por dia e publica UM: o primeiro que cai na")
    print("  banda de dificuldade. O numero que decide e o do DIA MAIS FRACO —")
    print("  nao a media, que esconderia um dia zerado atras de dois bons.")
    print()
    print("  ✅ FOLGA         3 de 3  sobra candidato; o job escolhe o mais bem calibrado")
    print("  ⚠️ APERTADO      2 de 3  ja publica, com menos escolha")
    print("  ⚠️ NO LIMITE     1 de 3  publica o unico que houver, calibrado ou nao")
    print("  ⛔ SEM DESAFIO   0 de 3  a fila fica com um dia vazio, e a pessoa ve na tela")
    print()
    print(f"  ⚠️ E A AMOSTRA E DE {nu_dias} DIAS, NAO DO ANO. Em 2026-09-18 uma variante")
    print("     medida NO LIMITE deu ZERO na execucao real: 18 posicoes tentadas,")
    print("     18 recusadas, e a fila ficou com um dia descoberto.")
    return 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
