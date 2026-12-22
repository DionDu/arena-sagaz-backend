"""O RESUMO DO MES — T072a (`contracts/resumo-do-mes.md`), e o mes escolhido da
spec 015 (T006, `contracts/mes-no-historico.md`).

O que estes casos protegem:

  · ⚠️ **o mes ZERA** (RF-DES-067) — o recorte e do dia 1 ao dia de hoje, e nao
    "os ultimos 30 dias": trocar um pelo outro e outro produto, em que ninguem
    mais recomeca junto;
  · ⛔ **nada de amanha** (RF-DES-009) — a fila tem dias futuros publicados na
    mesma tabela, e eles nao saem daqui;
  · ⚠️ **zero e resposta valida**, ao contrario do zero do quadro;
  · ⛔ **a ordem das rotas** — `/meu-mes` antes de `/{id_desafio}`, senao o
    caminho vira um `422` mudo;
  · **sem mes, a resposta e a da 1.7.0** (o retrato de `corpos_da_1_7_0.py`), e o
    mes pedido nunca traz dia futuro. ⚠️ Estes rodam o SQL de verdade: um dublê
    devolveria os dias que o teste escreveu, com corte ou sem corte.
"""

from __future__ import annotations

import json
from datetime import date
from uuid import UUID, uuid4

import pytest

from api.desafios.mes import (
    SQL_DIAS_DO_MES,
    RepositorioMes,
    ServicoMes,
    ler_mes,
    primeiro_dia_do_mes,
    ultimo_dia_do_mes,
)
from api.desafios.modelos_resposta import ResumoDoMes
from api.nucleo.excecoes import ErroNaoEncontrado, ErroNegocio
from tests.unitarios import corpos_da_1_7_0 as da_1_7_0

HOJE = date(2026, 9, 18)
EU = "uid-eu"
ID_DIA = uuid4()
ID_DESAFIO = UUID("9f1c0000-0000-4000-8000-000000000001")


class RepoFalso:
    """Um `RepositorioMes` de mentira — ele anota o que lhe perguntaram."""

    def __init__(self, linhas=None) -> None:
        self._linhas = linhas or []
        self.pedido: dict = {}

    async def dias(self, *, id_usuario, primeiro_dia, ultimo_dia):
        self.pedido = {
            "id_usuario": id_usuario,
            "primeiro_dia": primeiro_dia,
            "ultimo_dia": ultimo_dia,
        }
        return self._linhas

    async def primeiro_dia_publicado(self, *, dt_hoje):
        return None


def linha(
    *,
    dia: date,
    resolvido: bool = True,
    jogo: str = "damas",
    modalidade: str | None = "brasileira",
    reprise: bool = False,
    personagem: str = "tex",
    chave_objetivo: str = "objetivo_coroar",
    valores_objetivo: dict | None = None,
) -> dict:
    """Uma linha como o `SELECT` a devolve."""
    return {
        "dt_dia": dia,
        "id_desafio_dia": ID_DIA,
        "id_desafio": ID_DESAFIO,
        "co_jogo": jogo,
        "co_modalidade": modalidade,
        "ic_reprise": reprise,
        "co_personagem": personagem,
        "co_chave_objetivo": chave_objetivo,
        # ⚠️ `None` e o que a coluna JSON traz quando o objetivo ⛔ tem valores.
        "js_objetivo": valores_objetivo,
        "ic_resolvido": resolvido,
    }


