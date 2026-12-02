"""A variável `LEGAL_VERSAO_VIGENTE` e a versão vigente dos documentos legais
(spec 013, T114; `contracts/api-idiomas.md` §2 e §4).

Os três casos do contrato:
1. **sem** a variável: a maior pasta de `legal/` (o comportamento de sempre);
2. **com** a variável numa versão que existe: ela vale, mesmo com uma pasta maior
   no disco (é o `prd` antes da virada: `1.0` vale e a `1.1` já está lá);
3. **com** a variável numa versão que NÃO existe: o boot falha, e a mensagem diz o
   nome da pasta que falta.

Os testes usam uma pasta temporária (`tmp_path`) em vez da `legal/` de verdade:
assim valem hoje e valem no dia em que existir uma `legal/1.2/`.
"""
import pytest

from api.legal.rotas import (
    ENV_VERSAO_VIGENTE,
    detectar_versao_vigente,
    versao_forcada_do_ambiente,
)


@pytest.fixture
def legal_com_1_0_e_1_1(tmp_path):
    """Uma `legal/` de mentira com as pastas `1.0` e `1.1`."""
    for versao in ("1.0", "1.1"):
        (tmp_path / versao).mkdir()
    return tmp_path


# ── os três casos do contrato ────────────────────────────────────────────────


def test_sem_a_variavel_vale_a_maior_pasta(legal_com_1_0_e_1_1):
    assert detectar_versao_vigente(legal_com_1_0_e_1_1) == "1.1"
    # `None` é o "sem variável" que `versao_forcada_do_ambiente` devolve.
    assert (
        detectar_versao_vigente(legal_com_1_0_e_1_1, versao_forcada=None) == "1.1"
    )


def test_com_a_variavel_vale_a_versao_dela_mesmo_com_pasta_maior(
    legal_com_1_0_e_1_1,
):
    assert (
        detectar_versao_vigente(legal_com_1_0_e_1_1, versao_forcada="1.0") == "1.0"
    )


def test_com_a_variavel_numa_versao_que_nao_existe_o_boot_falha_com_o_nome(
    legal_com_1_0_e_1_1,
):
    with pytest.raises(RuntimeError) as erro:
        detectar_versao_vigente(legal_com_1_0_e_1_1, versao_forcada="1.2")
    mensagem = str(erro.value)
    assert "legal/1.2/" in mensagem  # o nome da pasta que falta
    assert ENV_VERSAO_VIGENTE in mensagem  # e qual variável a pediu
    assert "1.0" in mensagem and "1.1" in mensagem  # o que existe de verdade


# ── bordas ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("valor", ["../x", "1.0/pt", "1.1-rascunho", "backup", "1."])
def test_valor_que_nao_e_pasta_de_versao_tambem_falha(legal_com_1_0_e_1_1, valor):
    """Só pasta de versão (dígitos e pontos) vale: nada de sair de `legal/`."""
    with pytest.raises(RuntimeError):
        detectar_versao_vigente(legal_com_1_0_e_1_1, versao_forcada=valor)


def test_pasta_vazia_com_a_variavel_falha_e_diz_que_nao_existe_nenhuma(tmp_path):
    with pytest.raises(RuntimeError, match="nenhuma"):
        detectar_versao_vigente(tmp_path, versao_forcada="1.0")


def test_sem_pasta_e_sem_variavel_continua_caindo_na_1_0(tmp_path):
    """O fallback seguro de antes: sem variável, o comportamento não mudou."""
    assert detectar_versao_vigente(tmp_path) == "1.0"


# ── a leitura da variável de ambiente ────────────────────────────────────────


def test_a_variavel_nao_definida_e_a_vazia_valem_como_sem_variavel():
    assert versao_forcada_do_ambiente({}) is None
    assert versao_forcada_do_ambiente({ENV_VERSAO_VIGENTE: ""}) is None
    assert versao_forcada_do_ambiente({ENV_VERSAO_VIGENTE: "   "}) is None


def test_a_variavel_definida_e_lida_sem_espacos_em_volta():
    assert versao_forcada_do_ambiente({ENV_VERSAO_VIGENTE: "1.0"}) == "1.0"
    assert versao_forcada_do_ambiente({ENV_VERSAO_VIGENTE: " 1.0 "}) == "1.0"


def test_o_nome_da_variavel_e_o_do_guia_de_producao():
    assert ENV_VERSAO_VIGENTE == "LEGAL_VERSAO_VIGENTE"


def test_ponta_a_ponta_ambiente_e_pasta(legal_com_1_0_e_1_1):
    """Os dois passos juntos, como o import do módulo os encadeia."""
    forcada = versao_forcada_do_ambiente({ENV_VERSAO_VIGENTE: "1.0"})
    assert detectar_versao_vigente(legal_com_1_0_e_1_1, forcada) == "1.0"
    sem = versao_forcada_do_ambiente({})
    assert detectar_versao_vigente(legal_com_1_0_e_1_1, sem) == "1.1"
