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
def test_a_pagina_de_cada_idioma_tem_selos_que_existem(cliente: TestClient, idioma: str):
    """O selo é uma imagem com o texto desenhado: sem arquivo, o inglês entra."""
    r = cliente.get(
        "/baixar",
        headers={"User-Agent": UA_COMPUTADOR, "Accept-Language": idioma},
    )
    assert f'<html lang="{idioma}"' in r.text
    selo = idioma if idioma in baixar.IDIOMAS_COM_SELO else "en"
    for nome in (f"appstore_{selo}.svg", f"googleplay_{selo}.png"):
        assert f"/img/{nome}" in r.text
        assert (RAIZ / "site" / "img" / nome).is_file()
        assert cliente.get(f"/img/{nome}").status_code == 200


def test_os_selos_declarados_estao_no_disco():
    for idioma in baixar.IDIOMAS_COM_SELO:
        assert (RAIZ / "site" / "img" / f"appstore_{idioma}.svg").is_file()
        assert (RAIZ / "site" / "img" / f"googleplay_{idioma}.png").is_file()