class TestOMesZera:
    """⚠️ RF-DES-067: o recorte e o **mes corrente**."""

    def test_o_primeiro_dia_e_o_dia_1(self):
        assert primeiro_dia_do_mes(HOJE) == date(2026, 9, 1)

    def test_no_dia_1_o_recorte_e_um_dia_so(self):
        # ⚠️ E isso e correto, e nao um caso degenerado: no dia 1 o mes tem um
        # dia. O calendario mostra o mes inteiro com os outros por chegar.
        assert primeiro_dia_do_mes(date(2026, 1, 1)) == date(2026, 1, 1)

    def test_a_virada_do_ano_nao_e_especial(self):
        assert primeiro_dia_do_mes(date(2026, 12, 31)) == date(2026, 12, 1)

    @pytest.mark.asyncio
    async def test_a_consulta_recebe_o_dia_1_e_HOJE(self):
        # ⛔ **Nada de amanha**: o corte superior e hoje, e nao o fim do mes. A
        # fila de aprovados tem dias futuros publicados **nesta mesma tabela**.
        repo = RepoFalso()
        await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert repo.pedido["primeiro_dia"] == date(2026, 9, 1)
        assert repo.pedido["ultimo_dia"] == HOJE

    @pytest.mark.asyncio
    async def test_o_mes_sai_como_ano_e_mes(self):
        # ⛔ **E nunca o NOME do mes**: nome e i18n, e o servidor nao sabe o
        # idioma do aparelho que perguntou.
        corpo = await ServicoMes(RepoFalso()).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["mes"] == "2026-09"

    @pytest.mark.asyncio
    async def test_mes_de_um_digito_vai_com_zero_a_esquerda(self):
        corpo = await ServicoMes(RepoFalso()).montar(
            id_usuario=EU, dt_hoje=date(2026, 3, 4)
        )

        assert corpo["mes"] == "2026-03"


class TestOQueCadaDiaTraz:
    """O que o calendario e o card de um dia passado precisam."""

    @pytest.mark.asyncio
    async def test_traz_o_dia_o_jogo_e_se_resolveu(self):
        repo = RepoFalso([linha(dia=date(2026, 9, 17))])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        (dia,) = corpo["dias"]
        assert dia["dia"] == date(2026, 9, 17)
        assert dia["jogo"] == "damas"
        assert dia["modalidade"] == "brasileira"
        assert dia["resolvido"] is True
        assert dia["reprise"] is False

    @pytest.mark.asyncio
    async def test_o_identificador_do_desafio_vem_junto(self):
        # ⚠️ E ele que abre os replays e o gabarito daquele dia: sem ele o card
        # seria um retangulo que nao leva a lugar nenhum.
        repo = RepoFalso([linha(dia=date(2026, 9, 17))])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["id_desafio"] == ID_DESAFIO

    @pytest.mark.asyncio
    async def test_modalidade_nula_do_pontinhos_continua_nula(self):
        # ⛔ **Nao vira string vazia.** A ausencia e a verdade: o Pontinhos nao
        # tem modalidade, e a tela decide nao desenhar a pilula.
        repo = RepoFalso(
            [linha(dia=HOJE, jogo="pontinhos", modalidade=None)]
        )
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["modalidade"] is None

    @pytest.mark.asyncio
    async def test_a_reprise_e_declarada(self):
        repo = RepoFalso([linha(dia=HOJE, reprise=True)])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["reprise"] is True

    @pytest.mark.asyncio
    async def test_o_dia_NAO_resolvido_vem_na_lista(self):
        # ⚠️ **E o que o `LEFT JOIN` garante.** Um `JOIN` devolveria so os dias
        # bons, e o calendario nasceria sem os outros — sem erro nenhum, e com a
        # aparencia de quem nunca perdeu um dia.
        repo = RepoFalso([linha(dia=date(2026, 9, 16), resolvido=False)])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert len(corpo["dias"]) == 1
        assert corpo["dias"][0]["resolvido"] is False


