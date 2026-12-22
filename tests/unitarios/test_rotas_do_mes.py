"""A rota `GET /v1/desafios/meu-mes` com o mês escolhido (spec 015, T007, F-11).

O pedido atravessa a aplicação inteira: os cabeçalhos da 1.7.0, a leitura do
parâmetro, o SQL de verdade e o modelo da resposta (`corpos_da_1_7_0.py`). O que só
aparece aqui, e não nos testes do serviço: o **código HTTP e o corpo** das recusas, o
texto exato que a 1.7.0 recebe, e o `?mes=` vazio.
"""

from __future__ import annotations

import pytest

from api.desafios.rotas import router
from tests.unitarios.corpos_da_1_7_0 import (
    EU,
    RETRATO_DA_CONTA,
    RETRATO_DO_CONVIDADO,
    pedir_o_mes,
)

CONTA_E_CONVIDADO = pytest.mark.parametrize("quem", [EU, None], ids=["conta", "convidado"])


@pytest.mark.parametrize(
    "quem, retrato",
    [(EU, RETRATO_DA_CONTA), (None, RETRATO_DO_CONVIDADO)],
    ids=["conta", "convidado"],
)
async def test_o_corpo_da_1_7_0_e_o_mesmo_mais_um_campo_no_fim(monkeypatch, quem, retrato):
    """Caractere a caractere: o retrato, com `primeiro_mes` antes da última chave."""
    resposta = await pedir_o_mes(monkeypatch, quem=quem)

    assert resposta.status_code == 200
    assert resposta.text == retrato[:-1] + ',"primeiro_mes":"2026-09"}'


@CONTA_E_CONVIDADO
async def test_o_mes_atual_com_e_sem_parametro_sao_iguais(monkeypatch, quem):
    com = await pedir_o_mes(monkeypatch, quem=quem, consulta="?mes=2026-10")
    sem = await pedir_o_mes(monkeypatch, quem=quem)

    assert com.text == sem.text


@pytest.mark.parametrize("quem, resolvidos", [(EU, 1), (None, 0)], ids=["conta", "convidado"])
async def test_o_mes_passado(monkeypatch, quem, resolvidos):
    corpo = (await pedir_o_mes(monkeypatch, quem=quem, consulta="?mes=2026-09")).json()

    assert corpo["mes"] == "2026-09"
    assert [d["dia"] for d in corpo["dias"]] == ["2026-09-30", "2026-09-10"]
    assert corpo["resolvidos"] == resolvidos


@CONTA_E_CONVIDADO
@pytest.mark.parametrize("escrito", ["2026-13", "10/2026", "", "2026-10-01", "outubro"])
async def test_o_malformado_e_o_vazio(monkeypatch, quem, escrito):
    """⚠️ Com `codigo`: o `422` que o FastAPI daria sozinho não o tem."""
    resposta = await pedir_o_mes(monkeypatch, quem=quem, consulta=f"?mes={escrito}")

    assert resposta.status_code == 422
    assert resposta.json()["codigo"] == "mes_invalido"


@CONTA_E_CONVIDADO
async def test_o_futuro_e_o_antes_do_primeiro_tem_a_MESMA_resposta(monkeypatch, quem):
    """Novembro tem um desafio aprovado no banco, e a resposta não pode contar isso."""
    futuro = await pedir_o_mes(monkeypatch, quem=quem, consulta="?mes=2026-11")
    antes = await pedir_o_mes(monkeypatch, quem=quem, consulta="?mes=2026-08")

    assert (futuro.status_code, futuro.json()["codigo"]) == (404, "mes_sem_desafio")
    assert (antes.status_code, antes.text) == (futuro.status_code, futuro.text)


async def test_parametro_desconhecido_continua_ignorado(monkeypatch):
    """É o que deixa o app novo falar com o servidor antigo, e o contrário."""
    com = await pedir_o_mes(monkeypatch, quem=EU, consulta="?algo=1")

    assert com.text == (await pedir_o_mes(monkeypatch, quem=EU)).text


def test_a_rota_vem_antes_da_que_casa_com_tudo():
    """`/{id_desafio}` na frente leria `meu-mes` como UUID e responderia `422`."""
    caminhos = [r.path for r in router.routes]

    assert caminhos.index("/meu-mes") < caminhos.index("/{id_desafio}")
