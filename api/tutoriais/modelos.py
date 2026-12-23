"""O corpo do `POST /v1/tutoriais/usos`, e o que ele aceita (T053 da spec 015).

Pydantic é a biblioteca que o FastAPI usa para validar o JSON que chega: cada
campo declarado aqui vira uma regra, e o que não bater volta como `422` sem a rota
ser chamada. O contrato é o `contracts/uso-do-tutorial.md` §1 e §4.

⚠️ **O que o banco recusaria tem de ser recusado AQUI.** O app trata as duas
respostas de jeitos opostos: `422` descarta a linha, e `500` a guarda e reenvia.
Uma linha que passasse por este arquivo e estourasse uma coluna ou um `CHECK`
ficaria na fila do aparelho para sempre (RF-TUT-118). Por isso cada campo tem o
tamanho da coluna dele, e `test_regras_do_uso_tutorial.py` compara os dois.

⚠️ **O que NÃO está aqui é tão importante quanto o que está:**

* **a conta** vem da autenticação, e nunca do corpo (RF-TUT-116): um campo `conta`
  deixaria qualquer um escrever em nome de outra pessoa;
* **a conclusão** o servidor calcula (`regras.concluiu`);
* **o aparelho** vem no cabeçalho `X-Install-Id`, como em todo pedido.

Um campo a mais no corpo é ignorado, e não recusado: um app mais novo que conte
uma coisa a mais não pode perder a linha inteira por isso.
"""
from __future__ import annotations

from typing import Annotated, Any, Optional
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, Field, model_validator

from api.tutoriais.regras import (
    FORMA_DA_VARIANTE,
    FORMA_DA_VERSAO_DO_APP,
    FORMA_DO_IDIOMA,
    FORMA_DO_PASSO,
    OFFSET_MAXIMO_MINUTOS,
    PASSOS_MAXIMO,
    SMALLINT_MAXIMO,
    TEMPO_MAXIMO_MS,
    USOS_POR_PEDIDO,
    JogoDoTutorial,
    ModoDoTutorial,
    OrigemDoTutorial,
    PersonagemDoTutorial,
    RespostaAoConvite,
    concluiu,
    em_utc,
)

# `Annotated[tipo, regra]` é um tipo com a regra colada nele: dá para usá-lo em
# mais de um campo, e nas chaves de um dicionário, sem reescrever a regra.

#: Um instante COM fuso (`AwareDatetime` recusa o que não tem), já em UTC.
InstanteUtc = Annotated[AwareDatetime, AfterValidator(em_utc)]
#: O identificador de um passo.
IdDoPasso = Annotated[str, Field(pattern=FORMA_DO_PASSO)]
#: Os milissegundos num passo.
TempoDoPasso = Annotated[int, Field(ge=0, le=TEMPO_MAXIMO_MS)]


class UsoDoTutorial(BaseModel):
    """Um convite mostrado ou um tutorial aberto, como o app o conta."""

    id: UUID = Field(description="Criado pelo app ao abrir: o reenvio cai na mesma linha.")
    jogo: JogoDoTutorial
    variante: str = Field(pattern=FORMA_DA_VARIANTE)
    versao_tutorial: int = Field(ge=1, le=SMALLINT_MAXIMO)
    personagem: PersonagemDoTutorial
    origem: OrigemDoTutorial
    modo: Optional[ModoDoTutorial] = Field(
        default=None, description="Nulo na tela de escolha, onde ainda não há partida."
    )
    resposta: Optional[RespostaAoConvite] = Field(
        default=None, description="Só com origem `convite`."
    )
    passos: int = Field(ge=1, le=PASSOS_MAXIMO, description="Quantos havia, com a chegada.")
    passo_maximo: int = Field(ge=0, le=PASSOS_MAXIMO, description="0 = nenhum passo apareceu.")
    # `max_length` num dicionário conta as chaves.
    tempos: dict[IdDoPasso, TempoDoPasso] = Field(
        default_factory=dict, max_length=PASSOS_MAXIMO, description="Milissegundos por passo."
    )
    inicio: InstanteUtc
    fim: InstanteUtc
    offset: Optional[int] = Field(
        default=None, ge=-OFFSET_MAXIMO_MINUTOS, le=OFFSET_MAXIMO_MINUTOS
    )
    versao_app: str = Field(
        pattern=FORMA_DA_VERSAO_DO_APP, description="A de quando o tutorial foi visto."
    )
    idioma: Optional[str] = Field(default=None, pattern=FORMA_DO_IDIOMA)

    # Um `model_validator(mode="after")` roda depois de cada campo já ter passado
    # sozinho: é o lugar das regras que comparam um campo com outro.
    @model_validator(mode="after")
    def _os_campos_combinam(self) -> "UsoDoTutorial":
        """As três regras entre campos: o `ck003`, o `ck004` e a ordem do tempo."""
        if self.resposta is not None and self.origem != "convite":
            raise ValueError("resposta só existe com origem 'convite'")
        if self.passo_maximo > self.passos:
            raise ValueError("passo_maximo maior que passos")
        if self.fim < self.inicio:
            raise ValueError("fim antes de inicio")
        return self

    def colunas(self) -> dict[str, Any]:
        """O uso com o nome das colunas de `log.tb005_uso_tutorial`.

        A tradução mora aqui, junto da declaração dos campos, para que um campo
        novo não seja esquecido na metade do caminho. ⚠️ Faltam três de propósito:
        o aparelho e a pessoa, que vêm do pedido, e `dh_registro`, que é do banco.
        """
        return {
            "id_uso_tutorial": str(self.id),
            "co_jogo": self.jogo,
            "co_variante": self.variante,
            "nu_versao_tutorial": self.versao_tutorial,
            "co_personagem": self.personagem,
            "co_origem": self.origem,
            "co_modo": self.modo,
            "co_resposta_convite": self.resposta,
            "qt_passos": self.passos,
            "nu_passo_maximo": self.passo_maximo,
            "ic_concluido": concluiu(passo_maximo=self.passo_maximo, passos=self.passos),
            "js_tempo_passos": self.tempos,
            "dh_inicio": self.inicio,
            "dh_fim": self.fim,
            "nu_offset_minuto": self.offset,
            "co_versao_app": self.versao_app,
            "co_idioma": self.idioma,
        }


class PedidoDeUsos(BaseModel):
    """O lote: de 1 a 20 usos, todos da mesma pessoa (ou todos de convidado)."""

    usos: list[UsoDoTutorial] = Field(min_length=1, max_length=USOS_POR_PEDIDO)


class UsosAceitos(BaseModel):
    """A resposta, e ela é deliberadamente pobre: ninguém espera por ela.

    `aceitos` conta as linhas gravadas ou já iguais. A linha que pertence a outro
    aparelho não é tocada e não conta, mas o pedido continua `202`: dizer "não" ali
    contaria a um estranho que aquele identificador existe.
    """

    aceitos: int
