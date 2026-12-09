"""A POSICAO DESENHADA — o SVG que o painel mostra (RF-DES-012b, T039).

═══════════════════════════════════════════════════════════════════════════
POR QUE ISTO EXISTE, E NAO UM `<pre>` COM O JSON
═══════════════════════════════════════════════════════════════════════════

RF-DES-012b pede *"a posicao **desenhada**"*, e a palavra e deliberada: o dono
precisa decidir, olhando, se aquele desafio e bom. Uma FEN
(`W:W18,24,27:B12,16,K22`) e legivel por quem escreveu o motor e por mais
ninguem — e curadoria feita as cegas e curadoria que aprova tudo.

═══════════════════════════════════════════════════════════════════════════
⚠️ ISTO E DESENHO, NAO JULGAMENTO — E A DISTINCAO IMPORTA
═══════════════════════════════════════════════════════════════════════════

Este modulo le o JSON **cru** e nao importa motor nenhum. Duas razoes, e as duas
sao praticas:

  1. **A imagem da API nao tem o laboratorio instalado.** `Dockerfile` instala
     `requirements_api.txt`; e o `Dockerfile.job` que instala o runtime de
     inferencia. Um `from motores.pontinhos...` aqui derrubaria a API inteira no
     import — e a pagina que quebraria seria o `/health`, nao o painel.
  2. **Desenhar nao e conferir.** Quem confere que a posicao e alcancavel, que a
     vez bate e que o placar fecha e `job/posicao_inicial.conferir()`, na
     **geracao**, com o motor de verdade. Se aquilo passou, o JSON e confiavel; se
     nao passou, o candidato nem chegou ao banco.

⛔ **Nao acrescente regra de jogo aqui.** No dia em que este desenho precisar
decidir se um lance e legal, a peca certa e o arbitro — e o desenho passa a
receber o resultado pronto, nao a recalcula-lo.

⚠️ **Esse dia chegou com o Quatro em Linha (27/10/2026).** A posicao dele e uma
lista de colunas, e onde a peca pousa e regra (a gravidade): quem monta o
tabuleiro e o arbitro (`MotorQuatro`). E o realce do feito no quadro-chave
(T154) pergunta ao juiz onde esta a figura (`encontrar_figura`) e ao arbitro
qual e a linha vencedora. Os dois so usam a biblioteca padrao, e o import fica
DENTRO da funcao: uma falha vira o aviso desenhado, e nao derruba o modulo.

═══════════════════════════════════════════════════════════════════════════
AS CORES SAO AS DO APLICATIVO, E ISSO NAO E ENFEITE
═══════════════════════════════════════════════════════════════════════════

`jogador 1 = AZUL` e `jogador 2 = VERMELHO`, sempre, em todos os jogos da Arena
(regra canonica do `CLAUDE.md` do aplicativo). O dono olha esta tela e as telas
do jogo no mesmo dia; se as cores se invertessem aqui, ele leria o desafio ao
contrario do que os jogadores vao ver.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from html import escape
from typing import Any, Callable, Mapping, Optional, Sequence

# ── A paleta, espelhada de `lib/core/tema/app_colors.dart` ───────────────────
AZUL_J1 = "#2A6F8E"
AZUL_J1_CLARO = "#BFD9E4"
VERMELHO_J2 = "#C84B31"
VERMELHO_J2_CLARO = "#F0CDC2"
PAPEL = "#F2EDE4"
PAPEL_2 = "#E9E1D2"
MADEIRA = "#8A5A33"
MADEIRA_ESC = "#5E3D22"
TINTA = "#2B2218"
TINTA_SUAVE = "#6E6052"
OURO = "#D9A441"
CREME = "#FBF8F1"

#: Lado do tabuleiro de damas, em casas. As quatro modalidades que o aplicativo
#: tem jogam em 8x8; a internacional (10x10) entraria aqui **com o numero vindo
#: do dado**, e nao com um `if` por modalidade.
LADO_DAMAS = 8

#: Quantas casas jogaveis ha por fileira — metade, porque so as escuras contam.
CASAS_POR_FILEIRA = LADO_DAMAS // 2


def _cor_do_jogador(jogador: int) -> str:
    """A cor canonica: `+1` azul, `-1` vermelho."""
    return AZUL_J1 if jogador == 1 else VERMELHO_J2


def _cor_clara_do_jogador(jogador: int) -> str:
    """O preenchimento de caixa fechada, na versao suave da cor do dono."""
    return AZUL_J1_CLARO if jogador == 1 else VERMELHO_J2_CLARO


# ═══════════════════════════════════════════════════════════════════════════
# Pontinhos
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ OS ROTULOS SAO COORDENADAS DA MATRIZ, E NAO INDICES DE CAIXA.
#
# O motor guarda o tabuleiro numa matriz `(2*H+1) x (2*W+1)`, e o rotulo carrega
# a posicao **nela**:
#
#     H_r_c  →  r PAR,   c IMPAR  →  traco horizontal, ligando (r, c-1) a (r, c+1)
#     V_r_c  →  r IMPAR, c PAR    →  traco vertical,   ligando (r-1, c) a (r+1, c)
#
# Confundir isso com "linha e coluna da caixa" e o erro natural de quem le o
# rotulo pela primeira vez, e ele produz um desenho plausivel e errado — que e o
# pior tipo.

#: O tamanho de cada variante do Pontinhos, em CAIXAS: `(linhas, colunas)`.
#:
#: ⚠️ **E copia da tabela `TAMANHOS` do motor do laboratorio**
#: (`espelho_laboratorio/jogos/jogo_pontinhos/motor/tabuleiro_pontinhos.py`),
#: e `test_painel_gestao.py` confere as duas. Copia, e nao `import`, porque o
#: modulo do motor importa numpy, e a imagem da API nao o instala.
#:
#: ⛔ **Ate 02/10/2026 o tamanho era DEDUZIDO dos tracos ja marcados** (o maior
#: indice usado). Numa posicao em que nenhum traco da ultima fileira estava
#: marcado, o painel desenhava o 4x3 como 3x3, sem erro nenhum; o dono viu
#: *"esta faltando 1 fileira de caixas"*. A deducao continua como piso: variante
#: desconhecida nunca sai menor do que os tracos que ela usa.
TAMANHOS_DO_PONTINHOS: dict[str, tuple[int, int]] = {
    "pequeno": (4, 3),  # retrato: 4 linhas de caixas, 3 colunas
    "medio": (5, 4),
    "grande": (7, 5),
}


def _coordenadas_do_traco(rotulo: str) -> tuple[int, int, int, int]:
    """As duas pontas de um traco, em coordenadas de **ponto** (x, y).

    Args:
        rotulo: `H_r_c` ou `V_r_c`, nas coordenadas da matriz do motor.

    Returns:
        `(x1, y1, x2, y2)` — cada valor e um indice de ponto, e nao um pixel.

    Raises:
        ValueError: rotulo que nao segue a forma.
    """
    tipo, r_txt, c_txt = rotulo.split("_")
    r, c = int(r_txt), int(c_txt)
    if tipo == "H":
        # Horizontal: mesma fileira de pontos, colunas vizinhas.
        return (c - 1) // 2, r // 2, (c + 1) // 2, r // 2
    if tipo == "V":
        # Vertical: mesma coluna de pontos, fileiras vizinhas.
        return c // 2, (r - 1) // 2, c // 2, (r + 1) // 2
    raise ValueError(f"rotulo de traco desconhecido: {rotulo!r}")


def _caixas_vizinhas(rotulo: str) -> list[tuple[int, int]]:
    """As caixas (coluna, linha) que aquele traco ajuda a fechar.

    Uma caixa da matriz mora em `(r impar, c impar)`; na tela ela e a celula cujo
    canto superior esquerdo e o ponto `((c-1)/2, (r-1)/2)`.
    """
    tipo, r_txt, c_txt = rotulo.split("_")
    r, c = int(r_txt), int(c_txt)
    if tipo == "H":
        # A caixa de cima e a de baixo compartilham este traco horizontal.
        return [((c - 1) // 2, (r - 2) // 2), ((c - 1) // 2, r // 2)]
    # A caixa da esquerda e a da direita compartilham este traco vertical.
    return [((c - 2) // 2, (r - 1) // 2), (c // 2, (r - 1) // 2)]


def _lados_da_caixa(cx: int, cy: int) -> list[str]:
    """Os quatro rotulos que fecham a caixa `(cx, cy)`.

    A volta pela matriz: a caixa esta em `(2*cy+1, 2*cx+1)`, e os lados sao os
    vizinhos ortogonais dela.
    """
    r, c = 2 * cy + 1, 2 * cx + 1
    return [
        f"H_{r - 1}_{c}",  # topo
        f"H_{r + 1}_{c}",  # base
        f"V_{r}_{c - 1}",  # esquerda
        f"V_{r}_{c + 1}",  # direita
    ]


def _donos_das_caixas(
    lances: list[Mapping[str, Any]],
) -> dict[tuple[int, int], int]:
    """Quem fechou cada caixa, reproduzindo a sequencia na ordem.

    ⚠️ **O dono e quem colocou o QUARTO lado**, e por isso a ordem importa: a
    mesma coleçao de tracos, marcada noutra ordem, daria outro dono para a mesma
    caixa. E a razao de o Pontinhos guardar sequencia, e nao matriz.
    """
    marcados: set[str] = set()
    donos: dict[tuple[int, int], int] = {}
    for lance in lances:
        rotulo = lance.get("lance")
        jogador = lance.get("jogador", 1)
        if not isinstance(rotulo, str):
            continue
        marcados.add(rotulo)
        for caixa in _caixas_vizinhas(rotulo):
            if caixa in donos:
                continue
            lados = _lados_da_caixa(*caixa)
            # Uma caixa fora do tabuleiro tem lados que nunca serao marcados —
            # ela simplesmente nao fecha, e nao precisa de checagem de borda.
            if all(lado in marcados for lado in lados):
                donos[caixa] = jogador
    return donos


def pontinhos(
    posicao: Mapping[str, Any],
    *,
    lado_px: int = 46,
    numerar: bool = False,
    destaque: str | None = None,
    co_variante: str | None = None,
) -> str:
    """Desenha a posicao de Pontinhos: pontos, tracos e caixas ja fechadas.

    Args:
        posicao: o `js_posicao_inicial` do formato `sequencia_lances`.
        lado_px: quanto vale um passo entre dois pontos, em pixels.
        co_variante: o tamanho do tabuleiro (`pequeno`, ...), a coluna
            `co_variante` do desafio. E ela que diz quantas caixas ha.
        numerar: escreve o **rotulo de cada traco livre** (`V_3_4`, `H_0_1`)
            sobre a grade. ⚠️ **E o que torna a fita do gabarito legivel**: sem
            isso, `V_3_4` no JSON e uma linha de texto que nao aponta para lugar
            nenhum do desenho. Fica so nos tracos **livres**, porque o traco ja
            marcado esta desenhado — e um rotulo por cima dele viraria sujeira
            sobre a unica coisa que importa.
        destaque: o rotulo do traco que acabou de ser jogado, contornado em
            ouro.

    Returns:
        Um `<svg>` pronto para ir no HTML.

    ⚠️ O tamanho sai da **variante** (`TAMANHOS_DO_PONTINHOS`). Os tracos
    marcados entram so como piso, para variante desconhecida: deduzir o tamanho
    deles cortava a ultima fileira sempre que nenhum traco dela estava marcado.
    """
    lances = [l for l in (posicao.get("lances") or []) if isinstance(l, Mapping)]
    rotulos = [l.get("lance") for l in lances if isinstance(l.get("lance"), str)]
    if not rotulos and co_variante not in TAMANHOS_DO_PONTINHOS:
        # Sem tracos e sem variante conhecida nao ha de onde tirar o tamanho.
        return _svg_vazio("posicao sem lances (tabuleiro limpo)")

    # O maior x e o maior y usados por qualquer ponta de traco: o PISO.
    # (`default=0` cobre o tabuleiro limpo de variante conhecida.)
    pontas = [_coordenadas_do_traco(r) for r in rotulos]
    max_x = max((max(p[0], p[2]) for p in pontas), default=0)
    max_y = max((max(p[1], p[3]) for p in pontas), default=0)
    # O tamanho declarado pela variante. Em indices de PONTO, o tabuleiro de
    # `linhas x colunas` caixas vai de 0 a `colunas` no x e de 0 a `linhas` no y
    # (ha um ponto a mais que caixas em cada direcao).
    if co_variante in TAMANHOS_DO_PONTINHOS:
        linhas, colunas = TAMANHOS_DO_PONTINHOS[co_variante]
        max_x = max(max_x, colunas)
        max_y = max(max_y, linhas)

    margem = 14
    largura = max_x * lado_px + 2 * margem
    altura = max_y * lado_px + 2 * margem

    def px(indice: int) -> int:
        """Indice de ponto → pixel, ja com a margem."""
        return margem + indice * lado_px

    partes: list[str] = [
        f'<svg viewBox="0 0 {largura} {altura}" width="{largura}" '
        f'height="{altura}" role="img" '
        f'aria-label="Posicao inicial do desafio de Pontinhos">',
        f'<rect width="{largura}" height="{altura}" fill="{PAPEL}" rx="8"/>',
    ]

    # 1) As caixas fechadas, por baixo de tudo — elas sao fundo, nao contorno.
    for (cx, cy), dono in _donos_das_caixas(lances).items():
        partes.append(
            f'<rect x="{px(cx)}" y="{px(cy)}" width="{lado_px}" '
            f'height="{lado_px}" fill="{_cor_clara_do_jogador(dono)}"/>'
        )

    # 2) Os tracos marcados, na cor de quem os marcou.
    for lance in lances:
        rotulo = lance.get("lance")
        if not isinstance(rotulo, str):
            continue
        x1, y1, x2, y2 = _coordenadas_do_traco(rotulo)
        partes.append(
            f'<line x1="{px(x1)}" y1="{px(y1)}" x2="{px(x2)}" y2="{px(y2)}" '
            f'stroke="{_cor_do_jogador(lance.get("jogador", 1))}" '
            f'stroke-width="5" stroke-linecap="round"/>'
        )

    # 3) O traco que acabou de ser jogado, contornado em ouro.
    if destaque:
        try:
            hx1, hy1, hx2, hy2 = _coordenadas_do_traco(destaque)
        except (ValueError, IndexError):
            pass  # rotulo torto nao derruba o desenho inteiro
        else:
            partes.append(
                f'<line x1="{px(hx1)}" y1="{px(hy1)}" x2="{px(hx2)}" '
                f'y2="{px(hy2)}" stroke="{OURO}" stroke-width="9" '
                f'stroke-linecap="round" opacity="0.55"/>'
            )

    # 4) Os rotulos dos tracos LIVRES, quando pedidos.
    #
    # ⚠️ **So os livres.** O desenho ja mostra quem marcou os outros; escrever o
    # nome por cima competiria com a informacao que interessa.
    if numerar:
        marcados = set(rotulos)
        # ── ⛔ OS ROTULOS SAIEM DA ARESTA, E NAO DA GRADE DE PONTOS ──────────
        #
        # ⚠️ **`H_r_c` usa as coordenadas da MATRIZ do motor, e nao as do ponto.**
        # Numa horizontal, `r` e par e `c` e impar; numa vertical, o contrario.
        # A aresta horizontal que liga o ponto `(ix, iy)` ao `(ix+1, iy)` chama-se
        # `H_{2*iy}_{2*ix+1}`.
        #
        # ⛔ **Ate 11/09/2026 este laco varria a grade de PONTOS** e montava
        # `H_{iy}_{ix}` — nomes que em metade dos casos nao existem, e que o
        # conversor mapeia para a **mesma** aresta de um nome valido: `H_0_1` e
        # `H_0_2` dao os dois `(0,0)-(1,0)`. O resultado era o texto de dois
        # rotulos impresso um sobre o outro, e foi o que o dono viu: *"o
        # identificador das arestas no SVG esta se sobrepondo"*.
        for iy in range(max_y + 1):
            for ix in range(max_x + 1):
                arestas = []
                if ix < max_x:  # horizontal para a direita
                    arestas.append(f"H_{2 * iy}_{2 * ix + 1}")
                if iy < max_y:  # vertical para baixo
                    arestas.append(f"V_{2 * iy + 1}_{2 * ix}")
                for rotulo in arestas:
                    if rotulo in marcados:
                        continue
                    rx1, ry1, rx2, ry2 = _coordenadas_do_traco(rotulo)
                    # ⚠️ **O rotulo da vertical vai DE PE.** Deitado, ele
                    # tem a largura de uma casa inteira e encosta no rotulo da
                    # horizontal vizinha — o dono relatou exatamente isso:
                    # *"os nomes das arestas estao ficando sobrepostas e fica
                    # dificil pra mim identificar"*. Girado 90 graus, ele ocupa
                    # a direcao em que ha espaco sobrando, que e a mesma direcao
                    # do traco que ele nomeia.
                    cx = (px(rx1) + px(rx2)) / 2
                    cy = (px(ry1) + px(ry2)) / 2
                    if rotulo.startswith("V"):
                        giro = f' transform="rotate(-90 {cx:.0f} {cy:.0f})"'
                    else:
                        giro = ""
                    partes.append(
                        f'<text x="{cx:.0f}" y="{cy + 3:.0f}"{giro} '
                        f'text-anchor="middle" font-size="9" '
                        f'fill="{TINTA_SUAVE}" opacity="0.8">{rotulo}</text>'
                    )

    # 5) Os pontos, por cima — eles sao a grade, e precisam ficar visiveis.
    for iy in range(max_y + 1):
        for ix in range(max_x + 1):
            partes.append(
                f'<circle cx="{px(ix)}" cy="{px(iy)}" r="3.5" fill="{MADEIRA_ESC}"/>'
            )

    partes.append("</svg>")
    return "".join(partes)


# ═══════════════════════════════════════════════════════════════════════════
# Damas
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ A NUMERACAO DAS CASAS E A DO MOTOR, E ELA ESTA ESCRITA UMA VEZ SO LA.
#
# `espelho_laboratorio/.../tabuleiro_damas.py` diz: linha 0 e o topo (onde as
# PRETAS comecam), casa escura e a que tem `(linha + coluna) impar`, e o numero
# de 1 a 32 anda da esquerda para a direita, de cima para baixo.
#
# ⛔ Reescrever essa aritmetica em Dart ou em SQL seria criar uma segunda
# numeracao; **aqui** ela e reescrita porque o desenho nao pode importar o motor
# (ver o topo do modulo), e por isso ela vem com o teste que a prende: um
# tabuleiro inicial desenhado com as casas trocadas poe as pretas embaixo, e a
# unica coisa que denuncia isso e alguem olhar.


def _linha_coluna(casa: int) -> tuple[int, int]:
    """Numero da casa (1..32) → `(linha, coluna)` do tabuleiro 8x8.

    Raises:
        ValueError: casa fora do intervalo.
    """
    if not 1 <= casa <= LADO_DAMAS * CASAS_POR_FILEIRA:
        raise ValueError(f"casa fora do tabuleiro: {casa}")
    indice = casa - 1
    linha = indice // CASAS_POR_FILEIRA
    posicao_na_linha = indice % CASAS_POR_FILEIRA
    # Numa linha PAR a primeira casa escura esta na coluna 1; numa IMPAR, na 0.
    deslocamento = 1 if linha % 2 == 0 else 0
    return linha, posicao_na_linha * 2 + deslocamento


def _ler_fen(fen: str) -> tuple[str, dict[int, tuple[str, bool]]]:
    """Le a FEN de damas: a vez e o conteudo de cada casa ocupada.

    Args:
        fen: por exemplo `W:W18,24,K27:B12,16,K22`.

    Returns:
        `(vez, {casa: (cor, e_dama)})`, com `cor` em `'W'`/`'B'`.

    ⚠️ **As duas ordens sao aceitas** (`:W...:B...` e `:B...:W...`), como no
    motor: o prefixo de cada bloco diz de quem ele e, e confiar na posicao seria
    inventar uma regra que o motor nao tem.
    """
    partes = [p for p in fen.split(":") if p]
    if not partes:
        return "W", {}
    vez = partes[0].strip().upper()[:1] or "W"
    ocupadas: dict[int, tuple[str, bool]] = {}
    for bloco in partes[1:]:
        bloco = bloco.strip()
        if not bloco:
            continue
        cor, resto = bloco[0].upper(), bloco[1:]
        for item in resto.split(","):
            item = item.strip().upper()
            if not item:
                continue
            e_dama = item.startswith("K")
            numero = item[1:] if e_dama else item
            if numero.isdigit():
                ocupadas[int(numero)] = (cor, e_dama)
    return vez, ocupadas


def casas_do_lance(notacao: str) -> tuple[int, ...]:
    """As casas citadas por um lance de damas.

    `24-19` da `(24, 19)`; `21x30x23` da `(21, 30, 23)` — origem, casas
    intermediarias e destino.

    ⚠️ **Isto nao interpreta o lance**, so le os numeros que ele nomeia: serve
    para **acender** o caminho no desenho, e nao para saber o que aconteceu. Quem
    sabe o que aconteceu e o motor, e e por isso que a posicao resultante vem
    gravada em vez de ser recalculada aqui.
    """
    numeros: list[int] = []
    for pedaco in notacao.replace("x", "-").split("-"):
        pedaco = pedaco.strip().upper().lstrip("K")
        if pedaco.isdigit():
            numeros.append(int(pedaco))
    return tuple(numeros)


def _centro_da_casa(casa: int, *, margem: int, lado_px: int) -> tuple[float, float]:
    """O pixel do centro de uma casa jogavel (1..32)."""
    linha, coluna = _linha_coluna(casa)
    return (
        margem + coluna * lado_px + lado_px / 2,
        margem + linha * lado_px + lado_px / 2,
    )


def capturadas_no_lance(fen_antes: str, fen_depois: str) -> list[int]:
    """As casas das pecas que o lance comeu, pela DIFERENCA entre as duas FENs.

    Args:
        fen_antes: a posicao antes do lance (a vez e de quem joga).
        fen_depois: a posicao depois dele.

    Returns:
        As casas do adversario de quem jogou que estavam ocupadas antes e vazias
        depois, em ordem crescente.

    ⚠️ **Isto nao e regra de damas, e por isso pode morar aqui.** Quem decidiu o
    que foi comido foi o motor, quando gravou a FEN de depois; este codigo so
    compara duas fotografias. ⛔ Calcular a captura a partir do lance seria a
    segunda implementacao das regras que o topo deste modulo proibe.
    """
    vez, antes = _ler_fen(fen_antes)
    _, depois = _ler_fen(fen_depois)
    return sorted(
        casa for casa, (cor, _) in antes.items() if cor != vez and casa not in depois
    )


def ordem_das_capturas(
    trajeto: Sequence[int], condenadas: Sequence[int]
) -> dict[int, Optional[int]]:
    """Em que ordem cada peca condenada foi comida, seguindo o trajeto.

    Args:
        trajeto: as casas do lance, na ordem (`26x19x12x3` → `26, 19, 12, 3`).
        condenadas: as casas comidas (`capturadas_no_lance`).

    Returns:
        `{casa: ordem}`, com a ordem comecando em 1. ⚠️ **`None` quando a peca
        nao esta em nenhum trecho do trajeto** — o que acontece se a notacao so
        trouxer origem e destino de uma captura multipla. A peca continua
        marcada como condenada; so o numero fica de fora, em vez de inventado.

    ⚠️ E so geometria: a peca comida no trecho `a → b` esta na mesma diagonal,
    estritamente entre as duas casas. E o numero que o app desenha sobre a
    condenada (`TabuleiroDamasWidget.condenadas`), para quem le saber por onde
    a peca passou.
    """
    ordem: dict[int, Optional[int]] = {casa: None for casa in condenadas}
    proxima = 1
    for origem, destino in zip(trajeto, trajeto[1:]):
        try:
            l1, c1 = _linha_coluna(origem)
            l2, c2 = _linha_coluna(destino)
        except ValueError:
            continue
        dl, dc = l2 - l1, c2 - c1
        # So trecho em diagonal tem "casas entre": |dl| == |dc|.
        if dl == 0 or abs(dl) != abs(dc):
            continue
        passo_l, passo_c = dl // abs(dl), dc // abs(dc)
        for k in range(1, abs(dl)):
            l, c = l1 + k * passo_l, c1 + k * passo_c
            for casa in condenadas:
                if ordem[casa] is None and _linha_coluna(casa) == (l, c):
                    ordem[casa] = proxima
                    proxima += 1
    return ordem


def damas(
    posicao: Mapping[str, Any],
    *,
    lado_px: int = 30,
    numerar: bool = False,
    destaque: Sequence[int] = (),
    trajeto: Sequence[int] = (),
    condenadas: Mapping[int, Optional[int]] | None = None,
) -> str:
    """Desenha a posicao de damas a partir da FEN.

    Args:
        posicao: o `js_posicao_inicial` do formato `fen`.
        lado_px: o lado de uma casa, em pixels.
        numerar: escreve o numero de 1 a 32 nas casas jogaveis. ⚠️ **Sem isso a
            notacao do gabarito nao se liga ao desenho** — `21x30x23` so quer
            dizer alguma coisa para quem ja tem a numeracao na cabeca, e a
            curadoria e feita exatamente por quem ainda nao tem.
        destaque: casas a acender (as do lance recem-jogado).
        trajeto: as casas do lance que VAI ser jogado, na ordem. Desenha o
            caminho tracejado, um anel na peca que sai e um fantasma tracejado
            onde ela pousa — o mesmo vocabulario do replay e do "voltar
            jogada" no app (pedido do dono, 02/10/2026). ⚠️ A posicao
            desenhada e a de ANTES do lance: e nela que o trajeto faz sentido.
        condenadas: `{casa: ordem}` das pecas que o lance come
            (`capturadas_no_lance` + `ordem_das_capturas`). Ganham um × e o
            numero da ordem; `None` = sem numero.

    Returns:
        Um `<svg>` pronto para ir no HTML.

    ⚠️ **As BRANCAS sao o jogador 1 (azul) e as PRETAS o jogador 2 (vermelho)** —
    e a mesma traducao que `EstadoDamas.vez_de` faz para o log. Desenhar as pecas
    em branco e preto de verdade seria mais literal e menos util: o dono lê o
    quadro do dia e a tela do jogo nas cores dos jogadores, nao nas das pedras.
    """
    fen = posicao.get("fen")
    if not isinstance(fen, str) or not fen:
        return _svg_vazio("posicao sem FEN")

    vez, ocupadas = _ler_fen(fen)
    margem = 10
    tamanho = LADO_DAMAS * lado_px + 2 * margem

    partes: list[str] = [
        f'<svg viewBox="0 0 {tamanho} {tamanho}" width="{tamanho}" '
        f'height="{tamanho}" role="img" '
        f'aria-label="Posicao inicial do desafio de damas, vez das '
        f'{"brancas" if vez == "W" else "pretas"}">',
        f'<rect width="{tamanho}" height="{tamanho}" fill="{MADEIRA}" rx="6"/>',
    ]

    # 1) O xadrezado. Casa escura e `(linha + coluna) impar` — a mesma conta do
    #    motor, e e ela que poe a casa jogavel no canto inferior esquerdo.
    for linha in range(LADO_DAMAS):
        for coluna in range(LADO_DAMAS):
            escura = (linha + coluna) % 2 == 1
            partes.append(
                f'<rect x="{margem + coluna * lado_px}" '
                f'y="{margem + linha * lado_px}" '
                f'width="{lado_px}" height="{lado_px}" '
                f'fill="{PAPEL_2 if escura else PAPEL}"/>'
            )

    # 2) As casas do lance recem-jogado, acesas por baixo das pecas.
    for casa in destaque:
        try:
            linha, coluna = _linha_coluna(casa)
        except ValueError:
            continue
        partes.append(
            f'<rect x="{margem + coluna * lado_px}" '
            f'y="{margem + linha * lado_px}" width="{lado_px}" '
            f'height="{lado_px}" fill="{OURO}" opacity="0.38"/>'
        )

    # 3) O numero da casa, quando pedido — pequeno, no canto superior esquerdo,
    #    e so nas casas JOGAVEIS (as claras nao tem numero no jogo).
    if numerar:
        for casa in range(1, LADO_DAMAS * CASAS_POR_FILEIRA + 1):
            try:
                linha, coluna = _linha_coluna(casa)
            except ValueError:
                continue
            partes.append(
                f'<text x="{margem + coluna * lado_px + 3}" '
                f'y="{margem + linha * lado_px + 10}" font-size="8" '
                f'fill="{TINTA_SUAVE}" opacity="0.85">{casa}</text>'
            )

    # 4) As pecas.
    raio = lado_px * 0.36
    for casa, (cor, e_dama) in sorted(ocupadas.items()):
        try:
            linha, coluna = _linha_coluna(casa)
        except ValueError:
            # FEN com casa impossivel: nao desenha aquela peca, e nao derruba a
            # pagina inteira por causa de um dado torto — o painel existe
            # justamente para o dono ver o que esta torto.
            continue
        cx = margem + coluna * lado_px + lado_px / 2
        cy = margem + linha * lado_px + lado_px / 2
        preenchimento = AZUL_J1 if cor == "W" else VERMELHO_J2
        partes.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio:.1f}" '
            f'fill="{preenchimento}" stroke="{MADEIRA_ESC}" stroke-width="1"/>'
        )
        if e_dama:
            # A coroa: um anel dourado por dentro. E o mesmo sinal que o
            # aplicativo usa, e nao uma letra "K" — letra some no tamanho em que
            # este tabuleiro e desenhado.
            partes.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio * 0.5:.1f}" '
                f'fill="none" stroke="{OURO}" stroke-width="2.5"/>'
            )

    # 5) As CONDENADAS: um × sobre a peca e, quando se sabe, a ordem da captura.
    #    ⚠️ O × vai por cima das pecas e por baixo do trajeto, para o caminho
    #    continuar legivel quando passa ao lado. ⚠️ Os SELOS com a ordem vao por
    #    ULTIMO (lista `selos`, desenhada no passo 7): numa captura em linha
    #    reta o tracejado atravessa a diagonal de todas as condenadas, e
    #    desenhado depois ele cobria os numeros 1 e 2 — visto no painel em
    #    02/10/2026, no `26x19x12x3`.
    selos: list[str] = []
    for casa, ordem in sorted((condenadas or {}).items()):
        try:
            cx, cy = _centro_da_casa(casa, margem=margem, lado_px=lado_px)
        except ValueError:
            continue
        braco = raio * 0.62
        for sinal in (1, -1):
            # Duas linhas cruzadas: (−b,−b)→(b,b) e (−b,b)→(b,−b).
            partes.append(
                f'<line x1="{cx - braco:.1f}" y1="{cy - sinal * braco:.1f}" '
                f'x2="{cx + braco:.1f}" y2="{cy + sinal * braco:.1f}" '
                f'stroke="{CREME}" stroke-width="3" stroke-linecap="round"/>'
            )
        if ordem is not None:
            # O numero da ordem num circulo pequeno no canto da casa.
            bx, by = cx + lado_px * 0.3, cy - lado_px * 0.3
            selos.append(
                f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{lado_px * 0.2:.1f}" '
                f'fill="{TINTA}"/>'
                f'<text x="{bx:.1f}" y="{by + lado_px * 0.08:.1f}" '
                f'text-anchor="middle" font-size="{lado_px * 0.26:.0f}" '
                f'font-weight="700" fill="{CREME}">{ordem}</text>'
            )

    # 6) O TRAJETO do lance: anel na origem, caminho tracejado com seta e um
    #    fantasma tracejado onde a peca pousa.
    pontos: list[tuple[float, float]] = []
    for casa in trajeto:
        try:
            pontos.append(_centro_da_casa(casa, margem=margem, lado_px=lado_px))
        except ValueError:
            pontos = []
            break
    if len(pontos) >= 2:
        (ox, oy), (dx, dy) = pontos[0], pontos[-1]
        partes.append(
            f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{raio + 3:.1f}" fill="none" '
            f'stroke="{OURO}" stroke-width="3"/>'
        )
        caminho = " ".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
        # O contorno claro por baixo do tracejado e o que o mantem visivel
        # sobre as casas escuras e sobre as pecas vermelhas.
        partes.append(
            f'<polyline points="{caminho}" fill="none" stroke="{CREME}" '
            f'stroke-width="5" stroke-linejoin="round" stroke-linecap="round" '
            f'opacity="0.85"/>'
            f'<polyline points="{caminho}" fill="none" stroke="{MADEIRA_ESC}" '
            f'stroke-width="2.5" stroke-dasharray="6 4" stroke-linejoin="round" '
            f'stroke-linecap="round"/>'
        )
        # A ponta da seta: um triangulo apontando na direcao do ultimo trecho.
        (px1, py1) = pontos[-2]
        comprimento = max(((dx - px1) ** 2 + (dy - py1) ** 2) ** 0.5, 1.0)
        ux, uy = (dx - px1) / comprimento, (dy - py1) / comprimento
        ponta_x, ponta_y = dx - ux * raio * 0.9, dy - uy * raio * 0.9
        base = lado_px * 0.22
        # `(-uy, ux)` e a perpendicular do trecho: abre a base do triangulo.
        partes.append(
            f'<polygon points="{ponta_x:.1f},{ponta_y:.1f} '
            f'{ponta_x - ux * base - uy * base * 0.7:.1f},'
            f'{ponta_y - uy * base + ux * base * 0.7:.1f} '
            f'{ponta_x - ux * base + uy * base * 0.7:.1f},'
            f'{ponta_y - uy * base - ux * base * 0.7:.1f}" '
            f'fill="{MADEIRA_ESC}"/>'
        )
        partes.append(
            f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{raio:.1f}" fill="none" '
            f'stroke="{MADEIRA_ESC}" stroke-width="2" stroke-dasharray="4 3"/>'
        )

    # 7) Os selos da ordem de captura, por cima de tudo (ver o passo 5).
    partes.extend(selos)

    partes.append("</svg>")
    return "".join(partes)


# ═══════════════════════════════════════════════════════════════════════════
# Quatro em Linha (27/10/2026)
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **O Quatro grava o MESMO formato do Pontinhos** (`sequencia_lances`), com
# `co_jogo: "quatro"` e a lista em `sequencia_lances` (`["s4", "s4", ...]`). Ate
# 27/10/2026 o painel mandava toda `sequencia_lances` para o desenho do
# Pontinhos, e o primeiro dia do Quatro no calendario respondia 500.
#
# ⚠️ **Aqui a posicao NAO e a lista de lances**: `s4` diz a coluna, e em que
# casa a peca para depende das que ja estao la. Isso e REGRA (a gravidade), e
# o topo deste modulo manda pedir regra ao arbitro, e nao reescreve-la. Entao
# quem monta o tabuleiro e o `MotorQuatro` (`motores/quatro/motor_quatro.py`),
# o mesmo arbitro do juiz e do job. ⚠️ Ele so usa a biblioteca padrao, e o
# contrato que ele le viaja na imagem da API (`espelho_laboratorio/`); mesmo
# assim o import fica DENTRO da funcao, e qualquer falha vira o aviso desenhado,
# nunca um 500.


#: A madeira do tabuleiro do Quatro: a faia clara do tema "papel" do aplicativo
#: (`CoresTabuleiroQuatro.clara`, `placa` e `borda`, em
#: `lib/modulos/jogos/quatro/widgets/cores_tabuleiro_quatro.dart`).
#: ⚠️ Pedido do dono (27/10/2026): com a `MADEIRA` escura dos outros jogos, o
#: tabuleiro saia "muito escuro" na fita do gabarito. Se o app mudar a placa,
#: estes dois mudam junto.
PLACA_QUATRO = "#D4B07C"
BORDA_QUATRO = "#8A6236"
#: O aro da ultima jogada: o ouro da marca e o contorno escuro dela, tambem do
#: app (`CoresTabuleiroQuatro.ouroDaMarca` e `contornoDaMarca`).
ARO_QUATRO = "#E9B44C"
CONTORNO_DO_ARO_QUATRO = "#2B2218"
#: O contorno da FIGURA formada (T154): a salvia de todo "cumprido" do desafio,
#: a faixa escura por baixo dela e o veu fraco sobre as casas, do tema claro do
#: app (`CoresTabuleiroQuatro.clara`: `contornoDaFigura`, `sombraDoContorno` a
#: .62 e `preenchimentoDaFigura` a .11). ⚠️ Salvia, e nunca o ouro: o ouro e da
#: vitoria (a capsula da linha) e do aro da ultima jogada.
CONTORNO_DA_FIGURA_QUATRO = "#6E9573"
SOMBRA_DO_CONTORNO_QUATRO = "#2B2218"
OPACIDADE_DA_SOMBRA_DO_CONTORNO = 0.62
OPACIDADE_DO_VEU_DA_FIGURA = 0.11


@dataclass(frozen=True, slots=True)
class FeitoNoQuatro:
    """As casas do feito num quadro do Quatro: o que o contorno abraca (T154).

    As casas vem na notacao do arbitro, `(coluna, linha)` contadas de 1, com a
    linha 1 EMBAIXO (o chao), como `TabuleiroQuatro.peca` as le.

    Atributos:
        figura: as casas da figura formada (as pecas das duas cores e as vazias
            que ela exige), vazia quando o objetivo nao tem figura.
        linhas: as linhas vencedoras (de 4 ou mais), cada uma com as casas na
            ordem da direcao. Um lance pode fechar duas.
    """

    figura: tuple[tuple[int, int], ...] = ()
    linhas: tuple[tuple[tuple[int, int], ...], ...] = ()


def feito_no_quatro(
    motor: Any,
    tabuleiro: Any,
    js_chegada: Mapping[str, Any] | None,
    pessoa: int,
) -> FeitoNoQuatro:
    """O que realcar no quadro do lance que cumpre o objetivo (T154).

    ⚠️ **Ninguem aqui decide o que e figura nem o que e linha**: a figura e a
    MESMA busca do juiz (`encontrar_figura`, de `motores/nucleo/chegada.py`,
    espelho do `encontrarFigura` do app), com a clausula que o juiz julgou e o
    lado de quem resolve (`vez_de`, o `jogador` com que o job julga); a linha e
    o desfecho do arbitro do Quatro (`regras.desfecho`). Reescrever qualquer
    das duas aqui faria o painel contornar uma figura que o juiz nao achou.

    Args:
        motor: o `MotorQuatro` da modalidade.
        tabuleiro: o `TabuleiroQuatro` do quadro.
        js_chegada: a linha de chegada do desafio, como esta no banco.
        pessoa: o sinal, no motor, de quem resolve (o `vez_de` publicado).

    Returns:
        A figura, se o objetivo tem clausula `figura` e ela esta no tabuleiro;
        senao, as linhas vencedoras, se a partida acabou com vitoria; senao,
        nada (um "Encoste" se cumpre no meio, sem figura e sem linha).
    """
    from motores.nucleo.chegada import ChegadaInvalida, LinhaDeChegada, encontrar_figura

    dimensoes = motor.regras.dimensoes
    figuras = ()
    if js_chegada:
        try:
            figuras = LinhaDeChegada.de_dado(js_chegada).figuras
        except ChegadaInvalida:
            # Uma chegada que o juiz recusaria nao derruba o painel: o quadro
            # sai sem o realce, e o cartao do desafio mostra a chegada crua.
            figuras = ()
    if figuras:
        # A grade que a clausula le: linhas de CIMA para baixo, colunas da
        # esquerda para a direita (`range(altura, 0, -1)` = 6, 5, ..., 1). E a
        # forma de `feitos_quatro.grade`, feita aqui sobre o tabuleiro pronto.
        grade = [
            [tabuleiro.peca((coluna, linha)) for coluna in range(1, dimensoes.largura + 1)]
            for linha in range(dimensoes.altura, 0, -1)
        ]
        for figura in figuras:
            achada = encontrar_figura(figura, grade, pessoa)
            if achada is not None:
                # Da grade (linha de cima = 0) para o arbitro (linha de baixo =
                # 1): a linha `i` de cima e a `altura - i` de baixo.
                return FeitoNoQuatro(
                    figura=tuple(
                        (coluna + 1, dimensoes.altura - linha)
                        for linha, coluna in achada.casas()
                    )
                )
        # Clausula de figura sem a figura no tabuleiro: o quadro-chave de um
        # gabarito torto. Cai na linha (se houver) para nao contornar o vazio.
    desfecho = motor.regras.desfecho(tabuleiro)
    if desfecho is not None and desfecho.linhas:
        return FeitoNoQuatro(linhas=tuple(tuple(l) for l in desfecho.linhas))
    return FeitoNoQuatro()


def _contorno_da_figura(
    casas: Sequence[tuple[int, int]],
    centro: Callable[[int, int], tuple[float, float]],
    casa: float,
) -> list[str]:
    """O contorno da figura formada, como o app o desenha (T149 no app).

    O app desenha a UNIAO das casas engordada, menos a uniao: uma faixa que
    abraca a forma inteira, sem tracos por dentro. No SVG a mesma faixa sai
    de tres camadas da mesma uniao, de fora para dentro, ANTES das pecas: a
    sombra escura (a maior), a salvia, e a placa por cima do miolo (com o veu
    salvia fraco) - o que sobra das duas primeiras e o anel. As pecas, pintadas
    depois, ficam por cima.

    Cada camada da uniao e o que o app faz em `_uniao`: um quadrado arredondado
    por casa e um retangulo emendando cada par de vizinhas (a direita e embaixo),
    para a faixa nao entrar entre duas casas da figura.
    """
    ocupadas = set(casas)
    k = max(2.0, casa * 0.07)  # a grossura da faixa salvia
    u = max(1.4, casa * 0.035)  # a sombra a mais, por fora dela
    fora = casa * 0.05  # o contorno fica um pouco FORA da casa

    def uniao(engorda: float, cor: str, opacidade: float = 1.0) -> list[str]:
        # `a` e quanto o quadrado da casa encolhe (negativo = cresce).
        a = -fora - engorda
        lado = casa - 2 * a
        raio = max(0.0, casa * 0.32 + engorda + fora)
        estilo = f'fill="{cor}"'
        partes: list[str] = []
        for coluna, linha in casas:
            cx, cy = centro(coluna, linha)
            x0, y0 = cx - casa / 2, cy - casa / 2  # o canto de cima da casa
            partes.append(
                f'<rect x="{x0 + a:.1f}" y="{y0 + a:.1f}" width="{lado:.1f}" '
                f'height="{lado:.1f}" rx="{raio:.1f}" {estilo}/>'
            )
            # A vizinha da direita: a emenda vai do meio desta ao meio dela.
            if (coluna + 1, linha) in ocupadas:
                partes.append(
                    f'<rect x="{cx:.1f}" y="{y0 + a:.1f}" width="{casa:.1f}" '
                    f'height="{lado:.1f}" {estilo}/>'
                )
            # A vizinha de BAIXO: no arbitro e a linha de numero menor.
            if (coluna, linha - 1) in ocupadas:
                partes.append(
                    f'<rect x="{x0 + a:.1f}" y="{cy:.1f}" width="{lado:.1f}" '
                    f'height="{casa:.1f}" {estilo}/>'
                )
        # ⚠️ Com a opacidade em cada forma, a emenda (que se sobrepoe ao
        # quadrado da casa) sairia mais escura: o GRUPO leva a opacidade uma
        # vez so, sobre as formas cheias, e a uniao sai de um tom so.
        if opacidade < 1:
            return [f'<g opacity="{opacidade:.2f}">{"".join(partes)}</g>']
        return partes

    return [
        *uniao(k + u, SOMBRA_DO_CONTORNO_QUATRO, OPACIDADE_DA_SOMBRA_DO_CONTORNO),
        *uniao(k, CONTORNO_DA_FIGURA_QUATRO),
        # O miolo volta a ser placa, e o veu salvia fraco por cima dele.
        *uniao(0, PLACA_QUATRO),
        *uniao(0, CONTORNO_DA_FIGURA_QUATRO, OPACIDADE_DO_VEU_DA_FIGURA),
    ]


def _capsula_da_linha(
    linha: Sequence[tuple[int, int]],
    centro: Callable[[int, int], tuple[float, float]],
    raio: float,
) -> str:
    """A capsula de ouro em volta da linha vencedora, como a do app (T063).

    E um "estadio" (dois semicirculos ligados por duas retas) que passa em volta
    das pecas da primeira a ultima casa, com o contorno escuro por baixo do
    ouro, como o aro da ultima jogada: so o ouro some na madeira clara.

    A conta: `d` e a direcao da linha (o vetor da primeira a ultima casa, de
    tamanho 1) e `n` a perpendicular a ela; os lados da capsula sao as duas
    retas afastadas `w` do eixo, e os arcos fecham nas pontas.
    """
    x1, y1 = centro(*linha[0])
    x2, y2 = centro(*linha[-1])
    comprimento = math.hypot(x2 - x1, y2 - y1) or 1.0
    dx, dy = (x2 - x1) / comprimento, (y2 - y1) / comprimento
    nx, ny = -dy, dx  # girar 90 graus: a perpendicular
    w = raio + 4  # a capsula passa um pouco por fora da peca
    caminho = (
        f"M {x1 + nx * w:.1f} {y1 + ny * w:.1f} "
        f"L {x2 + nx * w:.1f} {y2 + ny * w:.1f} "
        # `A rx ry rotacao arco-grande sentido x y`: o semicirculo da ponta.
        f"A {w:.1f} {w:.1f} 0 0 0 {x2 - nx * w:.1f} {y2 - ny * w:.1f} "
        f"L {x1 - nx * w:.1f} {y1 - ny * w:.1f} "
        f"A {w:.1f} {w:.1f} 0 0 0 {x1 + nx * w:.1f} {y1 + ny * w:.1f} Z"
    )
    return (
        f'<path d="{caminho}" fill="none" stroke="{CONTORNO_DO_ARO_QUATRO}" '
        f'stroke-width="6" stroke-linejoin="round"/>'
        f'<path d="{caminho}" fill="none" stroke="{ARO_QUATRO}" '
        f'stroke-width="3" stroke-linejoin="round"/>'
    )


def _lances_do_quatro(posicao: Mapping[str, Any]) -> list[str]:
    """Os lances da posicao publicada do Quatro (`["s4", "s4", ...]`).

    ⚠️ Le `sequencia_lances` (a forma de `MotorQuatro.para_dado`) e, na falta
    dela, `co_lances` (a mesma sequencia concatenada).
    """
    lista = posicao.get("sequencia_lances")
    if isinstance(lista, list):
        return [str(lance) for lance in lista]
    concatenada = posicao.get("co_lances")
    if isinstance(concatenada, str) and concatenada:
        # Letra seguida de digitos: `s4s10s3` → `["s4", "s10", "s3"]`.
        import re

        return re.findall(r"[a-z]\d+", concatenada)
    return []


def eh_do_quatro(posicao: Mapping[str, Any] | None) -> bool:
    """A posicao e do Quatro? (O formato e o mesmo do Pontinhos.)"""
    return bool(posicao) and posicao.get("co_jogo") == "quatro"


def quatro(
    posicao: Mapping[str, Any],
    *,
    lances_extras: Sequence[str] = (),
    destaque: str | None = None,
    maior: bool = False,
    chegada: Mapping[str, Any] | None = None,
) -> str:
    """Desenha o tabuleiro do Quatro: a grade e as pecas, QUEM RESOLVE em azul.

    ⚠️ **As cores sao as da TELA do app, e nao o sinal do motor** (relato do
    dono, 27/10/2026). No desafio, quem resolve e sempre o J1 do aplicativo
    (azul) e o personagem o J2 (vermelho), seja quem for que abriu a partida: o
    app traduz o sinal do motor pela vez da posicao publicada
    (`EstadoPartidaQuatro.jogadorDoSinalDoMotor`). Com o sinal cru, um desafio
    publicado com `vez_de = -1` saia aqui com as cores trocadas, e o dono via de
    vermelho as pecas que no telefone sao azuis.

    Args:
        posicao: o `js_posicao_inicial` do Quatro.
        lances_extras: lances jogados DEPOIS da posicao publicada (os quadros
            da fita: o gabarito ou a partida de alguem).
        destaque: o ultimo lance (`s4`): a peca que ele soltou ganha o aro de
            ouro, como a "ultima jogada" do aplicativo.
        maior: o tamanho do cartao e da fita; sem ele, a miniatura.
        chegada: o `js_chegada` do desafio, passado SO no quadro do lance que
            cumpre o objetivo (T154): o feito ganha o contorno - a figura
            formada em salvia, ou a linha vencedora na capsula de ouro (ver
            `feito_no_quatro`). Sem ele, nada e realcado.

    Returns:
        O `<svg>`, ou o aviso desenhado quando o arbitro recusa a sequencia (e
        o motivo dele vai escrito, para o dono saber o que esta torto).
    """
    co_modalidade = str(posicao.get("co_modalidade") or "")
    lances = _lances_do_quatro(posicao) + [str(l) for l in lances_extras]
    try:
        # Importado aqui: ver o bloco acima.
        from motores.quatro.motor_quatro import MotorQuatro

        motor = MotorQuatro(co_modalidade)
        tabuleiro = motor.tabuleiro(motor.estado_de_sequencia("".join(lances)))
        dimensoes = motor.regras.dimensoes
    except Exception as erro:  # noqa: BLE001 - o painel nao cai por uma linha torta
        return _svg_vazio(f"Quatro: {str(erro)[:60]}")

    casa = 40 if maior else 26
    margem = 6
    largura = dimensoes.largura * casa + 2 * margem
    altura = dimensoes.altura * casa + 2 * margem + (14 if maior else 0)
    raio = casa * 0.38
    # Quem resolve: o `vez_de` da posicao publicada (sem ele, o J1 do motor).
    pessoa = posicao.get("vez_de") if posicao.get("vez_de") in (1, -1) else 1

    def centro(coluna: int, linha: int) -> tuple[float, float]:
        """O centro da casa `(coluna, linha)` do arbitro, em px do SVG.

        A linha 1 e a de BAIXO (o chao), e no SVG o y cresce para baixo: por
        isso a linha entra como `altura - linha`.
        """
        return (
            margem + (coluna - 0.5) * casa,
            margem + (dimensoes.altura - linha + 0.5) * casa,
        )

    # O feito do quadro-chave (T154). Sem `chegada`, nenhum.
    feito = FeitoNoQuatro()
    if chegada is not None:
        try:
            feito = feito_no_quatro(motor, tabuleiro, chegada, pessoa)
        except Exception:  # noqa: BLE001 - sem o realce, mas com o tabuleiro
            # O realce e um acrescimo: se o juiz ou o arbitro falharem nele, o
            # quadro sai sem contorno, e nunca como um 500 na pagina do dia.
            feito = FeitoNoQuatro()

    # A casa onde o ultimo lance pousou: o topo da coluna dele, DEPOIS do lance.
    pouso: tuple[int, int] | None = None
    if destaque and len(destaque) > 1 and destaque[1:].isdigit():
        coluna = int(destaque[1:])
        if 1 <= coluna <= dimensoes.largura:
            pouso = (coluna, len(tabuleiro.colunas[coluna - 1]))

    partes = [
        f'<svg viewBox="0 0 {largura} {altura}" width="{largura}" '
        f'height="{altura}" role="img" aria-label="tabuleiro do Quatro em Linha">',
        # O tabuleiro de madeira, com os furos.
        f'<rect x="{margem - 3}" y="{margem - 3}" width="{dimensoes.largura * casa + 6}" '
        f'height="{dimensoes.altura * casa + 6}" rx="8" fill="{PLACA_QUATRO}" '
        f'stroke="{BORDA_QUATRO}" stroke-width="2"/>',
    ]
    # O contorno da figura vai ANTES das pecas: ele e um anel em volta das
    # casas, e as pecas, pintadas depois, ficam por cima dele.
    if feito.figura:
        partes.extend(_contorno_da_figura(feito.figura, centro, casa))
    for coluna in range(1, dimensoes.largura + 1):
        for linha in range(1, dimensoes.altura + 1):
            cx, cy = centro(coluna, linha)
            dono = tabuleiro.peca((coluna, linha))
            # Azul para quem resolve, vermelho para o adversario (ver acima).
            cor = PAPEL if dono == 0 else _cor_do_jogador(1 if dono == pessoa else -1)
            partes.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio:.1f}" fill="{cor}" '
                f'stroke="{BORDA_QUATRO}" stroke-width="1"/>'
            )
            if pouso == (coluna, linha):
                # ⚠️ O aro da "ultima jogada" como o app o desenha: ouro sobre um
                # contorno escuro. So o ouro some na madeira clara (relato do
                # dono, 27/10/2026: a peca jogada deixou de aparecer).
                partes.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio + 3:.1f}" '
                    f'fill="none" stroke="{CONTORNO_DO_ARO_QUATRO}" stroke-width="6"/>'
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio + 3:.1f}" '
                    f'fill="none" stroke="{ARO_QUATRO}" stroke-width="3"/>'
                )
    # A capsula da linha vencedora vai DEPOIS das pecas: ela passa por fora
    # delas, e por cima da placa entre uma e outra.
    for linha_vencedora in feito.linhas:
        partes.append(_capsula_da_linha(linha_vencedora, centro, raio))
    if maior:
        # O numero de cada coluna embaixo: e o que `s4` quer dizer.
        for coluna in range(1, dimensoes.largura + 1):
            cx = margem + (coluna - 0.5) * casa
            partes.append(
                f'<text x="{cx:.1f}" y="{altura - 2}" text-anchor="middle" '
                f'font-size="11" fill="{TINTA_SUAVE}">{coluna}</text>'
            )
    partes.append("</svg>")
    return "".join(partes)


def figura_quatro(linhas: Sequence[str]) -> str:
    """Desenha a FIGURA do "Forme a figura", como a frase do objetivo a pede.

    Args:
        linhas: o desenho da clausula `figura`, de CIMA para baixo
            (`["XX.", ".XX"]`), com os simbolos de `job/figuras_quatro.py`:
            `X` peca de quem resolve (azul), `O` peca do adversario (vermelho),
            `_` casa vazia, `.` qualquer coisa (a casa nao e da figura).

    ⚠️ Pedido do dono (27/10/2026): *"Forme a figura. Que figura e esta?"* - o
    painel so mostrava `['XX.', '.XX']`. As cores sao as da tela do app, como
    no tabuleiro (`quatro`).
    """
    linhas = [str(l) for l in linhas if isinstance(l, str)]
    if not linhas:
        return _svg_vazio("figura sem desenho")
    casa, margem = 22, 4
    largura = max(len(l) for l in linhas) * casa + 2 * margem
    altura = len(linhas) * casa + 2 * margem
    partes = [
        f'<svg viewBox="0 0 {largura} {altura}" width="{largura}" height="{altura}" '
        f'role="img" aria-label="a figura a formar">'
    ]
    for i, linha in enumerate(linhas):
        for j, simbolo in enumerate(linha):
            cx = margem + (j + 0.5) * casa
            cy = margem + (i + 0.5) * casa
            r = casa * 0.4
            if simbolo in ("X", "O"):
                cor = AZUL_J1 if simbolo == "X" else VERMELHO_J2
                partes.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{cor}" '
                    f'stroke="{BORDA_QUATRO}" stroke-width="1"/>'
                )
            elif simbolo == "_":
                partes.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{PAPEL}" '
                    f'stroke="{BORDA_QUATRO}" stroke-width="1"/>'
                )
            else:
                # `.`: a casa nao faz parte da figura; so o contorno pontilhado,
                # para a forma ficar no lugar certo.
                partes.append(
                    f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
                    f'stroke="{TINTA_SUAVE}" stroke-width="1" stroke-dasharray="2 3"/>'
                )
    partes.append("</svg>")
    return "".join(partes)


# ═══════════════════════════════════════════════════════════════════════════
# Xadrez (22/11/2026, spec 012)
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **O xadrez grava o MESMO formato das damas** (`fen`), com uma FEN de
# xadrez dentro e `"jogo": "xadrez"` na posicao (contrato §1 da spec 012). Ate
# 22/11/2026 o desenho mandava todo `fen` para as damas, e a FEN do xadrez saia
# como um tabuleiro de damas sem sentido. Quem separa e `eh_do_xadrez`.
#
# ⛔ **Nenhuma regra de xadrez aqui** (a mesma razao das damas, no topo da fita):
# o motor do xadrez e um executavel em Rust que a imagem da API nao tem. O que
# este bloco faz e LER A FEN COMO TABELA (que peca esta em que casa) e comparar
# duas FENs que o motor ja gravou - a de antes e a de depois de cada lance:
#
#   · as pecas comidas num lance sao as do adversario de quem jogou que estavam
#     no tabuleiro antes e nao estao depois (vale para o "en passant", em que a
#     peca comida nao esta na casa de destino);
#   · a espia e o alvo andam com a peca: se o lance sai da casa da marca, ela vai
#     para o destino; se a peca da marca sumiu da casa sem ser a origem do lance,
#     ou foi comida (quem jogou foi o adversario) ou andou junto (o roque leva a
#     torre), e ai ela esta na unica casa nova com a mesma peca.
#
# ⚠️ **As cores sao as da tela do aplicativo, e nao branco e preto**: as pecas
# de quem resolve sao AZUIS e ficam EMBAIXO (de brancas ou de pretas), e as do
# adversario sao VERMELHAS, em cima (`pictogramas_xadrez.dart`, RF-XDR-004/005).
# As casas sao as do tabuleiro das damas do painel (o tabuleiro do xadrez no
# app e o das damas).

#: Lado do tabuleiro de xadrez, em casas.
LADO_XADREZ = 8

#: As colunas, da esquerda para a direita de quem joga de brancas.
COLUNAS_XADREZ = "abcdefgh"

#: O nome de cada peca, pela letra da FEN (minuscula). E o que vai no titulo
#: de cada quadro: o dono nao e enxadrista, e "d3h3" sozinho nao diz que peca
#: andou.
NOME_DA_PECA_XADREZ = {
    "k": "rei",
    "q": "dama",
    "r": "torre",
    "b": "bispo",
    "n": "cavalo",
    "p": "peao",
}

#: O desenho de cada peca: o simbolo cheio do Unicode, o mesmo para os dois
#: lados (quem pinta o lado e a cor). ⚠️ O `︎` pede a forma de TEXTO: sem
#: ele, alguns sistemas desenham o peao como emoji, e a cor do lado se perde.
GLIFO_XADREZ = {
    "k": "♚︎",
    "q": "♛︎",
    "r": "♜︎",
    "b": "♝︎",
    "n": "♞︎",
    "p": "♟︎",
}

#: Um lance do xadrez na notacao do motor: origem, destino e, na promocao, a
#: letra da peca que nasce (`e2e4`, `b7b8q`). `re.compile` prepara a expressao
#: uma vez so, no carregamento do modulo.
_LANCE_XADREZ = re.compile(r"^([a-h][1-8])([a-h][1-8])([qrbn])?$")


def eh_do_xadrez(posicao: Mapping[str, Any] | None) -> bool:
    """A posicao publicada e de xadrez? (`"jogo": "xadrez"`, contrato §1)."""
    return bool(posicao) and posicao.get("jogo") == "xadrez"


def ler_fen_xadrez(fen: str) -> dict[str, str]:
    """A 1a parte da FEN de xadrez como tabela: `{"e1": "K", "e8": "k", ...}`.

    ⚠️ **So leitura de tabela**: maiuscula e branca, minuscula e preta, digito e
    casa vazia, `/` troca de fileira (a 8a vem primeiro). Nada de regra.

    Returns:
        As casas ocupadas. ⚠️ FEN torta devolve o que deu para ler ate o erro:
        o painel desenha o que ha, e nao derruba a pagina.
    """
    tabela: dict[str, str] = {}
    fileiras = (fen.split(" ")[0] if fen else "").split("/")
    for indice, fileira in enumerate(fileiras[:LADO_XADREZ]):
        # A 1a fileira da FEN e a 8a do tabuleiro: `8 - indice`.
        numero = LADO_XADREZ - indice
        coluna = 0
        for simbolo in fileira:
            if simbolo.isdigit():
                coluna += int(simbolo)
            elif simbolo.lower() in NOME_DA_PECA_XADREZ and coluna < LADO_XADREZ:
                tabela[f"{COLUNAS_XADREZ[coluna]}{numero}"] = simbolo
                coluna += 1
            else:
                return tabela
    return tabela


def casas_do_lance_xadrez(lance: str) -> Optional[tuple[str, str, Optional[str]]]:
    """`(origem, destino, promocao)` de um lance do motor, ou `None` se torto."""
    achado = _LANCE_XADREZ.match(lance or "")
    if achado is None:
        return None
    return achado.group(1), achado.group(2), achado.group(3)


def comidas_no_lance_xadrez(
    antes: Mapping[str, str], depois: Mapping[str, str], lance: str
) -> list[str]:
    """As casas das pecas que o lance come, pela diferenca entre as duas FENs.

    Sao as pecas do ADVERSARIO de quem jogou que estavam antes e nao estao mais
    (a casa ficou vazia ou mudou de dono). ⚠️ Vale para o "en passant" sem
    saber o que ele e: o peao comido some de uma casa que nao e o destino.
    """
    casas = casas_do_lance_xadrez(lance)
    if casas is None or casas[0] not in antes:
        return []
    quem_jogou_e_branca = antes[casas[0]].isupper()
    return sorted(
        casa
        for casa, peca in antes.items()
        if peca.isupper() != quem_jogou_e_branca and depois.get(casa) != peca
    )


def seguir_marcas_xadrez(
    marcas: Mapping[str, Optional[str]],
    antes: Mapping[str, str],
    depois: Mapping[str, str],
    lance: str,
) -> dict[str, Optional[str]]:
    """Onde cada marca (espia, alvo) esta DEPOIS do lance; `None` = comida.

    Ver a nota do bloco: a marca anda com a peca, e quem diz onde a peca esta
    sao as duas FENs que o motor gravou.
    """
    casas = casas_do_lance_xadrez(lance)
    origem, destino = (casas[0], casas[1]) if casas else (None, None)
    quem_jogou = antes.get(origem) if origem else None
    novas: dict[str, Optional[str]] = {}
    for nome, casa in marcas.items():
        peca = antes.get(casa) if casa else None
        if peca is None:
            # Ja comida antes (ou a marca nao apontava para peca nenhuma).
            novas[nome] = None
        elif casa == origem:
            # A peca da marca foi a que andou (inclusive na promocao).
            novas[nome] = destino
        elif depois.get(casa) == peca:
            # Ninguem mexeu nela.
            novas[nome] = casa
        elif quem_jogou is not None and quem_jogou.isupper() == peca.isupper():
            # Saiu da casa num lance do PROPRIO lado sem ser a peca que andou:
            # andou junto (o roque). Esta na unica casa nova com a mesma peca.
            chegaram = [
                c for c, p in depois.items() if p == peca and antes.get(c) != peca
            ]
            novas[nome] = chegaram[0] if len(chegaram) == 1 else None
        else:
            # O adversario jogou e a peca sumiu da casa: foi comida.
            novas[nome] = None
    return novas


def descrever_lance_xadrez(
    antes: Mapping[str, str], lance: str, comidas: Sequence[str]
) -> str:
    """O titulo de um quadro em palavras: `"dama d3 > h3, come o(a) peao"`.

    ⚠️ So o que a tabela diz: a peca que estava na origem, e a que estava em
    cada casa comida. A promocao vem da letra do lance.
    """
    casas = casas_do_lance_xadrez(lance)
    if casas is None:
        return lance
    origem, destino, promocao = casas
    peca = antes.get(origem)
    nome = NOME_DA_PECA_XADREZ.get(peca.lower(), "peca") if peca else "peca"
    partes = [f"{nome} {origem} > {destino}"]
    for casa in comidas:
        comida = antes.get(casa)
        if comida:
            partes.append(f"come o(a) {NOME_DA_PECA_XADREZ[comida.lower()]}")
    if promocao:
        partes.append(f"vira {NOME_DA_PECA_XADREZ[promocao]}")
    return ", ".join(partes)


def _selo_da_marca(nome: str, cx: float, cy: float, raio: float) -> str:
    """O selo de uma marca do desafio, no canto da casa.

    O mesmo vocabulario do aplicativo (`peca_xadrez.dart`): a ESPIA e um selo
    com um olho no canto superior esquerdo, o ALVO um selo com uma estrela no
    canto superior direito - cantos opostos, para os dois nunca se cobrirem.
    """
    if nome.startswith("espia"):
        return (
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio:.1f}" fill="{OURO}" '
            f'stroke="{MADEIRA_ESC}" stroke-width="1"/>'
            f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{raio * 0.72:.1f}" '
            f'ry="{raio * 0.42:.1f}" fill="{CREME}"/>'
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio * 0.26:.1f}" fill="{TINTA}"/>'
        )
    # A estrela de cinco pontas: dez vertices, alternando o raio de fora e o de
    # dentro, comecando pelo topo (angulo de -90 graus).
    vertices = []
    for i in range(10):
        r = raio * (0.85 if i % 2 == 0 else 0.38)
        angulo = math.radians(-90 + i * 36)
        vertices.append(
            f"{cx + r * math.cos(angulo):.1f},{cy + r * math.sin(angulo):.1f}"
        )
    return (
        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio:.1f}" fill="{TINTA}" '
        f'stroke="{MADEIRA_ESC}" stroke-width="1"/>'
        f'<polygon points="{" ".join(vertices)}" fill="{OURO}"/>'
    )


def xadrez(
    posicao: Mapping[str, Any],
    *,
    lado_px: int = 30,
    lance: Optional[str] = None,
    comidas: Sequence[str] = (),
    marcas: Optional[Mapping[str, Optional[str]]] = None,
) -> str:
    """Desenha a posicao de xadrez a partir da FEN.

    Args:
        posicao: o `js_posicao_inicial` (ou uma copia com a FEN de outro
            quadro). A `cor_da_pessoa` decide quem fica embaixo.
        lado_px: o lado de uma casa, em pixels.
        lance: o lance que VAI ser jogado nesta posicao (o quadro mostra a
            posicao de ANTES, como nas damas): anel na peca que sai, tracejado
            com seta e um fantasma no destino.
        comidas: as casas das pecas que o lance come; ganham um ×.
        marcas: `{nome: casa}` das marcas do desafio AGORA (a espia, a 2a
            espia, o alvo). Sem o parametro, valem as da posicao publicada.

    Returns:
        O `<svg>`, ou o aviso desenhado quando nao ha FEN.
    """
    fen = posicao.get("fen")
    if not isinstance(fen, str) or not fen:
        return _svg_vazio("posicao de xadrez sem FEN")
    tabela = ler_fen_xadrez(fen)
    # Quem resolve fica embaixo, e as pecas dele sao azuis.
    pessoa_de_brancas = posicao.get("cor_da_pessoa") != "preta"
    if marcas is None:
        marcas = {
            str(k): v
            for k, v in (posicao.get("marcas") or {}).items()
            if isinstance(v, str)
        }

    margem = 16  # Cabe a letra da coluna embaixo e o numero da fileira a esquerda.
    tamanho = LADO_XADREZ * lado_px + 2 * margem

    def centro(casa: str) -> tuple[float, float]:
        """O centro da casa na tela, ja com o tabuleiro virado para quem resolve."""
        coluna = COLUNAS_XADREZ.index(casa[0])
        fileira = int(casa[1])
        if pessoa_de_brancas:
            x, y = coluna, LADO_XADREZ - fileira
        else:
            x, y = LADO_XADREZ - 1 - coluna, fileira - 1
        return margem + x * lado_px + lado_px / 2, margem + y * lado_px + lado_px / 2

    partes: list[str] = [
        f'<svg viewBox="0 0 {tamanho} {tamanho}" width="{tamanho}" '
        f'height="{tamanho}" role="img" aria-label="tabuleiro de xadrez, voce de '
        f'{"brancas" if pessoa_de_brancas else "pretas"}">',
        f'<rect width="{tamanho}" height="{tamanho}" fill="{MADEIRA}" rx="6"/>',
    ]

    # 1) As casas. a1 e escura: `(coluna + fileira)` par, com os dois contados
    #    a partir de zero. O par/impar nao muda quando o tabuleiro vira.
    for coluna, letra in enumerate(COLUNAS_XADREZ):
        for fileira in range(1, LADO_XADREZ + 1):
            escura = (coluna + fileira - 1) % 2 == 0
            cx, cy = centro(f"{letra}{fileira}")
            partes.append(
                f'<rect x="{cx - lado_px / 2:.1f}" y="{cy - lado_px / 2:.1f}" '
                f'width="{lado_px}" height="{lado_px}" '
                f'fill="{PAPEL_2 if escura else PAPEL}"/>'
            )

    # 2) As coordenadas, na madeira: as letras embaixo e os numeros a esquerda,
    #    na ordem de quem resolve. Sao elas que ligam o "d3 > h3" ao desenho.
    for letra in COLUNAS_XADREZ:
        cx, _ = centro(f"{letra}1")
        partes.append(
            f'<text x="{cx:.1f}" y="{tamanho - 4}" text-anchor="middle" '
            f'font-size="10" fill="{CREME}">{letra}</text>'
        )
    for fileira in range(1, LADO_XADREZ + 1):
        _, cy = centro(f"a{fileira}")
        partes.append(
            f'<text x="{margem / 2:.1f}" y="{cy + 3.5:.1f}" text-anchor="middle" '
            f'font-size="10" fill="{CREME}">{fileira}</text>'
        )

    casas = casas_do_lance_xadrez(lance) if lance else None

    # 3) As duas casas do lance, acesas por baixo das pecas.
    if casas:
        for casa in casas[:2]:
            cx, cy = centro(casa)
            partes.append(
                f'<rect x="{cx - lado_px / 2:.1f}" y="{cy - lado_px / 2:.1f}" '
                f'width="{lado_px}" height="{lado_px}" fill="{OURO}" opacity="0.38"/>'
            )

    # 4) As pecas: o simbolo pintado na cor do LADO (azul = quem resolve).
    for casa, peca in sorted(tabela.items()):
        cx, cy = centro(casa)
        da_pessoa = peca.isupper() == pessoa_de_brancas
        partes.append(
            f'<text x="{cx:.1f}" y="{cy + lado_px * 0.3:.1f}" text-anchor="middle" '
            f'font-size="{lado_px * 0.82:.0f}" '
            'font-family="Segoe UI Symbol, DejaVu Sans, Noto Sans Symbols 2, sans-serif" '
            f'fill="{AZUL_J1 if da_pessoa else VERMELHO_J2}" '
            f'stroke="{MADEIRA_ESC}" stroke-width="0.6">{GLIFO_XADREZ[peca.lower()]}</text>'
        )

    # 5) As comidas: um × por cima da peca (o contorno claro o deixa visivel
    #    sobre as duas cores de casa).
    for casa in comidas:
        if casa not in tabela:
            continue
        cx, cy = centro(casa)
        braco = lado_px * 0.24
        for sinal in (1, -1):
            # Duas linhas cruzadas: (-b,-b)->(b,b) e (-b,b)->(b,-b).
            linha = (
                f'x1="{cx - braco:.1f}" y1="{cy - sinal * braco:.1f}" '
                f'x2="{cx + braco:.1f}" y2="{cy + sinal * braco:.1f}"'
            )
            partes.append(
                f'<line {linha} stroke="{CREME}" stroke-width="3.5" stroke-linecap="round"/>'
                f'<line {linha} stroke="{VERMELHO_J2}" stroke-width="1.5" '
                'stroke-linecap="round"/>'
            )

    # 6) O trajeto: anel na origem, tracejado com seta e fantasma no destino -
    #    o vocabulario das damas no painel e do replay no app.
    if casas:
        (ox, oy), (dx, dy) = centro(casas[0]), centro(casas[1])
        raio = lado_px * 0.42
        partes.append(
            f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="{raio:.1f}" fill="none" '
            f'stroke="{OURO}" stroke-width="2.5"/>'
            f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{dx:.1f}" y2="{dy:.1f}" '
            f'stroke="{CREME}" stroke-width="5" stroke-linecap="round" opacity="0.85"/>'
            f'<line x1="{ox:.1f}" y1="{oy:.1f}" x2="{dx:.1f}" y2="{dy:.1f}" '
            f'stroke="{MADEIRA_ESC}" stroke-width="2.5" stroke-dasharray="6 4" '
            'stroke-linecap="round"/>'
        )
        # A ponta da seta: um triangulo na direcao do trecho, recuado do centro.
        comprimento = max(math.hypot(dx - ox, dy - oy), 1.0)
        ux, uy = (dx - ox) / comprimento, (dy - oy) / comprimento
        px, py = dx - ux * raio * 0.9, dy - uy * raio * 0.9
        base = lado_px * 0.22
        # `(-uy, ux)` e a perpendicular do trecho: abre a base do triangulo.
        partes.append(
            f'<polygon points="{px:.1f},{py:.1f} '
            f'{px - ux * base - uy * base * 0.7:.1f},{py - uy * base + ux * base * 0.7:.1f} '
            f'{px - ux * base + uy * base * 0.7:.1f},{py - uy * base - ux * base * 0.7:.1f}" '
            f'fill="{MADEIRA_ESC}"/>'
            f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="{raio:.1f}" fill="none" '
            f'stroke="{MADEIRA_ESC}" stroke-width="2" stroke-dasharray="4 3"/>'
        )

    # 7) Os selos das marcas, por cima de tudo: a espia no canto superior
    #    esquerdo da casa, o alvo no superior direito.
    for nome, casa in sorted(marcas.items()):
        if not casa or casa not in tabela:
            continue
        cx, cy = centro(casa)
        lado_do_selo = -1 if nome.startswith("espia") else 1
        partes.append(
            _selo_da_marca(
                nome,
                cx + lado_do_selo * lado_px * 0.3,
                cy - lado_px * 0.3,
                lado_px * 0.17,
            )
        )

    partes.append("</svg>")
    return "".join(partes)


def _quadros_do_xadrez(
    js_posicao_inicial: Mapping[str, Any],
    lances: list[Mapping[str, Any]],
    fens_depois: list[Optional[str]],
    base: Callable[[int, Mapping[str, Any]], dict[str, Any]],
) -> list[dict[str, Any]]:
    """A fita do xadrez: cada quadro e a posicao de ANTES do lance, como nas damas.

    As comidas e o caminho das marcas saem da FEN de antes e da de depois de
    cada lance (ver a nota do bloco). Quando a de depois nao se sabe (o ultimo
    lance de uma partida do log), o quadro vai sem as comidas e sem o final.
    """
    fen_antes: Optional[str] = js_posicao_inicial.get("fen")
    marcas: dict[str, Optional[str]] = {
        str(k): v
        for k, v in (js_posicao_inicial.get("marcas") or {}).items()
        if isinstance(v, str)
    }
    lado_px = 30
    quadros: list[dict[str, Any]] = []
    for indice, (lance, fen_depois) in enumerate(zip(lances, fens_depois), 1):
        quadro = base(indice, lance)
        antes = ler_fen_xadrez(fen_antes or "")
        depois = ler_fen_xadrez(fen_depois) if fen_depois else None
        comidas = (
            comidas_no_lance_xadrez(antes, depois, quadro["lance"]) if depois else []
        )
        quadro["titulo"] = descrever_lance_xadrez(antes, quadro["lance"], comidas)
        quadro["svg"] = xadrez(
            {**js_posicao_inicial, "fen": fen_antes or ""},
            lado_px=lado_px,
            lance=quadro["lance"],
            comidas=comidas,
            marcas=marcas,
        )
        quadros.append(quadro)
        if depois is None:
            # Sem a FEN de depois, nao se sabe o que veio: para aqui.
            return quadros
        marcas = seguir_marcas_xadrez(marcas, antes, depois, quadro["lance"])
        fen_antes = fen_depois
    if fen_antes:
        quadros.append(
            {
                "n": len(lances) + 1,
                "tipo": "final",
                "titulo": "posicao final",
                "lance": None,
                "jogador": None,
                "de_quem": None,
                "chave": False,
                "errou_de_proposito": False,
                "svg": xadrez(
                    {**js_posicao_inicial, "fen": fen_antes},
                    lado_px=lado_px,
                    marcas=marcas,
                ),
            }
        )
    return quadros


# ═══════════════════════════════════════════════════════════════════════════
# A porta de entrada
# ═══════════════════════════════════════════════════════════════════════════


def _svg_vazio(motivo: str) -> str:
    """Um retangulo com a explicacao, para quando nao ha o que desenhar.

    ⚠️ **Diz o motivo, e nao fica em branco.** Um espaco vazio na tela e
    indistinguivel de um erro de layout, e o dono ficaria sem saber se o desafio
    esta torto ou se o painel esta.
    """
    return (
        f'<svg viewBox="0 0 220 60" width="220" height="60" role="img" '
        f'aria-label="{escape(motivo)}">'
        f'<rect width="220" height="60" fill="{PAPEL_2}" rx="8"/>'
        f'<text x="110" y="34" text-anchor="middle" font-size="11" '
        f'fill="{TINTA_SUAVE}">{escape(motivo)}</text>'
        f"</svg>"
    )


def eh_do_gamao(posicao: Mapping[str, Any] | None) -> bool:
    """A posição publicada é de gamão? (`"jogo": "gamao"`, contrato §1 da spec 014)."""
    return bool(posicao) and posicao.get("jogo") == "gamao"


def gamao_em_texto(js_posicao_inicial: Mapping[str, Any]) -> str:
    """A posição do gamão em PALAVRAS, e não desenhada (T053 da spec 014).

    ⚠️ **O tabuleiro desenhado chega na fase 3** (T085), quando o widget existir, e
    a aprovação do gamão espera por ele (`DECISOES-do-dono.md` §8zzzz101 item 2;
    um 2º desenho do tabuleiro só para o painel foi descartado lá). Até lá a
    curadoria lê a posição como lista: as pilhas de cada lado por triângulo, o
    meio, as tiradas, as pedras marcadas e o GNU Backgammon ID, que um programa
    de gamão abre.
    """
    from api.desafios.painel.gabarito_gamao import lugares_do_texto

    texto = str(js_posicao_inicial.get("fen") or "")
    lido = lugares_do_texto(texto)
    if not lido:
        return _svg_vazio("posição de gamão ilegível")

    def pilhas(lista: Sequence[tuple[int, int]]) -> str:
        # "6: 5 · 8: 3" = 5 pedras no triângulo 6 e 3 no 8.
        return " &middot; ".join(f"{t}: {n}" for t, n in lista) or "nenhuma"

    marcadas = js_posicao_inicial.get("marcadas") or []
    linhas = [
        f"<tr><th>suas (azul)</th><td>{pilhas(lido['suas'])}</td></tr>",
        f"<tr><th>do adversario (vermelho)</th><td>{pilhas(lido['dele'])}</td></tr>",
        f"<tr><th>no meio</th><td>suas {lido['meio'][0]} &middot; dele {lido['meio'][1]}</td></tr>",
        f"<tr><th>fora (tiradas)</th><td>suas {lido['fora'][0]} &middot; dele {lido['fora'][1]}</td></tr>",
    ]
    if marcadas:
        linhas.append(
            "<tr><th>marcadas</th><td>"
            + " &middot; ".join("o meio" if m == "m" else f"triangulo {escape(str(m))}" for m in marcadas)
            + "</td></tr>"
        )
    gnubg_id = js_posicao_inicial.get("gnubg_id")
    if gnubg_id:
        linhas.append(f"<tr><th>GNU Backgammon ID</th><td><code>{escape(str(gnubg_id))}</code></td></tr>")
    return (
        '<div class="gamao-texto"><p class="nota">Gamao: a posicao em lista (o tabuleiro '
        "desenhado chega na fase 3). Triangulos na numeracao de quem resolve, 1 a 24.</p>"
        '<table class="tabela">' + "".join(linhas) + "</table></div>"
    )


def posicao(
    co_formato: str,
    js_posicao_inicial: Mapping[str, Any] | None,
    *,
    numerar: bool = False,
    destaque: Any = None,
    maior: bool = False,
    co_variante: str | None = None,
) -> str:
    """Desenha a posicao inicial no formato que ela declarar.

    Args:
        co_formato: `sequencia_lances` ou `fen`.
        js_posicao_inicial: o JSON gravado na coluna.
        co_variante: a variante do desafio; no Pontinhos, o tamanho do
            tabuleiro (as damas ainda jogam todas em 8x8 e a ignoram).

    Returns:
        O `<svg>`, ou um aviso desenhado quando o formato e desconhecido.

    ⚠️ **Formato desconhecido nao levanta excecao**: o painel e a ferramenta que
    o dono abre justamente quando algo esta errado, e derruba-la com um 500 no
    dia em que uma linha torta chegar ao banco seria tirar dele a unica janela
    para ver a linha torta.
    """
    js_posicao_inicial = js_posicao_inicial or {}
    # ⚠️ ANTES do Pontinhos: o Quatro grava o mesmo formato (ver o bloco dele).
    if co_formato == "sequencia_lances" and eh_do_quatro(js_posicao_inicial):
        return quatro(js_posicao_inicial, maior=maior)
    if co_formato == "sequencia_lances":
        return pontinhos(
            js_posicao_inicial,
            lado_px=58 if maior else 46,
            numerar=numerar,
            destaque=destaque if isinstance(destaque, str) else None,
            co_variante=co_variante,
        )
    # ⚠️ ANTES das damas: o xadrez grava o mesmo formato (ver o bloco dele).
    if co_formato == "fen" and eh_do_xadrez(js_posicao_inicial):
        return xadrez(js_posicao_inicial, lado_px=34 if maior else 26)
    # ⚠️ E o gamão também (T053 da spec 014): sem ele, o texto do gamão sairia
    # como um tabuleiro de damas sem sentido, o defeito que o xadrez já teve.
    if co_formato == "fen" and eh_do_gamao(js_posicao_inicial):
        return gamao_em_texto(js_posicao_inicial)
    if co_formato == "fen":
        return damas(
            js_posicao_inicial,
            numerar=numerar,
            destaque=destaque if isinstance(destaque, (list, tuple)) else (),
        )
    return _svg_vazio(f"formato {co_formato!r} sem desenho")


# ═══════════════════════════════════════════════════════════════════════════
# A FITA — a solucao de referencia, quadro a quadro
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **Por que isto existe** (pedido do dono, 11/09/2026): *"o painel deveria ao
# menos exibir a solucao de gabarito, lance por lance. Olhando so o JSON dos
# lances fica muito dificil para mim visualizar isso."*
#
# ⛔ **E por que ele NAO reproduz os lances:** aplicar `21x30x23` a uma posicao e
# trabalho do motor, e a imagem da API nao o importa — ela nao instala numpy, e
# nao vai instalar por causa de uma pagina interna. Escrever as regras aqui seria
# a **segunda implementacao**, que e o defeito que este projeto mais persegue.
#
# Entao cada jogo entrega o quadro da maneira que lhe e natural:
#
#   · **damas** — o job grava a FEN depois de cada lance (`js_solucao.posicoes`),
#     porque e ele quem tem o motor;
#   · **Pontinhos** — a posicao **e** a lista de lances, entao o quadro k e a
#     concatenacao dos lances iniciais com os k primeiros do gabarito. ⚠️ Nenhuma
#     regra e aplicada: quem decide a posse das caixas ja e `_donos_das_caixas`,
#     que desenha a posicao inicial desde o primeiro dia.
#
# ⚠️ **E desde 02/10/2026 as damas mostram o LANCE, e nao so o resultado**
# (pedido do dono: *"Se no jogo da Dama voce conseguir exibir no tabuleiro o
# tracejado do lance e as pecas condenadas, como mostra nos replay e no poder
# voltar jogada, me ajudaria demais"*). Cada quadro de damas e a posicao de
# ANTES do lance, com o trajeto tracejado e as condenadas marcadas; o ultimo
# quadro e a posicao final. As condenadas saem da diferenca entre a FEN de
# antes e a de depois (`capturadas_no_lance`) — fotografias que o motor
# gravou, e nenhuma regra e recalculada aqui.
#
# ⚠️ **A mesma fita desenha a partida de quem jogou** (o raio-x do painel):
# o log das damas grava a FEN de antes de cada lance (`co_fen_antes`), e o do
# Pontinhos grava a sequencia de tracos. `fita_da_partida` so traduz o log
# para o vocabulario do gabarito.


#: Os rotulos de cada lado, no gabarito: quem resolve e "voce".
ROTULOS_DO_GABARITO = ("voce", "adversario")

#: E na partida de alguem: a pessoa e a CPU.
ROTULOS_DA_PARTIDA = ("jogador", "CPU")


def _quadros(
    co_formato: str,
    js_posicao_inicial: Mapping[str, Any],
    lances: list[Mapping[str, Any]],
    *,
    fens_depois: Optional[list[Optional[str]]],
    n_chave: Any,
    rotulos: tuple[str, str],
    co_variante: Optional[str] = None,
    js_chegada: Optional[Mapping[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Os quadros de uma sequencia de lances — gabarito ou partida de alguem.

    Args:
        co_formato: `fen` ou `sequencia_lances`.
        js_posicao_inicial: a posicao publicada do desafio.
        lances: `[{"lance", "jogador" (+1/-1), "co_acao"?}]`, na ordem.
        fens_depois: so nas damas — a FEN depois de cada lance, alinhada com
            `lances`. `None` num item = nao se sabe (o ultimo lance de uma
            partida, que nao tem "proximo" de onde ler).
        n_chave: o numero do lance que cumpre o objetivo (1-based).
        rotulos: `(lado de quem resolve, o outro)`.
        co_variante: o tamanho do tabuleiro do Pontinhos. ⚠️ Todos os quadros
            saem do MESMO tamanho; deduzido de cada um, o quadro de cedo
            (menos tracos) sairia menor que o do fim.
        js_chegada: a linha de chegada do desafio. No Quatro, o quadro do lance
            que cumpre o objetivo contorna o feito com ela (T154); nos outros
            jogos ainda nao e usada.

    Returns:
        Os quadros, cada um `{"n", "tipo", "titulo", "lance", "jogador",
        "de_quem", "chave", "errou_de_proposito", "svg"}` — `tipo` e
        `inicio`, `lance` ou `final`.
    """
    # ⚠️ QUEM RESOLVE O DESAFIO E QUEM JOGA PRIMEIRO — a mesma definicao que o
    # julgamento usa (`julgar(..., jogador=vez_de)`). Ver a nota historica de
    # 11/09/2026: o painel chamou de "adversario" o primeiro lance da propria
    # pessoa, porque o lado estava fixo em vez de vir de `vez_de`.
    solucionador = js_posicao_inicial.get("vez_de")
    # ⚠️ O xadrez nao tem `vez_de`: quem resolve e a `cor_da_pessoa`, e no
    # gabarito e no log do desafio o lado dela e sempre o `+1` (o J1).
    if solucionador is None and eh_do_xadrez(js_posicao_inicial):
        solucionador = 1

    def de_quem(jogador: Any) -> str:
        if solucionador is None or jogador is None:
            return "?"
        return rotulos[0] if jogador == solucionador else rotulos[1]

    def base(indice: int, lance: Mapping[str, Any]) -> dict[str, Any]:
        """Os campos que todo quadro de lance tem, nos dois jogos."""
        notacao = str(lance.get("lance", ""))
        return {
            "n": indice,
            "tipo": "lance",
            "titulo": notacao,
            "lance": notacao,
            "jogador": lance.get("jogador"),
            "de_quem": de_quem(lance.get("jogador")),
            "chave": indice == n_chave,
            # ⚠️ A CPU jogou fora do melhor lance de proposito (o epsilon do
            # nivel). Um desafio que so se resolve por causa disto e fragil.
            "errou_de_proposito": lance.get("co_acao") == "cnn_epsilon_aleatorio",
        }

    if co_formato == "fen":
        fen_inicial = js_posicao_inicial.get("fen")
        if not isinstance(fen_inicial, str) or fens_depois is None:
            return []
        if eh_do_xadrez(js_posicao_inicial):
            return _quadros_do_xadrez(js_posicao_inicial, lances, fens_depois, base)
        quadros: list[dict[str, Any]] = []
        fen_antes: Optional[str] = fen_inicial
        for indice, (lance, fen_depois) in enumerate(zip(lances, fens_depois), 1):
            quadro = base(indice, lance)
            trajeto = casas_do_lance(quadro["lance"])
            condenadas: dict[int, Optional[int]] = {}
            if fen_antes and fen_depois:
                condenadas = ordem_das_capturas(
                    trajeto, capturadas_no_lance(fen_antes, fen_depois)
                )
            quadro["svg"] = damas(
                {"fen": fen_antes or ""},
                numerar=True,
                trajeto=trajeto,
                condenadas=condenadas,
            )
            quadros.append(quadro)
            fen_antes = fen_depois
        # O quadro FINAL: a posicao depois do ultimo lance, quando se sabe.
        if fen_antes:
            quadros.append(
                {
                    "n": len(lances) + 1,
                    "tipo": "final",
                    "titulo": "posicao final",
                    "lance": None,
                    "jogador": None,
                    "de_quem": None,
                    "chave": False,
                    "errou_de_proposito": False,
                    "svg": damas({"fen": fen_antes}, numerar=True),
                }
            )
        return quadros

    if co_formato == "sequencia_lances":
        quadros = [
            {
                "n": 0,
                "tipo": "inicio",
                "titulo": "posicao publicada",
                "lance": None,
                "jogador": None,
                "de_quem": None,
                "chave": False,
                "errou_de_proposito": False,
                "svg": posicao(
                    co_formato,
                    js_posicao_inicial,
                    numerar=True,
                    maior=True,
                    co_variante=co_variante,
                ),
            }
        ]
        iniciais = [
            l
            for l in (js_posicao_inicial.get("lances") or [])
            if isinstance(l, Mapping)
        ]
        for indice, lance in enumerate(lances, start=1):
            quadro = base(indice, lance)
            if eh_do_quatro(js_posicao_inicial):
                # ⚠️ O Quatro: a posicao publicada mais os `indice` primeiros
                # lances, montada pelo arbitro (ver o bloco do Quatro).
                quadro["svg"] = quatro(
                    js_posicao_inicial,
                    lances_extras=[str(l.get("lance", "")) for l in lances[:indice]],
                    destaque=quadro["lance"],
                    maior=True,
                    # ⚠️ So o quadro-chave leva a chegada: e nele que o feito
                    # aconteceu (T154). `{}` e nao `None` quando o desafio nao
                    # a trouxe, para a linha vencedora ainda ser contornada.
                    chegada=(js_chegada or {}) if quadro["chave"] else None,
                )
                quadros.append(quadro)
                continue
            # ⚠️ Nenhuma regra e aplicada: a posicao do Pontinhos E a lista de
            # tracos, e quem decide a posse das caixas e `_donos_das_caixas`.
            ate_aqui = iniciais + lances[:indice]
            quadro["svg"] = pontinhos(
                {**js_posicao_inicial, "lances": ate_aqui},
                # Maior que a miniatura da fila porque leva texto: com 46 px os
                # rotulos das arestas se encostam.
                lado_px=58,
                numerar=True,
                destaque=quadro["lance"],
                co_variante=co_variante,
            )
            quadros.append(quadro)
        return quadros

    return []


