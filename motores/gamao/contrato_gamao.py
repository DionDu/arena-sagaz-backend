"""O CONTRATO do gamão, lido do espelho do laboratório (spec 014, T045; research.md
R-18 e R-19; `contracts/motor-gamao.md` §4).

═══════════════════════════════════════════════════════════════════════════
O QUE É, E DE ONDE VEM
═══════════════════════════════════════════════════════════════════════════

O `contrato_gamao.json` declara UMA vez o que cada modalidade é (a posição
inicial, o tamanho da reta final) e o que cada personagem faz (a profundidade da
busca, as candidatas, a margem e as chances de erro e de cegueira), mais as regras
da calibração do desafio (as 20 sequências de dados e as faixas de acerto). A fonte
é o laboratório (`ia/jogos/jogo_gamao/contrato/`); o app tem uma cópia byte a byte,
e o backend lê a do ESPELHO (`scripts/espelhar_laboratorio.py`), a mesma que o
executável do servidor recebe por `--contrato`.

⚠️ **Os números não são lidos para jogar**: quem joga é o executável, que lê o
contrato sozinho. Este módulo os expõe para o job escolher o adversário do dia
(só os níveis que o contrato declara) e para a calibração ler as faixas.

═══════════════════════════════════════════════════════════════════════════
⛔ O ÚNICO ARQUIVO PYTHON COM O NOME DA MODALIDADE (R-19)
═══════════════════════════════════════════════════════════════════════════

A modalidade é DADO, e não código: o resto do backend pergunta a este módulo
quais modalidades existem e nunca escreve o nome de uma delas. É o que deixa uma
variante nova entrar só pelo contrato. O cadeado `test_contrato_gamao.py` varre
`motores/gamao/` e os arquivos do gamão em `job/` e reprova o literal fora daqui;
a sonda (`test_sonda_gamao.py`) joga uma modalidade de mentira pelo mesmo caminho.

⚠️ **O Magno não é nível do gamão** (R-18): o contrato declara Cacau, Pita e Tex, e
pedir o Magno levanta `ContratoGamaoInvalido` ANTES de chegar ao executável (que,
de todo modo, responde `nivel_desconhecido`).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from motores.nucleo.papeis import NivelDeMotor

# `parents[2]` sobe de `motores/gamao/este_arquivo.py` para a raiz do backend.
RAIZ_BACKEND = Path(__file__).resolve().parents[2]
ESPELHO = RAIZ_BACKEND / "espelho_laboratorio"

#: O contrato espelhado: o que o executável recebe por `--contrato`.
CAMINHO_DO_CONTRATO = ESPELHO / "jogos" / "jogo_gamao" / "contrato" / "contrato_gamao.json"

#: O `Cargo.toml` espelhado, de onde sai a versão do motor.
CAMINHO_DO_CARGO = ESPELHO / "jogos" / "jogo_gamao" / "motor_rust" / "Cargo.toml"
#: O manifesto do espelho, com o SHA-256 de cada arquivo (o mesmo dos outros jogos).
CAMINHO_DO_MANIFESTO = ESPELHO / "MANIFESTO_HASHES.json"
#: Os arquivos do espelho que, mudando, mudam o desafio que o job gera (o crate
#: e o contrato): é deles que sai o carimbo do desafio
#: ([versao_do_motor_no_espelho]), com o prefixo da pasta do jogo, como no xadrez.
PREFIXO_DO_MOTOR = "jogos/jogo_gamao/"

#: A modalidade de hoje. ⛔ O ÚNICO literal dela no Python do backend (ver o
#: cabeçalho): quem precisa do nome importa esta constante, ou, melhor ainda,
#: pergunta `modalidades_declaradas()`.
MODALIDADE_TRADICIONAL = "tradicional"

#: Os campos de cada nível no contrato, todos obrigatórios.
CAMPOS_DO_NIVEL = (
    "profundidade",
    "candidatas",
    "margem",
    "chance_do_erro_milesimos",
    "chance_da_cegueira_milesimos",
    "relogio_s",
)


class ModalidadeDesconhecida(KeyError):
    """Pediu-se uma modalidade que o contrato não declara."""


class ContratoGamaoInvalido(ValueError):
    """O contrato não tem o que se pediu (um nível que não existe, o Magno, um
    campo que falta). É erro de quem pediu ou do contrato, nunca do dado."""


@dataclass(frozen=True)
class ParametrosDoNivelGamao:
    """Os números de um personagem numa modalidade, como o contrato os declara.

    `frozen=True` deixa o objeto imutável: ninguém "ajusta um número" no caminho
    entre o contrato e quem o lê.
    """

    personagem: str
    """O nome no contrato (`cacau`, `pita`, `tex`): é o `nivel` do pedido."""
    profundidade: int
    """Quantas vezes à frente a busca olha (1 ou 2)."""
    candidatas: int
    """Quantas jogadas a 2ª vez reavalia (0 = todas na profundidade 1)."""
    margem: int
    """A distância da melhor nota dentro da qual o erro sorteia."""
    chance_do_erro_milesimos: int
    """A chance, em milésimos, de a jogada ser sorteada entre as plausíveis."""
    chance_da_cegueira_milesimos: int
    """A chance, em milésimos, de não ver uma pedra sozinha."""
    relogio_s: int | None
    """O relógio da vez, em segundos; `None` = sem relógio."""


def _bytes_do_contrato(caminho: Path = CAMINHO_DO_CONTRATO) -> bytes:
    """Os bytes do contrato espelhado, ou um erro que diz como consertar."""
    if not caminho.is_file():
        raise ContratoGamaoInvalido(
            f"falta o contrato do gamão em {caminho}. Rode:\n"
            "  .venv\\Scripts\\python scripts\\espelhar_laboratorio.py"
        )
    return caminho.read_bytes()


@lru_cache(maxsize=4)
def carregar_contrato(caminho: Path = CAMINHO_DO_CONTRATO) -> dict:
    """O contrato lido, guardado depois da 1ª leitura (`lru_cache`: a mesma
    resposta para o mesmo caminho, sem reler o disco).

    ⚠️ Quem mexe no dicionário devolvido mexe no de todos: trate-o como só
    leitura (os testes nunca o alteram)."""
    return json.loads(_bytes_do_contrato(caminho).decode("utf-8"))


def sha256_do_contrato(caminho: Path = CAMINHO_DO_CONTRATO) -> str:
    """O SHA-256 dos BYTES do contrato: o que o executável anuncia na abertura
    (`sha256_do_contrato`), e que o jogador compara."""
    return hashlib.sha256(_bytes_do_contrato(caminho)).hexdigest()


def versao_do_contrato(caminho: Path = CAMINHO_DO_CONTRATO) -> str:
    """A versão do formato do contrato (`versao`), que o log grava."""
    return str(carregar_contrato(caminho)["versao"])


def modalidades_declaradas(caminho: Path = CAMINHO_DO_CONTRATO) -> tuple[str, ...]:
    """As modalidades do contrato, na ordem em que ele as declara."""
    return tuple(carregar_contrato(caminho)["por_modalidade"])


def _entrada(modalidade: str, caminho: Path = CAMINHO_DO_CONTRATO) -> dict:
    """O bloco da modalidade no contrato, ou `ModalidadeDesconhecida`."""
    por_modalidade = carregar_contrato(caminho)["por_modalidade"]
    if modalidade not in por_modalidade:
        raise ModalidadeDesconhecida(
            f"o contrato do gamão não declara a modalidade {modalidade!r} "
            f"(declara {', '.join(por_modalidade)})"
        )
    return por_modalidade[modalidade]


def posicao_inicial(modalidade: str, caminho: Path = CAMINHO_DO_CONTRATO) -> str:
    """A montagem inicial da modalidade, no texto canônico do motor (R-03)."""
    return str(_entrada(modalidade, caminho)["posicao_inicial"])


def tamanho_da_reta_final(modalidade: str, caminho: Path = CAMINHO_DO_CONTRATO) -> int:
    """Quantos triângulos tem a reta final da modalidade (6 no tradicional)."""
    return int(_entrada(modalidade, caminho)["tamanho_da_reta_final"])


def niveis_disponiveis(modalidade: str, caminho: Path = CAMINHO_DO_CONTRATO) -> tuple[NivelDeMotor, ...]:
    """Os degraus da escada que o contrato declara para a modalidade, do mais
    fraco ao mais forte. ⚠️ Nunca o Magno, que o gamão não tem (R-18), mesmo que um
    contrato o escrevesse: o job sorteia o adversário daqui."""
    declarados = _entrada(modalidade, caminho)["niveis"]
    # A ordem é a da ESCADA (`NivelDeMotor`), e não a do JSON: o "do mais fraco
    # ao mais forte" é o que o job e a calibração esperam.
    return tuple(n for n in NivelDeMotor if n.value in declarados and n is not NivelDeMotor.SAGAZ)


def parametros_do_nivel(
    modalidade: str, nivel: NivelDeMotor, caminho: Path = CAMINHO_DO_CONTRATO
) -> ParametrosDoNivelGamao:
    """Os números do personagem [nivel] na [modalidade].

    Raises:
        ContratoGamaoInvalido: o nível não existe no contrato (o Magno nunca
            existe), ou falta um campo dele.
    """
    if nivel not in niveis_disponiveis(modalidade, caminho):
        raise ContratoGamaoInvalido(
            f"o gamão não tem o nível {nivel.value!r} na modalidade {modalidade!r} "
            "(o Magno não joga gamão, R-18)"
        )
    bloco = _entrada(modalidade, caminho)["niveis"][nivel.value]
    faltam = [c for c in CAMPOS_DO_NIVEL if c not in bloco]
    if faltam:
        raise ContratoGamaoInvalido(f"o nível {nivel.value!r} do contrato não tem {', '.join(faltam)}")
    relogio = bloco["relogio_s"]
    return ParametrosDoNivelGamao(
        personagem=nivel.value,
        profundidade=int(bloco["profundidade"]),
        candidatas=int(bloco["candidatas"]),
        margem=int(bloco["margem"]),
        chance_do_erro_milesimos=int(bloco["chance_do_erro_milesimos"]),
        chance_da_cegueira_milesimos=int(bloco["chance_da_cegueira_milesimos"]),
        relogio_s=None if relogio is None else int(relogio),
    )


def regras_do_desafio(caminho: Path = CAMINHO_DO_CONTRATO) -> dict:
    """O bloco `desafio` do contrato: as sequências de dados de cada medição, as
    faixas de acerto de cada personagem (em milésimos), o J mínimo e máximo e o
    máximo de ajustes (research R-30). É a calibração (T051) quem o usa."""
    return dict(carregar_contrato(caminho)["desafio"])


def versao_do_crate(caminho: Path = CAMINHO_DO_CARGO) -> str:
    """A versão do `Cargo.toml` espelhado: a que o executável tem de anunciar.

    Lê a 1ª linha `version = "x.y.z"` do arquivo, que é a do `[package]` (as das
    dependências vêm depois, dentro de chaves).
    """
    texto = caminho.read_text(encoding="utf-8")
    # `^version` com `re.M`: a linha que COMEÇA com `version`, sem recuo.
    achado = re.search(r'^version\s*=\s*"([^"]+)"', texto, re.M)
    if achado is None:
        raise ContratoGamaoInvalido(f"o {caminho} não tem a versão do pacote")
    return achado.group(1)


def versao_do_motor() -> str:
    """A versão do motor no formato do log e do desafio: `rust_0.7.0`."""
    return f"rust_{versao_do_crate()}"


def arquivos_do_motor() -> tuple[dict[str, str], ...]:
    """Os arquivos do espelho que DEFINEM este motor, com o SHA-256 de cada um.

    Ordenada pelo caminho, como a do xadrez, para a dimensão
    `desafio.tb904_motor` tornar o carimbo decifrável com a MESMA lista de que
    ele saiu (`job/motor.py`, T908 da spec 014).
    """
    manifesto = json.loads(CAMINHO_DO_MANIFESTO.read_text(encoding="utf-8"))
    return tuple(
        {"caminho": item["caminho"], "sha256": item["sha256"]}
        for item in sorted(
            (item for item in manifesto["arquivos"] if item["caminho"].startswith(PREFIXO_DO_MOTOR)),
            key=lambda item: item["caminho"],
        )
    )


def versao_do_motor_no_espelho() -> str:
    """O carimbo do DESAFIO do gamão: `gamao-rust-<8 hex>` (T908 da spec 014).

    É o que o job grava em `desafio.tb001_desafio.co_versao_motor` e nas linhas
    da régua, com a conta do xadrez: os hashes dos [arquivos_do_motor]
    ordenados entre si, concatenados, e o SHA-256 disso.

    ⚠️ **Não é o [versao_do_motor]** (`rust_0.7.0`), e de propósito, como no
    xadrez: o `rust_X` é o que o APP grava no log (a versão do binário); o
    carimbo do desafio é o que torna a linha da `tb904_motor` decifrável sem o
    Git. Um crate mudado sem subir a versão continuaria `rust_0.7.0`; o resumo,
    não.
    """
    hashes = sorted(arquivo["sha256"] for arquivo in arquivos_do_motor())
    digesto = hashlib.sha256("".join(hashes).encode("ascii")).hexdigest()
    return f"gamao-rust-{digesto[:8]}"
