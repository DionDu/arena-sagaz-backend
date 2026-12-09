"""A CALIBRAÇÃO do desafio do gamão: da posição à sequência publicada (spec 014,
T051; research.md R-30; RF-GAM-230 a 236).

═══════════════════════════════════════════════════════════════════════════
POR QUE O DESAFIO DO GAMÃO É CALIBRADO, E NÃO PROVADO
═══════════════════════════════════════════════════════════════════════════

Nos outros jogos o job PROVA que o desafio tem solução (um caminho que cumpre).
No gamão os dados mudam tudo: uma meta impossível com uma sequência de roladas é
trivial com outra. Então o desafio é **medido**: os três personagens jogam o lado
da pessoa, dirigidos à meta, nas mesmas 20 sequências de dados, e a taxa de acerto
de cada um diz se a proposta está na dificuldade certa (D-22):

    Cacau ≤ 35%   ·   Pita de 45% a 75%   ·   Tex ≥ 85%

(as faixas e o número de sequências moram no bloco `desafio` do contrato).

═══════════════════════════════════════════════════════════════════════════
OS CINCO PASSOS
═══════════════════════════════════════════════════════════════════════════

1. [gerar_posicao]: o Tex contra si mesmo, com semente, para na 1ª posição que
   serve ao tipo, sempre na vez da pessoa (o J1). A peneira de cada tipo é
   GEOMETRIA do texto da posição (pedras sozinhas, a reta final, a maior pilha), e
   não regra de como a pedra anda: ela só escolhe CANDIDATAS. Quem decide se a
   posição serve é a medição, que joga pelo motor.
2. A proposta inicial (tipo, P, J) sai da posição ([PosicaoDoDesafio]) e do
   contrato (J no meio da faixa).
3. [medir_proposta]: as 60 partidas. A pessoa (o personagem que se mede) joga pela
   busca dirigida à meta, e o adversário do dia joga para vencer, os dois com a
   semente da vez derivada da semente de dados. Cada partida para ao cumprir, ao
   fim da partida, ou depois das J vezes da pessoa.
4. [apurar] e [ajustar]: fácil demais sobe P (ou desce J); difícil demais o
   contrário; as duas coisas descartam. As 60 rodam de novo a cada ajuste, e
   depois do máximo de ajustes do contrato a proposta é descartada.
5. [calibrar] escolhe a sequência publicada entre as que o Tex cumpriu, sorteada
   pela semente da receita, e a partida dele nela é o GABARITO (RF-GAM-222).

⚠️ Nada aqui grava no banco nem conhece o job: é a camada de motores. Quem chama
(as receitas, T052) grava o [Calibrado] e trata o [Descarte].
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Sequence

from motores.gamao import contrato_gamao, feitos_gamao
from motores.gamao.jogador_gamao import JogadorGamao
from motores.nucleo.papeis import NivelDeMotor

#: A medida de cada tipo (a cláusula `maior_ou_igual P`, research R-29).
MEDIDA_DO_TIPO: dict[str, str] = {
    "gamao_comer": "pedras_comidas",
    "gamao_trancar": "pilhas_na_reta_final",
    "gamao_tirar": "pedras_tiradas",
    "gamao_escapar": "marcadas_a_salvo",
    "gamao_pilha": "maior_pilha",
}

#: A pilha do `gamao_pilha` tem de passar de 5 (RF-GAM-241): uma pilha de 5 já
#: existe na montagem inicial, e não seria desafio.
MENOR_PILHA_DO_DESAFIO = 6

#: Quantas pedras cada lado tem.
PEDRAS = feitos_gamao.PEDRAS_POR_LADO

#: O alcance de uma pedra numa vez sem dupla (6 + 6 é a maior soma): a peneira
#: do `gamao_comer` olha as pedras do adversário a até 12 triângulos.
ALCANCE = 12

#: Os veredictos da apuração.
CALIBRADO = "calibrado"
FACIL_DEMAIS = "facil_demais"
DIFICIL_DEMAIS = "dificil_demais"
AS_DUAS = "as_duas"


def semente_da_vez(semente: int, indice: int) -> int:
    """A semente da vez de [indice] (0 = a 1ª da pessoa): a fórmula do contrato
    (`formula_da_semente`), com `ordem = indice + 1`, a 1ª vez contada a partir
    da posição em que a partida começou. É a mesma que o app usa, e é por isso
    que a mesma jogada da pessoa recebe a mesma resposta do adversário."""
    return (semente + (indice + 1) * 2654435761) & 0x7FFFFFFF


# ═══════════════════════════════════════════════════════════════════════════
# A leitura do texto da posição (contagem guardada no texto, R-03)
# ═══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class TabuleiroLido:
    """O texto da posição em números: `casas[t - 1]` é o triângulo `t` na
    numeração do J1 (positivo = pedras do J1, negativo = do J2)."""

    casas: tuple[int, ...]
    meio: tuple[int, int]
    fora: tuple[int, int]
    vez: int

    @classmethod
    def do_texto(cls, texto: str) -> "TabuleiroLido":
        casas, meio, fora, vez = texto.split("/")
        return cls(
            casas=tuple(int(n) for n in casas.split(",")),
            meio=tuple(int(n) for n in meio.split(",")),  # type: ignore[arg-type]
            fora=tuple(int(n) for n in fora.split(",")),  # type: ignore[arg-type]
            vez=int(vez),
        )

    def do_j1(self, t: int) -> int:
        """Quantas pedras do J1 há no triângulo [t] (1 a 24)."""
        return max(self.casas[t - 1], 0)

    def do_j2(self, t: int) -> int:
        """Quantas pedras do J2 há no triângulo [t]."""
        return max(-self.casas[t - 1], 0)


# ═══════════════════════════════════════════════════════════════════════════
# 1. A posição
# ═══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class PosicaoDoDesafio:
    """Uma posição que serve a um tipo, com a faixa em que P pode andar.

    ⚠️ `p_minimo` e `p_maximo` são o que a POSIÇÃO permite: no `gamao_escapar` os
    dois são o número de marcadas (P não anda, só J); no `gamao_pilha` o mínimo
    passa da maior pilha que já existe (a posição publicada não pode ter pilha de
    P ou mais).
    """

    tipo: str
    texto: str
    marcadas: tuple[str, ...]
    p_inicial: int
    p_minimo: int
    p_maximo: int

    def js_posicao_inicial(self) -> dict[str, Any]:
        """A posição publicada (`contracts/desafio-gamao.md` §1)."""
        # O texto vai na chave `fen`, a que a API serve no `tabuleiro` (T911).
        posicao: dict[str, Any] = {"jogo": "gamao", "fen": self.texto}
        if self.marcadas:
            posicao["marcadas"] = list(self.marcadas)
        return posicao


def peneirar(tipo: str, texto: str, reta_final: int) -> PosicaoDoDesafio | None:
    """A posição [texto] serve ao [tipo]? Devolve a [PosicaoDoDesafio] com a
    faixa de P, ou `None`. Só posições na vez da pessoa (o J1) servem.

    As peneiras (R-30), em geometria do texto:

    - `gamao_comer`: alguma pedra sozinha do adversário ao alcance (até 12
      triângulos à frente de uma pedra da pessoa, ou no campo de entrada quando
      a pessoa tem pedra no meio). P de 1 a 15.
    - `gamao_trancar`: a reta final da pessoa com 2 pilhas ou mais (a montagem
      inicial tem 1, e não está "quase pronta") e ao menos 2 triângulos por trancar, e 8 pedras ou mais perto dela (na reta final ou
      nos 6 triângulos antes). P de (as pilhas de agora + 1) ao tamanho da reta.
    - `gamao_tirar`: todas as pedras da pessoa na reta final, nenhuma no meio, e
      ao menos 4 ainda em jogo. P de 1 às pedras em jogo.
    - `gamao_escapar`: 1 ou 2 pedras da pessoa expostas (sozinhas num triângulo,
      ou no meio, no máximo uma no meio): elas viram as marcadas, e P = quantas.
    - `gamao_pilha`: a maior pilha da pessoa abaixo de 5. P de 6 (ou a maior
      pilha + 2) a 15.
    """
    lido = TabuleiroLido.do_texto(texto)
    if lido.vez != 1:
        return None
    pessoa = [t for t in range(1, 25) if lido.do_j1(t) > 0]

    if tipo == "gamao_comer":
        sozinhas = [t for t in range(1, 25) if lido.do_j2(t) == 1]
        ao_alcance = [
            t
            for t in sozinhas
            if any(t < origem <= t + ALCANCE for origem in pessoa)
            # Do meio a pessoa entra no campo do adversário (19 a 24).
            or (lido.meio[0] > 0 and t > 24 - 6)
        ]
        if not ao_alcance:
            return None
        return PosicaoDoDesafio(tipo, texto, (), 1, 1, PEDRAS)

    if tipo == "gamao_trancar":
        pilhas = sum(1 for t in range(1, reta_final + 1) if lido.do_j1(t) >= 2)
        perto = sum(lido.do_j1(t) for t in range(1, reta_final + 7))
        if not (2 <= pilhas <= reta_final - 2) or perto < 8 or lido.meio[0]:
            return None
        return PosicaoDoDesafio(tipo, texto, (), pilhas + 1, pilhas + 1, reta_final)

    if tipo == "gamao_tirar":
        em_jogo = PEDRAS - lido.fora[0]
        todas_na_reta = all(t <= reta_final for t in pessoa)
        if lido.meio[0] or not todas_na_reta or em_jogo < 4:
            return None
        return PosicaoDoDesafio(tipo, texto, (), 2, 1, em_jogo)

    if tipo == "gamao_escapar":
        sozinhas = [str(t) for t in pessoa if lido.do_j1(t) == 1]
        marcadas = tuple(sozinhas + ["m"] * lido.meio[0])
        if not (1 <= len(marcadas) <= 2) or lido.meio[0] > 1:
            return None
        n = len(marcadas)
        return PosicaoDoDesafio(tipo, texto, marcadas, n, n, n)

    if tipo == "gamao_pilha":
        maior = max((lido.do_j1(t) for t in pessoa), default=0)
        if maior > 4:
            return None
        minimo = max(MENOR_PILHA_DO_DESAFIO, maior + 2)
        return PosicaoDoDesafio(tipo, texto, (), minimo, minimo, PEDRAS)

    raise ValueError(f"tipo de desafio do gamão desconhecido: {tipo!r}")


def gerar_posicao(
    motor: JogadorGamao,
    *,
    tipo: str,
    modalidade: str,
    semente: int,
    vezes_minimas: int = 4,
    limite_de_vezes: int = 300,
) -> PosicaoDoDesafio | None:
    """O Tex contra si mesmo, com [semente], até a 1ª posição que serve ao [tipo].

    A partida começa na montagem do contrato, com a abertura sorteada pela
    semente, e a peneira só olha depois de [vezes_minimas] vezes (a montagem
    inicial seria sempre a mesma posição). Devolve `None` quando a partida acaba,
    ou passa do [limite_de_vezes], sem posição que sirva: quem chama tenta outra
    semente.
    """
    reta = contrato_gamao.tamanho_da_reta_final(modalidade)
    abertura = motor.rolar_abertura(modalidade=modalidade, semente=semente)
    posicao = contrato_gamao.posicao_inicial(modalidade)[:-1] + str(abertura["comeca"])
    dados = abertura["dados"]
    numero = abertura["proxima_rolada"]
    for vez in range(limite_de_vezes):
        if vez >= vezes_minimas:
            achada = peneirar(tipo, posicao, reta)
            if achada is not None:
                return achada
        busca = motor.buscar(
            modalidade=modalidade,
            posicao=posicao,
            dados=dados,
            nivel=NivelDeMotor.TEX,
            semente=semente_da_vez(semente, vez),
        )
        aplicada = motor.aplicar(modalidade=modalidade, posicao=posicao, movimentos=busca["movimentos"])
        if aplicada["fatos"]["fim"] is not None:
            return None
        posicao = aplicada["posicao"]
        dados = motor.rolar(modalidade=modalidade, semente=semente, numero=numero)
        numero += 1
    return None


# ═══════════════════════════════════════════════════════════════════════════
# 2 e 3. A proposta e as 60 partidas
# ═══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Proposta:
    """O desafio proposto: a meta P em até J jogadas da pessoa."""

    p: int
    j: int


@dataclass(frozen=True)
class Tentativa:
    """Uma das partidas da medição: os lances dos dois lados, e se cumpriu."""

    cumpriu: bool
    lances: tuple[str, ...]
    #: Quantas vezes da pessoa a partida usou (no gabarito, o mérito do Tex).
    vezes_da_pessoa: int


def jogar_tentativa(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    *,
    modalidade: str,
    pessoa: NivelDeMotor,
    adversario: NivelDeMotor,
    semente: int,
    semente_das_escolhas: int | None = None,
) -> Tentativa:
    """Uma partida: [pessoa] dirigida à meta contra [adversario] jogando para
    vencer, com os dados da [semente]. Para ao cumprir, no fim da partida, ou
    depois das J vezes da pessoa.

    [semente_das_escolhas], quando vem, troca só a semente do acaso das escolhas
    da PESSOA simulada (o erro e a cegueira do nível dela). Os dados e as
    escolhas do adversário continuam presos à [semente], como no desafio
    publicado. É o que permite jogar a MESMA sequência de dados várias vezes com
    a Cacau errando de jeitos diferentes, como uma pessoa de verdade que repete
    o desafio (a medição por sequência, 09/12/2026). Sem ela, tudo sai da
    [semente], como sempre foi."""
    medida = MEDIDA_DO_TIPO[posicao.tipo]
    publicada = posicao.js_posicao_inicial()
    atual = posicao.texto
    marcadas = list(posicao.marcadas)
    passos: list[dict[str, Any]] = []
    lances: list[str] = []
    indice = 0
    while True:
        da_pessoa = indice % 2 == 0
        vezes_da_pessoa = (indice + 1) // 2
        if da_pessoa and vezes_da_pessoa >= proposta.j:
            # As J jogadas acabaram sem a meta.
            return Tentativa(False, tuple(lances), vezes_da_pessoa)
        dados = motor.rolar(modalidade=modalidade, semente=semente, numero=indice)
        # A semente das escolhas de quem joga esta vez (ver a docstring).
        semente_da_escolha = semente_da_vez(semente, indice)
        if da_pessoa:
            if semente_das_escolhas is not None:
                semente_da_escolha = semente_da_vez(semente_das_escolhas, indice)
            progresso = feitos_gamao.medir(publicada, passos)[medida]
            meta: dict[str, Any] = {"tipo": posicao.tipo, "p": proposta.p, "progresso": progresso}
            if marcadas:
                meta["marcadas"] = marcadas
            nivel, pedida = pessoa, meta
        else:
            nivel, pedida = adversario, None
        busca = motor.buscar(
            modalidade=modalidade,
            posicao=atual,
            dados=dados,
            nivel=nivel,
            semente=semente_da_escolha,
            meta=pedida,
        )
        aplicada = motor.aplicar(
            modalidade=modalidade, posicao=atual, movimentos=busca["movimentos"], marcadas=marcadas
        )
        lances.append(",".join(busca["movimentos"]))
        passos.append(
            {
                "lance": lances[-1],
                "dados": dados,
                "fatos": aplicada["fatos"],
                "marcadas": aplicada["marcadas"],
                "marcadas_a_salvo": aplicada["marcadas_a_salvo"],
            }
        )
        atual, marcadas = aplicada["posicao"], list(aplicada["marcadas"])
        indice += 1
        if da_pessoa and feitos_gamao.medir(publicada, passos)[medida] >= proposta.p:
            # Cumpriu: a partida do desafio acaba aqui (RF-GAM-211).
            return Tentativa(True, tuple(lances), vezes_da_pessoa + 1)
        if aplicada["fatos"]["fim"] is not None:
            # Alguém tirou as 15 antes da meta: "não deu" (RF-GAM-240).
            return Tentativa(False, tuple(lances), (indice + 1) // 2)


@dataclass(frozen=True)
class Medicao:
    """As 60 partidas de uma proposta: por personagem, uma tentativa por semente."""

    proposta: Proposta
    sementes: tuple[int, ...]
    tentativas: dict[str, tuple[Tentativa, ...]]

    def acertos(self, personagem: str) -> int:
        return sum(1 for t in self.tentativas[personagem] if t.cumpriu)

    def taxa_milesimos(self, personagem: str) -> int:
        """A taxa de acerto em milésimos (7 de 20 = 350)."""
        return self.acertos(personagem) * 1000 // len(self.sementes)


def sementes_da_medicao(semente_da_receita: int, quantas: int) -> tuple[int, ...]:
    """As [quantas] sementes de dados, sorteadas pela semente da receita (as
    MESMAS para os três personagens e para todos os ajustes). Na faixa de 1 a
    2³¹ - 1, que cabe no `CHECK` da semente do desafio e na fórmula da vez."""
    sorteio = random.Random(semente_da_receita)
    sementes: list[int] = []
    while len(sementes) < quantas:
        s = sorteio.randrange(1, 2**31)
        if s not in sementes:
            sementes.append(s)
    return tuple(sementes)


def medir_proposta(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    *,
    modalidade: str,
    adversario: NivelDeMotor,
    sementes: Sequence[int],
) -> Medicao:
    """As partidas da medição: cada personagem do contrato no lado da pessoa,
    em cada semente."""
    tentativas = {
        contrato_gamao.parametros_do_nivel(modalidade, nivel).personagem: tuple(
            jogar_tentativa(
                motor, posicao, proposta,
                modalidade=modalidade, pessoa=nivel, adversario=adversario, semente=s,
            )
            for s in sementes
        )
        for nivel in contrato_gamao.niveis_disponiveis(modalidade)
    }
    return Medicao(proposta, tuple(sementes), tentativas)


# ═══════════════════════════════════════════════════════════════════════════
# 4. A apuração e o ajuste
# ═══════════════════════════════════════════════════════════════════════════


def apurar(medicao: Medicao, faixas: dict[str, Sequence[int]]) -> str:
    """[CALIBRADO], [FACIL_DEMAIS], [DIFICIL_DEMAIS] ou [AS_DUAS], pelas faixas
    do contrato (em milésimos, `[mínimo, máximo]` por personagem)."""
    acima = any(medicao.taxa_milesimos(p) > faixas[p][1] for p in medicao.tentativas)
    abaixo = any(medicao.taxa_milesimos(p) < faixas[p][0] for p in medicao.tentativas)
    if acima and abaixo:
        return AS_DUAS
    if acima:
        return FACIL_DEMAIS
    if abaixo:
        return DIFICIL_DEMAIS
    return CALIBRADO


def ajustar(
    proposta: Proposta,
    veredito: str,
    posicao: PosicaoDoDesafio,
    regras: dict[str, Any],
    tentadas: set[Proposta],
) -> Proposta | None:
    """A próxima proposta, ou `None` (descarta).

    Fácil demais: sobe P; se P não pode subir, desce J. Difícil demais: desce P;
    se não pode, sobe J. ⚠️ Uma proposta já medida não volta: se a mudança em P
    levaria a uma delas, tenta-se a de J, e sem as duas, descarta (é assim que o
    ajuste não oscila entre duas propostas até o máximo).
    """
    passo = 1 if veredito == FACIL_DEMAIS else -1
    candidatas = [
        # Fácil demais: P maior; difícil demais: P menor.
        Proposta(proposta.p + passo, proposta.j),
        # Fácil demais: menos jogadas; difícil demais: mais jogadas.
        Proposta(proposta.p, proposta.j - passo),
    ]
    for c in candidatas:
        cabe_p = posicao.p_minimo <= c.p <= posicao.p_maximo
        cabe_j = regras["j_minimo"] <= c.j <= regras["j_maximo"]
        if cabe_p and cabe_j and c not in tentadas:
            return c
    return None


# ═══════════════════════════════════════════════════════════════════════════
# 5. O resultado
# ═══════════════════════════════════════════════════════════════════════════


@dataclass(frozen=True)
class Calibrado:
    """Um desafio pronto para gravar: a posição, a proposta, as taxas, a
    sequência publicada e o gabarito."""

    posicao: PosicaoDoDesafio
    proposta: Proposta
    adversario: NivelDeMotor
    medicao: Medicao
    #: A semente dos dados do dia (a coluna `nu_semente`).
    nu_semente: int
    #: A partida do Tex na sequência publicada: os lances dos dois lados.
    gabarito: tuple[str, ...]
    #: Quantas jogadas da pessoa o gabarito usou (`nu_lances_solucao`).
    jogadas_do_gabarito: int
    #: As propostas medidas, na ordem, com o veredito de cada uma.
    historico: tuple[tuple[Proposta, str], ...] = field(default=())

    def taxas_milesimos(self) -> dict[str, int]:
        return {p: self.medicao.taxa_milesimos(p) for p in self.medicao.tentativas}

    def js_chegada(self) -> dict[str, Any]:
        """A linha de chegada (`contracts/desafio-gamao.md` §3)."""
        return {
            "versao": 1,
            "janela": {"tipo": "lances_do_jogador", "n": self.proposta.j},
            "clausulas": [
                {
                    "tipo": "medida",
                    "chave": MEDIDA_DO_TIPO[self.posicao.tipo],
                    "comparador": "maior_ou_igual",
                    "valor": self.proposta.p,
                }
            ],
        }


@dataclass(frozen=True)
class Descarte:
    """A proposta que não calibrou, e o porquê (vai ao log do job)."""

    posicao: PosicaoDoDesafio
    motivo: str
    historico: tuple[tuple[Proposta, str], ...]


def calibrar(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    *,
    modalidade: str,
    adversario: NivelDeMotor,
    semente_da_receita: int,
    regras: dict[str, Any] | None = None,
) -> Calibrado | Descarte:
    """Do [posicao] ao desafio calibrado, ou ao descarte.

    Args:
        adversario: o personagem do dia, que joga para vencer. ⚠️ Nunca o Magno
            (o contrato não o tem, e o jogador recusa antes de pedir).
        semente_da_receita: sorteia as sementes da medição e a sequência
            publicada; a mesma semente dá o mesmo desafio.
        regras: o bloco `desafio` do contrato; os testes passam um com menos
            sequências.
    """
    regras = regras or contrato_gamao.regras_do_desafio()
    faixas = regras["faixas_milesimos"]
    sementes = sementes_da_medicao(semente_da_receita, regras["sequencias"])
    meio_de_j = (regras["j_minimo"] + regras["j_maximo"]) // 2
    proposta = Proposta(posicao.p_inicial, meio_de_j)
    tentadas: set[Proposta] = set()
    historico: list[tuple[Proposta, str]] = []

    # A 1ª medição e um ajuste por volta, até o máximo de ajustes do contrato.
    for _ in range(regras["maximo_de_ajustes"] + 1):
        tentadas.add(proposta)
        medicao = medir_proposta(
            motor, posicao, proposta, modalidade=modalidade, adversario=adversario, sementes=sementes
        )
        veredito = apurar(medicao, faixas)
        historico.append((proposta, veredito))
        if veredito == CALIBRADO:
            return _publicar(
                posicao, proposta, adversario, medicao, semente_da_receita, tuple(historico), modalidade
            )
        if veredito == AS_DUAS:
            return Descarte(posicao, "fácil para um personagem e difícil para outro", tuple(historico))
        proxima = ajustar(proposta, veredito, posicao, regras, tentadas)
        if proxima is None:
            return Descarte(posicao, f"{veredito} sem ajuste possível", tuple(historico))
        proposta = proxima
    return Descarte(posicao, "passou do máximo de ajustes do contrato", tuple(historico))


def _publicar(
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    adversario: NivelDeMotor,
    medicao: Medicao,
    semente_da_receita: int,
    historico: tuple[tuple[Proposta, str], ...],
    modalidade: str,
) -> Calibrado:
    """A sequência publicada: sorteada (pela semente da receita) entre as que o
    Tex cumpriu; a partida dele nela é o gabarito."""
    tex = contrato_gamao.parametros_do_nivel(modalidade, NivelDeMotor.TEX).personagem
    cumpridas = [
        (s, t) for s, t in zip(medicao.sementes, medicao.tentativas[tex]) if t.cumpriu
    ]
    # Um sorteio próprio, separado do das sementes (`+ 1`): somar um número
    # muda a sequência do gerador, e o publicado não depende de quantas
    # sementes a medição sorteou.
    semente, tentativa = random.Random(semente_da_receita + 1).choice(cumpridas)
    return Calibrado(
        posicao=posicao,
        proposta=proposta,
        adversario=adversario,
        medicao=medicao,
        nu_semente=semente,
        gabarito=tentativa.lances,
        jogadas_do_gabarito=tentativa.vezes_da_pessoa,
        historico=historico,
    )
