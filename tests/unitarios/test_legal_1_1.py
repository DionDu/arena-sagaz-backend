"""A moldura HTML das páginas legais com a 1.1 e os cinco idiomas
(spec 013, T116, B3; `contracts/legal-1.1.md` §4 e §6).

O que este arquivo trava, e que o `test_legal.py` de antes (que não muda) não cobre:

- a **1.0** continua com o bloco `<p class="app">` de identificação, e a **1.1** sai
  **sem** ele (o que o bloco dizia virou o item 1 de cada documento);
- `<title>` e `<h1>` citam o app e o desenvolvedor **nas duas versões** (o motivo das
  duas recusas da Google Play em 26/11/2026);
- todo idioma da fonte (`IDIOMAS_DO_APP`) tem entrada nos dicionários da moldura;
- `/legal/1.0/de/...` é 404 para sempre; `/legal/1.1/de/...` abre;
- a versão vigente é a que a variável `LEGAL_VERSAO_VIGENTE` manda: com `1.0`
  (o `prd` até a virada), `/legal/de/termos` responde 404 e `/legal/pt/termos` é a
  1.0; com `1.1`, os cinco idiomas abrem.

A suíte inteira roda com a vigente em `1.0` (o `conftest.py` da raiz do backend). Os
testes da vigente `1.1` a trocam por `monkeypatch`: `VERSAO_LEGAL` é lida a cada
requisição, então a troca vale dentro do teste e é desfeita no fim.
"""
import re

import pytest
from fastapi.testclient import TestClient

from api.legal import rotas
from api.main import app
from api.nucleo.idiomas import IDIOMAS_DO_APP

DOCUMENTOS = ("termos", "privacidade", "exclusao-conta")


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def vigente_1_1(monkeypatch):
    """Faz a página `/legal/<idioma>/<doc>` e o JSON do app servirem a 1.1, como o
    `prd` depois da virada (sem a variável de ambiente)."""
    monkeypatch.setattr(rotas, "VERSAO_LEGAL", "1.1")


def _h1s(html: str) -> list[str]:
    return re.findall(r"<h1>(.*?)</h1>", html, re.DOTALL)


def _title(html: str) -> str:
    return re.search(r"<title>(.*?)</title>", html, re.DOTALL).group(1)


# ── os dicionários da moldura têm todos os idiomas da fonte ──────────────────


def test_idiomas_da_moldura_derivam_da_fonte():
    assert rotas.IDIOMAS == IDIOMAS_DO_APP


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
def test_todo_idioma_tem_entrada_nos_dicionarios_da_moldura(idioma: str):
    assert set(rotas._TITULOS[idioma]) == set(DOCUMENTOS)
    for dicionario in (rotas._TITULO_LOJA, rotas._MARCAS_DUPLAS, rotas._MARCA):
        assert dicionario[idioma].strip(), idioma


def test_identificacao_continua_so_com_pt_en_es():
    """O bloco só serve à 1.0, que não tem `de` nem `fr`: não ganha entrada."""
    assert set(rotas._IDENTIFICACAO) == {"pt", "en", "es"}


def test_a_regra_da_identificacao_e_um_conjunto_escrito():
    assert rotas._VERSOES_COM_IDENTIFICACAO_NA_MOLDURA == {"1.0"}


@pytest.mark.parametrize(
    ("idioma", "titulo_da_ficha", "marcas"),
    [
        ("de", "Schach, Dame &amp; Tic Tac Toe", "Sharp Arena / Arena Sagaz"),
        ("fr", "Échecs, Dames et Morpion", "Arène Sagace / Arena Sagaz"),
    ],
)
def test_os_textos_novos_sao_os_de_textos_da_moldura(idioma, titulo_da_ficha, marcas):
    assert rotas._TITULO_LOJA[idioma] == titulo_da_ficha
    assert rotas._MARCAS_DUPLAS[idioma] == marcas


