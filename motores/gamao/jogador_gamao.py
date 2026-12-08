"""O JOGADOR do gamão: o motor Rust do aparelho, compilado (spec 014, T045;
research.md R-17; `contracts/motor-gamao.md`).

═══════════════════════════════════════════════════════════════════════════
POR QUE O SERVIDOR NÃO TEM GAMÃO EM PYTHON
═══════════════════════════════════════════════════════════════════════════

O gabarito de um desafio de gamão é uma partida do Tex com os dados do dia, e a
calibração joga 60 partidas de Cacau, Pita e Tex contra o adversário do dia. A
pessoa tem de poder seguir o gabarito no aparelho vez a vez, e a calibração tem
de medir o adversário que ela enfrenta. Por isso toda pergunta (os dados de uma
rolada, as jogadas legais, por que um movimento não vale, a jogada da CPU, a
escrita padrão da vez) vai ao executável `servidor_de_jogadas_gamao`, compilado
do MESMO crate que o app embarca, como no xadrez. Não há árbitro em Python (D-03).

═══════════════════════════════════════════════════════════════════════════
AS TRÊS TRAVAS DA ABERTURA
═══════════════════════════════════════════════════════════════════════════

1. **O protocolo e o carimbo dos fontes**: o `ProcessoDart` confere a versão do
   protocolo e compara o `resumo_do_motor` que o executável anuncia (gravado pela
   `CARIMBO_MOTOR_GAMAO` de `scripts/compilar_motor_gamao.py`) com o resumo do crate
   do ESPELHO pelos `PADROES_RUST`, os mesmos do xadrez. Divergiu, ou veio
   `"sem_carimbo"` (um `cargo build` à mão): `MotorDartDivergente`.
2. **O contrato**: o executável recebe o contrato por `--contrato` e anuncia o
   SHA-256 dos bytes que leu; aqui ele é comparado com o do contrato pedido.
3. **A versão**: o executável anuncia a versão do crate, que tem de ser a do
   `Cargo.toml` espelhado (a mensagem diz "recompile" em vez de dois resumos).

═══════════════════════════════════════════════════════════════════════════
O PEDIDO
═══════════════════════════════════════════════════════════════════════════

A posição vai como o texto canônico do motor (`-2,0,...,2/0,0/0,0/1`, R-03), o
movimento como `13-8`, `m-20`, `3-f`, e os dados como `[d1, d2]`. Quem chama diz o
NÍVEL (`NivelDeMotor`), e o executável lê os números do contrato que recebeu.
⚠️ O executável põe o contrato em cada pedido sozinho; um pedido que já o traga é
recusado (`pedido_invalido`), e por isso nenhum método daqui o manda.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Mapping, Sequence

from motores.gamao import contrato_gamao
from motores.nucleo import recursos_por_thread
from motores.nucleo.papeis import NivelDeMotor
from motores.nucleo.processo_dart import (
    PADROES_RUST,
    MotorDartDivergente,
    MotorDartIndisponivel,
    ProcessoDart,
    caminho_do_executavel as _caminho_do_executavel,
    resumo_dos_fontes as _resumo_dos_fontes,
)

__all__ = [
    "JogadorGamao",
    "MotorDartDivergente",
    "MotorDartIndisponivel",
    "MotorGamaoRecusou",
    "caminho_do_executavel",
    "jogador_compartilhado",
    "resumo_dos_fontes",
]

RAIZ = Path(__file__).resolve().parents[2]

#: O crate do gamão espelhado do laboratório: a REFERÊNCIA contra a qual o
#: carimbo do executável é conferido.
FONTES_DO_MOTOR = RAIZ / "espelho_laboratorio" / "jogos" / "jogo_gamao" / "motor_rust"

#: Onde `scripts/compilar_motor_gamao.py` põe a compilação (fora do Git, em
#: `build/`). O executável fica em `release/` dentro dela.
PASTA_DA_COMPILACAO = RAIZ / "build" / "motor_gamao"

#: O nome do executável, sem extensão (o `.exe` entra sozinho no Windows).
NOME_DO_BINARIO = "servidor_de_jogadas_gamao"

#: A variável de ambiente que aponta o executável (a imagem do job a define, T909).
VARIAVEL_DO_EXECUTAVEL = "MOTOR_GAMAO"

#: A versão do protocolo que este módulo fala. Tem de bater com
#: `VERSAO_DO_PROTOCOLO` em `src/bin/servidor_de_jogadas_gamao.rs`.
VERSAO_DO_PROTOCOLO = 1

#: O que dizer a quem tem um executável ausente ou divergente.
RECEITA_DE_CONSERTO = (
    "Espelhe o laboratório e compile o executável com o carimbo:\n"
    "  .venv\\Scripts\\python scripts\\espelhar_laboratorio.py\n"
    "  .venv\\Scripts\\python scripts\\compilar_motor_gamao.py"
)


class MotorGamaoRecusou(ValueError):
    """O executável respondeu `{"ok": false}`: o pedido não vale naquela posição.

    Carrega o **código** do erro (`movimento_ilegal_na_lista`, `partida_terminada`,
    `nivel_desconhecido`, `movimento_aceito`...): quem chama decide pelo código, e
    não pelo texto.
    """

    def __init__(self, codigo: str, detalhe: str) -> None:
        super().__init__(f"o motor do gamão recusou: {codigo} ({detalhe})")
        self.codigo = codigo
        self.detalhe = detalhe


def resumo_dos_fontes(pasta: Path = FONTES_DO_MOTOR) -> str:
    """O resumo do crate do gamão (a conta é a de `processo_dart`, sem mudança)."""
    return _resumo_dos_fontes(pasta, PADROES_RUST)


def caminho_do_executavel() -> Path:
    """Onde está o executável: a variável `MOTOR_GAMAO` ou a compilação local.

    Raises:
        MotorDartIndisponivel: com a receita de como compilar.
    """
    return _caminho_do_executavel(
        variavel_de_ambiente=VARIAVEL_DO_EXECUTAVEL,
        nome_do_binario=NOME_DO_BINARIO,
        vizinho=PASTA_DA_COMPILACAO / "release",
        receita=RECEITA_DE_CONSERTO,
    )


class JogadorGamao(ProcessoDart):
    """Um processo do executável do gamão, vivo, respondendo a pedidos.

    Use como contexto, para o processo ser encerrado mesmo se algo estourar::

        with JogadorGamao() as motor:
            dados = motor.rolar(modalidade=m, semente=7, numero=0)

    Args:
        caminho: o executável; sem ele, `caminho_do_executavel()`.
        fontes: o crate de referência. ⚠️ Só os testes o trocam (é como se prova
            que o carimbo divergente é recusado).
        contrato: o contrato que o executável recebe. ⚠️ Só a sonda o troca
            (`test_sonda_gamao.py`): é a mesma porta para a modalidade de mentira.
    """

    def __init__(
        self,
        caminho: Path | None = None,
        fontes: Path = FONTES_DO_MOTOR,
        contrato: Path = contrato_gamao.CAMINHO_DO_CONTRATO,
    ) -> None:
        super().__init__(
            caminho=caminho or caminho_do_executavel(),
            fontes=fontes,
            versao_do_protocolo=VERSAO_DO_PROTOCOLO,
            receita_de_conserto=RECEITA_DE_CONSERTO,
            argumentos=("--contrato", str(contrato)),
            padroes_dos_fontes=PADROES_RUST,
        )
        problemas = []
        if self.abertura.get("jogo") != "gamao":
            problemas.append(f"o executável diz ser do jogo {self.abertura.get('jogo')!r}")
        esperado = contrato_gamao.sha256_do_contrato(contrato)
        recebido = self.abertura.get("sha256_do_contrato")
        if recebido != esperado:
            problemas.append(
                "o executável leu outro contrato que o pedido "
                f"(esperado {esperado[:16]}, recebido {str(recebido)[:16]})"
            )
        versao = contrato_gamao.versao_do_crate()
        if self.abertura.get("versao") != versao:
            problemas.append(
                f"o executável é da versão {self.abertura.get('versao')!r}, e o crate "
                f"espelhado é a {versao!r}"
            )
        if problemas:
            # Encerrar antes de recusar: senão o processo ficaria órfão.
            self.encerrar()
            raise MotorDartDivergente("; ".join(problemas) + ".\n" + RECEITA_DE_CONSERTO)
        self._contrato = contrato

    # ── O pedido ───────────────────────────────────────────────────────────

    def pedir_ok(self, operacao: str, modalidade: str, **campos: Any) -> dict[str, Any]:
        """Manda um pedido no formato do contrato §2 e devolve a resposta `ok`.

        Os `None` dos campos opcionais são tirados antes de pedir: o motor lê a
        AUSÊNCIA de um campo (a recusa sem destino, a jogada sem dados), e um
        `null` seria outra coisa.

        Raises:
            MotorGamaoRecusou: a resposta veio `{"ok": false}`, com o código.
        """
        pedido = {"operacao": operacao, "modalidade": modalidade}
        pedido.update({k: v for k, v in campos.items() if v is not None})
        resposta = self.pedir(pedido)
        if resposta.get("ok") is not True:
            raise MotorGamaoRecusou(str(resposta.get("erro")), str(resposta.get("detalhe", "")))
        return resposta

    # ── As operações (`contracts/motor-gamao.md` §2.1 a §2.11) ──────────────

    def rolar(self, *, modalidade: str, semente: int, numero: int) -> list[int]:
        """Os dois dados da rolada [numero] da partida de semente [semente] (§2.1)."""
        return list(self.pedir_ok("rolar", modalidade, semente=semente, numero=numero)["dados"])

    def rolar_abertura(self, *, modalidade: str, semente: int) -> dict[str, Any]:
        """As roladas de abertura do "Sorte", quem começa e com que dados (§2.2).

        ⚠️ Chama-se `rolar_abertura`, e não `abertura` como a operação: o
        `ProcessoDart` já guarda em `self.abertura` a linha de apresentação do
        executável, que as três travas leem. Um método com esse nome a esconderia.
        """
        return self.pedir_ok("abertura", modalidade, semente=semente)

    def movimentos(
        self, *, modalidade: str, posicao: str, dados: Sequence[int], feitos: Sequence[str] = ()
    ) -> dict[str, Any]:
        """Os destinos da vez em andamento, o "Pronto" e se a vez tem escolha (§2.3)."""
        return self.pedir_ok("movimentos", modalidade, posicao=posicao, dados=list(dados), feitos=list(feitos))

    def aplicar(
        self,
        *,
        modalidade: str,
        posicao: str,
        movimentos: Sequence[str],
        marcadas: Sequence[str] | None = None,
    ) -> dict[str, Any]:
        """A posição depois da vez, os fatos e as pedras marcadas (§2.4).

        Args:
            marcadas: os lugares das pedras marcadas do `gamao_escapar`, ANTES da
                vez; a resposta os traz DEPOIS, seguidos pelo motor.
        """
        return self.pedir_ok(
            "aplicar",
            modalidade,
            posicao=posicao,
            movimentos=list(movimentos),
            marcadas=None if marcadas is None else list(marcadas),
        )

    def recusa(
        self,
        *,
        modalidade: str,
        posicao: str,
        dados: Sequence[int],
        feitos: Sequence[str],
        de: str,
        para: str | None = None,
        quem: int | None = None,
    ) -> dict[str, Any]:
        """Por que o gesto não vale: o código da regra e os dois lugares no
        vocabulário padrão (`regra`, `de_padrao`, `para_padrao`; §2.5).

        Raises:
            MotorGamaoRecusou: `movimento_aceito` (o gesto vale), `pedido_invalido`.
        """
        return self.pedir_ok(
            "recusa", modalidade, posicao=posicao, dados=list(dados), feitos=list(feitos), de=de, para=para, quem=quem
        )

    def estado(self, *, modalidade: str, posicao: str) -> dict[str, Any]:
        """A corrida, o "bem atrás", a reta final e o fim (§2.6)."""
        return self.pedir_ok("estado", modalidade, posicao=posicao)

    def jogadas(self, *, modalidade: str, posicao: str, dados: Sequence[int]) -> list[dict[str, Any]]:
        """As jogadas completas, uma por posição final distinta (§2.7)."""
        return list(self.pedir_ok("jogadas", modalidade, posicao=posicao, dados=list(dados))["jogadas"])

    def contar(self, *, modalidade: str, posicao: str, dados: Sequence[int]) -> int:
        """Quantas posições finais distintas a vez tem (§2.7)."""
        return int(self.pedir_ok("contar", modalidade, posicao=posicao, dados=list(dados))["total"])

    def buscar(
        self,
        *,
        modalidade: str,
        posicao: str,
        dados: Sequence[int],
        nivel: NivelDeMotor,
        semente: int,
        meta: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """A jogada do personagem do [nivel], e COMO ele a decidiu (§2.8).

        Args:
            semente: a DA VEZ (a fórmula do contrato), nunca a da partida: o
                executável recusa a da partida, porque com ela a CPU calcularia os
                dados que ainda vão sair (§3).
            meta: no desafio, a meta do lado da pessoa (a busca dirigida, §2.10).

        Raises:
            contrato_gamao.ContratoGamaoInvalido: o contrato não tem o nível (o
                Magno nunca tem). Confere-se ANTES de pedir, para o job nunca gravar
                um desafio contra um personagem que o gamão não tem.
            MotorGamaoRecusou: `partida_terminada`, `pedido_invalido`...
        """
        personagem = contrato_gamao.parametros_do_nivel(modalidade, nivel, self._contrato).personagem
        return self.pedir_ok(
            "buscar",
            modalidade,
            posicao=posicao,
            dados=list(dados),
            nivel=personagem,
            semente=semente,
            meta=None if meta is None else dict(meta),
        )

    def jogada_ideal(
        self, *, modalidade: str, posicao: str, dados: Sequence[int], meta: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """A jogada do Tex sem ruído: o poder "jogada ideal" e, com a meta, a dica
        do desafio com a pista (§2.9)."""
        return self.pedir_ok(
            "jogada_ideal", modalidade, posicao=posicao, dados=list(dados), meta=None if meta is None else dict(meta)
        )

    def jogada_automatica(
        self, *, modalidade: str, posicao: str, dados: Sequence[int], semente: int, feitos: Sequence[str] = ()
    ) -> list[str]:
        """Os movimentos que faltam quando o relógio acaba, sorteados pela semente
        da vez entre as jogadas completas que continuam os feitos (§2.9)."""
        resposta = self.pedir_ok(
            "jogada_automatica", modalidade, posicao=posicao, dados=list(dados), semente=semente, feitos=list(feitos)
        )
        return list(resposta["movimentos"])

    def padrao(
        self,
        *,
        modalidade: str,
        posicao: str,
        dados: Sequence[int] | None = None,
        movimentos: Sequence[str] | None = None,
    ) -> dict[str, str]:
        """A escrita padrão internacional da situação e da jogada (§2.11): o GNU
        Backgammon ID (`gnubg_id`) e a jogada `8/5* 6/5` (`jogada`), que o log e o
        banco guardam ao lado da nossa escrita (`data-model.md` §2.0)."""
        resposta = self.pedir_ok(
            "padrao",
            modalidade,
            posicao=posicao,
            dados=None if dados is None else list(dados),
            movimentos=None if movimentos is None else list(movimentos),
        )
        return {"gnubg_id": str(resposta["gnubg_id"]), "jogada": str(resposta["jogada"])}


# ⛔ UM MOTOR POR THREAD, e não um por processo: duas threads dividindo o mesmo
# `stdin`/`stdout` receberiam as respostas trocadas, sem erro nenhum. A limpeza
# das threads mortas é a de `recursos_por_thread`, a mesma dos outros motores.
_por_thread = threading.local()


def jogador_compartilhado() -> JogadorGamao:
    """O executável do gamão **desta thread**, subindo-o na primeira vez."""
    meu = getattr(_por_thread, "jogador", None)
    if meu is not None and not meu.morreu:
        return meu
    recursos_por_thread.liberar_de_threads_mortas()
    meu = JogadorGamao()
    _por_thread.jogador = meu
    recursos_por_thread.registrar(meu)
    return meu