class TestOCardDoDiaPassado:
    """⚠️ T085zc (25/09/2026): o card do dia passado mostra o rosto do
    adversario e o enunciado - a peca N2 do Claude Design."""

    @pytest.mark.asyncio
    async def test_traz_o_adversario_daquele_dia(self):
        repo = RepoFalso([linha(dia=date(2026, 9, 17), personagem="cacau")])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["personagem"] == "cacau"

    @pytest.mark.asyncio
    async def test_o_enunciado_vem_como_CHAVE_e_valores_e_nao_como_frase(self):
        # ⛔ **Nunca a frase pronta** (RF-DES-176): ela viajaria num idioma so. E
        # a MESMA forma do desafio publicado, que o aplicativo ja sabe ler.
        repo = RepoFalso(
            [
                linha(
                    dia=date(2026, 9, 17),
                    chave_objetivo="objetivo_capturar_num_lance",
                    valores_objetivo={"pecas": 3},
                )
            ]
        )
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["objetivo"] == {
            "chave": "objetivo_capturar_num_lance",
            "valores": {"pecas": 3},
        }

    @pytest.mark.asyncio
    async def test_objetivo_sem_valores_vem_com_mapa_vazio_e_nao_null(self):
        # ⚠️ Mesma regra do desafio publicado (`valores=... or {}`): o leitor do
        # aplicativo ⛔ precisa de um caso a mais para o `null`.
        repo = RepoFalso([linha(dia=date(2026, 9, 17), valores_objetivo=None)])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"][0]["objetivo"]["valores"] == {}

    def test_o_SQL_le_o_adversario_e_o_objetivo(self):
        # 🔒 O dublê acima devolve as colunas que o teste escreve; e o SQL que
        # decide se elas chegam de verdade.
        for coluna in ("d.co_personagem", "d.co_chave_objetivo", "d.js_objetivo"):
            assert coluna in SQL_DIAS_DO_MES

    @pytest.mark.asyncio
    async def test_a_resposta_passa_pelo_modelo_da_rota(self):
        # ⚠️ A rota declara `response_model=ResumoDoMes`: um campo que o modelo
        # ⛔ conhece sairia CORTADO em silencio, e o card ficaria sem frase.
        from api.desafios.modelos_resposta import ResumoDoMes

        repo = RepoFalso([linha(dia=date(2026, 9, 17), valores_objetivo={"n": 4})])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)
        validado = ResumoDoMes.model_validate(corpo).model_dump(mode="json")

        assert validado["dias"][0]["personagem"] == "tex"
        assert validado["dias"][0]["objetivo"] == {
            "chave": "objetivo_coroar",
            "valores": {"n": 4},
        }


class TestATotalizacao:
    """*"17 desafios resolvidos"* — e o zero, que aqui aparece."""

    @pytest.mark.asyncio
    async def test_conta_so_os_resolvidos(self):
        repo = RepoFalso(
            [
                linha(dia=date(2026, 9, 18), resolvido=True),
                linha(dia=date(2026, 9, 17), resolvido=False),
                linha(dia=date(2026, 9, 16), resolvido=True),
            ]
        )
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["resolvidos"] == 2
        assert len(corpo["dias"]) == 3

    @pytest.mark.asyncio
    async def test_zero_e_resposta_valida(self):
        # ⚠️ **Ao contrario do zero do quadro** (RF-DES-064): la o numero conta
        # sobre o tamanho da base; aqui e sobre a propria pessoa, e a tela o
        # traduz em convite — *"todo mundo recomeca junto no dia 1"*.
        repo = RepoFalso([linha(dia=HOJE, resolvido=False)])
        corpo = await ServicoMes(repo).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["resolvidos"] == 0

    @pytest.mark.asyncio
    async def test_mes_sem_dia_nenhum_nao_e_erro(self):
        # Acontece no dia 1, antes de o job publicar: lista vazia e o estado
        # normal, e um 404 faria a tela tratar rotina como falha.
        corpo = await ServicoMes(RepoFalso()).montar(id_usuario=EU, dt_hoje=HOJE)

        assert corpo["dias"] == []
        assert corpo["resolvidos"] == 0


class TestOSqlENaoMente:
    """🔒 Dois defeitos silenciosos que so se pegam lendo o SQL."""

    def test_a_resolucao_e_filtrada_no_ON_e_nao_no_WHERE(self):
        # ⚠️ **O defeito classico do `LEFT JOIN`**: com `r.id_usuario` no
        # `WHERE`, ele vira um `JOIN` disfarcado e descarta justamente os dias
        # sem resolucao **dela** — o calendario ficaria so com os dias bons, sem
        # erro nenhum.
        antes_do_where, _, depois = SQL_DIAS_DO_MES.partition("WHERE")

        assert "AND r.id_usuario = :id_usuario" in antes_do_where
        assert "r.id_usuario" not in depois

    def test_so_desafio_aprovado_entra_no_calendario(self):
        # E a mesma regra das outras rotas: aprovar e agendar sao duas acoes, e
        # so o aprovado e publicado.
        assert "co_curadoria = 'aprovado'" in SQL_DIAS_DO_MES


