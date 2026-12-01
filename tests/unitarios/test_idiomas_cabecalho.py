"""O `Accept-Language` com os cinco idiomas (spec 013, B2; US4, cenário 5)."""
import pytest

from api.nucleo.dependencias import IDIOMAS_SUPORTADOS, exigir_cabecalhos
from api.nucleo.idiomas import IDIOMAS_DO_APP


def _idioma(accept_language: str) -> str:
    return exigir_cabecalhos(
        x_app_version="1", x_platform="ios", accept_language=accept_language
    ).idioma


def test_os_suportados_sao_os_da_fonte():
    assert IDIOMAS_SUPORTADOS == frozenset(IDIOMAS_DO_APP)


@pytest.mark.parametrize(
    "cabecalho, esperado",
    [
        ("de-DE,de;q=0.9", "de"),
        ("fr-CA", "fr"),
        # Um idioma que não temos continua caindo em pt (comportamento de antes).
        ("it", "pt"),
    ],
)
def test_o_idioma_do_cabecalho(cabecalho: str, esperado: str):
    assert _idioma(cabecalho) == esperado
