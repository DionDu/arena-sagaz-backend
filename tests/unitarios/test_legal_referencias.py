"""As referências internas dos documentos legais 1.1 (spec 013, T115, B9).

A 1.1 renumerou as seções dos três documentos (entrou o item 1, "o aplicativo e quem
o publica", e o item "idiomas deste documento") e foi traduzida para cinco idiomas.
Uma referência "ver a seção 5" que passou a apontar para o item errado é o defeito
silencioso de uma renumeração: o texto continua bonito e a remissão mente. Este
arquivo trava três coisas, nos cinco idiomas:

1. toda "seção N" (e "section N", "sección N", "Abschnitt N") aponta para um
   cabeçalho `## N.` que existe no MESMO documento;
2. os cinco idiomas têm as mesmas seções, numeradas de 1 a N sem buraco, e N é o do
   contrato (`contracts/legal-1.1.md` §2: 15, 16 e 8);
3. as referências de cada tradução apontam para os mesmos números que as do
   português, que é a versão que prevalece.

O teste lê os arquivos como texto: não passa pela API.
"""
import re
from pathlib import Path

import pytest

PASTA = Path(__file__).resolve().parents[2] / "legal" / "1.1"

IDIOMAS = ("pt", "en", "es", "de", "fr")
DOCUMENTOS = ("termos", "privacidade", "exclusao-conta")

# Quantas seções cada documento tem na 1.1 (`contracts/legal-1.1.md` §2).
SECOES_ESPERADAS = {"termos": 15, "privacidade": 16, "exclusao-conta": 8}

# A palavra que cada idioma usa para "seção". `(?:...)` agrupa as variantes sem
# criar um grupo de captura; o grupo que sobra é só o número. `\s+` aceita o espaço
# comum e o inseparável que o texto francês às vezes traz.
_PALAVRA_DA_SECAO = {
    "pt": r"(?:seção|seções)",
    "en": r"(?:section|sections)",
    "es": r"(?:sección|secciones)",
    "de": r"(?:Abschnitt|Abschnitte|Abschnitten)",
    "fr": r"(?:section|sections)",
}

# Um cabeçalho de seção: "## 5. Frist" -> o 5. O `^` com `re.MULTILINE` ancora no
# começo de cada linha.
_CABECALHO = re.compile(r"^##\s+(\d+)\.\s", re.MULTILINE)


def _ler(idioma: str, documento: str) -> str:
    return (PASTA / idioma / f"{documento}.md").read_text(encoding="utf-8")


def _secoes(texto: str) -> list[int]:
    """Os números dos cabeçalhos `## N.`, na ordem em que aparecem."""
    return [int(n) for n in _CABECALHO.findall(texto)]


def _referencias(idioma: str, texto: str) -> list[int]:
    """Os números citados como "seção N" no texto, na ordem em que aparecem."""
    padrao = re.compile(rf"\b{_PALAVRA_DA_SECAO[idioma]}\s+(\d+)", re.IGNORECASE)
    return [int(n) for n in padrao.findall(texto)]


@pytest.mark.parametrize("documento", DOCUMENTOS)
@pytest.mark.parametrize("idioma", IDIOMAS)
def test_os_arquivos_da_1_1_existem(idioma: str, documento: str):
    assert (PASTA / idioma / f"{documento}.md").is_file()


@pytest.mark.parametrize("documento", DOCUMENTOS)
@pytest.mark.parametrize("idioma", IDIOMAS)
def test_as_secoes_vao_de_1_a_n_sem_buraco(idioma: str, documento: str):
    secoes = _secoes(_ler(idioma, documento))
    assert secoes == list(range(1, SECOES_ESPERADAS[documento] + 1))


@pytest.mark.parametrize("documento", DOCUMENTOS)
@pytest.mark.parametrize("idioma", IDIOMAS)
def test_toda_referencia_aponta_para_uma_secao_que_existe(
    idioma: str, documento: str
):
    texto = _ler(idioma, documento)
    existentes = set(_secoes(texto))
    for numero in _referencias(idioma, texto):
        assert numero in existentes, (
            f"{idioma}/{documento}.md cita a seção {numero}, que não existe "
            f"(existem: {sorted(existentes)})"
        )


@pytest.mark.parametrize("documento", DOCUMENTOS)
@pytest.mark.parametrize("idioma", [i for i in IDIOMAS if i != "pt"])
def test_as_referencias_da_traducao_sao_as_do_portugues(
    idioma: str, documento: str
):
    em_portugues = _referencias("pt", _ler("pt", documento))
    na_traducao = _referencias(idioma, _ler(idioma, documento))
    assert na_traducao == em_portugues


def test_o_detector_de_referencias_enxerga_o_que_deve():
    """A régua: o regex tem de ver a referência em cada idioma - um detector cego
    deixaria o teste acima passar sem conferir nada."""
    assert _referencias("pt", "ver a seção 5 e (seção 8)") == [5, 8]
    assert _referencias("en", "see section 5") == [5]
    assert _referencias("es", "ver la sección 10") == [10]
    assert _referencias("de", "siehe Abschnitt 8") == [8]
    assert _referencias("fr", "voir la section 5") == [5]
    assert _referencias("pt", "nenhuma remissão aqui") == []


def test_a_privacidade_tem_referencias_para_o_detector_nao_ser_cego():
    """Na privacidade há remissões de verdade (5, 8 e 10): se o detector devolver
    vazio nela, a palavra da seção mudou e o regex precisa acompanhar."""
    for idioma in IDIOMAS:
        assert _referencias(idioma, _ler(idioma, "privacidade")), idioma
