"""`POST /v1/tutoriais/usos` - o envio do uso do tutorial (T055 da spec 015).

O prefixo `/v1/tutoriais` é aplicado no `main.py`. O contrato inteiro, com a tabela das
recusas e o que o app faz com cada uma, é o `contracts/uso-do-tutorial.md` da spec 015.

⚠️ **O código da resposta decide o destino da linha no aparelho**, e por isso cada um é
escolhido:

* `202`: guardada, o app pode apagá-la;
* `400` e `422`: o app a DESCARTA. É defeito nosso, e repetir não conserta;
* `401`, `429` e `5xx`: o app a GUARDA e tenta depois.

⚠️ **O limite por IP já cobre esta rota**: o `RateLimitMiddleware` é global e conta `POST`
como escrita. É por isso que o app manda em lotes.
"""
from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from api.nucleo.dependencias import ContextoRequisicao, exigir_cabecalhos
from api.nucleo.log import obter_logger
from api.nucleo.seguranca_firebase import IdentidadeFirebase
from api.tutoriais.dependencias import (
    RotaQueNaoRepeteOCorpo,
    exigir_aparelho,
    identidade_ou_convidado,
    obter_servico_uso_tutorial,
)
from api.tutoriais.modelos import PedidoDeUsos, UsosAceitos
from api.tutoriais.servico import ServicoUsoTutorial

router = APIRouter(route_class=RotaQueNaoRepeteOCorpo)
log = obter_logger("api.tutoriais")


@router.post(
    "/usos",
    response_model=UsosAceitos,
    status_code=status.HTTP_202_ACCEPTED,
    summary="O uso do tutorial, em lote (app 1.8.0 em diante)",
)
async def registrar_usos(
    corpo: PedidoDeUsos,
    resposta: Response,
    contexto: ContextoRequisicao = Depends(exigir_cabecalhos),
    id_aparelho: UUID = Depends(exigir_aparelho),
    identidade: Optional[IdentidadeFirebase] = Depends(identidade_ou_convidado),
    servico: ServicoUsoTutorial = Depends(obter_servico_uso_tutorial),
) -> UsosAceitos:
    """Grava os usos do lote e devolve `202` com quantos foram aceitos.

    `202 Accepted` e não `201 Created`: `201` promete um recurso que o cliente pode ir
    buscar, e não há `GET` nenhum aqui.
    """
    aceitos = await servico.registrar(
        usos=corpo.usos,
        id_aparelho=id_aparelho,
        plataforma=contexto.plataforma,
        uid=identidade.uid if identidade is not None else None,
    )
    # INFO: é o app funcionando como desenhado. Sem aparelho nem pessoa no log.
    log.info(
        "uso do tutorial: recebidos=%s aceitos=%s plataforma=%s app=%s",
        len(corpo.usos),
        aceitos,
        contexto.plataforma,
        contexto.versao_app,
    )
    # ⚠️ `no-store`: um proxy que guardasse o `202` faria o app apagar da fila linhas que
    # nunca chegaram.
    resposta.headers["Cache-Control"] = "no-store"
    return UsosAceitos(aceitos=aceitos)