def test_pt_en_es_nao_mudaram():
    """Os valores de antes da spec 013 (a prova do aditivo do `rotas.py`)."""
    assert rotas._TITULO_LOJA["pt"] == "Xadrez, Damas e Jogo da Velha"
    assert rotas._TITULO_LOJA["en"] == "Chess, Checkers &amp; Tic Tac Toe"
    assert rotas._TITULO_LOJA["es"] == "Ajedrez, Damas y Tres en Raya"
    assert rotas._MARCAS_DUPLAS["pt"] == "Arena Sagaz / Sharp Arena"
    assert rotas._MARCAS_DUPLAS["en"] == "Sharp Arena / Arena Sagaz"
    assert rotas._MARCAS_DUPLAS["es"] == "Arena Sagaz / Sharp Arena"


# ── a 1.0 com o bloco, a 1.1 sem ─────────────────────────────────────────────


@pytest.mark.parametrize("idioma", ["pt", "en", "es"])
@pytest.mark.parametrize("documento", DOCUMENTOS)
def test_a_1_0_sai_com_o_bloco_de_identificacao(client, idioma, documento):
    r = client.get(f"/legal/1.0/{idioma}/{documento}")
    assert r.status_code == 200
    assert '<p class="app">' in r.text


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
@pytest.mark.parametrize("documento", DOCUMENTOS)
def test_a_1_1_sai_sem_o_bloco_de_identificacao(client, idioma, documento):
    r = client.get(f"/legal/1.1/{idioma}/{documento}")
    assert r.status_code == 200
    assert '<p class="app">' not in r.text


@pytest.mark.parametrize("versao", ["1.0", "1.1"])
@pytest.mark.parametrize("documento", DOCUMENTOS)
def test_title_e_h1_citam_o_app_e_o_desenvolvedor_nas_duas_versoes(
    client, versao, documento
):
    """O que a Google Play avalia (26/11/2026): o `<title>` e o único `<h1>` da
    página de exclusão de conta citam o app e o desenvolvedor."""
    r = client.get(f"/legal/{versao}/en/{documento}")
    titulos = _h1s(r.text)
    assert len(titulos) == 1, "a página tem de ter UM <h1>"
    for texto in (_title(r.text), titulos[0]):
        assert "Chess, Checkers &amp; Tic Tac Toe" in texto
        assert "Sharp Arena" in texto and "Arena Sagaz" in texto
        assert "Fernando da Silva" in texto
    assert _title(r.text) == titulos[0]


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
def test_title_e_h1_da_1_1_citam_o_titulo_da_loja_do_idioma(client, idioma):
    r = client.get(f"/legal/1.1/{idioma}/privacidade")
    titulo = rotas._TITULOS[idioma]["privacidade"]
    esperado = (
        f"{titulo} - {rotas._TITULO_LOJA[idioma]} "
        f"({rotas._MARCAS_DUPLAS[idioma]}) - Fernando da Silva"
    )
    assert _title(r.text) == esperado
    assert _h1s(r.text) == [esperado]
    # O rodapé continua igual nas duas versões.
    assert (
        f"<footer>{rotas._TITULO_LOJA[idioma]} · {rotas._MARCAS_DUPLAS[idioma]} "
        "· Fernando da Silva · Santiago Data</footer>"
    ) in r.text


def test_a_identificacao_da_1_1_mora_no_item_1_do_documento(client):
    """O que o bloco dizia na moldura está no corpo: o desenvolvedor e o pacote."""
    html = client.get("/legal/1.1/en/exclusao-conta").text
    assert "Fernando da Silva" in html
    assert "com.santiagodata.arenasagaz" in html


# ── o seletor de idiomas só oferece o que abre ───────────────────────────────


def _idiomas_do_seletor(html: str) -> list[str]:
    nav = re.search(r'<nav class="idiomas">(.*?)</nav>', html, re.DOTALL).group(1)
    return re.findall(r">([A-Z]{2})</a>", nav)


def test_o_seletor_da_1_0_tem_so_tres_idiomas(client):
    html = client.get("/legal/1.0/pt/termos").text
    assert _idiomas_do_seletor(html) == ["PT", "EN", "ES"]


def test_o_seletor_da_1_1_tem_os_cinco(client):
    html = client.get("/legal/1.1/pt/termos").text
    assert _idiomas_do_seletor(html) == ["PT", "EN", "ES", "DE", "FR"]
    # E cada link aponta para a mesma versão fixa.
    assert '<a href="/legal/1.1/de/termos">DE</a>' in html


