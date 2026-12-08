"""Os três arquivos de vetores do gamão, refeitos pelo executável do servidor: a
3ª ponta de SC-002 (spec 014, T045; research.md R-20; `contracts/motor-gamao.md` §5).

O laboratório gera os vetores (`ferramentas_rust`, `gerar_vetores_gamao`) e os
confere no `cargo test` (1ª ponta) e pela ponte do app (2ª). Aqui o executável que
o servidor usa refaz cada pedido e tem de dar a mesma resposta. Três arquivos:

- **dados**: (semente, número) → os dois dados, e (semente) → a abertura inteira.
  Se uma rolada saísse diferente aqui, a calibração mediria o desafio com outros
  dados que os que a pessoa vê.
- **paridade**: os pedidos `buscar` (a jogada de um personagem, com a semente da
  vez e às vezes a meta) e `jogada_ideal` (a dica). Se saíssem diferentes, a pessoa
  enfrentaria outro adversário que o calibrado.
- **padrão**: os pedidos `padrao` (o GNU Backgammon ID e a jogada `8/5* 6/5`) e
  `recusa` (os lugares no vocabulário padrão). Se saíssem diferentes, a mesma vez
  teria duas escritas no banco (a do app e a do servidor).

Os arquivos moram no ESPELHO (`scripts/espelhar_laboratorio.py`), conferidos pelo
manifesto. Quem chama este módulo: o pytest (`test_jogador_gamao.py`) e o portão
da imagem (`scripts/conferir_motor_gamao.py`), onde ele nunca pula.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from motores.gamao import contrato_gamao

#: A pasta dos vetores no espelho.
PASTA_DOS_VETORES = contrato_gamao.ESPELHO / "jogos" / "jogo_gamao" / "vetores"

#: Os três arquivos, pelo apelido que as mensagens usam.
ARQUIVOS = {
    "dados": PASTA_DOS_VETORES / "vetores_dados_gamao.json",
    "paridade": PASTA_DOS_VETORES / "vetores_paridade_gamao.json",
    "padrao": PASTA_DOS_VETORES / "vetores_padrao_gamao.json",
}


def ler(apelido: str) -> dict[str, Any]:
    """Um dos três arquivos, lido (`dados`, `paridade` ou `padrao`)."""
    return json.loads(Path(ARQUIVOS[apelido]).read_text(encoding="utf-8"))


def problemas_do_cabecalho(documento: dict[str, Any]) -> list[str]:
    """O que impede de comparar caso a caso: os vetores de OUTRA versão do motor.

    Uma versão errada explica numa linha o que, caso a caso, seriam centenas de
    diferenças (o motor mudou de propósito e os vetores não foram regerados, ou o
    contrário)."""
    versao = contrato_gamao.versao_do_crate()
    if documento.get("versao_do_motor") != versao:
        return [f"os vetores são do motor {documento.get('versao_do_motor')}, e o crate espelhado é a {versao}"]
    return []


def conferir_dados(motor: Any, documento: dict[str, Any]) -> list[str]:
    """As divergências de cada rolada e de cada abertura do arquivo de dados."""
    modalidade = documento["modalidade"]
    divergencias = []
    for vetor in documento["roladas"]:
        dados = motor.rolar(modalidade=modalidade, semente=vetor["semente"], numero=vetor["numero"])
        if dados != vetor["dados"]:
            divergencias.append(f"rolar {vetor['semente']}/{vetor['numero']}: esperado {vetor['dados']}, veio {dados}")
    for vetor in documento["aberturas"]:
        resposta = motor.rolar_abertura(modalidade=modalidade, semente=vetor["semente"])
        for campo in ("roladas", "comeca", "dados", "proxima_rolada"):
            if resposta[campo] != vetor[campo]:
                divergencias.append(
                    f"abertura {vetor['semente']} {campo}: esperado {vetor[campo]}, veio {resposta[campo]}"
                )
    return divergencias


def conferir_pedidos(motor: Any, documento: dict[str, Any]) -> list[str]:
    """As divergências dos arquivos de pedidos (`paridade` e `padrao`): cada pedido
    vai CRU ao executável (ele põe o contrato), e cada campo comparado tem de sair
    igual. Um campo que falta dos dois lados (a pista sem meta, a regra num
    `padrao`) é igual."""
    campos = documento["campos_comparados"]
    divergencias = []
    for i, caso in enumerate(documento["casos"]):
        resposta = motor.pedir(caso["pedido"])
        if resposta.get("ok") is not True:
            divergencias.append(f"caso {i}: o executável recusou ({resposta})")
            continue
        for campo in campos:
            if resposta.get(campo) != caso["resposta"].get(campo):
                divergencias.append(
                    f"caso {i} {campo}: esperado {caso['resposta'].get(campo)}, veio {resposta.get(campo)}"
                )
    return divergencias


def conferir_todos(motor: Any) -> dict[str, list[str]]:
    """Os três arquivos, um por um: o apelido e as divergências de cada um (o
    cabeçalho primeiro, e sem comparar caso a caso quando ele não serve)."""
    resultado = {}
    for apelido in ARQUIVOS:
        documento = ler(apelido)
        cabecalho = problemas_do_cabecalho(documento)
        if cabecalho:
            resultado[apelido] = cabecalho
        elif apelido == "dados":
            resultado[apelido] = conferir_dados(motor, documento)
        else:
            resultado[apelido] = conferir_pedidos(motor, documento)
    return resultado


def total_de_casos(apelido: str) -> int:
    """Quantos casos o arquivo tem (para a mensagem e para o "não encolheu")."""
    documento = ler(apelido)
    if apelido == "dados":
        return len(documento["roladas"]) + len(documento["aberturas"])
    return len(documento["casos"])
