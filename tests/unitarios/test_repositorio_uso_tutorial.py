"""O upsert do uso do tutorial, rodando de verdade (T054 da spec 015).

O SQL é o do repositório, num SQLite de memória (o que ele não prova está em
`banco_de_aparelho_sqlite.py`). Quem chama é o **serviço**: é nele que moram a linha do
aparelho, a pessoa e o `commit`.

Os casos são os do `contracts/uso-do-tutorial.md` §5 e §7 que se respondem no banco.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Optional

import pytest
import pytest_asyncio
from sqlalchemy import text

from api.aparelhos.repositorio import RepositorioAparelho
from api.tutoriais.modelos import UsoDoTutorial
from api.tutoriais.repositorio import COLUNAS, REENVIO, RepositorioUsoTutorial
from api.tutoriais.servico import ServicoUsoTutorial
from tests.unitarios.banco_de_aparelho_sqlite import abrir_banco, linhas, trocar_sql_do_uso
from tests.unitarios.modelo_do_uso_tutorial import (
    colunas_do_documento,
    corpo_do_exemplo,
    linhas_de_exemplo,
    secao_1,
)

EXEMPLOS = linhas_de_exemplo()
APARELHO = uuid.UUID("3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b")
OUTRO_APARELHO = uuid.UUID("7c21a0b4-1d2e-4f3a-9b4c-5d6e7f8091e9")
UID = "firebase-uid-da-pessoa"
ID_USUARIO = "63385354-1e03-44bc-b2a3-82fdb8e34547"


@pytest_asyncio.fixture
async def sessao(monkeypatch):
    trocar_sql_do_uso(monkeypatch)
    engine, s = await abrir_banco()
    await s.execute(
        text("INSERT INTO conta.vw001_usuario VALUES (:id, :uid)"),
        {"id": ID_USUARIO, "uid": UID},
    )
    await s.commit()
    yield s
    await s.close()
    await engine.dispose()


@pytest.fixture
def servico(sessao) -> ServicoUsoTutorial:
    return ServicoUsoTutorial(
        repo=RepositorioUsoTutorial(sessao),
        aparelhos=RepositorioAparelho(sessao),
        sessao=sessao,
    )


def _uso(**troca: Any) -> UsoDoTutorial:
    """O exemplo C no meio do caminho: convite aceito, 5º passo de 9."""
    corpo = {
        **corpo_do_exemplo(EXEMPLOS["C"]),
        "passo_maximo": 5,
        "tempos": {"chegada": 2800, "objetivo": 5100},
        "fim": "2027-01-13T23:15:31Z",
        **troca,
    }
    return UsoDoTutorial.model_validate(corpo)


async def _registrar(
    servico: ServicoUsoTutorial,
    *usos: UsoDoTutorial,
    aparelho: uuid.UUID = APARELHO,
    uid: Optional[str] = None,
) -> int:
    return await servico.registrar(
        usos=usos, id_aparelho=aparelho, plataforma="android", uid=uid
    )


async def _usos(sessao) -> list[dict]:
    """As linhas da tabela, sem o instante do servidor e com o JSON aberto."""
    achadas = await linhas(sessao, "SELECT * FROM log.vw005_uso_tutorial ORDER BY dh_inicio")
    for linha in achadas:
        del linha["dh_registro"]
        linha["js_tempo_passos"] = json.loads(linha["js_tempo_passos"])
        linha["ic_concluido"] = bool(linha["ic_concluido"])
    return achadas


# ═══════════════════════════════════════════════════════════════════════════
# A linha nova
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("letra", sorted(EXEMPLOS))
async def test_as_cinco_linhas_do_documento_se_gravam_como_estao_nele(letra, servico, sessao):
    exemplo = EXEMPLOS[letra]
    if exemplo["id_usuario"] is not None:
        await sessao.execute(
            text("INSERT INTO conta.vw001_usuario VALUES (:id, 'dono')"),
            {"id": exemplo["id_usuario"]},
        )

    aceitos = await _registrar(
        servico,
        UsoDoTutorial.model_validate(corpo_do_exemplo(exemplo)),
        aparelho=uuid.UUID(exemplo["id_aparelho"]),
        uid="dono" if exemplo["id_usuario"] else None,
    )

    assert aceitos == 1
    # O SQLite guarda o instante como texto ISO; o documento o escreve com `Z`.
    esperado = {
        **exemplo,
        "dh_inicio": exemplo["dh_inicio"].replace(" ", "T").replace("Z", "+00:00"),
        "dh_fim": exemplo["dh_fim"].replace(" ", "T").replace("Z", "+00:00"),
    }
    assert await _usos(sessao) == [esperado]


async def test_o_aparelho_que_nunca_apareceu_ganha_a_linha_dele(servico, sessao):
    """A FK exige a linha do aparelho, e o tutorial pode chegar antes dos detalhes."""
    await _registrar(servico, _uso())
    assert await linhas(
        sessao, "SELECT id_aparelho, ic_legado, co_plataforma FROM log.tb003_aparelho"
    ) == [{"id_aparelho": str(APARELHO), "ic_legado": 0, "co_plataforma": "android"}]


async def test_o_aparelho_que_ja_existia_nao_perde_os_detalhes(servico, sessao):
    await sessao.execute(
        text(
            "INSERT INTO log.tb003_aparelho (id_aparelho, co_plataforma, no_modelo) "
            "VALUES (:a, 'ios', 'iPhone15,4')"
        ),
        {"a": str(APARELHO)},
    )
    await _registrar(servico, _uso())
    assert await linhas(sessao, "SELECT co_plataforma, no_modelo FROM log.tb003_aparelho") == [
        {"co_plataforma": "ios", "no_modelo": "iPhone15,4"}
    ]


async def test_a_gravacao_faz_commit(servico, sessao):
    """⚠️ Sem o `commit`, a linha morre com a sessão da requisição, e o `202` faria o
    app apagar da fila o que ninguém guardou. O `rollback` apaga o que não foi
    confirmado, e a linha tem de sobreviver a ele."""
    await _registrar(servico, _uso())
    await sessao.rollback()
    assert len(await _usos(sessao)) == 1


async def test_o_token_vale_mas_a_conta_nao_existe_aqui(servico, sessao):
    await _registrar(servico, _uso(), uid="uid-sem-conta")
    assert (await _usos(sessao))[0]["id_usuario"] is None


# ═══════════════════════════════════════════════════════════════════════════
# O reenvio
# ═══════════════════════════════════════════════════════════════════════════


async def test_a_mesma_linha_duas_vezes_da_uma_igual(servico, sessao):
    assert await _registrar(servico, _uso()) == 1
    antes = await _usos(sessao)
    # "Já igual" também conta como aceita: o app precisa poder apagá-la.
    assert await _registrar(servico, _uso()) == 1
    assert await _usos(sessao) == antes and len(antes) == 1


async def test_a_mesma_linha_duas_vezes_no_MESMO_lote_da_uma(servico, sessao):
    """Num `INSERT` com várias linhas o Postgres recusaria o lote inteiro."""
    assert await _registrar(servico, _uso(passo_maximo=2), _uso(passo_maximo=6)) == 2
    assert [u["nu_passo_maximo"] for u in await _usos(sessao)] == [6]


async def test_a_linha_mais_nova_avanca_e_conclui(servico, sessao):
    await _registrar(servico, _uso())
    await _registrar(
        servico,
        _uso(passo_maximo=9, tempos=EXEMPLOS["C"]["js_tempo_passos"], fim="2027-01-13T23:15:49Z"),
    )
    linha = (await _usos(sessao))[0]
    assert (linha["nu_passo_maximo"], linha["ic_concluido"]) == (9, True)
    assert linha["js_tempo_passos"] == EXEMPLOS["C"]["js_tempo_passos"]
    assert linha["dh_fim"] == "2027-01-13T23:15:49+00:00"


async def test_a_antiga_depois_da_nova_mantem_o_maior_avanco(servico, sessao):
    """RF-TUT-065: o envio fora de ordem dá no mesmo. ⚠️ Cada tempo se compara
    sozinho: `objetivo` é maior na antiga, `chegada` na nova, e as duas ficam."""
    await _registrar(
        servico,
        _uso(
            passo_maximo=9,
            tempos={"chegada": 3000, "objetivo": 4000, "vez": 4300},
            fim="2027-01-13T23:15:49Z",
        ),
    )
    await _registrar(servico, _uso(passo_maximo=2, tempos={"chegada": 2800, "objetivo": 5100}))

    linha = (await _usos(sessao))[0]
    assert (linha["nu_passo_maximo"], linha["ic_concluido"]) == (9, True)
    assert linha["js_tempo_passos"] == {"chegada": 3000, "objetivo": 5100, "vez": 4300}
    assert linha["dh_fim"] == "2027-01-13T23:15:49+00:00"


async def test_a_linha_que_chega_sem_tempo_nenhum(servico, sessao):
    """O convite ainda sem resposta não tem passo; dois JSON vazios dão um vazio, e não
    NULL, que a coluna recusa."""
    vazio = {"resposta": None, "passo_maximo": 0, "tempos": {}}
    await _registrar(servico, _uso(**vazio))
    await _registrar(servico, _uso(**vazio))
    assert (await _usos(sessao))[0]["js_tempo_passos"] == {}

    await _registrar(servico, _uso())
    await _registrar(servico, _uso(**vazio))
    assert (await _usos(sessao))[0]["js_tempo_passos"] == {"chegada": 2800, "objetivo": 5100}


async def test_a_resposta_preenche_a_vazia_e_depois_nao_muda(servico, sessao):
    await _registrar(servico, _uso(resposta=None, passo_maximo=0, tempos={}))
    assert (await _usos(sessao))[0]["co_resposta_convite"] is None
    await _registrar(servico, _uso(resposta="aceito"))
    await _registrar(servico, _uso(resposta="recusado"))
    await _registrar(servico, _uso(resposta=None))
    assert (await _usos(sessao))[0]["co_resposta_convite"] == "aceito"


async def test_o_que_ja_estava_gravado_nao_muda(servico, sessao):
    """Um reenvio com tudo diferente só mexe nas cinco colunas do `data-model.md` §1.4.
    ⚠️ E não estoura um `CHECK`: o passo 12 de 12 vira 9 de 9, que é o total gravado."""
    await _registrar(servico, _uso())
    antes = (await _usos(sessao))[0]
    aceitos = await _registrar(
        servico,
        _uso(
            jogo="velha",
            variante="3x3",
            versao_tutorial=2,
            personagem="tex",
            origem="convite",
            modo="vs_cpu",
            passos=12,
            passo_maximo=12,
            inicio="2027-01-13T23:00:00Z",
            offset=60,
            versao_app="1.9.0",
            idioma="de",
        ),
        uid=UID,
    )
    assert aceitos == 1
    depois = (await _usos(sessao))[0]
    assert {c for c in depois if depois[c] != antes[c]} == {"nu_passo_maximo", "ic_concluido"}
    assert (depois["nu_passo_maximo"], depois["qt_passos"]) == (9, 9)


async def test_a_resposta_nao_entra_numa_linha_aberta_pelo_botao(servico, sessao):
    """O `ck003` recusaria, e a recusa viraria um `500` que o app repete para sempre."""
    await _registrar(servico, _uso(origem="botao_partida", resposta=None))
    assert await _registrar(servico, _uso(origem="convite", resposta="aceito")) == 1
    linha = (await _usos(sessao))[0]
    assert (linha["co_origem"], linha["co_resposta_convite"]) == ("botao_partida", None)


# ═══════════════════════════════════════════════════════════════════════════
# De quem é a linha
# ═══════════════════════════════════════════════════════════════════════════


async def test_outro_aparelho_nao_toca_na_linha(servico, sessao):
    """RF-TUT-117. E a linha dele que veio no mesmo lote é gravada."""
    await _registrar(servico, _uso())
    antes = await _usos(sessao)

    da_vizinha = _uso(id=str(uuid.uuid4()), inicio="2027-01-13T23:15:30Z")
    aceitos = await _registrar(
        servico,
        _uso(passo_maximo=9, fim="2027-01-13T23:59:00Z"),
        da_vizinha,
        aparelho=OUTRO_APARELHO,
    )

    assert aceitos == 1
    depois = await _usos(sessao)
    assert depois[0] == antes[0]
    assert depois[1]["id_aparelho"] == str(OUTRO_APARELHO)


async def test_o_reenvio_com_conta_nao_preenche_a_pessoa(servico, sessao):
    """RF-TUT-116: o que o convidado viu continua sem pessoa."""
    await _registrar(servico, _uso())
    await _registrar(servico, _uso(passo_maximo=6), uid=UID)
    linha = (await _usos(sessao))[0]
    assert (linha["id_usuario"], linha["nu_passo_maximo"]) == (None, 6)


async def test_a_pessoa_da_primeira_vez_fica(servico, sessao):
    await _registrar(servico, _uso(), uid=UID)
    await _registrar(servico, _uso(passo_maximo=6))
    linha = (await _usos(sessao))[0]
    assert (linha["id_usuario"], linha["nu_passo_maximo"]) == (ID_USUARIO, 6)


# ═══════════════════════════════════════════════════════════════════════════
# O SQL contra o documento
# ═══════════════════════════════════════════════════════════════════════════


def test_o_insert_escreve_todas_as_colunas_menos_a_do_banco():
    """Uma coluna nova esquecida aqui ficaria no padrão dela, calada."""
    do_documento = [coluna for coluna, _ in colunas_do_documento(secao_1())]
    assert [*COLUNAS, "dh_registro"] == do_documento


def test_o_reenvio_so_mexe_no_que_o_documento_diz():
    """`data-model.md` §1.4: cinco colunas mudam. ⚠️ `id_usuario` não é uma delas."""
    assert set(REENVIO) == {
        "co_resposta_convite",
        "nu_passo_maximo",
        "ic_concluido",
        "js_tempo_passos",
        "dh_fim",
    }
