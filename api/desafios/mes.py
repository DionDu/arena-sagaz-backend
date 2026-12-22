"""O RESUMO DO MES — a fita, o calendario e os dias que ja passaram (T072a).

`GET /v1/desafios/meu-mes[?mes=AAAA-MM]` — `contracts/resumo-do-mes.md` (spec 009
do aplicativo) e, para o parametro, `contracts/mes-no-historico.md` (spec 015).

═══════════════════════════════════════════════════════════════════════════
⚠️ POR QUE ISTO E DO SERVIDOR, E NAO UM REGISTRO NO APARELHO
═══════════════════════════════════════════════════════════════════════════

RF-DES-114: o historico fica **indefinidamente**, e nada e apagado
(RF-DES-038). O que mora em `shared_preferences` some numa reinstalacao — e o
sintoma seria o pior possivel: a pessoa que joga ha tres meses trocaria de
aparelho e veria um mes vazio, com a fita e o calendario dizendo que ela nunca
jogou.

⚠️ **O contador de tentativas do aplicativo NAO serve**, e ele diz isso no
proprio arquivo: ele guarda **um** dia, o corrente, de proposito. E o cache de
desafios so tem hoje e os proximos.

═══════════════════════════════════════════════════════════════════════════
⚠️ O MES ZERA, E ISSO E REGRA DE PRODUTO (RF-DES-067)
═══════════════════════════════════════════════════════════════════════════

O total e sempre de **um mes so**, e todo mundo recomeca junto no dia 1. ⛔ Nao ha
acumulado de todos os tempos aqui: esse ja tem dono (RF-DES-068), o ranking
geral por XP, que existe e nao muda.

⚠️ **Desde a 1.8.0 a pessoa escolhe o mes** (spec 015, RF-HIS-008): a tela do
Historico ganhou as setas. Sem o parametro, a resposta e a do mes atual, com os
mesmos campos e valores de antes: e assim que a 1.7.0, congelada nos aparelhos,
continua pedindo. O campo novo `primeiro_mes` diz ate onde da para voltar.

═══════════════════════════════════════════════════════════════════════════
⛔ NADA DE AMANHA, NEM AQUI (RF-DES-009)
═══════════════════════════════════════════════════════════════════════════

A fila de aprovados tem dias **futuros** publicados, e eles estao nesta mesma
tabela. A consulta corta em **hoje**, em qualquer mes: servir um dia que ainda nao chegou daria
ao aplicativo o que ele nao pode mostrar — e a garantia de RF-DES-009 mora na
tela justamente porque o servidor nao consegue impedir uma tela de exibir o que
ja esta no aparelho. Aqui da para nao mandar.

⚠️ O mes que vem e o mes de antes do primeiro desafio tem a **mesma** recusa, e
`primeiro_mes` olha so ate hoje: uma resposta diferente para o futuro contaria
que ja existe algo aprovado para la.

═══════════════════════════════════════════════════════════════════════════
⚠️ ZERO APARECE AQUI, AO CONTRARIO DO QUADRO
═══════════════════════════════════════════════════════════════════════════

RF-DES-064 proibe o zero **no quadro**, e o motivo e especifico: la o numero
conta sobre o **tamanho da base**, e nao sobre a partida. Aqui o zero e sobre a
propria pessoa, e e informacao legitima — *"ainda sem desafios resolvidos neste
mes. Todo mundo recomeca junto no dia 1"*. Quem escolhe a frase e a tela; o
servidor manda o numero.
"""

from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from api.desafios.modelos_evento import VW_DESAFIO_DIA, VW_RESOLUCAO
from api.nucleo.excecoes import ErroNaoEncontrado, ErroNegocio

#: A VIEW do desafio publicado — a linha de producao (schema `desafio`).
VW_DESAFIO = "desafio.vw001_desafio"


