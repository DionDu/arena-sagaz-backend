"""A CALIBRAÇÃO do desafio do gamão: da posição à sequência publicada (spec 014,
T051; research.md R-30; RF-GAM-230 a 236).

⚠️ **Mora no `job/`, e não em `motores/gamao/`** (09/12/2026, T052): nasceu lá
como `calibrar_desafio_gamao.py`, e a camada de motores não pode conhecer desafio
(RF-DES-165, cadeado `test_motores_nao_conhecem_desafio.py`). Quem a usa é o job
(`job/gerador_gamao.py`) e o script de medição; ela só pede ao motor.

═══════════════════════════════════════════════════════════════════════════
POR QUE O DESAFIO DO GAMÃO É CALIBRADO, E NÃO PROVADO
═══════════════════════════════════════════════════════════════════════════

Nos outros jogos o job PROVA que o desafio tem solução (um caminho que cumpre).
No gamão os dados mudam tudo: uma meta impossível com uma sequência de roladas é
trivial com outra. Então o desafio é **medido**, e medido na sequência de dados
que vai ao ar, porque ela é fixa para todos e em toda tentativa.

⚠️ **O critério é o da §8zzzz105 (09/12/2026), e não mais o da T051.** A T051
media cada proposta em 20 sequências DIFERENTES, com as faixas por personagem, e
nada calibrava: na média, o dado pesa mais que a habilidade, e os três acertam
quase o mesmo. O dono decidiu escolher a SEQUÊNCIA em que jogar bem faz
diferença:

    o Tex cumpre   ·   a Cacau, repetindo a mesma sequência 20 vezes, acerta até 35%

A Pita repete a sequência publicada para a régua, e a taxa dela é registrada sem
ser exigida. O contrato não mudou (o motor valida o bloco `desafio`): a faixa da
Cacau é o teto dela, a do Tex quer dizer "cumpre", e `sequencias` (20) é o número
de repetições.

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
3. [medir_sequencia]: numa sequência de dados, o Tex uma vez (ele não tem acaso no
   contrato: cumpre sempre ou nunca) e, se ele cumpriu, a Cacau repetindo a mesma
   sequência, variando só as escolhas dela. A pessoa simulada joga pela busca
   dirigida à meta, e o adversário do dia joga para vencer.
4. [buscar_sequencia] testa as sequências candidatas (sorteadas pela semente da
   receita) até a 1ª boa ([e_boa]). Sem nenhuma, [ajustar]: o Tex quase nunca
   cumpre é difícil demais (desce P ou sobe J); o Tex cumpre e a Cacau também é
   fácil demais (sobe P ou desce J). Depois do máximo de ajustes, descarta.
5. [calibrar] publica a sequência boa: a Pita a repete para a régua, e a partida
   do Tex nela é o GABARITO (RF-GAM-222).

⚠️ Nada aqui grava no banco nem conhece o job: é a camada de motores. Quem chama
(as receitas, T052) grava o [Calibrado] e trata o [Descarte].
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field, replace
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
    #: A mesma posição no padrão internacional, o GNU Backgammon ID, com a vez da
    #: pessoa e os dados ainda por rolar (`data-model.md` §3.4, retificação da
    #: T003). Quem o escreve é o motor (`padrao`), em [gerar_posicao]; `None` só
    #: nas posições montadas à mão pelos testes.
    gnubg_id: str | None = None

    def js_posicao_inicial(self) -> dict[str, Any]:
        """A posição publicada (`contracts/desafio-gamao.md` §1)."""
        # O texto vai na chave `fen`, a que a API serve no `tabuleiro` (T911).
        posicao: dict[str, Any] = {"jogo": "gamao", "fen": self.texto}
        if self.gnubg_id is not None:
            posicao["gnubg_id"] = self.gnubg_id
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
                # O GNU Backgammon ID da posição, pelo motor (sem dados: a
                # pessoa ainda vai rolar). `replace` copia o objeto congelado
                # com o campo novo.
                gnubg_id = motor.padrao(modalidade=modalidade, posicao=achada.texto)["gnubg_id"]
                return replace(achada, gnubg_id=gnubg_id)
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


#: Quantas sequências candidatas a busca testa por proposta (as MESMAS em todos os
#: ajustes). Na medição de 09/12/2026, de 4% a 21% das sequências eram boas nos
#: objetivos bons; com 60, a chance de não haver nenhuma numa proposta dessas é
#: pequena, e o custo é de segundos (o Tex uma vez em cada; a Cacau 20 vezes só
#: onde o Tex cumpre).
SEQUENCIAS_CANDIDATAS = 60

#: Abaixo desta fração (em milésimos) de sequências em que o Tex cumpre, a
#: proposta sem sequência boa é "difícil demais" (o ajuste a facilita); acima,
#: "fácil demais" (o Tex cumpre, mas a Cacau também, e o ajuste a endurece).
TEX_RARO_MILESIMOS = 250


@dataclass(frozen=True)
class MedicaoDaSequencia:
    """Uma sequência de dados medida (§8zzzz105): o Tex uma vez e, se ele
    cumpriu, a Cacau (e, na publicada, a Pita) repetindo a MESMA sequência.

    ⚠️ Por que o Tex joga uma vez só: o contrato não lhe dá acaso nenhum (erro e
    cegueira zero), e com os dados e o adversário fixos ele cumpre sempre ou
    nunca. As repetições dos outros variam só a semente das escolhas deles
    (`semente_das_escolhas` de [jogar_tentativa]), como uma pessoa que repete o
    desafio e erra de jeitos diferentes.
    """

    semente: int
    tex: Tentativa
    #: Por personagem (a Cacau, e a Pita na publicada), as repetições. Vazio
    #: quando o Tex não cumpriu: aí não há o que comparar.
    repeticoes: dict[str, tuple[Tentativa, ...]]

    def taxa_milesimos(self, personagem: str) -> int:
        """A taxa de acerto em milésimos (7 de 20 = 350). A do Tex é 1000 ou 0."""
        if personagem not in self.repeticoes:
            return 1000 if self.tex.cumpriu else 0
        tentativas = self.repeticoes[personagem]
        return sum(1 for t in tentativas if t.cumpriu) * 1000 // len(tentativas)


def sementes_da_medicao(semente_da_receita: int, quantas: int) -> tuple[int, ...]:
    """As [quantas] sementes de dados candidatas, sorteadas pela semente da
    receita (as MESMAS em todos os ajustes). Na faixa de 1 a 2³¹ - 1, que cabe
    no `CHECK` da semente do desafio e na fórmula da vez."""
    sorteio = random.Random(semente_da_receita)
    sementes: list[int] = []
    while len(sementes) < quantas:
        s = sorteio.randrange(1, 2**31)
        if s not in sementes:
            sementes.append(s)
    return tuple(sementes)


def semente_das_repeticoes(semente_dos_dados: int, repeticao: int) -> int:
    """A semente das escolhas da [repeticao]-ésima repetição numa sequência:
    diferente da dos dados e entre si, dentro dos 31 bits da fórmula da vez, e
    a mesma a cada chamada (a calibração é reproduzível)."""
    return (semente_dos_dados * 7919 + (repeticao + 1) * 104729) & 0x7FFFFFFF


def medir_sequencia(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    *,
    modalidade: str,
    adversario: NivelDeMotor,
    semente: int,
    repeticoes: int,
    personagens: Sequence[NivelDeMotor] = (NivelDeMotor.CACAU,),
) -> MedicaoDaSequencia:
    """O Tex uma vez na sequência [semente]; se ele cumpriu, cada um dos
    [personagens] [repeticoes] vezes na mesma sequência."""
    tex = jogar_tentativa(
        motor, posicao, proposta, modalidade=modalidade, pessoa=NivelDeMotor.TEX,
        adversario=adversario, semente=semente,
    )
    if not tex.cumpriu:
        return MedicaoDaSequencia(semente, tex, {})
    medidas = {
        contrato_gamao.parametros_do_nivel(modalidade, nivel).personagem: tuple(
            jogar_tentativa(
                motor, posicao, proposta, modalidade=modalidade, pessoa=nivel, adversario=adversario,
                semente=semente, semente_das_escolhas=semente_das_repeticoes(semente, r),
            )
            for r in range(repeticoes)
        )
        for nivel in personagens
    }
    return MedicaoDaSequencia(semente, tex, medidas)


# ═══════════════════════════════════════════════════════════════════════════
# 4. A sequência boa, e o ajuste quando não há
# ═══════════════════════════════════════════════════════════════════════════


def e_boa(medicao: MedicaoDaSequencia, faixas: dict[str, Sequence[int]]) -> bool:
    """A sequência serve ao desafio (§8zzzz105)? O Tex cumpre (a faixa dele no
    contrato, 850 a 1000, só aceita o 1000) e a taxa da Cacau cabe na faixa dela
    (0 a 350). A Pita não entra: a taxa dela é registrada, sem ser exigida."""
    tex, cacau = faixas["tex"], faixas["cacau"]
    if not tex[0] <= medicao.taxa_milesimos("tex") <= tex[1]:
        return False
    return cacau[0] <= medicao.taxa_milesimos("cacau") <= cacau[1]


@dataclass(frozen=True)
class Busca:
    """O que a busca numa proposta achou: a sequência boa (ou `None`) e, para o
    ajuste e o log, quantas foram testadas e em quantas o Tex cumpriu."""

    boa: MedicaoDaSequencia | None
    testadas: int
    tex_cumpriu: int

    def veredito(self) -> str:
        """[CALIBRADO], ou para onde ajustar: o Tex quase nunca cumpre é
        [DIFICIL_DEMAIS]; o Tex cumpre e a Cacau também é [FACIL_DEMAIS]."""
        if self.boa is not None:
            return CALIBRADO
        if self.tex_cumpriu * 1000 < TEX_RARO_MILESIMOS * self.testadas:
            return DIFICIL_DEMAIS
        return FACIL_DEMAIS


def buscar_sequencia(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    *,
    modalidade: str,
    adversario: NivelDeMotor,
    sementes: Sequence[int],
    repeticoes: int,
    faixas: dict[str, Sequence[int]],
) -> Busca:
    """As [sementes] na ordem, até a 1ª sequência boa. A ordem vem do sorteio
    pela semente da receita, e por isso a publicada é reproduzível."""
    tex_cumpriu = 0
    for testadas, s in enumerate(sementes, start=1):
        medicao = medir_sequencia(
            motor, posicao, proposta, modalidade=modalidade, adversario=adversario,
            semente=s, repeticoes=repeticoes,
        )
        tex_cumpriu += medicao.tex.cumpriu
        if e_boa(medicao, faixas):
            return Busca(medicao, testadas, tex_cumpriu)
    return Busca(None, len(sementes), tex_cumpriu)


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
    """Um desafio pronto para gravar: a posição, a proposta, a sequência
    publicada com as taxas medidas nela, e o gabarito."""

    posicao: PosicaoDoDesafio
    proposta: Proposta
    adversario: NivelDeMotor
    #: A sequência publicada, com a Cacau e a Pita repetindo-a (a régua).
    medicao: MedicaoDaSequencia
    #: A semente dos dados do dia (a coluna `nu_semente`).
    nu_semente: int
    #: A partida do Tex na sequência publicada: os lances dos dois lados.
    gabarito: tuple[str, ...]
    #: Quantas jogadas da pessoa o gabarito usou (`nu_lances_solucao`).
    jogadas_do_gabarito: int
    #: Quantas repetições cada taxa tem (o `nu_execucoes` da régua).
    execucoes: int
    #: As propostas medidas, na ordem, com o veredito de cada uma.
    historico: tuple[tuple[Proposta, str], ...] = field(default=())

    def taxas_milesimos(self) -> dict[str, int]:
        """As três taxas da régua, na sequência publicada (a do Tex é 1000)."""
        return {p: self.medicao.taxa_milesimos(p) for p in ("cacau", "pita", "tex")}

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
    """A posição que não calibrou, e o porquê (vai ao log do job)."""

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
    candidatas: int = SEQUENCIAS_CANDIDATAS,
) -> Calibrado | Descarte:
    """Do [posicao] ao desafio calibrado, ou ao descarte (§8zzzz105).

    Args:
        adversario: o personagem do dia, que joga para vencer. ⚠️ Nunca o Magno
            (o contrato não o tem, e o jogador recusa antes de pedir).
        semente_da_receita: sorteia as sequências candidatas e a ordem delas; a
            mesma semente dá o mesmo desafio.
        regras: o bloco `desafio` do contrato (as faixas, as 20 repetições, J e
            o máximo de ajustes); os testes passam um com menos repetições.
        candidatas: quantas sequências a busca testa por proposta.
    """
    regras = regras or contrato_gamao.regras_do_desafio()
    faixas = regras["faixas_milesimos"]
    # O campo `sequencias` do contrato é, desde 09/12/2026, o número de
    # repetições de cada personagem na mesma sequência (o `nu_execucoes`).
    repeticoes = regras["sequencias"]
    sementes = sementes_da_medicao(semente_da_receita, candidatas)
    meio_de_j = (regras["j_minimo"] + regras["j_maximo"]) // 2
    proposta = Proposta(posicao.p_inicial, meio_de_j)
    tentadas: set[Proposta] = set()
    historico: list[tuple[Proposta, str]] = []

    # A 1ª busca e um ajuste por volta, até o máximo de ajustes do contrato.
    for _ in range(regras["maximo_de_ajustes"] + 1):
        tentadas.add(proposta)
        busca = buscar_sequencia(
            motor, posicao, proposta, modalidade=modalidade, adversario=adversario,
            sementes=sementes, repeticoes=repeticoes, faixas=faixas,
        )
        veredito = busca.veredito()
        historico.append((proposta, veredito))
        if busca.boa is not None:
            return _publicar(
                motor, posicao, proposta, adversario, busca.boa, repeticoes, tuple(historico), modalidade
            )
        proxima = ajustar(proposta, veredito, posicao, regras, tentadas)
        if proxima is None:
            return Descarte(posicao, f"{veredito} sem ajuste possível", tuple(historico))
        proposta = proxima
    return Descarte(posicao, "passou do máximo de ajustes do contrato", tuple(historico))


def _publicar(
    motor: JogadorGamao,
    posicao: PosicaoDoDesafio,
    proposta: Proposta,
    adversario: NivelDeMotor,
    boa: MedicaoDaSequencia,
    repeticoes: int,
    historico: tuple[tuple[Proposta, str], ...],
    modalidade: str,
) -> Calibrado:
    """A sequência boa vira o desafio: a Pita a repete para a régua (registrada,
    sem ser exigida), e a partida do Tex nela é o gabarito."""
    completa = medir_sequencia(
        motor, posicao, proposta, modalidade=modalidade, adversario=adversario,
        semente=boa.semente, repeticoes=repeticoes,
        personagens=(NivelDeMotor.CACAU, NivelDeMotor.PITA),
    )
    return Calibrado(
        posicao=posicao,
        proposta=proposta,
        adversario=adversario,
        medicao=completa,
        nu_semente=boa.semente,
        gabarito=boa.tex.lances,
        jogadas_do_gabarito=boa.tex.vezes_da_pessoa,
        execucoes=repeticoes,
        historico=historico,
    )
