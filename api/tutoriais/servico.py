"""O uso do tutorial: de quem é a linha, e a transação que a grava (spec 015).

A rota cuida do HTTP; aqui se responde *de qual aparelho* e *de quem*, e se grava o
lote de uma vez só.
"""
from __future__ import annotations

from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from api.aparelhos.repositorio import RepositorioAparelho
from api.tutoriais.modelos import UsoDoTutorial
from api.tutoriais.repositorio import RepositorioUsoTutorial


class ServicoUsoTutorial:
    """Registra um lote de usos do tutorial."""

    def __init__(
        self,
        repo: RepositorioUsoTutorial,
        aparelhos: RepositorioAparelho,
        sessao: AsyncSession,
    ) -> None:
        self.repo = repo
        self.aparelhos = aparelhos
        self.sessao = sessao

    async def registrar(
        self,
        *,
        usos: Sequence[UsoDoTutorial],
        id_aparelho: UUID,
        plataforma: str,
        uid: Optional[str],
    ) -> int:
        """Grava o lote numa transação só e devolve quantas linhas foram aceitas.

        Args:
            usos: as linhas, já validadas. São todas da mesma pessoa: o app manda as
                do convidado e as de uma conta em pedidos separados.
            id_aparelho: o `X-Install-Id`.
            plataforma: o `X-Platform`, para criar a linha do aparelho se faltar.
            uid: o uid do Firebase de quem mandou, já verificado, ou `None`.
        """
        id_usuario: Optional[str] = None
        if uid is not None:
            # `None` também quando o token vale mas a conta não existe aqui (ainda não
            # completou o cadastro, ou acabou de ser excluída): a linha fica sem pessoa.
            id_usuario = await self.aparelhos.id_usuario_por_identidade(uid)

        # A FK exige a linha do aparelho, e ele pode nunca ter mandado os detalhes: eles
        # sobem uma vez por dia, e o tutorial pode chegar antes. Quem já existe não muda.
        await self.aparelhos.garantir_aparelho(
            id_aparelho=str(id_aparelho), ic_legado=False, co_plataforma=plataforma
        )
        aceitos = 0
        for uso in usos:
            if await self.repo.gravar(
                id_aparelho=str(id_aparelho), id_usuario=id_usuario, colunas=uso.colunas()
            ):
                aceitos += 1

        # O serviço é dono da transação; sem este `commit` as linhas morrem junto com a
        # sessão da requisição, e o app apagaria da fila o que ninguém guardou.
        await self.sessao.commit()
        return aceitos
