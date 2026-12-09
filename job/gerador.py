"""O GERADOR DE CANDIDATOS a desafio do dia (RF-DES-010/011/201, T034).

═══════════════════════════════════════════════════════════════════════════
O QUE ELE FAZ, NA ORDEM
═══════════════════════════════════════════════════════════════════════════

    1. escolhe o JOGO       — rodizio por data
    2. escolhe o TIPO       — rodizio, sem repetir o do dia anterior
    3. escolhe o PERSONAGEM — o adversario do dia
    4. gera VARIOS candidatos, mede cada um e devolve os melhores

⚠️ **O nome do personagem entra no ENUNCIADO** — *"feche 4 caixas em 2 turnos
jogando contra a Pita"* —, e nao e enfeite: e ele que diz o **tamanho da tarefa**.
O mesmo objetivo contra a Cacau e contra o Magno sao dois desafios diferentes, e
quem le a frase precisa saber qual dos dois esta pegando.

═══════════════════════════════════════════════════════════════════════════
⚠️ AS DUAS PORTAS QUE UM CANDIDATO PRECISA ATRAVESSAR
═══════════════════════════════════════════════════════════════════════════

    receita  → existe regra escrita para este tipo?      (`tipos_de_desafio.py`)
    vetor    → os dois lados leem essa regra igual?      (`contratos/…json`)

⛔ **Faltando qualquer uma, o tipo nao e publicavel.** Sao duas portas para a
mesma falha silenciosa, fechadas por caminhos diferentes: a receita garante que
existe regra; o vetor garante que Dart e Python concordam sobre ela.

═══════════════════════════════════════════════════════════════════════════
⚠️ O QUE ESTE ARQUIVO NAO FAZ
═══════════════════════════════════════════════════════════════════════════

⛔ **Nao mede a dificuldade** — isso e a regua (T035), que roda os tres mascotes
que nao sao o adversario do dia.
⛔ **Nao grava** — isso e T038, e la mora a idempotencia.
⛔ **Nao aprova** — quem aprova e o dono, no painel de curadoria. Tudo o que sai
daqui nasce **candidato**.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

from motores.damas.motor_damas import EstadoDamas, MotorDamas, estado_inicial
from motores.nucleo.orcamento import Orcamento
from motores.nucleo.papeis import NivelDeMotor
from motores.pontinhos import abertura_forcada
from motores.pontinhos import guloso as guloso_mod
from motores.pontinhos.motor_pontinhos import EstadoPontinhos
from motores.pontinhos.politica import JogadorPontinhos
from motores.quatro import contrato_quatro, feitos_quatro
from motores.quatro.jogador_quatro import JogadorQuatro
from motores.quatro.motor_quatro import EstadoQuatro
from motores.xadrez import contrato_xadrez

from api.aparelhos.regras import chave_da_versao

from . import adocao as adocao_mod
from . import banco_forcavel_quatro as banco_quatro_mod
from . import editorial as editorial_mod
from . import figuras_quatro as figuras_quatro_mod
from . import gabarito as gabarito_mod
from . import posicoes_de_autoplay_pontinhos as autoplay_mod
from . import posicoes_de_autoplay_quatro as autoplay_quatro_mod
from . import posicao_inicial as posicao_mod
from . import provas_quatro as provas_quatro_mod
from . import posicoes_xadrez as posicoes_xadrez_mod
from . import provas_xadrez as provas_xadrez_mod
from . import semente as semente_mod
from . import solucionadores as solucionadores_mod
from . import vizinhanca as vizinhanca_mod
from .regua import vez_de
from .espelho_de_damas import com_as_brancas_a_jogar, com_o_adversario_a_jogar
from .moldes_de_damas import material_de_quem_joga, objetivo_no_primeiro_lance
from .perfil import NIVEL_POR_PERSONAGEM
from .tipos_de_desafio import RECEITAS, Receita, receita_de, tipos_do_jogo

RAIZ = Path(__file__).resolve().parents[1]
VETORES = RAIZ / "contratos" / "vetores-verificacao-desafio.json"

#: Os vetores do juiz do GAMAO (spec 014, T049), num arquivo proprio: cada
#: vetor so se julga com a semente dos dados do dia (`nu_semente`), que os
#: leitores do arquivo comum (o teste Python e o do app) nao passam. Para a
#: porta dos vetores ([tipos_com_vetor]) eles contam do mesmo jeito.
VETORES_DO_GAMAO = RAIZ / "contratos" / "vetores-juiz-gamao.json"

#: Os jogos do rodizio, em ordem estavel.
#:
#: ⛔ **A velha NAO entra, e desde 10/09/2026 isso e decisao de PRODUTO, e nao
#: pendencia tecnica** (`DECISOES-do-dono.md` §8g): *"jogo da velha nao teremos
#: no desafio pois ele nao tem muita variacao. E um jogo chato, nao ha formas
#: diferentes de jogar para caber num desafio."*
#:
#: ⚠️ A diferenca importa para quem ler isto depois. Ate aquela data a ausencia
#: era falta de peca — sem medidor no juiz e sem vetores —, e parecia uma tarefa
#: esperando a vez. Agora ela **nao ganha** medidor nem vetores para este fim: o
#: esforco nao se justifica, e a T050(a) deixou de pedir "os tres jogos".
#:
#: ⚠️ Jogo NOVO continua entrando pela regra antiga: com medidor **e** vetores,
#: nunca com uma so das duas.
JOGOS_DO_RODIZIO = ("pontinhos", "damas")

#: Os jogos que entram pela ADOÇÃO GRADUAL (T120 da spec 010, R-23), em ordem
#: estável: os dias deles saem da faixa de adoção (`job/adocao.py`), e não da data.
#:
#: ⛔ **Um jogo daqui NUNCA entra em `JOGOS_DO_RODIZIO`**, nem quando chega ao
#: rodízio pleno: aquela tupla é o divisor de `dias // len(JOGOS_DO_RODIZIO)`, e
#: um 3º jogo nela mudaria de fase o tipo, a modalidade e a variante do Pontinhos
#: e das damas. A frequência do pleno (1 em 3) sai da mesma regra dos dias.
#:
#: ⚠️ **Estar aqui não põe o jogo no ar sozinho.** Enquanto nenhum aparelho tiver
#: a versão mínima do jogo (`versao_minima_do_jogo`), a faixa é "não aparece", e a
#: fila é exatamente a de antes - é o caso do `des` e do `prd` até o app 1.4.0.
#:
#: ⚠️ **O xadrez entrou em 21/11/2026** (T079 da spec 012, R-33), pedindo a
#: 1.6.0 (`editorial.VERSAO_MINIMA_DO_XADREZ`): até um aparelho ter essa versão,
#: ele não toma dia nenhum, e a fila do Quatro, do Pontinhos e das damas é a de
#: antes (`tests/unitarios/test_adocao_nao_muda_a_fila.py`).
#:
#: ⚠️ **O gamão entrou em 08/12/2026** (T908 da spec 014, F-17), por ÚLTIMO, e a
#: ordem importa: o `escolher_jogo` pergunta aos jogos novos nesta ordem, e um dia
#: que caísse na janela de dois deles fica com o primeiro. Assim o gamão nunca
#: toma um dia do Quatro nem do xadrez (ver `DESLOCAMENTO_DA_ADOCAO`). Desde a
#: T052 (09/12/2026) o editorial tem os quatro tipos dele; um jogo da tupla sem
#: tipo publicável ficaria em "não aparece" (`tem_publicacao_no_ar`).
JOGOS_EM_ADOCAO = ("quatro", "xadrez", "gamao")

#: Onde começa, na volta da regra dos dias (`adocao.dia_do_jogo_novo`), a janela
#: de cada jogo em adoção.
#:
#: ⚠️ **Escrito por jogo, e não calculado pela posição na tupla.** Até a T079 o
#: deslocamento era `indice / len(JOGOS_EM_ADOCAO)`: com o Quatro sozinho, 0; um
#: 2º jogo na tupla não mudava o do Quatro só porque ele era o primeiro. Uma
#: reordenação, ou um 3º jogo, trocaria os dias do Quatro sem erro nenhum. Fixo
#: aqui, o dia de um jogo não depende de quem mais está em adoção.
#:
#: ⚠️ **Por que 0,5 para o xadrez.** A janela de cada jogo é `[d, d + 1/N)`, e
#: o maior pedaço que uma faixa dá é 1/3 (o "1 em 3"). Com o Quatro em
#: `[0, 1/3)` e o xadrez em `[0,5; 0,833)`, as duas janelas nunca se tocam, em
#: nenhuma combinação de faixas: o xadrez nunca toma um dia do Quatro, e o Quatro
#: nunca perde um dia para ele (cadeado em `test_adocao_nao_muda_a_fila.py`).
#: A faixa forçada do `des` (`--forcar-jogo`, "1 em 1") ocupa a volta inteira, e
#: por isso ela é de um jogo só (`rodar_job_local.frequencias_forcadas`): com
#: dois jogos em "1 em 1", o primeiro do dicionário levaria todo dia.
#:
#: ⚠️ **O gamão em 2/3 (T908 da spec 014).** O deslocamento `d` põe a janela de
#: um jogo em `[1 - d, 1 - d + 1/N)` da volta: a do gamão começa em 1/3, logo
#: depois do maior pedaço do Quatro. Com três jogos de até 1/3 cada, as janelas
#: não cabem sem se tocar: na faixa de 1 em 6 a do gamão (`[1/3; 1/2)`) não toca
#: nenhuma outra, em nenhuma faixa delas; nas faixas maiores ela invade o começo da
#: do xadrez, e esse dia fica com o xadrez, que vem antes na tupla. O gamão só
#: perde dias; o Quatro e o xadrez nunca perdem um dia para ele.
DESLOCAMENTO_DA_ADOCAO = {"quatro": 0.0, "xadrez": 0.5, "gamao": 2 / 3}

#: Os quatro mascotes, na ordem da escada de dificuldade.
PERSONAGENS = ("cacau", "pita", "tex", "magno")

#: O TIPO EM DESTAQUE de cada jogo: o que ocupa METADE dos dias dele.
#:
#: ⚠️ **Decisão do dono, 27/10/2026** (`DECISOES-do-dono.md` §8zzzu, no
#: frontend): *"Este desafio das figuras será um dos mais legais do App. Eu
#: gostaria que ele aparecesse mais vezes, que não fosse tão raro."* Sem peso, o
#: "Forme a figura" seria 1 tipo entre 10 do Quatro, e sairia em menos de 1 dia
#: por mês no começo da adoção.
#:
#: ⚠️ **"Metade" é dos dias DAQUELE jogo**, e não do calendário: o destaque não
#: toma dia de outro jogo. Quem decide o jogo do dia continua sendo
#: `escolher_jogo`; isto só decide como os dias do jogo se dividem entre o
#: destaque (um sim, um não) e os outros tipos dele (a outra metade, no rodízio
#: de sempre).
#:
#: ⚠️ **Só vale enquanto o tipo estiver no ar** (`tipos_do_jogo`): antes da
#: promoção a entrada aqui não muda nada.
TIPO_EM_DESTAQUE: dict[str, str] = {"quatro": "quatro_figura"}


@dataclass(frozen=True, slots=True)
class VizinhosDoDestaque:
    """O que a FILA diz do tipo em destaque ao redor de um dia.

    É lido do banco UMA vez por dia gerado (`job.repositorio`), antes da
    geração, e passado às duas escolhas que dependem dele: a do tipo
    (`escolher_tipo`, que o job chama e a geração chama de novo) e a da variante
    (`escolher_variante`). Pela mesma razão da `tipos_recentes`: se cada lado
    lesse a fila por conta própria, os dois poderiam discordar.

    Atributos:
        anterior_e_destaque: o dia DAQUELE jogo imediatamente antes deste, na
            fila, foi do tipo em destaque.
        seguinte_e_destaque: o dia daquele jogo imediatamente DEPOIS deste já
            está na fila e é do destaque. ⚠️ Só acontece quando o dia é um
            buraco no meio da fila (a compactação move desafios de data); sem
            olhar para a frente, o buraco poderia virar o segundo dia seguido.
        vezes_publicado: quantas vezes o destaque já saiu ANTES deste dia. É o
            contador da variante dele (ver `escolher_variante`).
    """

    anterior_e_destaque: bool = False
    seguinte_e_destaque: bool = False
    vezes_publicado: int = 0

#: As modalidades que cada jogo rodizia. Tupla vazia = o jogo nao tem modalidade.
#:
#: ⚠️ **Decisao do dono, 10/09/2026: "quanto mais variado, melhor"** — e a medicao
#: apoiou. Os quatro regulamentos rodam nos MESMOS moldes (todos sao damas de 32
#: casas; o que muda sao as regras, nao o tabuleiro), e a taxa de geracao melhora:
#: dos 8 moldes de hoje, brasileira resolveu 4, anglo 5, **portuguesa 7** e casa 4.
#: Rodiziar nao so quadruplica a variedade — alivia o gargalo que e achar
#: candidato.
#:
#: ⚠️ **`casa` nao e regulamento de federacao**: e a variante do proprio projeto —
#: brasileiras sem a Lei da Maioria, *"como a maior parte das pessoas joga em casa
#: no Brasil"*. Para o Desafio do Dia ela pode ser a **mais** familiar, e nao a
#: menos.
#:
#: ⛔ **E a modalidade PRECISA aparecer no enunciado.** Sem isso, quem so joga
#: brasileira receberia regras anglo — pedra sem captura para tras, coroacao
#: encerrando o lance, **as pretas comecando** — e concluiria que o aplicativo
#: esta quebrado. E por isso que ela entra em `js_objetivo`.
MODALIDADES_POR_JOGO: dict[str, tuple[str, ...]] = {
    "pontinhos": (),
    "damas": ("brasileira", "anglo", "portuguesa", "casa"),
    # ⚠️ As modalidades que o contrato declara E que tem acervo de autoplay
    # (T117): lidas, e nao escritas aqui, porque modalidade e DADO (RF-QTR-020,
    # cadeado em `test_sonda_quatro.py`). Modalidade nova do Quatro entra no
    # rodizio no dia em que o arquivo de partidas dela chegar ao repositorio.
    "quatro": tuple(
        co_modalidade
        for co_modalidade in contrato_quatro.modalidades_declaradas()
        if autoplay_quatro_mod.caminho_do_acervo(co_modalidade).is_file()
    ),
    # O xadrez (T076 da spec 012): as modalidades do contrato, lidas (hoje so a
    # `tradicional`). As posicoes de todas vem da mesma base equilibrada.
    "xadrez": contrato_xadrez.modalidades_declaradas(),
}

#: O ORCAMENTO de busca por lance, na geracao.
#:
#: ⚠️ **Sem teto, a geracao nao termina.** O Sagaz das damas busca ate onde o
#: contrato do nivel permitir, e o contrato foi calibrado para o APARELHO de
#: alguem esperando ~0,8 s por lance — no job sao dezenas de candidatos x varios
#: lances cada, e a conta estoura. Medido em 09/09/2026: sem orcamento, uma unica
#: geracao de damas passou de 6 minutos sem terminar.
#:
#: ⚠️ E o teto do orcamento **nao substitui** o do contrato: o motor usa o
#: **menor** dos dois. O contrato define o *nivel*; este aqui protege o *job*.
#:
#: ⚠️ O preco, dito em voz alta: com teto baixo o Sagaz joga um pouco pior, e o
#: gabarito pode nao ser a solucao mais curta. Isso e aceitavel — o gabarito
#: prova que o desafio TEM solucao (RF-DES-196), e nao que aquela e a melhor.
#:
#: ═══════════════════════════════════════════════════════════════════════════
#: ⛔ DESDE 25/09/2026 ESTE TETO NÃO CORTA MAIS A BUSCA DAS DAMAS
#: ═══════════════════════════════════════════════════════════════════════════
#:
#: Ele continua contando o que foi gasto e continua respondendo `cancelado()` —
#: mas ⛔ **não reduz mais o teto do nível**. Nas damas quem joga é o motor Dart
#: compilado, o mesmo do aparelho, e o orçamento que vale é o do **contrato**.
#:
#: ⛔ **O motivo é o defeito que custou a investigação de 25/09.** O adversário
#: do dia é o mesmo personagem que responde no aparelho de quem resolve. Com um
#: teto menor aqui, ele escolhe outro lance no meio da partida, e o gabarito
#: publicado deixa de ser reproduzível a partir dali. Medido na posição que abriu
#: o caso: o servidor parava em **24.576 nós** e jogava `19-23`; o aparelho via
#: **288.001** e jogava `16-20`. Era o `19-23` que estava no painel de curadoria.
#:
#: ⚠️ **E o teto existia por um motivo real, que acabou:** o port Python é ~40x
#: mais lento que o motor do aparelho, e sem coleira uma geração de damas passava
#: de 6 minutos. O Dart cumpre os 288 mil nós do Sagaz em ~0,7 s.
#:
#: ⚠️ **No Pontinhos ele continua cortando**, porque lá o motor é o do espelho e
#: a conta é outra. Ver `motores/damas/motor_damas.py`.
NOS_POR_LANCE_NA_GERACAO = 60_000
SEGUNDOS_POR_LANCE_NA_GERACAO = 2.0

#: A data de referencia do rodizio. Qualquer data serve; o que nao pode e mudar
#: depois, porque isso deslocaria o rodizio inteiro de um dia para o outro.
EPOCA_DO_RODIZIO = date(2026, 1, 1)


class SemCandidato(RuntimeError):
    """Nenhum candidato sobreviveu as tentativas.

    ⚠️ **Nao e falha do job — e resposta.** Acontece quando o tipo do dia e duro
    de gerar; quem chama tenta outro tipo, ou deixa a fila mais curta e avisa (o
    aviso de fila curta e T040).
    """


@dataclass(frozen=True, slots=True)
class Candidato:
    """Um desafio recem-gerado, ainda **nao medido e nao aprovado**.

    Atributos:
        co_jogo, co_variante, co_modalidade: onde ele se joga.
        co_formato_posicao, js_posicao_inicial: de onde se parte.
        receita: o tipo, ja resolvido.
        js_chegada: a linha de chegada montada pela receita.
        js_objetivo: os valores da frase.
        co_personagem: o adversario do dia.
        nu_semente: a semente publicada.
        js_solucao: o gabarito.
        nu_lances_solucao: o tamanho dele, que vira coluna.
        parametros: os numeros **efetivamente usados** para montar a chegada.
    """

    co_jogo: str
    co_variante: str
    co_modalidade: str | None
    co_formato_posicao: str
    js_posicao_inicial: dict[str, Any]
    receita: Receita
    js_chegada: dict[str, Any]
    js_objetivo: dict[str, Any]
    co_personagem: str
    nu_semente: int
    js_solucao: dict[str, Any]
    nu_lances_solucao: int

    #: Os parametros **desta** posicao, e nao os do editorial.
    #:
    #: ⛔ **Existe porque nem todo alvo vem do editorial.** Em `acima_do_guloso`
    #: o numero e calculado a partir da posicao (`G + k`), e quem publica as
    #: medidas de saida precisa do numero **publicado** para montar o `vr_max`:
    #: usar os parametros do editorial daria `KeyError: 'caixas'`, e um `vr_max`
    #: fixo pagaria nota cheia por um alvo diferente do que a frase pediu.
    #:
    #: ⚠️ Para os tipos de alvo fixo e simplesmente uma copia do que veio do
    #: editorial — de proposito: assim quem consome nao precisa saber de qual
    #: familia o tipo e.
    #:
    #: ⛔ **Sem valor padrao**, de proposito. Um `{}` aqui faria um candidato
    #: construido sem parametros chegar intacto ate a hora de publicar e estourar
    #: la com `KeyError: 'caixas'` — depois de gerado, medido e aprovado. Sem
    #: padrao, quem esquecer descobre na construcao.
    parametros: Mapping[str, Any]

    de_diagnostico: list[str] = field(default_factory=list, compare=False)

    #: A posicao de partida **como objeto do motor**, e nao como JSON.
    #:
    #: ⚠️ Ela existe porque os dois passos seguintes — medir a regua (T035) e
    #: provar que a partida termina (T036) — precisam **jogar de novo a partir
    #: dali**, e reconstruir o estado a partir de `js_posicao_inicial` seria uma
    #: segunda travessia do mesmo caminho, capaz de discordar da primeira.
    #:
    #: ⛔ **Isto NAO dispensa `posicao_inicial.conferir()`**: quem prova que o
    #: JSON publicado reproduz esta posicao e ele, e o `principal()` o chama
    #: antes de gravar. Sem essa conferencia, `vez_de` e `placar` seriam
    #: anotacao decorativa.
    #:
    #: `compare=False` porque dois candidatos iguais continuam iguais mesmo que
    #: so um carregue o estado; `repr=False` porque o tabuleiro inteiro num log
    #: de erro esconderia a mensagem.
    estado_inicial: Any = field(default=None, compare=False, repr=False)

    #: ⚠️ **Só no gamão** (T052 da spec 014): a régua que a CALIBRAÇÃO já mediu
    #: na sequência publicada, `(personagem, execuções, acertos)` para a Cacau, a
    #: Pita e o Tex. No gamão a dificuldade se escolhe antes (a sequência de dados
    #: publicada, §8zzzz105), e o `__main__` grava estas linhas em vez de medir de
    #: novo. `None` nos outros jogos, que seguem pela `regua.medir_candidato`.
    regua_da_calibracao: tuple[tuple[str, int, int], ...] | None = field(default=None, compare=False)


# ═══════════════════════════════════════════════════════════════════════════
# 1. As tres escolhas do dia
# ═══════════════════════════════════════════════════════════════════════════


def tem_publicacao_no_ar(co_jogo: str) -> bool:
    """[co_jogo] tem ao menos um tipo publicável no editorial?

    É a pergunta que vem antes de medir a adoção de um jogo de `JOGOS_EM_ADOCAO`
    (T908 da spec 014): um jogo que entrou na tupla antes do editorial dele (o
    gamão entre a T908 e a T052) não tem versão mínima nem desafio a gerar, e fica
    em "não aparece", com uma linha no log, em vez de derrubar a execução inteira.
    """
    return any(editorial_mod.EDITORIAL.get(co_tipo) for co_tipo in tipos_do_jogo(co_jogo))


def versao_minima_do_jogo(co_jogo: str) -> str:
    """A menor `co_versao_minima` entre as publicações no ar de [co_jogo].

    É a versão que a adoção mede para um jogo de `JOGOS_EM_ADOCAO`: a partir
    dela o app abre ao menos um tipo do jogo. Lida do editorial, e não escrita
    de novo aqui, para a régua da adoção e a tela de atualizar nunca discordarem.

    Raises:
        ValueError: se o jogo não tem nenhuma publicação no ar - sem tipo
            publicável, não há o que medir nem o que gerar.
    """
    versoes = [
        publicacao.co_versao_minima
        for co_tipo in tipos_do_jogo(co_jogo)
        for publicacao in editorial_mod.EDITORIAL.get(co_tipo, ())
    ]
    if not versoes:
        raise ValueError(f"o jogo {co_jogo!r} nao tem publicacao no ar")
    # `min` com `key=` compara pela chave numérica (`1.10.0` > `1.9.0`), e não
    # pelo texto.
    return min(versoes, key=chave_da_versao)


def escolher_jogo(
    dt_dia: date,
    *,
    evitar: Sequence[str] = (),
    frequencias: Mapping[str, adocao_mod.Frequencia] | None = None,
) -> str:
    """O jogo do dia, por rodizio simples sobre a data.

    Args:
        dt_dia: o dia.
        evitar: os jogos dos dias vizinhos (`Vizinhanca.jogos`). Vazio = o
            rodizio puro pela data, que e o caso de toda fila sem buraco.
        frequencias: a faixa de adoção de cada jogo de `JOGOS_EM_ADOCAO`, lida
            **uma vez** por execução (`job.__main__.ler_frequencias`). `None` ou
            vazio = nenhum jogo novo, e a resposta é a de antes da T120.

    ⚠️ **O jogo novo só TOMA dias; ele nunca muda os outros** (T120, R-23 item 4).
    Primeiro se pergunta se o dia é do jogo novo (`adocao.dia_do_jogo_novo`); se
    não for, a resposta é **exatamente** a de antes - a mesma conta, com a mesma
    tupla. E como `escolher_tipo` continua contando `dias // len(JOGOS_DO_RODIZIO)`,
    o tipo do Pontinhos e das damas de cada dia também não muda: o dia tomado só
    deixa de publicar aquele tipo naquela vez. O cadeado é
    `tests/unitarios/test_adocao_nao_muda_a_fila.py`.

    ⚠️ **O jogo novo também respeita a vizinhança**: se ontem ou amanhã já são
    dele (a compactação pode mover um desafio para perto), o dia volta ao rodízio
    de sempre.

    ⚠️ **Deterministico, e nao sorteado**: assim duas execucoes do job para o
    mesmo dia escolhem o mesmo jogo, e a idempotencia de T038 nao depende de
    sorte. E, como efeito colateral util, a fila fica previsivel para quem
    acompanha a curadoria.

    ⚠️ **E desvia dos vizinhos desde 02/10/2026** (`job/vizinhanca.py`): com os
    desafios nascendo pre-aprovados, a compactacao muda desafios de data, e a
    paridade do dia deixa de garantir sozinha que ontem e hoje tem jogos
    diferentes.
    """
    dias = (dt_dia - EPOCA_DO_RODIZIO).days

    # ── O jogo novo toma o dia? ─────────────────────────────────────────────
    for co_jogo, frequencia in (frequencias or {}).items():
        if co_jogo in JOGOS_DO_RODIZIO:
            # Um jogo do rodízio passado como "novo" tomaria dias dele mesmo, e
            # a fila dos outros sairia de fase sem nenhum erro: recusar alto.
            raise ValueError(f"{co_jogo!r} ja e do rodizio; nao entra pela adocao")
        if co_jogo not in DESLOCAMENTO_DA_ADOCAO:
            # Sem deslocamento declarado, o jogo cairia nas janelas de outro (ou
            # tomaria dias que já são de alguém): recusar alto, e não adivinhar.
            raise ValueError(
                f"{co_jogo!r} nao tem deslocamento em `DESLOCAMENTO_DA_ADOCAO`"
            )
        if co_jogo in evitar:
            continue
        # Cada jogo novo começa a sua janela no ponto fixo dele na volta, para
        # dois deles não disputarem os mesmos dias (ver `DESLOCAMENTO_DA_ADOCAO`).
        if adocao_mod.dia_do_jogo_novo(
            dias, frequencia, deslocamento=DESLOCAMENTO_DA_ADOCAO[co_jogo]
        ):
            return co_jogo

    # ── Senão, exatamente o rodízio de antes da T120 ────────────────────────
    return vizinhanca_mod.preferir(
        JOGOS_DO_RODIZIO, indice_do_rodizio=dias, evitar=evitar
    )


def escolher_tipo(
    co_jogo: str,
    dt_dia: date,
    *,
    tipos_recentes: Sequence[str] = (),
    destaque: VizinhosDoDestaque | None = None,
) -> str:
    """O tipo do dia, sem repetir os recentes.

    Args:
        tipos_recentes: os tipos ja publicados nos ultimos dias daquele jogo.
        destaque: o que a fila diz do tipo em destaque do jogo
            (`TIPO_EM_DESTAQUE`). ⛔ **Obrigatorio quando o jogo tem destaque no
            ar**, e sem valor padrao que o substitua: um padrao "sem vizinhos"
            poria o destaque em TODO dia do jogo, e nada denunciaria (o desafio
            sairia bem formado, so que sempre do mesmo tipo). Nos jogos sem
            destaque, `None` e o normal.

    Raises:
        ValueError: se o jogo tem destaque no ar e `destaque` nao veio.

    ⚠️ **O rodizio existe para o dia nao parecer o de ontem.** Dois desafios
    seguidos de *"feche N caixas"* fazem a coisa toda parecer uma tarefa so, e a
    razao de o desafio ser diario e justamente a variedade.

    ⚠️ Se todos os tipos forem recentes, o rodizio **ignora a restricao** em vez
    de falhar: um jogo com poucos tipos publicaveis (hoje, dois por jogo) nao
    pode ficar sem desafio por causa de uma regra de variedade.

    ⚠️ **O destaque fica com metade dos dias do jogo** (§8zzzu): ele sai sempre
    que o dia anterior daquele jogo na fila NAO foi dele, e o seguinte (quando
    ja existe) tambem nao. No fim da fila, que e o caso de todo dia, isso da
    exatamente um sim, um nao. A outra metade e o rodizio de sempre, sem ele.
    """
    disponiveis = tipos_do_jogo(co_jogo)
    if not disponiveis:
        raise SemCandidato(
            f"o jogo {co_jogo!r} nao tem tipo publicavel. ⛔ Tipo entra com "
            "receita E vetor, nunca com uma so das duas."
        )

    # ── O tipo em destaque, um dia sim, um dia nao ──────────────────────────
    #
    # `.get` devolve `None` para o jogo sem destaque, e `None in disponiveis` e
    # sempre falso: o bloco inteiro so vale para quem tem destaque NO AR.
    tipo_em_destaque = TIPO_EM_DESTAQUE.get(co_jogo)
    if tipo_em_destaque in disponiveis and len(disponiveis) > 1:
        if destaque is None:
            raise ValueError(
                f"o jogo {co_jogo!r} tem o tipo em destaque {tipo_em_destaque!r} "
                "no ar, e a fila nao foi consultada (`destaque` nao veio). ⛔ Sem "
                "ela o destaque sairia em todo dia do jogo."
            )
        if not (destaque.anterior_e_destaque or destaque.seguinte_e_destaque):
            return tipo_em_destaque
        # Dia de "nao": o rodizio de sempre, so com os outros tipos do jogo.
        disponiveis = [t for t in disponiveis if t != tipo_em_destaque]

    frescos = [t for t in disponiveis if t not in tipos_recentes] or disponiveis
    dias = (dt_dia - EPOCA_DO_RODIZIO).days

    # ⛔ **A conta e sobre a VEZ daquele jogo, e nao sobre o dia** — e a
    # diferenca entre um rodizio que roda e um que fica parado.
    #
    # ⚠️ **O defeito, medido na primeira execucao real (10/09/2026):** `dias % 2`
    # escolhia o jogo, e `dias % 2` escolhia o tipo. Um jogo so aparece numa das
    # duas paridades de `dias`, entao, para ele, `dias % 2` e **constante** — os
    # dois rodizios ficavam travados em fase. Sete dias seguidos escolheram
    # `pontinhos_chegar_ao_placar` e `damas_coroar`, e os outros dois tipos
    # publicaveis nunca sairiam.
    #
    # ⚠️ E ele era quase invisivel: `tipos_recentes` mascarava metade do sintoma,
    # trocando o tipo **so depois** de um dia ter publicado. Nos dias em que a
    # geracao falhava, nada entrava na lista de recentes e o mesmo tipo quebrado
    # voltava no dia seguinte — quatro vezes seguidas.
    #
    # `dias // len(JOGOS_DO_RODIZIO)` conta quantas vezes o rodizio ja deu a volta,
    # e essa contagem avanca **a cada aparicao** do jogo, e nao a cada dia.
    vez_do_jogo = dias // len(JOGOS_DO_RODIZIO)
    return frescos[vez_do_jogo % len(frescos)]


def escolher_modalidade(
    co_jogo: str, dt_dia: date, *, evitar: Sequence[str] = ()
) -> str | None:
    """A modalidade do dia, ou `None` para jogo que nao tem.

    ⛔ **O contador NAO pode ser o mesmo do tipo, e essa e a licao de 10/09/2026.**
    Se a modalidade usasse `vez_do_jogo % 4` enquanto o tipo usa
    `vez_do_jogo % 2`, os dois andariam juntos: o tipo par so apareceria com as
    modalidades pares, e **metade das combinacoes nunca sairia**. E exatamente o
    travamento em fase que fez o Pontinhos publicar o mesmo tipo quatro dias
    seguidos, so que mais dificil de enxergar.

    A modalidade anda **um passo a cada volta completa dos tipos** — um
    odometro: o digito da direita (o tipo) gira rapido, o da esquerda (a
    modalidade) gira quando o da direita completa a volta. Assim as `tipos x
    modalidades` combinacoes saem todas.
    """
    modalidades = MODALIDADES_POR_JOGO.get(co_jogo, ())
    if not modalidades:
        return None

    dias = (dt_dia - EPOCA_DO_RODIZIO).days
    vez_do_jogo = dias // len(JOGOS_DO_RODIZIO)
    # ⚠️ Conta os tipos **publicaveis**, e nao os `frescos` de `escolher_tipo`:
    # `tipos_recentes` varia com o que ja foi publicado, e uma modalidade que
    # dependesse disso mudaria de dono conforme a fila — deixando de ser
    # reproduzivel, que e o que a idempotencia de T038 precisa.
    quantos_tipos = max(1, len(tipos_do_jogo(co_jogo)))
    # ⚠️ `evitar` sao as modalidades dos dias vizinhos (02/10/2026): o odometro
    # escolhe, e `preferir` so anda um passo se a escolha repetiria o vizinho.
    return vizinhanca_mod.preferir(
        modalidades,
        indice_do_rodizio=vez_do_jogo // quantos_tipos,
        evitar=evitar,
    )


def escolher_variante(
    co_jogo: str,
    dt_dia: date,
    *,
    quantas_variantes: int,
    vezes_do_destaque: int | None = None,
) -> int:
    """Qual VARIANTE de parametros aquele tipo usa hoje (T049f).

    Args:
        co_jogo: o jogo do dia.
        dt_dia: a data.
        quantas_variantes: quantas o tipo tem, hoje. ⛔ **Entra por parametro, e
            nao e lido do editorial aqui**: este modulo nao conhece o editorial —
            se conhecesse, o gerador passaria a depender de com que numeros as
            coisas vao ao ar, que e exatamente a fronteira que `editorial.py`
            existe para desenhar.
        vezes_do_destaque: quando o tipo do dia e o EM DESTAQUE do jogo
            (`TIPO_EM_DESTAQUE`), quantas vezes ele ja saiu antes deste dia
            (`VizinhosDoDestaque.vezes_publicado`); `None` para os outros tipos.
            ⚠️ **O destaque nao usa o odometro pela data**: ele sai em metade dos
            dias do jogo, e a variante pela data so troca a cada volta completa
            dos tipos (no Quatro, ~18 dias de calendario) - a mesma figura
            sairia tres vezes seguidas. Com o contador de aparicoes, a variante
            anda UMA casa a cada vez que o destaque sai, e passa por todas antes
            de repetir. A ordem das casas e a do editorial, que intercala as
            figuras (cadeado em `test_receitas_do_quatro.py`).

    Returns:
        O indice da variante, de `0` a `quantas_variantes - 1`.

    ⚠️ **Prioridade do dono, 10/09/2026:** *"e muito importante que estes
    parametros variem, senao os desafios viram pura repeticao"*. A **posicao**
    variava; a **tarefa**, nao — todo `chegar_ao_placar` era "7 caixas".

    ⛔ **ESTE E O TERCEIRO DIGITO DO ODOMETRO, E A ARMADILHA JA PEGOU DUAS
    VEZES.** Se a variante usasse o contador do tipo (`vez_do_jogo`) ou o da
    modalidade (`vez_do_jogo // quantos_tipos`), ela andaria **em fase** com
    aquele digito, e uma fatia das combinacoes nunca sairia:

        10/09/2026, 1ª vez: `dias % 2` escolhia o jogo **e** o tipo. Um jogo so
        aparece numa das paridades de `dias`, entao `dias % 2` era **constante**
        para ele — sete dias seguidos com o mesmo tipo, e os outros nunca.

        10/09/2026, 2ª vez: a modalidade quase usou `vez_do_jogo % 4` enquanto o
        tipo usava `vez_do_jogo % 2` — o tipo par so sairia com as modalidades
        pares, e **metade** das combinacoes nunca apareceria. ⚠️ E este seria
        **pior de enxergar**: a fila *pareceria* variada, com tipos alternando e
        modalidades alternando, e so uma contagem revelaria os pares ausentes.

    A regra do odometro: o digito da direita gira rapido; o da esquerda gira
    quando o da direita **completa a volta**. Entao a variante divide pelo
    produto dos dois digitos a sua direita — tipos x modalidades.

    ⚠️ **E o divisor usa os tipos PUBLICAVEIS, nao os `frescos`.** `escolher_tipo`
    filtra por `tipos_recentes`, que varia com o que ja foi publicado; um divisor
    que dependesse disso deixaria de ser reproduzivel, e a idempotencia de T038
    precisa que ele seja. E a mesma escolha que `escolher_modalidade` ja faz.

    ⚠️ **Cobertura, com contagens diferentes por tipo:** fixados o tipo e a
    modalidade, `vez_do_jogo` avanca de `quantos_tipos x quantas_modalidades` em
    `quantos_tipos x quantas_modalidades` — logo o quociente avanca de 1 em 1, e
    o resto passa por **todas** as variantes daquele tipo, quantas quer que sejam.
    """
    if quantas_variantes <= 1:
        # ⚠️ Um tipo com uma variante so nao precisa de conta nenhuma — e e o
        # caso das damas hoje, enquanto as candidatas nao forem medidas.
        return 0

    if vezes_do_destaque is not None:
        # Uma casa por aparicao: a 1a vez e a variante 0, a 2a e a 1, ..., e o
        # resto (`%`) recomeca a volta quando todas ja sairam.
        return vezes_do_destaque % quantas_variantes

    dias = (dt_dia - EPOCA_DO_RODIZIO).days
    vez_do_jogo = dias // len(JOGOS_DO_RODIZIO)

    quantos_tipos = max(1, len(tipos_do_jogo(co_jogo)))
    # ⚠️ `max(1, ...)` porque o Pontinhos **nao tem modalidade**, e a tupla vazia
    # daria divisao por zero. Para ele o odometro tem dois digitos, e a variante
    # anda a cada volta completa dos tipos.
    quantas_modalidades = max(1, len(MODALIDADES_POR_JOGO.get(co_jogo, ())))

    return (vez_do_jogo // (quantos_tipos * quantas_modalidades)) % quantas_variantes


def escolher_personagem(
    dt_dia: date,
    *,
    possiveis: Sequence[str] | None = None,
    evitar: Sequence[str] = (),
) -> str:
    """O adversario do dia, por rodizio.

    Args:
        dt_dia: o dia.
        possiveis: a lista a que este tipo se restringe. `None` = todos.
        evitar: os personagens dos dias vizinhos. ⚠️ Com um `possiveis` de um
            nome so, o desvio nao tem para onde ir e o rodizio vence — um tipo
            que so cabe contra a Cacau continua so cabendo contra a Cacau.

    ⚠️ **O personagem e o nivel**, e por isso ele entra na frase: *"contra a
    Cacau"* e *"contra o Magno"* sao tarefas de tamanhos diferentes, mesmo com o
    objetivo identico.

    ⛔ **E ha tipo que NAO cabe contra qualquer um** (12/09/2026). A cadeia longa
    e o primeiro: contra o Magno ela e **impossivel** — medido, 0 de 30 posicoes
    —, porque ele parte o tabuleiro em cadeias curtas e controla a paridade, que
    e exatamente o contrario do que o desafio pede. Publicar um dia de cadeia
    longa contra o Magno seria publicar um desafio sem solucao.

    ⚠️ **O rodizio continua sendo pelo dia**, so que dentro da lista permitida:
    trocar por sorteio faria duas execucoes do job para o mesmo dia escolherem
    adversarios diferentes, e a idempotencia depende de isso nao acontecer.
    """
    escala = list(possiveis) if possiveis else list(PERSONAGENS)
    dias = (dt_dia - EPOCA_DO_RODIZIO).days
    return vizinhanca_mod.preferir(escala, indice_do_rodizio=dias, evitar=evitar)


def nivel_do_personagem(co_personagem: str) -> NivelDeMotor:
    """Traduz o mascote no degrau de dificuldade do motor.

    ⚠️ **Sagaz e o nome do DEGRAU; Magno e o nome do PERSONAGEM.** Os dois
    vocabularios convivem no projeto desde as damas, e trocar um pelo outro e o
    engano mais comum de quem chega.
    """
    escada = {
        "cacau": NivelDeMotor.CACAU,
        "pita": NivelDeMotor.PITA,
        "tex": NivelDeMotor.TEX,
        "magno": NivelDeMotor.SAGAZ,
    }
    if co_personagem not in escada:
        raise ValueError(f"personagem desconhecido: {co_personagem!r}")
    return escada[co_personagem]


# ═══════════════════════════════════════════════════════════════════════════
# 2. A porta dos vetores
# ═══════════════════════════════════════════════════════════════════════════


def tipos_com_vetor() -> set[str]:
    """Os tipos que tem vetor de verificacao no disco.

    ⛔ **Tipo sem vetor nao e publicavel** (regra 2 do contrato). Sem vetor, a
    divergencia que RF-DES-127 preve nasce **calada**: o aplicativo julga de um
    jeito, o servidor de outro, e a unica pista seria o alerta de divergencia —
    que so aparece depois de alguem jogar.
    """
    if not VETORES.is_file():
        # ⚠️ Ausencia do arquivo e ZERO tipos publicaveis, e nao "publique tudo".
        # O silencio precisa custar caro do lado seguro.
        return set()
    documento = json.loads(VETORES.read_text(encoding="utf-8"))
    tipos = {v["co_tipo_desafio"] for v in documento["vetores"]}
    # O gamao (T052): o arquivo dele, com a mesma regra (sem ele, nenhum tipo do
    # gamao e publicavel).
    if VETORES_DO_GAMAO.is_file():
        do_gamao = json.loads(VETORES_DO_GAMAO.read_text(encoding="utf-8"))
        tipos |= {v["co_tipo_desafio"] for v in do_gamao["vetores"]}
    return tipos


def exigir_vetor(co_tipo_desafio: str) -> None:
    """Falha alto se o tipo nao tiver vetor."""
    if co_tipo_desafio not in tipos_com_vetor():
        raise SemCandidato(
            f"o tipo {co_tipo_desafio!r} nao tem vetor de verificacao. ⛔ Sem "
            "vetor, uma divergencia entre o julgamento do aplicativo e o do "
            "servidor nasce calada. Escreva o vetor primeiro."
        )


# ═══════════════════════════════════════════════════════════════════════════
# 3. A geracao
# ═══════════════════════════════════════════════════════════════════════════


def _preparar_pontinhos(sorteio: random.Random, lances_de_preparo: int) -> EstadoPontinhos:
    """A posicao de partida do Pontinhos: uma posicao REAL de autoplay.

    Args:
        sorteio: o `random.Random` ja semeado pelo dia — e ele que escolhe qual
            das centenas de milhares de posicoes daquela fase sai hoje.
        lances_de_preparo: quantos tracos a posicao deve ter marcados.

    ⚠️ **Ate 11/09/2026 esta funcao sorteava os tracos as cegas**, e o comentario
    que a justificava dizia que *"uma partida bem jogada dos dois lados converge
    para posicoes parecidas; o acaso e o que da variedade a fila"*.

    ⛔ **E o mesmo argumento que o projeto ja testou e DESCARTOU no treino da
    CNN**: o dataset de tabuleiros aleatorios deu uma rede ruim, porque dois
    jogadores quase nunca chegam aqueles estados — foi por isso que se passou ao
    autoplay de minimax, e a rede melhorou muito.

    ⚠️ E aqui a consequencia de reintroduzi-lo e **concreta**: o gabarito deste
    desafio e produzido logo abaixo, por `_resolver`, **pela propria CNN** (o
    backend roda o mesmo `.tflite` do aplicativo — e o portao T001 existe para
    provar que os dois runtimes concordam). Uma posicao fora da distribuicao de
    treino produz uma solucao de referencia subotima, a regua mede a coisa
    errada, e ⛔ **nada no log denuncia**.

    ⚠️ **O placar inicial continua 0-0, e agora por construcao e nao por
    cuidado.** A versao anterior precisava recusar, lance a lance, todo traco que
    fechasse caixa; o acervo so guarda posicoes que ja nasceram sem caixa
    fechada, porque e nelas — e so nelas — que um conjunto de tracos volta a ser
    uma sequencia de lances (a posse de caixa e historico, e os NPZ nao a
    guardam). O porque inteiro esta em `posicoes_de_autoplay_pontinhos.py`.
    """
    return EstadoPontinhos(
        lances=autoplay_mod.sortear(sorteio, nu_tracos=lances_de_preparo)
    )


#: Quem sabe recusar um desafio por erro do adversario, **por jogo**.
#:
#: ⚠️ **E um registro, e nao um `if co_jogo == ...` no meio do laco**, por dois
#: motivos. O primeiro e que a pergunta nao e a mesma em todo jogo: nos Pontinhos
#: "entregar" tem significado exato (a cadeia que o outro leva de graca); nas
#: damas, nao ha equivalente — um lance ruim ali e uma **avaliacao**, e avaliar
#: exige busca e vira opiniao. O segundo e que um jogo que nao esta aqui **nao e
#: recusado**, e isso fica visivel: a ausencia da chave e a declaracao de que
#: aquele jogo ainda nao tem a regra, em vez de um `else` silencioso.
#:
#: ⚠️ **O xadrez fica de fora POR DECISAO DO DONO** (`DECISOES-do-dono.md`
#: §8zzzz59, 21/11/2026: *"Vamos aceitar os erros no Xadrez, diferentemente do
#: Pontinhos"*), como as damas e o Quatro: errar e o que faz a Cacau e a Pita
#: mais faceis, e o erro sorteado fica a vista no gabarito (o `co_acao` do
#: passo, `erro_sorteado` ou `cegueira`). A regua, com 20 sementes por
#: personagem, e quem barra o desafio que so existe por causa de um erro.
RECUSA_POR_JOGO = {"pontinhos": abertura_forcada.dependeu_de_erro}

#: Quantas posicoes de partida tentar por candidato, **por jogo**.
#:
#: ═══════════════════════════════════════════════════════════════════════════
#: ⛔ POR QUE ISTO DEIXOU DE SER UM NUMERO SO (12/09/2026)
#: ═══════════════════════════════════════════════════════════════════════════
#:
#: Era `6`, global. Em 2026-09-18 o job tentou `6 x 3 = 18` posicoes para
#: `pontinhos_chegar_ao_placar` e **recusou as 18** por erro do adversario — a
#: fila ficou com um dia sem desafio, que e o unico defeito deste job que a
#: pessoa ve na tela.
#:
#: ⚠️ **E as 18 custaram 2 SEGUNDOS.** O gerador nao desistiu por falta de
#: tempo: desistiu porque o orcamento de tentativas acabou. Vinte custam ~7 s.
#:
#: ⛔ **Mas o numero nao pode ser global, e e por isso que ele mora aqui.** Nas
#: damas cada tentativa custa ~30 s (busca de verdade, nao inferencia), entao 20
#: tentativas seriam dez minutos por dia — e o Railway cobra por tempo de
#: execucao. O que e barato num jogo e caro no outro.
#:
#: ⚠️ **Jogo ausente usa [TENTATIVAS_PADRAO]**, como em `RECUSA_POR_JOGO`: a
#: ausencia da chave e a declaracao de que aquele jogo ainda nao foi calibrado,
#: em vez de um `else` silencioso.
TENTATIVAS_POR_JOGO = {
    "pontinhos": 20,
    "damas": 6,
    # ⚠️ Quarenta (eram vinte ate 21/10/2026, T124c): cada tentativa e barata, e
    # a prova RECUSA muito. A busca de uma posicao custa ~0,35 s com 12 a 18
    # lances jogados e ~0,01 s com 22 a 28, e o lance do Magno no executavel sai
    # em ~0,05 s. Medido com `scripts/medir_fases_das_posicoes_quatro.py`: so 3%
    # a 6% das posicoes do acervo passam na prova do Segure (empate PROVADO e a
    # maioria das colunas perdendo), em qualquer fase e dos dois lados - com 20
    # x 3 = 60 tentativas, ~2 candidatos por dia, e a regua de 20/10 viu
    # `[3, 0, 0]`. Com 120, ~4. ⛔ O que passa na prova e que custa caro (o
    # gabarito e a regua), e esses sao no maximo `quantos`: o orcamento maior so
    # pesa nos dias em que a prova recusa quase tudo.
    "quatro": 40,
    # ⚠️ O xadrez (21/11/2026, depois da regua da T077): seis eram 3 dias com
    # 0 a 1 candidato nos tipos de captura e de xeque, e um dia vazio na troca.
    # Cada tentativa custa a prova (~10 ms) e, se passar, o gabarito (2 a 5 s
    # com o perseguidor); a que nao chega custa a janela inteira. Vinte por
    # candidato (60 por dia) e o numero do Pontinhos: no pior dia, ~4 min.
    "xadrez": 20,
    # ⚠️ O gamao (spec 014, T052): uma tentativa e uma POSICAO inteira
    # calibrada (`calibracao_gamao.calibrar`, a busca da sequencia boa da
    # §8zzzz105), de 1 a 56 s, e 68 de 72 posicoes reais fecharam na conferencia
    # de 09/12/2026. Seis por candidato deixam a chance de um candidato faltar
    # abaixo de 1 em 100 mil, a ~1 min no pior caso.
    "gamao": 6,
}

#: Quantas tentativas para um jogo que nao esta em [TENTATIVAS_POR_JOGO].
TENTATIVAS_PADRAO = 6

#: Quantos candidatos o job pede por dia, num jogo fora de [CANDIDATOS_POR_JOGO].
#:
#: ⚠️ **Um so nao serve, e a escada da regua e a razao.** Com um unico
#: candidato a medicao nao tem o que decidir: ou se publica o que veio, ou se
#: deixa o dia descoberto. Tres dao a chance de o proximo cair na escada, e o
#: custo so aparece quando o primeiro nao cai: a regua para no primeiro que
#: encaixa.
CANDIDATOS_POR_DIA_PADRAO = 3

#: Os jogos que pedem mais candidatos que [CANDIDATOS_POR_DIA_PADRAO].
#:
#: ⚠️ **O xadrez pede doze (21/11/2026, historico do backend "2026-11-21 (8)",
#: "(9)" e "(10)").** A posicao do xadrez varia muito de um sorteio para o
#: outro (que pecas estao perto da espia, por onde o rei adversario foge), e a
#: regua mostrou um candidato cair na escada com 9% a 45% de chance, conforme o
#: tipo. Com tres, um tipo de 30% passava em 1 - (1 - 0,30)^3 = 66% dos dias.
#: O comer o alvo passou de 3 para 4 e 5 dias em 9 com 3, 6 e 9 candidatos (o
#: mesmo N; a 4a regua ainda com 10 execucoes), o que da uns 9% por candidato:
#: com nove, 57% dos dias; com doze,
#: 1 - 0,91^12 = 68%. ⛔ O custo nao cresce na mesma conta: os doze gabaritos
#: (2 a 5 s cada) sao sempre pagos, mas a regua (o caro) para no primeiro que
#: encaixa, e os candidatos 10 a 12 so sao medidos nos dias em que os nove
#: primeiros falham (na 6a regua, 19 dias em 99, 6 deles da troca, que sai).
CANDIDATOS_POR_JOGO = {
    "xadrez": 12,
    # ⚠️ O gamao pede DOIS, e nao tres: o candidato dele ja chega CALIBRADO (a
    # calibracao e a escada dele, §8zzzz105), entao o primeiro sempre encaixa. O
    # segundo existe so para o dia em que o primeiro repetiria um desafio ja
    # publicado (`assinatura_ja_publicada`); cada um custa a calibracao inteira.
    "gamao": 2,
}


def candidatos_por_dia(co_jogo: str) -> int:
    """Quantos candidatos o job pede por dia para [co_jogo].

    ⚠️ E a mesma funcao para o job (`job/__main__.py`) e para a medicao
    (`scripts/medir_variantes_do_editorial.py`): medir com um numero diferente
    do job daria uma taxa que descreve outra execucao.
    """
    return CANDIDATOS_POR_JOGO.get(co_jogo, CANDIDATOS_POR_DIA_PADRAO)

#: As excecoes POR TIPO, que valem acima do numero do jogo dele.
#:
#: ⚠️ **Existe porque uma prova pode recusar quase tudo num jogo em que as
#: outras nao recusam.** A virada do Quatro passou a exigir que a desvantagem se
#: VEJA (o adversario com mais ameacas e a heuristica de uma ameaca, 27/10/2026,
#: `DECISOES-do-dono.md` §8zzzy), e so ~10% das posicoes sorteadas passam nas
#: contas baratas. Com as 40 do jogo, 2 a 3 dias em 18 ficaram sem candidato,
#: com qualquer preparo; com 120 e o preparo 16, nenhum dos 18 (2 a 3
#: candidatos por dia, ~2,3 s por dia). Historico do backend, "2026-10-27 (13)".
#: ⛔ Subir o numero do JOGO pagaria o triplo em todos os tipos do Quatro para
#: resolver um so.
TENTATIVAS_POR_TIPO = {
    "quatro_virada": 120,
}

#: Quem procura a solucao, quando o SAGAZ nao serve.
#:
#: ⛔ **O Sagaz busca a vitoria, e nem todo desafio pede vitoria.** Na cadeia
#: longa ele e o pior solucionador possivel: vencer no Pontinhos e partir o
#: tabuleiro em cadeias curtas e controlar a paridade — o oposto de construir uma
#: cadeia grande e ficar com ela. Medido em 30 posicoes: o Sagaz chega a seis
#: caixas seguidas em 7% delas; o arquiteto, em 43%.
#:
#: ⚠️ **Registro, e nao um `if co_tipo == ...` no meio do laco**, pelo mesmo
#: motivo de `RECUSA_POR_JOGO`: tipo que nao esta aqui usa o Sagaz, e a ausencia
#: da chave e a declaracao disso — em vez de um `else` silencioso.
#:
#: ⚠️ A funcao recebe um `solucionadores.ContextoDoSolucionador` (desde a T124c
#: da spec 010; antes era `(arbitro, estado)`) e devolve o rotulo do lance.
#:
#: ⚠️ **Os dois do Quatro entraram em 21/10/2026** (T124c, defeito 1), depois da
#: medicao pareada e com controle (`scripts/medir_perseguir_vs_vencer_quatro.py`,
#: historico do backend "2026-10-21 (9)"): so a diagonal e as encostadas
#: mostraram ganho e escada. ⛔ Os outros quatro tipos do Quatro que pedem um
#: jeito de vencer NAO entram: o defeito deles e a posicao, e nao a regua.
SOLUCIONADOR_POR_TIPO = {
    "pontinhos_cadeia_longa": solucionadores_mod.arquiteto_da_cadeia_longa,
    "quatro_vencer_diagonal": solucionadores_mod.perseguidor_do_quatro(
        "quatro_vencer_diagonal"
    ),
    "quatro_encostadas": solucionadores_mod.perseguidor_do_quatro(
        "quatro_encostadas"
    ),
    # ⚠️ Os três do banco (T124c, 21/10/2026): nas posições forçáveis, o
    # perseguidor no nível do Magno cumpriu 1,00 contra os quatro adversários,
    # e o Magno que só vence 0,50 a 0,83 (`medir_objetivo_forcavel_quatro.py`,
    # fase 2). No "sem o meio" ele é também quem não joga na coluna central - o
    # Magno que só vence a ocuparia, e o gabarito descumpriria o próprio tipo.
    "quatro_golpe_duplo": solucionadores_mod.perseguidor_do_quatro("quatro_golpe_duplo"),
    "quatro_linha_de_cinco": solucionadores_mod.perseguidor_do_quatro(
        "quatro_linha_de_cinco"
    ),
    "quatro_sem_o_meio": solucionadores_mod.perseguidor_do_quatro("quatro_sem_o_meio"),
    # ⚠️ O "Encoste N em ate M" (T143, 22/10/2026): medido pareado em 30
    # posicoes contra o Tex (`medir_perseguir_vs_vencer_quatro.py`, a variante
    # M = 5, k = 1). Controle proprio (o alvo de jogar colado) 30 de 30; o
    # perseguidor no nivel do Magno 30 de 30, contra 10 de 30 do Magno que so
    # vence. Historico do backend "2026-10-22 (4)".
    "quatro_encoste": solucionadores_mod.perseguidor_do_quatro("quatro_encoste"),
    # ⚠️ O "Forme a figura" (T148, 23/10/2026): medido pareado em 30 posicoes
    # por figura contra o Tex. O Magno que so vence forma a figura 0 a 0,20; o
    # perseguidor no nivel do Magno, 0,77 a 0,83 nos controles (quadrado e L,
    # folga 3) e 0,10 a 0,80 no lote (folga 2). O controle fica abaixo do
    # "quase sempre" da proposta, e o porque esta no historico do backend
    # "2026-10-23 (3)". Fora do ar: so a regua decide se uma figura sobe.
    "quatro_figura": solucionadores_mod.perseguidor_do_quatro("quatro_figura"),
    # ── O XADREZ (T076a da spec 012, 21/11/2026; historico do backend
    # "2026-11-21 (2)" e "(4)") ─────────────────────────────────────────────
    #
    # A medicao pareada (`scripts/medir_perseguir_vs_vencer_xadrez.py`, contra
    # o Tex) passou no CONTROLE (o perseguidor de "so vencer" venceu 30 de 30,
    # como o Magno cru), e os dez tipos mostraram ganho e escada crescente.
    # Entre parenteses: o Magno que so vence -> o Magno perseguindo, e a escada
    # Cacau / Pita / Tex / Magno. ⛔ O `xadrez_dar_mate` nunca entra: vencer e o
    # objetivo dele, e quem o resolve e o Magno cru (§8zzzz57).
    #
    # Os "Passe N", a troca e o atravessar: 1a medicao (30 posicoes, os N da
    # T072, 10 / 8 / 8 / 8 / 8).
    # (0,73 -> 0,93; 0,63 / 0,60 / 0,77 / 0,93)
    "xadrez_espia_proteger": solucionadores_mod.perseguidor_do_xadrez("xadrez_espia_proteger"),
    # (0,43 -> 0,87; 0,33 / 0,50 / 0,70 / 0,87)
    "xadrez_sem_levar_xeque": solucionadores_mod.perseguidor_do_xadrez("xadrez_sem_levar_xeque"),
    # (0,67 -> 0,83; 0,50 / 0,53 / 0,63 / 0,83)
    "xadrez_nao_perder": solucionadores_mod.perseguidor_do_xadrez("xadrez_nao_perder"),
    # (0,40 -> 0,53; 0,30 / 0,43 / 0,47 / 0,53)
    "xadrez_troca": solucionadores_mod.perseguidor_do_xadrez("xadrez_troca"),
    # (0,03 -> 0,43; 0,23 / 0,33 / 0,37 / 0,43)
    "xadrez_espia_atravessar": solucionadores_mod.perseguidor_do_xadrez("xadrez_espia_atravessar"),
    # Os cinco de captura e de xeque: 2a medicao (16 posicoes, N = 12, a nota
    # que olha um lance adiante e a espia que age nunca e um peao). Na 1a (N =
    # 8, a nota so do lance) nenhum passava de 0,17, e o `espia_comer` nem
    # tinha escada.
    # (0,19 -> 0,62; 0,19 / 0,25 / 0,25 / 0,62)
    "xadrez_espia_comer": solucionadores_mod.perseguidor_do_xadrez("xadrez_espia_comer"),
    # As duas espias (21/11/2026, no lugar da troca; §8zzzz64): o perseguidor do
    # `espia_comer` com as duas marcas. Sem medicao pareada ainda: a regua dele
    # e a 7a rodada.
    "xadrez_duas_espias": solucionadores_mod.perseguidor_do_xadrez("xadrez_duas_espias"),
    # (0,44 -> 0,75; 0,06 / 0,38 / 0,62 / 0,75)
    "xadrez_espia_xeque": solucionadores_mod.perseguidor_do_xadrez("xadrez_espia_xeque"),
    # (0,12 -> 0,44; 0,00 / 0,00 / 0,19 / 0,44)
    "xadrez_xeques_seguidos": solucionadores_mod.perseguidor_do_xadrez("xadrez_xeques_seguidos"),
    # (0,06 -> 0,25; 0,00 / 0,12 / 0,25 / 0,25)
    "xadrez_comer_com": solucionadores_mod.perseguidor_do_xadrez("xadrez_comer_com"),
    # (0,00 -> 0,25; 0,00 / 0,12 / 0,12 / 0,25)
    "xadrez_espia_alvo": solucionadores_mod.perseguidor_do_xadrez("xadrez_espia_alvo"),
}

#: Tipos em que a recusa por erro do adversario NAO se aplica.
#:
#: ⚠️ **Sao dois motivos diferentes, e vale distingui-los** — este registro
#: cobre o segundo:
#:
#:   1. **o erro se cancela** (`acima_do_guloso`): o alvo e `G + k`, e `G` e
#:      medido na mesma posicao contra o mesmo personagem, entao um erro dele
#:      levanta os dois lados da conta. Esse caso nao esta aqui: ele e detectado
#:      pelos proprios parametros.
#:
#:   2. **abrir cadeia nao e erro, e o jogo** (`pontinhos_cadeia_longa`): no
#:      Pontinhos **alguem tem de abrir** — e o zugzwang, a regra central do
#:      jogo. A pergunta *"havia um traco seguro?"* acusa como erro uma coisa que
#:      e inevitavel mais cedo ou mais tarde, e num tabuleiro de quatro tracos
#:      ela acusa **todo** lance que entrega. ⛔ Medido em 12/09/2026: com a
#:      regra ligada, este tipo da **pior dia 0** nas tres variantes; sem ela,
#:      **pior dia 3** nas duas medidas.
#:
#: ⚠️ **E honestamente: aqui o desafio DEPENDE de um adversario que nao joga
#: perfeito.** Contra o Magno ele e impossivel (0 de 30 posicoes). Isso nao e
#: disfarcado — e declarado em `co_personagens` no editorial, e a frase diz
#: contra quem se joga. O que a regra de recusa protege e outra coisa: o desafio
#: que parece dificil por causa de um erro **pontual e improvavel**.
TIPOS_SEM_RECUSA = {"pontinhos_cadeia_longa"}


def motivo_de_erro_do_adversario(
    co_jogo: str,
    arbitro,
    inicial,
    fita: list[dict[str, Any]],
    jogador: int,
) -> str | None:
    """Este desafio so existe porque o adversario jogou mal? Diz por que.

    Args:
        co_jogo: qual jogo — decide se ha regra para aplicar.
        arbitro: o motor daquele jogo (aqui so as regras sao usadas).
        inicial: a posicao de partida do desafio.
        fita: os passos do gabarito.
        jogador: quem resolve o desafio.

    Returns:
        A frase do motivo, ou `None` quando o desafio esta de pe — inclusive
        quando o jogo ainda nao tem regra.

    ⚠️ **Nao levanta excecao quando o jogo nao esta no registro**, de proposito: a
    regra e um filtro de qualidade, e um jogo novo entrando na Arena nao pode
    deixar de gerar desafio por falta dela. ⛔ Mas tambem nao finge que filtrou —
    e por isso que o registro fica logo acima, visivel, com o comentario dizendo
    quem esta de fora.
    """
    regra = RECUSA_POR_JOGO.get(co_jogo)
    if regra is None:
        return None
    # ⚠️ **Jogador e arbitro nao sao a mesma coisa.** Nas damas o `MotorDamas` e
    # os dois; no Pontinhos quem joga e a POLITICA (`JogadorPontinhos`), que sabe
    # `decidir` e nao sabe `aplicar`. ⛔ Passar o jogador aqui quebrou com
    # `'JogadorPontinhos' object has no attribute 'aplicar'` em 11/09/2026 — e
    # quebrou **calado**, porque a excecao subia dentro do laco de tentativas e
    # o dia simplesmente saia sem candidato.
    return regra(getattr(arbitro, "arbitro", arbitro), inicial, fita, jogador)


def _resolver(
    jogador,
    estado,
    *,
    nivel: NivelDeMotor,
    nivel_do_adversario: NivelDeMotor,
    nu_semente: int,
    maximo_de_meios_lances: int,
    julgar,
    solucionador=None,
) -> tuple[list[dict[str, Any]], int] | None:
    """Joga ate `maximo_de_meios_lances` procurando cumprir a linha de chegada.

    Devolve `(fita, lance_chave)` quando encontra, ou `None`.

    ⚠️ **Quem procura a solucao e o SAGAZ** (RF-DES-019a): e o melhor caminho
    que existe, e o unico nivel sem `epsilon`.

    ⛔ **Mas o outro lado e o ADVERSARIO DO DIA, e nao o Sagaz.** Ate 11/09/2026
    os dois lados jogavam Sagaz, e a consequencia era que o gabarito **nao se
    reproduzia no aparelho**: o desafio publica `co_personagem` (a Pita, por
    exemplo) como adversario, e uma Pita nao responde o que um Sagaz responderia.
    Quem seguisse a solucao de referencia lance a lance veria o adversario fazer
    outra coisa no segundo lance.

    ⚠️ Foi o dono quem levantou a duvida, olhando o painel: *"e garantido que o
    adversario fara os lances que estao postos no gabarito caso o humano jogue as
    mesmas jogadas do gabarito no seu turno?"*. Antes desta correcao a resposta
    era **nao**, exceto nos dias do Magno.

    ⚠️ **Agora e sim**, e o que garante isso e a semente: ela e publicada
    (RF-DES-206) e derivada por lance, entao o mesmo nivel com a mesma semente
    escolhe o mesmo lance — mesmo nos niveis que erram de proposito.
    """
    fita: list[dict[str, Any]] = []
    atual = estado

    # ⚠️ Quem resolve o desafio e quem joga **primeiro** — a mesma definicao que
    # `julgar(..., jogador=js_posicao["vez_de"])` usa. ⚠️ Lida por `vez_de`, que
    # pergunta ao arbitro quando o estado nao a carrega (o Quatro, T117).
    vez_do_solucionador = vez_de(jogador, estado)

    for numero in range(1, maximo_de_meios_lances + 1):
        # ⚠️ Um orcamento NOVO a cada lance. `para_o_proximo_lance()` existe para
        # isto: zerar o contador a mao e o que transformaria, em silencio, um
        # teto de partida num teto de lance — ou o contrario.
        orcamento = Orcamento(
            nos_maximos=NOS_POR_LANCE_NA_GERACAO,
            segundos_maximos=SEGUNDOS_POR_LANCE_NA_GERACAO,
        ).iniciar()
        vez = vez_de(jogador, atual)
        nivel_do_lance = nivel if vez == vez_do_solucionador else nivel_do_adversario
        co_acao: str | None = None

        # ── ⚠️ UM SOLUCIONADOR PROPRIO, quando o tipo pede ──────────────────
        #
        # ⛔ **So a vez de quem resolve.** O adversario continua sendo o
        # personagem do dia, com a semente publicada — se o outro lado mudasse
        # junto, o gabarito deixaria de se reproduzir no aparelho, que e o
        # defeito corrigido em 11/09.
        #
        # ⚠️ **E ele nao tem `co_acao`**: `cnn_epsilon_aleatorio` marca o erro de
        # proposito de um mascote, e quem resolve nao erra de proposito.
        semente_do_lance = semente_mod.semente_do_lance(nu_semente, numero)

        # O lance do nivel, com o motivo: o caminho de quando nao ha
        # solucionador. ⚠️ Uma funcao (os parametros `=` congelam os valores
        # DESTE lance), porque o solucionador do Quatro tambem o pede, para a
        # mistura do nivel (`solucionadores.ContextoDoSolucionador`).
        def decidir_no_nivel(
            atual=atual, nivel_do_lance=nivel_do_lance, orcamento=orcamento,
            semente_do_lance=semente_do_lance,
        ) -> tuple[str, str | None]:
            # ⚠️ **`decidir` devolve o lance E o motivo**; nem todo motor o tem
            # (o das damas nao), e por isso a escolha e por capacidade, e nao
            # por nome de jogo — um `if co_jogo == "pontinhos"` aqui teria de ser
            # lembrado no dia em que o motor das damas ganhasse o mesmo metodo.
            if hasattr(jogador, "decidir"):
                # ⚠️ **`decidir` nao recebe orcamento, e nao e esquecimento:**
                # no Pontinhos a escolha e uma inferencia da CNN, que nao tem no
                # para contar; no Quatro o teto de nos e o do CONTRATO do
                # personagem (`JogadorQuatro`), o mesmo do aparelho. O
                # orcamento acima serve a busca das damas.
                decisao = jogador.decidir(
                    atual, nivel_do_lance, semente=semente_do_lance
                )
                return decisao.lance, decisao.co_acao
            return (
                jogador.escolher_lance(
                    atual,
                    nivel_do_lance,
                    limite=orcamento,
                    semente=semente_do_lance,
                ),
                None,
            )

        if solucionador is not None and vez == vez_do_solucionador:
            try:
                lance = solucionador(
                    solucionadores_mod.ContextoDoSolucionador(
                        arbitro=getattr(jogador, "arbitro", jogador),
                        jogador=jogador,
                        estado_inicial=estado,
                        estado=atual,
                        nivel=nivel_do_lance,
                        semente=semente_do_lance,
                        lance_do_nivel=lambda: decidir_no_nivel()[0],
                    )
                )
            except ValueError:
                # A partida acabou antes de o objetivo cair — o mesmo tratamento
                # do caminho da politica, logo abaixo.
                return None
        else:
            try:
                lance, co_acao = decidir_no_nivel()
            except ValueError:
                # A partida acabou antes de o objetivo cair.
                return None

        passo: dict[str, Any] = {
            "n": numero,
            "jogador": vez,
            "lance": lance,
        }
        if co_acao:
            # ── ⚠️ ESTE LANCE FOI UM ERRO DE PROPOSITO? ──────────────────────
            #
            # Os tres primeiros niveis jogam fora do melhor lance com uma certa
            # probabilidade (`epsilon`: 0,80 na Cacau, 0,50 na Pita, **0,14 no
            # Tex**). Quando isso acontece, o `co_acao` do lance sai como
            # `cnn_epsilon_aleatorio`.
            #
            # ⚠️ **Sem esta marca, a curadoria nao tem como saber.** O dono olhou
            # um gabarito e escreveu: *"este desafio depende do Tex fazer uma
            # jogada muito ruim e ate mesmo improvavel (...) nao entra na minha
            # cabeca como pode ter feito esta escolha"*. Entrava: era o epsilon.
            # ⛔ Um desafio cuja solucao **so** existe porque o adversario errou
            # e fragil, e agora da para ver isso no cartao.
            passo["co_acao"] = co_acao
        atual = (
            jogador.aplicar(atual, lance)
            if hasattr(jogador, "aplicar")
            else atual.com_lance(lance)
        )

        # ── ⚠️ A POSICAO DEPOIS DO LANCE, quando o jogo tem uma ──────────────
        #
        # ⚠️ **Nas damas a fita de lances NAO se le sozinha.** `21x30x23` diz o
        # que aconteceu para quem ja tem o tabuleiro na cabeca; para o painel de
        # curadoria (e para o dono) e uma linha de numeros. Guardar a FEN de cada
        # passo permite **desenhar** a solucao lance a lance, e e o que torna a
        # curadoria possivel sem jogar (pedido do dono, 11/09/2026).
        #
        # ⛔ **Quem grava a posicao e quem TEM o motor.** A imagem da API nao
        # importa `motores.damas` (ela nao instala numpy, e nao vai instalar por
        # causa de uma pagina interna), entao o painel nao pode reconstruir a
        # sequencia — e, se pudesse, seria uma **segunda implementacao das
        # regras**, que e o defeito que este projeto mais persegue.
        #
        # ⚠️ **No Pontinhos nao ha o que gravar, e nao e esquecimento:** a posicao
        # de la **e** a lista de lances (`co_formato_posicao = sequencia_lances`),
        # entao o painel monta cada quadro concatenando — sem aplicar regra
        # nenhuma. O `getattr` cobre os dois casos sem um `if` por jogo.
        fen_depois = getattr(atual, "fen", None)
        if fen_depois:
            passo["fen"] = fen_depois

        fita.append(passo)

        julgamento = julgar(fita)
        if julgamento.cumpriu:
            return fita, julgamento.nu_lance_cumpre_desafio or numero

    return None


def gerar_candidatos(
    dt_dia: date,
    *,
    parametros: Mapping[str, Any],
    quantos: int = 3,
    tipos_recentes: Sequence[str] = (),
    tentativas_por_candidato: int | None = None,
    lances_de_preparo: int = 8,
    maximo_de_meios_lances: int = 12,
    minimo_de_meios_lances: int = 0,
    personagens_possiveis: Sequence[str] | None = None,
    receita_em_avaliacao: Receita | None = None,
    moldes: Sequence[str] | None = None,
    vizinhanca: "vizinhanca_mod.Vizinhanca | None" = None,
    frequencias: "Mapping[str, adocao_mod.Frequencia] | None" = None,
    destaque: VizinhosDoDestaque | None = None,
    tipo_forcado: str | None = None,
) -> list[Candidato]:
    """Gera candidatos para um dia.

    Args:
        dt_dia: o dia a cobrir. E ele que decide jogo, tipo e personagem.
        parametros: os numeros do tipo (`{"caixas": 4, "turnos": 2}`).
            ⚠️ **Parametro e dado, nao codigo** (SC-027): trocar 4 por 6 nao toca
            `.arb`, nao toca codigo e nao muda `co_versao_minima`.
        quantos: quantos candidatos devolver, no maximo.
        tipos_recentes: para o rodizio nao repetir.
        tentativas_por_candidato: quantas posicoes de partida tentar por
            candidato antes de desistir. ⚠️ **`None` le o numero do JOGO**
            (ver [TENTATIVAS_POR_JOGO]) — e esse e o caminho normal; o valor
            explicito existe para o teste poder apertar ou afrouxar o laco.
        lances_de_preparo: o tamanho da posicao de partida. ⚠️ **Ele quer
            dizer coisas diferentes nos dois jogos**: no Pontinhos e quantos
            **tracos** a posicao de autoplay tem marcados (T049h); nas damas
            e quantos lances de variacao se joga a partir do molde. Os dois
            saem do mesmo `nu_lances_de_preparo` do editorial porque os tipos
            de um jogo nunca veem o do outro.
        maximo_de_meios_lances: o teto da busca por solucao.
        minimo_de_meios_lances: o PISO do gabarito. Candidato cuja solucao for
            mais curta que isto e recusado, e o laco procura outro. `0` (o
            padrao) desliga o piso.
            ⛔ **Sem ele, o desafio publicado e sempre o mais CURTO que existe** —
            o gerador fica com o primeiro candidato que cabe na janela, e o mais
            curto cabe sempre. Foi por isso que cortar os moldes curtos do acervo
            nunca resolveu (duas tentativas, 11/09 e 16/09/2026): cortar a lista
            so muda qual e o mais curto que sobrou.
        personagens_possiveis: a que adversarios este tipo se restringe.
            ⛔ **Existe porque nem todo desafio cabe contra todo mundo**: a cadeia
            longa contra o Magno e impossivel (medido, 0 de 30), porque ele parte
            o tabuleiro em cadeias curtas. `None` = o rodizio normal dos quatro.
        receita_em_avaliacao: uma receita que **ainda nao esta em `RECEITAS`**,
            para o script de medicao poder perguntar *"este tipo daria desafio?"*
            antes de o dono aprova-lo. ⛔ **Nao serve para publicar** — ver o
            bloco abaixo. `None` e o caminho normal, e e o unico que o job usa.
        moldes: o acervo PROPRIO da variante (`Publicacao.moldes`). `None` usa
            o da receita, que e o caminho de toda variante que so troca um
            numero da mesma tarefa.
            ⛔ **Existe porque um acervo so nem sempre serve as variantes de um
            tipo** (decisao do dono, 30/09/2026): no `damas_capturar_multipla`,
            o acervo que alonga a de duas pecas esvazia a de tres. So as damas
            leem este argumento - o Pontinhos parte de autoplay.
        vizinhanca: os desafios que ja moram no dia anterior e no seguinte
            (`job/vizinhanca.py`). O jogo, o personagem e a modalidade desviam
            deles. ⛔ **Quem chama precisa passar a MESMA vizinhanca que usou
            para escolher o jogo** — `cobrir_um_dia` escolhe jogo e tipo antes
            de chamar, e os dois lados precisam concordar. `None` = rodizio puro
            pela data.
        frequencias: a faixa de adoção de cada jogo novo (T120). ⛔ **Pela mesma
            razão, a MESMA que `cobrir_um_dia` usou para escolher o jogo**: se
            só um dos lados a recebesse, o dia do Quatro sairia com o tipo do
            Quatro escolhido lá fora e o jogo do Pontinhos escolhido aqui.
            `None` = nenhum jogo novo.
        destaque: o que a fila diz do tipo em destaque (§8zzzu), o MESMO que
            `cobrir_um_dia` passou a `escolher_tipo` - pela razão da
            `tipos_recentes`: com dois valores, o dia sairia com os parâmetros
            de um tipo e a linha de chegada de outro. `None` só serve a jogo
            sem destaque no ar (ver `escolher_tipo`).
        tipo_forcado: o tipo pedido pela SEQUENCIA (`job/sequencia_de_tipos.py`,
            27/10/2026). Com ele, o jogo e o tipo saem do pedido, e nao da data:
            ⛔ e o mesmo tipo que `cobrir_um_dia` escolheu la fora, pelo motivo
            da `tipos_recentes` (os dois lados precisam concordar). ⚠️ So tipo
            NO AR: ele passa pelo `receita_de` e pelo `exigir_vetor` como
            qualquer outro. `None` = o rodizio de sempre.

    Returns:
        Os candidatos encontrados. Pode vir menos que `quantos` — e pode vir
        vazio, e ai quem chama decide.

    ⚠️ **Todo candidato sai com gabarito**, e isso e a prova de que ele tem
    solucao. Um desafio sem solucao conhecida nao e publicado (RF-DES-196).
    """
    # ⚠️ Importado aqui, e nao no topo, para manter `motores.juiz` fora da
    # superficie deste modulo: quem le o gerador nao precisa saber julgar.
    from motores.juiz import julgar_desafio

    # Sem vizinhanca informada, nada a evitar: o rodizio pela data decide.
    vizinhos = vizinhanca or vizinhanca_mod.Vizinhanca()

    # ── ⚠️ MEDIR VEM ANTES DE PUBLICAR, E POR ISSO ESTE RAMO EXISTE ─────────
    #
    # ⛔ **O vetor de verificacao e pre-requisito de PUBLICAR**, e nao de medir.
    # Um tipo proposto (`job/tipos_propostos.py`) nao tem vetor, nao tem linha na
    # `tb901`, nao tem chave de i18n — as tres coisas custam migracao, release e
    # trabalho de dois lados. ⚠️ **Gastar isso tudo num tipo que talvez nao gere
    # candidato nenhum e a ordem errada**: a pergunta barata ("ele da desafio?")
    # tem de vir primeiro, e ela e uma medicao.
    #
    # ⛔ **E este ramo NAO e uma porta dos fundos para a fila.** Tres coisas o
    # impedem:
    #
    #   1. o job **nunca** passa este argumento (ha cadeado afirmando isso);
    #   2. um tipo que JA esta em `RECEITAS` e recusado aqui — quem esta no
    #      caminho normal segue pelo caminho normal, com vetor;
    #   3. quem chama assume o `co_tipo` da receita, e nao o do rodizio do dia.
    if receita_em_avaliacao is not None:
        co_tipo = receita_em_avaliacao.co_tipo_desafio
        if co_tipo in RECEITAS:
            raise SemCandidato(
                f"o tipo {co_tipo!r} JA esta em RECEITAS. ⛔ `receita_em_avaliacao` "
                "existe para o que ainda nao foi publicado; para o que ja foi, o "
                "caminho normal vale — e ele exige o vetor de verificacao."
            )
        receita = receita_em_avaliacao
        co_jogo = receita.co_jogo
        print(
            f"⚠️ [medicao] {co_tipo}: tipo EM AVALIACAO, sem vetor de verificacao. "
            "⛔ Este candidato NAO e publicavel."
        )
    elif tipo_forcado is not None:
        # A sequencia pediu este tipo: o jogo vem dele, e nao do rodizio.
        receita = receita_de(tipo_forcado)
        co_tipo = tipo_forcado
        co_jogo = receita.co_jogo
        exigir_vetor(co_tipo)
    else:
        co_jogo = escolher_jogo(
            dt_dia, evitar=vizinhos.jogos, frequencias=frequencias
        )
        co_tipo = escolher_tipo(
            co_jogo, dt_dia, tipos_recentes=tipos_recentes, destaque=destaque
        )
        receita = receita_de(co_tipo)
        exigir_vetor(co_tipo)

    co_personagem = escolher_personagem(
        dt_dia, possiveis=personagens_possiveis, evitar=vizinhos.personagens
    )

    # ── ⚠️ O GAMÃO TEM CAMINHO PRÓPRIO (T052 da spec 014) ────────────────────
    #
    # Os dados decidem metade da partida, e o desafio publicado é uma SEQUÊNCIA
    # de dados fixa: a dificuldade não se mede depois, ela se escolhe antes,
    # buscando a sequência em que o Tex cumpre e a Cacau quase nunca (§8zzzz105).
    # Nada do laço abaixo serve a ele (autoplay, solucionador, prova do erro do
    # adversário), e o módulo próprio faz posição, calibração e gabarito. O tipo,
    # o personagem (sem repetir o da véspera, nunca o Magno pelo editorial) e as
    # tentativas continuam sendo escolhidos aqui, como nos outros jogos.
    if co_jogo == "gamao":
        from job import gerador_gamao

        return gerador_gamao.candidatos_do_gamao(
            dt_dia,
            receita=receita,
            co_personagem=co_personagem,
            quantos=quantos,
            tentativas_por_candidato=(
                tentativas_por_candidato
                if tentativas_por_candidato is not None
                else TENTATIVAS_POR_JOGO["gamao"]
            ),
        )

    # ⚠️ **O acervo da variante, se ela tiver um; senao, o da receita.**
    # ⛔ `is None`, e nao `or`: com `or`, uma lista vazia passada por engano
    # viraria o acervo da receita calada, e a variante publicaria posicoes
    # escolhidas para outra tarefa.
    acervo = receita.moldes if moldes is None else tuple(moldes)
    # ⛔ **E a lista vazia recusa aqui, alto.** `_preparar_damas` trata "sem
    # moldes" como "parta da posicao inicial" - o caminho legitimo de um tipo sem
    # acervo -, entao o engano passaria por ele sem erro nenhum.
    if moldes is not None and not acervo:
        raise ValueError(
            f"{co_tipo}: a variante declarou um acervo proprio VAZIO. Use `None` "
            "para herdar o da receita."
        )

    # ⚠️ **Quem procura a solucao pode nao ser o Sagaz** — ver `SOLUCIONADOR_POR_TIPO`.
    solucionador = SOLUCIONADOR_POR_TIPO.get(co_tipo)

    # ── ⚠️ O PARAMETRO PODE DEPENDER DA POSICAO (`acima_do_guloso`) ──────────
    #
    # Decisao do dono, 11/09/2026 (forma "a"): o editorial publica *"supere o
    # guloso em N"*, e o numero absoluto do enunciado sai **de cada posicao**.
    #
    # ⚠️ Por isso a chegada e o enunciado **nao podem mais ser montados uma vez
    # so, aqui fora**: eles passam a ser montados dentro do laco, depois de a
    # posicao existir. Para os tipos de parametro fixo nada muda — a conta e a
    # mesma em toda tentativa.
    #
    # ⛔ **O `montar()` da receita continua recebendo `caixas`**, e isso e de
    # proposito: mexer no contrato da receita obrigaria a refazer os vetores de
    # verificacao e a cópia do app. Quem traduz `acima_do_guloso` em `caixas` e o
    # gerador, que e quem tem a posicao.
    depende_da_posicao = editorial_mod.alvo_sai_da_posicao(parametros)

    # ⚠️ **O segundo caminho de parametro relativo, e ele e MUITO mais barato**
    # (14/09/2026, `damas_sacrificio`). Medir o guloso custa uma partida inteira
    # contra o personagem do dia; contar as pecas de uma FEN custa um `split`.
    # ⛔ Por isso os dois sao bandeiras separadas, e nao uma so: juntar faria toda
    # posicao de damas pagar o preco de uma medicao que ela nao usa.
    depende_do_material = editorial_mod.alvo_sai_do_material(parametros)

    # ⛔ **E quando o alvo sai da posicao, a recusa por erro do adversario SAI DE
    # CENA** (decisao do dono, 12/09/2026).
    #
    # ⚠️ **Nao e um afrouxamento: e que a conta ja cancela o erro.** O numero
    # publicado e `G + k`, e `G` — o que um jogador que nunca recusa uma caixa
    # faria — e medido **na mesma posicao, contra o mesmo personagem**. Se ele
    # entrega uma cadeia de graca, ela entra nos dois lados: o guloso tambem a
    # pega, `G` sobe junto, e o alvo sobe com ele. O desafio continua cobrando a
    # mesma habilidade que cobraria contra um adversario perfeito.
    #
    # ⛔ **E sem isto a variante nao existe.** Medido em 12/09/2026, lado a lado:
    # com a regra ligada, `acima_do_guloso` deu **pior dia 0** (dia descoberto na
    # fila); desligada, **pior dia 3**, o maximo. A regra continua valendo para os
    # tipos de alvo fixo (*"feche 4 caixas"*), onde o erro do personagem entrega
    # o desafio de graca e nao ha nada do outro lado da conta para compensar.
    objetivo_cancela_o_erro = depende_da_posicao or co_tipo in TIPOS_SEM_RECUSA

    # ⚠️ **Depois de `co_jogo`, e nao no valor padrao da assinatura**: um
    # padrao de assinatura e avaliado antes de existir jogo nenhum.
    # O numero do TIPO, quando ele tem um, vence o do jogo (ver [TENTATIVAS_POR_TIPO]).
    if tentativas_por_candidato is None:
        tentativas_por_candidato = TENTATIVAS_POR_TIPO.get(
            co_tipo, TENTATIVAS_POR_JOGO.get(co_jogo, TENTATIVAS_PADRAO)
        )

    encontrados: list[Candidato] = []

    # Quem prova os tipos do Quatro (T116), aberto na primeira posicao do Quatro
    # e reaproveitado nas outras tentativas: ele guarda as buscas por tabuleiro,
    # e posicoes de partidas com a mesma abertura repetem perguntas.
    provador: "provas_quatro_mod.ProvadorQuatro | None" = None

    for tentativa in range(tentativas_por_candidato * quantos):
        if len(encontrados) >= quantos:
            break

        # A semente do CANDIDATO — derivada do dia e da tentativa, para que duas
        # execucoes do job no mesmo dia gerem a mesma fila.
        nu_semente = semente_mod.sortear(
            id_desafio=f"{dt_dia.isoformat()}:{co_tipo}:{tentativa}"
        )
        sorteio = random.Random(nu_semente)

        # A continuacao do autoplay so existe no Quatro (a prova do bloquear a
        # le); nos outros jogos fica vazia.
        continuacao: tuple[str, ...] = ()
        if co_jogo == "pontinhos":
            base = _preparar_pontinhos(sorteio, lances_de_preparo)
            js_posicao = posicao_mod.do_pontinhos(list(base.lances))
            jogador = JogadorPontinhos()
            co_modalidade = None
            co_variante = "pequeno"
        elif co_jogo == "quatro":
            # ── O QUATRO EM LINHA (T117): posicao do autoplay Magno × Tex ────
            co_modalidade = escolher_modalidade(
                co_jogo, dt_dia, evitar=vizinhos.modalidades
            )
            if co_tipo in banco_quatro_mod.TIPOS_DO_BANCO:
                # ⚠️ Golpe duplo, linha de cinco e "sem o meio" vêm do BANCO
                # pescado (T124c, `DECISOES-do-dono.md` §8zzzn): o acervo do
                # gerador quase não tem posição para eles. A posição já foi
                # provada na pescaria (ver o salto da prova, mais abaixo), e o
                # preparo não se aplica - o comprimento é o da posição pescada.
                pescada = banco_quatro_mod.sortear(sorteio, co_tipo, co_modalidade)
                base, continuacao = EstadoQuatro(co_modalidade, pescada.lances), ()
            else:
                base, continuacao = _preparar_quatro(
                    sorteio, lances_de_preparo, co_modalidade
                )
            jogador = JogadorQuatro(co_modalidade)
            # ⚠️ A mesma recusa do lance 1 das damas: quem resolve vence no
            # primeiro lance, e o desafio acabaria num toque - seja qual for o
            # tipo, porque todos pedem a vitoria ou o fim da partida.
            de_cara = vitoria_imediata_quatro(jogador.arbitro, base)
            if de_cara is not None:
                print(
                    f"⚠️ [job] {dt_dia}: posicao descartada — o objetivo cai no "
                    f"lance 1 ({co_modalidade}: {de_cara}). Lances {base.sequencia}"
                )
                continue
            js_posicao = posicao_mod.do_quatro(list(base.lances), co_modalidade=co_modalidade)
            # ⚠️ `co_variante` do Quatro E a modalidade: e o que o app grava no
            # log da partida (`coVariante: estado.modalidade.id`), como nas damas.
            co_variante = co_modalidade
        elif co_jogo == "xadrez":
            # ── O XADREZ (T076 da spec 012): a posicao da T073, ou um problema ──
            #
            # Dez tipos partem da base equilibrada (`posicoes_xadrez.sortear`, que
            # tambem escolhe a espia, o alvo, as classes ou o par da troca); o
            # mate parte de um problema do Lichess que caiba na janela
            # (`provas_xadrez.sortear_problema_de_mate`). ⚠️ O MESMO `sorteio` do
            # candidato: mesmo dia e mesma tentativa, mesma posicao e mesmas
            # pecas (a idempotencia da T038).
            co_modalidade = escolher_modalidade(
                co_jogo, dt_dia, evitar=vizinhos.modalidades
            )
            try:
                # ⚠️ O adversario do dia entra: no mate, e ele que escolhe a
                # lista de problemas calibrados (`provas_xadrez.CALIBRACAO_DO_MATE`).
                escolhida = provas_xadrez_mod.sortear_posicao(
                    sorteio,
                    co_tipo=co_tipo,
                    parametros=parametros,
                    co_personagem=co_personagem,
                )
            except posicoes_xadrez_mod.SemPosicaoXadrez as erro:
                print(f"⚠️ [job] {dt_dia}: posicao descartada — {co_tipo}: {erro}")
                continue
            js_posicao = escolhida.js_posicao_inicial
            # ⚠️ As PECAS escolhidas (a classe da espia, o par da troca...) entram
            # nos parametros: e delas que a receita monta a chegada e a frase
            # (T071, T072). O editorial guarda so os numeros.
            pecas_da_posicao = dict(escolhida.pecas)
            base = provas_xadrez_mod.estado_inicial(js_posicao)
            jogador = provas_xadrez_mod.JogadorDoDesafioXadrez()
            # ⚠️ `co_variante` do xadrez E a modalidade, como nas damas e no Quatro.
            co_variante = co_modalidade
        else:
            co_modalidade = (
                escolher_modalidade(co_jogo, dt_dia, evitar=vizinhos.modalidades)
                or "brasileira"
            )
            base = _preparar_damas(
                sorteio,
                lances_de_preparo,
                moldes=acervo,
                co_modalidade=co_modalidade,
            )
            # ── ⛔ ESTA POSICAO SE RESOLVE NO PRIMEIRO TOQUE? ────────────
            #
            # ⚠️ **A pergunta e sobre o que VAI AO AR, e nao sobre o molde.** Os
            # moldes ja foram peneirados (T049g), mas o que se publica e o molde
            # **mais um lance de variacao** — e um lance basta para armar uma
            # cadeia de captura que o molde nao tinha.
            #
            # ⛔ Foi assim que `72542794` foi publicado em 11/09/2026, ja com os
            # moldes limpos: `B:W25,26,29:B16,17,18,21`, solucao `21x30x23`,
            # **um lance**. E a regua nao acusa — ela mediu tres mascotes
            # resolvendo 20 de 20, que e o que se espera de um desafio banal.
            #
            # ⚠️ **E a variacao troca o lado**: o molde tem as brancas a jogar, a
            # posicao publicada tem as pretas, e e com elas que a pessoa resolve.
            # Por isso `objetivo_no_primeiro_lance` pergunta por **quem esta a
            # jogar** na FEN que recebe, e nao por uma cor fixa.
            #
            # ⛔ **Descartar aqui nao deixa o dia descoberto**: o laco continua, e
            # ha `tentativas_por_candidato * quantos` posicoes para tentar.
            de_cara = objetivo_no_primeiro_lance(base.fen, co_tipo, co_modalidade)
            if de_cara is not None:
                print(
                    f"⚠️ [job] {dt_dia}: posicao descartada — o objetivo cai no "
                    f"lance 1 ({co_modalidade}: {de_cara}). FEN {base.fen}"
                )
                continue

            js_posicao = posicao_mod.das_damas(base.fen, co_modalidade=co_modalidade)
            # ⛔ **O motor PRECISA nascer com a modalidade do dia.** `MotorDamas()`
            # tem `brasileira` por padrao, e um esquecimento aqui faria o gabarito
            # ser buscado por um regulamento enquanto o desafio publicado diz
            # outro — ⚠️ **sem erro nenhum**: os dois lados seriam internamente
            # coerentes, e a solucao so seria recusada no aparelho de quem
            # jogasse. E a mesma classe do defeito do `uid` do Firebase.
            jogador = MotorDamas(co_modalidade)
            # ⚠️ **`co_variante` das damas E a modalidade**, e nao um rotulo fixo.
            # O `data-model.md` diz que esta coluna usa *"o mesmo vocabulario de
            # `partida.tb001`"*, e la o aplicativo grava exatamente isso
            # (`coVariante: widget.config.modalidade`); a migracao `0012` afirma
            # o mesmo com todas as letras: *"a modalidade JA esta gravada na
            # partida (`co_variante`)"*.
            #
            # ⛔ Ate 10/09/2026 aqui havia `"brasileiras"` fixo. Enquanto so
            # existia um regulamento, a mentira era invisivel; no instante em que
            # a modalidade passou a rodiziar, o desafio saiu dizendo
            # `variante: brasileiras` ao lado de `modalidade: casa` — e um `JOIN`
            # com o log de partidas nunca casaria.
            co_variante = co_modalidade

        # ⚠️ **ONDE e COMO se joga entram no enunciado, e por FORA da receita.**
        # Decisao do dono, 10/09/2026: *"precisamos colocar a modalidade no campo
        # (…) nos pontinhos hoje temos apenas 4x3, mas no futuro teremos outros"*.
        #
        # ⛔ **Por fora, e nao dentro de `valores_da_frase`**, e a razao e
        # estrutural: modalidade e variante nao sao conhecimento do TIPO — sao
        # fatos do candidato. Se cada receita tivesse de lembrar de inclui-las, a
        # primeira que esquecesse publicaria uma frase sem dizer por quais regras
        # se joga, e ⚠️ **nada acusaria** — a frase sairia bem formada, so que
        # incompleta.
        #
        # `modalidade` so entra quando existe: o Pontinhos nao tem uma, e uma
        # chave nula num espaco de frase renderiza "null" na tela de alguem.
        # ── A chegada e o enunciado, agora por POSICAO ───────────────────────
        #
        # ⚠️ **`G` e medido contra o PERSONAGEM DO DIA**, e nao contra o Magno: o
        # adversario publicado pode ser a Cacau, que erra de proposito em 80% dos
        # lances, e um numero medido contra outro adversario descreveria uma
        # partida diferente da que vai ao ar.
        if depende_da_posicao:
            guloso = guloso_mod.caixas_do_guloso(
                jogador,
                getattr(jogador, "arbitro", jogador),
                base,
                posicao_mod.vez_de_quem_resolve(js_posicao),
                nivel=NivelDeMotor.SAGAZ,
                nivel_do_adversario=NIVEL_POR_PERSONAGEM[co_personagem],
                semente_do_lance=semente_mod.semente_do_lance,
                nu_semente=nu_semente,
            )
            parametros_daqui = editorial_mod.parametros_efetivos(
                parametros, guloso=guloso
            )
        elif depende_do_material:
            # ⚠️ **Conta-se a posicao PUBLICADA, e nao o molde.** `base.fen` ja
            # traz os lances de variacao, e uma captura durante a variacao muda o
            # material dos dois lados — pedir *"troque 1 por 3"* com o numero do
            # molde publicaria uma clausula que nao corresponde ao tabuleiro que
            # a pessoa ve.
            try:
                parametros_daqui = editorial_mod.parametros_efetivos(
                    parametros, material=material_de_quem_joga(base.fen)
                )
            except editorial_mod.MaterialInsuficiente as erro:
                # ⛔ **Descartar aqui nao deixa o dia descoberto**: o laco segue, e
                # ha centenas de moldes. ⚠️ Mas a linha sai no log, porque um tipo
                # cujas posicoes sao quase todas pequenas demais precisa aparecer
                # como **motivo**, e nao como silencio.
                print(
                    f"⚠️ [job] {dt_dia}: posicao descartada — {erro}. FEN {base.fen}"
                )
                continue
        elif co_jogo == "quatro":
            # ⚠️ **No Quatro os parametros sempre passam pela posicao**: as
            # encostadas de quem resolve (`E`) viram o piso da faixa das medidas
            # de saida em todo tipo, e o alvo absoluto no `quatro_encostadas`
            # (`pecas = E + a_mais`). A conta e a do medidor do desafio.
            tabuleiro = jogador.arbitro.tabuleiro(base)
            encostadas = feitos_quatro.pecas_encostadas(
                jogador.arbitro.regras.dimensoes, tabuleiro, tabuleiro.vez
            )
            # ⚠️ No "Forme a figura" (T147) o PRAZO sai da posicao: a distancia
            # da figura aqui, mais a folga da variante. Figura sem lugar livre
            # de conflito nunca mais se forma nesta partida: a posicao nao serve.
            distancia = None
            if editorial_mod.alvo_sai_da_figura(parametros):
                distancia = figuras_quatro_mod.distancia(
                    figuras_quatro_mod.FIGURAS_QUATRO[
                        parametros[figuras_quatro_mod.CHAVE_FIGURA]
                    ],
                    tabuleiro,
                    jogador.arbitro.regras.dimensoes,
                )
                if distancia is None:
                    print(
                        f"⚠️ [job] {dt_dia}: posicao descartada — {co_tipo}: a "
                        "figura nao cabe sem conflito em lugar nenhum. Lances "
                        f"{base.sequencia}"
                    )
                    continue
            parametros_daqui = editorial_mod.parametros_efetivos(
                parametros, encostadas=encostadas, distancia=distancia
            )
            # ── ⛔ A PROVA DO TIPO, ANTES DO GABARITO (T116) ─────────────────
            #
            # E a recusa mais barata e a mais dura: a busca diz se a posicao
            # serve ao tipo (a vitoria em N e nao em N-1, o empate do Segure, a
            # coluna unica...). Gerar o gabarito de uma posicao que nao serve
            # gastaria a partida inteira do Magno para descarta-la depois.
            #
            # ⚠️ **Menos nos tipos do BANCO**: a posição foi provada na pescaria
            # (o objetivo forçável contra quem defende o jogo, com pelo menos
            # `piso_do_tipo` lances da pessoa), e refazer aqui custaria até
            # minutos por posição. A prova de `PROVAS` desses tipos (a "ao
            # alcance") é mais fraca que a da pescaria, e não acrescentaria nada.
            if co_tipo in banco_quatro_mod.TIPOS_DO_BANCO:
                prova = provas_quatro_mod.ProvaQuatro(True, "provada na pescaria")
            else:
                if provador is None:
                    provador = provas_quatro_mod.ProvadorQuatro(
                        co_modalidade, jogador.motor_dart
                    )
                prova = provas_quatro_mod.provar(
                    co_tipo, provador, base, parametros_daqui, continuacao=continuacao
                )
            if not prova.passou:
                print(
                    f"⚠️ [job] {dt_dia}: posicao descartada — {co_tipo}: "
                    f"{prova.motivo}. Lances {base.sequencia}"
                )
                continue
        elif co_jogo == "xadrez":
            # Os numeros do editorial e as pecas da posicao (ver acima).
            parametros_daqui = {**parametros, **pecas_da_posicao}
            # ── A PROVA DO TIPO, ANTES DO GABARITO (T076) ────────────────────
            #
            # As recusas baratas (`provas_xadrez.PROVAS`): a partida viva, o
            # objetivo que NAO cai no 1o lance, a espia ou a classe que come com
            # lance agora. ⚠️ A prova de verdade de que o desafio e possivel e o
            # gabarito, logo abaixo (RF-XDR-183): ele e jogado contra o
            # personagem do dia, com a semente publicada, ate a chegada.
            prova = provas_xadrez_mod.provar(
                co_tipo, js_posicao, receita.montar(parametros_daqui)
            )
            if not prova.passou:
                print(
                    f"⚠️ [job] {dt_dia}: posicao descartada — {co_tipo}: "
                    f"{prova.motivo}. FEN {js_posicao['fen']}"
                )
                continue
        else:
            parametros_daqui = dict(parametros)

        js_chegada = receita.montar(parametros_daqui)
        js_objetivo = {
            **receita.valores_da_frase(parametros_daqui, co_personagem),
            "variante": co_variante,
        }
        if co_modalidade:
            js_objetivo["modalidade"] = co_modalidade

        def julgar(fita: list[dict[str, Any]]):
            return julgar_desafio(
                co_jogo=co_jogo,
                js_posicao_inicial=js_posicao,
                js_chegada=js_chegada,
                fita=fita,
                jogador=posicao_mod.vez_de_quem_resolve(js_posicao),
                co_modalidade=co_modalidade or "brasileira",
            )

        # ⚠️ O teto do gabarito e o da variante, e no "Forme a figura" ele e
        # apertado ao prazo DESTE candidato (`2M - 1` meios-lances: depois do
        # M-esimo lance da pessoa a janela fechou). A variante declara o teto do
        # maior prazo possivel, porque o M so existe depois da posicao.
        teto_daqui = maximo_de_meios_lances
        if editorial_mod.alvo_sai_da_figura(parametros):
            teto_daqui = min(teto_daqui, 2 * parametros_daqui["lances"] - 1)

        achado = _resolver(
            jogador,
            base,
            nivel=NivelDeMotor.SAGAZ,
            nivel_do_adversario=NIVEL_POR_PERSONAGEM[co_personagem],
            nu_semente=nu_semente,
            maximo_de_meios_lances=teto_daqui,
            julgar=julgar,
            # A chegada DESTE candidato entra no contexto do solucionador.
            solucionador=solucionadores_mod.com_chegada(solucionador, js_chegada),
        )
        if achado is None:
            continue

        fita, lance_chave = achado

        # ── ⛔ O DESAFIO NAO PODE DEPENDER DE O ADVERSARIO JOGAR MAL ──────────
        #
        # Regra do dono, 11/09/2026: *"o problema nao e o adversario abrir a
        # cadeia, o problema e quando ele abre a cadeia sendo que ha diversos
        # outros tracos que nem entregariam caixa de graca"*.
        #
        # ⚠️ **Isto e diferente do `co_acao = cnn_epsilon_aleatorio`**, que marca
        # o erro **declarado** (o sorteio do nivel). Aqui o adversario jogou o que
        # considerou o melhor lance e ainda assim entregou a cadeia tendo saida —
        # foi o caso do `V_1_4` do desafio `d5af2ae1`, em que `V_7_0` e `H_8_1`
        # entregavam zero e a rede escolheu um que entregava seis.
        #
        # ⛔ **Um desafio assim some no dia em que o motor melhorar**, e ate la
        # ensina a esperar um erro que nao vem.
        # ⛔ **Descartar aqui nao deixa o dia descoberto**: o laco continua, e ha
        # `tentativas_por_candidato * quantos` posicoes para tentar — o mesmo
        # raciocinio da recusa por objetivo no lance 1, logo acima.
        recusa = (
            None
            if objetivo_cancela_o_erro
            else motivo_de_erro_do_adversario(
                co_jogo, jogador, base, fita, posicao_mod.vez_de_quem_resolve(js_posicao)
            )
        )
        if recusa is not None:
            print(
                f"⚠️ [job] {dt_dia}: candidato descartado — o desafio depende de "
                f"um erro do adversario: {recusa}"
            )
            continue

        js_solucao = gabarito_mod.montar(fita, lance_chave=lance_chave)
        nu_lances_solucao = gabarito_mod.nu_lances_solucao(js_solucao)

        # ── ⛔ E NAO PODE SER CURTO DEMAIS ───────────────────────────────────
        #
        # Regra do dono, repetida por semanas e atendida so em 16/09/2026:
        #
        # > *"3 meios lances e muito ruim. O usuario entra no App e em 10
        # > segundos conclui o desafio."*
        #
        # ⚠️ **Descartar aqui nao deixa o dia descoberto**, pelo mesmo motivo das
        # duas recusas acima: o laco continua, e ha
        # `tentativas_por_candidato * quantos` posicoes para tentar. ⛔ O que ele
        # PODE fazer, com um piso alto demais para o acervo, e devolver menos
        # candidatos que os pedidos — e e exatamente isso que a medicao de
        # variante existe para descobrir ANTES de a variante ir ao ar.
        if minimo_de_meios_lances and nu_lances_solucao < minimo_de_meios_lances:
            # ⚠️ **Os dois numeros levam a conversao, e cada um a sua.** A
            # primeira versao desta linha punha "(~N lances)" so no piso, e lia-se
            # como se fosse do candidato — a mesma ambiguidade "lance x meio-lance"
            # que ja custou tres leituras erradas ao projeto.
            print(
                f"⚠️ [job] {dt_dia}: candidato descartado — solucao de "
                f"{nu_lances_solucao} meios-lances "
                f"(~{-(-nu_lances_solucao // 2)} lances do jogador), abaixo do "
                f"piso de {minimo_de_meios_lances} "
                f"(~{-(-minimo_de_meios_lances // 2)} lances)"
            )
            continue

        encontrados.append(
            Candidato(
                co_jogo=co_jogo,
                co_variante=co_variante,
                co_modalidade=co_modalidade,
                co_formato_posicao=posicao_mod.formato_do_jogo(co_jogo),
                js_posicao_inicial=js_posicao,
                receita=receita,
                js_chegada=js_chegada,
                js_objetivo=js_objetivo,
                parametros=parametros_daqui,
                co_personagem=co_personagem,
                nu_semente=nu_semente,
                js_solucao=js_solucao,
                nu_lances_solucao=nu_lances_solucao,
                de_diagnostico=[f"tentativa {tentativa}"],
                estado_inicial=base,
            )
        )

    return encontrados


#: Quantos lances A MAIS que o preparo a posicao do Quatro pode ter (T117).
#:
#: ⚠️ **No Quatro o preparo e o INICIO de uma faixa**, e nao um numero exato:
#: com um comprimento fixo a vez seria sempre do mesmo jogador (a paridade decide
#: quem joga), e os prefixos de partidas com a mesma abertura seriam a mesma
#: posicao. Seis lances dao as duas cores e ~seis vezes mais posicoes distintas.
JANELA_DO_PREPARO_QUATRO = 6


def _preparar_quatro(
    sorteio: random.Random, lances_de_preparo: int, co_modalidade: str
) -> tuple[EstadoQuatro, tuple[str, ...]]:
    """A posicao de partida do Quatro e a continuacao do autoplay a partir dela.

    Sorteada do acervo de partidas Magno × Tex (`posicoes_de_autoplay_quatro`),
    com entre `lances_de_preparo` e `lances_de_preparo + JANELA_DO_PREPARO_QUATRO`
    lances jogados. A continuacao e o que a prova do `quatro_bloquear` le.
    """
    posicao = autoplay_quatro_mod.sortear(
        sorteio,
        co_modalidade=co_modalidade,
        minimo=lances_de_preparo,
        maximo=lances_de_preparo + JANELA_DO_PREPARO_QUATRO,
    )
    return EstadoQuatro(co_modalidade, posicao.lances), posicao.continuacao


def vitoria_imediata_quatro(arbitro, estado: EstadoQuatro) -> str | None:
    """O lance com que quem tem a vez vence JA, ou `None` se nao houver.

    ⚠️ Pelo arbitro, lance a lance, e nao pela busca: e a pergunta mais barata
    que existe, e ela e feita antes da prova do tipo.
    """
    quem = arbitro.vez_de(estado)
    for lance in arbitro.lances_legais(estado):
        veredito = arbitro.veredito(arbitro.aplicar(estado, lance))
        if veredito.acabou and veredito.vencedor == quem:
            return lance
    return None


def _preparar_damas(
    sorteio: random.Random,
    lances_de_preparo: int,
    *,
    moldes: Sequence[str] = (),
    co_modalidade: str = "brasileira",
) -> EstadoDamas:
    """A posicao de partida das damas: de um MOLDE, ou da abertura.

    ⚠️ **Com molde, o preparo e curto de proposito.** O molde ja e a posicao
    interessante; os poucos lances aleatorios existem so para variar, e cada lance
    a mais aumenta a chance de destruir o objetivo que o molde preparava.

    ⚠️ **Sem molde, joga-se a abertura inteira** — e isso quase nunca produz um
    final. Medido em 09/09/2026: gerar *"coroe uma dama em 6 lances"* a partir de
    40 lances aleatorios deu **zero** candidatos em 35 segundos. E por isso que os
    tipos de damas tem molde, e nao por gosto.
    """
    # ⚠️ O preparo joga lances legais, e "legal" depende do regulamento — uma
    # variacao jogada pelas regras erradas produziria uma posicao que o desafio
    # publicado considera impossivel de alcancar.
    motor = MotorDamas(co_modalidade)

    if moldes:
        molde = sorteio.choice(list(moldes))
        # ── ⚠️ UM LANCE DE VARIACAO, E O ESPELHO CUIDA DO LADO ───────────
        #
        # ⛔ **Esta linha ja foi `2`, por algumas horas de 11/09/2026, e foi um
        # erro caro.** O raciocinio era certo pela metade: o molde tem as brancas
        # a jogar, cada lance troca o lado, e com um numero impar deles quem
        # resolve o desafio acaba sendo as pretas — contra a regra canonica do
        # projeto (*"o humano e o Jogador 1, azul"*).
        #
        # ⛔ **So que dois lances CONSOMEM a distancia ate o objetivo.** Os moldes
        # foram cacados como posicoes a ~3 lances do alvo; gastar dois em
        # variacao deixa o desafio a um lance. O resultado, medido na execucao
        # seguinte: `damas_capturar_multipla` descartou nove posicoes por
        # *"objetivo no lance 1"* e **2026-09-11 ficou sem desafio**; e os tres
        # desafios de damas que sairam tinham `nu_lances_solucao = 3`, sobre os
        # quais o dono escreveu *"o usuario entra pra resolver um desafio e nao
        # joga praticamente nada"*.
        #
        # ⛔ **E O ESPELHO ERA A METADE ERRADA DA SOLUCAO — corrigido em
        # 16/09/2026.** Ele devolvia as brancas a jogar, sim, mas trocando
        # **quem e o jogador 1**: depois de um lance impar do jogador, a vez e do
        # adversario, e espelhar fazia do adversario o solucionador. O
        # `damas_sobreviver` saía ao avesso — o unico tipo cujo objetivo depende
        # de quem esta atras, publicado com o jogador **a frente em 89%** das
        # vezes, sobre um acervo pescado com `--desvantagem`.
        #
        # ✅ **A correcao: o lance de variacao e do ADVERSARIO.** Passa-se a vez
        # sem mexer no tabuleiro (`com_o_adversario_a_jogar`), joga-se um lance
        # das pretas, e chega-se naturalmente com as **brancas** a jogar — sem
        # espelho nenhum. Isso preserva as tres coisas ao mesmo tempo:
        #
        #     o LADO do jogador   o molde diz quem esta atras, e continua dizendo
        #     a DISTANCIA         o lance gasto e do adversario, nao do jogador
        #     a VARIEDADE         283 posicoes distintas em 400 sorteios
        #
        # ⚠️ **E e mais fiel ao que o molde representa:** numa partida, quem
        # responde primeiro e o adversario.
        #
        # ⚠️ Medido, no acervo do `damas_sobreviver` (400 sorteios): saldo do
        # jogador **-3,1** (era +2,3), e **zero** posicoes com o jogador tendo
        # mais pecas (eram 89%). Variar zero lances tambem corrigiria o lado, mas
        # derrubaria a variedade de 283 para 110 posicoes.
        variacao = min(1, max(0, lances_de_preparo // 8))
        # ⛔ **So quando a variacao e IMPAR.** Com um numero par de lances a vez
        # volta sozinha ao jogador, e inverter aqui publicaria o avesso do avesso.
        estado = EstadoDamas(
            co_modalidade=co_modalidade,
            fen_inicial=com_o_adversario_a_jogar(molde) if variacao % 2 else molde,
        )
    else:
        estado = estado_inicial(co_modalidade)
        variacao = lances_de_preparo

    for _ in range(variacao):
        legais = motor.lances_legais(estado)
        if not legais:
            break
        estado = motor.aplicar(estado, sorteio.choice(legais))

    # ── ⚠️ O ESPELHO: quem resolve o desafio e sempre o JOGADOR 1 ───────────
    #
    # A pessoa nao pode ser o jogador 2 (`CLAUDE.md`: *"o humano e o Jogador 1,
    # azul"*). ⚠️ Espelhar e a **mesma tarefa vista do outro lado**, e nao uma
    # posicao nova: as damas sao simetricas sob rotacao de 180 graus com troca de
    # cor, e ha cadeado comparando os lances legais dos dois lados nas quatro
    # modalidades.
    #
    # ⚠️ **NO RAMO DOS MOLDES ELE VIROU REDE, e nao mais o mecanismo** — desde
    # 16/09/2026 a posicao ja chega aqui com as brancas a jogar, porque o lance de
    # variacao foi do adversario (ver o bloco la em cima). ⛔ E foi justamente
    # quando ele era o mecanismo que o `damas_sobreviver` saiu ao avesso: espelhar
    # devolve as brancas a jogar **trocando quem e o jogador 1**.
    #
    # ⛔ **Quem ainda depende dele de verdade e o ramo SEM molde**, onde a
    # variacao e a abertura inteira e pode terminar em qualquer lado.
    #
    # ⛔ **E nao se resolve nada disto variando um numero par de lances** — ja foi
    # tentado, em 11/09/2026: dois lances consomem a distancia ate o objetivo e
    # deixam o desafio banal (ou impossivel de gerar).
    return EstadoDamas(
        co_modalidade=co_modalidade, fen_inicial=com_as_brancas_a_jogar(estado.fen)
    )


# ═══════════════════════════════════════════════════════════════════════════
# 4. A bancada: com que pecas se MEDE um candidato
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Os tres passos seguintes precisam do mesmo ferramental que a geracao
# usou**, e montá-lo de novo la fora seria a segunda fonte da verdade: a regua
# mediria com um jogador e o candidato teria sido achado com outro, e a taxa
# "14 de 20" passaria a descrever um adversario que ninguem enfrenta.
#
# ⛔ E ha um detalhe que so quem escreveu o gerador sabe: **o jogador e o arbitro
# nem sempre sao o mesmo objeto**. Nas damas, `MotorDamas` faz as duas coisas; no
# Pontinhos, quem escolhe lance e `JogadorPontinhos` (que nao tem `aplicar` nem
# `veredito`) e quem arbitra e `MotorPontinhos`. Deixar isso para o chamador
# adivinhar seria plantar um `AttributeError` no meio da medicao.


@dataclass(frozen=True, slots=True)
class Bancada:
    """As pecas para medir um candidato, ja montadas para o jogo dele.

    Atributos:
        jogador: quem escolhe lance (`escolher_lance`).
        arbitro: quem diz se a partida acabou (`veredito`) e aplica lance.
        estado_inicial: a posicao de partida do candidato.
        julgar: `(fita) -> Julgamento`, com a linha de chegada daquele desafio.
        solucionador: quem escolhe o lance de **quem resolve**, quando o tipo tem
            um proprio (`SOLUCIONADOR_POR_TIPO`). `None` = o jogador comum, no
            nivel do mascote.

    ⛔ **O `solucionador` entrou em 16/09/2026, e a falta dele era um defeito de
    MEDICAO.** Ate aqui a regua chamava sempre o jogador comum, enquanto a
    geracao ja usava o solucionador proprio — entao `pontinhos_cadeia_longa` era
    **gerado pelo arquiteto e medido pelo Sagaz**. ⚠️ E a diferenca esta medida no
    proprio registro: o Sagaz chega a seis caixas seguidas em **7%** das
    posicoes, o arquiteto em **43%**. A regua daria ~0,07 num candidato que o
    gerador produz com folga, e o log diria *"duro demais"*.

    ⚠️ **E o adversario NAO muda**: ele continua sendo o personagem do dia, com o
    nivel dele. O solucionador so substitui o lado de quem resolve.
    """

    jogador: Any
    arbitro: Any
    estado_inicial: Any
    julgar: Any
    solucionador: Any = None


def bancada(candidato: Candidato) -> Bancada:
    """Monta a bancada de medicao daquele candidato.

    Raises:
        SemCandidato: quando o candidato veio sem `estado_inicial` — o que so
            acontece se alguem o construiu a mao. ⚠️ **Falhar aqui e melhor que
            reconstruir a posicao**: uma reconstrucao silenciosa mediria a partir
            de um tabuleiro que pode nao ser o que foi gerado.
    """
    from motores.juiz import julgar_desafio
    from motores.pontinhos.motor_pontinhos import MotorPontinhos

    if candidato.estado_inicial is None:
        raise SemCandidato(
            "o candidato nao carrega `estado_inicial`, e sem ele nao ha de onde "
            "medir a regua nem provar o termino. ⛔ Reconstruir a posicao aqui "
            "seria uma segunda travessia do mesmo caminho."
        )

    if candidato.co_jogo == "pontinhos":
        jogador: Any = JogadorPontinhos()
        arbitro: Any = MotorPontinhos()
    elif candidato.co_jogo == "quatro":
        # ⚠️ No Quatro quem joga (o executavel) e quem arbitra (o `MotorQuatro`)
        # sao dois objetos, como no Pontinhos; o jogador entrega o arbitro DA
        # MESMA modalidade (T117). E o jogador e o mesmo para as threads da
        # regua: cada uma fala com o seu processo (`JogadorQuatro.motor_dart`).
        jogador = JogadorQuatro(candidato.co_modalidade)
        arbitro = jogador.arbitro
    elif candidato.co_jogo == "xadrez":
        # ⚠️ No xadrez quem joga e quem aplica e o executavel, um processo por
        # thread da regua (`JogadorDoDesafioXadrez.motor`); o "arbitro" diz de
        # quem e a vez (T076) e, perguntando ao MESMO motor, se a partida acabou
        # (`veredito`, que a prova de termino usa; T082).
        jogador = provas_xadrez_mod.JogadorDoDesafioXadrez()
        arbitro = jogador.arbitro
    else:
        # Nas damas o mesmo objeto joga e arbitra — e isso e do motor, nao uma
        # escolha daqui.
        # ⛔ **Com a modalidade do candidato.** Medir a regua com outro
        # regulamento daria uma taxa que descreve um jogo que ninguem vai jogar.
        jogador = arbitro = MotorDamas(candidato.co_modalidade or "brasileira")

    def julgar(fita: list[dict[str, Any]]):
        """Julga a fita contra a linha de chegada **deste** candidato."""
        return julgar_desafio(
            co_jogo=candidato.co_jogo,
            js_posicao_inicial=candidato.js_posicao_inicial,
            js_chegada=candidato.js_chegada,
            fita=fita,
            jogador=posicao_mod.vez_de_quem_resolve(candidato.js_posicao_inicial),
            co_modalidade=candidato.co_modalidade or "brasileira",
        )

    return Bancada(
        jogador=jogador,
        arbitro=arbitro,
        estado_inicial=candidato.estado_inicial,
        julgar=julgar,
        # ⚠️ **O mesmo registro que a geracao consulta**, e nao uma copia: medir
        # com um solucionador diferente do que gerou mede outro desafio.
        # E com a chegada do candidato, como na geracao (`com_chegada`).
        solucionador=solucionadores_mod.com_chegada(
            SOLUCIONADOR_POR_TIPO.get(candidato.receita.co_tipo_desafio),
            candidato.js_chegada,
        ),
    )


def versao_do_motor_de(co_jogo: str) -> str:
    """O `co_versao_motor` daquele jogo, para o carimbo da medicao.

    ⚠️ **Deriva dos hashes do espelho do laboratorio**, e nao de um numero escrito
    a mao — a mesma disciplina de `co_versao_perfil`. Trocar a `.tflite` e
    esquecer de subir a versao deixaria medicoes novas indistinguiveis das velhas
    no banco, e *"a Pita resolveu 14 de 20"* perderia a regua.

    Raises:
        SemCandidato: para jogo fora do rodizio. ⚠️ **Falhar aqui e melhor que
        devolver um texto generico**: um carimbo `desconhecido` gravado passaria
        pelo `VARCHAR(40)` e so seria notado meses depois, ao tentar explicar uma
        medicao.
    """
    from motores.damas.motor_damas import versao_do_motor as versao_das_damas
    from motores.pontinhos.motor_pontinhos import (
        versao_do_motor as versao_do_pontinhos,
    )

    if co_jogo == "pontinhos":
        return versao_do_pontinhos()
    if co_jogo == "damas":
        return versao_das_damas()
    if co_jogo == "quatro":
        # O resumo dos fontes do motor no espelho (`quatro-dart-<sha>`), o
        # mesmo que o executavel carimba e confere na abertura.
        return contrato_quatro.versao_do_motor()
    if co_jogo == "xadrez":
        # ⚠️ O carimbo do ESPELHO (`xadrez-rust-<sha>`), como o do Quatro, e nao
        # o `rust_X` do app (T082 da spec 012): e ele que a `tb904_motor`
        # decifra pela lista de arquivos (`job/motor.py`).
        return contrato_xadrez.versao_do_motor_no_espelho()
    if co_jogo == "gamao":
        # O carimbo do espelho (`gamao-rust-<sha>`), como o do xadrez (T908 da
        # spec 014), e não o `rust_X` do app.
        from motores.gamao import contrato_gamao

        return contrato_gamao.versao_do_motor_no_espelho()
    raise SemCandidato(
        f"o jogo {co_jogo!r} nao esta no rodizio e nao tem versao de motor a "
        f"carimbar. Os do rodizio sao {JOGOS_DO_RODIZIO}."
    )
