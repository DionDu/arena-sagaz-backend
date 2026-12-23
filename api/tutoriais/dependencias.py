"""As dependências do FastAPI do uso do tutorial (T055 da spec 015).

Uma "dependência" é uma função que o FastAPI roda **antes** da rota e cujo retorno é
injetado como argumento. Se ela levanta, a rota nem é chamada, e nada se grava.
"""
from __future__ import annotations

from typing import Any, Callable, Coroutine, Optional
from uuid import UUID

from fastapi import Depends, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession

from api.aparelhos.regras import id_aparelho_do_cabecalho
from api.aparelhos.repositorio import RepositorioAparelho
from api.nucleo.banco import obter_sessao
from api.nucleo.excecoes import ErroNaoAutorizado, ErroNegocio
from api.nucleo.seguranca_firebase import IdentidadeFirebase, obter_verificador
from api.tutoriais.repositorio import RepositorioUsoTutorial
from api.tutoriais.servico import ServicoUsoTutorial


async def identidade_ou_convidado(
    authorization: Optional[str] = Header(default=None),
) -> Optional[IdentidadeFirebase]:
    """Quem mandou o pedido: a pessoa do token, ou `None` **sem** `Authorization`.

    ⚠️ **Por que não a `usuario_atual_opcional`**, que as outras rotas de conta opcional
    usam: nela, o token que não vale vira "convidado". Aqui isso gravaria SEM PESSOA a
    linha de uma conta, para sempre, porque só o INSERT escreve a pessoa. Um token
    expirado é rotina: a resposta certa é `401`, e o app guarda a linha e a manda de novo
    com um token novo (RF-TUT-116).

    Raises:
        ErroNaoAutorizado: 401, com o cabeçalho presente e sem um token que valha.
    """
    if authorization is None:
        return None
    # O esquema ("Bearer") não diferencia maiúsculas, pelo padrão do HTTP.
    esquema, _, token = authorization.partition(" ")
    if esquema.lower() != "bearer" or not token.strip():
        raise ErroNaoAutorizado("Credenciais ilegíveis.", "token_invalido")
    return await obter_verificador().verificar(token.strip())


def exigir_aparelho(
    x_install_id: Optional[str] = Header(default=None, alias="X-Install-Id"),
) -> UUID:
    """O código da instalação, que é o dono da linha.

    Raises:
        ErroNegocio: 400 sem um UUID v4 legível. Sem aparelho a linha não tem de quem ser.
    """
    id_aparelho = id_aparelho_do_cabecalho(x_install_id)
    if id_aparelho is None:
        raise ErroNegocio(
            "Cabeçalho X-Install-Id ausente ou inválido (UUID v4).",
            "aparelho_invalido",
            status_http=400,
        )
    return id_aparelho


def obter_servico_uso_tutorial(
    sessao: AsyncSession = Depends(obter_sessao),
) -> ServicoUsoTutorial:
    """Monta o serviço ligado à sessão da requisição.

    Dependência própria para os testes a trocarem, numa linha, por um serviço sobre um
    SQLite de memória.
    """
    return ServicoUsoTutorial(
        repo=RepositorioUsoTutorial(sessao),
        aparelhos=RepositorioAparelho(sessao),
        sessao=sessao,
    )


class RotaQueNaoRepeteOCorpo(APIRoute):
    """Uma rota cujo `422` diz o que está errado, sem devolver o valor errado.

    ⚠️ **Sem isto, alguns corpos inválidos saem como `500`.** O `422` padrão do FastAPI
    repete o valor recusado, e há valores que o JSON da resposta não consegue escrever: um
    `NaN`, ou meio par de um emoji cortado (`\\ud83d`). A validação os recusa, e o servidor
    estoura ao montar a recusa; o app guardaria a linha e a mandaria de novo para sempre.

    Uma `APIRoute` própria é o jeito de o FastAPI trocar isso numa rota só: as outras
    continuam respondendo o que sempre responderam.
    """

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        original = super().get_route_handler()

        async def sem_repetir(request: Request) -> Response:
            try:
                return await original(request)
            except RequestValidationError as erro:
                raise RequestValidationError(
                    [_sem_o_valor(problema) for problema in erro.errors()]
                ) from erro

        return sem_repetir


def _sem_o_valor(problema: dict[str, Any]) -> dict[str, Any]:
    """O problema com o tipo, o lugar e a mensagem, e sem o que a pessoa mandou.

    O lugar (`loc`) pode ter a chave de um dicionário do corpo, que também é texto alheio:
    `backslashreplace` escreve por extenso o que não se codifica.
    """
    return {
        "type": problema["type"],
        "loc": [
            parte.encode("utf-8", "backslashreplace").decode("utf-8")
            if isinstance(parte, str)
            else parte
            for parte in problema["loc"]
        ],
        "msg": problema["msg"],
    }
