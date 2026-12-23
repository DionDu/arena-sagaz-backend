"""🔒 A MIGRAÇÃO 0044 CORRESPONDE AO `data-model.md` §1 QUE O DONO VALIDOU (T052).

POR QUE ESTE CADEADO EXISTE
---------------------------
O dono valida o `data-model.md`, e não o código do Alembic. Então a garantia de
que a migração diz o que o documento prometeu precisa ser MECÂNICA: sem isto, uma
coluna a mais, um tipo trocado ou um `NOT NULL` esquecido chegariam ao banco sem
nada acusar. É o irmão de `test_migracao_aparelho_bate_com_data_model.py`, para a
tabela do uso do tutorial (spec 015).

O QUE ELE COMPARA
-----------------
  · cada COLUNA: nome, tipo, restrição e ORDEM, e que são vinte;
  · a FK para o aparelho, com o `ON DELETE CASCADE`, e que ela é a única;
  · os cinco `CHECK`, pelo TEXTO inteiro (o documento os escreve em SQL), e não
    só pelo nome;
  · os três ÍNDICES, com as colunas;
  · a VIEW, com todas as colunas da tabela, listadas e na ordem;
  · o id da revisão e a migração de que ela depende.

⚠️ Nunca "ajuste o teste para passar": se ele falhar, ou a migração divergiu do
que o dono validou (conserta-se a migração), ou o modelo precisa mudar - e isso é
decisão do dono, com o `data-model.md` mudando primeiro.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.unitarios.leitura_de_migracao import (
    sem_comentarios_sql,
    sql_do_upgrade,
    tabelas_do_sql,
)
from tests.unitarios.modelo_do_uso_tutorial import (
    colunas_do_documento,
    linhas_da_tabela_de_colunas,
    secao_1,
)

RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "migrations" / "versions" / "0044_uso_tutorial.py"
TABELA = "log.tb005_uso_tutorial"
VIEW = "log.vw005_uso_tutorial"


@pytest.fixture(scope="module")
def documento() -> str:
    return secao_1()


@pytest.fixture(scope="module")
def sql() -> str:
    """O SQL do `upgrade()` da 0044, sem os comentários `--`."""
    assert MIGRACAO.is_file(), f"a migração não está em {MIGRACAO}"
    return sem_comentarios_sql(sql_do_upgrade(MIGRACAO))


@pytest.fixture(scope="module")
def tabela(sql) -> dict[str, object]:
    return tabelas_do_sql(sql)[TABELA]


def _num_espaco_so(texto: str) -> str:
    """O texto com os espaços e as quebras de linha colapsados: a migração e o
    documento quebram as linhas em lugares diferentes, e isso não é diferença."""
    return " ".join(texto.split())


def _checks(texto: str) -> dict[str, str]:
    """`{nome: corpo}` de cada `CONSTRAINT <nome> CHECK (...)`, com os parênteses
    casados (o corpo do `ck003` tem parênteses dentro)."""
    achados: dict[str, str] = {}
    for casou in re.finditer(r"CONSTRAINT (\w+)\s+CHECK \(", texto):
        profundidade, fim = 1, casou.end()
        while profundidade:
            profundidade += {"(": 1, ")": -1}.get(texto[fim], 0)
            fim += 1
        achados[casou.group(1)] = _num_espaco_so(texto[casou.end() : fim - 1])
    return achados


def _indices(texto: str) -> dict[str, str]:
    """`{índice: colunas}` de cada `CREATE INDEX` na tabela do uso."""
    return {
        nome: _num_espaco_so(colunas)
        for nome, colunas in re.findall(
            rf"CREATE INDEX (\w+)\s+ON {re.escape(TABELA)} \(([^)]+)\)", texto
        )
    }


# ═══════════════════════════════════════════════════════════════════════════
# Os casos
# ═══════════════════════════════════════════════════════════════════════════


def test_a_revisao_e_a_que_o_documento_escreve(documento) -> None:
    """O documento, o arquivo e o id dizem o mesmo, com até 32 caracteres (o teto
    de `alembic_version.version_num`)."""
    revisao = re.search(r"\*\*Revisão:\*\* `([0-9a-z_]+)`", documento).group(1)
    fonte = MIGRACAO.read_text(encoding="utf-8")
    assert f'revision: str = "{revisao}"' in fonte
    assert MIGRACAO.stem == revisao and len(revisao) <= 32
    assert 'down_revision: Union[str, None] = "0043_desafio_gamao"' in fonte


def test_as_colunas_batem_NA_ORDEM_com_tipo_e_restricao(documento, tabela) -> None:
    do_documento = colunas_do_documento(documento)
    assert len(do_documento) == 20, "o dono validou vinte colunas"
    assert tabela["colunas"] == do_documento


def test_a_unica_fk_e_a_do_aparelho_com_cascata(documento, sql) -> None:
    clausula = "REFERENCES log.tb003_aparelho(id_aparelho) ON DELETE CASCADE"
    do_aparelho = next(
        linha for linha in linhas_da_tabela_de_colunas(documento) if linha[0] == "id_aparelho"
    )
    assert clausula in do_aparelho[2]
    assert re.search(rf"id_aparelho\s+UUID\s+NOT NULL\s+{re.escape(clausula)}", sql)
    assert sql.count("REFERENCES") == 1, "a pessoa não tem FK (precedente da 0016)"


def test_os_cinco_checks_batem_pelo_TEXTO(documento, sql, tabela) -> None:
    do_documento = _checks(documento)
    assert sorted(do_documento) == [
        "ck001_origem",
        "ck002_modo",
        "ck003_resposta",
        "ck004_passos",
        "ck005_concluido",
    ]
    assert _checks(sql) == do_documento
    # E nenhuma constraint nomeada de outra espécie.
    assert tabela["constraints"] == {nome: "CHECK" for nome in do_documento}


def test_os_tres_indices_batem(documento, sql) -> None:
    do_documento = _indices(documento)
    assert do_documento == {
        "ix_uso_tutorial_aparelho": "id_aparelho",
        "ix_uso_tutorial_usuario": "id_usuario",
        "ix_uso_tutorial_jogo": "co_jogo, nu_versao_tutorial",
    }
    assert _indices(sql) == do_documento
    assert len(re.findall(r"CREATE (?:UNIQUE )?INDEX", sql)) == 3


def test_a_view_LISTA_todas_as_colunas_na_ordem(documento, sql, tabela) -> None:
    """⚠️ A lição da 0017: view com `SELECT *` não enxerga coluna acrescentada
    depois. Aqui ela lista, e lista todas."""
    assert f"`{VIEW}`" in documento
    assert "SELECT *" not in sql
    casou = re.search(
        rf"CREATE VIEW {re.escape(VIEW)} AS\s+SELECT(.*?)\bFROM {re.escape(TABELA)}\b", sql, re.S
    )
    assert casou, f"a migração não cria a view {VIEW} sobre a tabela"
    da_view = [c.strip().split(".")[-1] for c in casou.group(1).split(",")]
    assert da_view == [coluna for coluna, _ in tabela["colunas"]]


def test_so_existe_CREATE_e_comentario(sql) -> None:
    """RF-TUT-069: nenhum comando que toque em coisa existente. Uma tabela, uma
    view, três índices e o comentário, e nada mais."""
    verbos = re.findall(r"^\s*(CREATE \w+|COMMENT ON|ALTER|DROP|INSERT|UPDATE|DELETE)\b", sql, re.M)
    assert sorted(verbos) == [
        "COMMENT ON",
        "CREATE INDEX",
        "CREATE INDEX",
        "CREATE INDEX",
        "CREATE TABLE",
        "CREATE VIEW",
    ]
