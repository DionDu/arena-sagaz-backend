"""O desafio do gamão num app 1.6.1: a tela de atualizar, e a chama (spec 014, T911, F-23).

No molde de `test_xadrez_num_app_1_4.py`. O gamão chega na 1.7.0, e a 1.6.1 é a
versão em campo nas duas lojas (desde 03/12/2026). Quem está nela e abre o app num
dia de desafio de gamão precisa (1) receber o desafio numa forma que o parser da
1.6.1 aceita, (2) cair na tela de atualizar por `jogo_desconhecido` e (3) gravar o
dia impedido, para não perder a chama (RF-GAM-239, RF-GAM-265).

⚠️ **O defeito que este arquivo pegou (09/12/2026).** A calibração (T051) gravava
o texto da posição na chave `posicao` (`{"jogo": "gamao", "posicao": ...}`), mas a
API, no formato `fen`, serve `js_posicao_inicial["fen"]` no `tabuleiro`
(`api/desafios/publicacao.py`, `posicao_publicada`). O desafio de gamão sairia
com `tabuleiro` nulo, e a 1.6.1 (`Desafio.doJson`, `lib/core/desafios/desafio.dart`
da `main` do app) recusa isso como `DesafioInvalido`: o app nem chega à
compatibilidade, o dia impedido não é gravado, e a chama da pessoa cai num dia
em que ela não podia jogar. O conserto foi do lado do que ainda não foi publicado:
o gamão guarda o texto na chave `fen`, como o xadrez, e a API não mudou uma linha.

Os trechos da 1.6.1 citados: os cabeçalhos (`cliente_api.dart`, a versão sem o
build), o parser (`desafio.dart`: no formato `fen`, `tabuleiro` como texto e nunca
junto com `posicao`; o `complemento_posicao` ausente ou objeto) e os jogos que ela
julga (`capacidades_deste_app.dart`: os cinco de hoje, sem o gamão).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from httpx import ASGITransport, AsyncClient

from api.aparelhos.regras import chave_da_versao
from api.desafios import rotas as rotas_desafios
from api.desafios.modelos_envio import EnvioDeDesafioImpedido
from api.desafios.publicacao import complemento_publicado, posicao_publicada
from api.desafios.rotas import obter_repositorio
from api.main import app
from api.nucleo.dependencias import usuario_atual_opcional
from motores.gamao.calibrar_desafio_gamao import PosicaoDoDesafio
from tests.unitarios.test_rotas_desafio_publicado import RepoFalso, _linha
from tests.unitarios.test_xadrez_num_app_1_4 import _o_parser_da_1_4_aceita

#: Os cabeçalhos da 1.6.1 (`cliente_api.dart` da `main` do app): a versão sem o build.
CABECALHOS_1_6_1 = {
    "X-App-Version": "1.6.1",
    "X-Platform": "android",
    "Accept-Language": "de",
    "X-Install-Id": "7d1e4c2a-9b3f-4e6d-8a0c-5f2b1e9d3c7a",
    "X-Utc-Offset": "60",
}

#: Os jogos que a 1.6.1 julga no desafio.
JOGOS_DA_1_6_1 = frozenset({"pontinhos", "velha", "damas", "quatro", "xadrez"})

#: A versão mínima do desafio de gamão (o editorial da T052 a escreverá; aqui é o
#: valor que o plano fixou, `plan.md`).
VERSAO_MINIMA_DO_GAMAO = "1.7.0"

#: Uma posição do `gamao_escapar` (com marcadas), na vez da pessoa, e o texto dela.
TEXTO = "0,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,1,1/0,0/0,0/1"
POSICAO = PosicaoDoDesafio(
    tipo="gamao_escapar", texto=TEXTO, marcadas=("23", "24"), p_inicial=1, p_minimo=1, p_maximo=2
)

MADRUGADA_UTC = datetime(2026, 12, 9, 3, 0, tzinfo=timezone.utc)


def _linha_do_gamao() -> dict:
    """O desafio de hoje do gamão, como o repositório o devolveria, com a posição
    publicada pela MESMA função da calibração (`js_posicao_inicial`)."""
    linha = _linha(co_jogo="gamao", co_formato="fen")
    linha.update(
        co_modalidade="tradicional",
        co_variante="tradicional",
        js_posicao_inicial=POSICAO.js_posicao_inicial(),
        co_tipo_desafio="gamao_escapar",
        co_personagem="tex",
        co_versao_minima=VERSAO_MINIMA_DO_GAMAO,
    )
    return linha


@pytest.fixture
async def resposta(monkeypatch):
    """O `GET /v1/desafios/hoje` da 1.6.1 num dia de gamão."""
    linha = _linha_do_gamao()
    app.dependency_overrides[obter_repositorio] = lambda: RepoFalso(hoje=linha)
    app.dependency_overrides[usuario_atual_opcional] = lambda: None
    monkeypatch.setattr(rotas_desafios, "agora_utc", lambda: MADRUGADA_UTC)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://teste") as cliente:
            yield await cliente.get("/v1/desafios/hoje", headers=CABECALHOS_1_6_1)
    finally:
        app.dependency_overrides.clear()


async def test_a_1_6_1_recebe_o_desafio_do_gamao_e_o_parser_dela_o_aceita(resposta):
    assert resposta.status_code == 200
    corpo = resposta.json()
    # As exigências do `Desafio.doJson`, as mesmas da 1.4.0 (o parser não mudou
    # nisso entre as duas): no formato `fen`, o `tabuleiro` como texto e a
    # `posicao` vazia.
    _o_parser_da_1_4_aceita(corpo)
    assert corpo["tabuleiro"] == TEXTO


async def test_e_a_compatibilidade_da_1_6_1_para_no_jogo_desconhecido(resposta):
    corpo = resposta.json()
    assert corpo["jogo"] == "gamao" not in JOGOS_DA_1_6_1
    assert corpo["versao_minima_app"] == VERSAO_MINIMA_DO_GAMAO
    assert chave_da_versao(CABECALHOS_1_6_1["X-App-Version"]) < chave_da_versao(VERSAO_MINIMA_DO_GAMAO)


async def test_o_resto_da_posicao_chega_pelo_complemento_sem_o_texto(resposta):
    """O app com o gamão (1.7.0) remonta a posição com `{...complemento, 'fen':
    tabuleiro}` (`posicaoInicialPublicada`); a 1.6.1 só confere que é objeto."""
    corpo = resposta.json()
    assert corpo["complemento_posicao"] == {"jogo": "gamao", "marcadas": ["23", "24"]}


def test_a_posicao_do_gamao_guarda_o_texto_na_chave_que_a_api_serve():
    """🔒 O defeito de 09/12/2026: a chave do texto é `fen`. Com a chave antiga
    (`posicao`), o `tabuleiro` sairia nulo, e a 1.6.1 recusaria o desafio."""
    js = POSICAO.js_posicao_inicial()
    assert posicao_publicada("fen", js) == (TEXTO, None)
    assert "posicao" not in js
    # A prova de que a chave antiga quebraria: o tabuleiro nulo.
    assert posicao_publicada("fen", {"jogo": "gamao", "posicao": TEXTO}) == (None, None)
    assert complemento_publicado("fen", js) == {"jogo": "gamao", "marcadas": ["23", "24"]}


def test_o_dia_impedido_da_1_6_1_com_o_gamao_e_aceito():
    """O corpo que a 1.6.1 manda ao cair na tela de atualizar
    (`registro_de_impedimento.dart`): a rota não tem lista de jogos, e guarda o
    nome que vier (o caminho do xadrez em `test_xadrez_num_app_1_4.py` grava de
    verdade no SQLite)."""
    envio = EnvioDeDesafioImpedido(
        id_desafio_dia=str(_linha_do_gamao()["id_desafio_dia"]),
        motivo="jogo_desconhecido",
        desconhecido="gamao",
        visitado_em=MADRUGADA_UTC.isoformat(),
        nu_offset_minuto=60,
    )
    assert envio.desconhecido == "gamao"
