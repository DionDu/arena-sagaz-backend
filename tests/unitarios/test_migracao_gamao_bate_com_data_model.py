"""🔒 A `0042_schema_jogo_gamao` diz o que o dono assinou, e cabe no que o motor escreve
(spec 014, T046; `data-model.md` §2 e §7).

O dono validou o `data-model.md` em 08/12/2026 (T003, §8zzzz104) e não confere
código de Alembic. Por isso a correspondência é mecânica:

1. **as colunas de cada tabela de fato**, com nome e ordem, são as da tabela do
   `data-model.md` (lido do repositório do app, quando está ao lado);
2. **os códigos da `tb901_regra_recusa`** são os que o motor emite: a lista
   `CODIGOS` do `recusa.rs` espelhado (nunca pula) e, com o executável, cada
   regra pedida num gesto feito para ela (os de `tests/recusa.rs` do laboratório);
3. **o pior texto cabe na coluna**: a posição (160), a jogada padrão (40) e as
   roladas de abertura (160, no formato e na conta do `CHECK`).

⚠️ Uma falha do item 1 quer dizer "o que foi aprovado não é o que vai rodar". O
conserto depende de qual dos dois está errado, e essa pergunta é do dono: nunca
"ajuste o teste para passar".
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from motores.gamao import contrato_gamao as cg
from motores.gamao import jogador_gamao as jg
from tests.unitarios.leitura_de_migracao import sql_do_upgrade

RAIZ = Path(__file__).resolve().parents[2]
MIGRACAO = RAIZ / "migrations" / "versions" / "0042_schema_jogo_gamao.py"
RECUSA_RS = jg.FONTES_DO_MOTOR / "src" / "recusa.rs"
DATA_MODEL = RAIZ.parent / "arena-sagaz-frontend" / "specs" / "014-jogo-gamao" / "data-model.md"
MODALIDADE = cg.modalidades_declaradas()[0]

#: O formato do GNU Backgammon ID, o mesmo dos dois `CHECK` da migração.
FORMATO_GNUBG_ID = re.compile(r"^[A-Za-z0-9+/]{14}:[A-Za-z0-9+/]{12}$")

#: O formato das roladas de abertura, o mesmo do `ck_gamao_dados_abertura`.
FORMATO_DADOS_ABERTURA = re.compile(r"^[1-6][1-6](,[1-6][1-6])*$")


# ── Leitura da migração e do documento ───────────────────────────────────────


def _colunas_da_migracao(tabela: str) -> list[str]:
    """As colunas do `CREATE TABLE jogo_gamao.<tabela>`, na ordem (sem as
    `CONSTRAINT`, que não são coluna)."""
    sql = sql_do_upgrade(MIGRACAO)
    inicio = sql.index(f"CREATE TABLE jogo_gamao.{tabela} (")
    corpo = sql[inicio : sql.index("\n        )", inicio)]
    colunas = []
    for linha in corpo.splitlines()[1:]:
        # Uma coluna é a linha que começa com um nome em minúsculas seguido de um
        # tipo; as continuações (`REFERENCES ...`, `CHECK ...`) e as `CONSTRAINT`
        # ficam de fora.
        achado = re.match(r"\s+([a-z][a-z0-9_]*)\s+(UUID|VARCHAR|SMALLINT|INTEGER|BIGINT|JSONB|TIMESTAMPTZ)", linha)
        if achado:
            colunas.append(achado.group(1))
    return colunas


def _ate_o_proximo_titulo(texto: str, inicio: int) -> str:
    """O trecho do documento de [inicio] até o próximo título (`##`, `###` ou
    `####`): a seção de uma tabela termina no título seguinte, de qualquer nível."""
    proximo = re.search(r"\n#{2,4} ", texto[inicio + 1 :])
    return texto[inicio : inicio + 1 + proximo.start()] if proximo else texto[inicio:]


def _colunas_do_documento(tabela: str) -> list[str]:
    """As colunas da tabela `jogo_gamao.<tabela>` no `data-model.md`, na ordem:
    a 1ª célula de cada linha (uma linha pode ter duas, `nu_dado_1` · `nu_dado_2`)."""
    texto = DATA_MODEL.read_text(encoding="utf-8")
    inicio = texto.index(f"#### `jogo_gamao.{tabela}`")
    secao = _ate_o_proximo_titulo(texto, inicio)
    colunas = []
    for linha in secao.splitlines():
        if not linha.startswith("| `"):
            continue
        primeira = linha.split("|")[1]
        colunas.extend(re.findall(r"`([a-z][a-z0-9_]*)`", primeira))
    return colunas


def codigos_da_migracao() -> dict[int, str]:
    """`{nu_regra: co_regra}` do `INSERT` da `tb901` na migração (o SQL executado)."""
    sql = sql_do_upgrade(MIGRACAO)
    inicio = sql.index("INSERT INTO jogo_gamao.tb901_regra_recusa")
    trecho = sql[inicio : sql.index("CREATE TABLE", inicio)]
    return {int(n): c for n, c in re.findall(r"\(\s*(\d+)\s*,\s*'([a-z_]+)'", trecho)}


def codigos_do_fonte() -> list[str]:
    """Os códigos do `CODIGOS` do `recusa.rs` espelhado, na ordem."""
    fonte = RECUSA_RS.read_text(encoding="utf-8")
    corpo = fonte[fonte.index("pub const CODIGOS") :]
    corpo = corpo[: corpo.index("];")]
    return re.findall(r'"([a-z_]+)"', corpo)


def _ou_pula() -> None:
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")


@pytest.fixture(scope="module")
def motor():
    _ou_pula()
    with jg.JogadorGamao() as m:
        yield m


# ── 1. As colunas assinadas ──────────────────────────────────────────────────


@pytest.mark.skipif(not DATA_MODEL.is_file(), reason="o repositorio do app nao esta ao lado")
@pytest.mark.parametrize("tabela", ["tb001_partida", "tb002_jogada", "tb003_recusa"])
def test_as_colunas_sao_as_do_data_model_na_ordem(tabela):
    do_documento = _colunas_do_documento(tabela)
    assert len(do_documento) >= 8, f"o leitor do documento achou só {do_documento}"
    assert _colunas_da_migracao(tabela) == do_documento


@pytest.mark.skipif(not DATA_MODEL.is_file(), reason="o repositorio do app nao esta ao lado")
def test_cada_dimensao_tem_os_codigos_do_data_model():
    """Os `INSERT` das dimensões de código têm os números e os códigos das tabelas
    do documento (as linhas `| n | `codigo` | ... |`)."""
    texto = DATA_MODEL.read_text(encoding="utf-8")
    sql = sql_do_upgrade(MIGRACAO)
    for tabela in ("tb901_regra_recusa", "tb902_motivo_parada_busca", "tb904_inicio_partida",
                   "tb905_motivo_fim", "tb906_jogada_acao", "tb907_situacao_vez"):
        inicio = texto.index(f"`jogo_gamao.{tabela}`")
        secao = _ate_o_proximo_titulo(texto, inicio)
        do_documento = {int(n): c for n, c in re.findall(r"^\| (\d+) \| `([a-z_0-9]+)` \|", secao, re.M)}
        comeco = sql.index(f"INSERT INTO jogo_gamao.{tabela}")
        trecho = sql[comeco : sql.index(")\n", sql.index("(9999", comeco))]
        da_migracao = {int(n): c for n, c in re.findall(r"\(\s*(\d+)\s*,\s*'([a-z_0-9]+)'", trecho)}
        assert da_migracao == do_documento, tabela


# ── 2. Os códigos de recusa são os do motor ──────────────────────────────────

#: Um gesto para cada regra. As posições são as de
#: `ia/jogos/jogo_gamao/motor_rust/tests/recusa.rs`: (j1, j2, meio, dados, feitos,
#: de, para, quem, regra). `para = None` é o toque numa pedra, sem destino.
GESTOS = (
    (((13, 1),), ((24, 2),), (0, 0), [5, 3], [], "24", None, None, "nao_e_sua_pedra"),
    (((10, 1),), ((24, 2),), (1, 0), [5, 3], [], "10", "5", None, "pedra_do_meio_primeiro"),
    (((13, 1), (8, 1)), ((24, 2),), (0, 0), [5, 3], [], "13", "11", None, "sem_destino_com_esses_dados"),
    (((13, 1), (6, 1)), ((8, 2),), (0, 0), [5, 3], [], "13", "8", None, "triangulo_trancado"),
    (((7, 1), (3, 1)), ((24, 2),), (0, 0), [3, 1], [], "3", "f", None, "ainda_nao_pode_tirar"),
    (((5, 1), (3, 1)), ((24, 2),), (0, 0), [6, 4], [], "3", "f", None, "tirar_so_a_mais_longe"),
    (((10, 1), (9, 1)), ((4, 2), (3, 2)), (0, 0), [6, 1], [], "10", "9", None, "precisa_usar_os_dois"),
    (((13, 1),), ((2, 2),), (0, 0), [6, 5], [], "13", "8", None, "precisa_usar_o_maior"),
    (((13, 1), (8, 1)), ((24, 2),), (0, 0), [5, 3], ["13-8", "8-5"], "8", None, None, "dados_usados"),
    (((13, 1),), ((24, 2),), (0, 0), [5, 3], [], "13", "8", 2, "nao_e_sua_vez"),
)


def montar(j1, j2, meio, vez: int = 1) -> str:
    """O texto canônico de uma posição (R-03): as 24 casas (J1 positivo, J2
    negativo), o meio, as pedras fora (15 menos as do tabuleiro e do meio) e a vez."""
    casas = [0] * 24
    for triangulo, n in j1:
        casas[triangulo - 1] += n
    for triangulo, n in j2:
        casas[triangulo - 1] -= n
    fora1 = 15 - sum(n for _, n in j1) - meio[0]
    fora2 = 15 - sum(n for _, n in j2) - meio[1]
    return f"{','.join(map(str, casas))}/{meio[0]},{meio[1]}/{fora1},{fora2}/{vez}"


def test_a_migracao_tem_os_codigos_do_motor_na_ordem_e_o_sentinela():
    do_fonte = codigos_do_fonte()
    assert len(do_fonte) == 10, f"o recusa.rs mudou de forma: {do_fonte}"
    assert codigos_da_migracao() == {**{n: c for n, c in enumerate(do_fonte, 1)}, 9999: "desconhecido"}


def test_cada_gesto_cobre_uma_regra_diferente():
    """O controle da tabela de gestos: as dez regras, uma vez cada."""
    assert sorted(g[-1] for g in GESTOS) == sorted(codigos_do_fonte())


@pytest.mark.parametrize("gesto", GESTOS, ids=[g[-1] for g in GESTOS])
def test_o_executavel_emite_cada_regra_da_migracao(motor, gesto):
    j1, j2, meio, dados, feitos, de, para, quem, regra = gesto
    resposta = motor.recusa(
        modalidade=MODALIDADE, posicao=montar(j1, j2, meio), dados=dados, feitos=feitos, de=de, para=para, quem=quem
    )
    assert resposta["regra"] == regra
    assert regra in codigos_da_migracao().values()
    # E os lugares no vocabulário padrão cabem nos `CHECK` da `tb003_recusa`.
    assert re.fullmatch(r"[1-9]|1[0-9]|2[0-4]|bar", resposta["de_padrao"])
    assert resposta.get("para_padrao") is None or re.fullmatch(
        r"[1-9]|1[0-9]|2[0-4]|off", resposta["para_padrao"]
    )


# ── 3. O pior texto cabe na coluna ───────────────────────────────────────────


def _coluna(tabela: str, coluna: str) -> int:
    """O tamanho do `VARCHAR(n)` da coluna na migração."""
    sql = sql_do_upgrade(MIGRACAO)
    inicio = sql.index(f"CREATE TABLE jogo_gamao.{tabela} (")
    return int(re.search(rf"\n\s+{coluna}\s+VARCHAR\((\d+)\)", sql[inicio:]).group(1))


def test_a_pior_posicao_que_o_motor_aceita_cabe_em_160(motor):
    """A conta da pior posição: cada casa vazia é `0` (1 caractere), cada pedra
    vermelha num triângulo acrescenta o sinal (`-1`), e só uma casa de cada lado
    pode ter 10 ou mais (um dígito a mais). O mais longo é o J2 espalhado em 15
    triângulos e o J1 com as 15 num só: 24 + 15 + 1 caracteres nas casas, 23
    vírgulas e o resto (`/0,0/0,0/2`)."""
    j2 = tuple((t, 1) for t in range(1, 16))
    j1 = ((24, 15),)
    pior = montar(j1, j2, (0, 0), vez=2)
    # O motor aceita a posição (a pergunta `estado` a valida inteira).
    assert motor.estado(modalidade=MODALIDADE, posicao=pior)["ok"] is True
    # A conta acima é o máximo: o meio e as pedras fora têm no máximo 2 dígitos.
    teto = (24 + 15 + 1) + 23 + len("/15,15/15,15/2")
    assert len(pior) <= teto
    assert teto <= _coluna("tb001_partida", "co_posicao_inicial")
    assert teto <= _coluna("tb002_jogada", "co_posicao_antes")


def test_a_pior_jogada_padrao_cabe_em_40(motor):
    """O teto da conta: a dupla tem 4 itens, e um item tem no máximo 7 caracteres
    (`bar/22*`: a entrada do meio que come); com os 3 espaços, 4 x 7 + 3 = 31. O
    exemplo mais longo que se monta (uma dupla de 3 que entra do meio e come
    quatro vezes) tem 28, porque só o 1º item sai do meio."""
    j2 = ((22, 1), (19, 1), (16, 1), (13, 1))
    posicao = montar(((6, 14),), j2, (1, 0))
    padrao = motor.padrao(
        modalidade=MODALIDADE, posicao=posicao, dados=[3, 3], movimentos=["m-22", "22-19", "19-16", "16-13"]
    )
    assert padrao["jogada"] == "bar/22* 22/19* 19/16* 16/13*"
    # Cada item da escrita padrão: origem (`bar` ou 1 a 24), destino (1 a 24 ou
    # `off`) e o `*` opcional. A expressão mostra que nenhum passa de 7.
    item = re.compile(r"(bar|[1-9]|1[0-9]|2[0-4])/([1-9]|1[0-9]|2[0-4]|off)\*?")
    assert max(len(x) for x in ("bar/22*", "24/18*", "6/off")) == 7
    assert all(item.fullmatch(x) for x in padrao["jogada"].split())
    assert len(padrao["jogada"]) == 28
    assert 4 * 7 + 3 <= _coluna("tb002_jogada", "co_jogada_padrao")
    # E o ID da situação tem a forma dos dois `CHECK`.
    assert FORMATO_GNUBG_ID.fullmatch(padrao["gnubg_id"])
    assert _coluna("tb002_jogada", "co_gnubg_id_antes") == _coluna("tb001_partida", "co_gnubg_id_inicial") == 27


def test_as_roladas_de_abertura_respeitam_o_formato_e_a_conta(motor):
    """Para 2.000 sementes, as roladas da abertura em texto (`44,26`) casam o
    `ck_gamao_dados_abertura`, a conta do `ck_gamao_abertura_conta` e cabem em 160."""
    maior = 0
    for semente in range(2000):
        abertura = motor.rolar_abertura(modalidade=MODALIDADE, semente=semente)
        texto = ",".join(f"{a}{b}" for a, b in abertura["roladas"])
        assert FORMATO_DADOS_ABERTURA.fullmatch(texto), texto
        assert len(texto) == 3 * len(abertura["roladas"]) - 1
        maior = max(maior, len(abertura["roladas"]))
    # Com chance de 1/6 de empate por rolada, 2.000 sementes têm alguma com 3 ou
    # mais roladas: o teste passou de fato pelo caso com empates.
    assert maior >= 3
    assert 3 * 53 - 1 <= _coluna("tb001_partida", "co_dados_abertura")
