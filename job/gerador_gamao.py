"""Os candidatos do Desafio do Dia do gamão (T052 da spec 014).

O gamão não passa pelo caminho comum do gerador (`job/gerador.py`), e o motivo é
o acaso: nos outros jogos a posição e a solução bastam, e a régua mede depois
quantas vezes cada mascote resolve. No gamão os dados decidem metade da partida,
e o desafio publicado é **uma sequência de dados fixa** (a semente do dia). Por
isso a dificuldade não se mede depois: ela se **escolhe** antes, buscando a
sequência em que o Tex cumpre e a Cacau quase nunca
(`job/calibracao_gamao.py`, decisão do dono §8zzzz105 de
09/12/2026).

O que este módulo faz, por candidato:

1. **A posição**: o Tex contra si mesmo até a 1ª posição que serve ao tipo
   (`gerar_posicao`), com uma semente derivada do dia e da tentativa.
2. **A calibração**: `calibrar` acha P, J e a sequência publicada, ou descarta a
   posição (o descarte vai ao log e a próxima tentativa segue).
3. **O gabarito**: a partida do Tex na sequência publicada, refeita lance a
   lance para guardar, em cada vez, os dados, a posição depois dela e a escrita
   padrão internacional (o `gnubg_id` antes e a jogada `8/5* 6/5`, `data-model.md`
   §3.4). ⛔ E o juiz a julga de novo, com a semente: um gabarito que o juiz não
   reconhece como cumprido não vira desafio.
4. **O candidato**, com as taxas da calibração dentro
   (`Candidato.regua_da_calibracao`): o `__main__` as grava como régua, e não
   mede de novo.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Mapping, Sequence

from job import calibracao_gamao as calibracao
from job import gabarito as gabarito_mod
from job import semente as semente_mod
from job.gerador import Candidato
from job.perfil import NIVEL_POR_PERSONAGEM
from job.tipos_de_desafio import Receita
from motores.gamao import contrato_gamao
from motores.gamao.jogador_gamao import JogadorGamao, jogador_compartilhado
from motores.juiz import julgar_desafio
from motores.nucleo.medidor_por_fita import CUMPRIU

#: O jogo e a única modalidade do gamão (o contrato declara só ela).
CO_JOGO = "gamao"
MODALIDADE = contrato_gamao.MODALIDADE_TRADICIONAL

#: O sinal de cada lado na fita: a pessoa é o J1 (`+1`, a vez no fim do texto
#: da posição publicada é `/1`), e o adversário do dia é o `-1`. É a convenção do
#: juiz e da auditoria (`job/auditoria.fita_do_log`).
PESSOA = 1
ADVERSARIO = -1


def escada_do_gamao(regras: Mapping[str, Any] | None = None) -> dict[str, tuple[float, float]]:
    """A escada que o `__main__` usa no gamão, em frações, saída do contrato.

    ⚠️ **Só a Cacau e o Tex**, e de propósito (§8zzzz105): a sequência boa é a
    em que o Tex cumpre e a Cacau fica no teto dela; a Pita é registrada, sem
    ser exigida. A `regua.distancia_da_escada` ignora quem não está na escada, e
    o log a mostra como "sem alvo".

    ⚠️ Sai das faixas do contrato (`faixas_milesimos`), e não de números
    escritos aqui: a calibração e a escada leem a mesma fonte, e um candidato
    calibrado fica sempre dentro dela.
    """
    faixas = (regras or contrato_gamao.regras_do_desafio())["faixas_milesimos"]
    return {p: (faixas[p][0] / 1000, faixas[p][1] / 1000) for p in ("cacau", "tex")}


def fita_do_gabarito(
    motor: JogadorGamao, calibrado: calibracao.Calibrado, *, modalidade: str = MODALIDADE
) -> list[dict[str, Any]]:
    """A partida do Tex na sequência publicada, refeita vez a vez.

    O `Calibrado` guarda só os movimentos de cada vez (`gabarito`). Para o
    replay do painel e o padrão internacional, cada vez ganha aqui:

    - `dados`: a rolada daquela vez, da semente publicada (`rolar(numero=i)`, a
      mesma conta do app e do juiz);
    - `gnubg_id_antes` e `jogada_padrao`: a escrita padrão da situação antes da
      jogada e da jogada (operação `padrao` do motor);
    - `fen`: a posição depois da vez, que o `gabarito.montar` transforma na
      lista `posicoes` que o painel desenha.

    ⚠️ As marcadas (do `gamao_escapar`) andam junto, porque o `aplicar` precisa
    delas para dizer quais chegaram a salvo; sem elas a posição seria a mesma,
    mas a conta da medida não.
    """
    posicao = calibrado.posicao.texto
    marcadas = list(calibrado.posicao.marcadas)
    fita: list[dict[str, Any]] = []
    for indice, lance in enumerate(calibrado.gabarito):
        dados = motor.rolar(modalidade=modalidade, semente=calibrado.nu_semente, numero=indice)
        # A vez sem jogada é o texto vazio: nenhum movimento, e não um movimento vazio.
        movimentos = lance.split(",") if lance else []
        padrao = motor.padrao(modalidade=modalidade, posicao=posicao, dados=dados, movimentos=movimentos)
        aplicada = motor.aplicar(modalidade=modalidade, posicao=posicao, movimentos=movimentos, marcadas=marcadas)
        fita.append(
            {
                # As vezes alternam a partir da pessoa: as pares são dela.
                "jogador": PESSOA if indice % 2 == 0 else ADVERSARIO,
                "lance": lance,
                "dados": list(dados),
                "gnubg_id_antes": padrao["gnubg_id"],
                "jogada_padrao": padrao["jogada"],
                "fen": aplicada["posicao"],
            }
        )
        posicao, marcadas = aplicada["posicao"], list(aplicada["marcadas"])
    return fita


def montar_solucao(fita: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """O `js_solucao` do gamão: o gabarito comum, mais a rolada e o padrão de cada vez.

    ⚠️ **O lance-chave é o último**, e é da pessoa: a partida da calibração para
    na vez em que a meta é cumprida (RF-GAM-211), então a última vez da fita é
    a que decide.

    ⚠️ **Os três campos do gamão entram depois do `montar`**, que só copia os
    campos comuns (`n`, `jogador`, `lance`, `co_acao`). É aditivo: o
    `js_solucao` é `JSONB`, e quem lê os outros jogos não procura por eles.
    """
    js_solucao = gabarito_mod.montar(fita, lance_chave=len(fita))
    for item, lance in zip(js_solucao["lances"], fita):
        item["dados"] = lance["dados"]
        item["gnubg_id_antes"] = lance["gnubg_id_antes"]
        item["jogada_padrao"] = lance["jogada_padrao"]
    return js_solucao


def regua_da_calibracao(calibrado: calibracao.Calibrado) -> tuple[tuple[str, int, int], ...]:
    """As três linhas da régua, `(personagem, execuções, acertos)`, da sequência publicada.

    A Cacau e a Pita: quantas das repetições cumpriram (cada uma joga a MESMA
    sequência com as escolhas variando, §8zzzz105).

    ⚠️ **O Tex joga UMA vez**: ele não tem acaso no contrato (erro e cegueira
    zero), e as repetições seriam partidas iguais. A linha dele registra o que
    elas dariam - todas cumpridas, porque a sequência publicada é uma em que ele
    cumpre -, com o mesmo número de execuções das outras (`data-model.md` §3.4:
    três linhas com `nu_execucoes = 20`).
    """
    medicao = calibrado.medicao
    linhas = []
    for personagem in ("cacau", "pita", "tex"):
        repeticoes = medicao.repeticoes.get(personagem)
        if repeticoes is None:
            acertos = calibrado.execucoes if medicao.tex.cumpriu else 0
            linhas.append((personagem, calibrado.execucoes, acertos))
        else:
            linhas.append((personagem, len(repeticoes), sum(1 for t in repeticoes if t.cumpriu)))
    return tuple(linhas)


def candidatos_do_gamao(
    dt_dia: date,
    *,
    receita: Receita,
    co_personagem: str,
    quantos: int,
    tentativas_por_candidato: int,
    motor: JogadorGamao | None = None,
    regras: Mapping[str, Any] | None = None,
    candidatas: int = calibracao.SEQUENCIAS_CANDIDATAS,
    avisar: Callable[[str], None] = print,
) -> list[Candidato]:
    """Até [quantos] candidatos calibrados do tipo [receita] para o [dt_dia].

    Args:
        receita: o tipo do dia (`gamao_comer`, `gamao_trancar`...).
        co_personagem: o adversário do dia, já escolhido pelo rodízio
            (`escolher_personagem`, que evita o da véspera). ⛔ Nunca o Magno:
            o editorial do gamão só oferece os três primeiros, e o contrato nem o
            tem (o `calibrar` recusaria).
        tentativas_por_candidato: quantas posições tentar por candidato
            (`TENTATIVAS_POR_JOGO["gamao"]`); a posição que não calibra é
            descartada, e a próxima tentativa segue.
        motor: o executável do gamão; `None` usa o desta thread.
        regras, candidatas: para os testes rodarem com menos repetições.
        avisar: para onde vão as linhas do log (os testes as capturam).

    ⚠️ **A mesma entrada dá a mesma saída**: as sementes saem do dia, do tipo e
    da tentativa (`semente.sortear`), como no gerador comum, e duas execuções do
    job no mesmo dia geram a mesma fila.
    """
    motor = motor or jogador_compartilhado()
    regras = dict(regras or contrato_gamao.regras_do_desafio())
    co_tipo = receita.co_tipo_desafio
    adversario = NIVEL_POR_PERSONAGEM[co_personagem]
    encontrados: list[Candidato] = []

    for tentativa in range(tentativas_por_candidato * quantos):
        if len(encontrados) >= quantos:
            break
        # A semente da tentativa: sorteia a posição e as sequências candidatas.
        # ⚠️ `& 0x7FFFFFFF` guarda os 31 bits de baixo: o `sortear` vai até 2³², e
        # o motor do gamão (e a fórmula da vez) só aceitam de 0 a 2³¹ - 1.
        nu_semente_da_tentativa = (
            semente_mod.sortear(id_desafio=f"{dt_dia.isoformat()}:{co_tipo}:{tentativa}") & 0x7FFFFFFF
        )
        posicao = calibracao.gerar_posicao(
            motor, tipo=co_tipo, modalidade=MODALIDADE, semente=nu_semente_da_tentativa
        )
        if posicao is None:
            avisar(f"[job] {dt_dia}: {co_tipo} tentativa {tentativa}: a partida acabou sem posição que sirva")
            continue

        resultado = calibracao.calibrar(
            motor,
            posicao,
            modalidade=MODALIDADE,
            adversario=adversario,
            semente_da_receita=nu_semente_da_tentativa,
            regras=regras,
            candidatas=candidatas,
        )
        if isinstance(resultado, calibracao.Descarte):
            # ⚠️ O caminho dos ajustes vai ao log, e não ao banco (data-model
            # §3.4): é ele que explica, depois, por que um tipo calibra pouco.
            passos = " · ".join(f"P={p.p} J={p.j} {v}" for p, v in resultado.historico)
            avisar(f"[job] {dt_dia}: {co_tipo} tentativa {tentativa}: descartada ({resultado.motivo}) — {passos}")
            continue

        fita = fita_do_gabarito(motor, resultado)
        js_solucao = montar_solucao(fita)
        js_posicao = resultado.posicao.js_posicao_inicial()
        parametros = {"p": resultado.proposta.p, "j": resultado.proposta.j}
        js_chegada = receita.montar(parametros)

        # ⛔ A chegada da receita tem de ser a MESMA que a calibração mediu. Se
        # divergirem, o desafio publicado cobraria outra coisa que a medida.
        if js_chegada != resultado.js_chegada():
            raise AssertionError(
                f"{co_tipo}: a chegada da receita ({js_chegada}) não é a da calibração ({resultado.js_chegada()})"
            )

        # ⛔ O juiz julga o gabarito com a semente publicada, como julgará quem
        # jogar e a auditoria. Um gabarito que não cumpre para o juiz é defeito
        # do motor ou da medida, e o candidato não sai.
        julgamento = julgar_desafio(
            co_jogo=CO_JOGO,
            js_posicao_inicial=js_posicao,
            js_chegada=js_chegada,
            fita=[{"n": i["n"], "jogador": i["jogador"], "lance": i["lance"]} for i in js_solucao["lances"]],
            jogador=PESSOA,
            co_modalidade=MODALIDADE,
            nu_semente=resultado.nu_semente,
        )
        if julgamento.veredito != CUMPRIU:
            avisar(
                f"⚠️ [job] {dt_dia}: {co_tipo} tentativa {tentativa}: o juiz não reconhece o gabarito "
                f"({julgamento.veredito}: {julgamento.de_motivo}); candidato descartado"
            )
            continue

        taxas = resultado.taxas_milesimos()
        encontrados.append(
            Candidato(
                co_jogo=CO_JOGO,
                co_variante=MODALIDADE,
                co_modalidade=MODALIDADE,
                co_formato_posicao="fen",
                js_posicao_inicial=js_posicao,
                receita=receita,
                js_chegada=js_chegada,
                js_objetivo={
                    **receita.valores_da_frase(parametros, co_personagem),
                    "variante": MODALIDADE,
                    "modalidade": MODALIDADE,
                },
                parametros=parametros,
                co_personagem=co_personagem,
                nu_semente=resultado.nu_semente,
                js_solucao=js_solucao,
                # ⚠️ O tamanho da fita, com os DOIS lados, como nos outros jogos:
                # a gravação confere que a coluna bate com o JSON
                # (`gabarito.conferir`). As jogadas só da pessoa (o mérito do
                # gabarito) saem da fita pelo `lances_do_solucionador`.
                nu_lances_solucao=gabarito_mod.nu_lances_solucao(js_solucao),
                de_diagnostico=[
                    f"tentativa {tentativa}",
                    f"P={parametros['p']} J={parametros['j']}",
                    "taxas " + " · ".join(f"{p} {t / 1000:.2f}" for p, t in taxas.items()),
                ],
                regua_da_calibracao=regua_da_calibracao(resultado),
            )
        )
    return encontrados