class TestAOrdemDasRotas:
    """🔒 `/meu-mes` antes de `/{id_desafio}` — senao o caminho vira `422`."""

    def test_meu_mes_vem_antes_do_id(self):
        # ⚠️ O FastAPI casa a **primeira** rota que serve. Com `/{id_desafio}` na
        # frente, `meu-mes` seria lido como UUID e responderia `422` — um erro de
        # validacao onde existe uma rota perfeitamente valida, e o aplicativo
        # traduziria isso como "o historico nao carregou".
        from api.desafios.rotas import router

        caminhos = [r.path for r in router.routes]

        assert caminhos.index("/meu-mes") < caminhos.index("/{id_desafio}")


class TestOConvidado:
    """⚠️ Desde a T085ze (26/09/2026, §8ze.3) o convidado recebe o mes."""

    @pytest.mark.asyncio
    async def test_a_rota_atende_SEM_conta_e_pergunta_por_ninguem(self):
        # Sem conta, `id_usuario` vai `None` ao banco - e o `LEFT JOIN` com
        # `id_usuario = NULL` ⛔ casa com nada: todo dia vem ⛔ resolvido. Quem
        # marca o que o convidado resolveu e o aparelho.
        from api.desafios.rotas import meu_mes
        from api.nucleo.dependencias import ContextoRequisicao

        repo = RepoFalso([linha(dia=HOJE, resolvido=False)])
        resposta = await meu_mes(
            servico=ServicoMes(repo),
            dono=None,
            _contexto=ContextoRequisicao(
                versao_app="1.2.0", plataforma="android", idioma="pt"
            ),
        )

        assert repo.pedido["id_usuario"] is None
        assert [d.resolvido for d in resposta.dias] == [False]
        assert resposta.resolvidos == 0

    def test_a_dependencia_e_a_OPCIONAL(self):
        # ⚠️ Com `usuario_autenticado`, o convidado levaria 401 antes de chegar
        # ao servico - e o caso de cima, que chama a funcao direto, ⛔ veria.
        import inspect

        from api.desafios.rotas import meu_mes
        from api.nucleo.dependencias_conta_nuvem import usuario_opcional

        dono = inspect.signature(meu_mes).parameters["dono"].default
        assert dono.dependency is usuario_opcional


async def _montar(quem, mes=None, *, hoje=da_1_7_0.HOJE, calendario=None):
    """O corpo do mes pelo SQL de verdade, no formato que sai pela rota."""
    async with da_1_7_0.banco_do_mes(calendario) as sessao:
        repo = RepositorioMes(da_1_7_0.SessaoComoADoPostgres(sessao))
        corpo = await ServicoMes(repo).montar(
            id_usuario=quem, dt_hoje=hoje, mes=mes and ler_mes(mes)
        )
    return ResumoDoMes(**corpo).model_dump(mode="json")


def _dias(corpo):
    """So o que decide o calendario: {dia: resolvido}."""
    return {d["dia"]: d["resolvido"] for d in corpo["dias"]}


class TestSemMesERetratoDa1_7_0:
    """⚠️ F-11: a 1.7.0 esta nos aparelhos e pede sem parametro, para sempre."""

    @pytest.mark.parametrize(
        "quem, retrato",
        [
            (da_1_7_0.EU, da_1_7_0.RETRATO_DA_CONTA),
            (None, da_1_7_0.RETRATO_DO_CONVIDADO),
        ],
        ids=["conta", "convidado"],
    )
    async def test_os_tres_campos_tem_o_valor_do_retrato(self, quem, retrato):
        corpo = await _montar(quem)
        novo = corpo.pop("primeiro_mes")

        assert corpo == json.loads(retrato)
        assert novo == "2026-09"

    async def test_pedir_o_mes_atual_da_a_mesma_resposta(self):
        assert await _montar(da_1_7_0.EU, "2026-10") == await _montar(da_1_7_0.EU)


