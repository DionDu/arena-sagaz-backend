"""🔒 A `0043_desafio_gamao` corresponde ao `data-model.md` §3 da spec 014 (T047).

O dono valida o documento, e não o Alembic (a folha de aval de 08/12/2026,
§8zzzz104). Este cadeado lê as duas tabelas da §3:

  · §3.1, os tipos: `| 80 | `gamao_comer` | Coma pedras do adversario | `gamao` |`
    (número, código, nome e jogo, linha a linha);
  · §3.2, as medidas: `| 80 | `pedras_comidas` | `contagem` | `maior_melhor` | ...`
    (número, código, unidade e direção). A procedência e o jogo são os que o
    documento declara para todas (`tabuleiro`, `gamao`).

⛔ Nunca "ajuste o teste para passar": se ele falhar, ou a migração divergiu do que
o dono validou (conserta-se a migração), ou o modelo precisa mudar, e isso é
decisão do dono, com o `data-model.md` mudando primeiro.

⚠️ Pula com motivo quando o frontend não está ao lado (o documento mora lá). Os
cadeados que não dependem dele (o 4, a migração contra o manifesto, e os de
migração aditiva) continuam rodando.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.unitarios.leitura_de_migracao import sql_do_upgrade

RAIZ = Path(__file__).resolve().parents[2]
DATA_MODEL = RAIZ.parent / "arena-sagaz-frontend" / "specs" / "014-jogo-gamao" / "data-model.md"
MIGRACAO = RAIZ / "migrations" / "versions" / "0043_desafio_gamao.py"


@pytest.fixture(scope="module")
def secao_3() -> str:
    """Só a §3 do documento (o Desafio do Dia do gamão), até a §4."""
    if not DATA_MODEL.is_file():
        pytest.skip(f"o data-model da spec 014 nao esta no disco: {DATA_MODEL}")
    texto = DATA_MODEL.read_text(encoding="utf-8")
    inicio = texto.index("## 3. O Desafio do Dia")
    return texto[inicio : texto.index("## 4. ", inicio)]


def _tuplas_do_insert(tabela: str) -> list[tuple[str, ...]]:
    """As linhas do `INSERT` da [tabela] na migração, cada uma como a tupla dos
    seus valores (números e textos sem as aspas)."""
    sql = sql_do_upgrade(MIGRACAO)
    inicio = sql.index(f"INSERT INTO desafio.{tabela}")
    trecho = sql[sql.index("VALUES", inicio) :]
    # O trecho deste `INSERT` acaba onde começa o próximo (ou no fim do SQL).
    proximo = trecho.find("INSERT INTO")
    trecho = trecho if proximo < 0 else trecho[:proximo]
    linhas = re.findall(r"\(\s*(\d+\s*,[^()]*)\)", trecho)
    # Cada valor separado por vírgula, sem espaços nem aspas.
    return [tuple(v.strip().strip("'") for v in linha.split(",")) for linha in linhas]


def test_os_tipos_sao_os_do_documento(secao_3):
    # `| 80 | `gamao_comer` | Coma pedras do adversario | `gamao` |`
    do_documento = re.findall(r"^\| (\d+) \| `([a-z_]+)` \| ([^|]+?) \| `([a-z]+)` \|$", secao_3, re.M)
    assert len(do_documento) == 5, do_documento
    da_migracao = _tuplas_do_insert("tb901_tipo_desafio")
    assert [tuple(t) for t in do_documento] == da_migracao


def test_as_medidas_sao_as_do_documento(secao_3):
    # `| 80 | `pedras_comidas` | `contagem` | `maior_melhor` | ...`
    do_documento = re.findall(r"^\| (\d+) \| `([a-z_]+)` \| `([a-z_]+)` \| `([a-z_]+)` \|", secao_3, re.M)
    assert len(do_documento) == 6, do_documento
    # O documento declara a procedência e o jogo para todas.
    assert "`co_procedencia = 'tabuleiro'` e `co_jogo = 'gamao'` em todas" in secao_3
    da_migracao = _tuplas_do_insert("tb902_catalogo_feito")
    # Na migração: (número, código, nome, unidade, direção, procedência, jogo).
    assert [(n, c, u, d) for n, c, _, u, d, _, _ in da_migracao] == [tuple(m) for m in do_documento]
    assert {(p, j) for *_, p, j in da_migracao} == {("tabuleiro", "gamao")}


def test_os_numeros_estao_na_faixa_do_gamao():
    """80-89 nas duas dimensões (a faixa do documento), e o downgrade apaga só ela."""
    for tabela in ("tb901_tipo_desafio", "tb902_catalogo_feito"):
        assert all(80 <= int(t[0]) <= 89 for t in _tuplas_do_insert(tabela)), tabela
    texto = MIGRACAO.read_text(encoding="utf-8")
    assert "nu_feito BETWEEN 80 AND 85" in texto
    assert "nu_tipo_desafio BETWEEN 80 AND 84" in texto
