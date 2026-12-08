"""O contrato do gamão lido do espelho, e o cadeado do literal da modalidade
(spec 014, T045; research.md R-18 e R-19).

O que se confere:
  - o SHA-256 é o dos bytes do arquivo espelhado (o que o executável anuncia);
  - as modalidades, a posição inicial, a reta final e os níveis vêm do arquivo;
  - os níveis vão do mais fraco ao mais forte, e o Magno NUNCA está entre eles,
    nem quando um contrato o escrevesse (R-18);
  - o nível que falta, a modalidade que não existe e o campo que falta são
    recusados com uma mensagem que diz o quê;
  - ⛔ o nome da modalidade só está escrito no `contrato_gamao.py` (R-19).

⚠️ Os contratos trocados são cópias num `tmp_path`, passadas pelo parâmetro
`caminho`: o espelho nunca é alterado, e o cache (`lru_cache`, por caminho) não
mistura um com o outro.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from motores.gamao import contrato_gamao as cg
from motores.nucleo.papeis import NivelDeMotor

RAIZ = Path(__file__).resolve().parents[2]
MODALIDADE = cg.modalidades_declaradas()[0]


def _contrato_trocado(tmp_path: Path, mudar) -> Path:
    """Uma cópia do contrato com a mudança [mudar] aplicada ao dicionário."""
    dados = json.loads(cg.CAMINHO_DO_CONTRATO.read_text(encoding="utf-8"))
    mudar(dados)
    caminho = tmp_path / "contrato_gamao.json"
    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    return caminho


def test_o_sha256_e_o_dos_bytes_do_arquivo_do_espelho():
    esperado = hashlib.sha256(cg.CAMINHO_DO_CONTRATO.read_bytes()).hexdigest()
    assert cg.sha256_do_contrato() == esperado


def test_as_modalidades_a_posicao_e_a_reta_final_vem_do_arquivo():
    dados = json.loads(cg.CAMINHO_DO_CONTRATO.read_text(encoding="utf-8"))
    assert cg.modalidades_declaradas() == tuple(dados["por_modalidade"])
    assert cg.versao_do_contrato() == dados["versao"]
    for modalidade, bloco in dados["por_modalidade"].items():
        assert cg.posicao_inicial(modalidade) == bloco["posicao_inicial"]
        assert cg.tamanho_da_reta_final(modalidade) == bloco["tamanho_da_reta_final"]


def test_a_versao_do_motor_e_a_do_cargo_no_formato_do_log():
    texto = cg.CAMINHO_DO_CARGO.read_text(encoding="utf-8")
    assert f'version = "{cg.versao_do_crate()}"' in texto
    assert cg.versao_do_motor() == f"rust_{cg.versao_do_crate()}"


def test_os_niveis_vao_do_mais_fraco_ao_mais_forte_e_sem_o_magno():
    assert cg.niveis_disponiveis(MODALIDADE) == (NivelDeMotor.CACAU, NivelDeMotor.PITA, NivelDeMotor.TEX)


def test_cada_nivel_traz_os_numeros_do_contrato():
    bloco = json.loads(cg.CAMINHO_DO_CONTRATO.read_text(encoding="utf-8"))["por_modalidade"][MODALIDADE]
    for nivel in cg.niveis_disponiveis(MODALIDADE):
        p = cg.parametros_do_nivel(MODALIDADE, nivel)
        numeros = bloco["niveis"][nivel.value]
        assert p.personagem == nivel.value
        for campo in cg.CAMPOS_DO_NIVEL:
            assert getattr(p, campo) == numeros[campo], (nivel, campo)


def test_o_magno_e_recusado_mesmo_que_um_contrato_o_escreva(tmp_path):
    """R-18: o Magno não joga gamão. Um contrato que o declarasse (um engano de
    edição) não o põe na escada: o job nunca o sortearia."""
    def com_magno(dados):
        bloco = dados["por_modalidade"][MODALIDADE]["niveis"]
        bloco["magno"] = dict(bloco["tex"])

    caminho = _contrato_trocado(tmp_path, com_magno)
    assert NivelDeMotor.SAGAZ not in cg.niveis_disponiveis(MODALIDADE, caminho)
    with pytest.raises(cg.ContratoGamaoInvalido, match="Magno"):
        cg.parametros_do_nivel(MODALIDADE, NivelDeMotor.SAGAZ, caminho)
    with pytest.raises(cg.ContratoGamaoInvalido, match="Magno"):
        cg.parametros_do_nivel(MODALIDADE, NivelDeMotor.SAGAZ)


def test_modalidade_desconhecida_e_recusada_com_a_lista():
    with pytest.raises(cg.ModalidadeDesconhecida, match=MODALIDADE):
        cg.posicao_inicial("nao_existe")


def test_campo_que_falta_e_recusado_pelo_nome(tmp_path):
    def sem_margem(dados):
        del dados["por_modalidade"][MODALIDADE]["niveis"]["pita"]["margem"]

    caminho = _contrato_trocado(tmp_path, sem_margem)
    with pytest.raises(cg.ContratoGamaoInvalido, match="margem"):
        cg.parametros_do_nivel(MODALIDADE, NivelDeMotor.PITA, caminho)


def test_o_relogio_nulo_vira_none():
    # A Cacau não tem relógio no contrato de hoje (`relogio_s: null`).
    assert cg.parametros_do_nivel(MODALIDADE, NivelDeMotor.CACAU).relogio_s is None


def test_as_regras_do_desafio_vem_do_contrato():
    regras = cg.regras_do_desafio()
    assert regras["sequencias"] > 0
    # As faixas de acerto existem para cada personagem da escada, e só para eles.
    assert set(regras["faixas_milesimos"]) == {n.value for n in cg.niveis_disponiveis(MODALIDADE)}


def test_falta_o_contrato_diz_como_espelhar(tmp_path):
    with pytest.raises(cg.ContratoGamaoInvalido, match="espelhar_laboratorio"):
        cg.sha256_do_contrato(tmp_path / "nao_ha.json")


# ── O cadeado de fonte (R-19) ────────────────────────────────────────────────

# O nome entre aspas simples ou duplas. ⚠️ Montado em duas partes para este
# arquivo não ser ele mesmo um achado.
_NOME = "tradi" + "cional"
_LITERAL = re.compile(r"""['"]""" + _NOME + r"""['"]""")

