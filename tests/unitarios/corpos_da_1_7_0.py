"""O pedido do mês como o app 1.7.0 o faz, e a resposta EXATA que ele recebia do
servidor da 1.7.0 (spec 015, T006, F-11).

Não é arquivo de teste: é a peça comum a `test_resumo_do_mes.py` e a
`test_rotas_do_mes.py`. Aqui moram:

1. **um banco de verdade, em memória** (SQLite), com as três VIEWs que a consulta
   do mês lê e um calendário pequeno, escolhido para ter os casos difíceis;
2. **o pedido pela rota inteira** (cabeçalhos, parâmetro, modelo da resposta), que
   só troca quem pergunta, o relógio e o banco;
3. **o retrato**: a resposta que o código do commit `d8e157103` (a `main` com a
   1.7.0 nas lojas) deu a esse pedido, gravada em 22/12/2026, ANTES de a rota
   ganhar o parâmetro `mes`.

⚠️ O retrato não se regera. Um app publicado fica congelado no aparelho de quem não
atualiza: se a resposta sem `mes` deixar de ter estes campos com estes valores,
quem quebrou foi o servidor, e não o retrato.
"""

from __future__ import annotations

import json
from contextlib import asynccontextmanager
from datetime import date, datetime, timezone
from typing import Any, AsyncIterator, Optional

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from api.desafios import rotas
from api.desafios.mes import RepositorioMes, ServicoMes
from api.main import app
from api.nucleo.dependencias import ContextoRequisicao
from api.nucleo.dependencias_conta_nuvem import UsuarioAutenticado, usuario_opcional

#: O instante do servidor em todos os casos: meio de outubro.
AGORA = datetime(2026, 10, 15, 14, 22, 31, tzinfo=timezone.utc)
HOJE = AGORA.date()

EU = "63385354-1e03-44bc-b2a3-82fdb8e34547"
OUTRA_PESSOA = "00000000-0000-0000-0000-000000000001"

#: Os cabeçalhos que a 1.7.0 manda em toda requisição.
CABECALHOS_DA_1_7_0 = {
    "X-App-Version": "1.7.0",
    "X-Platform": "android",
    "Accept-Language": "pt",
}

#: O calendário: (dia, curadoria, jogo, modalidade, reprise, personagem, objetivo).
#:
#: ⚠️ As três armadilhas estão nele: o candidato de AGOSTO (não aprovado, e por
#: isso agosto não é o primeiro mês), o aprovado de AMANHÃ e o de NOVEMBRO (na mesma
#: tabela, e nenhum dos dois pode sair).
CALENDARIO: list[tuple[str, str, str, Optional[str], bool, str, Optional[dict]]] = [
    ("2026-08-20", "candidato", "damas", "brasileira", False, "pita", {"pecas": 2}),
    ("2026-09-10", "aprovado", "damas", "brasileira", False, "tex", {"pecas": 3}),
    ("2026-09-11", "descartado", "velha", None, False, "cacau", None),
    ("2026-09-30", "aprovado", "pontinhos", None, True, "pita", {"caixas": 4, "turnos": 2}),
    ("2026-10-01", "aprovado", "quatro", "classico", False, "cacau", None),
    ("2026-10-13", "aprovado", "xadrez", "tradicional", False, "tex", {"lances": 2}),
    ("2026-10-15", "aprovado", "gamao", "tradicional", False, "pita", {"pedras": 5}),
    ("2026-10-16", "aprovado", "velha", None, False, "magno", None),
    ("2026-11-03", "aprovado", "damas", "russa", False, "tex", {"pecas": 1}),
]

#: Quem resolveu qual dia. A resolução da outra pessoa em 01/10 é a que pegaria
#: uma consulta sem o filtro de dono.
RESOLUCOES = [
    ("2026-09-30", EU),
    ("2026-10-13", EU),
    ("2026-10-01", OUTRA_PESSOA),
]


