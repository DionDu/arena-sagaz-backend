"""Os FEITOS do gamão: as medidas de uma tentativa de desafio (spec 014, T049;
`contracts/desafio-gamao.md` §4; research.md R-29).

═══════════════════════════════════════════════════════════════════════════
O QUE ESTE ARQUIVO MEDE, E DE QUEM
═══════════════════════════════════════════════════════════════════════════

Números lidos dos FATOS de cada vez, que outros transformam em objetivo cumprido e
em XP. ⚠️ Aqui não há XP nenhum: medida é medida, e quem converte é a coleção.

A **pessoa** é o J1: a posição publicada vem sempre com a vez dela (`/1` no fim,
`contracts/desafio-gamao.md` §1), e a reprodução confere isso. No gamão a vez
sempre alterna (não há jogada extra), então as vezes de índice par da fita (0, 2,
4...) são dela, e as ímpares, do adversário. ⚠️ **Um lance da fita é uma VEZ
inteira** (a rolada e os 0 a 4 movimentos), e a vez sem jogada também é um lance:
ela gasta a sua rolada e conta como jogada (R-29).

As medidas (as chaves do catálogo de feitos, 80 a 85, mais as três universais):

- `lances_do_jogador`: as vezes da pessoa, inclusive as sem jogada;
- `vitoria`, `empate`: o fim que o motor deu (`fatos.fim`). No gamão não há
  empate: `empate` é sempre 0;
- `pedras_comidas`: as pedras do adversário que a pessoa comeu (o fato
  `comidas`, nas vezes dela), somadas desde o início;
- `pedras_tiradas`: as pedras da pessoa que saíram do tabuleiro (`tiradas`);
- `pilhas_na_reta_final`, `maior_pilha`, `marcadas_a_salvo`: o MAIOR valor visto
  ao fim de uma vez da pessoa (R-29: só crescem, e como a partida acaba ao
  cumprir, é o mesmo que "ao fim de uma jogada");
- `pedras_do_adversario_em_jogo`: as pedras do adversário ainda em jogo (as 15
  menos as que ele já tirou); só diminui. É a 2ª linha do XP.

═══════════════════════════════════════════════════════════════════════════
⛔ NENHUMA REGRA DE GAMÃO AQUI
═══════════════════════════════════════════════════════════════════════════

Quem diz que dados caíram, se a jogada vale com eles, o que ela comeu, quantas
pedras saíram, as pilhas e as marcadas a salvo, e se a partida acabou, é o MOTOR
em Rust (`rolar`, `jogadas` e `aplicar`). As duas metades são separadas de
propósito, como no xadrez:

1. [reproduzir] pergunta ao executável e devolve os PASSOS;
2. [medir] é uma função pura sobre os passos. É ela que os vetores do juiz
   (`contratos/vetores-juiz-gamao.json`) conferem sem o executável, e é a mesma
   conta que o medidor do app faz (T050), sobre os mesmos fatos.

A única coisa lida de um texto de posição é o número de pedras FORA do
adversário, para as dele em jogo: é contagem guardada no texto (R-03), e não
regra de como a pedra anda.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from motores.gamao.jogador_gamao import JogadorGamao, jogador_compartilhado

#: Quantas pedras cada lado tem no gamão.
PEDRAS_POR_LADO = 15

#: As chaves que [medir] devolve, na ordem do catálogo. O teste confere que as
#: seis do gamão são exatamente as do manifesto `contratos/catalogo_feitos.json`.
CHAVES_DAS_MEDIDAS: tuple[str, ...] = (
    "vitoria",
    "empate",
    "lances_do_jogador",
    "pedras_comidas",
    "pedras_tiradas",
    "pilhas_na_reta_final",
    "maior_pilha",
    "marcadas_a_salvo",
    "pedras_do_adversario_em_jogo",
)

#: O número do jogador no texto da posição e nos fatos do motor: a pessoa é o J1.
JOGADOR_DA_PESSOA = 1


# ═══════════════════════════════════════════════════════════════════════════
# A posição publicada
# ═══════════════════════════════════════════════════════════════════════════


def texto_da_posicao(posicao: Mapping[str, Any]) -> str:
    """O texto canônico da posição publicada, conferido (a chave `fen` existe).

    ⚠️ A chave é `fen`, como no xadrez, e não `posicao` (T911, 09/12/2026): o
    formato do desafio é `fen`, e a API serve `js_posicao_inicial["fen"]` no
    `tabuleiro`. A 1.6.1 em campo recusa `tabuleiro` nulo no formato `fen` como
    `DesafioInvalido`, que não grava o dia impedido e derruba a chama.

    Raises:
        ValueError: a posição publicada sem `fen`. É defeito do DESAFIO.
    """
    texto = posicao.get("fen")
    if not isinstance(texto, str) or not texto:
        raise ValueError("a posição publicada do gamão não tem `fen` (o texto da posição)")
    return texto


def fora_do_adversario(texto: str) -> int:
    """Quantas pedras do adversário (o J2) já estão fora, lidas do texto da
    posição: o 2º número do 3º bloco (`<casas>/<meio>/<fora J1>,<fora J2>/<vez>`)."""
    blocos = texto.split("/")
    if len(blocos) != 4:
        raise ValueError(f"o texto da posição do gamão não tem 4 blocos: {texto!r}")
    return int(blocos[2].split(",")[1])


def marcadas_iniciais(posicao: Mapping[str, Any]) -> list[str]:
    """Os lugares das pedras marcadas do `gamao_escapar`, ou `[]`. `list(...)`
    copia: a reprodução as troca vez a vez, e a posição publicada não muda."""
    return list(posicao.get("marcadas") or [])


# ═══════════════════════════════════════════════════════════════════════════
# 1. A reprodução: a única parte que pergunta ao executável
# ═══════════════════════════════════════════════════════════════════════════


def _modalidade(
    posicao: Mapping[str, Any], co_modalidade: str | None, motor: JogadorGamao
) -> str:
    """A modalidade: a da posição, quando ela a traz, ou a do desafio.

    ⚠️ Conferida contra as modalidades que o EXECUTÁVEL anunciou na abertura (as
    do contrato que ele leu, e que o jogador já comparou por SHA-256), e não
    contra um caminho de contrato daqui: é assim que a sonda entra no juiz pela
    mesma porta da modalidade de verdade, trocando só o executável (R-19). E o
    juiz não escreve o nome de modalidade nenhuma.
    """
    modalidade = posicao.get("modalidade") or co_modalidade
    declaradas = list(motor.abertura.get("modalidades") or [])
    if modalidade not in declaradas:
        raise ValueError(
            f"a modalidade {modalidade!r} não está no contrato do gamão ({declaradas})"
        )
    return str(modalidade)


def movimentos_do_lance(lance: str) -> list[str]:
    """`13-8,8-5` → `['13-8', '8-5']`; o texto vazio (a vez sem jogada) → `[]`."""
    return [m for m in lance.split(",") if m] if lance else []


def reproduzir(
    posicao: Mapping[str, Any],
    lances: Sequence[str],
    *,
    nu_semente: int,
    co_modalidade: str | None = None,
    motor: JogadorGamao | None = None,
) -> list[dict[str, Any]]:
    """Joga [lances] a partir da posição publicada, com os dados do dia.

    Args:
        posicao: a `js_posicao_inicial` do desafio (`posicao`, `marcadas`...).
        lances: as vezes da fita, dos dois lados, cada uma como o
            `co_movimentos` do log (`13-8,8-5`; vazio na vez sem jogada).
        nu_semente: a semente dos dados do dia (a coluna do desafio). A vez `i`
            usa a rolada `i` (`contracts/desafio-gamao.md` §2).
        co_modalidade: a do desafio, quando a posição não a traz.
        motor: o executável; sem ele, o desta thread.

    Returns:
        Um PASSO por vez, `{"lance", "dados", "fatos", "marcadas",
        "marcadas_a_salvo"}`: os dados da rolada, os fatos como o motor os
        devolveu (inclusive o `fim`) e as marcadas depois da vez. É exatamente o
        que [medir] lê, e o que os vetores do juiz gravam.

    Raises:
        ValueError: a vez que não é uma jogada legal com os dados dela (ou que
            tem movimentos quando não havia jogada), a vez depois do fim, a
            posição que não começa na vez da pessoa. ⚠️ É dado inválido, e o
            juiz o separa de "não cumpriu".
    """
    motor = motor or jogador_compartilhado()
    modalidade = _modalidade(posicao, co_modalidade, motor)
    atual = texto_da_posicao(posicao)
    if not atual.endswith(f"/{JOGADOR_DA_PESSOA}"):
        raise ValueError(
            f"a posição publicada não começa na vez da pessoa (o J1): {atual!r}"
        )
    marcadas = marcadas_iniciais(posicao)
    passos: list[dict[str, Any]] = []
    for indice, lance in enumerate(lances):
        if passos and passos[-1]["fatos"].get("fim") is not None:
            raise ValueError(f"a vez {indice + 1} da fita vem depois do fim da partida")
        dados = motor.rolar(modalidade=modalidade, semente=nu_semente, numero=indice)
        movimentos = movimentos_do_lance(lance)
        # A jogada vale com estes dados? O motor lista as jogadas completas, uma
        # por posição final; a da fita tem de chegar a uma delas. (Comparar a
        # posição final, e não a lista de movimentos, aceita a mesma jogada
        # escrita em outra ordem, que é a mesma jogada.)
        legais = motor.jogadas(modalidade=modalidade, posicao=atual, dados=dados)
        resposta = motor.aplicar(
            modalidade=modalidade, posicao=atual, movimentos=movimentos, marcadas=marcadas
        )
        if legais:
            if resposta["posicao"] not in {j["posicao"] for j in legais}:
                raise ValueError(
                    f"a vez {indice + 1} da fita ({lance!r}) não é uma jogada legal com "
                    f"os dados {dados}"
                )
        elif movimentos:
            raise ValueError(
                f"a vez {indice + 1} da fita tem movimentos ({lance!r}), e com os "
                f"dados {dados} não havia jogada"
            )
        passos.append(
            {
                "lance": lance,
                "dados": dados,
                "fatos": resposta["fatos"],
                "marcadas": resposta["marcadas"],
                "marcadas_a_salvo": resposta["marcadas_a_salvo"],
            }
        )
        atual = resposta["posicao"]
        marcadas = list(resposta["marcadas"])
    return passos


# ═══════════════════════════════════════════════════════════════════════════
# 2. A medida: pura, sobre os passos
# ═══════════════════════════════════════════════════════════════════════════


def medir(posicao: Mapping[str, Any], passos: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """As medidas da pessoa depois de [passos].

    Args:
        posicao: a `js_posicao_inicial` do desafio (daqui sai quantas pedras do
            adversário já estão fora no começo).
        passos: o que [reproduzir] devolveu (ou o prefixo dele), um por vez, o
            1º da pessoa.

    Returns:
        As [CHAVES_DAS_MEDIDAS], todas, inclusive as que são zero: a medida que
        não aconteceu é zero, e não ausente.
    """
    medidas: dict[str, int] = {chave: 0 for chave in CHAVES_DAS_MEDIDAS}
    em_jogo = PEDRAS_POR_LADO - fora_do_adversario(texto_da_posicao(posicao))
    medidas["pedras_do_adversario_em_jogo"] = em_jogo

    for indice, passo in enumerate(passos):
        fatos = passo["fatos"]
        # De quem é a vez: no gamão ela alterna, e a fita começa na pessoa.
        da_pessoa = indice % 2 == 0
        if da_pessoa:
            medidas["lances_do_jogador"] += 1
            # As pedras comidas na vez dela são do adversário (`de` = 2); a
            # conferência pelo `de` deixa a conta certa mesmo se um dia o fato
            # trouxer outra coisa.
            medidas["pedras_comidas"] += sum(
                1 for c in fatos.get("comidas") or [] if c.get("de") != JOGADOR_DA_PESSOA
            )
            medidas["pedras_tiradas"] += int(fatos.get("tiradas") or 0)
            # As três "ao fim de uma vez": o MAIOR valor visto (só crescem).
            medidas["pilhas_na_reta_final"] = max(
                medidas["pilhas_na_reta_final"], int(fatos.get("pilhas_na_reta_final") or 0)
            )
            medidas["maior_pilha"] = max(medidas["maior_pilha"], int(fatos.get("maior_pilha") or 0))
            medidas["marcadas_a_salvo"] = max(
                medidas["marcadas_a_salvo"], int(passo.get("marcadas_a_salvo") or 0)
            )
        else:
            # As tiradas na vez do adversário são pedras dele saindo do jogo.
            em_jogo -= int(fatos.get("tiradas") or 0)
            medidas["pedras_do_adversario_em_jogo"] = em_jogo

        fim = fatos.get("fim")
        if isinstance(fim, Mapping):
            medidas["vitoria"] = 1 if fim.get("vencedor") == JOGADOR_DA_PESSOA else 0

    return medidas
