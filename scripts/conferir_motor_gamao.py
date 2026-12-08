"""O PORTÃO DE BUILD DO MOTOR DO GAMÃO: a imagem joga igual ao aparelho? (spec 014,
T045; o Dockerfile o chama na T909).

═══════════════════════════════════════════════════════════════════════════
POR QUE ISTO É UM PORTÃO, E NÃO UM COMANDO QUE ALGUÉM RODA
═══════════════════════════════════════════════════════════════════════════

Quem rola os dados, joga a calibração e escolhe o gabarito do desafio do gamão é
o executável `servidor_de_jogadas_gamao`, compilado do mesmo crate Rust que o
aplicativo embarca. Na imagem do Railway ele é **compilado no próprio build**
(o `.exe` da máquina do dono não serve em `linux/amd64`). A pergunta, a cada
imagem, é:

    *este binário, compilado aqui, é o motor do aparelho?*

É o irmão do `conferir_motor_xadrez.py`, ao lado dele no Dockerfile.

═══════════════════════════════════════════════════════════════════════════
⚠️ O QUE ELE CONFERE
═══════════════════════════════════════════════════════════════════════════

1. **As três travas da abertura** (`motores/gamao/jogador_gamao.py`): o carimbo
   dos fontes contra o crate do espelho, o SHA-256 do contrato, a versão do
   `Cargo.toml`. A falha diz qual trava foi.
2. **O Magno não joga gamão** (R-18): pedido cru ao executável, a resposta tem de
   ser `nivel_desconhecido`. Um contrato errado que o declarasse apareceria aqui.
3. **Os três arquivos de vetores** (`motores/gamao/vetores_gamao.py`, a 3ª ponta
   de SC-002): os dados e a abertura, as jogadas dos personagens e as dicas, e a
   escrita padrão internacional (o GNU Backgammon ID e a jogada `8/5* 6/5`). Uma
   rolada diferente nesta máquina mudaria os dados do desafio; uma jogada
   diferente, o adversário calibrado; uma escrita diferente, o que o banco guarda.
   Aqui, dentro da imagem, a conferência **nunca pula**.

═══════════════════════════════════════════════════════════════════════════
COMO SE USA
═══════════════════════════════════════════════════════════════════════════

    .venv\\Scripts\\python scripts\\conferir_motor_gamao.py

Sai com `0` quando tudo passa, `1` quando algo falha, e a mensagem diz o que
esperava, o que veio e o que fazer.
"""

from __future__ import annotations

import sys
from pathlib import Path

# ⚠️ A raiz do backend entra no caminho de busca: `python scripts/este.py` põe
# `scripts/` no `sys.path`, e não a raiz. Sem isto, `import motores` falha.
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from motores.gamao import contrato_gamao, vetores_gamao  # noqa: E402
from motores.gamao.jogador_gamao import (  # noqa: E402
    JogadorGamao,
    MotorDartDivergente,
    MotorDartIndisponivel,
    resumo_dos_fontes,
)

#: Quantas divergências de cada arquivo a mensagem mostra (as outras só contam).
MOSTRAR_ATE = 10


def magno_recusado(motor: JogadorGamao, modalidade: str) -> str | None:
    """O problema, se o executável aceitar o Magno; `None` se recusar como deve.

    O pedido vai CRU (`motor.pedir`), sem passar por `buscar`: o `buscar` recusa
    o Magno antes de chegar ao executável, e o que se quer provar aqui é a recusa
    DELE, lendo o contrato que recebeu.
    """
    resposta = motor.pedir(
        {
            "operacao": "buscar",
            "modalidade": modalidade,
            "posicao": contrato_gamao.posicao_inicial(modalidade),
            "dados": [3, 1],
            "nivel": "magno",
            "semente": 1,
        }
    )
    if resposta.get("ok") is False and resposta.get("erro") == "nivel_desconhecido":
        return None
    return f"{modalidade}: o Magno não foi recusado com nivel_desconhecido ({resposta})"


def main() -> int:
    """Confere as três coisas e devolve o código de saída."""
    # ⚠️ O console do Windows é cp1252, e os ✅/⛔ desta saída o derrubariam com
    # `UnicodeEncodeError`. Dentro da imagem (UTF-8) esta linha não faz nada.
    for canal in (sys.stdout, sys.stderr):
        if hasattr(canal, "reconfigure"):
            canal.reconfigure(encoding="utf-8", errors="replace")

    try:
        motor = JogadorGamao()
    except (MotorDartDivergente, MotorDartIndisponivel) as erro:
        print(f"⛔ a abertura do executável do gamão falhou:\n{erro}")
        return 1

    falhas: list[str] = []
    with motor:
        print(
            f"✅ abertura: carimbo {motor.resumo_do_motor[:16]} = espelho "
            f"{resumo_dos_fontes()[:16]}; contrato {contrato_gamao.sha256_do_contrato()[:16]}; "
            f"versão {motor.abertura['versao']}"
        )
        for modalidade in contrato_gamao.modalidades_declaradas():
            problema = magno_recusado(motor, modalidade)
            if problema:
                falhas.append(problema)
            else:
                print(f"✅ {modalidade}: o Magno é recusado (nivel_desconhecido)")

        for apelido, divergencias in vetores_gamao.conferir_todos(motor).items():
            total = vetores_gamao.total_de_casos(apelido)
            if divergencias:
                falhas.append(
                    f"vetores de {apelido}: {len(divergencias)} divergência(s) em {total} casos; "
                    "as primeiras:\n    " + "\n    ".join(divergencias[:MOSTRAR_ATE])
                )
            else:
                print(f"✅ os {total} vetores de {apelido} batem")

    if falhas:
        print("⛔ o executável do gamão desta imagem não joga como o do aparelho:")
        for falha in falhas:
            print(f"  - {falha}")
        return 1
    print("✅ o motor do gamão desta imagem é o do aparelho.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