def fita_da_solucao(
    co_formato: str,
    js_posicao_inicial: Mapping[str, Any] | None,
    js_solucao: Mapping[str, Any] | None,
    *,
    co_variante: Optional[str] = None,
    js_chegada: Optional[Mapping[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Os quadros da solucao de referencia (o gabarito).

    `co_variante` e a do desafio: no Pontinhos, o tamanho do tabuleiro.
    `js_chegada` e a linha de chegada: no Quatro, o feito sai contornado no
    quadro do `lance_chave` (T154).

    Returns:
        Os quadros (ver `_quadros`). ⛔ **Lista vazia quando nao da para montar**
        — e quem chama explica o motivo ao dono, em vez de desenhar meia
        sequencia.

    ⚠️ **Desafio de damas gerado antes de 11/09/2026 nao tem `posicoes`**, e o
    correto e devolver vazio: uma sequencia com buraco desenharia um salto como
    se fosse um lance, e a curadoria aprovaria uma solucao que nao existe.
    """
    js_posicao_inicial = js_posicao_inicial or {}
    js_solucao = js_solucao or {}
    lances = [l for l in (js_solucao.get("lances") or []) if isinstance(l, Mapping)]
    if not lances:
        return []

    fens_depois: Optional[list[Optional[str]]] = None
    if co_formato == "fen":
        posicoes = {
            p.get("n"): p.get("fen")
            for p in (js_solucao.get("posicoes") or [])
            if isinstance(p, Mapping)
        }
        if len(posicoes) != len(lances):
            return []
        fens_depois = [posicoes.get(n) for n in range(1, len(lances) + 1)]
        if any(f is None for f in fens_depois):
            return []

    return _quadros(
        co_formato,
        js_posicao_inicial,
        lances,
        fens_depois=fens_depois,
        n_chave=js_solucao.get("lance_chave"),
        rotulos=ROTULOS_DO_GABARITO,
        co_variante=co_variante,
        js_chegada=js_chegada,
    )


def fita_da_partida(
    co_formato: str,
    js_posicao_inicial: Mapping[str, Any] | None,
    lances_do_log: Sequence[Mapping[str, Any]],
    *,
    nu_lance_cumpre_desafio: Optional[int] = None,
    co_variante: Optional[str] = None,
    js_chegada: Optional[Mapping[str, Any]] = None,
) -> list[dict[str, Any]]:
    """Os quadros da partida de UMA pessoa — o raio-x do painel (02/10/2026).

    Args:
        co_formato: o formato da posicao publicada.
        js_posicao_inicial: a posicao publicada do desafio.
        lances_do_log: as linhas de `quadro.SQL_LANCES`, em ordem:
            `{"nu_ordem", "nu_jogador" (1 ou 2), "co_lance", "co_fen_antes"}`.
            ⚠️ **O log comeca DEPOIS da posicao publicada** (o lance 1 e o
            primeiro que a pessoa fez), e o jogador vem como 1/2 — o 2 e o
            `-1` do vocabulario do gabarito.
        nu_lance_cumpre_desafio: o lance em que o objetivo foi cumprido.
        co_variante: a variante do desafio (o tamanho, no Pontinhos).
        js_chegada: a linha de chegada do desafio; no Quatro, o feito sai
            contornado no quadro do `nu_lance_cumpre_desafio` (T154).

    ⚠️ **Nas damas a FEN de DEPOIS de um lance e a de ANTES do seguinte** —
    o log so guarda a de antes. O ultimo lance fica sem "depois", e por isso
    sem condenadas marcadas e sem quadro final: o que nao se sabe nao se desenha.
    """
    js_posicao_inicial = js_posicao_inicial or {}
    lances = [
        {
            "lance": linha.get("co_lance"),
            "jogador": 1 if linha.get("nu_jogador") == 1 else -1,
        }
        for linha in lances_do_log
        if linha.get("co_lance")
    ]
    if not lances:
        return []

    fens_depois: Optional[list[Optional[str]]] = None
    if co_formato == "fen":
        antes = [linha.get("co_fen_antes") for linha in lances_do_log if linha.get("co_lance")]
        # O "depois" do lance k e o "antes" do lance k+1; o ultimo nao tem.
        fens_depois = list(antes[1:]) + [None]
        # ⚠️ Se o log trouxer a FEN de antes do primeiro lance, ela e a fonte
        # mais fiel do inicio (a posicao publicada pode ter sido semeada
        # noutra ordem de blocos); senao vale a publicada.
        if antes and antes[0]:
            js_posicao_inicial = {**js_posicao_inicial, "fen": antes[0]}

    return _quadros(
        co_formato,
        js_posicao_inicial,
        lances,
        fens_depois=fens_depois,
        n_chave=nu_lance_cumpre_desafio,
        rotulos=ROTULOS_DA_PARTIDA,
        co_variante=co_variante,
        js_chegada=js_chegada,
    )
