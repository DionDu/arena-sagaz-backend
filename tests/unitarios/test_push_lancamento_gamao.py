"""Testes do push de lançamento do Gamão (`scripts/push_lancamento_gamao.py`).

Nenhum deles envia nada: a função que fala com a API é trocada por uma falsa. O
alvo são os erros que o FCM não acusa (um tópico errado devolve sucesso e não
chega a ninguém) e o envio por engano ou em dobro.
"""
import importlib.util
import io
import urllib.error
from pathlib import Path

import pytest

from api.notificacoes.servico import ServicoNotificacoes
from api.nucleo.idiomas import IDIOMAS_DO_APP

# `scripts/` não é um pacote: o arquivo é carregado pelo caminho.
_CAMINHO = Path(__file__).resolve().parents[2] / "scripts" / "push_lancamento_gamao.py"
_spec = importlib.util.spec_from_file_location("push_lancamento_gamao", _CAMINHO)
push = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(push)


@pytest.fixture
def enviados(monkeypatch):
    """Troca o envio por um falso e devolve a lista do que teria saído."""
    lista = []

    def falso(url_base, token, corpo):
        lista.append((url_base, corpo["idioma"]))
        return {"id_mensagem": "id-falso", "condicao": "falsa"}

    monkeypatch.setattr(push, "enviar", falso)
    monkeypatch.setenv("ADMIN_BROADCAST_TOKEN", "token-de-teste")
    return lista


def test_ha_um_texto_por_idioma_do_app_e_nenhum_repetido():
    assert set(push.TEXTOS) == set(IDIOMAS_DO_APP)
    for campo in ("titulo", "corpo"):
        assert len({t[campo] for t in push.TEXTOS.values()}) == len(IDIOMAS_DO_APP)


def test_o_magno_nao_e_anunciado():
    """Ele se recusa a jogar gamão: prometê-lo seria mentir para quem abre."""
    assert all("Magno" not in t["titulo"] + t["corpo"] for t in push.TEXTOS.values())


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
def test_o_destino_e_o_idioma_e_novidades(idioma):
    """Passa o corpo pelo MESMO serviço da rota, com um enviador que só anota."""
    destinos = []

    def enviador_falso(titulo, corpo, dados, topico, condicao):
        destinos.append((topico, condicao, dados))
        return "id-falso"

    # `**` abre o dicionário em argumentos com nome: os campos são os mesmos.
    ServicoNotificacoes(enviador_falso).enviar_broadcast(**push.montar_corpo(idioma))
    assert destinos == [
        (None, f"'todos_{idioma}' in topics && 'novidades' in topics", {"rota": "/home"})
    ]


def test_sem_enviar_e_so_ensaio(enviados):
    assert push.main(["--ambiente", "prd"]) == 0
    assert enviados == []


def test_a_producao_pede_a_palavra_enviar(enviados, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "sim")
    assert push.main(["--ambiente", "prd", "--enviar"]) == 1
    assert enviados == []

    monkeypatch.setattr("builtins.input", lambda _: "ENVIAR")
    assert push.main(["--ambiente", "prd", "--enviar"]) == 0
    assert enviados == [(push.URL_DA_API["prd"], i) for i in push.TEXTOS]


def test_idioma_repetido_sai_uma_vez_so(enviados):
    assert push.main(["--ambiente", "des", "--enviar", "--idiomas", "pt", "pt"]) == 0
    assert enviados == [(push.URL_DA_API["des"], "pt")]


def test_na_falha_para_e_diz_o_que_falta(enviados, monkeypatch, capsys):
    """O primeiro sai, o segundo é recusado: nada depois dele pode sair."""
    chamados = []

    def falso(url_base, token, corpo):
        chamados.append(corpo["idioma"])
        if corpo["idioma"] == "en":
            raise urllib.error.HTTPError(url_base, 500, "erro", {}, io.BytesIO(b"x"))
        return {"id_mensagem": "id-falso"}

    monkeypatch.setattr(push, "enviar", falso)
    assert push.main(["--ambiente", "des", "--enviar"]) == 1
    assert chamados == ["pt", "en"]
    assert "--idiomas en es de fr" in capsys.readouterr().out


def test_sem_resposta_nao_manda_repetir_o_idioma_duvidoso(enviados, monkeypatch, capsys):
    """Com o tempo esgotado o push pode ter saído: repetir avisaria em dobro."""
    def falso(url_base, token, corpo):
        raise TimeoutError("tempo esgotado")

    monkeypatch.setattr(push, "enviar", falso)
    assert push.main(["--ambiente", "des", "--enviar"]) == 1
    saida = capsys.readouterr().out
    assert "SEM RESPOSTA" in saida and "--idiomas en es de fr" in saida
