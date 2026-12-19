"""O tabuleiro do gamão em SVG, para a Gestão do Desafio do Dia (T085 da spec 014).

É o irmão dos desenhos de `desenho.py` (Pontinhos, damas, Quatro, xadrez), num
arquivo próprio porque aquele já passou das duas mil linhas. Desenha uma posição e
a FITA: o gabarito, ou a partida de alguém, um tabuleiro por vez.

═══════════════════════════════════════════════════════════════════════════
⚠️ ISTO É DESENHO, E NÃO REGRA
═══════════════════════════════════════════════════════════════════════════

O motor do gamão é um executável em Rust, que a imagem da API não tem. Tudo o que
aparece aqui foi GRAVADO por quem tem o motor (o job ou o aplicativo): a posição de
antes de cada vez, a de depois, os dados e os movimentos. A pedra comida sai da
comparação entre as duas posições gravadas, e não de uma regra refeita aqui.

═══════════════════════════════════════════════════════════════════════════
POR QUE NÃO É O WIDGET DO APLICATIVO
═══════════════════════════════════════════════════════════════════════════

Esta página também é servida pelo Railway, em HTML puro, e os outros jogos já se
desenham assim. O replay (`painel/`, em Flutter) é quem usa o `TabuleiroGamao` do
aplicativo. Para os dois nunca mostrarem tabuleiros diferentes, as medidas daqui são
as de `geometria_do_tabuleiro_gamao.dart` e as cores, as do tema claro;
`tests/unitarios/test_desenho_gamao_no_painel.py` lê os arquivos do aplicativo e
confere uma por uma.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Callable, Mapping, Optional, Sequence

from api.desafios.painel.gabarito_gamao import lugares_do_texto

# ── As medidas do aplicativo, em escala 1 (`geometria_do_tabuleiro_gamao.dart`) ──
ALTURA_DA_FILEIRA = 44.0
COMPRIMENTO_DA_FILEIRA = 163.0
VAO_ENTRE_AS_COLUNAS = 12.0
ALTURA_DO_MEIO = 38.0
ALTURA_DA_BANDEJA = 20.0
DIAMETRO_DA_PEDRA = 35.0

#: O campo inteiro: as duas colunas e o vão; as 12 fileiras, o meio e a bandeja.
LARGURA = 2 * COMPRIMENTO_DA_FILEIRA + VAO_ENTRE_AS_COLUNAS
ALTURA = 12 * ALTURA_DA_FILEIRA + ALTURA_DO_MEIO + ALTURA_DA_BANDEJA

#: A faixa de madeira em volta do campo (a borda e o respiro da moldura do app).
MOLDURA = 11.0

# ── As cores do tema claro (`cores_tabuleiro_gamao.dart`, `app_colors.dart`) ─────
CAMPO = "#F4EBD9"
TRIANGULO_IMPAR = "#C49A66"
TRIANGULO_PAR = "#E2CBA4"
MEIO = "#CDB089"
BANDEJA = "#E8DAC2"
AZUL = "#2A6F8E"
AZUL_ESCURO = "#17475D"
VERMELHO = "#C84B31"
VERMELHO_ESCURO = "#8C3320"
MADEIRA_ESC = "#5E3D22"
OURO = "#D9A441"
CREME = "#FBF8F1"

#: As pintas de cada número do dado, em frações do lado (`dado_gamao.dart`).
_PINTAS = {
    1: ((0.5, 0.5),),
    2: ((0.28, 0.28), (0.72, 0.72)),
    3: ((0.27, 0.27), (0.5, 0.5), (0.73, 0.73)),
    4: ((0.28, 0.28), (0.72, 0.28), (0.28, 0.72), (0.72, 0.72)),
    5: ((0.27, 0.27), (0.73, 0.27), (0.5, 0.5), (0.27, 0.73), (0.73, 0.73)),
    6: ((0.28, 0.25), (0.72, 0.25), (0.28, 0.5), (0.72, 0.5), (0.28, 0.75), (0.72, 0.75)),
}

#: Um ponto do desenho: `(x, y)`, com a origem no canto de cima à esquerda do campo.
Ponto = tuple[float, float]


def _cores(jogador: int) -> tuple[str, str]:
    """A cor e a borda das pedras: `+1` azul (quem resolve), `-1` vermelho."""
    return (AZUL, AZUL_ESCURO) if jogador == 1 else (VERMELHO, VERMELHO_ESCURO)


# ═══════════════════════════════════════════════════════════════════════════
# Onde fica cada coisa
# ═══════════════════════════════════════════════════════════════════════════


def _topo_da_fileira(triangulo: int) -> float:
    """O `y` de cima da fileira: 12 e 13 no alto, 1 e 24 embaixo, o meio no meio."""
    linha = 12 - triangulo if triangulo <= 12 else triangulo - 13
    return linha * ALTURA_DA_FILEIRA + (ALTURA_DO_MEIO if linha >= 6 else 0)


def centro_da_pedra(triangulo: int, k: int, quantas: int) -> Ponto:
    """O centro da pedra `k` (0 = a da borda) numa fileira com `quantas` pedras.

    Até cinco, o passo é fixo; da sexta em diante as pedras se encavalam para caber.
    """
    livre = COMPRIMENTO_DA_FILEIRA - DIAMETRO_DA_PEDRA - 4
    passo = livre / 4 if quantas <= 5 else max(livre / (quantas - 1), 8)
    distancia = DIAMETRO_DA_PEDRA / 2 + 2 + k * passo
    # De 1 a 12 a fileira encosta na borda da direita; de 13 a 24, na da esquerda.
    x = LARGURA - distancia if triangulo <= 12 else distancia
    return x, _topo_da_fileira(triangulo) + ALTURA_DA_FILEIRA / 2


def centro_no_meio(jogador: int, k: int, quantas: int) -> Ponto:
    """O centro da pedra `k` de `jogador` no meio: azul à esquerda, vermelho à direita."""
    visiveis = max(1, min(quantas, 4))
    passo = 22.0 if visiveis <= 2 else 27.0 / (visiveis - 1)
    recuo = 24 + k * passo
    return (recuo if jogador == 1 else LARGURA - recuo), 6 * ALTURA_DA_FILEIRA + ALTURA_DO_MEIO / 2


def _centro_da_bandeja(jogador: int) -> Ponto:
    """O centro da bandeja das pedras tiradas: a do azul é a da direita."""
    return LARGURA * (0.75 if jogador == 1 else 0.25), ALTURA - ALTURA_DA_BANDEJA / 2


# ═══════════════════════════════════════════════════════════════════════════
# O que a posição diz
# ═══════════════════════════════════════════════════════════════════════════


def _pilhas(lido: Mapping[str, Any]) -> dict[int, tuple[int, int]]:
    """`{triângulo: (dono, quantas)}`, com `+1` para o azul e `-1` para o vermelho."""
    return {t: (1, n) for t, n in lido["suas"]} | {t: (-1, n) for t, n in lido["dele"]}


def comidas_na_vez(
    antes: str, depois: Optional[str], jogador: int, movimentos: Sequence[str]
) -> tuple[str, ...]:
    """Os triângulos onde a vez comeu uma pedra, lidos das duas posições gravadas.

    Comeu quem foi parar num lugar que, ANTES da vez, tinha uma pedra do outro, se
    depois dela o outro tem mais pedras no meio. Quem decidiu que o lugar podia ser
    ocupado foi o motor.
    """
    a, d = lugares_do_texto(antes), lugares_do_texto(depois or "")
    if not a or not d:
        return ()
    outro = 1 if jogador == 1 else 0  # o índice do adversário em `meio` (azul, vermelho)
    if d["meio"][outro] <= a["meio"][outro]:
        return ()
    pilhas = _pilhas(a)
    # `dict.fromkeys` tira repetidos guardando a ordem: duas pedras podem parar no
    # mesmo triângulo, e a comida foi uma só.
    chegadas = dict.fromkeys(m.split("-")[1] for m in movimentos)
    return tuple(p for p in chegadas if p.isdigit() and pilhas.get(int(p), (0, 0))[0] == -jogador)


def titulo_da_vez(dados: Sequence[int], movimentos: Sequence[str], comidas: Sequence[str]) -> str:
    """A vez em palavras, para a legenda: os dados e o que aconteceu.

    Sem acentos, como todo o texto desta página.
    """
    saiu = " e ".join(str(d) for d in dados)
    if not movimentos:
        feito = "sem jogada, a vez passou"
    else:
        feito = f"{len(movimentos)} movimento" + ("s" if len(movimentos) > 1 else "")
        if comidas:
            feito += f", comeu {len(comidas)}"
        tiradas = sum(1 for m in movimentos if m.endswith("-f"))
        if tiradas:
            feito += f", tirou {tiradas}"
    return f"{saiu}: {feito}" if saiu else feito


# ═══════════════════════════════════════════════════════════════════════════
# O desenho, peça a peça
# ═══════════════════════════════════════════════════════════════════════════


def _campo() -> list[str]:
    """A madeira, as retas finais tingidas, os 24 triângulos, o meio e a bandeja."""
    y_meio = 6 * ALTURA_DA_FILEIRA
    y_bandeja = ALTURA - ALTURA_DA_BANDEJA
    y_final = y_meio + ALTURA_DO_MEIO
    altura_final = 6 * ALTURA_DA_FILEIRA
    direita = COMPRIMENTO_DA_FILEIRA + VAO_ENTRE_AS_COLUNAS
    partes = [
        f'<rect x="{-MOLDURA}" y="{-MOLDURA}" width="{LARGURA + 2 * MOLDURA}" '
        f'height="{ALTURA + 2 * MOLDURA}" rx="14" fill="{MADEIRA_ESC}"/>',
        f'<rect width="{LARGURA}" height="{ALTURA}" rx="5" fill="{CAMPO}"/>',
        # A reta final de cada um, na cor dele: a do azul, embaixo à direita.
        f'<rect x="{direita}" y="{y_final}" width="{COMPRIMENTO_DA_FILEIRA}" '
        f'height="{altura_final}" fill="{AZUL}" opacity="0.13"/>',
        f'<rect x="0" y="{y_final}" width="{COMPRIMENTO_DA_FILEIRA}" '
        f'height="{altura_final}" fill="{VERMELHO}" opacity="0.10"/>',
    ]
    for n in range(1, 25):
        topo = _topo_da_fileira(n)
        base, ponta = (LARGURA, direita + 3) if n <= 12 else (0, COMPRIMENTO_DA_FILEIRA - 3)
        partes.append(
            f'<polygon points="{base},{topo} {ponta},{topo + ALTURA_DA_FILEIRA / 2} '
            f'{base},{topo + ALTURA_DA_FILEIRA}" '
            f'fill="{TRIANGULO_IMPAR if n % 2 else TRIANGULO_PAR}" '
            f'stroke="{MADEIRA_ESC}" stroke-opacity="0.28"/>'
        )
    partes.append(f'<rect y="{y_meio}" width="{LARGURA}" height="{ALTURA_DO_MEIO}" fill="{MEIO}"/>')
    partes.append(f'<rect y="{y_bandeja}" width="{LARGURA}" height="{ALTURA_DA_BANDEJA}" fill="{BANDEJA}"/>')
    # `M` move a caneta, `H` e `V` riscam na horizontal e na vertical.
    partes.append(
        f'<path d="M0 {y_bandeja}H{LARGURA}M{LARGURA / 2} {y_bandeja + 4}V{ALTURA - 4}" '
        f'stroke="{MADEIRA_ESC}" stroke-opacity="0.4" stroke-width="1.5"/>'
    )
    return partes


def _pedra(centro: Ponto, jogador: int, numero: Optional[int] = None) -> str:
    """Uma pedra, com o número da pilha quando ela passa do que se conta de relance."""
    x, y = centro
    cor, borda = _cores(jogador)
    raio = DIAMETRO_DA_PEDRA / 2
    disco = (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{raio - 1.2:.1f}" fill="{cor}" '
        f'stroke="{borda}" stroke-width="2.4"/>'
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{raio * 0.6:.1f}" fill="none" '
        f'stroke="{borda}" stroke-opacity="0.55"/>'
    )
    if numero is None:
        return disco
    return disco + (
        f'<text x="{x:.1f}" y="{y + 5.5:.1f}" text-anchor="middle" font-size="16" '
        f'font-weight="800" fill="#FFFFFF">{numero}</text>'
    )


def _aro(centro: Ponto, cor: str, *, raio: float, espessura: float, traco: str = "") -> str:
    """Um círculo só de contorno (a pedra que sai, a vaga da chegada)."""
    tracejado = f' stroke-dasharray="{traco}"' if traco else ""
    return (
        f'<circle cx="{centro[0]:.1f}" cy="{centro[1]:.1f}" r="{raio}" fill="none" '
        f'stroke="{cor}" stroke-width="{espessura}"{tracejado}/>'
    )


def _dados_no_meio(dados: Sequence[int], jogador: int) -> list[str]:
    """Os dados da vez no centro, na cor de quem rolou. Iguais, a mesa mostra quatro."""
    if not dados:
        return []
    na_mesa = [*dados, *dados] if len(dados) == 2 and dados[0] == dados[1] else list(dados)
    lado, vao = 27.0, 6.0
    cor, borda = _cores(jogador)
    x = (LARGURA - len(na_mesa) * lado - (len(na_mesa) - 1) * vao) / 2
    y = 6 * ALTURA_DA_FILEIRA + (ALTURA_DO_MEIO - lado) / 2
    partes = []
    for valor in na_mesa:
        partes.append(
            f'<rect class="dado" x="{x:.1f}" y="{y:.1f}" width="{lado}" height="{lado}" rx="6.5" '
            f'fill="{cor}" stroke="{borda}" stroke-width="2"/>'
        )
        partes += [
            f'<circle cx="{x + px * lado:.1f}" cy="{y + py * lado:.1f}" r="2.7" fill="{CREME}"/>'
            for px, py in _PINTAS.get(valor, ())
        ]
        x += lado + vao
    return partes


def _pontas_dos_movimentos(
    lido: Mapping[str, Any], jogador: int, movimentos: Sequence[str]
) -> list[tuple[Ponto, Ponto, bool]]:
    """Cada movimento em dois pontos: `(saída, chegada, a pedra já estava lá)`.

    A posição desenhada é a de ANTES da vez. Duas pedras que saem do mesmo lugar são
    a de cima e a seguinte; a mesma pedra que anda duas vezes sai de onde parou (o
    3º valor é falso, e ela não ganha o aro de saída outra vez).
    """
    pilhas = _pilhas(lido)
    indice = 0 if jogador == 1 else 1
    saidas: Counter[str] = Counter()
    chegadas: Counter[str] = Counter()
    paradas: dict[str, list[Ponto]] = {}
    pontas = []
    for movimento in movimentos:
        de, para = movimento.split("-")
        # ── A saída ──
        if paradas.get(de):
            origem, estava_la = paradas[de].pop(), False
        elif de == "m":
            quantas = lido["meio"][indice]
            k = max(0, min(quantas, 4) - 1 - saidas[de])
            origem, estava_la = centro_no_meio(jogador, k, quantas), True
        else:
            quantas = pilhas.get(int(de), (jogador, 1))[1]
            k = max(0, quantas - 1 - saidas[de])
            origem, estava_la = centro_da_pedra(int(de), k, quantas), True
        saidas[de] += 1
        # ── A chegada: a próxima vaga da fileira (sobre a comida, a primeira) ──
        if para == "f":
            destino = _centro_da_bandeja(jogador)
        else:
            dono, quantas = pilhas.get(int(para), (jogador, 0))
            ja_la = (quantas if dono == jogador else 0) + chegadas[para]
            destino = centro_da_pedra(int(para), ja_la, ja_la + 1)
            paradas.setdefault(para, []).append(destino)
        chegadas[para] += 1
        pontas.append((origem, destino, estava_la))
    return pontas


def _seta(origem: Ponto, destino: Ponto) -> str:
    """O caminho de uma pedra: tracejado sobre um fundo claro, com a ponta no fim."""
    (ox, oy), (dx, dy) = origem, destino
    comprimento = max(math.hypot(dx - ox, dy - oy), 1.0)
    # O versor (a direção, com comprimento 1): recua a ponta para perto da borda.
    ux, uy = (dx - ox) / comprimento, (dy - oy) / comprimento
    recuo = DIAMETRO_DA_PEDRA * 0.3
    px, py = dx - ux * recuo, dy - uy * recuo
    # A linha acaba na base da ponta, para não sair por dentro dela.
    bx, by = px - ux * 12, py - uy * 12
    linha = f'x1="{ox:.1f}" y1="{oy:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke-linecap="round"'
    # `(-uy, ux)` é a perpendicular: abre a base do triângulo da ponta.
    return (
        f'<line {linha} stroke="{CREME}" stroke-width="6.5" opacity="0.85"/>'
        f'<line class="caminho" {linha} stroke="{MADEIRA_ESC}" stroke-width="3" stroke-dasharray="7 5"/>'
        f'<polygon points="{px:.1f},{py:.1f} {bx - uy * 7.5:.1f},{by + ux * 7.5:.1f} '
        f'{bx + uy * 7.5:.1f},{by - ux * 7.5:.1f}" fill="{MADEIRA_ESC}" stroke="{CREME}"/>'
    )


def _xis(centro: Ponto) -> str:
    """O × da pedra comida, claro com contorno escuro, para aparecer sobre a cor dela."""
    x, y = centro
    b = 9
    forma = (
        f"M{x - b:.1f} {y - b:.1f}L{x + b:.1f} {y + b:.1f}"
        f"M{x - b:.1f} {y + b:.1f}L{x + b:.1f} {y - b:.1f}"
    )
    return (
        f'<path d="{forma}" stroke="{MADEIRA_ESC}" stroke-width="7.5" stroke-linecap="round"/>'
        f'<path class="comida" d="{forma}" stroke="{CREME}" stroke-width="4" stroke-linecap="round"/>'
    )


def _centros_das_marcadas(lido: Mapping[str, Any], marcadas: Sequence[str]) -> list[Ponto]:
    """Onde pôr a estrela das pedras marcadas, que são sempre de quem resolve.

    O motor escreve `8` para a de cima da pilha e `8+1` para a que tem uma pedra por
    cima. Lugar sem pedra azul não ganha estrela, nem a pedra já tirada (`f`).
    """
    pilhas = _pilhas(lido)
    centros: list[Ponto] = []
    for marcada in marcadas:
        # `partition` corta no primeiro `+`; sem ele, a altura vem vazia (= 0).
        lugar, _, altura = str(marcada).partition("+")
        por_cima = int(altura or 0)
        if lugar == "m":
            quantas = lido["meio"][0]
            # No meio só aparecem até quatro pedras.
            k = min(quantas, 4) - 1 - por_cima
            if k >= 0:
                centros.append(centro_no_meio(1, k, quantas))
        elif lugar.isdigit():
            dono, quantas = pilhas.get(int(lugar), (0, 0))
            k = quantas - 1 - por_cima
            if dono == 1 and k >= 0:
                centros.append(centro_da_pedra(int(lugar), k, quantas))
    return centros


# ═══════════════════════════════════════════════════════════════════════════
# O tabuleiro e a fita
# ═══════════════════════════════════════════════════════════════════════════


def tabuleiro(
    texto: str,
    *,
    escala: float = 0.62,
    jogador: int = 1,
    dados: Sequence[int] = (),
    movimentos: Sequence[str] = (),
    comidas: Sequence[str] = (),
    marcadas: Sequence[str] = (),
) -> str:
    """Desenha uma posição do gamão.

    Args:
        texto: a posição, na língua do motor (a chave `fen` do desafio).
        escala: o tamanho; 1 é o tabuleiro do celular de 390 px.
        jogador: de quem é a vez mostrada (`+1` azul, `-1` vermelho).
        dados: os dados da vez, no meio do tabuleiro.
        movimentos: o que VAI ser jogado nesta posição (`13-8`, `m-20`, `3-f`):
            aro dourado na pedra que sai e uma seta até onde ela para.
        comidas: os triângulos com a pedra que a vez come (ganham um ×).
        marcadas: os lugares das pedras marcadas do desafio "escapar".

    Returns:
        O `<svg>`, ou o aviso desenhado quando o texto não se lê.
    """
    lido = lugares_do_texto(texto)
    if not lido:
        # Importado aqui dentro: `desenho.py` importa este módulo, e no topo os
        # dois se esperariam.
        from api.desafios.painel.desenho import _svg_vazio

        return _svg_vazio("posicao de gamao ilegivel")

    raio = DIAMETRO_DA_PEDRA / 2
    partes = _campo()

    # As pedras tiradas, de perfil: uma lâmina por pedra, cada lado na sua bandeja.
    for indice, dono in ((0, 1), (1, -1)):
        cor, borda = _cores(dono)
        for k in range(lido["fora"][indice]):
            x = LARGURA - 14 - k * 6.4 if dono == 1 else 9 + k * 6.4
            partes.append(
                f'<rect class="tirada" x="{x:.1f}" y="{ALTURA - ALTURA_DA_BANDEJA + 3}" width="5" '
                f'height="{ALTURA_DA_BANDEJA - 6}" rx="2" fill="{cor}" stroke="{borda}"/>'
            )

    for n, (dono, quantas) in sorted(_pilhas(lido).items()):
        for k in range(quantas):
            numero = quantas if k == quantas - 1 and quantas > 5 else None
            partes.append(_pedra(centro_da_pedra(n, k, quantas), dono, numero))
    for indice, dono in ((0, 1), (1, -1)):
        quantas = lido["meio"][indice]
        visiveis = min(quantas, 4)
        for k in range(visiveis):
            numero = quantas if k == visiveis - 1 and quantas > 2 else None
            partes.append(_pedra(centro_no_meio(dono, k, quantas), dono, numero))

    for x, y in _centros_das_marcadas(lido, marcadas):
        partes.append(
            f'<text class="marcada" x="{x:.1f}" y="{y + 7.5:.1f}" text-anchor="middle" '
            f'font-size="22" fill="{OURO}" stroke="{MADEIRA_ESC}" stroke-width="0.8">&#9733;</text>'
        )

    partes += _dados_no_meio(dados, jogador)
    for lugar in comidas:
        partes.append(_xis(centro_da_pedra(int(lugar), 0, 1)))
    pontas = _pontas_dos_movimentos(lido, jogador, movimentos)
    for movimento, (origem, destino, estava_la) in zip(movimentos, pontas):
        if estava_la:
            partes.append(_aro(origem, OURO, raio=raio + 1.5, espessura=3.5))
        # Na bandeja a pedra fica de perfil: o círculo da vaga só a cobriria.
        if not movimento.endswith("-f"):
            partes.append(_aro(destino, MADEIRA_ESC, raio=raio, espessura=2, traco="4 3"))
        partes.append(_seta(origem, destino))

    largura, altura = LARGURA + 2 * MOLDURA, ALTURA + 2 * MOLDURA
    return (
        f'<svg class="gamao" viewBox="{-MOLDURA} {-MOLDURA} {largura} {altura}" '
        f'width="{largura * escala:.0f}" height="{altura * escala:.0f}" role="img" '
        'aria-label="tabuleiro de gamao, azul e voce">' + "".join(partes) + "</svg>"
    )


def quadros(
    js_posicao_inicial: Mapping[str, Any],
    lances: Sequence[Mapping[str, Any]],
    posicoes_depois: Sequence[Optional[str]],
    base: Callable[[int, Mapping[str, Any]], dict[str, Any]],
) -> list[dict[str, Any]]:
    """A fita do gamão: cada quadro é a posição de ANTES da vez, como nas damas.

    Args:
        js_posicao_inicial: a posição publicada do desafio.
        lances: uma vez por item: `lance` (os movimentos; vazio = a vez passou),
            `jogador`, `dados` e, quando quem chama sabe, `marcadas` (onde estavam
            as pedras marcadas antes da vez).
        posicoes_depois: a posição depois de cada vez; `None` = não se sabe.
        base: a função de `desenho._quadros` que faz os campos comuns do quadro.
    """
    atual: Optional[str] = js_posicao_inicial.get("fen")
    publicadas = js_posicao_inicial.get("marcadas") or ()
    fita: list[dict[str, Any]] = []
    for n, (lance, depois) in enumerate(zip(lances, posicoes_depois), 1):
        quadro = base(n, lance)
        jogador = -1 if lance.get("jogador") == -1 else 1
        movimentos = [m for m in str(lance.get("lance") or "").split(",") if m]
        dados = [int(d) for d in lance.get("dados") or () if d]
        comidas = comidas_na_vez(atual or "", depois, jogador, movimentos)
        quadro["titulo"] = titulo_da_vez(dados, movimentos, comidas)
        quadro["svg"] = tabuleiro(
            atual or "",
            jogador=jogador,
            dados=dados,
            movimentos=movimentos,
            comidas=comidas,
            # ⚠️ Só o motor sabe para onde a marcada foi: sem quem diga, a estrela
            # aparece no 1º quadro, que é a posição publicada, e em nenhum outro.
            marcadas=lance.get("marcadas", publicadas if n == 1 else ()),
        )
        fita.append(quadro)
        if depois is None:
            # O último lance do log de alguém: não se sabe o que veio depois.
            return fita
        atual = depois
    if atual:
        fita.append(
            {
                "n": len(lances) + 1,
                "tipo": "final",
                "titulo": "posicao final",
                "lance": None,
                "jogador": None,
                "de_quem": None,
                "chave": False,
                "errou_de_proposito": False,
                "svg": tabuleiro(atual),
            }
        )
    return fita