#: Os dias de um mes, com o que houve em cada um **para esta pessoa**.
#:
#: ⚠️ **`LEFT JOIN` na resolucao, e nao `JOIN`**: o dia em que a pessoa nao
#: resolveu precisa vir na lista — e com a forma de "nao resolvido", que e o que
#: o calendario desenha. Um `JOIN` devolveria so os dias bons, e o calendario
#: nasceria sem os outros.
#:
#: ⚠️ **A resolucao e filtrada por `id_usuario` DENTRO do `ON`**, e nao no
#: `WHERE`: no `WHERE` ela viraria um `JOIN` disfarcado, descartando justamente
#: os dias sem resolucao dela — o defeito classico do `LEFT JOIN`, e ele nao da
#: erro nenhum.
#:
#: ⛔ **`co_curadoria = 'aprovado'`** pelo mesmo motivo das outras rotas: so
#: aprovado entra no calendario.
SQL_DIAS_DO_MES = f"""
SELECT dia.dt_dia,
       dia.id_desafio_dia,
       d.id_desafio,
       d.co_jogo,
       d.co_modalidade,
       d.ic_reprise,
       d.co_personagem,
       d.co_chave_objetivo,
       d.js_objetivo,
       (r.id_resolucao IS NOT NULL) AS ic_resolvido
  FROM {VW_DESAFIO_DIA} dia
  JOIN {VW_DESAFIO} d
    ON d.id_desafio = dia.id_desafio
  LEFT JOIN {VW_RESOLUCAO} r
    ON r.id_desafio_dia = dia.id_desafio_dia
   AND r.id_usuario = :id_usuario
 WHERE d.co_curadoria = 'aprovado'
   AND dia.dt_dia >= :primeiro_dia
   AND dia.dt_dia <= :ultimo_dia
 ORDER BY dia.dt_dia DESC
"""

#: O dia do primeiro desafio que alguem pode ter visto: aprovado e ja publicado.
#:
#: ⚠️ **As mesmas duas travas da consulta de cima.** Sem a da curadoria, um
#: candidato antigo abriria um mes que a lista mostraria vazio; sem a de hoje, uma
#: base que so tem desafio futuro responderia com um mes que ainda nao chegou.
SQL_PRIMEIRO_DIA = f"""
SELECT min(dia.dt_dia) AS dt_primeiro
  FROM {VW_DESAFIO_DIA} dia
  JOIN {VW_DESAFIO} d
    ON d.id_desafio = dia.id_desafio
 WHERE d.co_curadoria = 'aprovado'
   AND dia.dt_dia <= :dt_hoje
"""

#: `AAAA-MM`, com o mes de 01 a 12. ⚠️ `[0-9]` e nao `\d`: em Python o `\d`
#: aceita algarismos de outros alfabetos.
FORMA_DO_MES = re.compile(r"([0-9]{4})-(0[1-9]|1[0-2])")


@dataclass(frozen=True)
class DiaDoMes:
    """Um dia do calendario, ja lido."""

    dt_dia: date
    id_desafio_dia: UUID
    id_desafio: UUID
    co_jogo: str
    co_modalidade: Optional[str]
    ic_reprise: bool
    co_personagem: str
    co_chave_objetivo: str
    js_objetivo: Optional[dict[str, Any]]
    ic_resolvido: bool


class RepositorioMes:
    """Leitura do resumo do mes. ⛔ Nao escreve nada."""

    def __init__(self, sessao: AsyncSession) -> None:
        self.sessao = sessao

    async def dias(
        self, *, id_usuario: Optional[str], primeiro_dia: date, ultimo_dia: date
    ) -> list[dict[str, Any]]:
        """Os dias publicados entre os dois, do mais recente para o mais antigo."""
        resultado = await self.sessao.execute(
            text(SQL_DIAS_DO_MES),
            {
                "id_usuario": id_usuario,
                "primeiro_dia": primeiro_dia,
                "ultimo_dia": ultimo_dia,
            },
        )
        return [dict(m) for m in resultado.mappings().all()]

    async def primeiro_dia_publicado(self, *, dt_hoje: date) -> Optional[date]:
        """O dia do primeiro desafio aprovado e publicado ate [dt_hoje], ou `None`.

        O `min()` sem linha nenhuma devolve uma linha com `NULL`, e nao zero
        linhas: o `None` daqui cobre a base sem desafio.
        """
        resultado = await self.sessao.execute(
            text(SQL_PRIMEIRO_DIA), {"dt_hoje": dt_hoje}
        )
        return resultado.scalar_one_or_none()


def primeiro_dia_do_mes(dt_hoje: date) -> date:
    """O dia 1 do mes de [dt_hoje].

    ⚠️ Funcao com nome porque e **a regra do RF-DES-067** — "zera todo mes" — e
    nao uma conta de calendario qualquer. Trocar isto por "os ultimos 30 dias"
    seria outro produto: ninguem mais recomecaria junto.
    """
    return dt_hoje.replace(day=1)


def ultimo_dia_do_mes(dia: date) -> date:
    """O ultimo dia do mes de [dia]: 28, 29, 30 ou 31.

    `monthrange` devolve (o dia da semana do dia 1, quantos dias o mes tem).
    """
    return dia.replace(day=monthrange(dia.year, dia.month)[1])


