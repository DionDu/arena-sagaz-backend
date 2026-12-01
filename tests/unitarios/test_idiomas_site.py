"""A página de baixar com os cinco idiomas (spec 013, B4)."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.nucleo.idiomas import IDIOMAS_DO_APP
from api.site import baixar

RAIZ = Path(__file__).resolve().parents[2]
UA_COMPUTADOR = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"


@pytest.fixture
def cliente() -> TestClient:
    return TestClient(app)


def test_todo_idioma_tem_texto():
    assert baixar.IDIOMAS == IDIOMAS_DO_APP
    for idioma in IDIOMAS_DO_APP:
        assert idioma in baixar.TEXTOS, idioma
        assert baixar.TEXTOS[idioma].keys() == baixar.TEXTOS["pt"].keys(), idioma


@pytest.mark.parametrize(
    "cabecalho, esperado",
    [
        ("fr-FR,fr;q=0.9,en;q=0.5", "fr"),
        ("de-CH,de;q=0.9", "de"),
        # Um idioma que não temos continua caindo em pt.
        ("it-IT", "pt"),
    ],
)
def test_o_idioma_da_pagina(cabecalho: str, esperado: str):
    assert baixar.escolher_idioma(cabecalho) == esperado


@pytest.mark.parametrize("idioma", IDIOMAS_DO_APP)
def test_a_pagina_de_cada_idioma_tem_os_selos_dele(cliente: TestClient, idioma: str):
    """O selo é uma imagem com o texto desenhado: cada idioma tem o seu, oficial,
    em `site/img/`. Um idioma novo sem os dois arquivos reprova aqui."""
    r = cliente.get(
        "/baixar",
        headers={"User-Agent": UA_COMPUTADOR, "Accept-Language": idioma},
    )
    assert f'<html lang="{idioma}"' in r.text
    for nome in (f"appstore_{idioma}.svg", f"googleplay_{idioma}.png"):
        assert f"/img/{nome}" in r.text
        assert (RAIZ / "site" / "img" / nome).is_file()
        assert cliente.get(f"/img/{nome}").status_code == 200


@pytest.mark.parametrize("idioma", ["de", "fr"])
def test_o_texto_do_site_novo_nao_e_a_copia_do_ingles(idioma: str):
    """A T077 (spec 013): até ela, `de` e `fr` repetiam o inglês. Nenhum campo
    pode voltar a ser igual ao do `en` - a marca nos selos e no título já é outra
    ("Sharp Arena" em alemão, "Arène Sagace" em francês)."""
    for campo, texto in baixar.TEXTOS[idioma].items():
        assert texto != baixar.TEXTOS["en"][campo], (idioma, campo)


def test_o_frances_usa_o_espaco_que_nao_quebra_antes_dos_dois_pontos():
    """Em francês, `: ; ! ?` levam antes o espaço que não quebra (U+00A0), para a
    pontuação não ir sozinha para a linha de baixo."""
    for texto in baixar.TEXTOS["fr"].values():
        assert " :" not in texto.replace(" :", ""), texto
        assert " !" not in texto and " ?" not in texto and " ;" not in texto, texto


def test_a_pagina_em_frances_sai_com_lang_fr(cliente: TestClient):
    r = cliente.get(
        "/baixar",
        headers={"User-Agent": UA_COMPUTADOR, "Accept-Language": "fr-FR,fr;q=0.9"},
    )
    assert '<html lang="fr"' in r.text
    assert "Arène Sagace" in r.text
