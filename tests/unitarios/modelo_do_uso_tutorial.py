"""A LEITURA DO `data-model.md` §1 DA SPEC 015 - a tabela do uso do tutorial.

⚠️ **Não é um arquivo de teste**: não tem caso nenhum. É a peça que três testes
compartilham, para que os três leiam o mesmo documento do mesmo jeito:

* o cadeado da migração (T052) lê as COLUNAS, com tipo e restrição;
* o da validação do envio (T053) lê as LARGURAS, para comparar com os tetos do
  modelo;
* o da validação e o do repositório leem as CINCO LINHAS DE EXEMPLO do §1.3, que
  o dono leu e aprovou: elas têm de passar pela API como estão no documento.
"""
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
DATA_MODEL = (
    RAIZ.parent
    / "arena-sagaz-frontend"
    / "specs"
    / "015-tutoriais-e-historico"
    / "data-model.md"
)


def secao_1() -> str:
    """Só o §1 do documento, até o §2.

    ⚠️ Sem o documento, FALHA (e não `skip`): sem ele não há contra o que
    comparar.
    """
    assert DATA_MODEL.is_file(), f"o data-model.md não está em {DATA_MODEL}"
    texto = DATA_MODEL.read_text(encoding="utf-8")
    inicio = texto.index("## 1. ")
    return texto[inicio : texto.index("\n## 2. ", inicio)]


def linhas_da_tabela_de_colunas(secao: str) -> list[tuple[str, str, str]]:
    """`[(coluna, tipo, restrição)]` do §1.1, na ordem e sem as crases."""
    linhas = secao.splitlines()
    inicio = next(i for i, l in enumerate(linhas) if l.startswith("| coluna | tipo |"))
    colunas: list[tuple[str, str, str]] = []
    for linha in linhas[inicio + 2 :]:
        if not linha.startswith("|"):
            break
        # As três primeiras células; a quarta ("o quê") é prosa.
        nome, tipo, restricao = [
            c.strip().replace("`", "") for c in linha.strip().strip("|").split("|")[:3]
        ]
        colunas.append((nome, tipo, restricao))
    return colunas


def colunas_do_documento(secao: str) -> list[tuple[str, str]]:
    """`[(coluna, "TIPO RESTRIÇÃO")]`, na forma que `tabelas_do_sql` dá às colunas
    da migração: maiúsculas, espaços colapsados e sem a cláusula `REFERENCES`
    (a FK é conferida em caso próprio)."""
    return [
        (
            nome,
            " ".join(f"{tipo} {re.split(r'REFERENCES', restricao)[0]}".upper().split()),
        )
        for nome, tipo, restricao in linhas_da_tabela_de_colunas(secao)
    ]


def larguras_do_documento() -> dict[str, int]:
    """`{coluna: n}` de cada `VARCHAR(n)` do §1.1."""
    return {
        nome: int(casou.group(1))
        for nome, tipo, _ in linhas_da_tabela_de_colunas(secao_1())
        if (casou := re.fullmatch(r"VARCHAR\((\d+)\)", tipo))
    }


# ═══════════════════════════════════════════════════════════════════════════
# As cinco linhas de exemplo (§1.3)
# ═══════════════════════════════════════════════════════════════════════════


def uuid_do_exemplo(abreviado: str) -> str:
    """Um UUID v4 inteiro, sempre o mesmo, para o identificador abreviado do
    documento (`0b6f…a1`, `C-19f2…`).

    O documento abrevia porque o valor não importa; o que importa é que o mesmo
    texto dê o mesmo aparelho (o exemplo A e o C são do mesmo). `uuid5` dá um
    valor fixo por texto, e os dois campos trocados o tornam um v4 válido, que é o
    que a API exige de um aparelho.
    """
    base = uuid.uuid5(uuid.NAMESPACE_URL, f"exemplo:{abreviado}")
    return str(uuid.UUID(int=base.int, version=4))


def _valor(texto: str) -> Any:
    """Um valor do documento como Python: `NULL`, `true`, número, JSON ou texto."""
    if texto == "NULL":
        return None
    if texto in ("true", "false"):
        return texto == "true"
    if re.fullmatch(r"-?\d+", texto):
        return int(texto)
    if texto.startswith("{"):
        return json.loads(texto)
    return texto


def linhas_de_exemplo() -> dict[str, dict[str, Any]]:
    """As cinco linhas do §1.3, `{"A": {coluna: valor}, ...}`.

    ⚠️ **Lidas do documento, e não copiadas para cá**: uma cópia envelheceria no
    dia em que um exemplo mudasse (o C já ganhou um passo, na T042).

    Uma linha do documento pode trazer várias colunas (`co_versao_app` ·
    `co_idioma`); aí os valores vêm na mesma ordem, com o mesmo separador.
    """
    texto = secao_1()
    texto = texto[texto.index("### 1.3") : texto.index("### 1.4")]
    exemplos: dict[str, dict[str, Any]] = {}
    # Cada exemplo começa por "**A. " no começo de uma linha.
    for pedaco in re.split(r"^(?=\*\*[A-E]\. )", texto, flags=re.M)[1:]:
        linha: dict[str, Any] = {}
        for celulas in re.findall(r"^\| (`.+?`) \| (.+?) \|$", pedaco, re.M):
            colunas, valores = (re.findall(r"`([^`]*)`", c) for c in celulas)
            assert len(colunas) == len(valores), f"não sei ler {celulas}"
            linha.update(zip(colunas, map(_valor, valores)))
        for coluna in ("id_uso_tutorial", "id_aparelho", "id_usuario"):
            if linha[coluna] is not None:
                linha[coluna] = uuid_do_exemplo(linha[coluna])
        exemplos[pedaco[2]] = linha
    assert sorted(exemplos) == list("ABCDE"), "o §1.3 mudou de forma"
    return exemplos


def corpo_do_exemplo(linha: dict[str, Any]) -> dict[str, Any]:
    """A linha do §1.3 como o app a mandaria (`uso-do-tutorial.md` §1).

    ⚠️ O aparelho e a pessoa não entram (vêm do pedido), nem a conclusão (o
    servidor a calcula).
    """
    return {
        "id": linha["id_uso_tutorial"],
        "jogo": linha["co_jogo"],
        "variante": linha["co_variante"],
        "versao_tutorial": linha["nu_versao_tutorial"],
        "personagem": linha["co_personagem"],
        "origem": linha["co_origem"],
        "modo": linha["co_modo"],
        "resposta": linha["co_resposta_convite"],
        "passos": linha["qt_passos"],
        "passo_maximo": linha["nu_passo_maximo"],
        "tempos": linha["js_tempo_passos"],
        "inicio": linha["dh_inicio"].replace(" ", "T"),
        "fim": linha["dh_fim"].replace(" ", "T"),
        "offset": linha["nu_offset_minuto"],
        "versao_app": linha["co_versao_app"],
        "idioma": linha["co_idioma"],
    }
