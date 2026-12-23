"""A validação do uso do tutorial, sem banco e sem HTTP (T053 da spec 015).

Três perguntas:

1. as cinco linhas que o dono leu e aprovou (`data-model.md` §1.3) passam?
2. cada regra do contrato (`uso-do-tutorial.md` §4) recusa o seu caso?
3. os tetos do modelo cabem nas colunas do `data-model.md` §1.1? É o que separa um
   `422`, que o app descarta, de um `500`, que ele reenvia para sempre.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, get_args

import pytest
from pydantic import ValidationError

from api.desafios.mascotes import PERSONAGENS
from api.sincronizacao.repositorio import _EXTENSOES_CONHECIDAS
from api.tutoriais import regras
from api.tutoriais.modelos import PedidoDeUsos, UsoDoTutorial
from tests.unitarios.modelo_do_uso_tutorial import (
    corpo_do_exemplo,
    larguras_do_documento,
    linhas_de_exemplo,
)

EXEMPLOS = linhas_de_exemplo()


def _corpo(**troca: Any) -> dict[str, Any]:
    """O exemplo C (convite aceito, concluído) com os campos de [troca] no lugar."""
    return {**corpo_do_exemplo(EXEMPLOS["C"]), **troca}


# ═══════════════════════════════════════════════════════════════════════════
# 1. O que passa
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("letra", sorted(EXEMPLOS))
def test_as_cinco_linhas_do_documento_passam_e_viram_as_colunas_dele(letra) -> None:
    """Ida e volta: a linha do documento vira o corpo do app, passa pelo modelo e
    sai com os mesmos valores, inclusive a conclusão, que o app não manda."""
    linha = EXEMPLOS[letra]
    colunas = UsoDoTutorial.model_validate(corpo_do_exemplo(linha)).colunas()

    esperado = {
        **linha,
        "dh_inicio": datetime.fromisoformat(linha["dh_inicio"]),
        "dh_fim": datetime.fromisoformat(linha["dh_fim"]),
    }
    # O aparelho e a pessoa vêm do pedido, e não do corpo.
    del esperado["id_aparelho"], esperado["id_usuario"]
    assert colunas == esperado


@pytest.mark.parametrize(
    "troca",
    [
        {"modo": None},
        {"resposta": None},
        {"offset": None},
        {"idioma": None},
        {"offset": -840},
        {"offset": 840},
        {"passos": 40, "passo_maximo": 40},
        {"passos": 1, "passo_maximo": 0, "tempos": {}},
        {"tempos": {"a" * 30: 3_600_000, "passo_2": 0}},
        {"variante": "a" * 30},
        {"versao_app": "1.8.0+23"},
        {"idioma": "en_GB"},
        {"versao_tutorial": 32_767},
        {"fim": _corpo()["inicio"]},
    ],
    ids=str,
)
def test_os_limites_passam(troca) -> None:
    """O valor NO limite passa: um `<` no lugar de um `<=` cairia aqui."""
    UsoDoTutorial.model_validate(_corpo(**troca))


def test_o_instante_vira_utc() -> None:
    uso = UsoDoTutorial.model_validate(
        _corpo(inicio="2027-01-13T20:15:02-03:00", fim="2027-01-13T23:15:49Z")
    )
    assert uso.inicio == datetime(2027, 1, 13, 23, 15, 2, tzinfo=timezone.utc)
    assert uso.inicio.utcoffset() == timedelta(0)


def test_a_conta_e_a_conclusao_no_corpo_nao_chegam_a_coluna_nenhuma() -> None:
    """RF-TUT-116: a pessoa vem da autenticação. Um corpo que tente dizê-la, ou
    dizer que concluiu, é lido sem esses campos."""
    uso = UsoDoTutorial.model_validate(
        _corpo(
            passo_maximo=2,
            conta="63385354-1e03-44bc-b2a3-82fdb8e34547",
            id_usuario="63385354-1e03-44bc-b2a3-82fdb8e34547",
            concluido=True,
            ic_concluido=True,
        )
    )
    colunas = uso.colunas()
    assert "id_usuario" not in colunas and "conta" not in colunas
    assert colunas["ic_concluido"] is False


# ═══════════════════════════════════════════════════════════════════════════
# 2. O que é recusado, campo a campo
# ═══════════════════════════════════════════════════════════════════════════

#: Cada regra do §4 com o caso que ela existe para barrar.
FORA_DO_CONTRATO: list[tuple[str, dict[str, Any]]] = [
    ("id que não é UUID", {"id": "0b6f…a1"}),
    ("jogo desconhecido", {"jogo": "ludo"}),
    ("jogo maiúsculo", {"jogo": "Velha"}),
    ("variante vazia", {"variante": ""}),
    ("variante longa", {"variante": "a" * 31}),
    ("variante com hífen", {"variante": "anglo-americana"}),
    ("variante com o caractere nulo", {"variante": "3x3\x00"}),
    ("variante com quebra de linha", {"variante": "3x3\n"}),
    ("versão do tutorial zero", {"versao_tutorial": 0}),
    ("versão do tutorial acima do SMALLINT", {"versao_tutorial": 32_768}),
    ("personagem desconhecido", {"personagem": "jade"}),
    ("origem desconhecida", {"origem": "push"}),
    ("origem nula", {"origem": None}),
    ("modo desconhecido", {"modo": "online"}),
    ("resposta desconhecida", {"resposta": "talvez"}),
    ("resposta pelo botão da partida", {"origem": "botao_partida", "resposta": "aceito"}),
    ("resposta pelo botão da escolha", {"origem": "botao_escolha", "resposta": "recusado"}),
    ("nenhum passo no roteiro", {"passos": 0, "passo_maximo": 0}),
    ("passos demais", {"passos": 41}),
    ("passo máximo negativo", {"passo_maximo": -1}),
    ("passo máximo além do roteiro", {"passos": 9, "passo_maximo": 10}),
    ("tempo negativo", {"tempos": {"chegada": -1}}),
    ("tempo acima de uma hora", {"tempos": {"chegada": 3_600_001}}),
    ("tempo quebrado", {"tempos": {"chegada": 1.5}}),
    ("tempo nulo", {"tempos": {"chegada": None}}),
    ("passo com maiúscula", {"tempos": {"Chegada": 1}}),
    ("passo vazio", {"tempos": {"": 1}}),
    ("passo longo", {"tempos": {"a" * 31: 1}}),
    ("passo com o caractere nulo", {"tempos": {"chegada\x00": 1}}),
    ("passo com quebra de linha", {"tempos": {"chegada\n": 1}}),
    ("tempos demais", {"tempos": {f"p{n}": 1 for n in range(41)}}),
    ("tempos que não é um mapa", {"tempos": [1, 2]}),
    ("início sem fuso", {"inicio": "2027-01-13T23:15:02"}),
    ("fim sem fuso", {"fim": "2027-01-13T23:15:49"}),
    ("fim antes do início", {"fim": "2027-01-13T23:15:01Z"}),
    ("início que não existe em UTC", {"inicio": "0001-01-01T00:00:00+14:00"}),
    ("fim que não existe em UTC", {"fim": "9999-12-31T23:59:59-14:00"}),
    ("fuso abaixo da faixa", {"offset": -841}),
    ("fuso acima da faixa", {"offset": 841}),
    ("versão do app vazia", {"versao_app": ""}),
    ("versão do app longa", {"versao_app": "1" * 21}),
    ("versão do app nula", {"versao_app": None}),
    ("versão do app com o caractere nulo", {"versao_app": "1.8.0\x00"}),
    ("idioma longo", {"idioma": "pt-BRA"}),
    ("idioma com o caractere nulo", {"idioma": "pt\x00"}),
]


@pytest.mark.parametrize(
    "troca", [caso for _, caso in FORA_DO_CONTRATO], ids=[nome for nome, _ in FORA_DO_CONTRATO]
)
def test_fora_do_contrato_e_recusado(troca) -> None:
    with pytest.raises(ValidationError):
        UsoDoTutorial.model_validate(_corpo(**troca))


@pytest.mark.parametrize(
    "campo",
    [
        "id",
        "jogo",
        "variante",
        "versao_tutorial",
        "personagem",
        "origem",
        "passos",
        "passo_maximo",
        "inicio",
        "fim",
        "versao_app",
    ],
)
def test_o_campo_obrigatorio_que_falta_e_recusado(campo) -> None:
    """São as colunas `NOT NULL` que vêm do corpo. `tempos` fica de fora: sem ele
    valem os tempos vazios, que é o padrão da coluna."""
    corpo = _corpo()
    del corpo[campo]
    with pytest.raises(ValidationError):
        UsoDoTutorial.model_validate(corpo)


def test_o_lote_tem_de_1_a_20() -> None:
    uso = _corpo()
    PedidoDeUsos.model_validate({"usos": [uso]})
    PedidoDeUsos.model_validate({"usos": [uso] * 20})
    for usos in ([], [uso] * 21):
        with pytest.raises(ValidationError):
            PedidoDeUsos.model_validate({"usos": usos})


# ═══════════════════════════════════════════════════════════════════════════
# 3. Os tetos contra as colunas que o dono validou
# ═══════════════════════════════════════════════════════════════════════════


def test_cada_texto_cabe_na_coluna_dele() -> None:
    """O maior texto que o modelo aceita, por coluna, contra o `VARCHAR(n)` do
    §1.1. Nas formas livres é a própria largura; nas listas, o valor mais longo."""

    def teto(forma: str) -> int:
        """O `n` do `{1,n}` com que as formas de `regras.py` terminam."""
        return int(re.search(r"\{1,(\d+)\}\$$", forma).group(1))

    def maior(vocabulario: Any) -> int:
        return max(map(len, get_args(vocabulario)))

    larguras = larguras_do_documento()
    livres = {
        "co_variante": teto(regras.FORMA_DA_VARIANTE),
        "co_versao_app": teto(regras.FORMA_DA_VERSAO_DO_APP),
        "co_idioma": teto(regras.FORMA_DO_IDIOMA),
    }
    fechados = {
        "co_jogo": maior(regras.JogoDoTutorial),
        "co_personagem": maior(regras.PersonagemDoTutorial),
        "co_origem": maior(regras.OrigemDoTutorial),
        "co_modo": maior(regras.ModoDoTutorial),
        "co_resposta_convite": maior(regras.RespostaAoConvite),
    }
    # Nenhum texto da tabela ficou sem dono nesta conferência.
    assert set(livres) | set(fechados) == set(larguras)
    assert livres == {coluna: larguras[coluna] for coluna in livres}
    for coluna, tamanho in fechados.items():
        assert tamanho <= larguras[coluna], coluna


def test_cada_numero_cabe_no_smallint() -> None:
    assert regras.SMALLINT_MAXIMO == 2**15 - 1
    assert regras.PASSOS_MAXIMO <= regras.SMALLINT_MAXIMO
    assert regras.OFFSET_MAXIMO_MINUTOS <= regras.SMALLINT_MAXIMO


def test_os_vocabularios_sao_os_do_resto_da_api() -> None:
    """Os seis jogos são os que a sincronização conhece, e os personagens, os da
    escada: jogo novo que entre lá e não aqui perderia o uso do tutorial dele."""
    assert set(regras.JOGOS_DO_TUTORIAL) == _EXTENSOES_CONHECIDAS
    assert get_args(regras.PersonagemDoTutorial) == PERSONAGENS