def id_do_dia(dia: str) -> str:
    """O `id_desafio_dia` de [dia], legível num erro: os oito dígitos da data."""
    return f"{dia.replace('-', '')}-0000-4000-8000-00000000000d"


def id_do_desafio(dia: str) -> str:
    """O `id_desafio` publicado em [dia]."""
    return f"{dia.replace('-', '')}-0000-4000-8000-0000000000de"


@asynccontextmanager
async def banco_do_mes(
    calendario: Optional[list] = None,
) -> AsyncIterator[AsyncSession]:
    """Um SQLite de memória com as três VIEWs da consulta e o calendário.

    `ATTACH` dá a um segundo banco o apelido `desafio`: é o que torna
    `desafio.vw001_desafio` um nome válido aqui, como o schema do Postgres é lá.
    `StaticPool` mantém UMA conexão: cada conexão nova a um `:memory:` seria um
    banco vazio e diferente.
    """
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with async_sessionmaker(engine, expire_on_commit=False)() as sessao:
        for comando in (
            "ATTACH DATABASE ':memory:' AS desafio",
            "ATTACH DATABASE ':memory:' AS desafio_dia",
            "CREATE TABLE desafio.vw001_desafio (id_desafio TEXT, co_jogo TEXT, "
            "co_modalidade TEXT, ic_reprise INTEGER, co_personagem TEXT, "
            "co_chave_objetivo TEXT, js_objetivo TEXT, co_curadoria TEXT)",
            "CREATE TABLE desafio_dia.vw001_desafio_dia (id_desafio_dia TEXT, "
            "dt_dia TEXT, id_desafio TEXT)",
            "CREATE TABLE desafio_dia.vw003_resolucao (id_resolucao TEXT, "
            "id_desafio_dia TEXT, id_usuario TEXT)",
        ):
            await sessao.execute(text(comando))
        for dia, curadoria, jogo, modalidade, reprise, quem, valores in (
            CALENDARIO if calendario is None else calendario
        ):
            await sessao.execute(
                text(
                    "INSERT INTO desafio.vw001_desafio VALUES (:id, :jogo, :mod, "
                    ":reprise, :quem, :chave, :valores, :curadoria)"
                ),
                {
                    "id": id_do_desafio(dia),
                    "jogo": jogo,
                    "mod": modalidade,
                    "reprise": reprise,
                    "quem": quem,
                    "chave": f"objetivo_de_{jogo}",
                    "valores": None if valores is None else json.dumps(valores),
                    "curadoria": curadoria,
                },
            )
            await sessao.execute(
                text(
                    "INSERT INTO desafio_dia.vw001_desafio_dia "
                    "VALUES (:id_dia, :dia, :id)"
                ),
                {"id_dia": id_do_dia(dia), "dia": dia, "id": id_do_desafio(dia)},
            )
        for dia, quem in RESOLUCOES:
            await sessao.execute(
                text(
                    "INSERT INTO desafio_dia.vw003_resolucao VALUES (:r, :dia, :quem)"
                ),
                {"r": f"{dia}/{quem}", "dia": id_do_dia(dia), "quem": quem},
            )
        yield sessao
    await engine.dispose()


