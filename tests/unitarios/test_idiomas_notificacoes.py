"""As notificações com os cinco idiomas (spec 013, B5, B6 e B7)."""
import pytest
from fastapi.testclient import TestClient

from api.configuracao import configuracoes
from api.main import app
from api.notificacoes.reacoes_do_desafio import FRASES
from api.notificacoes.rotas import obter_servico_notificacoes
from api.notificacoes.servico import (
    IDIOMAS_COM_TOPICO,
    ServicoNotificacoes,
    topico_do_idioma,
)
from api.nucleo.idiomas import IDIOMAS_DO_APP

SEGREDO = "segredo-de-teste"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(configuracoes, "ADMIN_BROADCAST_TOKEN", SEGREDO)
    c = TestClient(app)
    yield c
    app.dependency_overrides.clear()


def test_ha_um_topico_por_idioma():
    assert IDIOMAS_COM_TOPICO == IDIOMAS_DO_APP
    assert topico_do_idioma("de") == "todos_de"
    assert topico_do_idioma("fr") == "todos_fr"


@pytest.mark.parametrize("idioma", ["de", "fr"])
def test_o_envio_por_topico_aceita_o_idioma_novo(client, idioma: str):
    registro: list = []

    def enviador(titulo, corpo, dados, topico, condicao):
        registro.append(topico)
        return "fake-msg-id"

    app.dependency_overrides[obter_servico_notificacoes] = (
        lambda: ServicoNotificacoes(enviador=enviador)
    )
    r = client.post(
        "/v1/notificacoes/broadcast",
        headers={"X-Admin-Token": SEGREDO},
        json={"titulo": "x", "corpo": "y", "idioma": idioma},
    )
    assert r.status_code == 200
    assert registro == [f"todos_{idioma}"]


def test_sem_idioma_o_topico_geral_nao_muda(client):
    registro: list = []

    def enviador(titulo, corpo, dados, topico, condicao):
        registro.append(topico)
        return "fake-msg-id"

    app.dependency_overrides[obter_servico_notificacoes] = (
        lambda: ServicoNotificacoes(enviador=enviador)
    )
    r = client.post(
        "/v1/notificacoes/broadcast",
        headers={"X-Admin-Token": SEGREDO},
        json={"titulo": "x", "corpo": "y"},
    )
    assert r.status_code == 200
    assert registro == ["todos"]


def test_todo_idioma_tem_as_frases_da_reacao():
    """Sem a entrada, o `IDIOMA_DE_RESERVA` responderia calado."""
    for idioma in IDIOMAS_DO_APP:
        assert idioma in FRASES, idioma
        assert FRASES[idioma].keys() == FRASES["pt"].keys(), idioma


@pytest.mark.parametrize("idioma", ["de", "fr"])
def test_a_frase_da_reacao_nao_e_a_copia_do_ingles(idioma: str):
    """A T076 (spec 013): até ela, `de` e `fr` repetiam o inglês."""
    for chave, texto in FRASES[idioma].items():
        assert texto != FRASES["en"][chave], (idioma, chave)


def test_a_frase_em_frances_respeita_o_espaco_que_nao_quebra():
    """Em francês, `? ! : ;` levam antes o espaço que não quebra (U+00A0). Hoje
    as frases não têm essa pontuação; o cadeado vale para quando tiverem."""
    for chave, texto in FRASES["fr"].items():
        for sinal in "?!:;":
            assert f" {sinal}" not in texto, (chave, sinal)


def test_os_marcadores_das_frases_novas_continuam_inteiros():
    """`{quantas}` é o único substituível: sem ele, o número não chegaria."""
    for idioma in ("de", "fr"):
        assert "{quantas}" in FRASES[idioma]["varias"], idioma
        assert "{quantas}" not in FRASES[idioma]["uma"], idioma