def ler_mes(escrito: str) -> date:
    """O dia 1 do mes [escrito] como `AAAA-MM`.

    Raises:
        ErroNegocio: `422 mes_invalido` para qualquer outra forma, inclusive o
            texto vazio (`?mes=`). ⚠️ O vazio nao vira "o mes atual": quem escreveu
            o parametro quis um mes, e responder outro mes esconderia o defeito.
    """
    partes = FORMA_DO_MES.fullmatch(escrito)
    # O ano 0000 tem a forma certa, mas nao existe no calendario do Python.
    if partes is None or partes[1] == "0000":
        raise ErroNegocio(
            "Mes invalido: use o formato AAAA-MM.", "mes_invalido", status_http=422
        )
    return date(int(partes[1]), int(partes[2]), 1)


def escrever_mes(dia: date) -> str:
    """O mes de [dia] como `AAAA-MM`.

    ⚠️ E nunca o nome do mes: o nome e i18n, e escreve-lo aqui traria "September"
    para quem le em portugues — ou obrigaria o servidor a saber o idioma de cada
    aparelho em campo.
    """
    return f"{dia.year:04d}-{dia.month:02d}"


class ServicoMes:
    """Monta o resumo do mes de uma pessoa."""

    def __init__(self, repo: RepositorioMes) -> None:
        self.repo = repo

    async def montar(
        self,
        *,
        id_usuario: Optional[str],
        dt_hoje: date,
        mes: Optional[date] = None,
    ) -> dict[str, Any]:
        """O corpo de `GET /v1/desafios/meu-mes`.

        Args:
            id_usuario: quem esta perguntando, ou `None` para o convidado
                (T085ze) - e ai todo dia vem `resolvido: false`, porque o
                `LEFT JOIN` filtra a resolucao por `id_usuario = NULL`, que em SQL
                ⛔ casa com nada. Quem marca o que o convidado resolveu e o
                aparelho.
            dt_hoje: o dia **UTC** de hoje, no servidor. ⚠️ O desafio e do dia
                UTC (RF-DES-007); usar o dia local de quem pergunta faria duas
                pessoas verem calendarios diferentes do mesmo mes.
            mes: o dia 1 do mes pedido (de `ler_mes`), ou `None` para o atual.

        Returns:
            O mes respondido, os dias publicados nele (no atual, ate hoje),
            quantos foram resolvidos, e o primeiro mes que existe.

        Raises:
            ErroNaoEncontrado: `404 mes_sem_desafio` para o mes que ainda nao
                chegou e para o de antes do primeiro desafio, sem dizer qual dos
                dois. ⚠️ Um mes SEM desafio no meio do caminho nao e erro: ele
                responde a lista vazia.
        """
        este_mes = primeiro_dia_do_mes(dt_hoje)
        publicado = await self.repo.primeiro_dia_publicado(dt_hoje=dt_hoje)
        primeiro_mes = primeiro_dia_do_mes(publicado) if publicado else este_mes

        pedido = mes or este_mes
        if not primeiro_mes <= pedido <= este_mes:
            raise ErroNaoEncontrado(
                "Nao ha desafios publicados neste mes.", "mes_sem_desafio"
            )

        linhas = await self.repo.dias(
            id_usuario=id_usuario,
            primeiro_dia=pedido,
            # ⛔ O menor entre o fim do mes e hoje: no mes atual, nada de amanha.
            ultimo_dia=min(ultimo_dia_do_mes(pedido), dt_hoje),
        )

        dias = [
            {
                "dia": linha["dt_dia"],
                "id_desafio": linha["id_desafio"],
                "jogo": linha["co_jogo"],
                "modalidade": linha["co_modalidade"],
                "reprise": bool(linha["ic_reprise"]),
                "resolvido": bool(linha["ic_resolvido"]),
                # ⚠️ **O adversario e o enunciado daquele dia** (T085zc,
                # 25/09/2026): o card de um dia passado e as telas que ele abre
                # mostram o rosto e a frase do desafio (o card do dia do Claude
                # Design, peca N2). Sem isto, cada card buscaria o proprio
                # desafio - uma chamada por dia do mes, so para uma frase.
                # ⚠️ **A MESMA forma do desafio publicado** (`chave` + `valores`),
                # e ⛔ a frase pronta: ela viajaria num idioma so (RF-DES-176).
                # ⚠️ Campos ADITIVOS: aplicativo antigo os ignora.
                "personagem": linha["co_personagem"],
                "objetivo": {
                    "chave": linha["co_chave_objetivo"],
                    "valores": linha["js_objetivo"] or {},
                },
            }
            for linha in linhas
        ]

        return {
            "mes": escrever_mes(pedido),
            "dias": dias,
            "resolvidos": sum(1 for d in dias if d["resolvido"]),
            # Campo ADITIVO (spec 015): a 1.7.0 o ignora, e o aplicativo novo so
            # mostra as setas de mes quando ele vem.
            "primeiro_mes": escrever_mes(primeiro_mes),
        }
