"""AS RECEITAS DE CADA TIPO DE DESAFIO (T034).

═══════════════════════════════════════════════════════════════════════════
TIPO x FORMA DE CHEGADA — E ISSO CONFUNDIU A SPEC POR SEMANAS
═══════════════════════════════════════════════════════════════════════════

**O tipo e a IDENTIDADE** do desafio: e ele que da a frase, o rodizio (para nao
cair o mesmo tipo dois dias seguidos) e o agrupamento na curadoria.

**A forma de chegada e COMO SE JULGA**, e ela e **uma so** — a conjuncao de
clausulas. Dez tipos diferentes usam hoje a mesma forma.

⚠️ Foi por confundir os dois que *"o lance unico"* e *"final da base"* pareceram,
por um tempo, nao ter forma propria: eles sao **tipos**, e a linha de chegada
deles e a comum.

Uma **receita** e o que liga um ao outro: dado o tipo e os parametros do dia, ela
monta o `js_chegada`, a chave de i18n do enunciado e os valores que entram na
frase.

═══════════════════════════════════════════════════════════════════════════
⛔ TIPO SEM RECEITA NAO E PUBLICAVEL — E E ASSIM QUE TEM DE SER
═══════════════════════════════════════════════════════════════════════════

E a regra 2 do contrato dos vetores, vista deste lado. Um tipo publicado sem
receita produziria um desafio cuja linha de chegada ninguem escreveu — e o
julgamento devolveria "nao cumpriu" para todo mundo, **sem erro nenhum**.

⚠️ E a receita nao basta sozinha: o gerador tambem exige **vetor de verificacao**
para o tipo (RF-DES-198). Duas portas, e as duas fecham a mesma falha silenciosa
por caminhos diferentes — a receita garante que existe regra, o vetor garante que
os dois lados a leem igual.

═══════════════════════════════════════════════════════════════════════════
⚠️ PARAMETRO NOVO E `INSERT`, NUNCA CODIGO (SC-027)
═══════════════════════════════════════════════════════════════════════════

Trocar `4` por `6` caixas no mesmo tipo **nao toca `.arb`, nao toca codigo e nao
muda `co_versao_minima`**. E por isso que os numeros sao argumento da receita, e
nao literais espalhados por ela.

O que **ainda exige versao nova do aplicativo** e a chave `.arb` do enunciado: uma
chave desconhecida cai na tela de atualizar. Por isso a chave e parte da receita —
acrescentar um tipo e, por definicao, acrescentar texto.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from . import figuras_quatro as figuras_quatro_mod

#: A versao do formato de `js_chegada` que as receitas emitem.
VERSAO_CHEGADA = 1


class TipoSemReceita(ValueError):
    """O tipo nao tem receita — e por isso nao e publicavel.

    ⚠️ Falha alto de proposito. A alternativa (devolver uma chegada vazia) daria
    um desafio que ninguem consegue cumprir, e o log ficaria limpo.
    """


@dataclass(frozen=True, slots=True)
class Receita:
    """Como um tipo vira desafio.

    Atributos:
        nu_tipo_desafio: o numero da dimensao `tb901_tipo_desafio`.
        co_tipo_desafio: o codigo, para leitura humana e para os vetores.
        co_jogo: de que jogo este tipo e.
        co_chave_objetivo: a chave de i18n do enunciado. ⛔ **Nunca a frase**: ela
            viajaria num idioma so.
        montar: `(parametros) -> js_chegada`.
        valores_da_frase: `(parametros, personagem) -> js_objetivo`, os valores
            que entram nos espacos da frase.
        moldes: posicoes de partida de onde este tipo costuma sair. Vazio quer
            dizer "gere a partir do inicio do jogo".

    ⚠️ **Por que MOLDES existem, e a medida que os justifica.** O gerador ingenuo
    parte do tabuleiro vazio (ou da posicao inicial) e joga lances aleatorios ate
    chegar a algo interessante. Isso funciona no Pontinhos, e ⛔ **nao funciona
    nas damas**: medido em 09/09/2026, tres tentativas de gerar *"coroe uma dama
    em 6 lances"* a partir de 40 lances aleatorios deram **zero** candidatos em
    35 segundos — coroar exige atravessar o tabuleiro, e uma abertura aleatoria
    quase nunca deixa uma peca perto da oitava fileira com caminho livre.

    Um molde e uma posicao **de onde o objetivo e alcancavel**, escrita a mao e
    validada pelo motor. O gerador sorteia um molde e o **varia** com poucos
    lances legais antes de procurar a solucao — e e a variacao que impede a fila
    de repetir a mesma posicao todo dia.

    ⚠️ Molde **nao e** o desafio pronto: se a variacao destruir o objetivo, o
    gerador simplesmente nao acha solucao e tenta outra. O molde e ponto de
    partida, nunca garantia.
    """

    nu_tipo_desafio: int
    co_tipo_desafio: str
    co_jogo: str
    co_chave_objetivo: str
    montar: Callable[[Mapping[str, Any]], dict[str, Any]]
    valores_da_frase: Callable[[Mapping[str, Any], str], dict[str, Any]]
    moldes: tuple[str, ...] = ()


def _medida(chave: str, comparador: str, valor: Any) -> dict[str, Any]:
    """Uma clausula de medida, no formato que o avaliador le."""
    return {
        "tipo": "medida",
        "chave": chave,
        "comparador": comparador,
        "valor": valor,
    }


# ═══════════════════════════════════════════════════════════════════════════
# As receitas
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Sao quatro, e nao dez, e isso esta declarado.** As outras seis entram
# quando tiverem receita E vetor — nesta ordem, e nunca uma sem a outra.

RECEITAS: dict[str, Receita] = {
    "pontinhos_fechar_caixas": Receita(
        nu_tipo_desafio=1,
        co_tipo_desafio="pontinhos_fechar_caixas",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoFecharCaixasEmTurnos",
        # "Feche N caixas em T turnos": a janela e de TURNOS, e nao de lances,
        # porque quem fecha caixa joga de novo — quatro caixas em quatro lances
        # seguidos sao um turno so.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "turnos_do_jogador", "n": p["turnos"]},
            "clausulas": [_medida("caixas_fechadas", "maior_ou_igual", p["caixas"])],
        },
        valores_da_frase=lambda p, personagem: {
            "caixas": p["caixas"],
            "turnos": p["turnos"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "pontinhos_cadeia_longa": Receita(
        nu_tipo_desafio=22,
        co_tipo_desafio="pontinhos_cadeia_longa",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoCadeiaLonga",
        # ── ⚠️ A IDEIA E DO DONO, 12/09/2026 ────────────────────────────────
        #
        # > *"Deixa o usuario conectar tracos de tal forma que consiga montar uma
        # > cadeia extremamente longa, e depois captura-la, ao inves do
        # > adversario. Ao inves de quebrar o tabuleiro em varias cadeias
        # > pequenas, formar cadeias longas."*
        #
        # A frase: *"Capture N ou mais caixas em sequencia"*, com N grande.
        #
        # ── ⛔ POR QUE NAO E O TIPO 13, QUE PARECE O MESMO ──────────────────
        #
        # `pontinhos_escada_em_um_turno` usa `turnos_do_jogador n=1` com
        # `caixas_fechadas`, e um turno **e** uma corrida de lances seguidos —
        # entao ele parece medir a mesma coisa. ⚠️ **Mas a janela e o PRIMEIRO
        # turno**, e este desafio precisa dos turnos anteriores: e neles que a
        # pessoa constroi a cadeia. Com `n=1` o desafio seria *"ja chegue
        # capturando"*, que e o oposto do que o dono descreveu.
        #
        # Por isso a janela aqui e a **partida** e a medida e outra: a pergunta
        # e *"em ALGUM momento voce capturou N seguidas?"*.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("maior_cadeia_capturada", "maior_ou_igual", p["caixas"])
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "caixas": p["caixas"],
            "personagem": personagem,
        },
    ),
    "pontinhos_chegar_ao_placar": Receita(
        nu_tipo_desafio=4,
        co_tipo_desafio="pontinhos_chegar_ao_placar",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoChegarAoPlacar",
        # Sem limite de turnos: o que importa e o placar no fim.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [_medida("caixas_fechadas", "maior_ou_igual", p["caixas"])],
        },
        valores_da_frase=lambda p, personagem: {
            "caixas": p["caixas"],
            "personagem": personagem,
        },
    ),
    "damas_coroar": Receita(
        nu_tipo_desafio=6,
        co_tipo_desafio="damas_coroar",
        co_jogo="damas",
        co_chave_objetivo="desafioObjetivoCoroarEmLances",
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "lances_do_jogador", "n": p["lances"]},
            "clausulas": [_medida("damas_coroadas", "maior_ou_igual", p["damas"])],
        },
        valores_da_frase=lambda p, personagem: {
            "damas": p["damas"],
            "lances": p["lances"],
            "personagem": personagem,
        },
        # Finais em que uma branca esta a algumas fileiras da oitava, com o
        # tabuleiro ainda CHEIO — pretas suficientes para atrapalhar o caminho, e
        # nao so para a partida nao acabar antes.
        #
        # ⛔ **O ACERVO INTEIRO FOI TROCADO em 16/09/2026**, e desta vez a troca
        # e uma reprovacao, nao um acrescimo. Os 515 moldes anteriores (3
        # desenhados a mao, 327 sinteticos de `scripts/cacar_moldes_damas.py` e
        # 185 pescados do `prd` em 12/09) sairam inteiros; quem os quiser de
        # volta os encontra no Git e em `docs/DECISOES-do-dono.md` §8k-13.
        #
        # ⚠️ **O motivo, do dono, olhando o desafio publicado de 17/09:**
        #
        # > *"Ele e extremamente facil. Ele e simplesmente empurrar as 2 pecas
        # > azuis para frente. Nao ha desafio algum nisso. Nao ha barreiras de
        # > pecas."*
        #
        # ⛔ **E a causa era estrutural, nao o azar do dia:** nos 515 moldes,
        # **82% (422) tinham a pedra mais adiantada a 1 ou 2 fileiras** da
        # coroacao, e o material medio era **7,3** — tabuleiro quase vazio.
        # ⚠️ O editorial chamava a variante de duas damas de *dura*, e estava
        # certo sobre a ESCASSEZ (poucos moldes comportam duas coroacoes na
        # janela) — so que os moldes que comportam sao justamente os vazios.
        # Escassez e facilidade eram a mesma coisa, e ninguem leu o rotulo assim.
        #
        # ⛔ **O criterio que separa e a DISTANCIA, e ele foi MEDIDO** (§8k-13):
        # *"a solucao exige captura"* nao separa nada — em 80 moldes, 80% dos de
        # 3-6 pecas ja exigem captura, contra 75% dos de 14+. ⚠️ Nas brasileiras a
        # captura e **obrigatoria**, entao ela diz *"fui forcado a comer no
        # caminho"* muito mais vezes que *"precisei comer para chegar"*.
        # ✅ Ja a distancia traz as duas coisas que o dono pediu de uma vez: peca
        # menos adiantada e tabuleiro mais cheio andam juntos.
        #
        # ── ✅ O ACERVO DE HOJE: 307 moldes, repescados com o TETO DE 26 ─────
        #
        # ⛔ **O acervo foi trocado DE NOVO em 17/09/2026, e desta vez o que
        # mudou nao foi a dificuldade: foi o COMPRIMENTO.** A troca de 16/09
        # consertou o tabuleiro vazio (material 7,3 → 16,1), e o proprio
        # comentario dela declarava a pendencia que sobrava: *"trocar o acervo
        # consertou a DIFICULDADE e nao o COMPRIMENTO"*, com 42% dos moldes ainda
        # acabando em dois lances.
        #
        # ⛔ **A causa era o TETO DA PENEIRA, e nao o jogo.** A pescaria de 16/09
        # usou o teto de 12 meios-lances que o editorial tinha entao, entao toda
        # posicao que demorasse mais que isso saiu com `nao_cumpriu_no_teto` — e
        # nenhum molde passava de 11 porque **12 era a parede**. A repescagem com
        # `--teto 26` derrubou a parede, e a distribuicao mudou de forma:
        #
        #     antes (teto 12):  3 a 11 meios-lances, 42% terminando em 2 lances
        #     agora (teto 26):  9 a 25 meios-lances, com o piso ja aplicado
        #
        # O funil da pescaria de 17/09 (as duas fases, ~26 h no total):
        #
        #     4.881  posicoes reais com 12+ pecas (as mesmas do `prd` + `des`)
        #       834  passaram a peneira em ao menos um alvo
        #       449  serviram a tres ou mais modalidades em "coroar 1 dama"
        #       341  com solucao a partir do piso de 9 meios-lances
        #       311  depois de tirar as 30 que outros tipos ja usam
        #       307  depois de tirar 4 que entregavam o objetivo no 1o lance
        #
        # ⚠️ **Os tres alvos foram pescados na MESMA fita**, porque a fita e uma
        # so e a medicao custa o mesmo: coroar 1 dama rendeu 449 moldes, coroar 2
        # rendeu 62 e coroar 3 rendeu **2**. ⛔ So o de uma dama entra: a variante
        # de duas damas foi aposentada pelo dono em 16/09 (ver `job/editorial.py`)
        # e dois moldes nao sustentam variante nenhuma.
        #
        # Distancia ate o objetivo nos 307 — ⚠️ em MEIOS-lances (a fita conta os
        # dois lados), que e a unidade que o pescador imprime:
        #
        #      9 meios: 21    13 meios: 14    17 meios: 18    21 meios:  6
        #     10 meios: 30    14 meios: 33    18 meios: 33    22 meios: 16
        #     11 meios: 16    15 meios: 15    19 meios: 15    23 meios:  2
        #     12 meios: 33    16 meios: 27    20 meios: 22    24 meios:  4
        #                                                     25 meios:  2
        #
        # ⛔ **Em lances do JOGADOR, que e o que a pessoa joga**, isso da:
        #
        #      5 lances: 51     8 lances: 42    11 lances: 22
        #      6 lances: 49     9 lances: 51    12 lances:  6
        #      7 lances: 47    10 lances: 37    13 lances:  2
        #
        # ⚠️ **Nenhum molde abaixo de 9 meios-lances entra na lista, e e de
        # proposito.** A pescaria achou 108 deles; eles nunca seriam publicados
        # com o piso de hoje, e mante-los faria o desafio de dez segundos voltar
        # sozinho no dia em que alguem desligasse o piso. ⚠️ Eles nao se perdem:
        # estao no diario `pescaria_coroar_123_teto26_novo.jsonl`, com a distancia
        # medida, e voltam com uma releitura — nao com uma repescagem.
        #
        # ⛔ **E A JANELA DA FRASE PRECISA ACOMPANHAR.** Com `lances: 6` a janela
        # e de 11 meios-lances, e **236 dos 307 moldes nunca sairiam** — a parede
        # do teto teria virado a parede da janela. E por isso que a escolha do
        # `p` (T049-p) entra junto com este acervo, e nao depois.
        #
        # ⚠️ **30 FENs sairam por ja estarem em outro tipo** (13 no
        # `damas_sacrificio`, e as demais nos outros dois). ⛔ Nao e erro de
        # colagem: desde 12/09 todos os acervos de damas sao pescados da **mesma**
        # base de posicoes reais, e uma posicao humana comporta perfeitamente
        # coroar uma pedra **e** sacrificar outra. O que a regra guarda e que
        # ninguem receba **o mesmo tabuleiro** em dois desafios diferentes.
        # ⚠️ Quem cede e o coroar, que e o acervo mais novo.
        #
        # ✅ **Material medio 14,7** (min 12, max 24), na mesma faixa dos outros
        # tres tipos de damas (17,0 · 18,9 · 15,2) e longe dos 7,3 do acervo que o
        # dono reprovou.
        #
        # ⚠️ **178 dos 307 servem as quatro modalidades**; os outros 129 servem a
        # tres. O molde e publicado e resolvido em brasileira de qualquer forma —
        # as modalidades sao o teste de robustez, nao o destino.
        #
        # ⛔ **Nenhum molde entrega o objetivo no primeiro lance** — e desta vez
        # quatro tentaram entrar. A medicao sozinha nao pega isso: **o Sagaz joga
        # a PARTIDA, e nao o DESAFIO**, entao coroar de cara costuma ser mau lance
        # e ele coroa mais tarde. ⚠️ A fita anota um numero **alto**, e o molde
        # trivial se disfarca de molde longo. Um deles media 18 meios-lances e
        # cumpria no lance 1 nas quatro modalidades.
        #
        # ⛔ **A peneira desta pescaria NAO fazia essa pergunta, e por isso os
        # quatro chegaram ate aqui.** O modo de varios alvos
        # (`_peneirar_varios`) nasceu em 16/09 sem ela; a irma de um alvo so
        # sempre a teve. O funil acima e a prova: **nenhuma** linha de
        # `objetivo_no_lance_1_em_*`, contra 59 na pescaria anterior. ✅ Os dois
        # lados foram consertados no mesmo dia — a peneira do script passou a
        # perguntar, e quem pegou os quatro foi o cadeado
        # `tests/unitarios/test_moldes_de_damas.py`, que e a rede embaixo dela.
        #
        # ⚠️ **Como refazer** (o diario permite interromper e retomar, e rerodar
        # com `--bloco` reimprime a lista sem remedir nada):
        #
        #     .venv\Scripts\python -u scripts\pescar_moldes_de_partidas.py ^
        #         fens_damas_prd_e_des.json --tipo damas_coroar ^
        #         --parametros "[{'damas': 1, 'lances': 13}]" ^
        #         --teto 26 --minimo-pecas 12 --embaralhar --processos 14 ^
        #         --diario pescaria_coroar_123_teto26_novo.jsonl --bloco
        #
        # ⚠️ **Sem `--minimo-fileiras` nem `--alcancavel`, ao contrario de 16/09.**
        # Os dois eram uma *proxy* de comprimento: "a pedra esta longe da oitava"
        # tentava adivinhar "a solucao e longa". ⛔ Com o teto de 26 a distancia e
        # **medida** em vez de estimada, e o piso corta pelo numero certo — a
        # proxy so descartaria molde bom por um motivo que ela nao sabe medir.
        #
        # ⚠️ **E a proxy escondia um defeito enquanto isso:** ela tambem barrava,
        # de lado, os moldes que coroavam de cara — a pedra a tres fileiras nao
        # coroa num lance. Sem ela, o buraco da peneira apareceu (os quatro
        # triviais acima). ⓘ Um filtro que acerta pelo motivo errado e o pior
        # tipo de rede: ele cala o defeito em vez de corrigi-lo.
        #
        # O comentario de cada linha e `modalidades validas/4 · distancia media em
        # meios-lances`.
        moldes=(
            "W:W28,29,30,31,32:B1,4,5,8,12,18,20",   # 4/4 · 25.0 meios-lances
            "W:W14,18,19,23,25,29:B1,2,3,5,8,9",   # 4/4 · 22.5 meios-lances
            "W:W5,11,17,21,24,25,29,32:B1,2,3,4,18",   # 4/4 · 22.0 meios-lances
            "W:W20,21,22,23,24,28,29,31,32:B1,2,3,4,11,12,13",   # 4/4 · 22.0 meios-lances
            "W:W13,19,21,22,23,25,28,29,30,31,32:B2,4,5,6,8,11,12,20",   # 4/4 · 21.5 meios-lances
            "W:W19,20,21,24,26,27,28,29,31,32:B1,2,3,4,5,12,18",   # 4/4 · 21.5 meios-lances
            "W:W9,19,20,21,22,27,28,29,30:B1,4,8,10,11,12,13",   # 4/4 · 21.5 meios-lances
            "W:W12,21,24,25,29,31,32:B1,2,3,4,10,15,22",   # 4/4 · 21.0 meios-lances
            "W:W13,20,27,28,29,30,31,32:B4,5,8,11,12,15,16,18",   # 4/4 · 21.0 meios-lances
            "W:W20,21,22,23,30,31,32:B2,4,5,8,11,13,15,16",   # 4/4 · 21.0 meios-lances
            "W:W18,19,22,23,25,29,32:B2,4,8,10,11,12,13",   # 4/4 · 20.5 meios-lances
            "W:W5,12,20,24,29,30,31:B1,3,4,11,14,22,K23",   # 4/4 · 20.5 meios-lances
            "W:W21,22,29,30,31,32:B2,4,10,12,13,19,23",   # 4/4 · 20.5 meios-lances
            "W:WK10,11,15,20,21,24,28,29:B1,2,4,9,13,16,K18",   # 4/4 · 20.0 meios-lances
            "W:W20,21,26,27,28,29:B4,12,14,15,17,18",   # 4/4 · 20.0 meios-lances
            "W:W11,15,18,20,24,27,29,30,31,32:B1,2,3,4,8,9",   # 4/4 · 19.5 meios-lances
            "W:W17,19,21,22,23,27:B3,4,6,9,11,12,20",   # 4/4 · 19.5 meios-lances
            "W:W12,17,20,21,22,23,25,28,29:B1,2,3,4,8,9,11,18",   # 4/4 · 19.5 meios-lances
            "W:W12,20,21,22,23,26,27,28,31:B3,4,8,10,11,13,14,17",   # 4/4 · 19.5 meios-lances
            "W:W12,21,22,24,25,29,30,32:B1,2,3,4,13,14",   # 4/4 · 19.5 meios-lances
            "W:W13,21,22,23,25,27,29,30,31,32:B1,2,3,4,7,8,12,14",   # 4/4 · 19.5 meios-lances
            "W:W22,23,24,28,30,32:B1,3,4,11,13,15,16",   # 4/4 · 19.0 meios-lances
            "W:W11,12,21,24,29,31,32:B1,2,3,4,14",   # 4/4 · 19.0 meios-lances
            "W:W19,20,21,22,23,29,30:B2,3,4,5,12,14",   # 4/4 · 19.0 meios-lances
            "W:W18,22,24,25,29,30,31,32:B4,5,8,10,11,12,13,16,21",   # 4/4 · 19.0 meios-lances
            "W:W17,20,21,25,26,29,31:B1,2,3,4,9,10,18,19",   # 4/4 · 18.5 meios-lances
            "W:W17,19,21,22,25,29,30,32:B2,3,4,6,9,10,12",   # 4/4 · 18.5 meios-lances
            "W:W20,21,22,23,24,25,27,29:B4,5,6,9,11,13,15",   # 4/4 · 18.5 meios-lances
            "W:WK2,13,17,20,21,24,25,26,27,28,30:B3,4,5,7,10,12,15,16,19",   # 4/4 · 18.5 meios-lances
            "W:W11,12,21,24,26,29,32:B1,2,3,4,18",   # 4/4 · 18.5 meios-lances
            "W:W10,13,14,22,25,28,29:B1,2,3,5,18,19,20,K27",   # 4/4 · 18.5 meios-lances
            "W:W17,18,25,27,29,31:B2,3,4,5,9,19",   # 4/4 · 18.5 meios-lances
            "W:W12,13,15,17,18,21,22,29:B1,2,3,4,6,9,K32",   # 4/4 · 18.0 meios-lances
            "W:W20,24,25,26,29,30,31:B1,3,4,12,13,14,21,22",   # 4/4 · 18.0 meios-lances
            "W:W21,22,24,25,26,27,29,30,31:B1,3,4,9,11,12,13,14",   # 4/4 · 18.0 meios-lances
            "W:W17,19,21,23,26,27:B3,4,5,6,11,12,20",   # 4/4 · 17.5 meios-lances
            "W:W13,20,23,24,28,29,30,31:B2,5,6,9,11,12,16",   # 4/4 · 17.5 meios-lances
            "W:W13,21,23,24,25,27,29,30:B5,6,7,8,9,15",   # 4/4 · 17.5 meios-lances
            "W:W12,16,20,21,24,25,26,28,29,30:B1,2,3,4,9,13",   # 4/4 · 17.5 meios-lances
            "W:W15,19,21,22,23,26,27,29,30,31:B2,3,4,5,12,13,14,16,20",   # 4/4 · 17.5 meios-lances
            "W:W11,21,22,23,24,28,29,31:B1,2,4,9,13,14,15",   # 4/4 · 17.5 meios-lances
            "W:W9,11,21,24,27,29,32:B2,3,4,5,12",   # 4/4 · 17.5 meios-lances
            "W:W13,17,18,23,24,26,27,28,30,31,32:B1,2,4,6,7,8,9,10,12,20,21",   # 4/4 · 17.0 meios-lances
            "W:W13,19,20,21,22,29,31:B3,4,5,10,11",   # 4/4 · 17.0 meios-lances
            "W:W12,20,21,22,25,29,30,32:B2,3,4,5,13,14",   # 4/4 · 17.0 meios-lances
            "W:W5,20,24,25,29,31,32:B1,2,3,4,10,22",   # 4/4 · 17.0 meios-lances
            "W:WK6,13,15,17,28,30,31,32:B4,5,8,11,19,20,23",   # 4/4 · 17.0 meios-lances
            "W:W15,19,20,27,29,30,31:B4,8,11,12,13,14,21",   # 4/4 · 16.5 meios-lances
            "W:W11,12,13,21,22,27,29,31:B2,3,4,5,15,24",   # 4/4 · 16.5 meios-lances
            "W:W5,18,20,24,29,31,32:B1,3,4,6,10",   # 4/4 · 16.5 meios-lances
            "W:W11,14,19,21,25,29,30,32:B1,2,3,4,6,13,28",   # 4/4 · 16.5 meios-lances
            "W:W10,17,18,20,26,30,31,32:B1,2,8,12,13",   # 4/4 · 16.5 meios-lances
            "W:W14,17,19,22,23,24,27,29,30,31,32:B1,4,5,7,9,10,11,12,13,16,20",   # 4/4 · 16.0 meios-lances
            "W:WK1,24,27,29,30,31,32:B8,11,12,15,16,18,20,21",   # 4/4 · 16.0 meios-lances
            "W:W5,12,14,20,21,22,24,25,29:B1,3,4,8,11,15",   # 4/4 · 16.0 meios-lances
            "W:WK2,20,24,28,30,31:B4,5,8,11,15,19,K23",   # 4/4 · 16.0 meios-lances
            "W:W11,12,20,21,26,29,32:B2,3,4,5,18",   # 4/4 · 16.0 meios-lances
            "W:W13,16,19,20,21,29,30:B1,4,5,6,7,12,25",   # 4/4 · 15.5 meios-lances
            "W:W15,16,18,19,21,29:B5,6,7,8,12,13",   # 4/4 · 15.5 meios-lances
            "W:W12,17,20,21,23,24,25,29:B2,4,5,7,10,11",   # 4/4 · 15.5 meios-lances
            "W:W12,13,15,17,21,22,25:B1,2,3,4,6,9,K14",   # 4/4 · 15.5 meios-lances
            "W:W15,19,21,23,26,27,29,30,31:B2,3,4,5,12,14,16,20,22",   # 4/4 · 15.5 meios-lances
            "W:W12,16,20,21,22,24,25,28,29,30:B1,2,3,4,13,14",   # 4/4 · 15.5 meios-lances
            "W:W13,19,20,21,25,26,27,29:B3,4,5,8,12,18",   # 4/4 · 15.5 meios-lances
            "W:W12,20,21,26,27,28,31:B1,4,13,14,17",   # 4/4 · 15.5 meios-lances
            "W:W13,19,20,21,25,27,29,31:B3,4,5,8,12,14",   # 4/4 · 15.5 meios-lances
            "W:WK10,11,12,15,20,21,25,28:B1,2,4,9,13,19,K23",   # 4/4 · 15.5 meios-lances
            "W:W18,K19,21,22,28,29,30,31:B4,7,8,12,20",   # 4/4 · 15.0 meios-lances
            "W:W9,11,19,21,23,28,29:B2,4,5,8,14",   # 4/4 · 15.0 meios-lances
            "W:WK6,13,14,28,30,31,32:B4,5,8,18,19,20,23",   # 4/4 · 15.0 meios-lances
            "W:W13,17,20,22,28,29,30,31:B2,4,5,6,9,11,16",   # 4/4 · 15.0 meios-lances
            "W:W11,13,17,21,25,28,29,30,32:B1,2,3,4,9",   # 4/4 · 15.0 meios-lances
            "W:W12,16,20,21,22,26,27,28,31:B3,4,8,10,13,14,17,18",   # 4/4 · 15.0 meios-lances
            "W:W20,21,25,26,27,28:B4,14,15,16,17,18",   # 4/4 · 15.0 meios-lances
            "W:W12,16,19,21,25,27,28,29,30,31:B3,4,5,6,10,14",   # 4/4 · 15.0 meios-lances
            "W:W13,21,22,24,25,27,29:B5,6,7,8,23",   # 4/4 · 15.0 meios-lances
            "W:W12,19,21,24,27,28,29,31:B3,4,8,10,14,20",   # 4/4 · 15.0 meios-lances
            "W:W9,20,25,28,30,31:B5,8,15,18,19,23",   # 4/4 · 14.5 meios-lances
            "W:W11,21,22,24,25,27,29:B4,5,9,13,14,20",   # 4/4 · 14.5 meios-lances
            "W:W15,18,20,21,24,29:B3,4,5,6,12,13",   # 4/4 · 14.5 meios-lances
            "W:W19,21,22,23,24,25,28,29,31,32:B1,2,4,9,10,11,12,13,14,16",   # 4/4 · 14.5 meios-lances
            "W:W11,12,17,21,25,29,31,32:B2,3,4,5,6,19",   # 4/4 · 14.5 meios-lances
            "W:W11,15,20,21,28,29,30,32:B1,2,4,5,12,K22",   # 4/4 · 14.5 meios-lances
            "W:W13,21,22,23,24,29,30:B10,11,12,14,15,16",   # 4/4 · 14.5 meios-lances
            "W:W24,27,29,30,31,32:B8,11,12,18,20,21,23",   # 4/4 · 14.5 meios-lances
            "W:W11,21,22,23,26,28,29,30:B1,2,4,6,10,12,18",   # 4/4 · 14.0 meios-lances
            "W:W13,19,20,21,23,25,27,29:B3,4,5,11,12,18",   # 4/4 · 14.0 meios-lances
            "W:W19,20,22,23,25,27,29,32:B2,4,10,11,12,13,14,16",   # 4/4 · 14.0 meios-lances
            "W:W19,21,24,27,28,29,30:B2,4,8,11,12,14,18",   # 4/4 · 14.0 meios-lances
            "W:W11,12,20,21,25,26,32:B2,3,4,9,18",   # 4/4 · 14.0 meios-lances
            "W:W6,12,16,20,21,26,27,28,31:B3,4,11,13,14,17",   # 4/4 · 14.0 meios-lances
            "W:W13,14,28,30,31,32:B4,5,8,18,23,27",   # 4/4 · 14.0 meios-lances
            "W:W17,18,19,20,26,27,28,29,30,31,32:B2,3,4,8,9,10,11,12",   # 4/4 · 13.5 meios-lances
            "W:W17,20,21,22,24,26,27,28,29,30:B1,2,5,6,8,10,11,12,16",   # 4/4 · 13.5 meios-lances
            "W:W13,18,19,20,25,26,27,28,30,31,32:B4,6,7,8,9,10,11,12",   # 4/4 · 13.5 meios-lances
            "W:W5,12,17,20,21,22,24,25,29:B1,3,4,7,8,15",   # 4/4 · 13.5 meios-lances
            "W:W14,17,21,22,25,28,29,30,31,32:B4,5,11,12,19,20",   # 4/4 · 13.5 meios-lances
            "W:W19,20,21,22,23,24,26,28,32:B2,4,7,8,10,11,12,14,17",   # 4/4 · 13.5 meios-lances
            "W:W14,17,27,28,29,30,32:B4,5,11,12,15,20",   # 4/4 · 13.5 meios-lances
            "W:W11,15,21,23,24,26,28,29,30,31,32:B1,3,4,5,12",   # 4/4 · 13.0 meios-lances
            "W:W13,20,23,24,26,28,29,30:B5,6,7,9,11,12,16",   # 4/4 · 13.0 meios-lances
            "W:WK3,5,11,16,21,24,25,28,29,30:B1,2,4,18,23",   # 4/4 · 13.0 meios-lances
            "W:W17,18,21,22,23,25,26,27,31,32:B1,4,5,8,10,11,28",   # 4/4 · 13.0 meios-lances
            "W:W11,13,19,20,21,22,30:B1,4,6,9,10,12",   # 4/4 · 13.0 meios-lances
            "W:W14,18,21,22,23,24,26,27,28,29,30,32:B1,3,4,5,6,7,9,11,12,13,15,20",   # 4/4 · 13.0 meios-lances
            "W:W21,24,25,26,28,32:B4,11,14,15,19,23",   # 4/4 · 13.0 meios-lances
            "W:W13,19,21,22,25,29,30,32:B2,3,4,6,9,12,14",   # 4/4 · 13.0 meios-lances
            "W:W11,13,19,20,21,22,25:B1,4,6,10,12,14",   # 4/4 · 13.0 meios-lances
            "W:W11,19,21,25,29,31:B4,5,6,9,12,17,18",   # 4/4 · 13.0 meios-lances
            "W:W11,17,21,25,28,29,30,32:B2,3,4,10",   # 4/4 · 13.0 meios-lances
            "W:W10,14,20,21,23,29,31:B1,2,3,4,11,16",   # 4/4 · 12.5 meios-lances
            "W:W17,18,21,22,23,25,26,31,32:B1,4,5,8,10,11,19",   # 4/4 · 12.5 meios-lances
            "W:W9,20,21,22,23,28,29:B1,4,7,11,15",   # 4/4 · 12.5 meios-lances
            "W:W11,12,17,21,25,27,29,31:B2,3,4,5,10,19",   # 4/4 · 12.5 meios-lances
            "W:W10,17,19,20,25,26,29,30,31,32:B1,2,3,9,11,12",   # 4/4 · 12.5 meios-lances
            "W:W14,17,19,21,22,23:B3,8,10,11,12,13,20",   # 4/4 · 12.5 meios-lances
            "W:W16,19,22,27,29,30,32:B2,4,5,14,21",   # 4/4 · 12.5 meios-lances
            "W:W15,18,23,27,28,29:B1,3,4,12,17,20",   # 4/4 · 12.0 meios-lances
            "W:W11,12,16,21,22,27,28:B2,3,4,10,14,19",   # 4/4 · 12.0 meios-lances
            "W:W9,17,20,22,23,28,29:B1,7,8,11,15",   # 4/4 · 12.0 meios-lances
            "W:W18,22,23,28,29,30,31,32:B4,6,8,10,11,12,13,16,21",   # 4/4 · 12.0 meios-lances
            "W:WK6,11,17,19,25,26,29,32:B2,4,5,13",   # 4/4 · 12.0 meios-lances
            "W:W11,14,19,27,29,30,32:B2,4,13,18,21",   # 4/4 · 12.0 meios-lances
            "W:W20,23,25,27,29,30:B2,4,5,8,18,21",   # 4/4 · 12.0 meios-lances
            "W:W13,17,21,22,25,28,29,30,31,32:B4,11,12,20,23",   # 4/4 · 12.0 meios-lances
            "W:W20,26,28,29:B1,4,5,9,13,17,18,19",   # 4/4 · 11.5 meios-lances
            "W:W5,11,16,K17,20,21,25,28,29,30:B1,2,4,18,K31",   # 4/4 · 11.5 meios-lances
            "W:W17,20,21,22,23,24,26,27,28,29,30:B1,2,5,8,9,10,11,12,13,16",   # 4/4 · 11.5 meios-lances
            "W:W10,20,24,25,26,29,30:B3,4,5,12,17,21",   # 4/4 · 11.5 meios-lances
            "W:W13,19,20,21,23,24,26,28,32:B2,4,7,8,10,11,12,18",   # 4/4 · 11.5 meios-lances
            "W:W10,27,28,29,30,31,32:B3,4,5,8,12,18,23",   # 4/4 · 11.5 meios-lances
            "W:W10,18,20,21,25,29,32:B2,3,11,12,13",   # 4/4 · 11.5 meios-lances
            "W:W13,20,21,22,23,29,30:B10,11,12,14,16,19",   # 4/4 · 11.5 meios-lances
            "W:W17,18,19,20,22,28,29:B4,7,9,10,11,12,13",   # 4/4 · 11.5 meios-lances
            "W:WK2,12,13,23,24,25,29,30:B4,5,6,9,15,18",   # 4/4 · 11.0 meios-lances
            "W:W13,14,21,22,23,26,28:B2,3,4,5,20",   # 4/4 · 11.0 meios-lances
            "W:W11,19,22,27,29,30,32:B2,4,9,14,21",   # 4/4 · 11.0 meios-lances
            "W:W14,18,19,20,28,29,30,31,32:B3,4,5,7,8,10,11,12,13,21",   # 4/4 · 11.0 meios-lances
            "W:W9,13,18,23,25,27,29,30,31,32:B2,3,4,6,8,11,12",   # 4/4 · 11.0 meios-lances
            "W:W10,15,19,21,23,27,29,30,31:B2,3,5,8,12,16,20",   # 4/4 · 11.0 meios-lances
            "W:WK10,11,12,15,21,24,25,28:B1,2,4,9,13,K18,19",   # 4/4 · 11.0 meios-lances
            "W:WK3,5,11,16,20,21,25,28,29,30:B1,2,4,18,27",   # 4/4 · 11.0 meios-lances
            "W:W14,15,18,19,22,29:B1,5,7,8,9,12",   # 4/4 · 10.5 meios-lances
            "W:W12,13,19,20,21,24,25,26,28,29,32:B3,4,6,7,8,9,10,11,15,18",   # 4/4 · 10.5 meios-lances
            "W:W13,16,19,20,21,22,30:B1,4,5,6,10,12",   # 4/4 · 10.5 meios-lances
            "W:W14,17,18,20,22,25,26,28:B7,8,10,11,12,13,19",   # 4/4 · 10.5 meios-lances
            "W:W9,11,21,23,24,29,32:B1,2,3,4,14",   # 4/4 · 10.5 meios-lances
            "W:W12,17,18,20,21,24,25,29:B2,4,5,7,10,15",   # 4/4 · 10.0 meios-lances
            "W:W12,20,21,22,23,25,28,29:B1,3,4,5,6,7,14,15",   # 4/4 · 10.0 meios-lances
            "W:W13,17,K19,20,21,27,28:B4,5,7,K8,12",   # 4/4 · 10.0 meios-lances
            "W:WK6,11,17,25,26,28,29,32:B2,4,5,9,24",   # 4/4 · 10.0 meios-lances
            "W:W11,13,16,19,21,22,25:B4,5,6,10,12,14",   # 4/4 · 10.0 meios-lances
            "W:W14,15,22,24,28,29,30,32:B4,6,7,12,13",   # 4/4 · 10.0 meios-lances
            "W:W14,15,19,27,28,29:B1,3,4,12,20,26",   # 4/4 · 10.0 meios-lances
            "W:W9,17,20,22,23,28,29:B1,4,10,11,15",   # 4/4 · 10.0 meios-lances
            "W:W11,17,19,27,29,30,32:B2,4,9,18,21",   # 4/4 · 10.0 meios-lances
            "W:W10,14,15,18,25,32:B2,3,5,8,13,24",   # 4/4 · 10.0 meios-lances
            "W:W11,12,21,22,23,24,25,29,30:B3,4,5,6,9,10,13,15,17",   # 4/4 · 10.0 meios-lances
            "W:W10,14,17,20,23,29,31:B2,3,4,5,11,16",   # 4/4 · 10.0 meios-lances
            "W:W14,16,18,20,24,28,29,32:B4,5,7,13",   # 4/4 · 10.0 meios-lances
            "W:W15,25,26,27,28:B4,6,8,9,11,12,20",   # 4/4 · 10.0 meios-lances
            "W:W10,18,20,22,24,25,28,29,30,32:B1,2,8,9,13,19",   # 4/4 · 10.0 meios-lances
            "W:W10,20,21,23,25,28,29,31:B2,3,4,9,11,12",   # 4/4 · 10.0 meios-lances
            "W:W13,19,20,21,24,26,28,32:B2,4,7,8,11,12,17",   # 4/4 · 9.5 meios-lances
            "W:W9,20,21,25,29,30,31,32:B3,4,5,8,11,15,18,19",   # 4/4 · 9.5 meios-lances
            "W:W17,18,20,22,25,26,28:B6,7,8,10,11,12,19",   # 4/4 · 9.5 meios-lances
            "W:W19,20,21,22,23,25,26,29,31:B1,5,7,9,10,11,12,13,14",   # 4/4 · 9.0 meios-lances
            "W:W10,17,21,22,25,28,29,30,31,32:B4,9,11,12,19,20",   # 4/4 · 9.0 meios-lances
            "W:W10,20,21,23,25,29,32:B2,3,8,12,13",   # 4/4 · 9.0 meios-lances
            "W:W13,14,27,28,29,30,32:B4,5,11,15,16,20",   # 4/4 · 9.0 meios-lances
            "W:W10,18,19,22,24,27:B2,4,5,12,16,20",   # 4/4 · 9.0 meios-lances
            "W:W12,19,21,24,25,27,28,31:B3,4,8,10,18,20",   # 4/4 · 9.0 meios-lances
            "W:W13,18,19,20,26,27,28,29,30,31,32:B3,4,6,8,9,10,11,12",   # 4/4 · 9.0 meios-lances
            "W:W12,19,21,22,24,25,27,28,29,31:B3,4,5,6,7,8,10,13,15,20",   # 4/4 · 9.0 meios-lances
            "W:W5,16,18,20,23,29,32:B1,6,10,11,12",   # 4/4 · 9.0 meios-lances
            "W:W14,15,23,27,28,29:B1,3,4,12,20,22",   # 4/4 · 9.0 meios-lances
            "W:W15,18,20,21,28,29:B2,3,4,5,12,13",   # 4/4 · 9.0 meios-lances
            "W:W11,12,19,21,25,27,28,29,30,31:B3,4,5,6,10,18",   # 4/4 · 9.0 meios-lances
            "W:W18,22,25,28,29,30,31,32:B1,4,8,10,11,12,13,16,21",   # 3/4 · 25.0 meios-lances
            "W:W20,23,25,27,29,30,32:B1,2,4,5,8,18,21",   # 3/4 · 24.3 meios-lances
            "W:W17,18,21,23,25,29:B1,2,3,4,5,11",   # 3/4 · 23.7 meios-lances
            "W:W11,17,21,23,24,25,29,32:B1,2,3,4,9,15,18",   # 3/4 · 23.7 meios-lances
            "W:W13,18,22,24,25,29,32:B1,3,4,5,6,10,12,19",   # 3/4 · 23.7 meios-lances
            "W:W18,21,22,25,27,28,31:B1,2,3,4,13,19",   # 3/4 · 23.0 meios-lances
            "W:WK1,12,20,21,25,29:B2,3,4,9,13,14,K15",   # 3/4 · 23.0 meios-lances
            "W:W13,15,21,22,27,28,29,31,32:B1,2,3,4,6,8,9,12,20,23",   # 3/4 · 22.3 meios-lances
            "W:W14,20,25,27,29,30,32:B2,4,5,6,8,21",   # 3/4 · 22.3 meios-lances
            "W:W16,21,22,25,27,29,31:B2,3,8,10,12,19",   # 3/4 · 22.3 meios-lances
            "W:W11,12,20,21,22,27,28:B2,3,4,6,14,19",   # 3/4 · 22.3 meios-lances
            "W:W21,23,24,25,26,27,28,29,30:B2,3,4,6,9,12",   # 3/4 · 22.3 meios-lances
            "W:W20,21,29,30,31,32:B4,5,12,13,15,18",   # 3/4 · 21.7 meios-lances
            "W:W13,15,18,21,22,28,29,31,32:B1,2,3,4,6,8,9,16,20",   # 3/4 · 21.7 meios-lances
            "W:W19,21,22,23,24,25,26,27,28,31:B1,3,4,5,7,11,12,13,14,20",   # 3/4 · 21.7 meios-lances
            "W:W13,18,22,25,29,32:B1,3,4,5,6,12,19",   # 3/4 · 21.7 meios-lances
            "W:W20,22,24,25,26,29,30,31:B1,3,4,12,13,14,15,21",   # 3/4 · 21.7 meios-lances
            "W:W20,23,28,29,30,31,32:B1,2,3,4,12,17",   # 3/4 · 21.0 meios-lances
            "W:W20,21,22,23,28,29,31,32:B1,2,4,5,10,11,13,15",   # 3/4 · 21.0 meios-lances
            "W:W18,22,23,25,28,29,32:B2,4,7,8,11,12,13,24",   # 3/4 · 21.0 meios-lances
            "W:W13,15,23,28,29,30,31,32:B2,3,4,5,6,8,16,20",   # 3/4 · 20.3 meios-lances
            "W:W23,24,25,28,29,30,32:B1,3,4,9,11,21",   # 3/4 · 20.3 meios-lances
            "W:W15,18,21,24,29,32:B1,2,3,4,9,12",   # 3/4 · 20.3 meios-lances
            "W:W21,22,24,25,26,27,28,29,30,31:B1,2,3,4,8,10,12,13,14,19",   # 3/4 · 20.3 meios-lances
            "W:W20,23,29,30:B4,5,6,8,11,12,16,25",   # 3/4 · 20.3 meios-lances
            "W:W14,19,23,24,25,27:B2,4,5,8,12,16",   # 3/4 · 20.3 meios-lances
            "W:W12,20,21,25,K28,29:B2,3,4,9,14,17",   # 3/4 · 20.3 meios-lances
            "W:W18,20,21,23,24,28,29,30,31,32:B2,3,4,8,12,13,14,16",   # 3/4 · 19.7 meios-lances
            "W:W12,17,20,21,23,25,26,29,32:B1,2,3,4,5,8,11,15",   # 3/4 · 19.7 meios-lances
            "W:W11,21,24,25,27,29,32:B1,2,3,4,12,14,22",   # 3/4 · 19.7 meios-lances
            "W:WK11,17,20,27,29,31,32:B4,5,6,12,13,18,22,K23",   # 3/4 · 19.7 meios-lances
            "W:W20,21,27,28,29,30,31,32:B4,5,7,8,11,12,16,18",   # 3/4 · 19.0 meios-lances
            "W:W12,17,21,22,25,28,29:B1,2,3,4,11,13,24",   # 3/4 · 19.0 meios-lances
            "W:W18,19,23,24,27,29,30:B1,4,9,12,16,17,20",   # 3/4 · 19.0 meios-lances
            "W:W14,19,20,23,28,29,31:B1,2,3,4,8,11,12",   # 3/4 · 19.0 meios-lances
            "W:W17,23,24,29,30,31,32:B1,2,4,5,9,12,18",   # 3/4 · 19.0 meios-lances
            "W:W19,20,21,22,23,28,29,30,31:B1,4,5,7,8,11,12,13",   # 3/4 · 19.0 meios-lances
            "W:W21,24,29,30,31,32:B1,4,12,13,15,18",   # 3/4 · 19.0 meios-lances
            "W:W14,20,21,23,24,25,28,29,32:B1,4,5,7,10,22",   # 3/4 · 19.0 meios-lances
            "W:W18,19,20,25,26,29,32:B2,3,9,10,11,12,13",   # 3/4 · 19.0 meios-lances
            "W:W13,19,21,22,24,29,32:B3,4,6,9,10,11,14",   # 3/4 · 19.0 meios-lances
            "W:W17,21,23,24,25,27,29,30:B1,5,7,8,9,15",   # 3/4 · 19.0 meios-lances
            "W:W21,22,23,25,27,29,31:B2,3,8,12,15",   # 3/4 · 18.3 meios-lances
            "W:W17,18,20,21,22,24,26,28,29,30,31,32:B2,3,4,6,7,8,9,10,11,12,13,15",   # 3/4 · 18.3 meios-lances
            "W:W12,15,20,21,25,27,28,29:B1,2,3,4,9,18,19",   # 3/4 · 18.3 meios-lances
            "W:W19,20,21,22,23,28,29,31,32:B1,2,3,8,11,12,13",   # 3/4 · 18.3 meios-lances
            "W:W21,22,25,26,27,28,29,30,31:B1,3,4,8,9,12,13,14",   # 3/4 · 18.3 meios-lances
            "W:W12,17,20,21,22,23,25,29,32:B1,2,3,4,8,9,11,15",   # 3/4 · 18.3 meios-lances
            "W:W13,18,21,28,29,30,31,32:B2,3,4,5",   # 3/4 · 18.3 meios-lances
            "W:W12,20,21,22,24,25,29,30,31,32:B2,3,5,6,7,9,11,13",   # 3/4 · 18.3 meios-lances
            "W:W13,18,21,22,25,26,29,30,31,32:B1,2,4,5,6,15",   # 3/4 · 17.7 meios-lances
            "W:W17,19,21,23,27,31:B1,3,4,5,11,12,20",   # 3/4 · 17.7 meios-lances
            "W:W5,12,17,20,21,22,25,28,29:B1,2,3,4,8,15",   # 3/4 · 17.7 meios-lances
            "W:W17,20,22,23,25,28,29,30:B1,2,3,4,10,11,15",   # 3/4 · 17.7 meios-lances
            "W:W12,18,20,22,25,28,29,30,31,32:B1,2,3,4,5,8,13,19",   # 3/4 · 17.7 meios-lances
            "W:W14,15,20,22,25,27,28,29,31,32:B1,3,4,8,11,12,13",   # 3/4 · 17.7 meios-lances
            "W:WK2,12,20,21,23,28,29:B1,3,4,5,10",   # 3/4 · 17.7 meios-lances
            "W:W18,21,22,24,28,30,31,32:B1,3,4,5,8,12,13,15",   # 3/4 · 17.7 meios-lances
            "W:W13,16,17,K19,21,27,28:BK3,4,5,7,12",   # 3/4 · 17.0 meios-lances
            "W:W12,17,20,21,23,25,26,27,29:B1,2,3,4,5,10,11,15",   # 3/4 · 17.0 meios-lances
            "W:W17,24,29,30,31,32:B1,2,4,5,12,18",   # 3/4 · 17.0 meios-lances
            "W:W12,19,20,21,22,24,25,28,29,31,32:B1,3,4,5,7,8,10,11,14,15",   # 3/4 · 17.0 meios-lances
            "W:W13,18,21,22,28,29:B1,3,4,5,6,19,20",   # 3/4 · 17.0 meios-lances
            "W:WK2,K5,K10,20,21,25,28,29:B11,K12,K31,K32",   # 3/4 · 17.0 meios-lances
            "W:W17,20,27,28,29,30,31,32:B4,5,8,10,11,12,16,18",   # 3/4 · 17.0 meios-lances
            "W:W21,23,28,29,30,32:B2,3,4,7,8,12,K31",   # 3/4 · 17.0 meios-lances
            "W:W18,20,21,24,26,29,32:B1,2,3,9,11,13,16",   # 3/4 · 17.0 meios-lances
            "W:W20,21,22,24,30,31,32:B1,4,7,9,12,13,15",   # 3/4 · 17.0 meios-lances
            "W:W19,20,21,22,25,26,29,31,32:B1,2,5,8,9,10,11,13,14",   # 3/4 · 17.0 meios-lances
            "W:W14,19,22,23,24,27:B2,4,5,8,12,20",   # 3/4 · 17.0 meios-lances
            "W:W12,16,18,20,21,22,23,29,30,31,32:B2,3,4,5,8,9,11,13,14,15",   # 3/4 · 17.0 meios-lances
            "W:W12,17,19,20,21,24,25,27,28,29,30:B1,3,4,5,6,9,10,14,15,18",   # 3/4 · 16.3 meios-lances
            "W:W13,17,21,25,28,30,31:B2,3,4,6,10,14,16,18,23",   # 3/4 · 16.3 meios-lances
            "W:W15,20,22,25,29,30:B1,2,3,5,6,12",   # 3/4 · 15.7 meios-lances
            "W:W21,22,24,28,30,31,32:B1,3,4,5,12,13,15",   # 3/4 · 15.7 meios-lances
            "W:W24,25,28,30,31,32:B4,10,11,14,15,19",   # 3/4 · 15.7 meios-lances
            "W:W17,18,19,22,23,24,27,29,30,31,32:B1,4,5,6,7,10,11,12,13,16,20",   # 3/4 · 15.7 meios-lances
            "W:W10,20,25,26,27,28,29,31,32:B1,2,4,5,9,11,12,15,23",   # 3/4 · 15.7 meios-lances
            "W:W5,12,20,21,24,29,31:B1,3,4,15,18,22,K23",   # 3/4 · 15.0 meios-lances
            "W:W12,18,19,20,21,25,29:B2,3,4,9,13,14,23",   # 3/4 · 15.0 meios-lances
            "W:W12,13,21,22,23,24,25,26,27,28,31:B1,3,6,7,9,10,11,14,15,16,20",   # 3/4 · 15.0 meios-lances
            "W:WK10,11,15,20,21,27,28,29:B1,2,4,9,13,16,K22",   # 3/4 · 15.0 meios-lances
            "W:WK1,13,17,21,22,23,26,28,32:B2,4,5,11,12,15,16,K20,24",   # 3/4 · 15.0 meios-lances
            "W:W10,14,18,20,26,30,31,32:B2,5,8,12,13",   # 3/4 · 14.3 meios-lances
            "W:WK1,17,20,25,28,29,31,32:B2,4,5,9,12,15",   # 3/4 · 14.3 meios-lances
            "W:W13,21,22,28,29,30,32:B6,7,10,12,14,16",   # 3/4 · 14.3 meios-lances
            "W:W12,19,20,21,22,25,29:B2,3,4,6,13,14,23",   # 3/4 · 14.3 meios-lances
            "W:W14,21,25,28,30,31,32:B2,4,6,8,11,12,17,20",   # 3/4 · 13.7 meios-lances
            "W:WK1,12,21,24,25,28,29,32:B3,4,5,11",   # 3/4 · 13.7 meios-lances
            "W:W17,18,21,22,25,28,29,30,31,32:B4,5,11,12,16,20",   # 3/4 · 13.7 meios-lances
            "W:W9,11,12,20,21,24,25,28,29,30:B1,2,3,4,23",   # 3/4 · 13.7 meios-lances
            "W:W13,19,20,21,22,27,29:B3,4,5,10,15",   # 3/4 · 13.7 meios-lances
            "W:W13,20,25,27,28,29,30,32:B2,3,7,8,11,17,22",   # 3/4 · 13.7 meios-lances
            "W:W13,21,23,24,25,26,27,29:B5,6,7,8,9,18",   # 3/4 · 13.7 meios-lances
            "W:W20,24,25,27,28,29,30,32:B2,3,7,8,9,10,11,14,19,22",   # 3/4 · 13.0 meios-lances
            "W:W13,17,18,19,22,23,24,26,27,30,32:B2,5,6,7,8,9,10,12,16,20,21",   # 3/4 · 13.0 meios-lances
            "W:W18,20,22,28,29,30,31,32:B1,2,4,5,10,11,12,13,26",   # 3/4 · 13.0 meios-lances
            "W:W19,20,29,31,32:B2,5,11,12,14,22,23",   # 3/4 · 12.3 meios-lances
            "W:W17,18,20,21,22,24,26,27,28,29,30:B1,2,5,8,10,11,12,13,14,16",   # 3/4 · 12.3 meios-lances
            "W:WK1,10,13,17,21,22,23,26,32:B2,4,5,11,12,16,K24",   # 3/4 · 12.3 meios-lances
            "W:WK10,20,21,23,25,28,29,30,31:B2,3,4,9,11,13,16",   # 3/4 · 12.3 meios-lances
            "W:W12,17,20,21,22,23,24,25,29:B1,2,4,5,7,10,11,18",   # 3/4 · 11.7 meios-lances
            "W:W13,21,24,25,26,27,29:B5,6,7,8,18",   # 3/4 · 11.7 meios-lances
            "W:WK6,12,21,24,25,28,29,32:B4,5,7,11",   # 3/4 · 11.7 meios-lances
            "W:W12,13,19,20,21,24,25,27,28,29,30:B1,4,5,6,7,9,10,14,15,18",   # 3/4 · 11.7 meios-lances
            "W:W10,17,18,22,23,24,25,27,31:B2,3,5,9,12,13,19,20",   # 3/4 · 11.7 meios-lances
            "W:W5,18,20,23,24,29,32:B1,6,7,8,10",   # 3/4 · 11.0 meios-lances
            "W:W13,16,20,22,25,26,27,28:B4,6,7,9,11,15",   # 3/4 · 11.0 meios-lances
            "W:WK1,15,21,23,25,27,29,30,31,32:B3,4,8,9,13,28",   # 3/4 · 11.0 meios-lances
            "W:W14,21,27,28,29,30,32:B4,5,8,11,15,20",   # 3/4 · 11.0 meios-lances
            "W:W13,14,15,25,28,30,31,32:B2,3,4,5,6,12,20,23",   # 3/4 · 11.0 meios-lances
            "W:W21,22,28,30,31,32:B4,11,12,14,15,19",   # 3/4 · 11.0 meios-lances
            "W:W16,19,20,29,30,31:B4,8,12,13,21,K24",   # 3/4 · 11.0 meios-lances
            "W:WK1,17,20,22,23,24,25,26,27,28:B3,9,11,12,13,15,16,19",   # 3/4 · 11.0 meios-lances
            "W:W5,11,16,K19,20,21,25,28,29,30:B1,2,4,K31,K32",   # 3/4 · 10.3 meios-lances
            "W:WK1,20,21,22,23,28,29,32:B10,11,12,13,15,16",   # 3/4 · 10.3 meios-lances
            "W:W17,20,22,23,24,25,26,28,29,30,31:B1,2,5,6,8,9,10,11,12,16",   # 3/4 · 10.3 meios-lances
            "W:W14,18,20,21,22,28,29,31:B1,2,8,11,12,13,19",   # 3/4 · 9.7 meios-lances
            "W:W12,K20,21,22,30,31,32:B4,5,6,13,17,28",   # 3/4 · 9.7 meios-lances
            "W:W14,18,19,20,24,28,29,32:B4,5,7,9",   # 3/4 · 9.7 meios-lances
            "W:W17,K19,20,21,22,23,24,28,29:B4,9,11,13",   # 3/4 · 9.0 meios-lances
            "W:W5,11,17,21,24,25,27,29:B1,3,4,6,18",   # 3/4 · 9.0 meios-lances
            "W:W19,20,22,24,26,27,28,29,30:B3,4,8,9,10,11,12,13,21",   # 3/4 · 9.0 meios-lances
            "W:W13,16,17,21,24,29,32:B3,4,6,9,10,14,18",   # 3/4 · 9.0 meios-lances
            "W:W10,23,29,31,32:B3,4,5,8,9,12,17,22,25,28",   # 3/4 · 9.0 meios-lances
            "W:WK1,13,19,22,25,28,29,30:B2,4,12,17",   # 3/4 · 9.0 meios-lances
            "W:W13,21,22,28,29,31:B6,9,11,14,15,23",   # 3/4 · 9.0 meios-lances
            "W:W14,18,20,21,22,25,26,28:B6,7,8,11,12,13,19",   # 3/4 · 9.0 meios-lances
            "W:W19,21,23,27,28,29:B8,12,14,16,17,20,22",   # 3/4 · 9.0 meios-lances
        ),
    ),
    "damas_capturar_multipla": Receita(
        nu_tipo_desafio=8,
        co_tipo_desafio="damas_capturar_multipla",
        co_jogo="damas",
        co_chave_objetivo="desafioObjetivoCapturaMultipla",
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "lances_do_jogador", "n": p["lances"]},
            "clausulas": [_medida("maior_captura", "maior_ou_igual", p["pecas"])],
        },
        valores_da_frase=lambda p, personagem: {
            "pecas": p["pecas"],
            "lances": p["lances"],
            "personagem": personagem,
        },
        # Posicoes REAIS de partidas humanas do `prd`, pescadas em 12/09/2026.
        #
        # ⛔ **O ACERVO SINTETICO SAIU INTEIRO, E A PREMISSA DELE TAMBEM.** Ate
        # 11/09/2026 este comentario dizia que *"este tipo resiste a geracao
        # automatica, e o motivo e o jogo, nao a ferramenta"* — que capturar duas
        # em sequencia ou esta armado de imediato ou nunca acontece. ⚠️ **A
        # pescaria na base de producao desmentiu isso:** era a **fonte**, e nao o
        # jogo. As candidatas sinteticas nasciam de tabuleiros quase vazios
        # (material ~7), onde um Sagaz com espaco de sobra nunca concede cadeia;
        # as posicoes reais tem material **17,3**, e ai a cadeia se forma.
        #
        #     sinteticas (11/09)    939 candidatas → 29 moldes, TODOS em 3 lances
        #     reais      (12/09)  4.090 candidatas → 184 moldes, 87 deles em 4+
        #
        # O funil da pescaria, para quem for repeti-la:
        #
        #     2.741  nunca cumpriram dentro do teto
        #       650  partida ja acabada
        #       291  ja nasciam com a cadeia armada (objetivo no lance 1)
        #       408  passaram a peneira
        #       184  serviram a tres ou mais modalidades (128 servem as quatro)
        #
        # Distancia ate o objetivo, nos 184 pescados (lance medio nas modalidades
        # que cumpriram): 3 lances: 97 · 4: 35 · 5: 30 · 6: 9 · 7: 13.
        #
        # ⛔ **E SO OS 87 DE 4 LANCES OU MAIS ENTRARAM** (decisao do dono,
        # 12/09/2026). A §8j do `DECISOES-do-dono.md` — *"eu aceito que ela pode
        # ser o tipo rapido"* — tinha sido decidida quando **todo** molde cumpria
        # no lance 3, e nao havia escolha a fazer. Com posicoes reais ha: o dono
        # optou por deixar a captura multipla durar como o coroar, e os 97 moldes
        # curtos ficaram de fora.
        #
        # ⚠️ **Eles nao foram apagados** — saem do diario da pescaria a qualquer
        # momento, com o comando abaixo. ⛔ Mas nao voltam por descuido: um molde
        # curto no meio do acervo publica, de vez em quando, o desafio de um toque
        # que a decisao acabou de recusar.
        #
        # ✅ **E o acervo aguenta:** 87 moldes × 4 modalidades = 348 posicoes de
        # partida sem contar a variacao por lance de preparo; com o fator 4,0
        # medido em 11/09 a extrapolacao da ~1.390, contra 460 do acervo antigo —
        # e com solucoes de 4 a 7 lances, onde as antigas tinham 3.
        #
        # ⚠️ **Como refazer** (o diario permite interromper e retomar):
        #
        #     .venv\Scripts\python -u scripts\pescar_moldes_de_partidas.py ^
        #         <csv de lances do prd> --tipo damas_capturar_multipla ^
        #         --processos 14 --bloco
        #
        # O comentario de cada linha e `modalidades validas/4 · lance medio`.
        moldes=(
            "W:W10,13,25,27,28,29,30,31:B1,2,3,5,8,18,19,20",   # 4/4 · lance 7.0
            "W:W20,21,22,28,30,31,32:B1,4,5,7,12,13,15",   # 4/4 · lance 7.0
            "W:W10,17,20,25,26,29,30,31,32:B1,2,3,9,12,18",   # 4/4 · lance 7.0
            "W:W19,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,18",   # 4/4 · lance 7.0
            "W:W5,20,27,29,30,31,32:B1,3,4,11,12,14,19,22",   # 4/4 · lance 7.0
            "W:W9,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,12,13,16,27",   # 4/4 · lance 6.5
            "W:W18,19,20,21,22,23,25,26,28,29,31,32:B3,4,5,6,7,8,9,10,11,12,13,14",   # 4/4 · lance 6.0
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,15",   # 4/4 · lance 6.0
            "W:WK1,14,18,20,26,28,29,32:B3,7,11,12,21",   # 4/4 · lance 6.0
            "W:W14,17,19,22,24,25,27,28,29,30,31,32:B1,2,4,5,7,8,9,10,11,12,13,15",   # 4/4 · lance 5.5
            "W:W18,21,22,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,19,20",   # 4/4 · lance 5.0
            "W:W10,13,21,25,27,28,29,31:B1,2,3,5,16,18,19,20",   # 4/4 · lance 5.0
            "W:W10,13,21,27,28,29,30,31:B1,2,3,5,12,18,19,20",   # 4/4 · lance 5.0
            "W:W10,17,20,21,27,29,31,32:B1,2,3,4,8,12,18",   # 4/4 · lance 5.0
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,14,16",   # 4/4 · lance 5.0
            "W:W10,18,23,24,26,28,29,30,31,32:B1,3,4,5,6,8,11,12,16",   # 4/4 · lance 5.0
            "W:W19,20,21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,18",   # 4/4 · lance 5.0
            "W:W20,21,22,23,27,28,29,30,31,32:B1,2,3,4,5,6,8,12,14,16",   # 4/4 · lance 5.0
            "W:W18,20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12",   # 4/4 · lance 5.0
            "W:W13,17,21,25,26,27:B2,3,4,6,10,14,18,20,24",   # 4/4 · lance 5.0
            "W:WK3,14,18,25,27,28,29,31,32:B1,4,5,6,8,12,13,22,23",   # 4/4 · lance 5.0
            "W:W18,20,21,22,23,25,26,27,28,29,31,32:B1,3,4,5,6,7,8,10,11,12,13,15",   # 4/4 · lance 5.0
            "W:WK8,18,20,21,23,24,25,26:B4,5,6,7,9,11,13,15",   # 4/4 · lance 5.0
            "W:W22,28,29,30,31,32:B1,4,5,8,11,12,18,20",   # 4/4 · lance 5.0
            "W:W12,18,21,22,24,25,29,31,32:B1,2,3,4,8,10,13,15",   # 4/4 · lance 5.0
            "W:W18,19,20,21,29,30:B8,11,12,13",   # 4/4 · lance 5.0
            "W:W20,22,24,25,27,28,29,30,32:B2,3,7,8,9,10,11,14,15,19",   # 4/4 · lance 5.0
            "W:W17,19,21,25,26,27,29,30,31:B1,2,3,4,5,7,8,9,10,12,18",   # 4/4 · lance 5.0
            "W:W18,20,21,22,25,28,31:B3,8,9,11,13,16",   # 4/4 · lance 4.5
            "W:WK12,13,16,21,26,28,29,30,31,32:B1,4,6,7,9,14,15",   # 4/4 · lance 4.0
            "W:W17,19,20,21,24,25,27,28,29,31:B1,2,4,5,7,8,10,11,12,18",   # 4/4 · lance 4.0
            "W:W17,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,12,15,16",   # 4/4 · lance 4.0
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,16",   # 4/4 · lance 4.0
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,7,8,12,13,14,15",   # 4/4 · lance 4.0
            "W:W21,22,24,25,27,28,30,31,32:B1,2,3,4,7,8,11,13,14,16,20",   # 4/4 · lance 4.0
            "W:W16,19,20,25,29,30:B2,5,6,7,12,13,17,21,27",   # 4/4 · lance 4.0
            "W:W10,22,24,26,28,30,32:B1,3,4,6,11,13,16",   # 4/4 · lance 4.0
            "W:W20,25,26,27,28,29,31,32:B1,2,3,5,7,8,9,12,17,18",   # 4/4 · lance 4.0
            "W:WK10,14,20,24,29,31,32:B5,8,9,12,18,21,22,K23",   # 4/4 · lance 4.0
            "W:WK10,14,20,24,29,31,32:B5,8,12,13,18,22,K23,25",   # 4/4 · lance 4.0
            "W:W18,20,21,22,23,25,26,27,28,29,30,32:B1,2,4,5,6,7,8,10,11,13,15,16",   # 4/4 · lance 4.0
            "W:W20,21,22,24,25,26,27,29,30,31:B1,2,3,4,5,8,13,14,15",   # 4/4 · lance 4.0
            "W:W19,20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,6,8,9,10,11,12,13,14",   # 4/4 · lance 4.0
            "W:W15,21,22,23,26,27,28,29,31,32:B1,2,3,4,5,8,12,13,14,20",   # 4/4 · lance 4.0
            "W:WK3,13,21,22,25,26,29,30,31,32:B5,6,9",   # 4/4 · lance 4.0
            "W:WK12,13,16,26,28,29,30,31,32:B1,4,6,7,9,15,21",   # 4/4 · lance 3.5
            "W:W17,20,21,25,26,27,K28,29,32:B2,3,4,9,11,12,18",   # 4/4 · lance 3.5
            "W:W19,21,23,24,26,27,28,31:B1,3,4,5,7,11,12,14,20,K29",   # 4/4 · lance 3.5
            "W:W20,24,K26,29,31:B8,12,13,18,K30,K32",   # 4/4 · lance 3.5
            "W:W13,19,20,21,25,26,27,28,29,31:B1,3,4,5,8,10,12,15,18",   # 4/4 · lance 3.5
            "W:W19,20,21,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14",   # 3/4 · lance 7.0
            "W:W17,18,K19,20,21,22,24,28,29:B8,9,11,13",   # 3/4 · lance 7.0
            "W:WK17,18,28,29,32:B4,11,20",   # 3/4 · lance 7.0
            "W:WK2,11,12,20,29,31:B3,4,5,22",   # 3/4 · lance 7.0
            "W:W19,20,21,22,25,28,29,30,31,32:B1,2,4,5,6,7,10,11,12,14",   # 3/4 · lance 7.0
            "W:W19,22,23,25,29,30,31:B1,3,4,5,10,12,13,15",   # 3/4 · lance 7.0
            "W:W19,20,22,24,25,27,28,29,30,32:B2,3,7,8,9,10,11,12,14,15",   # 3/4 · lance 7.0
            "W:W26,31:B1,2,3,4,5,7,8,10,25,K29",   # 3/4 · lance 7.0
            "W:WK2,21,22,23,24,27,29,30,31,32:B1,3,4,5,8,10,12,14",   # 3/4 · lance 6.3
            "W:W19,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,15,16",   # 3/4 · lance 6.3
            "W:WK3,13,17,20,24,29,30,31,32:B1,4,5,7,10,11,12,15",   # 3/4 · lance 5.7
            "W:WK3,18,20,21,23,24,25,26:B4,5,6,7,9,10,11,13",   # 3/4 · lance 5.7
            "W:WK12,13,16,26,28,29,31,32:B1,4,6,7,9,15,K30",   # 3/4 · lance 5.0
            "W:W15,18,21,22,27,28,29,31,32:B1,2,3,4,7,9,13,20,26",   # 3/4 · lance 5.0
            "W:W18,21,22,23,28,29,31,32:B1,2,3,4,9,13,16,20,K30",   # 3/4 · lance 5.0
            "W:WK21:B5,K12,13,K18,K26",   # 3/4 · lance 5.0
            "W:WK3:B5,K12,13,K22,K26",   # 3/4 · lance 5.0
            "W:W13,29,31:B4,5,8,15,20,22,K32",   # 3/4 · lance 5.0
            "W:WK5,15,18,29,30,32:B4,11,13,21,24,28",   # 3/4 · lance 5.0
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,12,13,16",   # 3/4 · lance 5.0
            "W:WK2,11,20,29,31:B4,5,12,22",   # 3/4 · lance 5.0
            "W:WK2,12,30,31,32:B4,5,13,25,28",   # 3/4 · lance 5.0
            "W:W21,24,28,29,K30,31:B4,6,13",   # 3/4 · lance 5.0
            "W:W23,31:B1,2,3,4,5,7,8,10,K29,K30",   # 3/4 · lance 5.0
            "W:W18,19,21,22,23,25,27,28,29,31,32:B1,2,3,4,5,8,10,11,12,13,16",   # 3/4 · lance 4.3
            "W:W17,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,16,19",   # 3/4 · lance 4.3
            "W:W17,20,22,24,29,30,31:B2,3,4,5,8,12,13,15,K23",   # 3/4 · lance 4.3
            "W:W15,21,22,23,25,28,29,30,32:B2,4,5,6,7,8,12,13,14,20",   # 3/4 · lance 4.3
            "W:W7,13,15,18,22,23,26,27,28,30:B5,8,9,10,11,12,16,20,21",   # 3/4 · lance 4.3
            "W:W13,14,15,18,22,23,26,27,28,30:B5,6,8,9,10,11,12,16,20,21",   # 3/4 · lance 4.3
            "W:WK3,18,20,21,23,24,29,30:B1,2,4,7,9,10,11,13",   # 3/4 · lance 4.3
            "W:WK3,17,21,23,24,28,29,30,31,32:B2,4,6,10,11,14,15",   # 3/4 · lance 3.7
            "W:W18,21,22,27,28,29,31,32:B1,2,3,4,9,13,16,20,26",   # 3/4 · lance 3.7
            "W:WK3,14,18,19,22,29:B5,6,8,12,13",   # 3/4 · lance 3.7
            "W:WK3,11,15,20,21,28,29,32:B1,2,4,6,9,12,K22",   # 3/4 · lance 3.7
            "W:WK3,18,20,21,22,23,24,26:B4,5,6,9,11,13,14,15",   # 3/4 · lance 3.7
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,19",   # 3/4 · lance 3.7
        ),
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # ⚠️ OS DOIS TIPOS DE DAMAS QUE ENTRARAM EM 16/09/2026
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⛔ **Eles estao aqui por CORRECAO DO DONO** (14/09/2026, §8k-12 de
    # `DECISOES-do-dono.md`), e a frase dele explica o resto deste bloco:
    #
    # > *"Por que estamos deixando o sacrificio e sobreviver de fora? Eu nao
    # > decidi isso. Minha decisao e que deveriamos ter a maior variedade
    # > possivel de desafios, que eles sejam resolviveis, nao se repitam."*
    #
    # ⚠️ **Nenhum dos dois custou migracao.** Os numeros 5 e 9 ja estao em
    # `desafio.tb901_tipo_desafio` desde a `0018`; como o tipo 2 do Pontinhos,
    # eles esperavam por uma receita. O que eles custaram foi acervo (duas
    # pescarias novas), chave de i18n e vetor.
    #
    # ✅ **As tres coisas que um tipo precisa, e as datas de cada uma:**
    #
    #     linha na `tb901`   ✅ desde a migracao `0018`
    #     chave nos 3 `.arb` ✅ 14/09/2026
    #     vetor (RF-DES-198) ✅ 16/09/2026 — seis casos, dois deles achando
    #                           defeito real (ver `gerar_vetores_verificacao.py`)
    #
    # ─────────────────────────────────────────────────────────────────────────
    # ⛔ E OS DOIS SAO O MESMO MECANISMO COM O COMPARADOR VIRADO
    # ─────────────────────────────────────────────────────────────────────────
    #
    # ⚠️ **Os numeros do editorial sao RELATIVOS A POSICAO**, como o
    # `acima_do_guloso` do Pontinhos: quem os traduz para teto absoluto e o
    # gerador, que tem as pecas na mao (`editorial.parametros_efetivos`).
    #
    #     sacrificio  `entregar: 1`  →  `material_restante <= M - 1`  EXIGE a perda
    #     sobreviver  `entregar: 2`  →  `material_restante >= M - 2`  LIMITA a perda
    #
    # ⛔ **Um teto fixo escrito a mao mentiria**, e em silencio: os moldes
    # pescados tem de 5 a 12 pecas por lado, entao o mesmo numero publicaria ora
    # um desafio impossivel (dia descoberto semanas depois), ora um que ja nasce
    # cumprido (desafio de um toque). ⚠️ **Nenhum dos dois erros daria excecao.**
    # ─────────────────────────────────────────────────────────────────────────
    "damas_sacrificio": Receita(
        nu_tipo_desafio=5,
        co_tipo_desafio="damas_sacrificio",
        co_jogo="damas",
        co_chave_objetivo="desafioObjetivoSacrificio",
        # ⚠️ **AS DUAS CLAUSULAS SAO O TIPO, E NENHUMA DELAS SOZINHA E.**
        #
        #   `material_do_adversario <= A - capturar`  →  voce comeu N dele
        #   `material_restante      <= M - entregar`  →  e deu pelo menos uma
        #
        # ⛔ A primeira sozinha e `damas_capturar_multipla`, que esta no ar desde
        # 12/09/2026. E a segunda que diz *"e voce chegou la com menos pecas do
        # que comecou"* — e e ela que faz o sacrificio ser sacrificio.
        #
        # ⚠️ **Por que nao `capturas_extras`,** que era o desenho da primeira
        # versao deste plano: `capturas_extras` conta `capturas - 1` **por lance**,
        # entao `>= 2` tanto casa com uma cadeia tripla quanto com duas cadeias
        # duplas — que somam **quatro** pecas, e nao tres. A frase diria 3 e o
        # juiz aceitaria 4. ⛔ `material_do_adversario` conta o que sumiu do
        # tabuleiro, que e exatamente o que a frase promete.
        #
        # ⚠️ **A conjuncao nao tem ORDEM, e a frase respeita isso.** O juiz para
        # no primeiro lance em que as duas valem, sem perguntar qual veio antes;
        # entao o enunciado fala de **saldo** (*"troque 1 por 3"*) e nao de
        # sequencia (*"entregue e depois capture"*), que seria uma promessa que o
        # vocabulario fechado nao sabe cobrar.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("material_do_adversario", "menor_ou_igual", p["resta_ao_adversario"]),
                _medida("material_restante", "menor_ou_igual", p["resta_a_voce"]),
            ],
        },
        # ⚠️ A frase le os numeros **relativos** (`capturar`/`entregar`), e a
        # clausula le os absolutos. Os dois convivem no mesmo dicionario porque
        # `editorial.parametros_efetivos` acrescenta sem apagar.
        valores_da_frase=lambda p, personagem: {
            "capturar": p["capturar"],
            "entregar": p["entregar"],
            "personagem": personagem,
        },
        # ✅ **ACERVO PESCADO EM PARTIDAS REAIS DO `des`, 15/09/2026.** As duas
        # sementes sinteticas de 14/09 sairam inteiras: elas serviram para provar
        # que o tipo gera, e o acervo de verdade as substituiu.
        #
        # O funil, de 1.777 posicoes unicas:
        #
        #     1.205  passaram o filtro de material (12+ pecas)
        #       752  nunca cumpriram dentro do teto
        #        34  partida ja acabada
        #         4  material insuficiente para o pedido (⚠️ a recusa nova)
        #       415  passaram a peneira
        #       203  serviram a tres ou mais modalidades (124 servem as quatro)
        #
        # ⚠️ **O rendimento e MUITO melhor que o do `capturar_multipla`:** 415 de
        # 1.205 na peneira, contra 408 de 4.090. Posicoes de sacrificio sao
        # comuns nas partidas reais — o que e raro e alguem **ver** o sacrificio.
        #
        # ✅ **E a distribuicao saiu invertida, a favor:** onde a captura multipla
        # tinha 97 dos 184 moldes caindo em 3 lances, aqui o grupo maior e o de
        # **8 lances**. Distancia ate o objetivo, nos 203 pescados:
        #
        #     3 lances: 12 · 4: 9 · 5: 26 · 6: 29 · 7: 32 · 8: 46 · 9: 21 ·
        #     10 lances: 19 · 11: 9
        #
        # ⛔ **E SO OS 188 DE 4 LANCES OU MAIS ENTRARAM**, pelo mesmo criterio que
        # o dono fixou para a captura multipla em 12/09/2026: um molde curto no
        # meio do acervo publica, de vez em quando, o desafio de um toque.
        # ⚠️ Os 12 curtos **nao foram apagados** — saem do diario a qualquer
        # momento (`pescaria_damas_sacrificio.jsonl`).
        #
        # ⚠️ **Como refazer** (o diario permite interromper e retomar):
        #
        #     .venv\\Scripts\\python -u scripts\\pescar_moldes_de_partidas.py ^
        #         fens_damas_des.json --tipo damas_sacrificio --minimo-pecas 12 ^
        #         --processos 14 --bloco
        #
        # O comentario de cada linha e `modalidades validas/4 · lance medio`.
        moldes=(
        # ═══════════════════════════════════════════════════════════════
        # ⛔ ACERVO TROCADO EM 26/09/2026 — 179 → 1.437 MOLDES
        # ═══════════════════════════════════════════════════════════════
        #
        # ⛔ **A troca nao e melhoria: e o que faz o PISO funcionar.** A faixa
        # do hub (9 a 20 meios-lances, `editorial.MINIMO_DE_MEIOS_LANCES_PADRAO`)
        # entrou em 26/09, e as tres variantes deste tipo mediam **6,1 · 6,3 ·
        # 7,7** meios-lances com o acervo anterior. ⚠️ Com o piso ligado e o
        # acervo velho, nenhuma das tres geraria candidato — e o log diria so
        # *"sem candidato"*.
        #
        # ⚠️ **Estes vieram da maratona do gerador** (18 a 26/09, `logs/maratona`
        # e `maratona_damas_sacrificio.jsonl`), que mediu 4.428 posicoes nas
        # quatro modalidades. O corte tem tres condicoes, e todas as tres:
        #
        #     solucao em 3+ das 4 modalidades   (MINIMO_DE_MODALIDADES)
        #     distancia de 9 a 20 meios-lances  (a faixa do dono)
        #     nas TRES variantes, e nao em uma  ← esta e a que cortou mais
        #
        # ⛔ **A terceira condicao existe porque o acervo e da RECEITA.** O
        # gerador sorteia um molde e monta a variante do dia: um molde bom so
        # para `capturar=2` deixaria o dia de `capturar=3` sem candidato. Por
        # variante isolada havia 2.324, 2.911 e 2.889 — a intersecao e 1.543.
        #
        # ⚠️ **A ordem nao e enfeite:** primeiro os que resolvem nas QUATRO
        # modalidades (1.092 deles), e dentro disso os mais longos — o criterio
        # 6 do dono (*"de preferencia muitos lances"*).
        #
        # ⚠️ A nota de cada linha traz as tres distancias medidas, uma por
        # variante: `c2e1` = `{capturar: 2, entregar: 1}`, e assim as outras.
        #
        # ⛔ **E 106 dos 1.543 saíram na hora, para o cadeado
        # `test_nenhum_molde_APARECE_NOS_DOIS_tipos`:** a mesma FEN em dois tipos e
        # repeticao para quem joga (*"mesma posicao, outro enunciado"*), e a regra e
        # que **o acervo mais novo cede** — tirar molde de um tipo ja medido
        # obrigaria a remedir a variante junto. Ficaram **1.437**.
        #
        # ⛔ **O acervo anterior nao se perdeu:** ele esta no Git (o commit que
        # esta linha acompanha o substitui) e as 4.428 medicoes cruas continuam
        # no diario `.jsonl`, que e de onde estes saíram.
            "W:W20,21,22,28,29,30,31,32:B1,2,3,4,5,9,12,15",   # 4/4 · c2e1 19 · c3e1 20 · c3e2 20
            "W:W21,22,24,25,26,29,30,31,32:B1,2,3,4,5,6,9,12,20",   # 4/4 · c2e1 19 · c3e1 20 · c3e2 20
            "W:W21,22,25,26,28,29,30,31,32:B1,2,3,4,5,8,10,12,13",   # 4/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W18,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,14",   # 4/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W21,22,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,12,24",   # 4/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W19,21,25,26,29,30,31:B1,4,5,8,9,12,13",   # 4/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W19,20,22,25,26,27,29,30,31,32:B1,2,3,4,6,7,8,10,11,21",   # 4/4 · c2e1 17 · c3e1 20 · c3e2 20
            "W:W21,23,25,27,28,29,30,31,32:B1,2,3,4,5,7,9,12,15",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W19,21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W20,23,25,28,29,30,31:B1,3,4,5,8,9,12,21",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W18,21,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,20",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W20,21,23,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,12,15",   # 4/4 · c2e1 18 · c3e1 19 · c3e2 19
            "W:W20,21,22,26,28,30,31,32:B1,2,3,4,8,9,11,13",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W18,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,21",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W20,21,22,23,25,28,29,30,31:B1,2,3,4,5,7,10,11,12,15",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W19,20,22,23,24,28,29,31,32:B1,2,4,7,8,11,12,13,14",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13,16",   # 4/4 · c2e1 17 · c3e1 19 · c3e2 20
            "W:W21,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,11,12,13",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W18,21,22,24,25,28,29,32:B1,2,3,4,5,8,10,12,16",   # 4/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W19,21,23,25,28,29,30,32:B1,3,4,6,11,12,13,14",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W21,23,24,25,28,29,30,32:B1,2,3,4,11,12,13,14",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 20
            "W:W20,21,23,25,29,30,31,32:B1,2,4,5,8,11,15,16,28",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W24,25,29,30,31,32:B1,2,3,4,6,9,13,15,22,23",   # 4/4 · c2e1 18 · c3e1 18 · c3e2 19
            "W:W21,22,24,25,27,28,29,31,32:B1,2,3,4,5,7,8,9,11,12",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W21,22,25,26,28,29,30,31,32:B1,2,3,4,5,9,11,12,16",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W13,18,20,22,28,29,30,31,32:B2,4,5,6,7,9,10,11,16",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W21,24,25,28,29,30,31,32:B1,2,3,4,5,11,12,13,22",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 20
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,23",   # 4/4 · c2e1 17 · c3e1 18 · c3e2 20
            "W:W21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W19,21,23,24,27,29,30,31:B2,4,7,8,12,13,14,20",   # 4/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W17,20,22,23,25,28,29,30,31:B1,2,3,4,7,9,10,11,12,15",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W17,20,21,22,28,29,30,31,32:B4,5,6,7,10,11,12,15,16",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W18,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,14",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W19,21,22,23,25,27,28,29,31,32:B1,2,3,4,5,6,7,8,12,16",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W19,20,22,23,24,25,28,31,32:B2,4,6,7,8,11,12,13,14",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W18,21,25,26,27,28,29,30,31,32:B1,3,4,5,6,8,10,12,13,16",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 20
            "W:W14,21,27,28,29,30,31,32:B2,3,4,5,9,11,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W21,23,25,26,27,28,29,30,31:B1,2,4,5,8,9,10,15",   # 4/4 · c2e1 17 · c3e1 18 · c3e2 19
            "W:W18,19,25,27,29,30,31,32:B1,3,4,5,6,8,11,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,11,12",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,22,23,25,28,29,30:B1,2,3,4,8,10,15",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W18,22,23,24,26,27,28,29,30,32:B1,3,4,5,8,9,10,11,12,13,21",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W19,21,22,23,25,28,29,30,31,32:B1,2,4,5,6,7,8,10,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,24,25,26,29,30,31,32:B1,2,3,5,7,11,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W22,23,25,27,29,30,31,32:B1,2,3,4,5,6,8,9,12,15,21",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,22,24,25,26,28,29,30,31:B1,3,4,5,6,8,9,10,11",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W20,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,12,14,15",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W18,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,12,13,16",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W19,21,23,24,25,27,28,29,31,32:B1,2,3,4,5,8,10,11,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,27,28,29,30,31,32:B1,2,3,4,5,8,9,11,12,14",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W17,20,22,25,28,29,30,31,32:B2,4,5,6,10,11,12,15,16",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W20,23,25,26,27,28,29,30,31,32:B1,2,3,4,6,8,11,12,14",   # 4/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W21,22,24,25,27,28,29,30,32:B1,2,3,4,6,8,14,15",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W21,22,24,29,30,31,32:B1,2,4,5,9,10,11,12,13",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W19,21,24,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,22,24,25,26,27,29,30,31,32:B1,3,4,5,8,9,11,12,15",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,23,26,28,29,30,32:B2,3,4,7,8,10,14",   # 4/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W14,19,20,23,24,29,31:B2,3,4,5,8,11,12",   # 4/4 · c2e1 15 · c3e1 19 · c3e2 20
            "W:W17,21,23,25,28,29,30,31,32:B1,4,5,8,9,11,15,16",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W15,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,18",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W20,23,25,27,28,29,31,32:B1,2,4,9,10,11,12,16",   # 4/4 · c2e1 15 · c3e1 19 · c3e2 19
            "W:W18,21,24,28,29,30,31,32:B2,3,4,5,6,11,12,13",   # 4/4 · c2e1 15 · c3e1 19 · c3e2 19
            "W:W21,25,26,27,28,29,30,31,32:B2,3,4,5,8,9,10,12,18",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W21,24,25,27,28,29,30,31,32:B1,3,4,7,8,9,12,14,18",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W11,12,13,21,25,27,29,31:B2,3,4,5,15,19",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W12,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,15",   # 4/4 · c2e1 17 · c3e1 18 · c3e2 18
            "W:W18,22,24,25,26,28,29,30,31,32:B1,2,4,5,7,8,9,11,12,13,21",   # 4/4 · c2e1 15 · c3e1 19 · c3e2 19
            "W:W18,23,24,25,28,29,31,32:B2,3,4,5,6,7,8,12,14",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W20,21,22,23,25,29,30,31:B1,4,5,6,8,9,11,15",   # 4/4 · c2e1 15 · c3e1 19 · c3e2 19
            "W:W20,21,22,24,25,29,31,32:B1,2,3,4,5,12,14,15",   # 4/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W13,21,26,28,29,30,32:B2,6,10,12,14,16",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W18,19,23,28,29,30,31,32:B2,4,5,7,8,9,12,21",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 20
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,15",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W21,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,12,18",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,25,27,29,30,32:B2,3,4,5,6,7,10,12,14",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W18,19,28,29,30,31,32:B1,4,8,9,10,11,12,22",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W20,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,13,21",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W18,20,21,26,28,29,30,31,32:B1,2,4,5,6,7,10,11,12",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W19,21,24,26,27,28,29:B2,4,8,12,14,16,18",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W21,24,25,26,28,29,30,31,32:B1,2,3,4,6,8,11,12,14",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,15",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W18,21,22,26,27,28,29,30,31,32:B2,3,4,5,8,10,11,12,13",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W21,24,25,26,27,28,29,30,31,32:B1,3,4,5,8,9,10,11,15,16",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W5,19,22,23,25,26,27,28,29,30,32:B1,2,3,6,8,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W20,21,22,24,25,26,29,30,31,32:B1,2,3,4,5,8,10,13,15",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W19,21,26,27,28,29,30,32:B2,3,4,7,8,10,12,13,14",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W21,22,23,24,25,28,29,31,32:B1,2,3,4,5,7,8,11,12,14",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W14,20,25,26,27,28,29,31,32:B1,2,3,4,5,10,11,12,16",   # 4/4 · c2e1 15 · c3e1 18 · c3e2 19
            "W:W13,20,21,24,25,28,29,31:B3,4,5,6,8,15",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 20
            "W:W21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,9,11,12,14,15",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W18,21,23,25,26,28,29,30,31,32:B1,3,4,5,6,10,11,12,13,16",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W19,23,25,29,30,31,32:B1,4,5,7,8,12,13",   # 4/4 · c2e1 15 · c3e1 18 · c3e2 19
            "W:W21,22,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W21,27,28,29,30,31,32:B1,2,3,4,5,10,12,22",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W12,13,15,18,21,22,26,29:B1,2,3,4,6,9,24",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 20
            "W:W18,22,23,24,25,28,29,32:B2,4,7,8,11,12,13,15",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W17,22,24,25,28,29,30,31,32:B2,3,4,5,6,8,9,11,12,23",   # 4/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W15,20,25,26,29,30,31,32:B1,2,4,5,7,8,21",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 20
            "W:W19,21,23,24,29,30,31,32:B2,3,4,8,12,13,14,20",   # 4/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W18,19,20,21,25,26,29,30,31,32:B1,2,3,4,5,7,8,9,11,12",   # 4/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W18,19,21,28,29,30,31,32:B2,4,5,8,9,11,12,13",   # 4/4 · c2e1 11 · c3e1 20 · c3e2 20
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,15",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 18
            "W:W21,22,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,10,13,16",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 19
            "W:W17,20,25,26,27,28,29,31,32:B1,2,4,5,6,11,12,15,18",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 19
            "W:W14,18,21,24,25,26,27,29,30,31,32:B1,3,4,5,8,13,16",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 20
            "W:W21,23,24,27,28,29,30:B2,4,8,11,12,14,15",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 19
            "W:W19,20,21,22,27,29,30,31,32:B1,2,3,4,5,7,10,12,13",   # 4/4 · c2e1 11 · c3e1 20 · c3e2 20
            "W:W20,21,25,26,28,29,30,32:B2,3,4,8,9,11,13,14,18",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 18
            "W:W18,21,23,25,26,28,29,30,31,32:B1,2,4,5,6,10,11,12,14,16",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 20
            "W:W21,22,23,24,27,28,29,30,31,32:B1,2,3,4,5,11,12,13,15,20",   # 4/4 · c2e1 11 · c3e1 20 · c3e2 20
            "W:W12,20,21,22,25,26,29,30,31:B1,2,3,4,5,9,11,13,14",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 18
            "W:W11,21,22,23,24,28,29,30,31:B1,2,4,6,7,9,10,12",   # 4/4 · c2e1 11 · c3e1 20 · c3e2 20
            "W:W18,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,21",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 19
            "W:W11,21,23,24,26,28,29,30,31:B1,2,3,4,6,9,10,12",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 19
            "W:W18,21,25,26,27,28,29,30,31,32:B1,2,4,5,6,8,10,12,13,16",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 19
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,8,11,12,13,15",   # 4/4 · c2e1 13 · c3e1 19 · c3e2 19
            "W:W12,20,21,25,26,27,28,29:B1,2,3,4,9,14,15,18",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 19
            "W:W13,21,23,24,25,27,28,29,31,32:B1,2,3,4,6,8,9,10,11,12",   # 4/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W20,23,25,27,28,29,30:B1,4,7,11,14,21",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 18
            "W:W20,22,25,26,29,30,31,32:B1,2,3,4,5,8,18,21",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 20
            "W:W17,18,19,24,28,29,30,31,32:B1,3,4,6,8,9,11,12,15",   # 4/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W13,18,21,23,25,26,27,29,30,31,32:B1,2,3,4,5,8,10,12,20",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W13,19,24,25,26,27,29,30,31:B2,3,4,5,8,10,11,12",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,20,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,11,12,16",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W14,20,25,27,28,29,31,32:B1,4,8,11,12,13",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W15,20,25,26,27,29,30,32:B1,2,4,5,8,11,21",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W13,21,25,28,29,30,31,32:B1,2,3,4,6,7,8,12,17,20",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 19
            "W:W21,25,28,29,30,31,32:B1,2,3,4,8,12,13,20",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W19,21,24,25,27,29,30,31,32:B1,2,3,4,5,8,12,13,18",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W20,21,25,26,28,29,30,32:B1,2,3,5,9,10,11,12",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,21,22,28,29,30,31,32:B1,2,3,4,10,11,12,13,14",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,27,28,31:B2,3,4,5,7,9,13,20",   # 4/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W19,20,22,24,26,28,29,30,32:B3,4,6,8,10,11,12,13,21",   # 4/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W20,21,25,27,28,29,32:B2,3,4,7,8,12,14",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W18,21,23,24,27,28,29,30,31,32:B2,3,4,5,6,7,8,11,12,14",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W17,24,27,29,30,31,32:B1,2,4,5,9,12,15",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,15",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W21,22,23,24,27,28,29,30,31,32:B1,2,3,4,6,8,9,11,12,14",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W13,17,20,21,22,25,26,27,28,32:B1,4,6,7,8,10,11,14,15,19",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W19,21,22,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,15",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W18,21,25,26,27,28,29,31,32:B1,2,4,5,6,7,8,10,12,20",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,21,24,25,26,28,29,30,31:B2,3,4,5,6,10,12,14,15",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W19,21,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,9,11,12,18",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 20
            "W:W10,19,26,29,30,31,32:B1,3,4,12,13,20,21,22",   # 4/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W12,21,23,25,26,27,29,31,32:B1,2,3,4,5,7,8,15",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W18,19,20,21,23,25,29,30,31,32:B2,3,4,5,6,7,8,9,11,12",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,21,22,23,24,25,26,27,28,30,31,32:B1,3,4,5,6,7,8,9,10,11,12,13",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W12,20,21,22,25,28,29:B2,3,4,6,13,14,18,24",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 19
            "W:W14,17,18,22,24,25,27,30,31,32:B1,5,7,8,9,10,11,12,13,20,23",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,24,25,29,30,31,32:B1,2,3,7,9,11,12,22",   # 4/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W14,19,27,29,30,31:B5,6,11,12,17,21,22",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 17
            "W:W19,20,21,22,25,29,30,31:B1,2,3,4,5,10,12,14",   # 4/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W20,21,22,23,24,25,28,29,30,31:B1,3,4,5,6,8,9,10,15",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,21,22,23,24,29,30,31,32:B1,2,3,4,5,8,9,12,14",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W15,19,21,22,24,29,30,32:B1,2,3,4,5,8,12,18",   # 4/4 · c2e1 16 · c3e1 17 · c3e2 17
            "W:W19,20,21,22,23,24,28,31,32:B2,4,7,8,10,11,12,13,14",   # 4/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,12,13,18,21",   # 4/4 · c2e1 11 · c3e1 19 · c3e2 19
            "W:W15,19,20,21,23,29,31,32:B1,2,3,4,8,12,13,14",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W19,21,22,25,26,29,30,31,32:B1,2,3,4,5,6,7,9,15",   # 4/4 · c2e1 9 · c3e1 20 · c3e2 20
            "W:W18,20,21,22,25,26,28,29,30,32:B1,2,3,4,5,6,8,10,13,19",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W14,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,8,11,12,18",   # 4/4 · c2e1 9 · c3e1 20 · c3e2 20
            "W:W18,19,21,23,27,28,29,30,31:B2,3,4,5,7,8,12,14,16",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W21,23,24,25,26,28,29,30,31:B2,3,4,5,7,8,10,12,13,16",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W18,21,27,28,29,30,31:B3,4,5,6,7,8,9,12,19",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 20
            "W:W13,20,21,25,29,30,31,32:B1,2,3,4,5,11,12",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W20,21,22,28,29,30,31:B1,2,3,4,5,12,24",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 20
            "W:W19,21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W13,21,23,25,27,29,30,31,32:B1,2,3,4,5,8,12,15",   # 4/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W20,21,22,23,28,29,30,31:B1,2,3,4,5,12,15",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W19,26,27,29,31,32:B1,2,3,4,5,12,20,22,25",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W18,22,23,27,29,30,31:B4,5,7,8,11,13,15,16",   # 4/4 · c2e1 11 · c3e1 19 · c3e2 19
            "W:W20,21,23,25,28,29,30,31,32:B1,2,3,4,5,7,8,12,15",   # 4/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W12,21,22,23,29,30,31,32:B1,2,3,4,5,10,15",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 20
            "W:W21,24,29,30,31,32:B3,4,6,11,12,13,14",   # 4/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W13,21,25,26,27,29,30,31,32:B1,2,3,4,5,8,11,12",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W21,25,29,30,31,32:B1,2,3,4,5,6,10,11,13,17",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 19
            "W:W17,21,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,14",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W13,14,18,23,25,27,29,30,31,32:B1,2,3,4,8,11,12",   # 4/4 · c2e1 9 · c3e1 20 · c3e2 20
            "W:W18,21,22,23,25,28,29,30,31,32:B2,4,5,6,8,9,10,12,13,16",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 18
            "W:W18,20,21,22,30,31,32:B2,4,5,11,12,13,15,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 20
            "W:W12,20,21,25,26,28,29,30,31:B1,2,3,4,5,14,15,18",   # 4/4 · c2e1 9 · c3e1 20 · c3e2 20
            "W:W11,12,20,21,22,24,25,28,29,30:B1,2,3,4,14,17",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 19
            "W:W20,21,23,25,26,28,29,30,31,32:B1,2,4,5,6,8,9,10,12,14",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W20,21,26,28,29,30,31,32:B1,2,3,4,7,8,9,13,25",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 20
            "W:W13,20,21,22,28,29,30,31,32:B4,5,6,7,9,10,11,12,14,15,16",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W19,21,22,23,25,27,28,29,31,32:B1,2,4,8,9,10,12,13,14,16",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W14,20,24,25,29,30,31,32:B1,3,4,5,8,9,11,13,15,21",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W21,23,24,28,29,30,31,32:B2,3,4,8,11,12,13,14",   # 4/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W17,18,20,22,29,30,32:B1,5,7,9,10,11",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W17,18,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,13,16",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W20,22,23,26,28,29,30,31,32:B1,2,4,5,10,11,12,13,16",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W15,19,21,24,25,29,30,31,32:B1,2,3,4,5,8,12,14,17",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,27,29,30,32:B1,2,3,4,5,9,15,16,23",   # 4/4 · c2e1 15 · c3e1 15 · c3e2 18
            "W:W18,20,21,22,25,26,29,31:B1,4,5,8,10,11,14,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,22,27,28,29,30,31:B1,2,3,4,5,6,12,19",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 20
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,10,12,13,16",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,20,22,23,29,30,31,32:B1,2,4,8,11,13,15,16,28",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,21,22,24,25,26,27,28,29,30,32:B1,2,3,4,5,7,8,9,10,12,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W13,21,23,24,25,29,31,32:B2,3,4,6,9,10,14,20",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W19,21,23,26,27,28,29,30,31:B1,3,4,6,8,12,13,14,16",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W10,13,15,19,23,27,29,30,31:B2,3,8,12,14,16,20",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W15,21,24,25,28,30,31,32:B1,4,5,10,12,13",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W18,23,24,28,29,30,31,32:B2,4,5,7,8,9,12,17",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W15,21,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,12,14",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,21,24,25,27,29,30,31,32:B2,3,4,5,8,9,11,12,14",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W17,19,24,25,26,27,29,30,31:B2,3,4,5,6,8,11,12",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W11,12,13,14,20,22,29,31:B2,3,4,5,28",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W18,21,22,24,25,29,31,32:B1,2,3,4,10,12,13",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W18,21,23,28,29,30,31,32:B1,2,4,8,9,11,12,13",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,15",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 18
            "W:W13,21,22,26,28,29,30,32:B2,5,6,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W19,21,22,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W18,20,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,13,15,16",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,27,29,30,32:B1,3,4,5,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W14,18,24,26,28,29,30,31,32:B2,3,4,5,6,7,8,12,13",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,12,27",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W19,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,15",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,10,13,17",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W12,20,23,25,26,28,29,30,31,32:B1,2,3,4,5,8,10,13",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W13,21,23,27,29,30,31:B2,3,4,5,8,12,15,K32",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,24,25,26,28,29,30,32:B2,3,4,6,8,11,13,14,18",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,22,24,25,29,30,31,32:B1,2,3,7,9,11,12,13",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,19,20,25,26,27,29,30,31,32:B1,2,3,4,6,7,8,11,14,21",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:WK1,14,18,22,25,28,29:B2,3,5,9,13,27",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 17
            "W:W11,12,13,20,21,24,25,28,29,30:B1,2,3,4,18",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W17,20,21,24,28,29,30,31:B1,3,4,5,9,12,14,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 20
            "W:W19,21,25,27,28,29,30,31,32:B1,2,3,4,8,9,11,12,14",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,22,23,25,26,27,29,30,31,32:B1,2,3,4,5,7,8,9,12,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W15,18,23,28,29,30,31,32:B2,3,4,5,7,8,12,13,21",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W21,22,25,28,29,30,31,32:B1,2,3,4,5,9,12,15,23",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W18,21,22,23,25,28,29:B1,2,3,4,5,7,11,27",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,9,12,16",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W21,22,23,24,25,26,28,29,30,31,32:B1,2,4,5,6,7,8,9,10,12,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,25,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,15",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W17,20,21,23,25,27,28,29,31,32:B1,2,3,4,5,7,8,10,12,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W14,18,19,22,24,27:B2,4,5,11,12,20",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,21,22,25,26,28,29,30,31,32:B1,4,5,6,8,9,10,11,12",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 18
            "W:W17,18,22,25,27,29,30,31,32:B1,2,3,4,5,7,8,12,13,26",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W14,20,21,25,26,28,29,30,31,32:B1,2,3,4,6,8,10,11,15,16",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W9,21,23,25,28,29,30,31,32:B1,2,3,4,5,11,12,13,27",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W20,21,23,29,30,31,32:B2,4,5,8,9,10,12,22",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W13,20,21,25,28,29,31:B3,4,5,6,8,24",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,20,21,22,23,27,28,29,30,32:B1,2,3,4,5,7,10,11,12,15",   # 4/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,11,12,23",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,26,29,30,31,32:B1,2,3,4,5,9,10,12,16",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W12,20,21,22,23,24,25,28,29,31,32:B1,3,4,5,7,8,9,10,11,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,22,23,24,30,31:B1,4,8,11,13,14,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,22,25,28,29,30,31:B4,6,9,10,13,14,19",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,23,25,28,29,30,31,32:B1,2,3,4,5,9,11,12,22",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W13,20,21,23,27,29,30:B1,2,4,7,22",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,23,29,30,31,32:B1,3,4,5,7,11,12,13",   # 4/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,20,21,23,25,27,28,29,31,32:B1,2,3,4,5,7,8,10,11,16",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W18,19,23,26,28,29,30,31,32:B1,3,4,7,8,11,12,13,21",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W18,20,21,22,25,29,31,32:B1,2,3,8,10,12,13",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W5,12,22,25,26,29,30,31,32:B1,2,3,4,6,8,13,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W15,21,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,12,14",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,23,25,26,28,29,30,31:B1,2,3,4,5,9,10,15,24",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W12,20,21,22,23,24,25,28,29,30,32:B1,3,4,5,6,7,9,11,14,15",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,23,26,27,28,29,30,32:B1,2,3,4,5,8,10,12,13",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W19,21,24,28,29,30,31,32:B2,3,4,5,9,11,12,13,23",   # 4/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14,15",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W19,21,22,24,25,29,30,31,32:B1,2,3,4,6,8,9,12,14",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 18
            "W:W17,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,12,13,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W12,17,21,23,25,29,31,32:B2,3,4,5,6,10,19",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W20,21,23,29,30,31,32:B1,4,6,8,9,11,12,22",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W19,20,23,25,28,29,30,31,32:B1,3,4,5,7,8,11,12,13,14",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 19
            "W:W18,21,22,26,28,29,30,31,32:B1,2,4,5,8,9,11,12,15",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 17
            "W:W20,24,26,27,29,30,31,32:B1,2,3,4,5,8,11,12,13,21,25",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 18
            "W:W13,14,20,25,27,28,29,30,31,32:B2,3,4,5,7,9,11,12,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W20,21,22,25,26,28,29,31,32:B1,2,4,5,8,9,10,13,14",   # 4/4 · c2e1 9 · c3e1 19 · c3e2 19
            "W:W21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,12,22",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 20
            "W:W18,21,25,26,28,29,30,31,32:B1,3,4,5,6,8,10,12,13",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W18,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,17",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 19
            "W:W21,24,29,30,31,32:B4,5,8,9,13,16,18",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W20,21,22,28,29,30,31,32:B1,3,4,5,8,9,10,12,24",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W20,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,11,12,14",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 17
            "W:W16,24,25,26,28,29,32:B2,3,4,5,10,14,23",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W16,19,24,25,28,29,32:B2,3,4,5,10,18",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W17,21,22,23,24,27,28,30,31,32:B2,3,4,5,7,8,9,10,11,13,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W10,22,26,28,29,30,31,32:B1,3,4,5,6,8,11,12,20",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,26,28,29,30,31,32:B1,2,4,5,8,9,10,11,12",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W17,20,22,23,25,26,28,29:B2,3,4,6,10,11,15",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,11,12,13,21",   # 4/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W15,18,21,28,29,30,31,32:B2,3,4,5,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 19
            "W:W17,21,22,26,28,29,30,31,32:B1,2,4,5,6,7,8,13,19",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,4,5,6,7,8,10,12,13",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 17
            "W:W20,21,22,23,24,25,26,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,15",   # 4/4 · c2e1 13 · c3e1 17 · c3e2 17
            "W:W20,21,22,23,24,25,26,28,29,30,31:B1,2,3,4,5,6,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W21,24,25,27,29,30,31,32:B1,2,3,4,5,9,11,12,22",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:WK3,18,20,21,23,29,30,32:B1,2,4,5,7,9,10,11",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 17
            "W:W15,18,20,21,29,32:B1,2,3,4,12,13",   # 4/4 · c2e1 9 · c3e1 19 · c3e2 19
            "W:W13,17,21,22,23,24,25,26,27,28,32:B1,2,3,4,7,8,10,15,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W20,21,22,23,28,29,30,31:B1,2,4,5,11,13,15",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W12,20,21,22,23,25,27,29,30:B3,4,5,6,7,9,11,13,14",   # 4/4 · c2e1 9 · c3e1 19 · c3e2 19
            "W:W20,21,25,26,28,29,30,31,32:B1,2,3,4,5,7,9,15,19",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W15,19,20,22,24,25,29,30,31:B1,3,4,5,8,10,12,13",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 18
            "W:W19,21,22,23,25,29,30,31,32:B1,2,3,4,5,6,10,11,12,13",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 17
            "W:W21,22,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,12,13,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W20,22,23,24,25,26,29,30,31,32:B1,2,3,4,8,9,10,12,13,15,21",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W17,21,24,26,27,28,29,30,31:B1,2,3,4,11,15,16,18,20",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W21,22,23,25,26,28,29,30,31,32:B1,2,4,5,6,9,10,11,12,16",   # 4/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W14,19,20,23,24,27,29:B2,4,5,7,8,11,12",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W17,22,23,24,25,27,28,29,30,31,32:B2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,20,21,22,25,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W20,21,23,24,26,28,29,31,32:B1,2,3,4,9,11,12",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 17
            "W:W21,22,24,25,26,27,29,30,31,32:B1,2,4,5,6,8,9,10,12,20",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,20,21,22,23,25,28,29,30,31,32:B1,2,3,4,5,6,7,9,11,12,15",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,15",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,12,23",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,21,22,26,27,28,29:B5,6,7,8,10,11,13,17,20",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,8,9,12,14",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,20,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W16,19,21,22,25,27,29,30:B1,4,5,6,7,10,12,14",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W15,19,21,24,25,26,29,30,32:B1,2,3,4,5,6,8,12,14",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,21,23,27,28,29,30,31,32:B2,3,4,5,7,9,10,12,17",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,11,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W11,21,22,25,29,30,31,32:B1,2,3,4,5,9,10,27",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W17,20,21,23,25,29,30,31,32:B1,2,4,5,6,8,11,14,16,28",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W13,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,15,16",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W9,17,21,22,23,25,28,29,30,31:B4,11,16,20",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W17,21,22,24,28,29,30,31,32:B1,2,3,4,5,8,10,11,12",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W5,17,18,22,24,25,29,31,32:B1,2,3,4,10,11,13,16",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W15,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,17",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W21,22,23,24,25,27,28,29,31,32:B1,2,3,4,5,6,7,8,11,12",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,19,21,23,28,29,30,31,32:B1,2,4,8,10,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W21,22,23,25,28,29,30,31,32:B1,2,3,4,5,9,12,15,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W20,21,23,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W21,22,23,24,25,27,28,29,31,32:B1,2,3,4,5,7,11,12,15,16",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W18,19,20,21,24,29,30,32:B2,3,4,6,7,8,11,13,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W23,25,26,29,30,31,32:B1,2,3,4,5,10,12,13,24",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 18
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,26,28,29,30,32:B1,2,3,4,6,8,12,13,14,16",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W20,24,25,26,28,29,30,31,32:B1,3,4,5,7,9,11,12,13",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W19,21,22,23,27,29,30,31,32:B1,2,3,4,5,11,12,13,24",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,9,12,15",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W17,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W20,21,22,23,25,29,31,32:B1,2,3,4,5,10,12,14,24",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 19
            "W:W21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W18,19,20,24,25,26,29,31:B3,4,8,9,12,13,14",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,16",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W20,22,23,24,25,27,29,32:B2,4,9,10,11,12,13,16",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12,14",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W14,15,22,25,26,29,30,32:B1,2,3,4,8,12,13,16",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W19,21,26,27,28,29,30,31,32:B1,2,3,4,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W19,20,21,22,25,26,27,29,31:B1,2,5,9,10,11,12,13,14",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,19,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,12,13",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,7,8,9,10,11,12,13",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W14,18,24,25,28,29,30,31,32:B1,2,3,4,5,7,8,9,16",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,21,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,11,12,14",   # 4/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W13,15,18,19,21,22,26,29:B1,2,3,4,6,9,16,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 18
            "W:W21,22,24,27,28,29,30,31,32:B1,2,3,4,6,8,9,11,12,23",   # 4/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W16,20,21,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,18",   # 4/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,17",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W17,24,27,29,30,31,32:B1,3,4,8,9,11,12,22",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 17
            "W:W19,21,22,25,26,27,28,29,30,32:B1,2,3,4,6,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W13,17,20,21,22,26,27,28,30,32:B1,4,6,7,8,9,10,11,15,19",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W21,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,13,15",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W14,19,23,29,30,31:B5,6,12,16,17,21,22",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W19,21,22,24,30,32:B1,2,3,4,5,12,15",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W18,21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W14,19,24,29,30,31,32:B4,5,6,8,12,13,18,21",   # 4/4 · c2e1 14 · c3e1 15 · c3e2 16
            "W:W12,17,20,25,26,27,28,29,31,32:B1,2,3,4,5,6,11,15,18",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,15,20",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W23,24,25,27,28,29,31,32:B2,3,4,7,8,11,12,13,26",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W19,20,21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W17,21,22,23,25,28,29,30,31,32:B1,2,3,4,5,7,9,10,15,16",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,13,16",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W21,23,24,25,26,27,28,29,31,32:B1,2,4,7,8,9,11,12,13,14",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W15,18,19,28,29,30,31,32:B4,5,6,7,8,12,13,21",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W21,22,25,26,27,29,30,31,32:B1,2,5,6,7,8,9,11,12,16,20",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W12,25,26,28,29,31,32:B1,3,4,6,7,8,13,18",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,9,12,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W17,20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,15",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W17,21,22,23,24,26,27,28,29,32:B1,2,3,4,5,9,10,12,13,16,20",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W16,19,20,22,25,26,29,30:B2,5,6,7,10,11,12,13,21",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W18,21,24,28,29,30,32:B2,3,4,5,9,12,13,23",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W5,12,18,26,29,30,31,32:B1,2,3,4,6,8,17",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W18,19,23,24,27,28,29,31,32:B1,3,4,5,7,8,10,11,12",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W20,21,22,24,26,30,31,32:B1,2,3,4,8,9,13,16",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W21,22,23,25,26,29,30,31,32:B1,2,5,7,8,9,10,11,12,16,20",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W25,29,30,31,32:B1,2,3,4,5,6,11,12,15,27",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W17,21,25,26,28,29,30,31:B2,3,4,5,6,10,12,14,24",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,13,19",   # 4/4 · c2e1 9 · c3e1 18 · c3e2 18
            "W:W13,17,18,22,29,30,31,32:B2,4,5,6,7,9,12,15,16",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 18
            "W:W21,22,24,25,26,28,29,30,31,32:B1,2,3,4,8,10,12,13,14,15",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,14",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W20,21,22,23,24,25,26,29,30,31,32:B1,2,3,4,5,6,8,9,11,12,15",   # 4/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W13,20,24,28,30,31:B4,5,8,9,11,15,19,K32",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 17
            "W:W21,24,25,27,28,29,30,31,32:B1,2,3,4,5,8,11,12,14",   # 4/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W21,22,24,25,26,27,28,30,31,32:B1,2,3,4,5,6,7,13,15,19",   # 4/4 · c2e1 9 · c3e1 17 · c3e2 18
            "W:W5,21,22,25,28,29,30,31:B2,3,4,6,8,10,20",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 18
            "W:W21,23,24,25,27,28,29,30,31,32:B1,2,4,6,7,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W18,19,21,25,27,28,29,30,31,32:B1,2,3,4,5,6,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W18,19,22,23,24,25,26,29,30,32:B1,2,4,5,8,9,12,13,14,20,21",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W15,21,23,24,25,27,29,30,31,32:B1,3,4,5,6,7,8,11,12,17",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,27,28,29,30,31,32:B1,2,3,4,5,8,9,12,14,15",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W12,18,21,23,24,25,28,29,30,31,32:B2,3,4,5,6,8,10,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W21,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,11,16",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W5,15,19,23,24,25,26,28,29,30,32:B1,2,3,4,6,8,12,13,14",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,18,21,22,26,28,29,30,31,32:B1,3,4,5,6,7,9,11,12,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W21,25,26,28,29,30,31:B1,4,5,6,8,12,13,24",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W19,23,25,26,29,30,31:B1,3,4,5,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,22,24,25,26,27,29,30,32:B1,2,3,4,7,8,12,13,15,16,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,12",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W19,20,25,27,28,29,30,31,32:B1,3,4,5,7,8,9,11,12,13",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,14,16",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W19,20,21,25,28,29,30,31,32:B1,2,3,4,8,9,12,14,18",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,12,13,24",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 18
            "W:W23,24,28,29,30,31,32:B1,3,4,8,9,11,12,22",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 16
            "W:W18,21,22,23,26,28,29,30,31,32:B1,3,4,6,9,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W10,15,17,19,23,27,29,30,31:B2,3,8,9,12,16,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,21,23,25,27,29,31,32:B2,3,4,6,9,10,14,16",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 17
            "W:W13,17,18,21,22,28,29,30,31,32:B1,3,4,5,6,9,11,12,15,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W19,20,21,25,27,28,29,30,31,32:B2,3,4,7,8,10,11,12,13",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 17
            "W:W21,22,24,25,27,28,29,31,32:B1,2,3,4,5,7,11,12,15,23",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 18
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W19,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,19,20,23,28,29,30,31,32:B1,3,4,5,7,8,11,12,13,21",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W18,20,21,23,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,13,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,20,24,27,28,29,30:B3,4,8,9,10,11,21,22,26",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W13,21,23,25,26,27,29,30,31,32:B1,2,3,4,5,8,12,19,20",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,12,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,24,28,29,30,31,32:B1,4,8,9,14,15,19",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,23,25,28,29,30,31,32:B1,2,3,4,5,8,10,11,13,21",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,20,21,22,25,28,29,31:B1,2,3,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,23,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,12",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W19,20,21,25,27,29,30,31,32:B1,3,4,5,7,8,10,13,14,18,28",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,21,22,28,29,30,31,32:B1,2,4,5,6,7,9,12,13,19",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,21,22,23,25,27,28,29,32:B1,2,3,4,5,7,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,27,28,29,30,31,32:B1,3,4,5,6,7,8,11,12,14",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W17,20,23,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,14",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,21,24,27,28,29,30,31,32:B2,3,4,5,7,8,9,11,12",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W21,23,24,29,30,31,32:B2,3,4,5,9,10,12,22",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 18
            "W:W19,21,25,27,28,29,30,31,32:B1,2,3,4,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W18,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,5,6,7,8,9,10,11,12,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,21,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,12,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W11,12,22,23,24,25,29,30:B4,5,6,9,10,13,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 18
            "W:W21,22,23,27,28,29,30,31,32:B1,2,3,4,5,11,12,13,20,24",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 18
            "W:W17,21,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W15,18,19,24,29,30,31,32:B4,5,6,8,11,12,13,21",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,21,23,24,25,27,28,29,31,32:B1,2,3,4,5,7,8,10,11,12",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,14,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,21,24,25,26,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,15",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W12,17,21,23,25,27,28,29,30,31,32:B1,2,3,5,6,7,8,9,10,15,20",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,22,24,25,26,28,29,30,32:B1,2,3,4,5,8,10,13,14",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W19,21,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,12,18",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 16
            "W:W18,19,22,24,26,27,28,29,30,32:B1,3,4,5,8,9,11,12,13,14,21",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W18,22,23,24,25,26,27,28,30,31,32:B1,2,3,4,5,6,7,8,12,16,21",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W20,21,23,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,22",   # 4/4 · c2e1 9 · c3e1 17 · c3e2 18
            "W:W17,19,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W13,21,22,23,24,27,28,29,30,31,32:B2,3,4,5,6,7,8,9,10,11,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W10,17,20,26,29,30,31,32:B1,2,3,9,12,25",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W13,17,21,24,25,30,31:B2,3,4,6,10,14,18,20,23",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W18,20,21,22,23,25,28,29,30,31,32:B2,4,5,6,7,8,9,10,12,13,16",   # 4/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,12,24",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 17
            "W:W13,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,12,15,18",   # 4/4 · c2e1 9 · c3e1 17 · c3e2 17
            "W:W17,21,22,23,24,26,27,28,29,32:B1,2,3,4,7,8,10,13,14,16,20",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W21,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,10,13,23",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W18,19,21,23,24,25,27,29,30,31,32:B1,2,4,5,6,8,10,12,13,16,20",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W20,21,23,24,25,26,27,28,29,31:B1,2,3,4,5,8,10,11,12,15,22",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W17,20,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W10,20,24,25,28,29:B1,2,3,4,12,22",   # 4/4 · c2e1 9 · c3e1 17 · c3e2 17
            "W:W5,15,18,19,20,25,26,28,29,30,32:B1,2,3,4,6,8,12,13,21",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W17,20,21,22,24,25,26,27,29,30,31,32:B1,2,3,4,5,8,9,10,11,12",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W13,18,19,21,22,25,28,29,30,31,32:B2,4,5,8,9,11,12,20",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,16",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W15,18,19,20,27,29,30,31:B4,5,8,11,12,13,14,21",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W12,20,21,22,24,25,26,28,29,31,32:B1,2,3,4,5,8,9,10,11,15",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,14",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,12,15",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W18,20,24,25,28,29,30,31,32:B1,3,4,5,9,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W20,21,23,26,27,28,29,30,32:B1,2,4,8,10,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W14,23,24,28,29,30,31,32:B1,2,3,4,10,12,13,15",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W21,22,23,24,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W17,21,22,23,26,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,12,13,20",   # 4/4 · c2e1 9 · c3e1 17 · c3e2 17
            "W:W17,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,24",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W20,21,23,24,25,26,28,29,30,31,32:B1,3,4,5,8,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W17,18,20,22,25,28,29,31:B1,2,3,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W17,21,25,27,28,29,31,32:B1,2,3,4,5,6,8,16,24",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 19
            "W:W15,17,19,20,25,26,29,30,31,32:B1,2,3,8,9,12",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W17,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,24",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W15,18,21,25,27,28,29,31,32:B1,2,3,4,7,9,13,20,23",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W13,21,23,25,27,28,29,30,31,32:B1,2,4,5,6,7,8,12,15",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W14,20,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,11,12",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W18,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,12,14",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W12,21,25,26,27,28,29,30,32:B1,2,3,4,5,6,8,13,18",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W21,22,25,26,28,29,30,31:B1,2,3,4,5,6,9,12,27",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 15
            "W:W13,18,23,24,25,26,27,28,30,31,32:B1,2,3,4,6,8,9,10,12,16,21",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W13,15,26,28,29,30,31,32:B2,3,4,5,6,8,12,20",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W18,21,23,25,28,29,30,31,32:B1,2,3,4,5,8,14,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W19,20,21,22,25,29,30,31:B1,3,4,5,6,9,10,12",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W13,15,21,22,28,29,32:B3,4,5,6,7",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W19,20,21,22,25,26,28,29,30,32:B1,2,3,4,5,10,11,13,14",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W21,22,23,24,25,27,28,29,31,32:B1,2,4,8,9,10,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W15,17,21,22,26,28,29,30:B1,2,3,4,5,6,12,13",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W18,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12,16",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 15
            "W:W18,20,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,12,13,21",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W13,17,20,21,23,27,28,29,30,31,32:B1,2,3,4,6,8,9,10,12,14,15",   # 4/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,4,5,6,7,8,9,10,12",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W14,17,18,21,22,28,30,31:B1,5,7,8,9,10,11,12,13,27,K32",   # 4/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W17,22,23,25,26,28,29,30,31,32:B1,2,4,5,8,9,10,12,13,16",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 17
            "W:W20,21,22,23,24,25,26,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W14,18,22,23,25,26,27,29,30,32:B3,5,6,7,8,9,12,13,16,19,20",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W11,21,22,24,25,27,28,29,32:B1,2,3,4,5,6,9,15,19,K30",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W13,20,24,26,28,29,30,31:B2,5,6,8,9,11,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W19,21,24,25,29,30,31,32:B1,2,4,10,12,13,14,18",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W21,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,12,15",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W17,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,18",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,18,22,23,24,25,26,27,28,29,30,32:B1,2,3,4,5,7,8,9,11,13,15,20",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 15
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W21,24,25,K26,27,28,29,30,31,32:B1,3,5,8,14,15,20",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 17
            "W:W17,18,21,24,28,29,30,31,32:B1,2,3,4,5,8,11,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W13,19,21,24,25,29,32:B3,4,6,7,9,10,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,22,23,24,29,30,31:B4,5,8,10,11,13,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,25,26,28,29,30,31:B2,3,4,5,7,8,9,10,12",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W19,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,7,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,18,19,20",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 18
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,24,25,26,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W13,24,27,29,30,31,32:B4,7,11,12,15,18,20,21",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W13,21,22,24,25,26,29,30,31,32:B1,2,4,5,6,10,11,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W19,22,23,24,25,28,29,30,31,32:B1,2,3,4,8,10,11,12,13,16,21",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W12,20,21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,20,21,23,24,25,28,29,30,31,32:B1,2,3,4,5,6,7,10,11,12,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,20,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W15,20,21,23,24,29,31,32:B1,2,3,4,8,9,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,13,16",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W19,20,21,29,30,31,32:B4,5,7,8,9,10,12,22",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W17,20,22,23,25,26,27,28,29,30,31:B1,2,3,5,6,9,10,11,12,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,13,19",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,22,24,25,26,27,28,29,30,32:B1,2,3,4,5,6,7,8,12,13,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W23,25,27,28,29,30,31:B1,2,3,4,5,8,9,10,12,21,22",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 15
            "W:W19,21,22,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,23,24,28,29,30,31,32:B2,3,4,5,8,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W17,18,21,22,23,27,29,31,32:B1,2,3,4,5,8,11,13,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W13,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,6,8,9,10,11,12",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 16
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 17
            "W:W17,18,20,22,23,25,28,29:B3,4,6,9,10,11,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,18,20,21,22,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W19,21,22,23,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W13,21,25,26,27,28,29:B2,3,4,5,11,18",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 18
            "W:W13,18,20,21,25,26,27,28,29,30,31,32:B2,3,4,5,6,8,9,10,11,12",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W17,18,21,22,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,12,24",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,19,23,24,27,29,30,31:B1,2,4,8,9,10,12,20",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,23,24,26,28,29,30,31,32:B1,2,3,4,7,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,22,24,25,27,28,29,32:B2,4,7,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,24,26,28,29,30,31,32:B1,2,3,4,7,8,12,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,4,5,6,7,8,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,22,23,26,28,29,30,31,32:B1,3,4,9,11,12,13,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W15,20,21,26,27,28,29,30,31,32:B1,2,3,4,8,12,13,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W15,20,21,24,25,29,30,31,32:B1,2,3,4,6,8,12,14,17",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W12,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,13,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,20,21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,22,23,24,25,28,29,30,31,32:B2,3,4,5,7,8,9,11,12,13,14",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W17,21,24,25,27,28,29,30,31,32:B1,3,4,5,9,10,11,12,15,19",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W19,21,23,25,26,28,29,30,31:B2,3,4,5,8,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W19,23,26,28,29,30,31,32:B1,4,8,10,11,12,13,21",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W19,21,22,23,24,25,26,27,28,29,32:B2,3,4,6,7,10,11,12,13,14,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,22,23,30,31,32:B1,2,4,8,13,14,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W20,21,23,25,26,27,28,29,30,31,32:B1,2,3,4,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W12,17,20,21,23,25,27,29,31:B1,2,3,4,5,8,10,15",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,12,24",   # 4/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W21,22,23,24,25,28,29,30,31,32:B1,2,3,4,7,8,9,10,14",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W16,20,21,25,26,27,28,29,31,32:B1,2,3,4,5,6,7,11,18",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,20,21,23,24,25,26,28,29,31,32:B1,2,3,4,5,8,10,11,12,13,15",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 17
            "W:W18,21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,11,12,14,15,16",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W14,21,22,23,25,26,27:B5,7,8,11,13,15,20",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W18,22,23,26,28,29,31,32:B4,8,9,10,11,12,13,16,21",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W17,20,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,13,15",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,21",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,14",   # 4/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W17,18,19,28,29,30,31,32:B1,2,3,4,8,9,10,12",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W11,12,13,17,20,22,29,31:B2,3,4,5,24",   # 4/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W15,22,26,27,28,29,30,31,32:B1,2,4,5,6,7,8,12,13,21",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W18,20,25,26,29,30,31,32:B1,2,4,8,9,11,12,15,21",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W21,22,23,24,25,27,28,29,30,31:B1,2,3,4,5,7,8,10,12,13,15,20",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W12,20,21,25,26,27,28,29,31,32:B1,2,3,4,5,6,10,11,18",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W12,20,21,22,23,24,25,29,30,31,32:B1,2,3,4,7,8,9,10,11,13",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W20,21,22,25,28,29,30,31:B1,2,3,4,5,9,10,12,24",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W12,18,20,21,23,24,25,29,30,31,32:B1,2,3,4,7,8,9,11,13,14",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W18,19,21,22,23,24,27,29,30,31,32:B1,4,5,6,7,8,10,12,13,16,20",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W18,21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W17,21,23,25,27,28,29,30,32:B4,5,6,8,9,11,15,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W20,21,22,23,24,28,29,30,31,32:B1,3,4,6,7,8,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W19,20,21,22,25,26,27,28,29,31,32:B1,2,3,4,5,8,9,10,11,12,13",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W19,20,25,28,29,30,31:B1,3,4,5,9,11,12,21",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W13,21,24,28,29,30,31,32:B1,2,4,6,8,12,16,18",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W18,21,25,26,28,29:B1,2,3,4,11,13",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W14,19,20,23,24,25,27:B2,4,5,7,8,12,16",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 16
            "W:W18,21,22,25,26,28,29,30,31,32:B1,2,4,5,6,7,8,9,10,12",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W21,23,24,25,27,28,29,30,31,32:B1,2,3,4,7,8,9,10,11,12,22",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 16
            "W:W21,22,23,24,25,28,29,30,31,32:B1,2,3,4,5,8,9,10,12,14",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W14,21,25,30,31,32:B2,4,6,8,11,12,17,27",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 18
            "W:W21,23,24,25,26,27,28,29,31,32:B1,2,3,4,5,6,7,8,11,12,22",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W15,20,21,25,28,29,31:B1,2,3,4,5,12,27",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W21,24,28,29,30,31,32:B1,4,5,8,10,15,19",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,16,23",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 18
            "W:W5,13,18,23,25,27,29,30,31,32:B2,3,4,6,8,12,16",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 16
            "W:W12,20,22,23,25,26,27,28,31:B3,4,7,8,11,13,14,17",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 16
            "W:W17,18,22,23,25,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,27",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W13,19,20,21,25,26,27,28,29,31:B3,4,5,6,8,10,11,12,18",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W17,20,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,13,15",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W8,13,20,21,28,29,30,31,32:B1,2,4,6,7,14,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,15",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W14,18,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,10,12,13",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,13,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W14,18,21,22,23,24,28,29,30,32:B1,2,3,4,5,6,8,9,12,20",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W20,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,6,7,11,12,13,14,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W12,21,22,23,24,25,29,31,32:B1,2,3,4,7,8,13,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W17,18,20,21,26,27,28,29,30,31,32:B1,2,3,5,6,7,8,9,10,11,12",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:W21,22,25,26,27,28,29,30,31:B1,2,3,4,5,6,9,10,12,24",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 16
            "W:W16,20,21,25,27,29,30,31,32:B1,3,4,5,7,8,13,14,15,18,28",   # 4/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W18,21,22,24,25,27,28,29,32:B1,2,3,4,5,7,11,15,20",   # 4/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W18,20,21,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12",   # 4/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W13,17,18,19,22,23,26,27,28,30,32:B2,5,6,7,8,9,10,11,12,20,21",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 16
            "W:W12,17,19,20,21,24,25,28,29,31,32:B1,3,4,7,8,9,10,11,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,11,12,23",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W17,21,24,27,28,29,30,31,32:B1,2,3,4,7,8,9,11,12",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W13,17,20,21,24,26,28,29,30,31,32:B1,4,5,6,7,9,10,11,12,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W18,21,23,24,25,26,28,29,30,31,32:B1,3,4,5,7,8,9,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,19,21,24,28,29,30,31,32:B1,2,3,4,9,10,12",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 17
            "W:W19,21,22,23,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,20,25,28,29,30,31,32:B1,2,3,4,5,8,11,13,15,21",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,14,16",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W19,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,14,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 15
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,18,19,22,23,24,25,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,13,14,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,9,10,12,14,24",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 15
            "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,21,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,12,14,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W9,22,26,28,29,30,31,32:B4,5,8,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,23,24,25,29,31,32:B1,2,4,5,6,8,10,11,12,14",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,23,24,25,28,29,30,32:B1,3,4,5,6,7,9,10,11,15,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,19,20,21,23,24,25,29,31,32:B1,2,4,5,8,9,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 15
            "W:W17,20,21,22,23,25,27,28,31,32:B3,4,5,6,7,9,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W16,19,21,22,24,25,29,30:B1,4,5,6,7,10,12,17",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W17,20,21,23,25,27,28,29,30,32:B1,2,3,4,5,7,8,10,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W14,17,18,22,24,27,29,30,31,32:B1,4,5,7,9,10,11,12,13,20,23",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,29,30,31,32:B1,3,4,5,8,10,12,14",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W20,21,22,23,24,25,26,28,29,30,31:B1,2,3,4,5,8,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W19,20,21,25,29,30,31,32:B2,4,5,10,12,13,14,18",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W19,20,21,22,24,25,26,29,31,32:B1,2,4,5,6,7,8,9,10,16",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 16
            "W:W20,21,22,25,29,30,32:B1,2,4,5,6,11,12,13,18,19",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W15,17,21,24,25,26,29,30,31:B1,2,3,5,8,9",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,21,23,24,29,30,31,32:B1,4,5,8,10,14,15,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W14,15,22,23,25,29,30,32:B1,2,3,4,8,12,13,20",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W12,15,20,21,22,25,28,29,30,31,32:B1,2,3,4,6,7,9,11,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,22,24,25,29,30,31:B1,2,3,4,5,6,20",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W16,20,21,22,25,26,28,29,30,32:B1,2,3,4,5,10,13,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,15,20",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W13,17,20,23,24,25,26,29,30,31,32:B1,4,5,6,7,9,10,11,12,16",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 16
            "W:W18,19,20,21,22,23,25,28,29,30,31,32:B1,3,4,5,6,8,9,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,20,21,23,24,25,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W19,21,24,27,29,30,31:B3,4,5,8,11,12,14,20",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,21,23,24,25,27,28,29,30,31,32:B2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13,23",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W14,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,19",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,23,26,27,28,29,32:B3,4,8,9,12,14,17,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W20,21,22,23,26,29,32:B4,5,11,12,13,14,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W14,20,25,28,29,30,31,32:B1,3,4,5,6,8,11,13,15,21",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W20,21,22,27,28,29,30,31:B1,2,3,4,5,12,14,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W21,22,25,26,27,28,29,30,32:B1,2,3,4,6,8,9,10,18,19",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 15
            "W:W21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,13,14,19",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W18,19,21,22,23,26,27,29,30,31:B2,3,4,5,10,12,13,16,20",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W17,20,21,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,14,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,13,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W14,18,23,24,28,29,30,31,32:B2,3,4,5,7,8,10,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W15,19,21,25,26,27,29,30,31,32:B1,2,3,4,5,8,9,11,12,13",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W23,25,26,28,29,30,31:B1,3,4,5,7,10,12,13,24",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W17,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,11,14,16",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W20,22,24,26,27,28,30,31:B1,2,3,4,8,9,12,13,15,21",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,21,22,23,24,26,27,29,30,31:B2,3,4,5,8,10,13,16,20",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W20,21,22,23,25,26,29,32:B4,5,7,9,11,12,13,14,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,20,21,22,23,24,25,29,30,31,32:B1,3,4,5,8,9,11,12,13,15,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,18,22,23,24,25,28,29,30,32:B1,2,3,4,5,6,8,9,11,12",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W21,25,26,27,28,29,30,31:B2,3,4,5,7,8,9,12,13,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W20,21,22,23,25,28,29,31:B2,4,5,6,11,13,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W18,19,22,23,24,25,26,27,29,30:B1,4,5,7,8,9,12,13,14,20,21",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W19,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:WK3,14,18,24,27,28,29,30,31,32:B1,4,5,6,8,9,12,16,22",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W17,20,21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,22",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W18,20,21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W15,20,21,22,25,26,28,29,30,32:B1,2,3,4,5,6,8,13,14,19",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,12,24",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,21,23,24,25,26,28,29,30,31,32:B2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W17,19,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,14,15",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,21,22,24,25,27,28,29,30,31,32:B2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W20,21,25,29,30,31:B2,3,4,5,7,9,19,22",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 15
            "W:W19,21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,12,18",   # 4/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W17,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W20,21,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,15,19",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W15,21,22,23,25,27,28,29,31,32:B1,2,3,4,5,6,7,8,12,20",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,18,21,22,26,28,29,30,31,32:B1,2,4,5,6,8,9,11,12,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W13,21,22,23,25,26,28,29,30,31,32:B1,2,4,5,7,8,12,20",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,12,14,15",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 15
            "W:W19,20,21,22,23,29,30,31,32:B1,3,4,5,6,7,10,12,13",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,4,5,6,8,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,21,23,24,28,29,30,31,32:B2,3,4,5,7,8,9,11,12",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,25,27,29,31,32:B1,2,3,4,5,10,12,14,15",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W21,24,26,27,28,29,30,31,32:B1,2,3,4,5,8,12,13,18",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 15
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,15",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 14
            "W:W18,20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,7,9,10,11,12,13,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,12,13,23",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 16
            "W:W17,20,21,22,26,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,23",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W18,19,20,21,22,28,29:B4,5,7,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,11,23",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,18,22,25,26,27,29,30,31,32:B1,2,3,4,5,7,8,12,13,19",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W20,22,25,26,27,29,30,31:B1,3,4,9,12,13,15,21",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W15,21,25,27,28,29,30,31,32:B1,2,3,4,6,7,9,19,20",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W18,19,21,22,23,25,26,28,30,31:B1,3,4,5,6,8,9,11,13,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W13,17,20,24,29,30,31,32:B2,5,6,7,8,11,15,16,18",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,22",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12,15",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W20,21,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,15,22",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:WK1,19,20,26,28,29,32:B4,8,11,12,13,14,18",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 14
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,19,21,22,24,25,26,27,28,31,32:B1,2,3,4,6,7,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W18,19,21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,13,16",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 14
            "W:W17,21,24,28,29,30,31,32:B1,3,4,5,7,8,15,19",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W13,17,18,19,22,23,27,28,30,31,32:B1,2,6,7,8,9,10,11,12,20,21",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W18,20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W18,19,22,23,25,26,28,29,30,32:B1,2,4,5,8,9,12,13,14,16,21",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W14,20,21,27,28,29,31,32:B4,6,8,11,12,13",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 16
            "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W15,21,24,25,28,29,30,31,32:B1,2,3,4,6,8,9,12,14",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,21,25,26,27,28,29,30,31,32:B1,2,4,5,6,8,10,11,12,18",   # 4/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,11,16",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W18,23,27,28,29,30,31:B1,2,3,4,5,9,10,11,12,21",   # 4/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W17,18,20,21,22,24,25,28,29,30,32:B1,2,4,7,8,9,10,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W19,21,22,23,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,21,22,23,24,27,28,29,31,32:B1,2,3,4,6,8,9,11,12,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,21,25,27,28,29,30,31:B1,2,3,4,5,7,18,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,20,22,24,28,29,30,31,32:B2,3,4,8,10,11,12,13,21",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,23,25,27,29,30,31,32:B1,3,4,5,7,8,9,10,14,18,28",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W21,22,23,24,25,27,28,29,32:B1,2,3,4,5,7,8,12,14,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 15
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W7,12,22,23,24,25,29,30:B4,5,6,9,10,15,17",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,13,19",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:WK2,19,20,21,22,23,27,28,29,30,31,32:B1,4,5,7,8,10,11,12",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 16
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,20,21,27,28,29,30,32:B2,3,4,5,7,8,9,12",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 15
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,18,21,22,24,26,27,28,29,30,31,32:B2,3,4,5,6,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,4,5,6,7,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,24",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W15,17,18,22,23,25,27,28,31:B2,3,5,8,9,13,16,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,24,26,28,29,30,31,32:B2,3,4,5,6,7,8,10,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,25,28,29,30,31,32:B1,2,3,4,5,7,8,11,14,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,10,11,12,18",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,20,21,25,26,27,28,29,30,31,32:B1,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W14,20,21,24,26,27,28,29,31,32:B1,2,3,4,5,11,12,18",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:WK1,20,21,22,23,24,25,26,28,32:B3,5,9,11,12,15,16,19",   # 4/4 · c2e1 11 · c3e1 11 · c3e2 16
            "W:W20,21,25,28,29,30,32:B1,2,3,5,9,11,12,22",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W18,19,21,22,23,25,26,28,29,30,31,32:B1,2,3,5,6,7,8,10,11,12,13,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,18,19,25,26,28,29,32:B1,2,3,4,9,10,12,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 15
            "W:W20,21,22,23,25,28,29,30,31,32:B1,2,4,5,6,7,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,15,K18,20,21,22,26,28,29,30,32:B1,4,5,6,7,9",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 16
            "W:W13,17,20,21,23,25,26,29,30,31,32:B1,3,4,6,7,8,9,11,16",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 14
            "W:W18,22,23,24,25,26,28,29,30,32:B1,2,4,5,8,9,11,12,13,14,21",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,10,11,12,13,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,21,22,23,25,26,27,29,30,31,32:B1,2,5,6,7,8,9,11,12,14,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,19,22,25,26,28,29,30,31,32:B1,2,3,4,5,8,10,12,13,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,24,28,29,30,31,32:B1,3,4,6,7,8,10,12,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,15,18,28,29,30,31,32:B2,3,4,5,6,8,19,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,23,28,29,30,31,32:B1,4,7,8,9,11,12,22",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W17,20,21,23,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,19,21,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,19,20,21,22,24,25,28,29,30,31,32:B1,2,4,5,6,7,8,10,12,14,15,18",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,25,28,29,31,32:B1,2,3,4,5,10,12,15,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,20,21,25,29,30,31,32:B1,3,4,8,11,15,18,19",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 14
            "W:W12,18,20,22,23,26,27,28,29,31:B3,4,5,7,8,9,11,13,17",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W19,21,22,24,25,27,29,30,31,32:B1,2,4,5,6,10,11,12,14,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,22,29,30,31,32:B4,5,8,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,20,22,23,28,29,31,32:B2,4,5,6,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,25,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,14,16,24",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 14
            "W:W20,21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,16,23",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 14
            "W:W19,21,23,24,25,28,29,30,31,32:B1,3,4,5,7,8,9,10,11,12",   # 4/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W13,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W5,K10,11,16,20,21,25,28,29,30:B1,2,4,23,K31",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,18,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,13,20",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,18,20,24,25,26,27,28,29,30,31,32:B1,3,4,5,6,7,8,9,10,12",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,19,21,22,23,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,24,25,27,28,29,30,32:B1,2,3,4,8,9,10,11,12,13,14,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,21,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,18,21,22,23,25,27,30,31,32:B1,4,5,7,8,10,28",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,20,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,15,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W21,22,23,25,26,27,28,29,30,31:B1,2,3,4,5,6,9,10,12,15",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,25,26,27,30,31,32:B1,3,4,5,6,7,8,10,11,14,28",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,20,21,22,24,26,27,28,29,30:B1,2,5,6,8,11,12,15,16",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,21,22,26,28,29,30,31:B1,2,3,4,5,6,8,13,19,27",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 18
            "W:W18,20,21,25,27,28,29,32:B2,3,4,5,7,8,12,14",   # 4/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,26,28,29,32:B1,2,3,4,5,8,10,12,15",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 13
            "W:W20,21,22,25,29,32:B1,2,4,5,6,12,13,19",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 14
            "W:W21,22,24,26,27,28,29,30,31:B1,2,3,4,11,14,15,16,20",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W19,21,26,27,28,29,32:B3,4,8,12,13,14,17,20",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 13
            "W:W20,22,24,27,28,31:B1,2,3,4,8,9,12,13,15,K16",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 14
            "W:W14,20,23,25,27,28,29,30,31,32:B1,2,3,4,5,7,9,11,12,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W19,21,24,25,26,29,30,32:B1,2,3,4,5,6,12,14,15",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 14
            "W:W21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,24",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 14
            "W:W13,20,24,27,29,30,31,32:B4,5,8,11,12,15,18,19",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W13,18,21,22,24,27,28,29,30,32:B2,3,4,5,6,11,12,15,16,20",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 13
            "W:W19,20,21,22,24,28,29,30,31:B1,2,3,4,5,9,12,14,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 16
            "W:W18,20,21,24,25,26,28,29,30,31,32:B1,3,4,5,6,7,10,11,12,13,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W17,20,21,22,23,26,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,14",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,13",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W13,19,21,22,25,28,29,30:B2,3,4,6,9,12,17",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 17
            "W:W21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,13,14",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W18,19,20,21,22,23,24,25,29,30,31,32:B1,3,4,5,6,8,9,11,12,13,15,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W17,18,20,21,22,26,28,29,32:B1,2,3,4,5,8,10,12,19",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 14
            "W:W19,20,22,24,25,26,29,30,31,32:B1,2,3,4,9,10,11,12,13,15,21",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W14,18,20,25,28,29,30,31,32:B1,2,3,4,5,7,9,12,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W21,22,23,24,25,27,28,29,30,31,32:B1,2,4,5,6,7,8,9,11,12,14",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W15,17,18,22,25,26,27,28,31:B2,3,4,5,9,13,16,20",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 14
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,5,6,7,8,9,10,11,12,16",   # 4/4 · c2e1 11 · c3e1 13 · c3e2 13
            "W:W20,21,22,23,27,30,31:B1,4,7,8,13,14,15",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,16",   # 4/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W19,20,21,22,23,25,26,29,30,32:B1,2,3,4,5,7,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W19,20,21,22,23,27,29,32:B2,8,10,11,12,13,14,16",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 13
            "W:W13,18,21,23,25,27,29,30,31,32:B1,2,3,4,7,8,12,17",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W17,20,21,22,24,25,27,28,29,30,32:B1,2,3,4,8,9,10,11,12,13,15,23",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,20,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W21,22,23,24,26,27,28,29,31:B1,2,3,4,5,11,13,15,20",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W17,18,20,22,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,10,11,13,15,16",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 14
            "W:W21,22,25,28,29,30,31:B2,3,4,5,8,9,10,11,18",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 17
            "W:W13,17,20,21,23,25,26,27,28,29,32:B1,2,3,4,6,9,10,11,14,15,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,19,21,23,25,27,28,29,30,31,32:B1,2,3,4,5,8,9,11,12,14,17",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 14
            "W:W18,19,21,24,28,29,30,31,32:B1,2,3,4,5,8,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W13,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,22",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W20,21,23,25,27,28,29,30,31,32:B1,3,4,5,7,8,11,12,13,15,17",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W18,19,21,23,25,28,29,30,31,32:B1,2,4,5,6,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W12,20,21,22,25,27,28,29:B1,2,3,4,13,14,15,18",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:W18,20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W17,19,20,21,25,27,28,29,31:B1,3,4,8,9,10,11,12",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 14
            "W:W13,18,20,21,22,28,29,30,31,32:B1,2,3,4,5,6,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,21,22,25,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,19",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W20,21,23,24,25,28,29,30,31,32:B2,3,4,7,8,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W19,20,21,23,28,29,31:B1,2,3,4,7,8,12,17",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W14,18,21,22,25,26,27:B5,7,8,11,15,17,20",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:WK2,17,18,21,22,27,28,29,30,31:B1,5,7,8,10,11,12,15,20",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 13
            "W:W17,18,22,23,24,26,27,29:B1,2,3,9,12,13,16,20,K30",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W19,21,23,25,28,29,30,31,32:B1,2,4,5,7,8,11,12,13,14",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,28,29,30,31,32:B1,2,4,6,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W18,21,22,24,25,28,29,30,32:B1,2,3,4,6,7,8,9,12,13,16",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W13,20,21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,14,18",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W5,15,19,23,25,26,28,29,30,31,32:B1,2,3,4,6,8,10,12,13,27",   # 4/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:W17,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,15,16",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,20",   # 4/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W7,13,17,20,24,29,30,31,32:B1,2,4,5,10,11,12,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W19,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13,16",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 12
            "W:W13,19,20,21,22,28,29,30,31,32:B2,5,6,7,8,9,10,11,12,14",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 12
            "W:W21,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,20",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W17,18,20,22,23,25,27,28,29,30,31,32:B1,2,3,4,6,8,9,10,11,13,15,16",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W21,22,24,25,26,29,30,31,32:B1,2,3,4,5,6,9,15,16",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W21,22,24,26,27,28,29,30,31,32:B1,2,3,4,5,8,11,12,13,18",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W18,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,12,13,16,17",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W17,20,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:WK3,20,21,23,25,29,30,32:B1,2,4,5,6,7,10,11,22",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W18,20,25,26,27,28,29,31,32:B1,2,3,5,7,8,9,11,12,17",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,16",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W19,20,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,14,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 13
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,12,16",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W13,21,24,25,26,27,28,29,30,31,32:B1,2,3,4,7,8,9,10,12,14,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W20,21,22,25,27,28,29,31,32:B1,2,3,4,5,10,11,12,14,24",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W20,21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,11,12,15,22",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 14
            "W:W22,23,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,13,14,16,24",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 16
            "W:W13,17,19,21,24,29,32:B3,4,6,9,10,14,15",   # 4/4 · c2e1 11 · c3e1 12 · c3e2 12
            "W:W13,20,21,22,23,27,28,29,30,31,32:B1,2,3,4,6,8,9,10,11,12,14",   # 4/4 · c2e1 9 · c3e1 13 · c3e2 13
            "W:W20,21,22,24,25,26,28,29,30,32:B1,2,3,4,5,6,8,11,13,27",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 14
            "W:W15,21,24,25,26,27,28,29,30,31,32:B2,3,4,6,7,8,12,14,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 13
            "W:W20,24,25,28,29,30,31,32:B1,2,3,4,6,8,9,11,13,16,19,22",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 14
            "W:W12,18,19,20,21,22,23,29,30,31,32:B2,3,4,5,8,9,10,11,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W13,18,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,11,12,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 13
            "W:W19,20,21,22,23,27,28,29,30:B1,4,7,8,9,11,12,13",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,20,21,23,24,25,28,29,30,31,32:B2,3,4,5,7,8,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W13,21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,12,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,20,21,25,27,29,30,31,32:B1,2,3,4,8,9,12,13,18",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W13,21,24,25,27,29,30,31,32:B1,2,4,5,11,12,15,18,20",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,20,21,22,24,29,30,32:B2,3,4,6,7,8,11,12,13",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,20,21,22,25,27,28,29,30,31,32:B1,3,4,5,6,7,8,9,10,11,12",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W20,21,22,25,28,29,31:B1,2,3,4,5,12,18,24",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 16
            "W:W14,20,21,22,25,26,32:B5,7,8,11,12,13,15,19",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W20,21,22,25,28,29,30,31,32:B1,2,3,4,5,6,7,12,14,24",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,18,21,22,23,24,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,13,16,20",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,19,21,22,23,28,29,30,31,32:B1,2,4,5,6,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W21,22,23,24,25,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,12,13,20",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,28,29,30,31,32:B1,2,4,5,8,10,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W21,22,23,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,14,24",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 13
            "W:W13,20,21,22,26,28,29,30,31,32:B2,4,5,6,7,8,9,10,11,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,21,23,24,25,26,27,28,29,30,32:B1,3,4,5,6,8,9,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,18,19,20,24,25,26,28,29,30,31,32:B1,3,4,5,6,7,9,11,12,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,21,22,23,24,25,27,28,29,30,32:B1,3,4,5,8,9,10,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,20,22,24,25,26,29,31:B3,4,8,9,10,12,13",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 13
            "W:W14,18,20,21,22,26,28,29:B1,7,8,11,12,13,19",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,21,22,23,27,28,29,30,32:B4,5,8,9,10,11,15,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,21,22,23,24,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W15,18,19,20,29,30,31,32:B4,5,8,9,11,12,13,21",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 13
            "W:W21,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W13,19,20,21,25,29,30,31:B2,3,4,6,9,10,12,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W20,21,22,25,28,29,30,31,32:B1,2,3,4,5,6,7,9,12,18",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W20,21,23,25,26,27,28,29,31,32:B1,2,3,4,5,8,10,12,14,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,21,22,23,24,25,28,29,30,31,32:B1,2,4,5,7,8,9,10,12,13,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W14,20,21,27,28,29,31,32:B1,3,4,8,12,13,25",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 13
            "W:W20,21,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,9,11,12,15,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,19,21,22,23,24,25,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,13,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,6,8,9,10,12,13,14,20",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,19,21,26,27,28,29,30,31,32:B1,2,3,4,5,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W14,18,19,20,22,23,26,27,28,29,31:B3,4,5,7,8,9,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,20,21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,14,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W17,20,21,22,23,26,27,28,29,30,31,32:B1,2,3,4,5,8,9,10,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W13,20,21,22,24,28,29,30,31,32:B4,5,6,7,9,10,11,12,14,15,23",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,10,11,12,13,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W12,22,25,26,27,29,30,31,32:B1,2,3,4,6,7,8,13,14,23",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 14
            "W:W19,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W21,23,24,25,26,29,30,31,32:B1,2,4,6,11,12,13,14,16",   # 4/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W15,18,19,21,23,25,26,27,28,29,31,32:B1,2,3,4,5,8,9,11,12,14,17,20",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,20,21,23,25,27,28,29,31,32:B1,2,3,4,5,6,7,8,15,16",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 13
            "W:WK2,21,24,25,27,28,29,30,31,32:B1,3,5,8,10,11,15,19,20",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 13
            "W:W18,21,23,24,25,26,29,30,31,32:B1,2,4,5,6,11,12,13,14,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W19,20,21,22,25,26,28,29,31,32:B1,2,3,4,5,10,11,12,14",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 12
            "W:W13,21,22,23,27,28,29,30,32:B4,5,8,9,10,11,15,20",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 12
            "W:W14,18,20,26,27,28,29,30,31,32:B1,2,3,5,7,8,9,10,11,12",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,20,22,24,28,29,30,32:B2,3,4,5,9,10,13,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,18,20,22,25,26,28,29:B2,3,4,9,10,11,15",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 12
            "W:W9,K13,17,18,21,25,28,29,31:B1,5,7,10,11,12,16,20,K32",   # 4/4 · c2e1 11 · c3e1 11 · c3e2 11
            "W:W18,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,14,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W13,19,20,21,25,27,28,29,30,31:B1,3,4,5,8,10,11,12,18",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,18,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,13,20",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W21,22,23,24,25,29,30,32:B2,4,5,8,9,12,13,14,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,14",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W21,22,25,27,28,29,30,31:B2,3,4,5,7,8,9,12,13,19",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,20,21,22,23,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,13,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W16,17,20,21,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,18",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,19,21,22,26,27,30,31:B1,2,3,4,5,7,8,10,12,13",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,21,22,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,10,13,19",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W18,19,21,22,25,29,31:B3,4,5,6,9,12,14",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W18,21,23,24,25,27,28,29,30,31,32:B1,2,4,5,6,7,8,11,12,13,14",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,16",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W7,11,20,21,25,27,28,29,32:B1,2,4,5,6,12,15,19,K26",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,18,20,21,22,23,24,25,26,27,29,31:B1,5,6,7,8,9,10,11,12,13,15,16",   # 4/4 · c2e1 11 · c3e1 11 · c3e2 11
            "W:W16,20,22,24,25,26,28,29,30:B2,5,6,7,8,10,11,13,15,21",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W13,20,21,22,23,24,28,29,30,31,32:B1,2,3,4,6,8,10,11,12,14,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W21,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,12,15",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W15,17,22,23,25,27,28,29,31,32:B1,2,3,4,5,7,8,9,12,20",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W19,21,22,23,26,28,29,30,31,32:B1,3,4,7,8,10,11,12,13,17",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,18,19,21,22,23,24,26,27,28,29:B1,2,3,4,5,9,11,12,13,14,20",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 12
            "W:W17,20,21,23,25,26,28,29,30,31:B2,3,4,5,7,8,10,12,14",   # 4/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,11,14,15,16",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 13
            "W:W20,21,22,23,25,26,29,30,32:B1,2,3,4,5,7,10,11,14,19",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 12
            "W:W11,21,22,24,25,27,29,32:B1,2,3,4,12,13,14",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W13,19,21,22,25,26,28,29,30,31,32:B1,2,4,5,8,11,12,20",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W20,21,22,24,25,26,29,32:B3,4,5,6,11,12,13,14,15",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W13,17,18,20,21,25,26,29,30,31,32:B1,3,4,6,7,8,9,11,19",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 12
            "W:W20,22,23,24,25,26,28,29,30:B2,4,5,6,7,10,11,13,15,19,21",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W20,21,22,23,24,28,29,30,31,32:B2,3,4,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W17,20,21,22,23,24,27,29,30,32:B1,2,3,4,5,7,10,11,15,16",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W18,19,20,21,26,28,29:B1,4,7,10,11,12,13",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W20,21,22,23,25,27,28,29,31,32:B1,2,3,4,5,10,11,12,14,15",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W18,21,22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,14",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W12,18,20,22,24,25,28,29,30,32:B1,2,4,7,8,9,13,19",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 14
            "W:W19,21,22,24,25,26,27,28,29,31,32:B1,2,3,4,5,6,8,9,10,12,15",   # 4/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W17,20,22,24,25,26,27,28,29,30:B2,4,5,6,7,10,11,13,14,15,19",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,15",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W13,20,21,23,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,11,12,14",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W13,17,19,20,21,28,29,30,31:B2,3,4,6,7,10,12,14,16,18",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W19,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,6,7,8,12,13,14,15",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 11
            "W:W20,21,25,26,29,30,32:B2,4,5,8,9,14,16",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W11,17,19,21,25,29,31:B4,5,6,9,10,12,18",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 12
            "W:W19,21,23,27,28,29,30,32:B3,4,6,8,11,12,14,17",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,23",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 12
            "W:WK7,14,18,21,27,28,29,31,32:B1,4,5,6,8,12,13,22,K30",   # 4/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W10,17,20,21,23,25,26,29,30,31,32:B1,2,3,4,7,8,9,11,12,14",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 11
            "W:W13,14,20,24,26,29,30,31,32:B1,2,4,5,6,8,12,15,18",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 11
            "W:W18,19,20,21,23,24,28,29,31:B1,4,5,6,8,10,11,12,14,22",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W12,20,21,22,25,26,28,29,30,32:B1,2,3,4,5,10,13,14,19",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W18,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,7,8,9,10,11,13,16",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W18,19,21,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,16",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W10,18,19,21,22,23,24,26,27,28,29:B1,2,3,4,5,11,12,13,14,20",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 11
            "W:W20,21,22,25,26,27,28,29,31,32:B1,2,3,4,5,6,8,9,10,12,24",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 12
            "W:W17,19,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,12,13,15",   # 4/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W18,21,22,23,24,26,27,28,29,30,32:B1,3,4,5,8,9,10,11,12,13,14",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 10
            "W:W12,19,20,21,22,24,25,28,29,30,32:B1,3,4,5,6,9,10,11,14,15",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 10
            "W:W12,20,21,22,23,25,26,28,29,30:B1,2,3,4,5,13,15,18,19",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 10
            "W:W20,21,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,14,15",   # 4/4 · c2e1 9 · c3e1 10 · c3e2 10
            "W:W15,18,21,23,25,26,27,29,30,31,32:B1,2,3,4,5,7,8,9,10,12,20",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 10
            "W:W19,21,22,23,25,27,29,30,31,32:B1,2,3,4,6,7,8,12,14,15",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 10
            "W:W18,19,20,21,22,23,26,27,29,30,31:B1,4,5,6,7,8,9,11,12,14,15",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 10
            "W:W17,18,20,21,22,23,25,26,27,29,31:B1,5,6,7,8,9,10,11,12,13,16,24",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W21,22,24,30,31,32:B1,2,3,4,7,8,13,16,18,23",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W18,24,25,26,28,29,30,31,32:B1,2,3,4,5,8,12,13,15",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:WK1,9,20,24,26,29,32:B4,11,12,16,21,22",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W15,19,20,24,25,26,29,31:B3,4,8,9,12,14,17",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W20,21,22,25,26,28,29,32:B3,4,5,6,10,11,12,13,14",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W19,21,25,27,29,30,31,32:B1,2,4,9,10,12,13,18",   # 4/4 · c2e1 9 · c3e1 9 · c3e2 9
            "W:W20,21,22,24,26,28,29,30:B1,2,3,4,5,6,12,27",   # 3/4 · c2e1 20 · c3e1 20 · c3e2 20
            "W:W22,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,21",   # 3/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W21,23,25,26,28,29,30,31,32:B1,2,4,5,10,11,12,13,16",   # 3/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W18,24,25,27,29,30,31,32:B1,3,4,5,6,8,9,11,12",   # 3/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W21,22,27,28,29,30,31,32:B1,2,3,4,5,6,10,16,24",   # 3/4 · c2e1 19 · c3e1 19 · c3e2 20
            "W:W15,21,24,25,26,28,29,30,31,32:B1,2,4,5,6,8,9,11,12,18",   # 3/4 · c2e1 18 · c3e1 20 · c3e2 20
            "W:W18,21,28,29,30,31,32:B2,3,4,5,11,12,13,14",   # 3/4 · c2e1 17 · c3e1 20 · c3e2 20
            "W:W12,21,23,24,25,27,28,29,30,31,32:B1,2,3,4,6,8,10,11",   # 3/4 · c2e1 17 · c3e1 20 · c3e2 20
            "W:W19,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,9,11,12,14",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W18,22,26,27,28,29:B5,6,7,8,11,13,17,20",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W23,28,29,30,31,32:B1,2,4,10,12,13,24",   # 3/4 · c2e1 17 · c3e1 19 · c3e2 20
            "W:W17,21,22,23,25,27,29,30,31,32:B1,2,3,4,7,8,10,12",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W19,21,23,24,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,12,13",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W14,15,18,22,25,29,30,32:B1,2,3,4,8,12,13,24",   # 3/4 · c2e1 17 · c3e1 19 · c3e2 20
            "W:W12,18,20,21,24,29,30,32:B2,3,4,7,8,9,11,13",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W21,28,29,30,31,32:B2,3,4,11,12,13,14",   # 3/4 · c2e1 18 · c3e1 19 · c3e2 19
            "W:W11,13,16,17,19,21,25:B4,5,6,10,12,18",   # 3/4 · c2e1 16 · c3e1 20 · c3e2 20
            "W:W20,21,25,29,30,31,32:B2,4,5,8,9,12,14",   # 3/4 · c2e1 16 · c3e1 19 · c3e2 20
            "W:W21,23,24,25,26,27,28,29,31,32:B1,2,3,4,5,8,10,11,12,13",   # 3/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W16,21,24,25,26,28,29,31:B1,2,3,4,5,10,14,15",   # 3/4 · c2e1 18 · c3e1 18 · c3e2 19
            "W:W20,25,26,27,28,29,31,32:B1,2,4,5,10,11,12,16",   # 3/4 · c2e1 17 · c3e1 19 · c3e2 19
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,12,16",   # 3/4 · c2e1 15 · c3e1 20 · c3e2 20
            "W:W21,24,27,28,29,30,31,32:B1,2,3,4,5,8,12,13,25",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W21,22,23,24,25,26,29,30,31,32:B1,2,3,4,5,6,9,10,12,15",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W17,21,22,23,24,29,31,32:B1,4,5,6,7,8,10,13",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 20
            "W:W20,23,24,25,28,29,30,31,32:B1,3,4,5,7,9,11,13,16",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W17,21,23,24,25,26,27,28,29,30,32:B1,2,3,4,5,7,8,9,10,12,15",   # 3/4 · c2e1 18 · c3e1 18 · c3e2 18
            "W:W13,17,21,25,30,31:B2,3,4,6,10,14,16,18,20",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 20
            "W:W24,28,29,30,31,32:B2,3,4,7,8,9,12,16,18",   # 3/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W21,22,23,28,29,30,32:B1,3,4,12,13,14,15",   # 3/4 · c2e1 15 · c3e1 20 · c3e2 19
            "W:W17,18,19,21,25,29:B1,2,3,5,8,11",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W20,21,23,24,26,27,28,29,31,32:B1,2,3,4,5,12,15",   # 3/4 · c2e1 15 · c3e1 20 · c3e2 19
            "W:W18,22,24,28,29,31,32:B2,3,4,5,10,11,12,13",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W21,23,26,27,28,29,30,31,32:B1,2,3,4,5,6,10,12,15",   # 3/4 · c2e1 16 · c3e1 19 · c3e2 19
            "W:W19,21,25,29,30,31,32:B1,2,4,6,12,13,16,23",   # 3/4 · c2e1 18 · c3e1 18 · c3e2 18
            "W:W24,28,29,30,31,32:B4,8,10,14,15,19",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 20
            "W:W12,25,28,29,30,31,32:B1,2,3,4,7,8,13,18",   # 3/4 · c2e1 15 · c3e1 19 · c3e2 19
            "W:W6,17,18,21,22,27,28,29,30,31:B1,4,5,7,10,11,12,15,20",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 19
            "W:W16,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,11,15",   # 3/4 · c2e1 18 · c3e1 17 · c3e2 18
            "W:W16,20,21,25,26,28,29,30,31:B1,2,3,4,5,10,15,18",   # 3/4 · c2e1 13 · c3e1 20 · c3e2 20
            "W:W14,16,22,27,29,30,32:B2,4,5,6,15,21",   # 3/4 · c2e1 14 · c3e1 20 · c3e2 19
            "W:W18,23,25,29,30,31,32:B3,4,5,8,10,11,13,16",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 19
            "W:W15,20,25,26,27,28,29,30,31,32:B1,2,3,4,8,9,12,13",   # 3/4 · c2e1 17 · c3e1 18 · c3e2 18
            "W:WK1,K2,27,29,32:B3,4,5,8,12,13,K18,21,22,28",   # 3/4 · c2e1 14 · c3e1 19 · c3e2 20
            "W:W19,21,22,25,29,30,31:B2,3,4,5,6,9,12",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W14,15,18,22,23,29:B1,2,5,8,9,12",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W20,21,22,24,29,30,31,32:B1,2,3,4,5,10,12,15",   # 3/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W18,21,22,25,28,29,31,32:B1,2,3,4,9,10,12",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W14,20,24,26,27,28,29,30,31,32:B1,2,3,4,5,8,12,15",   # 3/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,12,13",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W21,25,26,27,28,29,30,31:B1,2,4,5,8,9,10,24",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 20
            "W:W20,21,22,26,28,29,30,31:B1,2,3,4,5,10,12",   # 3/4 · c2e1 17 · c3e1 17 · c3e2 18
            "W:W11,21,23,24,28,29,30,31:B1,2,3,4,10,12,13",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W18,21,22,23,26,28,29,32:B1,2,3,4,9,13,16,20,K25",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W19,21,22,25,27,29,30,31,32:B1,2,3,4,5,6,7,10,12,13",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W17,20,22,24,30,31,32:B4,5,7,9,12,13,15",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W19,21,22,25,26,27,29,30,31,32:B1,2,3,4,6,8,10,11,12,14",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W17,18,22,24,25,27,28,29:B1,3,4,5,6,10,11,12,16",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W21,23,25,26,29,30,31,32:B1,2,3,4,6,8,10,11,12,20",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W17,20,21,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W17,20,21,22,23,27,28,29,31,32:B1,2,3,4,7,8,9,10,12,15",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W20,21,23,24,26,28,29,30,31:B1,2,3,4,5,6,10,12,15",   # 3/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W20,21,23,24,25,29,30:B2,4,7,8,9,13,14,15",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W12,13,15,17,18,21,26,29:B1,2,3,4,6,9,28",   # 3/4 · c2e1 12 · c3e1 20 · c3e2 20
            "W:W15,19,23,28,29,30,31:B1,4,5,7,8,9,17",   # 3/4 · c2e1 14 · c3e1 19 · c3e2 19
            "W:W13,17,21,22,23,24,25,26,28,31,32:B1,2,3,4,7,8,10,12,15",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W10,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,8,9,11,16",   # 3/4 · c2e1 16 · c3e1 18 · c3e2 18
            "W:W20,21,25,26,28,29,30,31,32:B1,2,4,6,8,10,11,15,16",   # 3/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W11,13,21,29,30,32:B4,5,6,14,18,19",   # 3/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W18,20,24,25,29,31,32:B1,2,3,10,11,12,13",   # 3/4 · c2e1 13 · c3e1 19 · c3e2 19
            "W:W21,23,28,29,30,31:B1,4,5,6,8,9,12",   # 3/4 · c2e1 16 · c3e1 17 · c3e2 18
            "W:W17,24,25,29,30,31,32:B1,3,5,7,9,11,16",   # 3/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W21,24,28,30,31,32:B4,10,11,15,18,19",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 20
            "W:W17,22,25,26,27,28,29,30,31,32:B1,2,4,5,6,8,10,12,13,16",   # 3/4 · c2e1 11 · c3e1 20 · c3e2 20
            "W:W19,20,21,27,29,30,32:B1,3,4,5,10,11,12,23",   # 3/4 · c2e1 17 · c3e1 17 · c3e2 17
            "W:W15,21,23,24,27,29,30,31:B2,4,8,11,12,13,14,20",   # 3/4 · c2e1 15 · c3e1 18 · c3e2 18
            "W:W6,20,21,25,26,28,29,30,31:B2,3,4,5,8,11,13",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 20
            "W:W12,21,23,24,25,28,29,30,31,32:B2,3,4,5,6,10,15",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W21,22,23,25,27,29,31,32:B1,2,3,4,9,10,12,14",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W25,28,29,30,31,32:B1,2,3,4,5,6,11,12,15,20",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:WK11,21,28,29,31,32:B1,4,5,8,12,13,18,22",   # 3/4 · c2e1 16 · c3e1 17 · c3e2 17
            "W:W15,21,23,24,27,28,29:B2,4,8,12,14,19,22",   # 3/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W21,24,26,27,28,29,31:B1,2,3,4,11,13,16,20",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W21,22,24,26,30,31,32:B1,2,3,4,9,13,15",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W18,21,23,27,28,29,30,31,32:B1,2,3,4,5,6,10,11,12",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,21,22,24,25,26,29,31,32:B1,2,4,5,9,10,11,13,14",   # 3/4 · c2e1 17 · c3e1 16 · c3e2 17
            "W:W20,21,25,26,28,29,30,31:B1,2,4,5,9,10,11",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,19,27,29,31,32:B1,2,3,4,5,12,20,K30",   # 3/4 · c2e1 16 · c3e1 17 · c3e2 17
            "W:WK1,14,15,18,22,25,28,29:B2,3,5,9,13,19,20",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W10,20,24,25,29,30,31:B1,3,4,12,17,21",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 18
            "W:W11,13,15,17,21,25:B4,5,6,10,18,19",   # 3/4 · c2e1 11 · c3e1 19 · c3e2 20
            "W:W18,20,22,24,26,27,28,29:B7,9,10,11,12,13,15,K25",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W15,20,21,25,28,29,30,31,32:B1,2,3,4,5,6,9,11,12",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W15,18,20,28,29,30,31,32:B3,4,5,7,8,11,12,13,17,21",   # 3/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W19,21,22,23,25,29,31:B3,4,5,6,9,10,12",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W20,21,22,24,25,27,28,29,30,31,32:B2,3,4,5,6,7,8,12,13",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W16,25,27,29,30,31,32:B1,2,4,7,8,15,21,28",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W18,20,21,29,30,31:B2,3,4,5,7,9,24",   # 3/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:WK10,11,19,22,29,30,32:B2,4,8,9,13,21,28",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W20,21,22,23,24,26,29:B5,8,11,13,14,15,16",   # 3/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W17,20,23,25,29,30,31,32:B1,2,4,8,9,11,15,16,28",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W17,19,23,24,29,30,31,32:B1,2,4,6,8,10,12,20",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W21,22,25,26,28,29,31:B6,8,9,10,13,14,19",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 19
            "W:W17,27,28,29,30,31,32:B2,3,4,8,9,11,15",   # 3/4 · c2e1 10 · c3e1 20 · c3e2 20
            "W:W17,20,21,23,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,15",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 18
            "W:W18,21,27,29,30,31:B2,3,4,5,9,11",   # 3/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W21,23,24,26,28,29,30,31:B1,2,3,4,5,6,10,15,19",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 19
            "W:W21,25,26,28,29,30,31,32:B2,3,4,5,7,8,9,10,12,13",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 18
            "W:W13,17,18,24,29,30,31,32:B4,5,6,7",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 19
            "W:W21,25,27,28,29,30,31,32:B3,4,5,6,8,9,12,19",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W19,20,21,22,29,30,31:B1,2,3,4,9,12",   # 3/4 · c2e1 16 · c3e1 14 · c3e2 19
            "W:W10,17,23,26,29,30,31,32:B1,3,4,12,13,14,20,22",   # 3/4 · c2e1 11 · c3e1 19 · c3e2 19
            "W:W18,23,26,27,28,29,31:B1,2,3,4,5,9,10,12,16,21",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W21,24,25,28,31,32:B4,11,14,15,18,19",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 18
            "W:W19,20,21,25,26,27,29,30,31:B1,3,4,5,6,7,12,14",   # 3/4 · c2e1 12 · c3e1 19 · c3e2 18
            "W:W21,22,28,29,30,31,32:B1,2,3,4,11,12,13,20",   # 3/4 · c2e1 13 · c3e1 18 · c3e2 18
            "W:W20,23,25,27,29,30,31,32:B1,2,3,4,7,8,11,21,28",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 17
            "W:W12,15,21,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,11,13",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W13,19,23,24,27,29,30,31:B1,2,4,8,9,12,14,20",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W20,21,22,25,28,29,30,31,32:B1,2,3,4,5,7,8,9,15",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W18,21,24,27,28,29,30,31,32:B2,3,4,5,8,10,11,12,13",   # 3/4 · c2e1 17 · c3e1 16 · c3e2 16
            "W:W21,22,27,28,29,30,31,32:B3,4,5,6,8,12,13,19",   # 3/4 · c2e1 11 · c3e1 19 · c3e2 19
            "W:W21,22,23,24,27,28,29,30,31,32:B2,3,4,5,6,7,8,10,11,12",   # 3/4 · c2e1 15 · c3e1 17 · c3e2 17
            "W:W11,12,13,14,18,20,29,31:B2,3,4,5,K32",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W13,20,21,26,29,30,32:B1,2,3,4,18",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,25,27,28,29,30,31:B2,3,4,5,7,8,9,12,19,22",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W17,18,19,25,28,29,31,32:B1,2,3,4,9,10,11,12",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W19,20,22,25,29,32:B2,8,9,10,12,13,18",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 20
            "W:W12,20,21,25,26,28,29,31:B1,2,3,4,5,14,15,18",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W13,19,20,21,25,29,31:B3,4,5,8,10",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 16
            "W:W17,18,22,26,28,29,30,31,32:B1,4,5,6,8,9,11,12,15",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W16,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,11,14",   # 3/4 · c2e1 11 · c3e1 19 · c3e2 18
            "W:W22,23,24,25,27,28,29,30,32:B2,3,4,5,8,9,10,11,12,13",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W21,22,25,29,30,31,32:B2,4,9,10,13,14,19",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 19
            "W:W11,21,23,24,25,28,29,31:B1,2,3,4,12,13,14",   # 3/4 · c2e1 10 · c3e1 18 · c3e2 20
            "W:W13,19,21,25,29,31,32:B2,3,4,6,9,10,14,27",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 17
            "W:W12,20,21,22,25,28,29,30,31,32:B1,2,3,6,7,9,11,13",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W17,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,22,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W12,20,21,22,24,25,28,29:B2,3,4,6,13,14,15,18",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,22,25,26,29,30,31:B1,4,5,6,8,9,10,11",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 16
            "W:W17,24,28,29,30,31,32:B1,4,8,9,10,15,19",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,23,24,25,29,30,31,32:B1,2,3,4,5,6,8,12,14",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W19,21,25,26,29,30,31,32:B1,2,3,4,6,8,10,12,15,20",   # 3/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:WK1,19,20,24,29,30,31:B4,8,12,13,14,21,27",   # 3/4 · c2e1 10 · c3e1 19 · c3e2 19
            "W:W20,21,23,25,28,29:B1,2,3,4,8,15",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W13,17,21,22,24,25,26,27,28,31,32:B1,2,3,4,7,8,10,11,12",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 16
            "W:W21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W12,13,17,21,22,24,25,28:B3,5,6,7,10,11,15,20,26,27",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W21,24,27,28,29,30,31:B2,4,7,8,11,12,14",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 18
            "W:W21,22,24,27,28,29,32:B2,3,4,5,14,16",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 19
            "W:W17,21,25,27,29,30,31,32:B1,2,3,4,5,7,15,20",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,16",   # 3/4 · c2e1 16 · c3e1 16 · c3e2 16
            "W:W13,14,24,26,27,29,30,31,32:B1,2,3,4,5,6,11,12,18",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 19
            "W:W13,15,18,20,21,29,32:B5,6,7,8,12",   # 3/4 · c2e1 14 · c3e1 17 · c3e2 17
            "W:W12,18,21,24,25,27,28,29,30,31,32:B2,3,4,5,6,8,10,11",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W20,21,25,26,27,28,29,30,31:B1,2,3,4,5,9,10,15,19",   # 3/4 · c2e1 14 · c3e1 18 · c3e2 16
            "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 18
            "W:W16,21,23,25,26:B1,6,8,10,12,14,15,24",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W21,22,24,25,26,28,29,30,31:B2,3,4,5,6,9,10,12,15",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W14,17,18,22,24,25,28,30,31:B1,5,7,8,9,10,11,12,13,20,K32",   # 3/4 · c2e1 9 · c3e1 19 · c3e2 19
            "W:W25,28,29,30,31,32:B1,2,3,4,6,9,13,15,18,22",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W18,20,21,29,30,31,32:B1,2,3,4,5,9,10,26",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W10,16,22,27,29,30,32:B2,4,5,9,15,21",   # 3/4 · c2e1 12 · c3e1 18 · c3e2 17
            "W:W20,21,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,12",   # 3/4 · c2e1 17 · c3e1 15 · c3e2 15
            "W:W15,21,23,27,28,29:B8,12,16,17,18,20,22",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W11,18,19,21,25,29,30,32:B1,2,3,4,6,13,24",   # 3/4 · c2e1 13 · c3e1 17 · c3e2 17
            "W:W19,21,24,28,29,30,31:B1,2,3,4,8,12,13",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W17,19,21,25,26,28,29,30,31,32:B1,4,5,6,8,9,11,12,15",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:WK7,11,15,20,21,28,29,32:B1,2,4,6,12,13,K22",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W21,22,28,29,30,31,32:B1,2,4,5,7,9,10,12,13",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W13,14,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,12,18",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W5,13,19,22,25,28,29,30:B2,4,12,14",   # 3/4 · c2e1 15 · c3e1 16 · c3e2 16
            "W:W18,21,23,24,26,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,16",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W6,17,18,22,25,27,31:B2,3,5,9,13,20,K32",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 18
            "W:W22,23,25,28,29,30,31,32:B2,4,6,8,10,12,13,16,21",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 18
            "W:W21,22,23,25,28,29,30,31,32:B1,2,3,4,5,9,11,12,15",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 17
            "W:W13,21,22,27,28,29,30:B6,10,11,12,14,16",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W24,26,27,28,29,30,31,32:B1,2,3,4,7,8,11,12,23",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W18,20,21,22,23,25,26,29:B1,5,7,8,9,11,12,13,15,16,K31,K32",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W26,28,29,30,31,32:B1,2,3,4,8,12,23",   # 3/4 · c2e1 11 · c3e1 18 · c3e2 17
            "W:W17,21,28,30,31,32:B4,11,14,15,16,19",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 18
            "W:W7,11,20,21,24,25,28,29:B1,2,4,5,16,K31",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W21,22,25,26,29,30,31:B1,2,3,4,5,9,12,23",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W8,13,21,28,29,30,31,32:B1,2,4,6,14,16",   # 3/4 · c2e1 13 · c3e1 16 · c3e2 17
            "W:W19,20,21,22,23,26,28,29,32:B1,2,3,8,12,13,16",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 18
            "W:W18,19,20,25,29,31,32:B2,3,6,10,11,12,13",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 18
            "W:W13,14,22,23,24,25,26,27,28,32:B1,3,4,6,7,8,15,16",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,23,24,25,27,28,29,30,32:B2,4,5,7,8,9,10,11,12,13",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W19,21,22,25,26,29,31:B2,3,4,5,9,10,12",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W5,15,19,20,23,25,26,28,29,30,32:B1,2,3,4,6,8,12,13,17",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,21,22,28,29,31,32:B1,2,3,4,11,13",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W18,21,23,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,12,13,14",   # 3/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,12,13,15",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W19,20,21,22,27,29,30:B1,2,3,4,12,14",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 17
            "W:W14,24,29,30,31,32:B5,6,11,12,13,18,21",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 17
            "W:W17,18,19,20,22,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,14",   # 3/4 · c2e1 10 · c3e1 18 · c3e2 18
            "W:W18,20,21,28,29,30,32:B1,2,3,5,11,12,13",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W21,28,29,30,31,32:B1,2,4,8,11,12,13,27",   # 3/4 · c2e1 14 · c3e1 16 · c3e2 16
            "W:W10,18,21,24,28,29,30,31,32:B1,2,3,4,5,8,12,15",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 18
            "W:W15,18,19,28,29,30,31,32:B2,3,4,5,8,11,12,13,21",   # 3/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W18,25,27,29,30,31,32:B3,4,5,8,10,11,12,13",   # 3/4 · c2e1 11 · c3e1 17 · c3e2 17
            "W:W13,14,17,22,23,25,26,28,32:B2,4,5,6,8,11,12,16,19,K20",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 16
            "W:W17,22,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,13",   # 3/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W18,21,24,28,29,31,32:B1,2,3,4,9,10,16",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 16
            "W:W5,17,18,22,25,28,29,31,32:B1,2,3,4,8,10,13,16",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 16
            "W:W21,25,26,28,29,31:B6,8,9,10,14,19,22",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 18
            "W:W18,24,25,26,28,32:B3,4,6,8,9,10,12,20",   # 3/4 · c2e1 13 · c3e1 16 · c3e2 16
            "W:W16,21,26,29,31,32:B1,2,3,4,5,13,18",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 17
            "W:W20,21,22,23,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,12",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W20,21,23,24,25,26,28,29,30,31:B2,3,4,5,6,7,8,12",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W15,21,22,24,25,26,29,30,31:B1,2,3,4,5,9",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W18,20,21,26,28,29,32:B1,2,3,9,11,12,13",   # 3/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W12,16,17,21,25,29,31,32:B2,3,4,5,6,15",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W18,19,21,28,29,30,31,32:B2,3,4,5,6,12,13,16",   # 3/4 · c2e1 9 · c3e1 17 · c3e2 18
            "W:W13,17,20,24,28,29,30,31:B2,5,6,8,10,11,15,16,18",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W15,18,21,28,29,30,31,32:B2,4,5,8,11,12,13,14",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,21,22,23,24,27,28,29,31,32:B1,2,3,4,5,7,8,10,12,15",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W20,21,22,26,28,29,30,32:B2,3,4,5,10,11,12,13,14",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W19,20,21,25,29,30,31,32:B1,2,3,4,5,6,11,12,13,18",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W15,19,20,25,26,27,29,30,31:B1,3,4,5,7,8,9,12",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W20,25,28,29,30,31,32:B1,2,3,4,6,8,9,13,16,18,22",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:WK8,13,17,20,24,29,30,31,32:B4,5,6,7,10,11,12,15",   # 3/4 · c2e1 12 · c3e1 17 · c3e2 15
            "W:W12,24,25,28,29,30,31,32:B1,2,3,4,7,8,11,13,19",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W5,18,20,24,26,29,32:B1,4,6,7,10",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W13,16,17,19,21,29,32:B3,6,8,9,10,14,18",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 18
            "W:W18,20,21,23,29,31,32:B1,2,3,4,5,10,14",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W23,25,26,27,32:B1,4,10,13,14,15,28",   # 3/4 · c2e1 16 · c3e1 14 · c3e2 14
            "W:W21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,9,10,24",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W13,20,21,22,28,29,30,31,32:B1,2,3,4,6,10,11,12,14",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,19,21,25,26,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,18",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,20,21,23,24,25,27,28,29,31:B1,2,4,5,7,8,10,11,12,15",   # 3/4 · c2e1 14 · c3e1 15 · c3e2 15
            "W:W14,24,29,30,31,32:B2,4,5,6,12,18",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 18
            "W:W21,22,23,24,25,27,29,30,31,32:B1,2,4,5,6,9,10,11,12,20",   # 3/4 · c2e1 13 · c3e1 15 · c3e2 16
            "W:W20,22,24,26,27,28,31:B1,2,3,4,8,9,12,13,15,K30",   # 3/4 · c2e1 10 · c3e1 17 · c3e2 17
            "W:W14,20,21,22,30,31,32:B2,4,5,11,12,13,15,19",   # 3/4 · c2e1 13 · c3e1 14 · c3e2 17
            "W:WK1,8,11,20,21,25,28,29,30:B4,18,K31,K32",   # 3/4 · c2e1 15 · c3e1 14 · c3e2 15
            "W:W15,17,18,22,23,26,27,29:B2,3,6,9,12,13,19,20,K30",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 16
            "W:W17,20,21,23,25,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,15",   # 3/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W17,20,21,22,23,28,29,31,32:B1,2,3,4,5,7,8,12,15",   # 3/4 · c2e1 13 · c3e1 14 · c3e2 16
            "W:W20,21,23,25,26,28,29,30,31:B1,2,3,4,5,10,14,15,19",   # 3/4 · c2e1 9 · c3e1 16 · c3e2 18
            "W:W21,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,11,12,13,15,16",   # 3/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W21,24,25,26,28,30,31,32:B1,4,5,6,8,13,18",   # 3/4 · c2e1 11 · c3e1 15 · c3e2 17
            "W:W22,25,29,30,31,32:B4,5,8,11,12,13,16,21,28",   # 3/4 · c2e1 9 · c3e1 17 · c3e2 17
            "W:W15,21,23,28,29,30,31,32:B2,4,7,8,12,13,14,16",   # 3/4 · c2e1 15 · c3e1 13 · c3e2 15
            "W:W19,23,24,29,30,31,32:B1,4,8,9,10,11,12,22",   # 3/4 · c2e1 10 · c3e1 15 · c3e2 18
            "W:W15,20,21,23,24,26,28,29,30,31,32:B1,3,4,5,8,16",   # 3/4 · c2e1 13 · c3e1 13 · c3e2 17
            "W:W15,23,28,29,30,31:B1,4,5,9,11,14,17",   # 3/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W16,19,21,25,29,30,31,32:B2,4,5,10,12,13,14,23",   # 3/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W19,21,22,23,28,29,30,32:B1,3,4,6,12,13,14,15",   # 3/4 · c2e1 9 · c3e1 16 · c3e2 18
            "W:W15,16,19,21,24,30:B2,4,9,11,12,13",   # 3/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:W18,19,21,25,28,29,30,31:B2,4,5,7,8,10,11,12,13",   # 3/4 · c2e1 11 · c3e1 16 · c3e2 16
            "W:WK3,11,20,21,25,28,29,32:B1,2,4,5,6,12,22,K26",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 16
            "W:W12,20,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,7,8,9,11,15",   # 3/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W19,21,22,25,27,28,29,30,31,32:B1,2,3,4,5,6,10,11,12,13",   # 3/4 · c2e1 13 · c3e1 15 · c3e2 15
            "W:W17,20,21,22,23,28,29,31,32:B1,2,3,4,5,7,11,13,15",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 17
            "W:W20,21,23,25,27,28,29,30,32:B1,2,3,4,7,8,9,12,15",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W21,23,28,29,30,31,32:B1,3,4,7,8,12,14,16",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W15,19,20,22,25,27,29,30,31:B1,3,4,5,7,8,12,13",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W21,23,25,28,29,30,31,32:B1,4,5,11,12,13,14,16,18",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W20,21,23,24,25,26,31:B11,12,13,14,15",   # 3/4 · c2e1 10 · c3e1 15 · c3e2 17
            "W:W22,25,28,30,31,32:B4,11,12,14,15,16",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W18,19,20,21,26,29,32:B1,3,4,10,11,12,13",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W13,21,24,29,30,32:B4,5,6,10,14,15",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W19,21,23,25,29,30,32:B1,2,3,4,6,9,11,12,14,K20",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W5,24,27,29,30,31,32:B4,11,12,15,16,18,20,21",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 18
            "W:W15,17,18,22,26,27,28,29,31:B1,2,3,4,9,13,16,20",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:WK1,K2,6,29:B3,4,5,8,12,13,22,K30,K32",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W17,21,25,26,28,29,30,31:B2,3,4,5,7,10,13,18,22",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W11,21,22,24,25,29,30,32:B1,2,3,4,5,9,15",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W13,14,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,11,12,19",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W19,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,13",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 15
            "W:W21,22,24,26,27,28,29,30,32:B1,2,3,4,5,7,8,9,13,15,16,23",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W18,21,22,24,25,28,29,31,32:B1,2,3,4,5,7,11,15,16",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:W21,22,24,27,28,29,31:B2,3,4,5,11,13,16,20",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 16
            "W:W14,15,21,24,25,26,27,29,30,31,32:B1,3,4,5,8,13,19",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 16
            "W:W21,24,28,29,31,32:B1,2,3,4,9,16,19",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 14
            "W:WK2,6,29,31,32:B3,4,5,8,12,13,K14,17,22,28",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 18
            "W:WK4,13,21,22,25,26,29,30,31,32:B1,5,6,7",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 17
            "W:W17,20,21,25,29,30,31,32:B1,3,4,8,10,11,18,19",   # 3/4 · c2e1 12 · c3e1 15 · c3e2 14
            "W:W21,22,25,28,30,31,32:B1,2,3,4,7,8,11,13,14,16,18",   # 3/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W14,20,23,25,27,28,29,30,31,32:B1,3,4,5,7,8,11,12,13,18",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 16
            "W:WK13,17,18,21,22,27,28,29,30,31:B1,5,7,8,10,11,15,16,20",   # 3/4 · c2e1 11 · c3e1 12 · c3e2 18
            "W:W11,13,21,29,30,31,32:B4,5,6,8,10,14,27",   # 3/4 · c2e1 9 · c3e1 16 · c3e2 16
            "W:W22,23,24,25,27,28,29,32:B2,3,4,8,10,11,12,13",   # 3/4 · c2e1 13 · c3e1 14 · c3e2 14
            "W:W17,19,20,21,25,29,30,31:B1,2,3,4,5,10,12,18",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 15
            "W:WK1,15,18,21,22,25,28,29:B2,3,5,9,12,13,20",   # 3/4 · c2e1 11 · c3e1 15 · c3e2 15
            "W:W17,19,21,22,24,25,29,32:B8,9,10,13",   # 3/4 · c2e1 14 · c3e1 14 · c3e2 13
            "W:W13,17,20,24,28,29,30,31:B2,5,6,8,9,11,12,22",   # 3/4 · c2e1 10 · c3e1 16 · c3e2 14
            "W:WK2,17,28,29,31,32:B4,5,8,12,13,14,22,26",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 18
            "W:W6,7,13,22,23,26,27,28,30:B8,11,12,14,16,20,21",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W15,21,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,18",   # 3/4 · c2e1 12 · c3e1 16 · c3e2 12
            "W:W14,20,21,22,25,31,32:B4,5,7,11,12,13,15,19",   # 3/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:WK1,K2,15,29:B3,4,5,8,12,13,22,K30,K32",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W15,19,20,21,24,26,29,31:B3,4,8,12,13,14,17",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W20,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,6,8,12,14",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W18,20,23,28,29,31,32:B2,4,5,6,10,11,12,22",   # 3/4 · c2e1 12 · c3e1 14 · c3e2 14
            "W:W14,24,26,28,29,30,31:B2,3,4,12,13,15",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 16
            "W:W17,24,27,28,29,30,32:B1,3,4,5,7,9,11,12,13,K15,20",   # 3/4 · c2e1 10 · c3e1 15 · c3e2 15
            "W:W5,18,19,20,23,29,32:B1,6,8,10,11",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 16
            "W:W15,18,19,23,24,26,27,28,29,32:B4,5,6,7,8,9,12,13,14,20,21",   # 3/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W19,21,22,23,25,26,27,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12",   # 3/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W13,17,21,25,27,28,29,30,32:B1,2,3,4,5,10,23",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 16
            "W:W12,20,21,25,28,29,30,31:B1,2,3,4,5,14,22,23",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W18,20,23,24,28,29,30,31:B1,3,4,5,9,13,15,16",   # 3/4 · c2e1 11 · c3e1 14 · c3e2 14
            "W:W14,17,24,25,27,28,29,30,31,32:B1,2,3,4,5,7,8,11,19",   # 3/4 · c2e1 13 · c3e1 13 · c3e2 13
            "W:W18,21,28,29,30,31,32:B1,2,4,8,11,12,13,20",   # 3/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:W17,20,21,22,23,24,29,31:B1,4,6,8,10,11,13,14",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 15
            "W:W15,19,21,25,27,29,30,31,32:B1,2,3,4,5,8,12,13,14",   # 3/4 · c2e1 9 · c3e1 15 · c3e2 15
            "W:WK1,20,24,26,28,29,32:B4,8,9,11,12,14,18",   # 3/4 · c2e1 14 · c3e1 12 · c3e2 13
            "W:W21,22,24,28,29,31,32:B1,2,4,5,8,13,16,23",   # 3/4 · c2e1 13 · c3e1 13 · c3e2 13
            "W:W17,19,20,22,25,26,29,30,31,32:B1,2,3,5,8,12,18",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 16
            "W:W18,24,25,26,29,30,31,32:B1,2,4,8,9,10,11,12,21",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W19,21,24,25,28,29,31:B1,3,4,7,8,12,13",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W5,9,11,19,21,25,27,29:B1,3,4,17,18",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 14
            "W:W21,26,27,28,29,32:B3,11,12,13,14,17,20",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W13,15,17,19,23,27,29,30,31:B3,6,8,12,16,20",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W21,25,26,29,30,31,32:B2,4,5,10,13,14,19",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W13,20,25,28,30,31:B1,8,15,18,19,23",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,21,22,23,27,28,29,31,32:B1,2,3,4,5,7,8,10,12,24",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 13
            "W:W20,21,25,26,29,30,31,32:B1,3,4,7,8,11,18,19,22",   # 3/4 · c2e1 11 · c3e1 13 · c3e2 14
            "W:W12,13,17,19,21,22,25:B3,5,6,7,10,11,20,27,K30",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W10,19,20,24,29,30,31:B4,8,12,13,14,18,21",   # 3/4 · c2e1 9 · c3e1 13 · c3e2 16
            "W:W13,18,21,22,23,26,28,29,32:B2,3,4,5,6,11,12,15,16,K31",   # 3/4 · c2e1 11 · c3e1 12 · c3e2 15
            "W:W17,21,22,23,24,25,27,28,31,32:B3,4,5,6,7,8,9,10,11,13,16",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W17,20,21,25,26,29,32:B2,3,4,9,12,14",   # 3/4 · c2e1 10 · c3e1 11 · c3e2 17
            "W:W10,17,20,22,26,30,31,32:B1,2,8,9,12",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,18,19",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 14
            "W:W22,23,26,27,28,29,31,32:B1,3,4,10,12,13,15,K30",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W12,17,21,23,24,28,29,30,31,32:B2,4,5,6,10,11,15",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 16
            "W:W20,21,22,23,24,27,29,30,31,32:B1,3,4,5,6,7,8,12,14,16",   # 3/4 · c2e1 11 · c3e1 11 · c3e2 16
            "W:W22,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,8,11,12,13,14",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 14
            "W:W15,21,23,25,27,29,30:B1,4,5,6,7,13,K32",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W14,20,21,22,23,24,25,28,29,32:B1,4,5,7,10,13",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 12
            "W:W13,17,21,28,29,30,31:B2,3,4,6,10,12,14,18,23",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W20,21,28,29,31,32:B1,3,4,5,7,8,9,16,18,22",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 17
            "W:W20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,18,19",   # 3/4 · c2e1 12 · c3e1 13 · c3e2 12
            "W:W21,24,26,28,29,30,31,32:B1,2,3,4,5,8,15,19,22",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 13
            "W:W8,17,21,23,24,28,29,30,31,32:B2,4,6,9,10,11,15",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 14
            "W:W20,21,22,23,29,30,32:B4,5,7,12,13,14,15",   # 3/4 · c2e1 13 · c3e1 12 · c3e2 12
            "W:W19,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13,16",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 13
            "W:W14,20,24,26,28,29,30,31:B2,3,4,8,12,13,16",   # 3/4 · c2e1 10 · c3e1 14 · c3e2 12
            "W:WK1,K2,17,20,21,22,24,25,26,27,28,32:B4,7,8,10,11,12,13,15,23",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 16
            "W:W16,19,20,28,29:B2,5,6,7,12,21,22",   # 3/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W18,22,23,27,28,29,31,32:B1,2,3,4,7,8,11,12,13,20",   # 3/4 · c2e1 12 · c3e1 11 · c3e2 13
            "W:W12,20,21,22,23,25,29,32:B1,2,3,4,5,7,14,15",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:WK3,K6,11,20,21,25,28,29,30:B4,27,K31,K32",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W18,21,24,26,27,28,29,30,31,32:B1,2,3,4,5,8,10,11,12,13",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:W20,24,29,30,31,32:B3,4,5,8,9,11,12,13,17,21",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:W14,18,23,24,25,29,32:B1,2,3,4,5,9,20",   # 3/4 · c2e1 10 · c3e1 13 · c3e2 13
            "W:W13,14,15,21,28,30,31,32:B2,4,5,6,8,12,20,23",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 14
            "W:W20,21,22,23,26,28,29:B4,5,11,13,14,15,16",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:WK2,17,23,25,26,27,28,29,30:B3,4,6,13",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 13
            "W:WK13,19,21,22,24,25,27,29,31,32:B1,4,7,10,11,12,14",   # 3/4 · c2e1 12 · c3e1 12 · c3e2 12
            "W:WK1,21,22,25,28,29,30,31:B2,3,4,6,10,12,20",   # 3/4 · c2e1 13 · c3e1 11 · c3e2 12
            "W:W5,19,20,27,28,29,31,32:B3,4,6,7,8,10,12",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 13
            "W:W25,26,28,29,30,31,32:B1,2,3,4,5,12,13,24",   # 3/4 · c2e1 11 · c3e1 11 · c3e2 13
            "W:W14,18,19,25,29,32:B1,2,3,4,5,9,27",   # 3/4 · c2e1 10 · c3e1 11 · c3e2 14
            "W:W21,23,24,25,29,30,31,32:B1,2,4,5,8,14,15,16",   # 3/4 · c2e1 9 · c3e1 14 · c3e2 12
            "W:W17,20,21,22,27,28,29,31,32:B1,2,3,4,7,8,9,10,12,24",   # 3/4 · c2e1 13 · c3e1 11 · c3e2 11
            "W:W13,K17,21,24,27,28,29,30,31,32:B3,5,8,9,15,20",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 14
            "W:W15,19,21,22,24,25,29:B1,4,5,7,13,14,K32",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:WK10,11,15,16,21,24,25,28:B1,2,4,9,13,19,K23",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W15,18,19,23,24,27,28,29,30,32:B3,4,5,6,8,9,12,13,14,20,21",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W14,24,28,29,30,31:B2,4,6,11,15,16",   # 3/4 · c2e1 9 · c3e1 13 · c3e2 12
            "W:W21,23,25,28,29,30,31,32:B1,2,3,4,5,6,15,16,22",   # 3/4 · c2e1 11 · c3e1 11 · c3e2 12
            "W:W13,24,25,27,29,30,31,32:B2,4,11,12,14,15,18,20",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W16,19,21,22,25,29,30,31:B1,3,4,5,6,10,12,14",   # 3/4 · c2e1 12 · c3e1 11 · c3e2 11
            "W:W19,24,25,28,29,31:B1,3,4,7,8,12,22",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W19,20,21,25,26,27,28,29,30,31,32:B1,2,3,4,7,8,10,11,12,13,14",   # 3/4 · c2e1 10 · c3e1 12 · c3e2 12
            "W:W18,19,21,22,28,29,30,31:B2,4,5,7,8,10,12,13,15",   # 3/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W19,21,22,24,25,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12",   # 3/4 · c2e1 9 · c3e1 12 · c3e2 12
            "W:W17,20,21,25,26,27,28,29,30,31,32:B1,3,4,5,6,7,8,11,12,13,15",   # 3/4 · c2e1 10 · c3e1 11 · c3e2 12
            "W:W6,20,21,25,29,30,31,32:B3,4,5,8,11,15,18,24",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 13
            "W:WK3,13,17,20,24,29,30,31,32:B4,6,7,9,10,11,12,15",   # 3/4 · c2e1 11 · c3e1 12 · c3e2 10
            "W:WK10,11,15,20,21,24,25,28:B1,2,4,9,13,K18,19",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W18,22,23,27,28,29,31:B1,2,3,4,5,9,10,12,16,25",   # 3/4 · c2e1 10 · c3e1 11 · c3e2 11
            "W:W14,15,24,29,30,31,32:B4,5,6,11,12,13,18,21",   # 3/4 · c2e1 11 · c3e1 12 · c3e2 9
            "W:W12,21,27,29,30,31,32:B1,3,4,5,7,13,14,15,23,25,28",   # 3/4 · c2e1 9 · c3e1 9 · c3e2 14
            "W:W20,21,23,25,26,28,29,31:B2,3,4,5,11,12,14,22",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 12
            "W:W13,16,17,20,21,22,25,26,27,28:B4,5,6,7,10,11,12,15,18",   # 3/4 · c2e1 12 · c3e1 10 · c3e2 10
            "W:W10,15,19,20,21,22,28,29,32:B2,3,4,5,6,8,12",   # 3/4 · c2e1 9 · c3e1 11 · c3e2 12
            "W:W16,19,20,29,30:B2,5,6,7,12,13,21,26,27",   # 3/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W15,17,21,22,26,27,28,29,32:B1,2,5,7,8,9,12,13,16,20",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 11
            "W:W20,26,28,29,31,32:B1,4,5,7,8,9,11,12,13,19",   # 3/4 · c2e1 9 · c3e1 11 · c3e2 11
            "W:W18,19,20,21,23,25,26,27,29,30,31:B1,4,5,6,7,8,9,10,11,12,14",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 11
            "W:WK1,20,29,30,31,32:B4,8,11,12,21,22,26",   # 3/4 · c2e1 12 · c3e1 9 · c3e2 10
            "W:W17,20,21,22,23,24,25,28,31,32:B3,4,5,6,7,9,11,12,13,15,16",   # 3/4 · c2e1 11 · c3e1 10 · c3e2 10
            "W:W19,20,29,30,31,32:B3,4,5,8,9,11,12,13,21,22",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W17,18,22,23,24,25,28,29:B1,3,4,5,6,10,11,12,20",   # 3/4 · c2e1 11 · c3e1 9 · c3e2 10
            "W:W17,18,23,24,26,28,29,30,31,32:B1,2,3,4,5,8,11,12,14,16",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,14",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W15,20,21,25,28,29,30,31,32:B1,2,3,4,6,8,12,13,14",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W13,14,15,19,23,27,29,30,31:B6,7,8,12,16,20",   # 3/4 · c2e1 9 · c3e1 10 · c3e2 11
            "W:W13,17,21,24,25,26,28,31,32:B1,4,12,14,15,18",   # 3/4 · c2e1 10 · c3e1 11 · c3e2 9
            "W:W11,13,20,21,22,24,29,30,32:B1,2,3,4,7,10,14,16",   # 3/4 · c2e1 12 · c3e1 9 · c3e2 9
            "W:W13,17,21,25,27,30:B2,3,4,6,10,14,18,19,20",   # 3/4 · c2e1 10 · c3e1 10 · c3e2 10
            "W:W13,21,22,24,25,26,28,29,30,31,32:B1,2,4,5,6,7,8,10,14,15,19",   # 3/4 · c2e1 9 · c3e1 9 · c3e2 10
            "W:W15,18,21,28,29,32:B1,2,5,7,8,9,12,16,20,24",   # 3/4 · c2e1 10 · c3e1 9 · c3e2 9
        ),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "damas_sobreviver": Receita(
        nu_tipo_desafio=9,
        co_tipo_desafio="damas_sobreviver",
        co_jogo="damas",
        co_chave_objetivo="desafioObjetivoSobreviver",
        # ⛔ **A CLAUSULA DE `lances_do_jogador` E OBRIGATORIA, E FOI DESCOBERTA
        # MEDINDO** (§8k-10, 13/09/2026). A janela e um **teto**, nunca um piso:
        # o juiz varre a fita e para no primeiro lance em que a conjuncao vale, e
        # `material_restante >= 1` ja e verdade antes de a pessoa jogar. Sem o
        # piso, *"resista 8 lances"* sairia cumprido em **um meio-lance**.
        #
        # ⛔ **E O PISO DE MATERIAL E RELATIVO, E NAO `>= 1`. A REGUA OBRIGOU.**
        #
        # ⚠️ **O desenho de 14/09 premiava jogar MAL**, e foi preciso medir os
        # mascotes para ver. Com `material_restante >= 1` — *"voce ainda esta de
        # pe"* — a Cacau resolveu **30 de 30** em tres dias diferentes, enquanto o
        # Tex e o Magno ficavam em 7 e 8 de 10:
        #
        #     piso `>= 1`      cacau 10/10 · tex  8/10 · magno 10/10   taxa 0.93
        #                      cacau 10/10 · pita 10/10 · tex 10/10    taxa 1.00
        #                      cacau 10/10 · tex  7/10 · magno  7/10   taxa 0.80
        #
        # ⛔ **A escada do produto saiu INVERTIDA**, e a razao e estrutural:
        # **resistir nao e vencer**. Quem joga para vencer troca pecas e as vezes
        # se liquida; a Cacau, que anda quase ao acaso, so empurra pedra — e a
        # partida arrasta ate o oitavo lance sozinha. ⚠️ *"Ter pelo menos uma
        # peca depois de 8 lances"* nao cobra habilidade nenhuma num tabuleiro
        # com 15 pecas.
        #
        # ✅ **Apertar o piso restaurou a escada, e poe a taxa na banda:**
        #
        #     piso `>= M-2`    cacau  6/10 · tex  8/10 · magno 10/10   taxa 0.80
        #                      cacau  4/10 · pita 8/10 · tex   10/10   taxa 0.73
        #
        # ⚠️ Monotona nas duas amostras, e na ordem certa. ⛔ **Sao DUAS amostras**,
        # e nao a rodada cheia — o rotulo definitivo sai da medicao com regua.
        #
        # ⚠️ **E `entregar` aqui e o MESMO mecanismo do `damas_sacrificio`**, com o
        # comparador virado: la `material_restante <= M - entregar` **exige** a
        # perda; aqui `>= M - entregar` a **limita**. Um numero relativo, dois
        # tipos opostos.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
                _medida("material_restante", "maior_ou_igual", p["resta_a_voce"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "perder": p["entregar"],
            "personagem": personagem,
        },
        # ⚠️ **A pescaria deste procura o CONTRARIO das outras**: posicoes em que
        # quem joga esta em desvantagem material e ainda assim segura. Todas as
        # pescarias ate hoje procuraram vantagem, e o filtro e escrito do zero.
        #
        # ⛔ **E ha um segundo risco ja identificado**: o solucionador e o Sagaz, e
        # ele busca **vencer**, nao resistir. Numa posicao perdida os dois
        # costumam coincidir, mas isso e hipotese, nao medida.
        #
        # ⛔ **A DESVANTAGEM NAO PODE SER GRANDE — e as duas primeiras sementes
        # escritas a mao estavam erradas por isso.** Duas brancas contra quatro
        # pretas nao resistem: perdem antes do oitavo lance, e o gerador devolve
        # **zero candidato** (medido em 14/09/2026).
        #
        # ✅ **ACERVO PESCADO EM PARTIDAS REAIS DO `des`, 15/09/2026**, com o
        # filtro `--desvantagem 2`, que nasceu para este tipo: ele e o unico que
        # procura posicao em que **quem joga esta atras**.
        #
        #     1.426  com 10+ pecas
        #       207  com quem joga 2+ pecas atras   ← o filtro novo
        #        89  partida ja acabada
        #       118  passaram a peneira
        #       112  serviram a tres ou mais modalidades (107 servem as quatro)
        #
        # ⚠️ **57% de aproveitamento na peneira** (118 de 207) — o maior de todas
        # as pescarias. ⛔ E isso **nao** quer dizer que o tipo e facil: quer
        # dizer que a pergunta *"da para resistir daqui?"* e mais frequentemente
        # sim do que *"da para coroar daqui?"*. Quem diz se e dificil e a regua.
        #
        # ⚠️ **Os 89 descartes sao TODOS `partida_acabou`**, e nenhum e
        # `nao_cumpriu_no_teto`: quando este tipo falha, e porque a pessoa foi
        # liquidada antes do oitavo lance — nunca por falta de tempo de busca.
        # ✅ O teto de 18 meios-lances, entao, esta certo.
        #
        # ⚠️ **Todos caem no lance 15**, e isso nao e coincidencia: e o piso
        # aritmetico de `lances_do_jogador >= 8` quando os dois lados alternam.
        # ⛔ Neste tipo o "comprimento da solucao" nao mede dificuldade nenhuma —
        # e por isso o corte dos curtos que o `sacrificio` levou nao se aplica
        # aqui: nao ha molde curto, todos sao o mesmo comprimento.
        moldes=(
            "W:WK2,25,28,29,31:B1,3,4,5,12,22,23",   # 4/4 · lance 15.0
            "W:W7,15,22,30:B1,4,12,21,K31,K32",   # 4/4 · lance 15.0
            "W:W6,21,23,29,30,32:B1,2,3,4,5,12,14,15",   # 4/4 · lance 15.0
            "W:W27,28,29,31:B3,4,5,7,11,12,13,K30",   # 4/4 · lance 15.0
            "W:W26,28,29,30,32:B4,5,10,12,13,21,K31",   # 4/4 · lance 15.0
            "W:W24,27,28,29,30,32:B2,3,4,5,6,8,12,13,14,17",   # 4/4 · lance 15.0
            "W:W24,25,28,29,32:B1,2,4,5,8,11,12,K31",   # 4/4 · lance 15.0
            "W:W23,28,29,30,32:B4,5,12,13,14,21,K31",   # 4/4 · lance 15.0
            "W:W23,25,28,29,30:B2,4,5,7,9,10,12,13,K20",   # 4/4 · lance 15.0
            "W:W23,25,28,29,30,32:B2,4,5,7,9,10,12,13,K31",   # 4/4 · lance 15.0
            "W:W23,24,28,29,30,32:B2,3,4,5,6,8,12,13,14,21",   # 4/4 · lance 15.0
            "W:W23,24,27,28,29,32:B1,3,4,8,11,12,13,16,K30,K31",   # 4/4 · lance 15.0
            "W:W23,24,27,28,29,30:B2,3,4,5,6,8,12,14,17,21",   # 4/4 · lance 15.0
            "W:W23,24,25,27,28,29,30,31,32:B2,3,4,5,7,8,9,11,12,13,26",   # 4/4 · lance 15.0
            "W:W22,25,26,32:B4,11,13,14,16,24",   # 4/4 · lance 15.0
            "W:W22,23,25,29:B2,4,10,12,13,K31",   # 4/4 · lance 15.0
            "W:W21,28,29,32:B1,2,4,5,8,11,12,K20",   # 4/4 · lance 15.0
            "W:W21,28,29,30,31:B1,4,5,11,12,13,14,25,K32",   # 4/4 · lance 15.0
            "W:W21,27,29,31,32:B3,4,5,7,11,12,22,26",   # 4/4 · lance 15.0
            "W:W21,27,28,29,31:B3,4,5,7,11,12,22,K30",   # 4/4 · lance 15.0
            "W:W21,25,28,29:B2,3,4,15,16,22",   # 4/4 · lance 15.0
            "W:W21,25,28,29,30:B1,2,4,5,12,15,27",   # 4/4 · lance 15.0
            "W:W21,25,28,29,30,31:B1,4,5,11,12,13,14,18,K32",   # 4/4 · lance 15.0
            "W:W21,25,28,29,30,31,32:B1,4,5,11,12,13,14,18,23",   # 4/4 · lance 15.0
            "W:W21,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,20,22",   # 4/4 · lance 15.0
            "W:W21,24,29,30:B2,3,4,7,8,K9,12",   # 4/4 · lance 15.0
            "W:W21,24,25,29,30:B1,2,4,5,12,15,K31",   # 4/4 · lance 15.0
            "W:W21,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,13",   # 4/4 · lance 15.0
            "W:W21,23,25,30,32:B1,3,4,5,9,12,14,15",   # 4/4 · lance 15.0
            "W:W21,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,12,13,15",   # 4/4 · lance 15.0
            "W:W21,22,28,30,31:B1,4,5,11,12,13,14,K23",   # 4/4 · lance 15.0
            "W:W21,22,25,29:B5,9,11,13,14,18",   # 4/4 · lance 15.0
            "W:W21,22,25,28,29,32:B1,2,3,4,5,6,10,12,13,15,K30,K31",   # 4/4 · lance 15.0
            "W:W21,22,24,25,27,28,29,32:B1,2,3,4,5,7,8,12,16,23",   # 4/4 · lance 15.0
            "W:W21,22,23,30,32:B1,3,4,5,9,12,15,18",   # 4/4 · lance 15.0
            "W:W21,22,23,26,28,29,30,32:B1,2,3,4,5,6,10,11,12,13,14,K31",   # 4/4 · lance 15.0
            "W:W21,22,23,25,26,28,29,32:B1,2,3,4,5,6,10,12,13,14,15,K31",   # 4/4 · lance 15.0
            "W:W21,22,23,24,26,28,29,30,31,32:B1,2,3,4,5,6,8,10,12,13,14,15",   # 4/4 · lance 15.0
            "W:W21,22,23,24,26,27,28,29,30,32:B1,2,3,4,5,6,10,11,12,13,14,15",   # 4/4 · lance 15.0
            "W:W20,28,29,30:B3,4,5,9,12,K17",   # 4/4 · lance 15.0
            "W:W20,22,23,25,26,29,30,31,32:B1,2,3,4,5,8,9,10,11,19,21",   # 4/4 · lance 15.0
            "W:W20,21,29,30,31:B1,3,4,5,9,11,14,19",   # 4/4 · lance 15.0
            "W:W20,21,27,29,30:B1,3,4,5,9,11,18,19",   # 4/4 · lance 15.0
            "W:W20,21,26,27,29:B1,3,4,5,9,15,18,19",   # 4/4 · lance 15.0
            "W:W20,21,25,28,29,30,32:B2,3,4,8,9,11,13,14,27",   # 4/4 · lance 15.0
            "W:W20,21,25,26,28,29,30,31:B1,2,3,4,5,8,9,10,12,13,24",   # 4/4 · lance 15.0
            "W:W20,21,25,26,28,29,30,31,32:B1,2,3,4,5,6,8,9,11,12,13",   # 4/4 · lance 15.0
            "W:W20,21,25,26,27,28,29,30,31:B1,2,3,4,5,6,8,9,12,13,15",   # 4/4 · lance 15.0
            "W:W20,21,24,25,26,28,29,30,31:B1,2,3,4,5,8,9,10,12,13,15",   # 4/4 · lance 15.0
            "W:W20,21,22,25,28,29,31:B1,3,4,5,7,9,12,13,16",   # 4/4 · lance 15.0
            "W:W19,25,28,29,30:B2,4,5,7,10,12,13,14,K20",   # 4/4 · lance 15.0
            "W:W19,23,27,28,29,30:B2,3,4,5,6,8,12,14,21,22",   # 4/4 · lance 15.0
            "W:W19,22,23,24,26,28,29,31,32:B1,2,3,4,8,10,11,12,13,16,K30",   # 4/4 · lance 15.0
            "W:W19,20,23,24,27,28,29,30,32:B2,3,4,5,6,7,8,11,12,13,17",   # 4/4 · lance 15.0
            "W:W19,20,21,25,29,30,31:B1,2,3,4,5,9,10,12,15,22",   # 4/4 · lance 15.0
            "W:W19,20,21,25,26,29,30,31:B1,2,3,4,5,9,10,11,12,13",   # 4/4 · lance 15.0
            "W:W19,20,21,22,25,29,30,31:B1,2,3,4,5,9,10,12,13,15",   # 4/4 · lance 15.0
            "W:W18,22,29,30,32:B4,5,10,11,12,13,24",   # 4/4 · lance 15.0
            "W:W18,22,26,29,32:B4,5,10,11,13,16,24",   # 4/4 · lance 15.0
            "W:W18,22,25,26,32:B4,5,11,13,14,16,24",   # 4/4 · lance 15.0
            "W:W18,22,23,28,29,30,32:B3,4,5,6,9,12,13,14,21,K31",   # 4/4 · lance 15.0
            "W:W18,21,22,25,28,29,30,32:B1,4,5,6,7,8,10,13,15,19,27",   # 4/4 · lance 15.0
            "W:W18,20,21,23,24,25,27,28,29:B1,4,5,8,9,11,12,14,15,16,K31",   # 4/4 · lance 15.0
            "W:W18,19,23,24,26,28,29,31,32:B1,3,4,6,8,10,11,12,13,16,K30",   # 4/4 · lance 15.0
            "W:W18,19,23,24,26,27,28,29,32:B1,3,4,6,8,11,12,13,15,16,K30",   # 4/4 · lance 15.0
            "W:W18,19,22,23,29,30:B4,5,10,11,12,13,15,27",   # 4/4 · lance 15.0
            "W:W18,19,21,28,29,30,31,32:B1,3,4,6,7,10,12,14,15,27",   # 4/4 · lance 15.0
            "W:W18,19,20,24,27,28,29,30,32:B2,3,4,5,6,7,8,12,13,16,17",   # 4/4 · lance 15.0
            "W:W17,21,25,26,28,29,31,32:B1,2,3,4,5,7,8,10,11,12,20",   # 4/4 · lance 15.0
            "W:W17,20,21,25,29,31:B1,2,3,4,9,10,18,26",   # 4/4 · lance 15.0
            "W:W17,18,25,26,28,29,31,32:B1,2,4,5,6,8,10,11,12,27",   # 4/4 · lance 15.0
            "W:W16,19,21,24,29,30:B2,4,7,9,12,13,14,25",   # 4/4 · lance 15.0
            "W:W15,23,27,28,29,30:B2,3,4,5,6,8,12,14,21,26",   # 4/4 · lance 15.0
            "W:W13,23,25,28,29,30:B2,4,5,6,9,12,14,21,24",   # 4/4 · lance 15.0
            "W:W13,21,25,29,31:B2,3,4,5,11,12,K14,15",   # 4/4 · lance 15.0
            "W:W13,21,25,27,28,29,30,31:B2,3,4,6,7,8,9,14,16,17",   # 4/4 · lance 15.0
            "W:W13,21,25,26,29:B2,3,4,5,11,12,K14,18",   # 4/4 · lance 15.0
            "W:W13,21,25,26,28,29,31,32:B1,2,3,4,5,7,8,11,12,14,20",   # 4/4 · lance 15.0
            "W:W13,21,22,29:B2,3,4,5,8,10,11,12,16,24",   # 4/4 · lance 15.0
            "W:W13,21,22,25,28,29,31:B1,2,3,4,5,8,11,12,14,15,27",   # 4/4 · lance 15.0
            "W:W13,21,22,25,28,29,31,32:B1,2,3,4,5,8,10,11,12,14,20",   # 4/4 · lance 15.0
            "W:W13,21,22,25,27,28,29,31:B1,2,3,4,5,8,11,12,14,15,20",   # 4/4 · lance 15.0
            "W:W13,21,22,24,25,28,29:B1,2,3,4,5,8,11,12,15,18",   # 4/4 · lance 15.0
            "W:W13,19,23,25,29,30:B2,5,6,8,9,12,14,21",   # 4/4 · lance 15.0
            "W:W13,18,22,23,25,28,29:B1,3,4,5,6,10,11,12,27",   # 4/4 · lance 15.0
            "W:W13,17,22,29:B2,3,4,5,8,10,11,12,16,28",   # 4/4 · lance 15.0
            "W:W13,17,22,28,29:B1,3,4,5,6,10,24",   # 4/4 · lance 15.0
            "W:W13,17,22,25,28,29:B1,2,3,4,5,8,11,12,15,16",   # 4/4 · lance 15.0
            "W:W13,17,22,24,25,28,29:B1,2,3,4,5,8,11,12,15,23",   # 4/4 · lance 15.0
            "W:W13,17,21,22,28,29:B1,2,3,4,5,8,11,12,16,19",   # 4/4 · lance 15.0
            "W:W13,17,18,29:B1,4,5,6,10,19",   # 4/4 · lance 15.0
            "W:W13,15,23,25,29,30:B2,5,6,8,9,14,16,21",   # 4/4 · lance 15.0
            "W:W13,15,22,23,29,30:B2,5,6,8,9,16,18,21",   # 4/4 · lance 15.0
            "W:W13,15,17,29:B1,4,5,6,10,24",   # 4/4 · lance 15.0
            "W:W13,14,21,22,29:B1,2,3,4,5,8,11,12,16,20",   # 4/4 · lance 15.0
            "W:W13,14,21,22,28,29:B1,2,3,4,5,8,11,12,16,23",   # 4/4 · lance 15.0
            "W:W13,14,21,22,24,29:B1,2,3,4,5,8,11,12,20,23",   # 4/4 · lance 15.0
            "W:W12,24,28,29,31:B1,3,4,6,11,14,17",   # 4/4 · lance 15.0
            "W:W12,19,28,29,31:B1,3,4,6,11,14,22",   # 4/4 · lance 15.0
            "W:W12,19,24,29,31:B1,3,4,6,14,16,22",   # 4/4 · lance 15.0
            "W:W12,17,21,22,29:B1,4,9,13,16,24,K32",   # 4/4 · lance 15.0
            "W:W11,20,21,29,30,31:B1,2,3,4,5,9,14,19",   # 4/4 · lance 15.0
            "W:W11,19,21,25,28,29,32:B2,4,5,9,10,12,13,14,K17",   # 4/4 · lance 15.0
            "W:W11,19,21,24,25,29,32:B2,4,5,9,10,12,13,14,K26",   # 4/4 · lance 15.0
            "W:W11,17,21,24:B2,4,10,18,19,28",   # 4/4 · lance 15.0
            "W:W10,15,22,30:B1,4,12,21,27,K32",   # 4/4 · lance 15.0
            "W:W10,13,21,22,29:B1,2,3,4,5,8,11,12,16,24",   # 4/4 · lance 15.0
            "W:W23,28,29,30:B4,5,12,13,14,K20,21",   # 3/4 · lance 15.0
            "W:W20,27,28,29,32:B1,3,4,8,11,12,13,16,K19,K31",   # 3/4 · lance 15.0
            "W:W19,22,28,29,30:B2,4,5,7,10,12,13,14,K16",   # 3/4 · lance 15.0
            "W:W18,23,25,29:B2,4,10,12,13,K27",   # 3/4 · lance 15.0
            "W:W18,22,23,29:B2,4,12,13,15,K27",   # 3/4 · lance 15.0
        ),
    ),
    # ═══════════════════════════════════════════════════════════════════════
    # ⚠️ OS QUATRO TIPOS DE PONTINHOS QUE ENTRARAM EM 14/09/2026
    # ═══════════════════════════════════════════════════════════════════════
    #
    # ⛔ **Nenhum deles entrou por parecer boa ideia: os quatro foram MEDIDOS**
    # antes, como tipos em avaliacao (`scripts/medir_variantes_do_editorial.py
    # em-avaliacao`), e os numeros estao no editorial de cada um.
    #
    # ⚠️ **Eles nao exigiram codigo Dart nenhum**, e e isso que os tornou os
    # primeiros da fila: as quatro medidas que consultam — `caixas_fechadas`,
    # `caixas_do_adversario`, `lances_do_jogador` e `maior_cadeia_capturada` — ja
    # sao produzidas pelos DOIS medidores. O que eles custaram foi migracao
    # (`0024`), chave de i18n e vetor.
    #
    # ─────────────────────────────────────────────────────────────────────────
    # ⛔ A FAMILIA "IMPECA" / "AGUENTE", E A ARMADILHA QUE ELA TEM
    # ─────────────────────────────────────────────────────────────────────────
    #
    # Dois dos quatro (`nao_entregar` e `paciencia`) pedem que algo **nao
    # aconteca**. ⚠️ **A clausula sozinha nao basta**, e o motivo e do juiz: ele
    # varre a fita e para no **primeiro** lance em que as clausulas valem — e
    # *"o adversario nao fechou caixa"* ja e verdade **antes de ele jogar**.
    #
    # ⛔ Medido em 12/09/2026, antes da correcao: solucao de **1 meio-lance** com
    # qualquer numero no enunciado. Depois: **7** com `turnos: 4`.
    #
    # ✅ **A cura e `lances_do_jogador >= n` na conjuncao**, e ela nao custa
    # vocabulario novo: a conjuncao so pode ficar verdadeira no n-esimo lance.
    # Cadeado em `tests/unitarios/test_tipos_propostos.py`, e ele roda sobre os
    # tipos publicados tambem.
    "pontinhos_nao_entregar": Receita(
        # ⚠️ **O numero 2 e da migracao `0018`** — este tipo ja existia na
        # dimensao desde o inicio, sem receita. Nao houve tipo novo aqui: houve
        # uma receita escrita para uma linha que esperava por ela.
        nu_tipo_desafio=2,
        co_tipo_desafio="pontinhos_nao_entregar",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoNaoEntregar",
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
                _medida("caixas_do_adversario", "menor_ou_igual", 0),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    "pontinhos_economia_de_lances": Receita(
        # ⚠️ **14, e nao o proximo numero livre.** A `0023` deixou escrito que
        # os numeros 11 a 21 ja estavam tomados pelas propostas de
        # `job/tipos_propostos.py` - reaproveitar um deles faria duas coisas
        # diferentes responderem pelo mesmo `nu_tipo_desafio` no dia em que a
        # outra proposta fosse aprovada. Este tipo E a proposta 14.
        nu_tipo_desafio=14,
        co_tipo_desafio="pontinhos_economia_de_lances",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoEconomiaDeLances",
        # ⚠️ **A janela conta LANCES, e o `fechar_caixas` conta TURNOS** — e no
        # Pontinhos a diferenca e grande, porque quem fecha caixa joga de novo.
        # ⛔ E por isso os dois nao sao o mesmo tipo com outro nome: um turno
        # generoso cabe muitos lances, e este aqui cobra cada um deles.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "lances_do_jogador", "n": p["lances"]},
            "clausulas": [_medida("caixas_fechadas", "maior_ou_igual", p["caixas"])],
        },
        valores_da_frase=lambda p, personagem: {
            "caixas": p["caixas"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    "pontinhos_troca_favoravel": Receita(
        nu_tipo_desafio=12,
        co_tipo_desafio="pontinhos_troca_favoravel",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoTrocaFavoravel",
        # ⚠️ **DUAS clausulas, e e a conjuncao que faz o tipo.** *"Feche caixas"*
        # sozinho e o `chegar_ao_placar`; o que transforma isso na decisao real
        # do Pontinhos e o teto do que se cede — porque toda caixa fechada abre
        # a proxima cadeia para o adversario.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("caixas_fechadas", "maior_ou_igual", p["ganhar"]),
                _medida("caixas_do_adversario", "menor_ou_igual", p["ceder"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "ganhar": p["ganhar"],
            "ceder": p["ceder"],
            "personagem": personagem,
        },
    ),
    "pontinhos_paciencia": Receita(
        nu_tipo_desafio=15,
        co_tipo_desafio="pontinhos_paciencia",
        co_jogo="pontinhos",
        co_chave_objetivo="desafioObjetivoPaciencia",
        # ⛔ **O objetivo e nao fazer NADA** — nem fechar, nem ceder —, e ele
        # ensina a regra central do Pontinhos: quem for forcado a abrir a cadeia
        # perde. ⚠️ **Precisa das tres clausulas**: sem `caixas_fechadas == 0`,
        # quem fechasse tudo cumpriria; sem `lances_do_jogador`, cumpriria quem
        # nao fizesse lance nenhum.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
                _medida("caixas_do_adversario", "menor_ou_igual", 0),
                _medida("caixas_fechadas", "igual", 0),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ── Quatro em Linha ──────────────────────────────────────────────────────
    "quatro_virada": Receita(
        nu_tipo_desafio=49,
        co_tipo_desafio="quatro_virada",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroVirada",
        # ✅ **No ar desde 20/10/2026** (T124b): a regua a aprovou nos tres dias,
        # e saiu de `RECEITAS_FORA_DO_AR` para ca (promover e mover). ⚠️ O
        # `_ATINGIDO` e lido na chamada do `lambda`, e por isso pode morar mais
        # abaixo, com os outros auxiliares do Quatro.
        # "Vire o jogo e venca {personagem}" (texto do dono, §8zzzl). A chegada
        # e so a vitoria; o que faz a virada e a POSICAO, provada na geracao
        # (T116): a heuristica da vantagem ao adversario, e a busca completa
        # prova a vitoria forcada da pessoa.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [_medida("vitoria", "igual", _ATINGIDO)],
        },
        valores_da_frase=lambda p, personagem: {"personagem": personagem},
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_vencer_em_n": Receita(
        nu_tipo_desafio=40,
        co_tipo_desafio="quatro_vencer_em_n",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroVencerEmN",
        # ✅ **No ar desde 21/10/2026** (T124c): com o preparo 22, a variante
        # `{lances: 7}` caiu na escada nos tres dias e foi promovida - so ela;
        # a 5 e a 6 ficaram fora (o porque esta no `EDITORIAL`).
        # "Venca em ate N lances". O job prova (T116) que a vitoria forcada
        # existe em N lances da pessoa e NAO em N-1: sem a segunda metade, um
        # "venca em 5" que se ganha em 2 seria um desafio de dois toques.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("lances_do_jogador", "menor_ou_igual", p["lances"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_segurar_magno": Receita(
        nu_tipo_desafio=41,
        co_tipo_desafio="quatro_segurar_magno",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroSegurarMagno",
        # ✅ **No ar desde 21/10/2026** (T124c): com 40 tentativas por
        # candidato, caiu na escada em 2 de 3 dias. ⚠️ E o primeiro tipo do
        # Quatro no ar com PREDICADO: o `_predicado` mora mais abaixo, e o
        # `lambda` so o procura na chamada.
        # "Segure o Magno": nao perca. O job prova que o empate existe e que a
        # MAIORIA das colunas legais perde - sem isso, qualquer lance seguraria.
        # ⚠️ O personagem e sempre o Magno, e quem restringe e o editorial
        # (`co_personagens`), e nao esta receita: ela so diz como se julga.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [_predicado("quatro_perdeu", "igual", False)],
        },
        valores_da_frase=lambda p, personagem: {"personagem": personagem},
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_vencer_diagonal": Receita(
        nu_tipo_desafio=43,
        co_tipo_desafio="quatro_vencer_diagonal",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroVencerDiagonal",
        # ✅ **No ar desde 21/10/2026** (T124c, defeito 1): com o perseguidor do
        # objetivo como solucionador (`gerador.SOLUCIONADOR_POR_TIPO`, v3), a
        # regua deu FOLGA `[3, 3, 3]` e escada em 2 de 3 dias (o 3o errou por
        # 0,02). Historico do backend, "2026-10-21 (9)".
        # "Venca com uma diagonal". ⚠️ `vitoria_diagonal` so vale 1 quando a
        # linha vencedora e DA PESSOA (`feitos_quatro.medir`): a diagonal do
        # adversario nao cumpre nada.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("vitoria_diagonal", "igual", _ATINGIDO),
            ],
        },
        valores_da_frase=lambda p, personagem: {"personagem": personagem},
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_encostadas": Receita(
        nu_tipo_desafio=46,
        co_tipo_desafio="quatro_encostadas",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroEncostadas",
        # ✅ **No ar desde 21/10/2026** (T124c, defeito 1): com o perseguidor do
        # objetivo como solucionador (`gerador.SOLUCIONADOR_POR_TIPO`, v3), a
        # regua deu FOLGA `[3, 3, 3]` e escada em 2 de 3 dias (o 3o errou por
        # 0,02). Historico do backend, "2026-10-21 (9)".
        # "Venca com N pecas encostadas". ⛔ O N e ABSOLUTO aqui, e quem o
        # calcula e o editorial (`parametros_efetivos`): o que ja esta encostado
        # na posicao publicada mais o `a_mais` da variante (regra 3 do catalogo,
        # R-22). Um N fixo escrito a mao ora nasceria cumprido, ora impossivel -
        # a mesma armadilha que o material relativo das damas fechou.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("pecas_encostadas", "maior_ou_igual", p["pecas"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "pecas": p["pecas"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_golpe_duplo": Receita(
        nu_tipo_desafio=44,
        co_tipo_desafio="quatro_golpe_duplo",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroGolpeDuplo",
        # ✅ **No ar desde 21/10/2026** (T124c): com a posicao do BANCO pescado
        # (`banco_forcavel_quatro`) e o perseguidor, a regua deu FOLGA `[3, 3, 3]`
        # e escada em 3 de 3 dias. Historico do backend, "2026-10-21 (13)".
        # "Venca fechando duas linhas com a mesma peca": as linhas que o lance
        # final fechou (`linhas_no_lance_final`), da pessoa.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("linhas_no_lance_final", "maior_ou_igual", p["linhas"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "linhas": p["linhas"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_linha_de_cinco": Receita(
        nu_tipo_desafio=45,
        co_tipo_desafio="quatro_linha_de_cinco",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroLinhaDeCinco",
        # ✅ **No ar desde 21/10/2026** (T124c): com a posicao do BANCO pescado
        # (`banco_forcavel_quatro`) e o perseguidor, a regua deu FOLGA `[3, 3, 3]`
        # e escada em 2 de 3 dias (o 1o errou por 0,05). Historico do backend,
        # "2026-10-21 (13)".
        # "Venca com cinco em linha": a maior linha vencedora da pessoa.
        # ⚠️ O tamanho e parametro (`tamanho`), e nao o 5 escrito aqui: numa
        # modalidade de alinhar 5 a frase pediria 6, e e so um INSERT.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("maior_linha", "maior_ou_igual", p["tamanho"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "tamanho": p["tamanho"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_sem_o_meio": Receita(
        nu_tipo_desafio=47,
        co_tipo_desafio="quatro_sem_o_meio",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroSemOMeio",
        # ✅ **No ar desde 22/10/2026** (T124c): com o piso de 9 lances da
        # pessoa (`banco_forcavel_quatro.PISO_POR_TIPO`, §8zzzq) e sem a Cacau
        # (§8zzzp), a regua de 18 dias deu FOLGA e escada em 13 de 18 dias
        # (o criterio e 12). Historico do backend, "2026-10-22 (3)".
        # "Venca sem jogar na coluna do meio". ⚠️ So existe em largura IMPAR: na
        # par nao ha coluna do meio, `lances_na_coluna_central` vale 0 sempre, e
        # o desafio viraria "venca" com outra frase. Quem recusa a modalidade
        # par e a geracao (T116), que sabe a largura; a receita nao a conhece.
        #
        # ⚠️ `<= 0`, e nao `igual 0`: a medida e `maior_melhor` no catalogo, e o
        # teto e a leitura natural de "nenhum lance la".
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("vitoria", "igual", _ATINGIDO),
                _medida("lances_na_coluna_central", "menor_ou_igual", 0),
            ],
        },
        valores_da_frase=lambda p, personagem: {"personagem": personagem},
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_encoste": Receita(
        nu_tipo_desafio=50,
        co_tipo_desafio="quatro_encoste",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroEncoste",
        # "Encoste N pecas em ate M lances" (T143 da spec 010, `DECISOES-do-dono.md`
        # §8zzzr; a proposta em `PROPOSTA-revisao-catalogo-quatro.md` §1). E o
        # primeiro tipo do Quatro que FECHA NO MEIO da partida: nao ha `vitoria` na
        # conjuncao, e a janela e a do "Coroe em ate N lances" das damas.
        # ✅ **No ar desde 22/10/2026**: a regua de 18 dias deu escada em 12, 12,
        # 12 e 13 de 18 nas quatro variantes (criterio 12). Historico do backend,
        # "2026-10-22 (6)".
        #
        # ⚠️ **O N e absoluto, e sai da posicao** (`editorial.parametros_efetivos`):
        # o que ja esta encostado na posicao publicada (`E`) mais o `a_mais` da
        # variante, que o editorial escreve como `M + k`. Com `a_mais <= M` o
        # desafio seria "jogue sempre colado" (cada lance encosta a peca nova), e
        # todos os niveis o cumpririam; o `k` pede JUNTAR pecas soltas, e a prova
        # (`provas_quatro.encoste`) recusa a posicao com menos de `k` delas.
        #
        # ⚠️ Vencer antes do alvo NAO cumpre: a partida acabou, e o juiz nao tem
        # mais lance para olhar. E a forma de todo desafio com prazo.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "lances_do_jogador", "n": p["lances"]},
            "clausulas": [
                _medida("pecas_encostadas", "maior_ou_igual", p["pecas"]),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "pecas": p["pecas"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_figura": Receita(
        nu_tipo_desafio=51,
        co_tipo_desafio="quatro_figura",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroFigura",
        # ✅ **No ar desde 27/10/2026** (T150): as variantes que a regua aprovou
        # sairam de `RECEITAS_FORA_DO_AR` para ca (promover e mover). ⚠️ E o
        # TIPO EM DESTAQUE do Quatro (`gerador.TIPO_EM_DESTAQUE`, DECISOES
        # §8zzzu): fica com metade dos dias do jogo.
        # "Forme a figura em ate M lances" (T147 da spec 010, `DECISOES-do-dono.md`
        # §8zzzr; a proposta em `PROPOSTA-revisao-catalogo-quatro.md` §2). Fecha NO
        # MEIO da partida, como o Encoste: a chegada e so a clausula `figura`
        # (T146), dentro da janela de M lances.
        #
        # ⚠️ **O desenho viaja na chegada**, lido do catalogo pelo nome
        # (`job/figuras_quatro.py`), e o aplicativo desenha a figura a partir
        # dela (T149). Figura nova e uma linha no catalogo, sem versao nova do
        # app: so o NOME dela na frase espera a versao seguinte (T152, abaixo).
        #
        # ⚠️ **O M e absoluto, e sai da posicao** (`editorial.parametros_efetivos`):
        # a distancia da figura na posicao publicada mais a folga da variante.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "lances_do_jogador", "n": p["lances"]},
            "clausulas": [
                figuras_quatro_mod.FIGURAS_QUATRO[p[figuras_quatro_mod.CHAVE_FIGURA]].clausula()
            ],
        },
        # ⚠️ **E o desenho viaja TAMBEM no enunciado** (`figura`, T149,
        # 27/10/2026): o app a desenha ao lado da frase em todo lugar -
        # inclusive onde so o objetivo chega, sem a chegada (o Historico, pelo
        # `meu-mes`). Sai do MESMO item do catalogo
        # que a clausula, e `test_figuras_quatro.py` confere os dois.
        #
        # ⚠️ **E o CODIGO da figura vai junto** (`codigo_figura`, T152,
        # `DECISOES-do-dono.md` §8zzzw): a frase passa a dizer QUAL e a figura
        # (*"Forme um Z em ate 7 lances"*). ⛔ O codigo, e nao o nome: o nome muda
        # com o idioma, e quem o traduz e o app (os tres `.arb`). Codigo que o
        # app nao conhece cai na frase generica ("Forme esta figura..."), e a
        # figura nova vai ao ar sem esperar versao.
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "personagem": personagem,
            "figura": list(
                figuras_quatro_mod.FIGURAS_QUATRO[p[figuras_quatro_mod.CHAVE_FIGURA]].desenho
            ),
            figuras_quatro_mod.CHAVE_CODIGO_DA_FIGURA: p[figuras_quatro_mod.CHAVE_FIGURA],
        },
    ),
    # ═════════════════════════════════════════════════════════════════════
    # Xadrez (T072 da spec 012): os onze tipos da 1.6.0, NO AR desde 21/11/2026
    # (T078, depois da regua da T077: 6 de 9 dias na escada, o criterio do
    # dono, `DECISOES-do-dono.md` §8zzzz64; historico do backend "2026-11-21
    # (10)" e "(11)"). ⚠️ No ar nao e na fila: quem poe o xadrez nos dias e a
    # adocao (T079), e a versao minima e a 1.6.0.
    # ═════════════════════════════════════════════════════════════════════
    # ⚠️ Moraram em [RECEITAS_FORA_DO_AR] ate passarem na regua (T077), como os
    # do Quatro, e a promocao (T078) os MOVEU para ca. Os numeros 60 a 70 sao os
    # da `0040_desafio_xadrez`, e o 71 (as duas espias) o da `0041`.
    #
    # ⚠️ **As chegadas sao a tabela de `contracts/desafio-xadrez.md` §2**, e
    # os vetores do juiz (`contratos/vetores-juiz-xadrez.json`) foram gerados
    # com elas: `scripts/gerar_vetores_juiz_xadrez.py` as monta por estas
    # receitas, e `tests/unitarios/test_receitas_do_xadrez.py` confere vetor a
    # vetor. Mudar uma chegada aqui e mudar o que os vetores ja provaram.
    #
    # ⚠️ **Toda janela e de LANCES DA PESSOA** (`lances_do_jogador`, o `lances`
    # dos parametros). Nos tres "Passe N lances" (proteger, nao perder, sem
    # levar xeque) a janela vem COM a clausula `lances_do_jogador >= N`: so a
    # janela deixaria cumprir "proteja a espia por 10 lances" quem jogasse um
    # lance e saisse (a forma do `pontinhos_paciencia`, T069).
    #
    # ⚠️ **As pecas da frase sao CODIGO** (`espia`, `alvo`, `come`, `comida`,
    # `peca`, `minha`, `dele`, contrato §2 e `DECISOES-do-dono.md` §8zzzz58), e
    # nao vem do editorial: quem as escolhe e a posicao do dia
    # (`job/posicoes_xadrez.py`, T073), que as poe nos parametros junto com a
    # `js_posicao_inicial`. O editorial guarda so os numeros (N e K).
    "xadrez_espia_comer": Receita(
        nu_tipo_desafio=60,
        co_tipo_desafio="xadrez_espia_comer",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezEspiaComer",
        # "Coma K pecas com o seu cavalo espiao em ate N lances". A espia viva e
        # a clausula de todos os tipos da espia: `espia_comida` so cresce, e a
        # violacao fecha o desafio como nao cumprido naquele lance (RF-XDR-191).
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("capturas_da_espia", "maior_ou_igual", p["capturas"]),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "capturas": p["capturas"],
            "espia": p["espia"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_espia_proteger": Receita(
        nu_tipo_desafio=61,
        co_tipo_desafio="xadrez_espia_proteger",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezEspiaProteger",
        # "Passe N lances sem deixar Tex comer o seu bispo espiao".
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "espia": p["espia"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_espia_atravessar": Receita(
        nu_tipo_desafio=62,
        co_tipo_desafio="xadrez_espia_atravessar",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezEspiaAtravessar",
        # "Leve a sua torre espia ate o outro lado do tabuleiro em ate N lances".
        # ⚠️ So torre, dama ou cavalo (contrato §2): o peao que chega la vira
        # outra peca, e o bispo nao chega a toda casa. Quem garante e a escolha
        # da espia (T073), e nao a receita.
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("espia_na_ultima_fileira", "igual", _ATINGIDO),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "espia": p["espia"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_espia_xeque": Receita(
        nu_tipo_desafio=63,
        co_tipo_desafio="xadrez_espia_xeque",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezEspiaXeque",
        # "De K xeques com a sua dama espia em ate N lances". O xeque descoberto
        # da espia conta: quem diz que ela deu xeque e o motor (`deu_xeque`).
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("xeques_da_espia", "maior_ou_igual", p["xeques"]),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "xeques": p["xeques"],
            "espia": p["espia"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_espia_alvo": Receita(
        nu_tipo_desafio=64,
        co_tipo_desafio="xadrez_espia_alvo",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezEspiaAlvo",
        # "Coma a torre marcada de Tex com o seu cavalo espiao em ate N lances".
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("alvo_comido_pela_espia", "igual", _ATINGIDO),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "alvo": p["alvo"],
            "personagem": personagem,
            "espia": p["espia"],
            "lances": p["lances"],
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_comer_com": Receita(
        nu_tipo_desafio=65,
        co_tipo_desafio="xadrez_comer_com",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezComerCom",
        # "Use os seus cavalos para comer K peoes em ate N lances". Sem espia, e
        # sem clausula que nao volta atras: perder peca nao quebra o desafio.
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("capturas_da_classe_marcada", "maior_ou_igual", p["capturas"]),
        ),
        # ⚠️ `comida` e OPCIONAL (contrato §2): sem ela, qualquer peca comida
        # pela classe `come` conta, e a frase diz "pecas". So entra nos valores
        # quando a posicao a escolheu - um `None` na frase seria um codigo que o
        # `select` do app nao conhece.
        valores_da_frase=lambda p, personagem: {
            "come": p["come"],
            "capturas": p["capturas"],
            **({"comida": p["comida"]} if p.get("comida") else {}),
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_nao_perder": Receita(
        nu_tipo_desafio=66,
        co_tipo_desafio="xadrez_nao_perder",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezNaoPerder",
        # "Passe N lances sem perder nenhum peao para Tex". ⚠️ A medida e a do
        # TIPO de peca (`pecas_perdidas_<peca>`, uma por tipo no catalogo, 65 a
        # 69): a pergunta F decidiu quantidades por tipo, e nao um total.
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
            _medida(f"pecas_perdidas_{p['peca']}", "menor_ou_igual", 0),
        ),
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "peca": p["peca"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_xeques_seguidos": Receita(
        nu_tipo_desafio=67,
        co_tipo_desafio="xadrez_xeques_seguidos",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezXequesSeguidos",
        # "De K xeques seguidos em ate N lances". ⚠️ K no maximo 4 (PRD §8.4):
        # com mais, a repeticao tripla pode empatar a partida antes - o vetor
        # `repeticao_tripla_nos_xeques_seguidos` mostra. Quem limita e o
        # editorial (o teste confere), e nao a receita.
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("maior_sequencia_de_xeques", "maior_ou_igual", p["xeques"]),
        ),
        valores_da_frase=lambda p, personagem: {
            "xeques": p["xeques"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_sem_levar_xeque": Receita(
        nu_tipo_desafio=68,
        co_tipo_desafio="xadrez_sem_levar_xeque",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezSemLevarXeque",
        # "Passe N lances sem levar xeque de Tex".
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("lances_do_jogador", "maior_ou_igual", p["lances"]),
            _medida("xeques_recebidos", "menor_ou_igual", 0),
        ),
        valores_da_frase=lambda p, personagem: {
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_dar_mate": Receita(
        nu_tipo_desafio=70,
        co_tipo_desafio="xadrez_dar_mate",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezDarMate",
        # "De xeque-mate em Tex em ate N lances" (N no maximo 5). E o unico
        # tipo do xadrez que ENCERRA a partida: `vitoria` so vale no fim.
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("vitoria", "igual", _ATINGIDO),
        ),
        valores_da_frase=lambda p, personagem: {
            "personagem": personagem,
            "lances": p["lances"],
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "xadrez_duas_espias": Receita(
        # ⚠️ O 71 e a linha da `0041_desafio_xadrez_duas_espias` (aprovada pelo
        # dono, `DECISOES-do-dono.md` §8zzzz64), no lugar da troca.
        nu_tipo_desafio=71,
        co_tipo_desafio="xadrez_duas_espias",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezDuasEspias",
        # "Coma K pecas com o seu cavalo e a sua torre espias em ate N lances".
        # A MESMA chegada do `xadrez_espia_comer`, com duas marcas: o medidor
        # soma as capturas das duas em `capturas_da_espia` ("vale o total": a
        # K pode vir de uma so), e `espia_comida` vale para qualquer uma - a
        # comida de uma fecha o desafio como nao cumprido (RF-XDR-191).
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("capturas_da_espia", "maior_ou_igual", p["capturas"]),
            _espia_viva(),
        ),
        valores_da_frase=lambda p, personagem: {
            "capturas": p["capturas"],
            "espia": p["espia"],
            "espia2": p["espia2"],
            "lances": p["lances"],
            "personagem": personagem,
        },
    ),
    # ═════════════════════════════════════════════════════════════════════════
    # O GAMAO (spec 014, T052; `contracts/desafio-gamao.md` §3)
    # ═════════════════════════════════════════════════════════════════════════
    #
    # ⚠️ **P e J nao vem do editorial: vem da CALIBRACAO** (§8zzzz105 do app),
    # que mede a posicao, ajusta a proposta e escolhe a sequencia de dados em que
    # o Tex cumpre e a Cacau quase nao. Os parametros sao `{"p": P, "j": J}`, e a
    # chegada montada aqui e a MESMA do `Calibrado.js_chegada()` (cadeado em
    # `test_receitas_do_gamao.py`). Os quatro no ar; o `gamao_tirar` esta em
    # `RECEITAS_FORA_DO_AR` (a mesma decisao).
    "gamao_comer": Receita(
        nu_tipo_desafio=80,
        co_tipo_desafio="gamao_comer",
        co_jogo="gamao",
        co_chave_objetivo="desafioObjetivoGamaoComer",
        # "Coma P pedras do <adversario> em ate J jogadas."
        montar=lambda p: _chegada_do_gamao(p, "pedras_comidas"),
        valores_da_frase=lambda p, personagem: _frase_do_gamao(p, personagem),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "gamao_trancar": Receita(
        nu_tipo_desafio=81,
        co_tipo_desafio="gamao_trancar",
        co_jogo="gamao",
        co_chave_objetivo="desafioObjetivoGamaoTrancar",
        # "Faca P pilhas de 2 ou mais pedras na sua reta final em ate J jogadas."
        montar=lambda p: _chegada_do_gamao(p, "pilhas_na_reta_final"),
        valores_da_frase=lambda p, personagem: _frase_do_gamao(p, personagem),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "gamao_escapar": Receita(
        nu_tipo_desafio=83,
        co_tipo_desafio="gamao_escapar",
        co_jogo="gamao",
        co_chave_objetivo="desafioObjetivoGamaoEscapar",
        # "Deixe a salvo as suas P pedras marcadas em ate J jogadas." As
        # marcadas vem na posicao publicada (`js_posicao_inicial["marcadas"]`).
        montar=lambda p: _chegada_do_gamao(p, "marcadas_a_salvo"),
        valores_da_frase=lambda p, personagem: _frase_do_gamao(p, personagem),
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "gamao_pilha": Receita(
        nu_tipo_desafio=84,
        co_tipo_desafio="gamao_pilha",
        co_jogo="gamao",
        co_chave_objetivo="desafioObjetivoGamaoPilha",
        # "Monte uma pilha de P pedras em ate J jogadas." (P > 5, RF-GAM-241.)
        montar=lambda p: _chegada_do_gamao(p, "maior_pilha"),
        valores_da_frase=lambda p, personagem: _frase_do_gamao(p, personagem),
    ),
}


def _predicado(chave: str, comparador: str, valor: Any) -> dict[str, Any]:
    """Uma clausula de predicado, no formato que o avaliador le.

    ⚠️ Predicado e uma pergunta de sim ou nao respondida por uma funcao
    **compilada** no aplicativo e no job (`motores/nucleo/chegada.py`). Por isso
    tipo que usa predicado novo so vai ao ar com versao nova do aplicativo - o
    `quatro_perdeu` chega na 1.4.0, junto com o jogo.
    """
    return {
        "tipo": "predicado",
        "chave": chave,
        "comparador": comparador,
        "valor": valor,
    }


# ═══════════════════════════════════════════════════════════════════════════
# AS RECEITAS FORA DO AR: escritas, aprovadas, e ainda nao publicaveis
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Os tipos do Quatro em Linha moram aqui, e nao em [RECEITAS]** (T115
# da spec 010, 20/10/2026). Eram dez; desde a T124c sao cinco: a `quatro_virada`
# passou na regua e foi promovida na T124b, o `quatro_vencer_em_n` (so a
# variante 7) e o `quatro_segurar_magno` passaram na remedicao de 21/10, e a
# `quatro_vencer_diagonal` e as `quatro_encostadas` passaram com o perseguidor
# do objetivo (T124c, defeito 1). A `quatro_unica_coluna` continua aqui
# APOSENTADA (`DECISOES-do-dono.md` §8zzzl), sem texto no app; golpe duplo e
# linha de cinco subiram com o banco pescado (21/10), o sem o meio espera a
# remedicao em 9 dias, e o `quatro_bloquear` tambem esta APOSENTADO
# (`DECISOES-do-dono.md` §8zzzo, 21/10/2026: o adversario cria 1 a 2 ameacas
# tapaveis por partida, e nem pedindo 1 o Magno chega ao piso; historico do
# backend "2026-10-21 (14)"). Eles nao sao
# propostas (essas ficam em
# `tipos_propostos.py`, esperando o dono): o dono os aprovou em 13/10/2026
# (`DECISOES-do-dono.md` §8zzz), e eles ja tem linha na `tb901_tipo_desafio`
# (migracao `0035`, numeros 40 a 49). O que falta e o resto das portas que
# todo tipo em [RECEITAS] precisa ter abertas:
#
#   1. **vetor de verificacao** (`contratos/vetores-verificacao-desafio.json`,
#      RF-DES-198) - sem ele o aplicativo e o servidor podem julgar diferente,
#      calados;
#   2. **a frase declarada no aplicativo** (`medidas_do_feito.json`, gerado por
#      `tool/gerar_manifesto_medidas_do_feito.dart`) e a chave `.arb` do
#      enunciado - a trava do job recusa o tipo sem ela;
#   3. **a escada da regua** (*"a Pita resolve, a Cacau nao"*, T116/T117): tipo
#      que nao passar nela fica no banco **sem receita** (R-22, *"tipo no banco
#      nao e tipo no ar"*).
#
# ⛔ **Promover e MOVER, e nao copiar**, como em `tipos_propostos.py`: no dia em
# que as tres portas abrirem, a entrada sai daqui e entra em [RECEITAS]. Uma
# receita escrita nos dois lugares seria duas fontes da verdade para a mesma
# regra, e `test_receitas_do_quatro.py` recusa.
#
# ⚠️ **Por que escrever agora, e nao no dia da promocao.** A forma de chegada e
# a parte que o juiz (T112) e os vetores precisam conhecer, e escrita aqui ela ja
# passa pelos mesmos cadeados dos tipos no ar: o avaliador a aceita, ela usa so o
# vocabulario fechado, e ninguem a cumpre sem jogar.
#
# ── A JANELA "ATE O FIM" E A JANELA `partida` ───────────────────────────────
#
# R-22 pede *"janela ate o fim"* nos tres tipos de "nao perca". ⛔ **Nao ha
# janela nova para isso**: o predicado `quatro_perdeu` responde `None` enquanto
# a partida nao acabou (`motores/quatro/feitos_quatro.responder_predicados`), e
# `None` nunca e `igual false`. Com a janela `partida`, a conjuncao so pode valer
# no lance que encerra o jogo - que e o que "ate o fim" quer dizer. E o juiz
# avalia esse lance seja de quem for (T113, a porta `terminou_ate`).
#
# ── OS MARCOS SE COMPARAM COM `igual 1` ─────────────────────────────────────
#
# O contrato escreve *"`vitoria` atingida"*; ⛔ `atingido` nao e comparador do
# vocabulario fechado (sao seis: `maior_ou_igual`, `menor_ou_igual`, `igual`,
# `diferente`, `em`, `fora_de`). Os marcos valem 1 ou 0 no medidor
# (`feitos_quatro.medir`), entao *atingido* e `igual 1` - a mesma forma que a
# proposta `damas_vitoria_relampago` ja usa.

#: Um marco atingido: as medidas `vitoria` e `vitoria_diagonal` valem 1 ou 0.
_ATINGIDO = 1


def _chegada_do_xadrez(lances: int, *clausulas: dict[str, Any]) -> dict[str, Any]:
    """A linha de chegada de um tipo do xadrez: a janela dos `lances` primeiros
    lances da PESSOA e a conjuncao das `clausulas` (contrato §2).

    ⚠️ As chaves saem nesta ordem (`versao`, `janela`, `clausulas`) porque os
    vetores do juiz foram gravados assim, e o gerador deles monta a chegada por
    aqui: o arquivo tem de sair byte-identico.
    """
    return {
        "versao": VERSAO_CHEGADA,
        "janela": {"tipo": "lances_do_jogador", "n": lances},
        "clausulas": list(clausulas),
    }


def _chegada_do_gamao(p: Mapping[str, Any], medida: str) -> dict[str, Any]:
    """A linha de chegada de um tipo do gamao (`contracts/desafio-gamao.md` §3):
    a janela das J primeiras jogadas da PESSOA (no gamao, um lance da fita e a
    vez inteira) e a medida do tipo, `maior_ou_igual P`.

    ⚠️ As chaves na ordem do `Calibrado.js_chegada()` (`versao`, `janela`,
    `clausulas`): a chegada gravada e a que a calibracao mediu.
    """
    return {
        "versao": VERSAO_CHEGADA,
        "janela": {"tipo": "lances_do_jogador", "n": p["j"]},
        "clausulas": [_medida(medida, "maior_ou_igual", p["p"])],
    }


def _frase_do_gamao(p: Mapping[str, Any], personagem: str) -> dict[str, Any]:
    """Os valores da frase de um tipo do gamao: P, J e o adversario do dia (no
    `comer` a frase fala dele: "Coma 3 pedras do Tex")."""
    return {"p": p["p"], "j": p["j"], "personagem": personagem}


def _espia_viva() -> dict[str, Any]:
    """"A espia nao foi comida": a clausula dos cinco tipos da espia (RF-XDR-191).

    `espia_comida` so cresce, e a violacao nao volta atras: o juiz fecha o
    desafio como nao cumprido no lance em que ela e comida. ⚠️ Uma funcao, e
    nao uma constante: cada chegada recebe o SEU dicionario, e quem alterar um
    nao altera os outros.
    """
    return _medida("espia_comida", "menor_ou_igual", 0)

RECEITAS_FORA_DO_AR: dict[str, Receita] = {
    "quatro_unica_coluna": Receita(
        nu_tipo_desafio=42,
        co_tipo_desafio="quatro_unica_coluna",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroUnicaColuna",
        # ⛔ APOSENTADA em 20/10/2026 (`DECISOES-do-dono.md` §8zzzl): tudo se
        # decidia no 1o lance (adivinhacao), e a pergunta e a mesma do Segure.
        # Fica fora do ar e sem texto no app; nada e apagado.
        # Era "Ache a unica coluna que nao perde": a MESMA chegada do
        # `quatro_segurar_magno`, e o que separava os dois tipos era a POSICAO
        # (exatamente uma coluna nao perde), provada na geracao.
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [_predicado("quatro_perdeu", "igual", False)],
        },
        valores_da_frase=lambda p, personagem: {"personagem": personagem},
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "quatro_bloquear": Receita(
        nu_tipo_desafio=48,
        co_tipo_desafio="quatro_bloquear",
        co_jogo="quatro",
        co_chave_objetivo="desafioObjetivoQuatroBloquear",
        # "Bloqueie N ameacas do adversario e nao perca". ⛔ O "e nao perca" e o
        # que obriga a esperar o fim (R-22): sem o predicado, o juiz daria o
        # desafio por cumprido no 3o bloqueio, antes de saber se a pessoa perde.
        # "Bloqueie", e nao "tape" (decisao do dono, §8zzz).
        montar=lambda p: {
            "versao": VERSAO_CHEGADA,
            "janela": {"tipo": "partida"},
            "clausulas": [
                _medida("ameacas_bloqueadas", "maior_ou_igual", p["ameacas"]),
                _predicado("quatro_perdeu", "igual", False),
            ],
        },
        valores_da_frase=lambda p, personagem: {
            "ameacas": p["ameacas"],
            "personagem": personagem,
        },
    ),
    # ═════════════════════════════════════════════════════════════════════
    # Xadrez: a troca, que saiu da 1.6.0 (21/11/2026, `DECISOES-do-dono.md`
    # §8zzzz64). Os outros onze foram ao ar na T078 ([RECEITAS]).
    # ═════════════════════════════════════════════════════════════════════
    "xadrez_troca": Receita(
        nu_tipo_desafio=69,
        co_tipo_desafio="xadrez_troca",
        co_jogo="xadrez",
        co_chave_objetivo="desafioObjetivoXadrezTroca",
        # ⛔ **SAIU DA 1.6.0 em 21/11/2026** (`DECISOES-do-dono.md` §8zzzz64):
        # quem decide se a troca acontece e o adversario (que pode nao comer de
        # volta), e nenhum N separou os niveis em seis reguas. Fica no banco
        # (tipo 69) e aqui, fora do ar, como os tipos 7 e 10 das damas; quem
        # entra no lugar dela e o `xadrez_duas_espias` (71). A promocao (T078)
        # NAO a leva para [RECEITAS].
        # "Troque um bispo seu por um cavalo de Tex em ate N lances". O par
        # (`minha`, `dele`) vem da posicao (`js_posicao_inicial.troca`), e o
        # medidor conta as duas ordens, no maximo uma troca por lance (T069).
        montar=lambda p: _chegada_do_xadrez(
            p["lances"],
            _medida("trocas_feitas", "maior_ou_igual", 1),
        ),
        valores_da_frase=lambda p, personagem: {
            "minha": p["minha"],
            "dele": p["dele"],
            "personagem": personagem,
            "lances": p["lances"],
        },
    ),
    # ─────────────────────────────────────────────────────────────────────────
    "gamao_tirar": Receita(
        nu_tipo_desafio=82,
        co_tipo_desafio="gamao_tirar",
        co_jogo="gamao",
        co_chave_objetivo="desafioObjetivoGamaoTirar",
        # ⛔ FORA DO RODIZIO desde 09/12/2026 (`DECISOES-do-dono.md` §8zzzz105):
        # tirar pedras com os dados dados e quase so sorte. Na medicao por
        # sequencia, em 320 sequencias, nenhuma em que o Tex cumpre e a Cacau
        # acerta ate 35% (a Cacau acertou de 93% a 96% onde o Tex acertou). O
        # tipo, a medida, a peneira e o juiz ficam; nada e apagado.
        # Era "Tire P pedras do tabuleiro em ate J jogadas."
        montar=lambda p: _chegada_do_gamao(p, "pedras_tiradas"),
        valores_da_frase=lambda p, personagem: _frase_do_gamao(p, personagem),
    ),
}


def receita_de(co_tipo_desafio: str) -> Receita:
    """A receita de um tipo. Falha alto se ele nao tiver uma.

    Raises:
        TipoSemReceita: sempre que o tipo nao estiver em [RECEITAS].
    """
    if co_tipo_desafio not in RECEITAS:
        raise TipoSemReceita(
            f"o tipo {co_tipo_desafio!r} nao tem receita. ⛔ Tipo sem receita nao "
            "e publicavel: o desafio sairia com uma linha de chegada que ninguem "
            "escreveu, e o julgamento devolveria 'nao cumpriu' para todo mundo. "
            f"Os que tem receita hoje: {sorted(RECEITAS)}"
        )
    return RECEITAS[co_tipo_desafio]


def tipos_do_jogo(co_jogo: str) -> list[str]:
    """Os tipos publicaveis daquele jogo, em ordem estavel.

    ⚠️ Ordem estavel importa: e ela que faz o rodizio ser reproduzivel, e um
    rodizio que muda de ordem a cada execucao publicaria o mesmo tipo dois dias
    seguidos de vez em quando.
    """
    return sorted(
        codigo for codigo, receita in RECEITAS.items() if receita.co_jogo == co_jogo
    )


# ═══════════════════════════════════════════════════════════════════════════
# ACERVOS POR VARIANTE — quando o acervo da receita nao serve a todas
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **O acervo da RECEITA continua sendo o caminho normal.** Ele serve a toda
# variante que so troca um numero da mesma tarefa, e e o que o gerador usa quando
# a publicacao nao declara nada (`Publicacao.moldes = None`, em `editorial.py`).
#
# ⛔ **Esta secao existe para o caso em que um acervo so NAO serve as variantes
# de um tipo**, e ele apareceu na maratona do gerador (18 a 26/09/2026): no
# `damas_capturar_multipla`, na faixa de 9 a 20 meios-lances, a pescaria deu
# **237** moldes para capturar duas pecas e **2** para capturar tres. Trocar o
# acervo da receita resolveria uma variante e quebraria a outra. O dono escolheu,
# em 30/09/2026, separar o acervo por variante (`docs/historico_decisoes.md`,
# 2026-09-26 (5) e 2026-09-30).
#
# ⚠️ **Por que as FENs moram AQUI, e nao dentro do editorial:** todo molde do
# projeto mora neste arquivo, e os cadeados de `test_moldes_de_damas.py` (posicao
# legal, molde trivial, FEN repetida entre tipos) leem daqui e do editorial.

#: O acervo da variante `{pecas: 2, lances: 8}` do `damas_capturar_multipla`.
#:
#: Saiu do diario da maratona (`maratona_damas_capturar_multipla.jsonl`, 4.881
#: posicoes reais de `fens_damas_prd_e_des.json`, teto de 26 meios-lances), por
#: quatro condicoes, na ordem em que cortaram:
#:
#:     706  cumprem `pecas=2` em 3+ das 4 modalidades  (MINIMO_DE_MODALIDADES)
#:     198  distancia media de 9 a 15 meios-lances      (a faixa, dentro da frase)
#:     109  nao estao no acervo de OUTRO tipo            (89 sairam)
#:     105  nao estao no acervo da RECEITA deste tipo    (4 sairam)
#:
#: ⚠️ **15, e nao 20, e a janela da frase.** A variante promete *"em ate 8
#: lances"*, e o 8o lance de quem resolve e o meio-lance 15; um molde que so
#: cumpre em 17 seria recusado pela propria janela, todo dia em que fosse
#: sorteado. O teto de busca dela e 16, pelo mesmo motivo.
#:
#: ⚠️ **As colisoes cedem deste lado** porque o acervo mais novo e quem cede
#: (regra de `test_nenhum_molde_APARECE_NOS_DOIS_tipos`): o jogador que resolveu
#: um sacrificio nao deve reencontrar aquele tabuleiro num desafio de captura. E
#: os 4 que ja estavam no acervo da receita sairam pela mesma razao, dentro do
#: tipo: a de tres pecas os publica.
#:
#: ⚠️ **Parte da peneira foi medida com o motor Python antigo** (a troca para o
#: Dart foi em 25/09, no meio da pescaria). Isso muda qual FEN entrou na lista, e
#: nunca o desafio publicado: o gabarito sai da geracao do dia, com o motor do
#: dia, e o piso recusa ali o que nao atender.
#:
#: Ordem: modalidades validas, depois o mais longo (criterio 6 do dono, *"de
#: preferencia muitos lances"*). O comentario de cada linha e
#: `modalidades validas/4 · meios-lances, media das modalidades`.
MOLDES_DA_CAPTURA_DE_DUAS_EM_OITO: tuple[str, ...] = (
    "W:W13,14,17,20,21,24,25,28,30,31,32:B1,3,4,6,7,8,10,11,15,16",   # 4/4 · lance 15.0
    "W:W20,21,22,23,25,27,28,29,30,31,32:B1,2,4,5,6,7,8,11,12,13,14",   # 4/4 · lance 14.5
    "W:W18,21,25,28,29,30,31,32:B1,2,4,5,6,7,8,9,13,19",   # 4/4 · lance 14.0
    "W:W12,17,20,21,22,23,25,27,29:B1,2,4,5,7,10,11,15",   # 4/4 · lance 14.0
    "W:W18,21,23,24,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,12,17",   # 4/4 · lance 14.0
    "W:W10,17,20,25,28,29,31,32:B2,4,5,6,9,11,12",   # 4/4 · lance 13.5
    "W:W17,20,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,7,8,10,11,13,19",   # 4/4 · lance 13.5
    "W:W17,21,22,23,25,26,27,28,29,31,32:B1,2,3,4,5,8,9,12,13,15,20",   # 4/4 · lance 13.0
    "W:W20,21,22,24,25,26,28,29,30,31,32:B1,2,3,4,6,7,8,11,12,14,18",   # 4/4 · lance 13.0
    "W:WK1,13,20,21,22,23,24,25,26,28,32:B2,3,5,9,11,12,15,16,19",   # 4/4 · lance 13.0
    "W:W13,17,18,19,22,23,24,26,27,28,30:B2,5,6,8,9,10,11,12,16,20,21",   # 4/4 · lance 12.5
    "W:W19,20,21,22,23,25,26,27,29,30,31:B1,3,4,5,6,7,9,10,11,12,14",   # 4/4 · lance 12.5
    "W:W10,21,22,24,25,27,28,29,30,31:B1,2,3,4,5,8,9,11,20",   # 4/4 · lance 12.5
    "W:W18,21,22,23,24,25,26,27,28,29,30,32:B1,2,4,5,6,7,8,10,11,12,13,15",   # 4/4 · lance 12.0
    "W:W13,21,22,23,24,27,28,29,30,32:B1,2,3,4,5,11,12,15,16,20",   # 4/4 · lance 12.0
    "W:W16,17,20,22,25,26,28,29,30,31,32:B1,2,3,4,5,7,10,11,12,13",   # 4/4 · lance 11.5
    "W:W12,19,20,21,22,26,27,28,31:B3,4,8,10,13,14,15,17",   # 4/4 · lance 11.5
    "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,14,15",   # 4/4 · lance 11.5
    "W:WK1,14,17,20,21,22,24,25,26,27,28,32:B4,6,7,8,10,11,12,13,15,16",   # 4/4 · lance 11.5
    "W:WK3,17,20,21,22,23,25,29,30,31,32:B1,2,4,5,7,9,10,14,15",   # 4/4 · lance 11.5
    "W:W20,21,22,24,25,28,29,30,31,32:B1,2,3,4,6,8,11,12,14,18",   # 4/4 · lance 11.0
    "W:WK7,21,28,29,31,32:B4,5,8,9,12,13,22,23",   # 4/4 · lance 11.0
    "W:W20,21,24,25,26,28,29,30,31,32:B1,2,3,4,6,7,8,12,14,18",   # 4/4 · lance 11.0
    "W:W14,K15,20,24,29,31,32:B5,8,9,12,17,18,22,K23",   # 4/4 · lance 11.0
    "W:W13,19,20,21,22,25,27,28,29,31:B3,4,5,6,8,10,12,15,18",   # 4/4 · lance 11.0
    "W:W17,19,20,21,22,23,24,29,31,32:B1,4,5,6,8,9,10,11,12,14",   # 4/4 · lance 11.0
    "W:W12,19,20,21,22,24,25,28,29,31,32:B1,3,4,5,7,8,10,11,13,15",   # 4/4 · lance 11.0
    "W:WK1,20,22,26,28,29,32:B4,11,12,13,14,16",   # 4/4 · lance 10.5
    "W:WK2,13,18,20,21,22,24,26,28,29,30,32:B1,3,4,5,6,9,12,15,16",   # 4/4 · lance 10.5
    "W:W18,19,21,22,23,25,27,29,30,31,32:B1,2,3,5,8,9,10,11,12,13,20",   # 4/4 · lance 10.5
    "W:W15,17,19,21,25,29,31:B4,5,6,9,10,12,14",   # 4/4 · lance 10.5
    "W:W19,21,22,23,24,25,28,29,30,31,32:B1,2,3,4,5,7,11,12,13,15,16",   # 4/4 · lance 10.0
    "W:W17,18,21,22,25,27,28,31,32:B3,4,5,7,9,10,11,12,13,20",   # 4/4 · lance 10.0
    "W:WK7,21,28,29,31,32:B4,5,6,8,12,13,18,22",   # 4/4 · lance 10.0
    "W:W13,18,22,23,24,26,27,28,30,31,32:B1,2,3,4,6,8,9,10,12,20,21",   # 4/4 · lance 10.0
    "W:W17,20,21,22,23,25,28,31,32:B3,4,5,6,7,9,11,12,13,16,24",   # 4/4 · lance 9.5
    "W:W18,19,20,21,22,23,25,26,27,28,29,31:B3,4,5,6,7,8,9,10,11,12,13,17",   # 4/4 · lance 9.5
    "W:W14,18,21,22,23,26,29:B1,5,7,8,9,11,12,13,16,K31,K32",   # 4/4 · lance 9.5
    "W:WK13,14,17,18,21,25,27,28,29,31:B1,5,7,10,11,12,16,20,23",   # 4/4 · lance 9.0
    "W:W21,22,23,24,25,26,27,28,29,32:B2,3,4,6,7,10,11,13,14,15,19",   # 4/4 · lance 9.0
    "W:W13,15,17,18,22,29,30,31,32:B2,4,5,6,7,8,9,12,16",   # 4/4 · lance 9.0
    "W:W18,20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,13,15",   # 4/4 · lance 9.0
    "W:W20,21,24,25,28,29,30,31,32:B1,2,3,4,6,8,12,14,18",   # 4/4 · lance 9.0
    "W:W21,22,26,29,30,32:B4,5,7,9,14,15",   # 3/4 · lance 15.0
    "W:W17,20,29,30,31,32:B4,8,11,12,16,18,21",   # 3/4 · lance 15.0
    "W:W20,22,23,24,26,27,28,29:B7,8,9,10,12,13,15,K25",   # 3/4 · lance 14.3
    "W:WK4,13,19,21,22,26,28,29,30,32:B2,5,6,9,10,11,12,14",   # 3/4 · lance 14.3
    "W:W13,14,20,26,27,29,30,31,32:B1,2,3,4,5,6,12,15,18",   # 3/4 · lance 14.3
    "W:W20,22,23,25,27,28,29,32:B2,4,5,10,11,12,13,16",   # 3/4 · lance 14.3
    "W:W20,21,22,23,24,25,26,27,29,30,31,32:B1,2,3,4,5,6,7,8,10,12,13,15",   # 3/4 · lance 14.3
    "W:W13,20,22,23,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,9,10,11,12,15,16",   # 3/4 · lance 13.7
    "W:W19,20,21,22,24,25,26,28,29,30,31,32:B2,3,4,5,6,7,8,9,10,11,12,13",   # 3/4 · lance 13.7
    "W:W21,22,23,26,27,28,29,31,32:B1,2,3,4,5,7,13,15,16",   # 3/4 · lance 13.7
    "W:W18,20,22,23,24,27,28,29:B7,9,10,11,12,13,15,K30",   # 3/4 · lance 13.7
    "W:W13,20,21,22,23,24,28,29,30,31,32:B4,5,6,7,9,10,11,12,14,15,16",   # 3/4 · lance 13.7
    "W:W18,21,22,24,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,10,11,13",   # 3/4 · lance 13.7
    "W:WK1,14,20,24,26,29,32:B4,11,12,16,17,21",   # 3/4 · lance 13.7
    "W:W13,18,22,26,28,29,30,31,32:B1,4,5,8,9,10,11,12,15",   # 3/4 · lance 13.7
    "W:W20,22,29,32:B4,5,7,9,11,12,13,K14,16",   # 3/4 · lance 13.0
    "W:W18,19,21,23,25,26,28,29,30,31,32:B1,3,4,5,7,8,10,11,12,13,14",   # 3/4 · lance 13.0
    "W:W17,20,21,22,23,25,26,27,28,30,31,32:B1,3,4,5,6,7,8,10,11,12,14,15",   # 3/4 · lance 13.0
    "W:W20,21,22,24,25,28,29,30,31,32:B1,2,3,4,5,6,8,11,13,23",   # 3/4 · lance 13.0
    "W:W17,18,21,22,23,24,27,28,29,30,31,32:B2,3,4,5,6,7,8,9,10,11,13,16",   # 3/4 · lance 13.0
    "W:W18,20,21,22,23,25,26,27,28,29,31,32:B1,2,3,4,5,6,8,9,11,14,16,19",   # 3/4 · lance 13.0
    "W:W20,23,25,26,27,28,29,32:B1,2,4,10,11,12,13,16",   # 3/4 · lance 12.3
    "W:W13,17,18,19,22,29,30,31,32:B2,3,4,5,6,7,9,12,16",   # 3/4 · lance 12.3
    "W:W17,19,20,21,22,24,28,29,31:B1,4,7,8,10,11,12,13",   # 3/4 · lance 12.3
    "W:W9,13,17,20,21,24,25,26,27,28,30:B3,4,5,6,7,10,11,12,15,19",   # 3/4 · lance 12.3
    "W:W15,18,21,23,24,25,27,29,30,31,32:B1,3,4,5,7,8,11,12,13,14,17",   # 3/4 · lance 12.3
    "W:W12,13,19,20,21,24,25,28,29,31,32:B3,4,6,7,8,9,10,11,14,15",   # 3/4 · lance 12.3
    "W:W13,20,24,27,28,29,30,31:B4,5,8,11,12,15,18,23",   # 3/4 · lance 12.3
    "W:W18,21,22,23,24,26,27,28,29,30,31,32:B1,2,3,4,5,6,8,9,10,11,12,15",   # 3/4 · lance 12.3
    "W:W18,21,23,24,25,28,29,30,31,32:B1,2,3,4,5,11,12,13,14,20",   # 3/4 · lance 11.7
    "W:W15,19,20,21,24,26,29,31:B3,4,9,11,12,14,17",   # 3/4 · lance 11.7
    "W:W10,13,20,21,22,23,24,25,26,28,32:B2,3,5,6,8,9,11,15,16,19",   # 3/4 · lance 11.7
    "W:W19,20,21,22,25,26,27,28,29,30,31,32:B1,2,3,4,5,7,8,9,10,11,12,14",   # 3/4 · lance 11.7
    "W:W13,21,22,23,24,25,26,27,28,32:B1,2,3,4,7,8,15,16,17",   # 3/4 · lance 11.7
    "W:W21,22,23,24,25,26,27,28,29,30,32:B1,2,3,4,5,8,9,11,12,13,14",   # 3/4 · lance 11.7
    "W:W20,22,23,26,28,29,31,32:B3,4,9,10,12,13,15,K30",   # 3/4 · lance 11.7
    "W:W13,21,22,25,26,28,29,30,31,32:B1,2,4,5,6,8,10,15",   # 3/4 · lance 11.0
    "W:W19,21,23,25,26,28,29,30,31,32:B1,3,4,7,8,10,11,12,13,14",   # 3/4 · lance 11.0
    "W:W10,15,29,31,32:B3,4,5,8,12,13,17,22,28,K30",   # 3/4 · lance 11.0
    "W:W13,16,17,20,21,22,25,26,28,32:B4,5,6,7,8,10,11,15,18",   # 3/4 · lance 11.0
    "W:W10,13,20,21,22,23,24,26,28,29,32:B1,2,3,6,8,9,11,15,16,19",   # 3/4 · lance 11.0
    "W:WK10,11,15,20,21,28,29,32:B1,2,4,6,13,16,K22",   # 3/4 · lance 10.3
    "W:W19,20,21,22,24,25,27,28,29,30,32:B1,3,4,5,6,7,9,10,11,12,15",   # 3/4 · lance 10.3
    "W:W17,20,21,25,27,K28,29,30,32:B2,3,4,5,11,12,18",   # 3/4 · lance 10.3
    "W:W18,23,25,28,29,30,31,32:B4,6,7,8,10,12,13,16,21",   # 3/4 · lance 10.3
    "W:W13,20,24,25,28,30,31:B4,5,8,11,12,15,18,K32",   # 3/4 · lance 10.3
    "W:WK1,20,21,22,23,24,25,26,27,28:B3,5,11,12,13,15,16,19",   # 3/4 · lance 10.3
    "W:W18,19,20,21,23,25,26,27,29,30,31:B1,3,4,5,6,7,9,10,11,12,17",   # 3/4 · lance 10.3
    "W:W20,21,22,23,25,26,27,28,29,30,31,32:B1,2,3,4,5,6,7,8,11,12,13,14",   # 3/4 · lance 10.3
    "W:W11,17,20,21,22,24,29,30,32:B1,2,3,4,7,9,10,16",   # 3/4 · lance 10.3
    "W:W18,19,20,21,22,23,26,27,29,30,31:B1,4,5,6,7,8,9,10,11,12,17",   # 3/4 · lance 9.7
    "W:W13,20,21,22,23,24,26,28,29,30:B1,2,6,8,9,11,12,15,16",   # 3/4 · lance 9.7
    "W:W13,19,20,24,28,29:B4,6,8,9,11,12,25",   # 3/4 · lance 9.7
    "W:W13,14,17,20,21,24,25,26,27,28,30:B1,3,4,6,7,10,11,12,15,19",   # 3/4 · lance 9.7
    "W:W19,20,21,24,26,29,31:B3,9,11,12,14,17",   # 3/4 · lance 9.7
    "W:W18,20,21,22,23,24,25,26,29,31,32:B1,4,5,7,8,9,11,12,13,15,16",   # 3/4 · lance 9.0
    "W:WK13,K17,21,25,27,29,31,32:B4,5,12,20,28",   # 3/4 · lance 9.0
    "W:W19,20,21,24,25,28,29,30,31,32:B2,3,4,7,8,11,12,13,14",   # 3/4 · lance 9.0
    "W:W13,14,17,20,21,24,25,26,28,30,32:B1,3,4,6,7,8,10,11,15,19",   # 3/4 · lance 9.0
    "W:W20,21,22,23,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,12,13,14,24",   # 3/4 · lance 9.0
    "W:W18,20,21,22,23,24,25,26,27,28,29:B1,4,5,8,9,11,12,13,14,15,16",   # 3/4 · lance 9.0
    "W:W18,20,21,22,25,26,28,29,30,31,32:B1,2,3,4,5,6,7,8,9,12,19",   # 3/4 · lance 9.0
)