#: O único lugar onde o literal pode estar.
DONO_DO_LITERAL = RAIZ / "motores" / "gamao" / "contrato_gamao.py"


def test_o_cadeado_acha_o_literal_quando_ele_existe():
    """O controle: a expressão pega as aspas, e não a palavra solta."""
    assert _LITERAL.search(f"x = '{_NOME}'")
    assert _LITERAL.search(f'x = "{_NOME}"')
    assert not _LITERAL.search(f"o gamão {_NOME} tem 15 pedras")
    assert _LITERAL.search(DONO_DO_LITERAL.read_text(encoding="utf-8")), (
        "o contrato_gamao.py deveria ter a constante da modalidade"
    )


def test_o_nome_da_modalidade_so_esta_no_contrato_gamao():
    """⛔ Modalidade é DADO (R-19): fora do `contrato_gamao.py`, ninguém a nomeia.

    Varre `motores/gamao/`, `job/` e os scripts do gamão, achados na pasta e não
    numa lista escrita à mão, que ficaria cega para o arquivo novo.
    """
    arquivos = [
        *sorted((RAIZ / "motores" / "gamao").rglob("*.py")),
        *sorted((RAIZ / "job").rglob("*.py")),
        *sorted((RAIZ / "scripts").glob("*gamao*.py")),
    ]
    assert len(arquivos) > 3
    achados = []
    for arquivo in arquivos:
        if arquivo == DONO_DO_LITERAL:
            continue
        for n, linha in enumerate(arquivo.read_text(encoding="utf-8").splitlines(), 1):
            if _LITERAL.search(linha):
                achados.append(f"{arquivo.relative_to(RAIZ)}:{n}: {linha.strip()}")
    assert not achados, (
        "o nome da modalidade está escrito no código; leia-o do contrato "
        "(contrato_gamao.modalidades_declaradas()):\n  " + "\n  ".join(achados)
    )
