"""O gabarito do gamão na curadoria: a lista de vezes, reproduzida pelo executável (T053 da spec 014).

O desafio do gamão é uma sequência de dados fixa (a semente do dia), e o gabarito
é a partida do Tex nela (`job/gerador_gamao.py`). O job grava, em cada vez, os
dados, a jogada (na nossa escrita e no padrão internacional) e a posição depois
dela. A Gestão desenha um tabuleiro por vez (`desenho_gamao.py`, T085) e guarda a
lista em texto recolhida logo abaixo.

⚠️ **A lista é REPRODUZIDA pelo executável quando ele está na máquina** (RF-GAM-236,
research R-30): a semente dá de novo os dados de cada vez, o motor aplica a jogada
e tem de chegar à mesma posição, e o juiz confirma que a meta cai na vez marcada.
É o que separa "o job gravou isto" de "isto é o que acontece com estes dados".

⚠️ **No Railway o executável não existe** (a imagem da API não tem os motores
Rust, como no xadrez), e a curadoria diz isso em vez de fingir: mostra o que o job
gravou, marcado como não reproduzido. Na máquina do dono (`painel.cmd des`, que
sobe a curadoria com o venv do backend) ele existe, e a reprodução roda.

Nenhuma regra de gamão é escrita aqui: tudo é pergunta ao motor e ao juiz.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Mapping, Optional

#: Os três desfechos da reprodução.
REPRODUZIDO = "reproduzido"
DIVERGIU = "divergiu"
SEM_EXECUTAVEL = "sem_executavel"


@dataclass(frozen=True)
class VezDoGabarito:
    """Uma vez da lista: quem jogou, com que dados, o quê, e onde ficou."""

    n: int
    #: `+1` a pessoa (quem resolve), `-1` o adversário do dia.
    jogador: int
    dados: tuple[int, ...]
    #: A jogada na nossa escrita (`13-8,13-10`); vazia na vez sem jogada.
    lance: str
    #: A mesma jogada no padrão internacional (`13/8 13/10`), quando gravada.
    jogada_padrao: str
    #: O texto da posição depois da vez (a chave `fen` da posição publicada).
    posicao_depois: str
    #: Esta é a vez em que a meta caiu (o lance-chave do gabarito).
    chave: bool
    #: Onde estavam as pedras marcadas ("escapar") ANTES desta vez. Só o motor as
    #: segue: fica `None` quando a vez não foi reproduzida.
    marcadas: Optional[tuple[str, ...]] = None


@dataclass(frozen=True)
class Reproducao:
    """O resultado de refazer o gabarito com o executável."""

    estado: str
    #: O que divergiu, ou por que não deu para reproduzir.
    detalhe: str = ""
    vezes: tuple[VezDoGabarito, ...] = field(default=())


def vezes_gravadas(js_solucao: Mapping[str, Any] | None) -> tuple[VezDoGabarito, ...]:
    """A lista de vezes como o job a gravou (sem perguntar nada a ninguém)."""
    js_solucao = js_solucao or {}
    lances = js_solucao.get("lances") or []
    # As posições vêm numa lista à parte (`gabarito.montar`), uma por vez.
    posicoes = {p.get("n"): p.get("fen", "") for p in js_solucao.get("posicoes") or []}
    chave = js_solucao.get("lance_chave")
    return tuple(
        VezDoGabarito(
            n=int(item.get("n", i + 1)),
            jogador=int(item.get("jogador", 1)),
            dados=tuple(int(d) for d in item.get("dados") or ()),
            lance=str(item.get("lance") or ""),
            jogada_padrao=str(item.get("jogada_padrao") or ""),
            posicao_depois=str(posicoes.get(item.get("n", i + 1), "")),
            chave=item.get("n", i + 1) == chave,
        )
        for i, item in enumerate(lances)
    )


def reproduzir(
    *,
    js_posicao_inicial: Mapping[str, Any] | None,
    js_solucao: Mapping[str, Any] | None,
    js_chegada: Mapping[str, Any] | None,
    nu_semente: Optional[int],
    co_modalidade: Optional[str],
    motor: Any = None,
) -> Reproducao:
    """Refaz o gabarito com o executável: dados, posições e o juiz.

    Args:
        motor: o executável; `None` usa o desta thread, e a ausência dele vira
            `SEM_EXECUTAVEL` (o Railway), e não erro.

    ⚠️ **Nunca levanta**: a curadoria é a página que se abre quando algo está
    errado, e um 500 aqui tiraria do dono a janela para ver o desafio torto.
    """
    vezes = vezes_gravadas(js_solucao)
    if not vezes:
        return Reproducao(DIVERGIU, "o gabarito não tem nenhuma vez gravada", vezes)
    if nu_semente is None:
        return Reproducao(DIVERGIU, "o desafio não tem semente: os dados não se refazem", vezes)
    modalidade = co_modalidade or "tradicional"
    try:
        if motor is None:
            from motores.gamao.jogador_gamao import jogador_compartilhado

            motor = jogador_compartilhado()
    except Exception as erro:  # o executável ausente (MotorDartIndisponivel) ou que não sobe
        return Reproducao(
            SEM_EXECUTAVEL,
            f"o executável do gamão não está nesta máquina ({type(erro).__name__}); "
            "a lista abaixo é a que o job gravou",
            vezes,
        )

    try:
        posicao = str((js_posicao_inicial or {}).get("fen") or "")
        marcadas = list((js_posicao_inicial or {}).get("marcadas") or [])
        seguidas: list[VezDoGabarito] = []
        for indice, vez in enumerate(vezes):
            # `replace` copia o objeto congelado trocando um campo.
            seguidas.append(replace(vez, marcadas=tuple(str(m) for m in marcadas)))
            dados = motor.rolar(modalidade=modalidade, semente=int(nu_semente), numero=indice)
            if tuple(dados) != vez.dados:
                return Reproducao(
                    DIVERGIU, f"vez {vez.n}: a semente dá {list(dados)}, e o job gravou {list(vez.dados)}", vezes
                )
            movimentos = vez.lance.split(",") if vez.lance else []
            aplicada = motor.aplicar(modalidade=modalidade, posicao=posicao, movimentos=movimentos, marcadas=marcadas)
            if vez.posicao_depois and aplicada["posicao"] != vez.posicao_depois:
                return Reproducao(
                    DIVERGIU, f"vez {vez.n}: a jogada leva a outra posição que a gravada", vezes
                )
            posicao, marcadas = aplicada["posicao"], list(aplicada["marcadas"])

        vezes = tuple(seguidas)

        # O juiz, com a semente: a meta tem de cair na vez marcada.
        from motores.juiz import julgar_desafio

        julgamento = julgar_desafio(
            co_jogo="gamao",
            js_posicao_inicial=js_posicao_inicial or {},
            js_chegada=js_chegada or {},
            fita=[{"n": v.n, "jogador": v.jogador, "lance": v.lance} for v in vezes],
            jogador=1,
            co_modalidade=modalidade,
            nu_semente=int(nu_semente),
        )
        chave = next((v.n for v in vezes if v.chave), None)
        if julgamento.veredito != "cumpriu" or julgamento.nu_lance_cumpre_desafio != chave:
            return Reproducao(
                DIVERGIU,
                f"o juiz diz {julgamento.veredito} na vez {julgamento.nu_lance_cumpre_desafio}, "
                f"e o gabarito marca a vez {chave}",
                vezes,
            )
    except Exception as erro:  # uma resposta torta do motor não derruba a página
        return Reproducao(DIVERGIU, f"o motor recusou a reprodução: {erro}", vezes)
    return Reproducao(REPRODUZIDO, "o executável refez as vezes e o juiz confirmou a meta", vezes)


def lugares_do_texto(texto: str) -> dict[str, Any]:
    """O texto da posição lido em palavras, para a lista da curadoria.

    `-2,0,...,2/0,0/0,0/1` vira as pilhas de cada lado por triângulo (na
    numeração de quem resolve, 1 a 24), quantas estão no meio e fora, e de quem é
    a vez. ⚠️ É LEITURA do formato (a contagem guardada no texto, R-03), e não
    regra de jogo.
    """
    try:
        casas, meio, fora, vez = texto.split("/")
        numeros = [int(n) for n in casas.split(",")]
        meio_1, meio_2 = (int(n) for n in meio.split(","))
        fora_1, fora_2 = (int(n) for n in fora.split(","))
    except ValueError:
        return {}
    return {
        "suas": [(t, n) for t, n in enumerate(numeros, start=1) if n > 0],
        "dele": [(t, -n) for t, n in enumerate(numeros, start=1) if n < 0],
        "meio": (meio_1, meio_2),
        "fora": (fora_1, fora_2),
        "vez": vez,
    }
