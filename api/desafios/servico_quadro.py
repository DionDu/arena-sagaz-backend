"""MONTA O QUADRO E O REPLAY (T044).

Este modulo junta as pecas de `quadro.py` (o SQL) e `mascotes.py` (a encenacao)
na resposta que `contracts/quadro-do-dia.md` descreve.

═══════════════════════════════════════════════════════════════════════════
⚠️ A ORDENACAO E POR XP, E O DESEMPATE E O TEMPO
═══════════════════════════════════════════════════════════════════════════

RF-DES-061: **ordenacao pelo XP obtido no desafio** — que e funcao direta de `Q`,
exibida na moeda que a pessoa ja entende. O tempo desempata porque `Q` ja o
contem: dois XP iguais com tempos diferentes vem de arredondamento, e mostrar o
mais rapido acima e o que a pessoa espera.

⚠️ **Os mascotes entram na MESMA lista.** Uma lista separada faria a tela ter de
intercalar as duas — e a frase *"voce passou o Tex"* deixaria de ser uma leitura
da ordem para virar uma comparacao que a tela faz sozinha.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from api.desafios.mascotes import linhas_dos_mascotes, taxas_das_medicoes
from api.desafios.quadro import (
    TOPO,
    ContextoDoQuadro,
    RepositorioQuadro,
    fracao_servivel,
    replays_liberados,
)
from api.desafios.publicacao import complemento_publicado, posicao_publicada
from api.nucleo.excecoes import ErroNaoAutorizado, ErroNaoEncontrado


def numero_para_o_json(valor: Any) -> Any:
    """O `Decimal` do banco como NUMERO do JSON; qualquer outro valor, intacto.

    ⚠️ **T085l, 24/09/2026 — o extrato do Raio-X ⛔ funcionou nunca no
    aparelho.** As colunas do extrato sao `NUMERIC` no banco
    (`desafio_dia.tb004_xp_desafio`: `vr_medida`, `vr_normalizado`, `vr_peso`,
    `vr_xp`), e o driver as entrega ao Python como `Decimal`. A rota do replay
    devolve um `dict` sem modelo, e o FastAPI (pydantic 2) escreve `Decimal`
    como **texto**: `{"vr_xp": "18.000"}`. O aplicativo exigia numero, descartou
    todas as parcelas, e o dono viu *"Total +0"*.

    ⚠️ **Inteiro quando o valor e inteiro** (`18.000` → `18`), e `float` quando
    nao e (`1.800` → `1.8`): e a forma que `contracts/raio-x.md` escreve, e um
    `2.0` onde a tela diz *"2 tentativas"* seria convite a um `2,0` no dia em
    que alguem formatar sem cuidado.

    ⚠️ `float` aqui ⛔ fere a regra do `Decimal` (`extrato_xp.py`): ela vale para
    o que **vai ao banco**, onde somas se acumulam. Isto e so a exibicao de um
    valor ja gravado com 3 casas, e o aplicativo refaz o rateio por conta propria.
    """
    if isinstance(valor, Decimal):
        # `to_integral_value()` e o proprio valor sem as casas decimais; se os
        # dois sao iguais, as casas eram todas zero (`18.000`).
        if valor == valor.to_integral_value():
            return int(valor)
        return float(valor)
    return valor


def _linha_para_o_json(linha: dict[str, Any]) -> dict[str, Any]:
    """Uma linha do banco com os `Decimal` convertidos (ver acima)."""
    return {chave: numero_para_o_json(v) for chave, v in linha.items()}


class ReplayTrancado(ErroNaoAutorizado):
    """A pessoa ainda nao resolveu, e o dia nao acabou.

    ⚠️ **403, e nao 404.** O replay **existe**; o que falta e o direito de ve-lo.
    Um 404 faria a tela dizer "nao encontrado" para algo que esta la, e a pessoa
    concluiria que o aplicativo perdeu a partida dela.
    """

    def __init__(self) -> None:
        super().__init__(
            "Os replays do dia abrem depois que voce resolve o desafio — ou "
            "quando o dia encerra. ⛔ Resolver desbloqueia; nao se compra o "
            "acesso.",
            "replay_trancado",
        )
        self.status_http = 403


def _nome_visivel(linha: dict[str, Any]) -> str:
    """O nome que aparece no quadro.

    ⚠️ `no_exibicao` pode ser `NULL` — quem nunca escolheu um nao tem. O
    `co_usuario` (o codigo curto da conta) e o substituto, e nao o e-mail nem o
    identificador interno: ⛔ **nenhum dos dois pode aparecer numa lista publica**.
    """
    return linha.get("no_exibicao") or linha.get("co_usuario") or "?"


def _e_de_quem_olha(linha: dict[str, Any], id_usuario: Optional[str]) -> bool:
    """Se a linha do quadro e a resolucao de quem esta olhando.

    ⚠️ **Convidado (`id_usuario` `None`) ⛔ tem linha nenhuma** - e a comparacao
    de texto e de proposito: o banco devolve `UUID`, e o token traz `str`.
    """
    return bool(id_usuario) and str(linha["id_usuario"]) == str(id_usuario)


def _chave_da_ordem(item: dict[str, Any]) -> tuple[int, int]:
    """A ordem do quadro: mais XP primeiro; no empate, o mais rapido (RF-DES-061).

    ⚠️ **Escrita UMA vez** porque duas pecas a usam - o quadro e a posicao de
    quem reagiu, no Raio-X (T085zc). Duas copias discordariam no dia em que o
    criterio mudasse, e o Raio-X diria *"12o no quadro"* de quem esta em 13o.
    """
    return (-item["xp"], item["tempo_ms"])


class ServicoQuadro:
    """Monta o quadro do dia e serve os replays."""

    def __init__(self, repo: RepositorioQuadro) -> None:
        self.repo = repo

    async def _mascotes(self, contexto: ContextoDoQuadro, id_desafio: UUID) -> list:
        """A escada de personagens daquele dia, com o tempo e o XP encenados.

        ⚠️ **Um lugar so** para o quadro e para a posicao de quem reagiu: os
        mascotes ocupam posicoes na lista, e quem os esquecesse numa das duas
        contas numeraria as pessoas de outro jeito.
        """
        taxas = taxas_das_medicoes(await self.repo.medicoes(id_desafio))
        return linhas_dos_mascotes(
            id_desafio=id_desafio,
            nu_tempo_piso_ms=contexto.nu_tempo_piso_ms,
            nu_tempo_teto_ms=contexto.nu_tempo_teto_ms,
            # ⛔ O adversario do dia sai da escada (RF-DES-203) — e ela **roda
            # junto** com ele: em dia de Magno a escada e mais encorajadora; em
            # dia de Cacau, mais dura.
            co_personagem_do_dia=contexto.co_personagem_do_dia,
            taxas=taxas,
            # E quem nao joga aquele jogo tambem sai: no gamao, o Magno.
            co_jogo=contexto.co_jogo,
        )

    async def _quem_reagiu(
        self,
        *,
        contexto: ContextoDoQuadro,
        id_desafio: UUID,
        id_usuario: str,
        id_resolucao: UUID,
    ) -> list[dict[str, Any]]:
        """Quem reagiu a MINHA resolucao, para o bloco "Quem reagiu" do Raio-X.

        Cada item e um de dois formatos:

        - quem aparece em publico: `{"nome", "tipo", "id"?, "posicao"?}` - o
          `id` e a `posicao` so vem de quem **tem linha no quadro** daquele dia
          (resolveu e e publico): e a linha que o toque abre, e a posicao e o
          numero que ela mostra la;
        - quem se escondeu: `{"oculto": true, "tipo"}` - ⛔ sem nome, sem id.

        ⚠️ **Lista vazia quando EU me escondi do quadro.** Quem desliga a
        visibilidade sai do quadro inclusive da contagem que se ve (RF-DES-077):
        a barra VOCE ja vem sem pilha nesse caso, e a lista de nomes com a pilha
        sumida seria a mesma informacao por outra porta.

        ⛔ **Mascote nao reage** - e isso e estrutura, e nao um `if`: reacao e
        linha de `tb006_reacao`, gravada por uma conta.
        """
        gente = await self.repo.linhas_de_gente(contexto.id_desafio_dia)
        if not any(_e_de_quem_olha(linha, id_usuario) for linha in gente):
            return []

        reagiram = await self.repo.quem_reagiu(id_resolucao)
        if not reagiram:
            return []

        # A lista inteira do quadro, na MESMA ordem e com a MESMA chave de
        # `montar` - mascotes primeiro e gente depois, porque o `sort` do Python
        # e estavel e e isso que desempata duas linhas identicas la.
        mascotes = await self._mascotes(contexto, id_desafio)
        ordem = [
            {"xp": m.nu_xp, "tempo_ms": m.nu_tempo_ms, "id": None} for m in mascotes
        ] + [
            {
                "xp": linha["nu_xp"],
                "tempo_ms": linha["nu_tempo_ms"],
                "id": str(linha["id_usuario"]),
            }
            for linha in gente
        ]
        ordem.sort(key=_chave_da_ordem)
        # `enumerate(..., start=1)`: a posicao que o quadro escreve e o indice
        # contado a partir de 1.
        posicoes = {
            item["id"]: indice
            for indice, item in enumerate(ordem, start=1)
            if item["id"] is not None
        }

        itens: list[dict[str, Any]] = []
        for linha in reagiram:
            if not linha["ic_publico"]:
                # ⛔ Quem se escondeu continua escondido: nem nome, nem id.
                itens.append({"oculto": True, "tipo": linha["co_tipo_reacao"]})
                continue
            item: dict[str, Any] = {
                "nome": _nome_visivel(linha),
                "tipo": linha["co_tipo_reacao"],
            }
            posicao = posicoes.get(str(linha["id_usuario"]))
            if posicao is not None:
                item["id"] = str(linha["id_usuario"])
                item["posicao"] = posicao
            itens.append(item)
        return itens

    async def _contexto(self, id_desafio: UUID) -> ContextoDoQuadro:
        """O dia daquele desafio, ou 404."""
        contexto = await self.repo.contexto(id_desafio)
        if contexto is None:
            raise ErroNaoEncontrado(
                "Desafio nao encontrado.", "desafio_inexistente"
            )
        return contexto

    async def montar(
        self,
        *,
        id_desafio: UUID,
        id_usuario: Optional[str],
        agora: datetime,
        declarou_resolver: bool = False,
    ) -> dict[str, Any]:
        """O quadro inteiro.

        Args:
            id_desafio: o desafio do dia.
            id_usuario: quem esta olhando. `None` para convidado — ⚠️ ele **ve** o
                quadro, e so ⛔ tem linha propria.
            agora: o instante do servidor.
            declarou_resolver: o aplicativo diz que quem olha JA resolveu este
                desafio (`?resolvi=true`) - ver [ServicoQuadro.replay].

        Returns:
            O corpo de `GET /v1/desafios/{id}/quadro`.
        """
        contexto = await self._contexto(id_desafio)

        gente = await self.repo.linhas_de_gente(contexto.id_desafio_dia)
        ids_das_linhas = [linha["id_resolucao"] for linha in gente]
        reacoes = await self.repo.reacoes(ids_das_linhas)
        # ⚠️ **Qual e a MINHA** em cada linha (T077) - o Design destaca o chip
        # e a escolha no seletor, e isso ⛔ nao se deduz da contagem.
        minhas = await self.repo.minhas_reacoes(ids_das_linhas, id_usuario)
        mascotes = await self._mascotes(contexto, id_desafio)

        linhas: list[dict[str, Any]] = [
            {
                "sujeito": "mascote",
                "chave": m.co_personagem,
                "xp": m.nu_xp,
                "tempo_ms": m.nu_tempo_ms,
                # ⛔ Mascote nao recebe reacao e nao tem `pode_reagir`
                # (RF-DES-060c). E **estrutura**, e nao `if` na tela: reacao
                # aponta para resolucao, e mascote nao tem resolucao.
                "reacoes": None,
                # ⛔ Mascote ⛔ nao recebe reacao, entao ⛔ nunca ha uma minha
                # nele. O campo vem assim mesmo: uma linha com forma
                # diferente obrigaria a tela a olhar o sujeito antes de ler.
                "minha_reacao": None,
                "pode_reagir": False,
                # ⛔ Mascote ⛔ e ninguem que olha o quadro (ver `eu` abaixo).
                "eu": False,
            }
            for m in mascotes
        ]
        linhas += [
            {
                "sujeito": "jogador",
                "id": str(linha["id_usuario"]),
                "nome": _nome_visivel(linha),
                "xp": linha["nu_xp"],
                "tempo_ms": linha["nu_tempo_ms"],
                # ⛔ Zero reacoes nao e servido (RF-DES-073): a tela nao mostra
                # "0 👏".
                "reacoes": reacoes.get(linha["id_resolucao"]) or None,
                # ⛔ `None` quando eu ⛔ nao reagi **e** quando sou convidado -
                # sao a mesma coisa para a tela: nada em destaque.
                "minha_reacao": minhas.get(linha["id_resolucao"]),
                # ⚠️ Reagir exige conta (RF-DES-084): sem identidade nao ha como
                # honrar "uma reacao por pessoa". E ninguem reage a si mesmo.
                "pode_reagir": bool(id_usuario) and not _e_de_quem_olha(
                    linha, id_usuario
                ),
                # ⚠️ **A linha diz se e de quem esta olhando** (T085e,
                # 25/09/2026). Sem isto o aplicativo a reconhecia pela
                # POSICAO de `minha_linha`, e errava em dois casos: no empate
                # (duas linhas com o mesmo XP e o mesmo tempo, e a posicao
                # aponta uma das duas) e em quem se escondeu (a propria linha
                # ⛔ esta na lista, e a posicao dela cai sobre a de OUTRA
                # pessoa, pintada de ouro com o nome de quem olha). E o toque
                # na propria linha abria o Raio-X como terceiro sujeito
                # (`jogador/{id}`), com a pessoa repetida no seletor.
                # ⚠️ Campo ADITIVO: aplicativo antigo o ignora.
                "eu": _e_de_quem_olha(linha, id_usuario),
            }
            for linha in gente
        ]

        # ⚠️ A ordenacao acontece **depois** de juntar as duas origens: e o que
        # faz "voce passou o Tex" ser uma leitura da ordem, e nao uma conta que a
        # tela refaz. ⚠️ A chave e UMA (`_chave_da_ordem`): a posicao de quem
        # reagiu, no Raio-X, sai dela tambem, e tem de bater com o numero que a
        # linha mostra aqui.
        linhas.sort(key=_chave_da_ordem)

        qt_pessoas, qt_resolveram = await self.repo.fracao(contexto.id_desafio_dia)

        minha = None
        resolveu_hoje = False
        if id_usuario:
            propria = await self.repo.minha_linha(
                id_desafio_dia=contexto.id_desafio_dia, id_usuario=id_usuario
            )
            if propria is not None:
                resolveu_hoje = True
                # ⚠️ **A posicao e sobre a lista INTEIRA**, e nao sobre o topo
                # recortado: a pessoa em 74o precisa ler 74, e nao "fora do
                # quadro" (RF-DES-069).
                posicao = 1 + sum(
                    1
                    for item in linhas
                    if (item["xp"], -item["tempo_ms"])
                    > (propria["nu_xp"], -propria["nu_tempo_ms"])
                )
                minha = {
                    "posicao": posicao,
                    "xp": propria["nu_xp"],
                    "tempo_ms": propria["nu_tempo_ms"],
                    # ⚠️ **As reacoes que EU recebi** — o Design as desenha na
                    # barra ancorada, e ⛔ nao tocaveis: ninguem reage a si mesmo,
                    # mas ver quem aplaudiu voce e metade da graca de reagir.
                    #
                    # ⚠️ **Sai do mesmo mapa das linhas**, e ⛔ nao de uma segunda
                    # consulta: a propria linha ja esta em `gente` no caso comum.
                    # ⛔ **E quem se escondeu ⛔ nao aparece nele** — a linha dele
                    # ⛔ nao passou pela clausula de publico, entao a chave falta e
                    # a barra vem sem pilha. E o certo: quem sai do quadro sai
                    # inclusive da contagem que se ve (RF-DES-077).
                    "reacoes": reacoes.get(propria["id_resolucao"]) or None,
                }

        return {
            # ⚠️ O corte e **50 + a propria linha**, e `minha_linha` vem por fora
            # justamente para que cortar nao esconda quem esta lendo.
            "linhas": linhas[: TOPO + len(mascotes)],
            "minha_linha": minha,
            "fracao": fracao_servivel(
                qt_pessoas=qt_pessoas, qt_resolveram=qt_resolveram
            ),
            # ⛔ Zero nunca aparece (RF-DES-064): sem tentativa nenhuma de gente,
            # a tela mostra um convite — "Ninguem passou por aqui hoje. Seja o
            # primeiro." —, e nunca um `0`.
            "texto_vazio": qt_pessoas == 0,
            # ⚠️ **A declaracao do aplicativo abre a trava tambem** (T085ze) - e
            # ⛔ poe linha nenhuma no quadro: `minha_linha` continua saindo so do
            # banco, porque e ela que os outros veem.
            "replays_liberados": replays_liberados(
                resolveu_hoje=resolveu_hoje or declarou_resolver,
                dh_encerramento=contexto.dh_encerramento,
                agora=agora,
            ),
            # ⚠️ **O que a tela pode OFERECER hoje** (T078) — o catalogo ativo.
            # Sem ele, desativar uma reacao ⛔ nao teria efeito enquanto houvesse
            # aplicativo em campo: o botao continuaria la, e cada toque levaria
            # 400 da propria rota de reagir.
            "reacoes_oferecidas": await self.repo.reacoes_oferecidas(),
        }


    @staticmethod
    def _de_onde_se_parte(contexto: ContextoDoQuadro) -> dict[str, Any]:
        """O jogo, o regulamento, a posicao inicial e a linha de chegada — os
        campos do replay.

        ⚠️ **Escrito uma vez porque os DOIS ramos o servem**: quem jogou e o
        gabarito comecam da mesma posicao, e e isso que permite comparar os dois
        no seletor do Raio-X. Montar o dicionario duas vezes faria o gabarito
        perder um campo no dia em que um quinto entrasse — e a tela do gabarito e
        a que ⛔ menos tem quem reclame, porque so abre em D+1.

        ⚠️ **A modalidade viaja AQUI, e ⛔ nao como parametro da tela** (mudou em
        18/09/2026). Quem abre o Raio-X por uma linha do quadro ⛔ nunca teve o
        desafio em maos, e quem o abre pelo historico esta olhando um dia que ja
        passou: a tela mostrava a pilula do regulamento so quando a pessoa vinha
        da tela de resultado, e ⛔ nada denunciava as outras duas portas. Um lance
        que parece ilegal na brasileira e legal na casa (decisao §8g do dono).
        """
        tabuleiro, posicao = posicao_publicada(
            contexto.co_formato_posicao, contexto.js_posicao_inicial
        )
        return {
            "jogo": contexto.co_jogo,
            "modalidade": contexto.co_modalidade,
            # ⚠️ **O adversario daquele dia, pelo mesmo motivo da modalidade**
            # (T085m, 24/09/2026). O replay do Pontinhos escreve nas caixas
            # fechadas as iniciais de quem as fechou, como a partida escreveu;
            # sem o personagem, as caixas dele sairiam mudas - e o quadro e o
            # historico, duas das portas do Raio-X, ⛔ tem o desafio em maos.
            # ⚠️ Campo ADITIVO: aplicativo antigo o ignora.
            "personagem": contexto.co_personagem_do_dia,
            # ⚠️ **A MESMA forma do desafio publicado**, e ⛔ nao uma reduzida
            # para esta rota: `formato_posicao` diz qual dos dois veio, e o
            # aplicativo ja sabe ler exatamente este par. Uma forma propria aqui
            # obrigaria o aplicativo a ter um segundo leitor de posicao inicial.
            "formato_posicao": contexto.co_formato_posicao,
            "tabuleiro": tabuleiro,
            "posicao": posicao,
            # ⚠️ **E o complemento, pelo mesmo motivo** (21/11/2026, spec 012):
            # o replay do xadrez parte da posicao com a espia marcada, e sem as
            # marcas o Raio-X desenharia o tabuleiro certo e o desafio errado.
            # `null` nas damas e no Pontinhos. Campo ADITIVO.
            "complemento_posicao": complemento_publicado(
                contexto.co_formato_posicao, contexto.js_posicao_inicial
            ),
            # ⚠️ **A linha de chegada, com o MESMO nome do desafio publicado**
            # (`parametros`, T156 da spec 010, 28/10/2026). O Raio-X do Quatro
            # realca a figura formada na parada do objetivo, como a partida
            # realcou, e e daqui que o aplicativo sabe QUAL figura procurar - o
            # mesmo juiz (`encontrarFigura`) sobre a mesma clausula. ⚠️ Campo
            # ADITIVO: aplicativo antigo o ignora. Nao revela nada novo: o
            # desafio publicado ja leva a chegada, e o replay so abre depois.
            "parametros": contexto.js_chegada,
            # ⚠️ **A semente, com o MESMO nome do desafio publicado** (T108 da
            # spec 014, 16/12/2026). So o gamao a le: os dados de cada vez saem
            # dela e do numero da vez, e nao vao escritos nos lances. Vai para
            # todos os jogos porque e do desafio, e nao do jogo. ⚠️ Campo
            # ADITIVO: aplicativo antigo o ignora. Nao revela nada novo: o
            # desafio publicado ja a leva.
            "semente": contexto.nu_semente,
        }

    async def replay(
        self,
        *,
        id_desafio: UUID,
        sujeito: str,
        id_usuario: Optional[str],
        agora: datetime,
        declarou_resolver: bool = False,
    ) -> dict[str, Any]:
        """O Raio-X de um sujeito: `eu` · `jogador/{id}` · `desafio`.

        Args:
            sujeito: `eu`, o identificador de um jogador, ou `desafio` (a solucao
                de referencia).

        Raises:
            ReplayTrancado: 403 — a trava de spoiler, resolvida **no servidor**.
            ErroNaoEncontrado: sujeito sem resolucao neste dia.

        ⚠️ **O replay servido e o de uma PARTIDA** (RF-DES-186): a rota resolve o
        sujeito → a resolucao → `id_partida`, e devolve os lances de
        `partida.tb002_jogada`. ⛔ Nao ha armazenamento de replay proprio do
        desafio. ⚠️ Desde a T085f (25/09/2026) a partida ⛔ precisa estar
        fechada: a deixada aberta serve os lances que subiram, ate o objetivo.
        """
        contexto = await self._contexto(id_desafio)

        # ⚠️ **"Quem resolveu" e o banco OU a palavra do aplicativo** (T085ze,
        # `DECISOES-do-dono.md` §8ze.4, 26/09/2026). A resolucao do CONVIDADO
        # mora na fila do aparelho ate o login (RF-DES-083), e a de quem tem
        # conta tambem, ate a fila subir - nos dois casos a pessoa resolveu, e a
        # trava a tratava como quem ⛔ resolveu (o quadro dizia "resolva o
        # desafio", e o Raio-X e a solucao oficial ficavam trancados).
        #
        # ⚠️ **⛔ E uma porta nova de confianca**: o servidor ja aceita o que o
        # aplicativo diz da resolucao (RF-DES-032, *"vale o aplicativo"*). Um
        # passe assinado foi considerado e recusado pelo dono - quem forjasse o
        # pedido do passe o receberia do mesmo jeito. A trava continua sendo o
        # que ela sempre foi: quem ⛔ resolveu ⛔ ve, na tela.
        resolveu_hoje = declarou_resolver
        if id_usuario and not resolveu_hoje:
            resolveu_hoje = (
                await self.repo.minha_linha(
                    id_desafio_dia=contexto.id_desafio_dia, id_usuario=id_usuario
                )
                is not None
            )

        if not replays_liberados(
            resolveu_hoje=resolveu_hoje,
            dh_encerramento=contexto.dh_encerramento,
            agora=agora,
        ):
            raise ReplayTrancado()

        if sujeito == "desafio":
            gabarito = await self.repo.gabarito(id_desafio)
            if gabarito is None:
                raise ErroNaoEncontrado(
                    "Desafio nao encontrado.", "desafio_inexistente"
                )
            # ⚠️ **A solucao de referencia nao disputa o quadro** (RF-DES-078a):
            # ela nao tem tentativas nem dica, e um sujeito que nasce com nota
            # cheia tornaria a disputa decorativa. Por isso ela vem sem XP e sem
            # extrato — e humano pode supera-la, o que e esperado.
            return {
                "sujeito": "desafio",
                # ⚠️ **O gabarito viajava SEM JOGO ate 18/09/2026** — e com ele
                # uma lista de lances que ⛔ ninguem sabia desenhar: nem qual
                # tabuleiro montar, nem por qual regulamento ler um lance. A
                # ausencia ⛔ nao aparecia porque ⛔ nao havia player.
                **self._de_onde_se_parte(contexto),
                "lances": gabarito["js_solucao"],
                "nu_lances": gabarito["nu_lances_solucao"],
                # ⚠️ **A solucao de referencia nao tem "lance do objetivo"**: ela
                # E o caminho ate ele, e o ultimo lance dela e o que cumpre. Um
                # numero aqui seria a estrela desenhada sempre no fim, dizendo
                # como fato o que e definicao.
                "nu_lance_objetivo": None,
                "nu_primeiro_lance": 1,
                "extrato": None,
                "truncado": False,
            }

        alvo = id_usuario if sujeito == "eu" else sujeito
        if not alvo:
            raise ErroNaoEncontrado(
                "Sem sujeito para o replay.", "sujeito_invalido"
            )

        linha = await self.repo.partida_do_sujeito(
            id_desafio_dia=contexto.id_desafio_dia, id_usuario=alvo
        )
        if linha is None:
            raise ErroNaoEncontrado(
                "Esse sujeito nao resolveu este desafio.", "sem_resolucao"
            )

        # ⚠️ **A partida deixada ABERTA tambem tem replay** (T085f, decisao do
        # dono de 23/09/2026, `DECISOES-do-dono.md` §8w.1 - muda o RF-DES-187 e o
        # SC-024). Ate entao `co_status = 'em_andamento'` respondia 404
        # `partida_em_andamento`, e a pessoa via *"o replay aparece quando ela
        # fechar"* por ate 7 dias, ate o job de expiracao (T046) agir.
        #
        # O que subiu de uma partida aberta e a **leva do objetivo** (RF-DES-213):
        # os lances ate o instante em que o objetivo caiu. Entao o replay termina
        # exatamente na estrela, e o extrato e o mesmo que ela ganhou - ⛔ ha
        # "meia partida" a esconder, ha a parte que decidiu o desafio. Por isso
        # ⛔ ha campo novo nem aviso: a resposta tem a MESMA forma da partida
        # fechada, e `nu_lances` sai do ultimo lance que subiu, como sempre.
        #
        # ⛔ **Nao ha `if` pelo status aqui, de proposito.** Uma guarda que
        # tratasse a partida aberta de outro jeito seria uma segunda regra para
        # o mesmo replay - e a que ja existe (as pontas da lista) responde certo
        # nos dois casos.
        lances = await self.repo.lances(linha["id_partida"])

        # ⚠️ **A numeracao dos lances E o dado de truncamento** (RF-DES-039).
        # O teto corta o **comeco** da partida, e a numeracao ⛔ nao se refaz: o
        # primeiro lance guardado carrega o `nu_ordem` original. Entao
        # `nu_primeiro_lance > 1` **e** o truncamento, e o ultimo `nu_ordem` e o
        # tamanho da partida inteira — sem coluna nova e sem migracao.
        #
        # ⛔ **Uma coluna `ic_truncado` seria uma segunda fonte para o mesmo
        # fato**, e as duas discordariam em silencio no dia em que uma delas
        # fosse gravada errada. O log e append-only (`0006`); ele ja sabe.
        nu_primeiro = lances[0]["nu_ordem"] if lances else None
        nu_ultimo = lances[-1]["nu_ordem"] if lances else None

        # ⚠️ **"Quem reagiu" so existe no sujeito `eu`** (T085zc, peca M2 do
        # Claude Design): ver quem mandou cada reacao e da dona da resolucao, e
        # no Raio-X de outra pessoa o bloco ⛔ existe. ⚠️ Campo ADITIVO, e
        # AUSENTE (⛔ `null`) nos outros sujeitos: aplicativo antigo o ignora, e o
        # novo le a ausencia como lista vazia - o bloco some.
        extras: dict[str, Any] = {}
        if sujeito == "eu":
            extras["quem_reagiu"] = await self._quem_reagiu(
                contexto=contexto,
                id_desafio=id_desafio,
                id_usuario=alvo,
                id_resolucao=linha["id_resolucao"],
            )

        return {
            **extras,
            "sujeito": sujeito,
            # ⚠️ **O jogo passou a sair do DESAFIO** (T074a), e ⛔ nao mais de
            # `partida.vw001_partida`: sao a mesma coisa, e duas fontes para um
            # fato so discordam em silencio — no dia em que discordassem, a tela
            # desenharia o tabuleiro de um jogo com os lances de outro.
            **self._de_onde_se_parte(contexto),
            "lances": lances,
            # O tamanho da partida INTEIRA, e nao quantos lances vieram: com o
            # comeco cortado, os dois numeros sao diferentes, e e o primeiro que
            # a barra do replay precisa para dizer *"lance 19 de 24"*.
            "nu_lances": nu_ultimo,
            "nu_primeiro_lance": nu_primeiro,
            # ⚠️ **O instante em que o objetivo caiu** (RF-DES-213/214): e o
            # `nu_ordem` da jogada, e e ele que a estrela da barra marca. Vem
            # `None` de quem tentou e ⛔ nao cumpriu.
            "nu_lance_objetivo": linha["nu_lance_cumpre_desafio"],
            # ⚠️ **O extrato vem INTEIRO no Raio-X**, e so as linhas que pontuaram
            # na tela de resultado (RF-DES-177): e o **mesmo dado** nos dois
            # lugares, e nao uma segunda lista escrita para a tela.
            #
            # ⚠️ **E sai como NUMERO** (T085l): as colunas sao `NUMERIC`, e sem
            # a conversao o JSON as levaria como texto — ver
            # `numero_para_o_json`.
            "extrato": [
                _linha_para_o_json(parcela)
                for parcela in await self.repo.extrato(linha["id_resolucao"])
            ],
            # ⚠️ O teto de log **trunca**, nunca invalida (RF-DES-039): o replay
            # diz honestamente que esta truncado, e o veredito que a pessoa viu
            # permanece.
            "truncado": nu_primeiro is not None and nu_primeiro > 1,
        }
