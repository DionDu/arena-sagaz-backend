"""`POST /v1/tutoriais/usos` pela porta HTTP (T055 da spec 015).

Cada linha do §3 do contrato (`uso-do-tutorial.md`), com a pergunta que importa: além do
código certo, ficou alguma coisa gravada?

Só o verificador do Firebase é de mentira, e ele recusa de verdade o token que não
conhece. Os cabeçalhos, a validação, o serviço e o SQL são os de produção, sobre o SQLite
de `banco_de_aparelho_sqlite.py`.

⚠️ O cliente é o `AsyncClient` com `ASGITransport`, e não o `TestClient`: este roda o app
noutro laço de eventos, e a sessão do SQLite de memória pertence ao laço do teste.
"""
from __future__ import annotations

import json
import uuid
from typing import Any

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from api.aparelhos.repositorio import RepositorioAparelho
from api.configuracao import configuracoes
from api.main import app
from api.nucleo.seguranca_firebase import (
    IdentidadeFirebase,
    VerificadorTokenFake,
    definir_verificador,
)
from api.tutoriais.dependencias import obter_servico_uso_tutorial
from api.tutoriais.repositorio import RepositorioUsoTutorial
from api.tutoriais.servico import ServicoUsoTutorial
from tests.unitarios import test_ingestor_gamao as ingestor_gamao
from tests.unitarios.banco_de_aparelho_sqlite import abrir_banco, linhas, trocar_sql_do_uso
from tests.unitarios.modelo_do_uso_tutorial import corpo_do_exemplo, linhas_de_exemplo
from tests.unitarios.test_regras_do_uso_tutorial import FORA_DO_CONTRATO

# A fixture do ingestor do gamão, reaproveitada no caso da 1.7.0.
dimensoes_da_0042 = ingestor_gamao.dimensoes_da_0042

ROTA = "/v1/tutoriais/usos"
APARELHO = "3f2b8c1e-9a4d-4e6f-8b2a-1c3d5e7f9a0b"
UID = "firebase-uid-da-pessoa"
ID_USUARIO = "63385354-1e03-44bc-b2a3-82fdb8e34547"
TOKEN = "token-que-vale"

CABECALHOS = {
    "X-App-Version": "1.8.0",
    "X-Platform": "android",
    "Accept-Language": "pt",
    "X-Install-Id": APARELHO,
}
COM_CONTA = {**CABECALHOS, "Authorization": f"Bearer {TOKEN}"}
EXEMPLO = corpo_do_exemplo(linhas_de_exemplo()["C"])


def _pedido(**troca: Any) -> dict[str, Any]:
    return {"usos": [{**EXEMPLO, **troca}]}


@pytest_asyncio.fixture
async def banco(monkeypatch):
    trocar_sql_do_uso(monkeypatch)
    engine, sessao = await abrir_banco()
    await sessao.execute(
        text("INSERT INTO conta.vw001_usuario VALUES (:id, :uid)"),
        {"id": ID_USUARIO, "uid": UID},
    )
    await sessao.commit()
    app.dependency_overrides[obter_servico_uso_tutorial] = lambda: ServicoUsoTutorial(
        repo=RepositorioUsoTutorial(sessao),
        aparelhos=RepositorioAparelho(sessao),
        sessao=sessao,
    )
    definir_verificador(VerificadorTokenFake({TOKEN: IdentidadeFirebase(uid=UID)}))
    yield sessao
    definir_verificador(None)
    app.dependency_overrides.clear()
    await sessao.close()
    await engine.dispose()


@pytest_asyncio.fixture
async def cliente():
    # ⚠️ `raise_app_exceptions=False`: um estouro no servidor chega como o `500` que o app
    # veria, em vez de parar o teste com a exceção.
    transporte = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transporte, base_url="http://teste") as c:
        yield c


async def _gravados(sessao) -> list[dict]:
    return await linhas(
        sessao, "SELECT id_uso_tutorial, id_aparelho, id_usuario FROM log.vw005_uso_tutorial"
    )


async def _nada_gravado(sessao) -> bool:
    """Nem o uso, nem a linha do aparelho."""
    return not await _gravados(sessao) and not await linhas(
        sessao, "SELECT 1 FROM log.tb003_aparelho"
    )


# ═══════════════════════════════════════════════════════════════════════════
# 1. O que é aceito
# ═══════════════════════════════════════════════════════════════════════════