class SessaoComoADoPostgres:
    """A sessão do SQLite entregando os TIPOS que o Postgres entrega.

    O SQLite não tem `DATE` nem `JSONB`: devolve o texto gravado, e recebe texto. O
    driver do Postgres traduz os dois sozinho, e é essa tradução que esta casca faz,
    na ida e na volta. O SQL passa intacto: é o de produção que roda.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def execute(self, comando: Any, parametros: Optional[dict] = None) -> Any:
        # `date` vira o texto `AAAA-MM-DD`, que ordena e compara como a data.
        ida = {
            chave: valor.isoformat() if isinstance(valor, date) else valor
            for chave, valor in (parametros or {}).items()
        }
        return _Linhas((await self._sessao.execute(comando, ida)).mappings().all())


class _Linhas:
    """As linhas já traduzidas, pelas portas que o repositório usa."""

    def __init__(self, linhas: Any) -> None:
        self._linhas = [
            {chave: _do_banco(chave, valor) for chave, valor in linha.items()}
            for linha in linhas
        ]

    def mappings(self) -> "_Linhas":
        return self

    def all(self) -> list[dict[str, Any]]:
        return self._linhas

    def scalar_one_or_none(self) -> Any:
        """O único valor da única linha, como num `min()`."""
        return next(iter(self._linhas[0].values())) if self._linhas else None


def _do_banco(coluna: str, valor: Any) -> Any:
    """O texto do SQLite no tipo da coluna do Postgres, pelo prefixo do nome."""
    if valor is None:
        return None
    if coluna.startswith("dt_"):
        return date.fromisoformat(valor)
    return json.loads(valor) if coluna.startswith("js_") else valor


async def pedir_o_mes(
    monkeypatch: Any,
    *,
    quem: Optional[str],
    consulta: str = "",
    agora: datetime = AGORA,
    calendario: Optional[list] = None,
) -> httpx.Response:
    """`GET /v1/desafios/meu-mes[consulta]`, pela aplicação inteira.

    [quem] é o `id_usuario` da conta, ou `None` para o convidado. Os cabeçalhos são
    os da 1.7.0 e passam pela checagem de verdade.
    """
    monkeypatch.setattr(rotas, "agora_utc", lambda: agora)
    dono = quem and UsuarioAutenticado(
        id_usuario=quem,
        co_usuario="EU",
        contexto=ContextoRequisicao(versao_app="1.7.0", plataforma="android", idioma="pt"),
    )
    async with banco_do_mes(calendario) as sessao:
        servico = ServicoMes(RepositorioMes(SessaoComoADoPostgres(sessao)))
        # `setitem` do monkeypatch desfaz a troca no fim do teste, sozinho.
        trocas = app.dependency_overrides
        monkeypatch.setitem(trocas, rotas.obter_servico_mes, lambda: servico)
        monkeypatch.setitem(trocas, usuario_opcional, lambda: dono)
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transporte, base_url="http://teste"
        ) as cliente:
            return await cliente.get(
                f"/v1/desafios/meu-mes{consulta}", headers=CABECALHOS_DA_1_7_0
            )


# ═══════════════════════════════════════════════════════════════════════════
# O RETRATO - a resposta do código da 1.7.0, caractere a caractere
# ═══════════════════════════════════════════════════════════════════════════

_RETRATO = (
    '{"mes":"2026-10","dias":['
    '{"dia":"2026-10-15","id_desafio":"20261015-0000-4000-8000-0000000000de",'
    '"jogo":"gamao","modalidade":"tradicional","reprise":false,"resolvido":false,'
    '"personagem":"pita","objetivo":{"chave":"objetivo_de_gamao","valores":{"pedras":5}}},'
    '{"dia":"2026-10-13","id_desafio":"20261013-0000-4000-8000-0000000000de",'
    '"jogo":"xadrez","modalidade":"tradicional","reprise":false,"resolvido":%s,'
    '"personagem":"tex","objetivo":{"chave":"objetivo_de_xadrez","valores":{"lances":2}}},'
    '{"dia":"2026-10-01","id_desafio":"20261001-0000-4000-8000-0000000000de",'
    '"jogo":"quatro","modalidade":"classico","reprise":false,"resolvido":false,'
    '"personagem":"cacau","objetivo":{"chave":"objetivo_de_quatro","valores":{}}}'
    '],"resolvidos":%d}'
)

#: Para [EU], que resolveu o dia 13.
RETRATO_DA_CONTA = _RETRATO % ("true", 1)

#: Para o convidado: os mesmos dias, nenhum resolvido.
RETRATO_DO_CONVIDADO = _RETRATO % ("false", 0)