def test_cada_link_do_seletor_abre(client):
    """Nenhum idioma oferecido leva a 404 (a página não cria o próprio erro)."""
    for versao in ("1.0", "1.1"):
        html = client.get(f"/legal/{versao}/pt/termos").text
        for href in re.findall(r'<a href="(/legal/[^"]+)">[A-Z]{2}</a>', html):
            assert client.get(href).status_code == 200, href


# ── de e fr: 404 na 1.0, abertos na 1.1 ──────────────────────────────────────


@pytest.mark.parametrize("idioma", ["de", "fr"])
@pytest.mark.parametrize("documento", DOCUMENTOS)
def test_a_1_0_nao_tem_de_nem_fr(client, idioma, documento):
    assert client.get(f"/legal/1.0/{idioma}/{documento}").status_code == 404


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
@pytest.mark.parametrize("documento", DOCUMENTOS)
def test_a_1_1_abre_nos_cinco_idiomas_e_e_imutavel(client, idioma, documento):
    r = client.get(f"/legal/1.1/{idioma}/{documento}")
    assert r.status_code == 200
    assert "immutable" in r.headers["cache-control"]
    assert f'<html lang="{idioma}">' in r.text


def test_head_na_1_1_responde_200(client):
    r = client.head("/legal/1.1/de/privacidade")
    assert r.status_code == 200 and r.content == b""


# ── a versão vigente ─────────────────────────────────────────────────────────


def test_com_a_vigente_em_1_0_de_e_fr_dao_404_e_pt_e_a_1_0(client):
    """O `prd` até a virada (`LEGAL_VERSAO_VIGENTE=1.0`, fixada pelo conftest)."""
    assert rotas.VERSAO_LEGAL == "1.0"
    for idioma in ("de", "fr"):
        assert client.get(f"/legal/{idioma}/termos").status_code == 404
        assert client.get(f"/v1/legal/{idioma}/termos").status_code == 404
    pagina = client.get("/legal/pt/termos")
    assert pagina.status_code == 200
    assert '<p class="app">' in pagina.text  # a moldura da 1.0
    assert client.get("/v1/legal/pt/termos").json()["co_versao"] == "1.0"


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
def test_com_a_vigente_em_1_1_os_cinco_idiomas_abrem(client, vigente_1_1, idioma):
    pagina = client.get(f"/legal/{idioma}/termos")
    assert pagina.status_code == 200
    assert pagina.headers["cache-control"] == "no-cache"
    assert '<p class="app">' not in pagina.text

    api = client.get(f"/v1/legal/{idioma}/termos").json()
    assert api["co_versao"] == "1.1"
    assert api["co_idioma"] == idioma
    # A linha "Última atualização ... Versão: 1.1" de cada documento.
    assert "1.1" in api["tx_conteudo"].splitlines()[2]


def test_o_json_do_app_e_a_pagina_servem_o_mesmo_texto_na_1_1(client, vigente_1_1):
    api = client.get("/v1/legal/fr/exclusao-conta").json()["tx_conteudo"]
    html = client.get("/legal/fr/exclusao-conta").text
    assert "Suppression du compte" in api.splitlines()[0]
    assert "Suppression du compte" in html


def test_o_indice_e_o_404_usam_a_moldura_da_versao_vigente(client, vigente_1_1):
    """Com a 1.1 vigente, o índice não repete o bloco que a 1.1 pôs no item 1 e o
    seletor tem os cinco idiomas."""
    indice = client.get("/legal").text
    assert '<p class="app">' not in indice
    assert _idiomas_do_seletor(indice) == ["PT", "EN", "ES", "DE", "FR"]
    assert "<strong>1.1</strong>" in indice
    pagina_404 = client.get("/legal/xx/termos")
    assert pagina_404.status_code == 404
    assert '<p class="app">' not in pagina_404.text


def test_o_indice_com_a_vigente_em_1_0_continua_como_era(client):
    indice = client.get("/legal").text
    assert '<p class="app">' in indice
    assert _idiomas_do_seletor(indice) == ["PT", "EN", "ES"]
