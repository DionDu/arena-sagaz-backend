"""A fonte única dos idiomas do app no backend (spec 013, R-03, B1).

A lista é escrita AQUI de novo, de propósito: este teste é o cadeado. Do lado do
app a fonte é `lib/core/i18n/idiomas_do_app.dart` (`codigosDosIdiomasDoApp`); os
dois repositórios são independentes, e um idioma novo entra nas duas na mesma
mudança.
"""
import pytest
from pydantic import ValidationError

from api.conta.modelos import (
    AceiteLegalRequest,
    AtualizarPerfilRequest,
    IdiomaSuportado,
    SessaoRequest,
)
from api.nucleo import idiomas

# A mesma ordem de `codigosDosIdiomasDoApp`.
DO_APP = ("pt", "en", "es", "de", "fr")


def test_a_lista_do_backend_e_a_do_app():
    assert idiomas.IDIOMAS_DO_APP == DO_APP


def test_o_modelo_da_conta_reexporta_a_fonte():
    assert IdiomaSuportado is idiomas.IdiomaSuportado


@pytest.mark.parametrize("idioma", ["de", "fr"])
def test_perfil_e_aceite_aceitam_os_idiomas_novos(idioma: str):
    assert SessaoRequest(co_idioma_preferido=idioma).co_idioma_preferido == idioma
    assert (
        AtualizarPerfilRequest(co_idioma_preferido=idioma).co_idioma_preferido
        == idioma
    )
    aceite = AceiteLegalRequest(
        co_documento="termos", co_versao="1.1", co_idioma=idioma
    )
    assert aceite.co_idioma == idioma


def test_perfil_e_aceite_recusam_o_que_nao_temos():
    """O Pydantic responde 422 na API; aqui a recusa é o `ValidationError`."""
    with pytest.raises(ValidationError):
        SessaoRequest(co_idioma_preferido="it")
    with pytest.raises(ValidationError):
        AtualizarPerfilRequest(co_idioma_preferido="it")
    with pytest.raises(ValidationError):
        AceiteLegalRequest(co_documento="termos", co_versao="1.1", co_idioma="it")
