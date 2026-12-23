"""A exclusão de conta esvazia a pessoa no uso do tutorial (T056 da spec 015, F-17).

O repositório da conta e o serviço do uso são os de verdade, sobre o mesmo SQLite: é a
ordem entre os dois que interessa (o reenvio que chega DEPOIS da exclusão).
"""
from __future__ import annotations

import uuid
from typing import Any, Optional

import pytest
import pytest_asyncio
from sqlalchemy import text

from api.aparelhos.repositorio import RepositorioAparelho
from api.conta.repositorio import RepositorioUsuario
from api.tutoriais.modelos import UsoDoTutorial
from api.tutoriais.repositorio import RepositorioUsoTutorial
from api.tutoriais.servico import ServicoUsoTutorial
from tests.unitarios.banco_de_aparelho_sqlite import abrir_banco, linhas, trocar_sql_do_uso
from tests.unitarios.modelo_do_uso_tutorial import corpo_do_exemplo, linhas_de_exemplo

APARELHO = uuid.UUID("3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b")
EU, MEU_UID = "63385354-1e03-44bc-b2a3-82fdb8e34547", "uid-meu"
OUTRA_PESSOA, UID_DA_OUTRA = "00000000-0000-4000-8000-000000000001", "uid-da-outra"

MEU_USO = "11111111-1111-4111-8111-111111111111"
USO_DA_OUTRA = "22222222-2222-4222-8222-222222222222"
USO_DO_CONVIDADO = "33333333-3333-4333-8333-333333333333"


@pytest_asyncio.fixture
async def sessao(monkeypatch):
    """O banco com duas contas e três usos: o meu, o de outra pessoa e o do convidado."""
    trocar_sql_do_uso(monkeypatch)
    engine, s = await abrir_banco()
    await s.execute(
        text("INSERT INTO conta.vw001_usuario VALUES (:eu, :meu_uid), (:outra, :uid_da_outra)"),
        {"eu": EU, "meu_uid": MEU_UID, "outra": OUTRA_PESSOA, "uid_da_outra": UID_DA_OUTRA},
    )
    await _mandar(s, MEU_USO, uid=MEU_UID)
    await _mandar(s, USO_DA_OUTRA, uid=UID_DA_OUTRA)
    await _mandar(s, USO_DO_CONVIDADO, uid=None)
    yield s
    await s.close()
    await engine.dispose()


async def _mandar(sessao, id_uso: str, *, uid: Optional[str], **troca: Any) -> None:
    corpo = {**corpo_do_exemplo(linhas_de_exemplo()["C"]), "id": id_uso, "passo_maximo": 5, **troca}
    await ServicoUsoTutorial(
        repo=RepositorioUsoTutorial(sessao), aparelhos=RepositorioAparelho(sessao), sessao=sessao
    ).registrar(
        usos=[UsoDoTutorial.model_validate(corpo)],
        id_aparelho=APARELHO,
        plataforma="android",
        uid=uid,
    )


async def _usos(sessao) -> dict[str, dict]:
    achadas = await linhas(sessao, "SELECT * FROM log.vw005_uso_tutorial")
    return {linha.pop("id_uso_tutorial"): linha for linha in achadas}


@pytest.fixture
def excluir(sessao):
    """A exclusão como ela acontece: a identidade sai da conta e os vínculos se esvaziam."""

    async def _excluir() -> None:
        await sessao.execute(
            text("UPDATE conta.vw001_usuario SET co_identidade_externa = NULL WHERE id_usuario = :i"),
            {"i": EU},
        )
        await RepositorioUsuario(sessao).remover_dados_vinculados(EU)
        await sessao.commit()

    return _excluir


async def test_a_linha_fica_sem_a_pessoa_e_as_dos_outros_nao_mudam(sessao, excluir):
    """⚠️ Sem o `WHERE`, a exclusão de uma conta esvaziaria a pessoa de todas."""
    antes = await _usos(sessao)
    assert antes[MEU_USO]["id_usuario"] == EU

    await excluir()

    depois = await _usos(sessao)
    assert depois[MEU_USO] == {**antes[MEU_USO], "id_usuario": None}
    assert depois[USO_DA_OUTRA] == antes[USO_DA_OUTRA]
    assert depois[USO_DA_OUTRA]["id_usuario"] == OUTRA_PESSOA
    assert depois[USO_DO_CONVIDADO] == antes[USO_DO_CONVIDADO]


@pytest.mark.parametrize("uid", [MEU_UID, UID_DA_OUTRA, None], ids=["o antigo", "outra", "nenhum"])
async def test_o_reenvio_atrasado_nao_traz_a_pessoa_de_volta(uid, sessao, excluir):
    """O app estava sem rede quando a conta acabou, e a linha sobe depois: o avanço entra,
    a pessoa não. O token antigo ainda vale por até uma hora."""
    await excluir()
    await _mandar(sessao, MEU_USO, uid=uid, passo_maximo=8)
    linha = (await _usos(sessao))[MEU_USO]
    assert (linha["id_usuario"], linha["nu_passo_maximo"]) == (None, 8)


async def test_a_linha_que_so_sobe_depois_da_exclusao_nasce_sem_pessoa(sessao, excluir):
    await excluir()
    nova = str(uuid.uuid4())
    await _mandar(sessao, nova, uid=MEU_UID)
    assert (await _usos(sessao))[nova]["id_usuario"] is None
