"""O JUIZ: liga a linha de chegada aos motores de cada jogo (T029).

⚠️ **Este arquivo se chamava `juiz_do_desafio.py`, e o cadeado 2 o recusou** — com
razao. A camada de motores **nao conhece desafio** (RF-DES-165): ela julga uma
fita contra uma linha de chegada, e quem chama isso de "desafio" e a coleção que
a consome. O nome novo diz o que a peca faz, nao para quem ela serve.

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTE ARQUIVO MORA AQUI, E NAO EM `nucleo/`
═══════════════════════════════════════════════════════════════════════════

`motores/nucleo/` **nao conhece jogo nenhum** — e o cadeado 2 garante isso. Ele
tem o avaliador de chegada (que so sabe comparar números) e o medidor por fita
(que so sabe fechar janelas), e nenhum dos dois importa Pontinhos ou damas.

Alguém, porém, precisa saber que `co_jogo = "pontinhos"` significa reproduzir uma
sequência de traços, e que `"damas"` significa aplicar lances sobre uma FEN. Esse
alguém e este arquivo, e ele mora **um nível acima** do núcleo, ao lado das pastas
dos jogos — a mesma posição que `app_router.dart` ocupa no aplicativo, importando
as telas dos jogos sem que elas o conheçam.

⛔ **E ele continua nao sendo rota** (RF-DES-166). `motores/` e camada
**importada** pelo job; nada aqui serve HTTP.

═══════════════════════════════════════════════════════════════════════════
⚠️ O QUE ESTE ARQUIVO NAO FAZ
═══════════════════════════════════════════════════════════════════════════

⛔ **Ele nao compara a fita com o gabarito.** O árbitro julga o **objetivo**, nao
a semelhança com a solução de referência: um caminho diferente do gabarito que
cumpra o objetivo cumpriu o objetivo. O gabarito serve para ensinar depois, e nao
para julgar.

⛔ **Ele nao decide XP.** Devolve medidas; quem converte e a coleção.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from .damas import feitos_damas
from .damas.motor_damas import EstadoDamas, MotorDamas
from .nucleo.chegada import LinhaDeChegada
from .nucleo.medidor_por_fita import Julgamento, julgar
from .pontinhos import feitos_pontinhos
from .pontinhos.motor_pontinhos import EstadoPontinhos
from .quatro import feitos_quatro
from .quatro.motor_quatro import MotorQuatro
from .gamao import feitos_gamao
from .xadrez import feitos_xadrez


class JogoDesconhecido(ValueError):
    """`co_jogo` que este juiz nao sabe reproduzir.

    ⚠️ Falha alto de propósito. Um jogo novo que chegasse aqui sem medidor
    devolveria "nao cumpriu" para todo mundo — um desafio impossível, sem erro
    nenhum no log.
    """


def _medidor_do_pontinhos(
    posicao: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int,
):
    """Devolve a função `medir_ate` do Pontinhos.

    A posição inicial e uma **sequência de lances** (`co_formato_posicao =
    'sequencia_lances'`), e a fita continua essa mesma sequência: as duas viram
    uma lista só, reproduzida pelo motor do começo.

    ⚠️ E por isso que o Pontinhos nao cabe numa matriz: a posse de uma caixa e
    **histórico**, e de quem e a vez depende de quem fechou caixa no caminho.
    """
    preparacao = tuple(lance["lance"] for lance in posicao["lances"])
    base = EstadoPontinhos(lances=preparacao)
    # Força a reprodução agora: uma posição inicial inválida e defeito do
    # DESAFIO, e precisa estourar antes de a fita de alguém ser julgada.
    base.placar

    def medir_ate(quantos: int) -> dict[str, float]:
        estado = EstadoPontinhos(
            lances=preparacao + tuple(l["lance"] for l in fita[:quantos])
        )
        # Quantos desses lances foram do jogador do desafio.
        meus = sum(1 for l in fita[:quantos] if l["jogador"] == jogador)
        # ⚠️ **A fita do PREFIXO, e nao a inteira.** A janela decide ate onde se
        # mede; passar a fita completa deixaria uma cadeia capturada depois do
        # fim da janela contar para o objetivo.
        return feitos_pontinhos.medir(
            base,
            estado,
            jogador=jogador,
            lances_do_jogador=meus,
            fita=fita[:quantos],
        )

    return medir_ate


def _medidor_das_damas(
    posicao: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int,
    co_modalidade: str,
):
    """Devolve a função `medir_ate` das damas.

    A posição inicial e uma **FEN**, e nao uma sequência: nas damas cada peça
    carrega a sua cor na própria casa, e a FEN já traz de quem e a vez no prefixo.
    """
    motor = MotorDamas(co_modalidade=co_modalidade)
    inicial = EstadoDamas(co_modalidade=co_modalidade, fen_inicial=posicao["fen"])

    def medir_ate(quantos: int) -> dict[str, float]:
        return feitos_damas.medir(
            motor,
            inicial,
            [l["lance"] for l in fita[:quantos]],
            jogador=jogador,
        )

    return medir_ate


def _medidor_do_quatro(
    posicao: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int,
    co_modalidade: str,
):
    """Devolve `(medir_ate, predicados_ate, terminou_ate, grade_ate)` do Quatro.

    A posição inicial é uma **sequência de lances**, como no Pontinhos: no
    Quatro a ordem dos lances é o próprio tabuleiro. Quem a lê é o árbitro
    (`MotorQuatro.de_dado`, a forma que `para_dado` grava), que recusa o
    formato de outro jogo.

    ⚠️ **O predicado muda ao longo da partida** (`quatro_perdeu` não tem resposta
    antes do fim), e por isso vai por prefixo, ao lado das medidas, e não nas
    respostas fixas: ver `feitos_quatro.responder_predicados`. E pela mesma
    razão o juiz precisa saber quando a partida ACABOU (`terminou_ate`): o fim
    pode cair num lance do adversário, e é só no fim que "não perca" responde.

    ⚠️ **E o Quatro é o jogo que entrega a GRADE** (T146 da spec 010): o
    tabuleiro do prefixo, para a cláusula `figura` (`feitos_quatro.grade`).
    """
    motor = MotorQuatro(co_modalidade)
    # `de_dado` reproduz a posição agora: uma posição publicada inválida é
    # defeito do DESAFIO, e precisa estourar antes de a fita de alguém ser
    # julgada.
    iniciais = motor.de_dado(posicao).lances

    def lances_ate(quantos: int) -> list[str]:
        return [l["lance"] for l in fita[:quantos]]

    def medir_ate(quantos: int) -> dict[str, float]:
        return feitos_quatro.medir(motor, iniciais, lances_ate(quantos), jogador=jogador)

    def predicados_ate(quantos: int) -> dict[str, Any]:
        return feitos_quatro.responder_predicados(motor, iniciais, lances_ate(quantos))

    def terminou_ate(quantos: int) -> bool:
        estado = motor.de_dado(posicao)
        for lance in lances_ate(quantos):
            estado = motor.aplicar(estado, lance)
        return motor.veredito(estado).acabou

    def grade_ate(quantos: int) -> list[list[int]]:
        return feitos_quatro.grade(motor, iniciais, lances_ate(quantos))

    return medir_ate, predicados_ate, terminou_ate, grade_ate


def _medidor_do_xadrez(
    posicao: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int,
):
    """Devolve a função `medir_ate` do xadrez (spec 012, T069).

    A posição inicial é um **FEN com a vez da pessoa**, mais as peças marcadas
    e os parâmetros do tipo (`contracts/desafio-xadrez.md` §1). A modalidade
    vem DELA, e não de `co_modalidade`: no xadrez a posição publicada já a
    carrega, e o juiz não escreve o nome de modalidade nenhuma.

    ⚠️ **A fita é reproduzida UMA vez, pelo executável, e os prefixos são
    medidos sobre os fatos guardados.** O `julgar` pede `medir_ate` para cada
    prefixo; reproduzir cada um do começo custaria um processo conversando
    lance a lance, ao quadrado. Os fatos de um lance não mudam com o que vem
    depois dele, então medir o prefixo dos passos é medir o prefixo da fita.

    ⚠️ **Fita torta é dado inválido.** Um lance ilegal ou depois do fim é
    recusado pelo motor (`ValueError`); a reprodução falhada é guardada e
    relançada a cada pergunta, e o `julgar` a lê como `dado_invalido` na
    primeira. E o `jogador` de cada lance tem de alternar a partir de quem o
    desafio é: no xadrez não há lance extra, e uma fita que diz o contrário
    não é a gravação de uma partida.
    """
    reproducao: dict[str, Any] = {}

    def passos() -> list[dict[str, Any]]:
        # A reprodução só acontece na primeira pergunta, e o resultado (ou o
        # erro) fica guardado para as seguintes.
        if not reproducao:
            try:
                for indice, lance in enumerate(fita):
                    esperado = jogador if indice % 2 == 0 else -jogador
                    if lance["jogador"] != esperado:
                        raise ValueError(
                            f"o lance {indice + 1} da fita é do jogador "
                            f"{lance['jogador']:+d}, e no xadrez a vez alterna: "
                            f"era a vez do {esperado:+d}"
                        )
                reproducao["passos"] = feitos_xadrez.reproduzir(
                    posicao, [lance["lance"] for lance in fita]
                )
            except (ValueError, KeyError) as erro:
                reproducao["erro"] = erro
        if "erro" in reproducao:
            raise reproducao["erro"]
        return reproducao["passos"]

    def medir_ate(quantos: int) -> dict[str, float]:
        return feitos_xadrez.medir(posicao, passos()[:quantos])

    return medir_ate


def _medidor_do_gamao(
    posicao: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int,
    nu_semente: int | None,
    co_modalidade: str | None,
):
    """Devolve a função `medir_ate` do gamão (spec 014, T049).

    A posição inicial é o texto canônico com a vez da pessoa, mais as marcadas do
    `gamao_escapar` (`contracts/desafio-gamao.md` §1). ⚠️ **O gamão precisa da
    semente dos dados do dia** (`nu_semente`, a coluna do desafio): a vez `i` usa a
    rolada `i`, e é contra ela que se confere se a jogada da fita vale. Sem a
    semente, o desafio não se julga, e isso é defeito de quem chama.

    Como no xadrez: a fita é reproduzida UMA vez pelo executável, os prefixos são
    medidos sobre os passos guardados, uma fita torta (a jogada que não vale com
    os dados, a vez depois do fim) é dado inválido, e o `jogador` de cada vez tem
    de alternar a partir de quem o desafio é.

    Raises:
        ValueError: sem `nu_semente` (antes de qualquer vez).
    """
    if nu_semente is None:
        raise ValueError(
            "o juiz do gamão precisa da semente dos dados do dia (`nu_semente`)"
        )
    reproducao: dict[str, Any] = {}

    def passos() -> list[dict[str, Any]]:
        if not reproducao:
            try:
                for indice, lance in enumerate(fita):
                    esperado = jogador if indice % 2 == 0 else -jogador
                    if lance["jogador"] != esperado:
                        raise ValueError(
                            f"a vez {indice + 1} da fita é do jogador "
                            f"{lance['jogador']:+d}, e no gamão a vez alterna: "
                            f"era a vez do {esperado:+d}"
                        )
                reproducao["passos"] = feitos_gamao.reproduzir(
                    posicao,
                    [lance["lance"] for lance in fita],
                    nu_semente=nu_semente,
                    co_modalidade=co_modalidade,
                )
            except (ValueError, KeyError) as erro:
                reproducao["erro"] = erro
        if "erro" in reproducao:
            raise reproducao["erro"]
        return reproducao["passos"]

    def medir_ate(quantos: int) -> dict[str, float]:
        return feitos_gamao.medir(posicao, passos()[:quantos])

    return medir_ate


def julgar_desafio(
    *,
    co_jogo: str,
    js_posicao_inicial: Mapping[str, Any],
    js_chegada: Mapping[str, Any],
    fita: Sequence[Mapping[str, Any]],
    jogador: int = 1,
    co_modalidade: str = "brasileira",
    predicados: Mapping[str, Any] | None = None,
    nu_semente: int | None = None,
) -> Julgamento:
    """Julga uma tentativa: reproduz a fita e responde se o objetivo caiu.

    Args:
        co_jogo: `pontinhos`, `damas`, `quatro`, `xadrez` ou `gamao`.
        js_posicao_inicial: a posição de onde a fita parte.
        js_chegada: a linha de chegada, no formato de `desafio.tb001_desafio`.
        fita: os lances, no vocabulário do log.
        jogador: de quem e o desafio. `+1` por padrão — o desafio e sempre de
            quem esta jogando, e o `-1` existe para os casos de damas em que a
            posição inicial põe a pessoa com as pretas.
        co_modalidade: para as damas e o Quatro em Linha. ⚠️ O padrão
            `brasileira` é das damas; o Quatro exige que quem chama a passe
            (o juiz não escreve o nome de modalidade nenhuma do Quatro). O
            xadrez não o lê: a modalidade vem da posição publicada.
        predicados: as respostas dos predicados, quando a chegada os consulta.
        nu_semente: a semente dos dados do dia. ⚠️ Só o gamão a lê, e sem ela o
            gamão recusa julgar (`ValueError`): a jogada só vale com os dados.

    Returns:
        O [Julgamento], com veredito, feitos e o lance em que o objetivo caiu.

    ⚠️ **A validação da chegada acontece aqui, uma vez.** Se `js_chegada` estiver
    malformada, sobe `ChegadaInvalida` — e isso e defeito do desafio, nao da
    tentativa de quem jogou.
    """
    chegada = LinhaDeChegada.de_dado(js_chegada)

    # As respostas de predicado que mudam a cada lance; só o Quatro tem hoje.
    predicados_ate = None
    # "A partida acabou neste prefixo?"; só o Quatro responde hoje (ver o
    # `julgar`: as damas e o Pontinhos ficam com a regra de sempre).
    terminou_ate = None
    # O tabuleiro do prefixo, para a cláusula `figura`; só o Quatro o entrega.
    # ⚠️ Sem ele, chegada com `figura` é recusada (`ChegadaInvalida`).
    grade_ate = None
    if co_jogo == "pontinhos":
        medir_ate = _medidor_do_pontinhos(js_posicao_inicial, fita, jogador)
    elif co_jogo == "damas":
        medir_ate = _medidor_das_damas(
            js_posicao_inicial, fita, jogador, co_modalidade
        )
    elif co_jogo == "quatro":
        medir_ate, predicados_ate, terminou_ate, grade_ate = _medidor_do_quatro(
            js_posicao_inicial, fita, jogador, co_modalidade
        )
    elif co_jogo == "xadrez":
        # ⚠️ Sem `terminou_ate`: nenhum dos onze tipos do xadrez se cumpre
        # num lance do adversário (os de "N lances" fecham no N-ésimo lance da
        # pessoa; a vitória é sempre num lance dela), então o fim que cai no
        # lance dele (o mate na pessoa, o afogamento, a repetição) não muda
        # veredito nenhum, e a regra de sempre basta.
        medir_ate = _medidor_do_xadrez(js_posicao_inicial, fita, jogador)
    elif co_jogo == "gamao":
        # ⚠️ Sem `terminou_ate`, como no xadrez: os cinco tipos se cumprem numa
        # vez da PESSOA (as medidas só andam nas vezes dela), então o fim que cai
        # na vez do adversário (ele tirou as 15) não muda veredito nenhum: a fita
        # acaba ali, e o que não caiu antes "não deu" (RF-GAM-240). ⚠️ O padrão
        # `brasileira` de `co_modalidade` é das damas: o gamão usa a modalidade
        # que a posição traz, ou a que quem chama passa.
        medir_ate = _medidor_do_gamao(
            js_posicao_inicial,
            fita,
            jogador,
            nu_semente,
            None if co_modalidade == "brasileira" else co_modalidade,
        )
    else:
        raise JogoDesconhecido(
            f"nao ha medidor para o jogo {co_jogo!r}. ⚠️ Jogo novo entra com "
            "medidor e com vetores de verificação, ou nao e publicável."
        )

    return julgar(
        chegada=chegada,
        fita=fita,
        jogador=jogador,
        medir_ate=medir_ate,
        predicados=predicados,
        predicados_ate=predicados_ate,
        terminou_ate=terminou_ate,
        grade_ate=grade_ate,
    )