class TestOMesEscolhido:
    """RF-HIS-002, 006 e 007, pelo SQL de verdade."""

    async def test_o_mes_passado_vai_do_dia_1_ao_ultimo(self):
        # ⚠️ O dia 30 e o ultimo de setembro, e o dia 1 de outubro ja e de outro
        # mes: um corte errado em uma das pontas aparece aqui.
        corpo = await _montar(da_1_7_0.EU, "2026-09")

        assert corpo["mes"] == "2026-09"
        assert _dias(corpo) == {"2026-09-30": True, "2026-09-10": False}
        assert corpo["resolvidos"] == 1

    async def test_o_dia_1_do_mes_passado_entra(self):
        corpo = await _montar(None, "2026-10", hoje=date(2026, 12, 2))

        assert min(_dias(corpo)) == "2026-10-01"
        # E, visto de dezembro, outubro ja tem os dias que em 15/10 eram futuros.
        assert max(_dias(corpo)) == "2026-10-16"

    async def test_nada_de_amanha_e_nada_do_mes_que_vem(self):
        # ⛔ O calendario do banco TEM um aprovado para 16/10 e outro para 03/11.
        corpo = await _montar(da_1_7_0.EU)

        assert max(_dias(corpo)) == "2026-10-15"
        assert corpo["primeiro_mes"] == "2026-09"

    async def test_quem_chegou_depois_ve_os_dias_como_nao_resolvidos(self):
        # A outra pessoa so aparece no banco em outubro. Setembro vem inteiro, e
        # sem emprestar a resolucao de ninguem.
        corpo = await _montar(da_1_7_0.OUTRA_PESSOA, "2026-09")

        assert _dias(corpo) == {"2026-09-30": False, "2026-09-10": False}
        assert corpo["resolvidos"] == 0

    async def test_mes_sem_desafio_no_meio_do_caminho_nao_e_erro(self):
        corpo = await _montar(da_1_7_0.EU, "2026-11", hoje=date(2027, 1, 5),
                              calendario=[c for c in da_1_7_0.CALENDARIO if c[0][:7] != "2026-11"])

        assert (corpo["dias"], corpo["resolvidos"]) == ([], 0)


class TestOPrimeiroMes:
    """Ate onde da para voltar - e o que nao pode vazar por ele."""

    async def test_o_candidato_nao_abre_mes(self):
        # Agosto tem um desafio no banco, mas so candidato: ninguem o viu.
        assert (await _montar(None))["primeiro_mes"] == "2026-09"

    @pytest.mark.parametrize("dias", [[], ["2026-11-03"]],
                             ids=["base vazia", "so futuro"])
    async def test_sem_desafio_ate_hoje_e_o_mes_atual(self, dias):
        # ⛔ So o aprovado de novembro: "2026-11" contaria que ha algo aprovado la.
        corpo = await _montar(
            None, calendario=[c for c in da_1_7_0.CALENDARIO if c[0] in dias]
        )

        assert corpo["primeiro_mes"] == corpo["mes"] == "2026-10"
        assert corpo["dias"] == []

    async def test_vai_tambem_na_resposta_do_mes_passado(self):
        assert (await _montar(None, "2026-09"))["primeiro_mes"] == "2026-09"

    @pytest.mark.parametrize("mes", ["2026-08", "2026-11", "2027-01"])
    async def test_fora_do_intervalo_a_recusa_e_uma_so(self, mes):
        with pytest.raises(ErroNaoEncontrado) as recusa:
            await _montar(None, mes)

        # ⚠️ Agosto (antes do primeiro) e novembro (futuro, com um aprovado no
        # banco) respondem igual, letra por letra.
        assert recusa.value.codigo == "mes_sem_desafio"
        assert recusa.value.detalhe == "Nao ha desafios publicados neste mes."


class TestAFormaDoMes:
    """`AAAA-MM`, e mais nada."""

    def test_o_mes_vira_o_dia_1(self):
        assert ler_mes("2026-02") == date(2026, 2, 1)

    @pytest.mark.parametrize(
        "escrito",
        ["", " ", "2026-13", "2026-00", "2026-1", "10/2026", "2026-10-01",
         "2026-10\n", "0000-01", "26-10", "\u0662\u0660\u0662\u0666-10"],
    )
    def test_o_resto_e_recusado(self, escrito):
        with pytest.raises(ErroNegocio) as recusa:
            ler_mes(escrito)

        assert (recusa.value.codigo, recusa.value.status_http) == ("mes_invalido", 422)

    @pytest.mark.parametrize(
        "dia, ultimo", [(date(2026, 2, 3), 28), (date(2028, 2, 3), 29),
                        (date(2026, 4, 30), 30), (date(2026, 12, 1), 31)]
    )
    def test_o_ultimo_dia_do_mes(self, dia, ultimo):
        assert ultimo_dia_do_mes(dia) == dia.replace(day=ultimo)
