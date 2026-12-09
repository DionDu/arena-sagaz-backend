"""A medição POR SEQUÊNCIA do desafio do gamão (spec 014, R-30; pedida pelo dono em 09/12/2026).

═══════════════════════════════════════════════════════════════════════════
A PERGUNTA
═══════════════════════════════════════════════════════════════════════════

A calibração da T051 mede cada proposta em 20 sequências de dados diferentes, e
nessa média os três personagens acertam quase o mesmo: o dado domina. Mas o
desafio publicado tem UMA sequência fixa, a mesma para todos e em toda tentativa.
A ideia do dono: escolher a sequência em que jogar bem faz diferença, isto é, em
que o Tex cumpre e a Cacau, na maioria das vezes, não.

Esta medição responde se essas sequências existem, e quantas. Para cada tipo, em
algumas posições, e para cada sequência candidata de dados:

- o **Tex** joga uma vez. Ele não tem acaso nenhum no contrato (erro 0, cegueira
  0), e por isso numa sequência fixa cumpre sempre ou nunca;
- a **Cacau** e a **Pita** jogam [--repeticoes] vezes a MESMA sequência, com os
  mesmos dados e o mesmo adversário, variando só a semente das escolhas delas
  (`semente_das_escolhas` de `jogar_tentativa`): é uma pessoa que repete o
  desafio e erra de jeitos diferentes.

O adversário é o da tabela da T051 (a Pita), e as propostas também (R-30).

═══════════════════════════════════════════════════════════════════════════
COMO SE USA
═══════════════════════════════════════════════════════════════════════════

    .venv\\Scripts\\python scripts\\medir_sequencias_desafio_gamao.py
    .venv\\Scripts\\python scripts\\medir_sequencias_desafio_gamao.py --posicoes 2 --sequencias 5 --repeticoes 5

Retomável: cada unidade (tipo, posição, sequência) concluída vai para o diário
`medicoes/medir_sequencias_desafio_gamao/diario.jsonl`, e rodar de novo pula o que
já está lá. Usa todos os núcleos (um executável do motor por processo;
`--processos N` muda). No fim, escreve `relatorio.txt` na mesma pasta.

O QUE OLHAR PRIMEIRO: no relatório, a coluna "boas" de cada tipo: as sequências
em que o Tex cumpre e a Cacau acerta no máximo 35% (a faixa do contrato).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from motores.gamao import calibrar_desafio_gamao as c  # noqa: E402
from motores.gamao import contrato_gamao as cg  # noqa: E402
from motores.gamao import jogador_gamao as jg  # noqa: E402
from motores.nucleo.papeis import NivelDeMotor  # noqa: E402

PASTA = RAIZ / "medicoes" / "medir_sequencias_desafio_gamao"
DIARIO = PASTA / "diario.jsonl"
RELATORIO = PASTA / "relatorio.txt"

MODALIDADE = cg.modalidades_declaradas()[0]

#: As propostas da tabela da T051 (R-30): (P, J) por tipo.
PROPOSTAS = {
    "gamao_comer": (3, 4),
    "gamao_trancar": (3, 6),
    "gamao_tirar": (4, 4),
    "gamao_escapar": (1, 4),
    "gamao_pilha": (7, 6),
}

#: A grade de `--grade`: propostas mais duras por tipo (P sobe ou J desce em
#: relação à da T051), para ver se as sequências boas aparecem em mais quantidade.
GRADE = {
    "gamao_comer": [(3, 4), (3, 3), (4, 4), (4, 5)],
    "gamao_trancar": [(3, 6), (4, 6), (4, 5), (5, 8)],
    "gamao_tirar": [(4, 4), (5, 4), (4, 3), (6, 5)],
    "gamao_escapar": [(1, 4), (1, 3), (2, 4), (2, 3)],
    "gamao_pilha": [(7, 6), (6, 5), (7, 8), (8, 8)],
}

#: O adversário do dia nesta medição (o da tabela da T051).
ADVERSARIO = NivelDeMotor.PITA

#: O teto da Cacau numa sequência "boa": a faixa dela no contrato (350 milésimos).
TETO_DA_CACAU = 0.35

#: O motor de cada processo, aberto uma vez no inicializador.
_MOTOR: jg.JogadorGamao | None = None


def _abrir_motor() -> None:
    """Inicializador de cada processo: um executável do motor só para ele."""
    global _MOTOR
    _MOTOR = jg.JogadorGamao()
    _MOTOR.__enter__()


def semente_das_escolhas(semente_dos_dados: int, repeticao: int) -> int:
    """A semente das escolhas da [repeticao]-ésima tentativa: diferente da dos
    dados e entre si, e dentro dos 31 bits que a fórmula da vez usa."""
    return (semente_dos_dados * 7919 + (repeticao + 1) * 104729) & 0x7FFFFFFF


def posicoes_do_tipo(motor: jg.JogadorGamao, tipo: str, quantas: int) -> list[c.PosicaoDoDesafio]:
    """As [quantas] primeiras posições que `gerar_posicao` acha, sementes 1, 2, ..."""
    achadas: list[c.PosicaoDoDesafio] = []
    semente = 1
    while len(achadas) < quantas and semente < 500:
        posicao = c.gerar_posicao(motor, tipo=tipo, modalidade=MODALIDADE, semente=semente)
        if posicao is not None:
            achadas.append(posicao)
        semente += 1
    return achadas


def medir_unidade(unidade: dict) -> dict:
    """Uma sequência de dados numa posição: o Tex uma vez, a Cacau e a Pita
    [repeticoes] vezes cada."""
    posicao = c.PosicaoDoDesafio(**{**unidade["posicao"], "marcadas": tuple(unidade["posicao"]["marcadas"])})
    proposta = c.Proposta(unidade["p"], unidade["j"])
    s = unidade["semente"]

    def jogar(nivel: NivelDeMotor, escolhas: int | None) -> bool:
        return c.jogar_tentativa(
            _MOTOR, posicao, proposta, modalidade=MODALIDADE, pessoa=nivel,
            adversario=ADVERSARIO, semente=s, semente_das_escolhas=escolhas,
        ).cumpriu

    inicio = time.perf_counter()
    tex = jogar(NivelDeMotor.TEX, None)
    acertos = {
        nivel.value: sum(jogar(nivel, semente_das_escolhas(s, r)) for r in range(unidade["repeticoes"]))
        for nivel in (NivelDeMotor.CACAU, NivelDeMotor.PITA)
    }
    return {
        "chave": unidade["chave"],
        "tipo": unidade["tipo"],
        "p": unidade["p"],
        "j": unidade["j"],
        "posicao": unidade["indice_posicao"],
        "semente": s,
        "repeticoes": unidade["repeticoes"],
        "tex": tex,
        "cacau": acertos["cacau"],
        "pita": acertos["pita"],
        "segundos": round(time.perf_counter() - inicio, 2),
    }


def relatorio(linhas: list[dict]) -> str:
    """Por tipo: quantas sequências, em quantas o Tex cumpre, e as "boas"."""
    saida = [
        "Medição por sequência do desafio do gamão (Tex 1x; Cacau e Pita N vezes na mesma sequência).",
        f"Adversário: {ADVERSARIO.value}. Boa = o Tex cumpre E a Cacau acerta no máximo {TETO_DA_CACAU:.0%}.",
        "",
        f"{'tipo':<15} {'P em J':>7} {'seq.':>5} {'Tex ok':>7} {'boas':>5} {'boas+Pita no meio':>18}  "
        "taxa média da Cacau / Pita onde o Tex cumpre",
    ]
    grupos = sorted({(l["tipo"], l["p"], l["j"]) for l in linhas}, key=lambda g: (list(PROPOSTAS).index(g[0]), g[1], g[2]))
    for tipo, p, j in grupos:
        do_tipo = [l for l in linhas if (l["tipo"], l["p"], l["j"]) == (tipo, p, j)]
        if not do_tipo:
            continue
        tex_ok = [l for l in do_tipo if l["tex"]]
        boas = [l for l in tex_ok if l["cacau"] / l["repeticoes"] <= TETO_DA_CACAU]
        # "Pita no meio": a faixa dela no contrato, de 45% a 75%.
        boas_pita = [l for l in boas if 0.45 <= l["pita"] / l["repeticoes"] <= 0.75]
        media = lambda k: (sum(l[k] / l["repeticoes"] for l in tex_ok) / len(tex_ok)) if tex_ok else 0.0
        saida.append(
            f"{tipo:<15} {f'{p} em {j}':>7} {len(do_tipo):>5} {len(tex_ok):>7} {len(boas):>5} "
            f"{len(boas_pita):>18}  {media('cacau'):.0%} / {media('pita'):.0%}"
        )
    saida += ["", "Distribuição dos acertos da Cacau nas sequências em que o Tex cumpre (de 0 a N):"]
    for tipo, p, j in grupos:
        tex_ok = [l for l in linhas if (l["tipo"], l["p"], l["j"]) == (tipo, p, j) and l["tex"]]
        if tex_ok:
            n = tex_ok[0]["repeticoes"]
            contagem = [sum(1 for l in tex_ok if l["cacau"] == k) for k in range(n + 1)]
            saida.append(f"  {tipo:<15} {f'{p} em {j}':>7} {contagem}")
    tempo = sum(l["segundos"] for l in linhas)
    saida += ["", f"{len(linhas)} unidades, {tempo:.0f} s de processamento somado."]
    return "\n".join(saida) + "\n"


def main(argumentos: list[str] | None = None) -> int:
    analisador = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analisador.add_argument("--posicoes", type=int, default=4, help="posições por tipo")
    analisador.add_argument("--sequencias", type=int, default=20, help="sequências de dados por posição")
    analisador.add_argument("--repeticoes", type=int, default=20, help="tentativas da Cacau e da Pita por sequência")
    analisador.add_argument("--processos", type=int, default=os.cpu_count() or 4)
    analisador.add_argument("--tipos", default=",".join(PROPOSTAS), help="os tipos, separados por vírgula")
    analisador.add_argument("--grade", action="store_true", help="mede a GRADE de propostas, e não só a da T051")
    args = analisador.parse_args(argumentos)

    PASTA.mkdir(parents=True, exist_ok=True)
    feitas = {}
    if DIARIO.is_file():
        for linha in DIARIO.read_text(encoding="utf-8").splitlines():
            if linha.strip():
                registro = json.loads(linha)
                feitas[registro["chave"]] = registro

    # As posições saem no processo principal (são poucas e rápidas).
    unidades: list[dict] = []
    sementes = c.sementes_da_medicao(99, args.sequencias)
    with jg.JogadorGamao() as motor:
        for tipo in args.tipos.split(","):
            for indice, posicao in enumerate(posicoes_do_tipo(motor, tipo, args.posicoes)):
                propostas = GRADE[tipo] if args.grade else [PROPOSTAS[tipo]]
                for (p, j) in propostas:
                    for s in sementes:
                        chave = f"{tipo}|{p}|{j}|{indice}|{s}|{args.repeticoes}"
                        if chave in feitas:
                            continue
                        unidades.append({
                            "chave": chave, "tipo": tipo, "p": p, "j": j, "indice_posicao": indice, "semente": s,
                            "repeticoes": args.repeticoes,
                            "posicao": {
                                "tipo": posicao.tipo, "texto": posicao.texto, "marcadas": list(posicao.marcadas),
                                "p_inicial": posicao.p_inicial, "p_minimo": posicao.p_minimo, "p_maximo": posicao.p_maximo,
                            },
                        })
    print(f"{len(feitas)} unidades já no diário; {len(unidades)} a medir, em {args.processos} processos.", flush=True)

    inicio = time.perf_counter()
    with open(DIARIO, "a", encoding="utf-8") as diario, ProcessPoolExecutor(
        max_workers=args.processos, initializer=_abrir_motor
    ) as executor:
        futuros = [executor.submit(medir_unidade, u) for u in unidades]
        for feito, futuro in enumerate(as_completed(futuros), start=1):
            registro = futuro.result()
            diario.write(json.dumps(registro, ensure_ascii=False) + "\n")
            diario.flush()
            feitas[registro["chave"]] = registro
            if feito % 20 == 0 or feito == len(futuros):
                decorrido = time.perf_counter() - inicio
                print(f"  {feito}/{len(futuros)} ({decorrido:.0f} s)", flush=True)

    linhas = [r for r in feitas.values() if r["repeticoes"] == args.repeticoes and r["tipo"] in args.tipos.split(",")]
    texto = relatorio(linhas)
    RELATORIO.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