async def test_o_convidado_recebe_202_e_a_linha_fica_sem_pessoa(banco, cliente):
    resposta = await cliente.post(ROTA, headers=CABECALHOS, json=_pedido())
    assert resposta.status_code == 202
    assert resposta.json() == {"aceitos": 1}
    assert resposta.headers["cache-control"] == "no-store"
    assert await _gravados(banco) == [
        {"id_uso_tutorial": EXEMPLO["id"], "id_aparelho": APARELHO, "id_usuario": None}
    ]


async def test_com_conta_a_pessoa_vem_do_token(banco, cliente):
    """RF-TUT-116: e não do corpo, mesmo que ele tente dizê-la."""
    resposta = await cliente.post(ROTA, headers=COM_CONTA, json=_pedido(id_usuario="outra"))
    assert resposta.status_code == 202
    assert [u["id_usuario"] for u in await _gravados(banco)] == [ID_USUARIO]


async def test_o_mesmo_pedido_duas_vezes_da_uma_linha(banco, cliente):
    for _ in range(2):
        resposta = await cliente.post(ROTA, headers=CABECALHOS, json=_pedido())
        assert (resposta.status_code, resposta.json()) == (202, {"aceitos": 1})
    assert len(await _gravados(banco)) == 1


async def test_a_linha_de_outro_aparelho_e_202_sem_contar(banco, cliente):
    """O `202` não conta a ninguém que aquele identificador existe."""
    await cliente.post(ROTA, headers=CABECALHOS, json=_pedido())
    antes = await _gravados(banco)
    resposta = await cliente.post(
        ROTA, headers={**CABECALHOS, "X-Install-Id": str(uuid.uuid4())}, json=_pedido()
    )
    assert (resposta.status_code, resposta.json()) == (202, {"aceitos": 0})
    assert await _gravados(banco) == antes


# ═══════════════════════════════════════════════════════════════════════════
# 2. As recusas do §3
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "codigo_da_instalacao",
    [None, "", "lixo", "9ff1ea6f-6540-556f-879f-7a48f54bc5c3"],
    ids=["ausente", "vazio", "ilegível", "UUID v5"],
)
async def test_sem_aparelho_e_400(codigo_da_instalacao, banco, cliente):
    cabecalhos = {k: v for k, v in CABECALHOS.items() if k != "X-Install-Id"}
    if codigo_da_instalacao is not None:
        cabecalhos["X-Install-Id"] = codigo_da_instalacao
    resposta = await cliente.post(ROTA, headers=cabecalhos, json=_pedido())
    assert resposta.status_code == 400
    assert resposta.json()["codigo"] == "aparelho_invalido"
    assert await _nada_gravado(banco)


@pytest.mark.parametrize(
    "authorization",
    ["Bearer token-expirado", "Bearer ", "Bearer", "", "Basic abc", TOKEN],
    ids=["expirado", "vazio", "só o esquema", "cabeçalho vazio", "outro esquema", "sem esquema"],
)
async def test_o_token_que_nao_vale_e_401_e_nada_se_grava(authorization, banco, cliente):
    """⚠️ A diferença desta rota: nas outras de conta opcional, isto viraria convidado, e a
    linha de uma conta ficaria sem pessoa para sempre."""
    resposta = await cliente.post(
        ROTA, headers={**CABECALHOS, "Authorization": authorization}, json=_pedido()
    )
    assert resposta.status_code == 401
    assert resposta.json()["codigo"] == "token_invalido"
    assert await _nada_gravado(banco)


@pytest.mark.parametrize(
    "troca", [caso for _, caso in FORA_DO_CONTRATO], ids=[nome for nome, _ in FORA_DO_CONTRATO]
)
async def test_fora_do_contrato_e_422_e_nunca_500(troca, banco, cliente):
    """Os mesmos casos da validação, agora pela rota inteira."""
    resposta = await cliente.post(ROTA, headers=CABECALHOS, json=_pedido(**troca))
    assert resposta.status_code == 422
    assert await _nada_gravado(banco)


@pytest.mark.parametrize(
    "corpo",
    [
        json.dumps(_pedido(passos=9)).replace('"passos": 9', '"passos": NaN'),
        json.dumps(_pedido(passos=9)).replace('"passos": 9', '"passos": Infinity'),
        # Meio par de um emoji cortado: o JSON aceita, e o UTF-8 não escreve.
        json.dumps(_pedido(versao_app="\ud83d")),
        json.dumps(_pedido(tempos={"\ud83d": 1})),
        json.dumps({"usos": [EXEMPLO] * 21}),
        json.dumps({"usos": []}),
        json.dumps({}),
        json.dumps([]),
        "isto não é JSON",
        "",
    ],
    ids=[
        "NaN", "Infinity", "emoji cortado no valor", "emoji cortado na chave",
        "21 usos", "nenhum uso", "sem usos", "lista", "não é JSON", "vazio",
    ],
)  # fmt: skip
async def test_o_corpo_estranho_e_422_e_nunca_500(corpo, banco, cliente):
    """⚠️ Um `500` o app reenvia para sempre. Sem a `RotaQueNaoRepeteOCorpo`, os quatro
    primeiros eram recusados pela validação e estouravam ao escrever a recusa."""
    resposta = await cliente.post(
        ROTA,
        headers={**CABECALHOS, "Content-Type": "application/json"},
        content=corpo.encode("utf-8"),
    )
    assert resposta.status_code == 422
    assert await _nada_gravado(banco)


async def test_um_uso_ruim_no_lote_recusa_o_lote_inteiro(banco, cliente):
    corpo = {"usos": [EXEMPLO, {**EXEMPLO, "id": str(uuid.uuid4()), "jogo": "ludo"}]}
    resposta = await cliente.post(ROTA, headers=CABECALHOS, json=corpo)
    assert resposta.status_code == 422
    assert await _nada_gravado(banco)


async def test_o_422_diz_o_lugar_e_nao_repete_o_que_veio(banco, cliente):
    resposta = await cliente.post(ROTA, headers=CABECALHOS, json=_pedido(jogo="segredo"))
    [problema] = resposta.json()["detail"]
    assert problema["loc"] == ["body", "usos", 0, "jogo"]
    assert "segredo" not in resposta.text


async def test_sem_a_versao_do_app_e_400(banco, cliente):
    cabecalhos = {k: v for k, v in CABECALHOS.items() if k != "X-App-Version"}
    resposta = await cliente.post(ROTA, headers=cabecalhos, json=_pedido())
    assert resposta.status_code == 400
    assert await _nada_gravado(banco)


async def test_o_limite_por_ip_cobre_a_rota(banco, cliente, monkeypatch):
    monkeypatch.setattr(configuracoes, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(configuracoes, "RATE_LIMIT_ESCRITA_POR_MINUTO", 1)
    # Um IP só deste teste: o limitador guarda a contagem por processo.
    cabecalhos = {**CABECALHOS, "X-Forwarded-For": "203.0.113.55"}
    codigos = [
        (await cliente.post(ROTA, headers=cabecalhos, json=_pedido())).status_code
        for _ in range(2)
    ]
    assert codigos == [202, 429]


# ═══════════════════════════════════════════════════════════════════════════
# 3. A 1.7.0 em campo (§6 do contrato)
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "extra",
    [
        {"tutorial_convite": "aceito", "tutorial_pelo_botao": 2},
        {"tutorial_convite": "recusado", "tutorial_pelo_botao": 0},
        {"tutorial_pelo_botao": 0},
    ],
    ids=["aceitou", "recusou", "sem convite"],
)
async def test_o_js_extra_da_1_7_0_continua_aceito(extra, dimensoes_da_0042):
    """RF-TUT-068: o app 1.7.0 escreve o uso do tutorial no `js_extra` da partida do gamão.
    A partida continua valendo, e o texto fica gravado onde sempre ficou."""
    extensao = {**ingestor_gamao.EXTENSAO_PARTIDA, "js_extra": extra}
    evento = ingestor_gamao._evento(
        [ingestor_gamao._jogada(gamao=ingestor_gamao.EXTENSAO_JOGADA_CPU)],
        partida=ingestor_gamao._partida(gamao=extensao),
    )
    assert ingestor_gamao.validar_evento(evento) is None

    sessao = ingestor_gamao._SessaoQueAnota()
    await ingestor_gamao._repo(sessao)._gravar_partida_gamao("p1", extensao)
    [partida] = sessao.parametros_de("jogo_gamao.tb001_partida")
    assert json.loads(partida["js_extra"]) == extra
    # E nada dela é copiado para a tabela nova.
    assert not [sql for sql, _ in sessao.comandos if "tb005_uso_tutorial" in sql]
