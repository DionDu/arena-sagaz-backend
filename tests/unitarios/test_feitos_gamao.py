"""T049 (spec 014) - os feitos do gamão, o juiz e os vetores do juiz.

═══════════════════════════════════════════════════════════════════════════
TRÊS NÍVEIS, E SÓ UM PODE PULAR
═══════════════════════════════════════════════════════════════════════════

| nível | o que confere | pode pular? |
|---|---|---|
| **a medida** | a forma do arquivo, os casos obrigatórios, as chaves do catálogo e a conta de `feitos_gamao.medir` sobre os FATOS gravados em cada vetor (sem o executável) | não, **nunca** |
| **as regras da medida** | casos montados à mão: o "maior visto", o lado de quem comeu, as pedras do adversário em jogo | não, **nunca** |
| **o motor** | que o executável de hoje ainda devolve os mesmos fatos, que o juiz inteiro dá o esperado, que o gerador reproduz o arquivo, e a sonda pelo juiz | sim, só sem o executável compilado |

A cópia do app (`test/modulos/jogos/gamao/vetores_juiz_gamao.json`) é conferida
do lado de lá, por SHA-256, na T050.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from motores.gamao import contrato_gamao, feitos_gamao
from motores.gamao import jogador_gamao as jg
from motores.juiz import julgar_desafio
from motores.nucleo.chegada import LinhaDeChegada
from motores.nucleo.medidor_por_fita import CUMPRIU, DADO_INVALIDO, NAO_CUMPRIU, julgar

RAIZ = Path(__file__).resolve().parents[2]
VETORES = RAIZ / "contratos" / "vetores-juiz-gamao.json"
MANIFESTO_DO_CATALOGO = RAIZ / "contratos" / "catalogo_feitos.json"
CONTRATO_DA_SONDA = RAIZ / "tests" / "dados" / "contrato_sonda_gamao.json"
MODALIDADE = contrato_gamao.modalidades_declaradas()[0]

#: Os casos de `contracts/desafio-gamao.md` e da R-29, escritos aqui À MÃO de
#: propósito: se o gerador perdesse um, a lista dele perderia junto.
CASOS_DO_CONTRATO = {
    "sem_jogada_conta",
    "fim_pelo_adversario",
    "marcada_no_meio",
    "jogada_ilegal_com_os_dados",
    "vez_depois_do_fim",
}

#: Os cinco tipos (a 0043), também à mão, com a medida da cláusula (R-29).
TIPOS_DO_GAMAO = {
    "gamao_comer": (80, "pedras_comidas"),
    "gamao_trancar": (81, "pilhas_na_reta_final"),
    "gamao_tirar": (82, "pedras_tiradas"),
    "gamao_escapar": (83, "marcadas_a_salvo"),
    "gamao_pilha": (84, "maior_pilha"),
}

#: As três medidas comuns a todo jogo.
UNIVERSAIS = {"lances_do_jogador", "vitoria", "empate"}

#: As medidas que só crescem ao longo da fita (as cinco dos tipos e as vezes).
SO_CRESCEM = {"lances_do_jogador", *(m for _, m in TIPOS_DO_GAMAO.values())}


@pytest.fixture(scope="module")
def documento() -> dict:
    """O arquivo dos vetores. A ausência é falha, e não motivo para pular."""
    assert VETORES.is_file(), (
        f"os vetores não estão em {VETORES}. Gere-os com "
        "`.venv\\Scripts\\python scripts\\gerar_vetores_juiz_gamao.py`."
    )
    return json.loads(VETORES.read_text(encoding="utf-8"))


def _abrir_ou_pular(**kwargs) -> jg.JogadorGamao:
    try:
        jg.caminho_do_executavel()
    except jg.MotorDartIndisponivel as erro:
        pytest.skip(f"o executável do gamão não está compilado: {erro}")
    return jg.JogadorGamao(**kwargs)


@pytest.fixture
def motor(monkeypatch):
    """O executável de verdade, entregue também aos feitos (`jogador_compartilhado`)."""
    with _abrir_ou_pular() as m:
        monkeypatch.setattr(feitos_gamao, "jogador_compartilhado", lambda: m)
        yield m


@pytest.fixture
def motor_da_sonda(monkeypatch):
    """O MESMO jogador, aberto com o contrato da sonda (a reta final de 5)."""
    with _abrir_ou_pular(contrato=CONTRATO_DA_SONDA) as m:
        monkeypatch.setattr(feitos_gamao, "jogador_compartilhado", lambda: m)
        yield m


def _validos(documento: dict) -> list[dict]:
    return [v for v in documento["vetores"] if v["esperado"]["veredito"] != DADO_INVALIDO]


def _passos(vetor: dict) -> list[dict]:
    """Os passos gravados no vetor, no formato que `feitos_gamao.medir` lê."""
    return [
        {"lance": l["lance"], "dados": l["dados"], "fatos": l["fatos"], "marcadas": l["marcadas"],
         "marcadas_a_salvo": l["marcadas_a_salvo"]}
        for l in vetor["lances"]
        if "fatos" in l
    ]


def _julgar_pelos_fatos_gravados(vetor: dict):
    """O julgamento SEM o executável: o `julgar` do núcleo, com a medida pura
    lendo os passos do arquivo."""
    passos = _passos(vetor)
    return julgar(
        chegada=LinhaDeChegada.de_dado(vetor["js_chegada"]),
        fita=vetor["lances"],
        jogador=vetor["jogador"],
        medir_ate=lambda quantos: feitos_gamao.medir(vetor["js_posicao_inicial"], passos[:quantos]),
    )


def _julgar_pelo_juiz(vetor: dict):
    """O julgamento de verdade: o juiz comum, que reproduz a fita pelo executável."""
    return julgar_desafio(
        co_jogo="gamao",
        js_posicao_inicial=vetor["js_posicao_inicial"],
        js_chegada=vetor["js_chegada"],
        fita=[{k: l[k] for k in ("n", "jogador", "lance")} for l in vetor["lances"]],
        jogador=vetor["jogador"],
        co_modalidade=vetor["co_modalidade"],
        nu_semente=vetor["nu_semente"],
    )


# ═══════════════════════════════════════════════════════════════════════════
# 1. A medida sobre os vetores (nunca pula)
# ═══════════════════════════════════════════════════════════════════════════


def test_os_casos_obrigatorios_do_contrato_tem_vetor(documento):
    assert set(documento["casos_obrigatorios"]) == CASOS_DO_CONTRATO
    com_vetor = {v["caso_obrigatorio"] for v in documento["vetores"] if v["caso_obrigatorio"]}
    assert com_vetor == CASOS_DO_CONTRATO


def test_a_forma_do_arquivo(documento):
    assert documento["versao"] == 1
    ids = [v["id"] for v in documento["vetores"]]
    assert len(ids) == len(set(ids)), "id de vetor repetido"
    for vetor in documento["vetores"]:
        assert vetor["co_jogo"] == "gamao"
        assert vetor["co_modalidade"] == MODALIDADE
        assert vetor["jogador"] == 1
        assert TIPOS_DO_GAMAO[vetor["co_tipo_desafio"]][0] == vetor["nu_tipo_desafio"]
        assert vetor["js_posicao_inicial"]["fen"].endswith("/1"), "o desafio começa na vez da pessoa"
        janela = vetor["js_chegada"]["janela"]
        # A janela é sempre a das J jogadas da pessoa, J de 2 a 8 (RF-GAM-210).
        assert janela["tipo"] == "lances_do_jogador" and 2 <= janela["n"] <= 8
        [clausula] = vetor["js_chegada"]["clausulas"]
        assert clausula["chave"] == TIPOS_DO_GAMAO[vetor["co_tipo_desafio"]][1]
        assert clausula["comparador"] == "maior_ou_igual"
        # A vez alterna, e a pessoa abre.
        assert [l["jogador"] for l in vetor["lances"]] == [1 if i % 2 == 0 else -1 for i in range(len(vetor["lances"]))]


def test_todo_tipo_tem_um_vetor_que_cumpre_e_um_que_nao(documento):
    for tipo in TIPOS_DO_GAMAO:
        vereditos = {v["esperado"]["veredito"] for v in documento["vetores"] if v["co_tipo_desafio"] == tipo}
        assert {CUMPRIU, NAO_CUMPRIU} <= vereditos, tipo


def test_as_chaves_sao_as_do_catalogo(documento):
    """As seis medidas do gamão são exatamente as do manifesto do catálogo, e o
    extrato de todo vetor válido traz as nove (zero também é medida)."""
    catalogo = json.loads(MANIFESTO_DO_CATALOGO.read_text(encoding="utf-8"))
    do_gamao = {f["co_feito"] for f in catalogo["feitos"] if f["co_jogo"] == "gamao"}
    assert len(do_gamao) == 6
    assert set(feitos_gamao.CHAVES_DAS_MEDIDAS) == do_gamao | UNIVERSAIS
    assert documento["chaves_das_medidas"] == list(feitos_gamao.CHAVES_DAS_MEDIDAS)
    for vetor in _validos(documento):
        assert set(vetor["esperado"]["feitos"]) == set(feitos_gamao.CHAVES_DAS_MEDIDAS)


_IDS_VALIDOS = (
    [v["id"] for v in json.loads(VETORES.read_text(encoding="utf-8"))["vetores"]
     if v["esperado"]["veredito"] != DADO_INVALIDO]
    if VETORES.is_file()
    else []
)


@pytest.mark.parametrize("identificador", _IDS_VALIDOS)
def test_a_medida_sobre_os_fatos_gravados_da_o_esperado(documento, identificador, monkeypatch):
    """Cada vetor válido, julgado SÓ pelos fatos do arquivo. O executável é
    DESLIGADO: é a prova de que `medir` é pura."""
    vetor = next(v for v in documento["vetores"] if v["id"] == identificador)

    def sem_motor():
        raise AssertionError("a medida pediu o executável")

    monkeypatch.setattr(feitos_gamao, "jogador_compartilhado", sem_motor)
    julgamento = _julgar_pelos_fatos_gravados(vetor)
    esperado = vetor["esperado"]
    assert julgamento.veredito == esperado["veredito"]
    assert julgamento.feitos == esperado["feitos"]
    assert julgamento.nu_lance_cumpre_desafio == esperado["nu_lance_cumpre_desafio"]


def test_as_medidas_dos_tipos_so_crescem_ao_longo_da_fita(documento):
    """R-29: o "maior visto" e as somas nunca descem, prefixo a prefixo."""
    for vetor in _validos(documento):
        passos = _passos(vetor)
        anteriores = None
        for quantos in range(len(passos) + 1):
            medidas = feitos_gamao.medir(vetor["js_posicao_inicial"], passos[:quantos])
            if anteriores:
                for chave in SO_CRESCEM:
                    assert medidas[chave] >= anteriores[chave], (vetor["id"], chave, quantos)
                assert medidas["pedras_do_adversario_em_jogo"] <= anteriores["pedras_do_adversario_em_jogo"]
            anteriores = medidas


def test_a_vez_sem_jogada_conta_na_janela(documento):
    vetor = next(v for v in documento["vetores"] if v["caso_obrigatorio"] == "sem_jogada_conta")
    da_pessoa = vetor["lances"][0::2]
    assert all(l["lance"] == "" and l["fatos"]["sem_jogada"] for l in da_pessoa)
    assert vetor["esperado"]["feitos"]["lances_do_jogador"] == len(da_pessoa) == vetor["js_chegada"]["janela"]["n"]
    assert vetor["esperado"]["veredito"] == NAO_CUMPRIU


def test_o_fim_pelo_adversario_e_nao_deu(documento):
    """RF-GAM-240: o adversário tirou as 15, a fita acaba, e a meta não deu."""
    vetor = next(v for v in documento["vetores"] if v["caso_obrigatorio"] == "fim_pelo_adversario")
    ultimo = vetor["lances"][-1]
    assert ultimo["jogador"] == -1 and ultimo["fatos"]["fim"]["vencedor"] == 2
    feitos = vetor["esperado"]["feitos"]
    assert vetor["esperado"]["veredito"] == NAO_CUMPRIU
    assert feitos["vitoria"] == 0 and feitos["pedras_do_adversario_em_jogo"] == 0
    assert feitos["lances_do_jogador"] < vetor["js_chegada"]["janela"]["n"]


def test_as_fitas_tortas_sao_dado_invalido_e_nao_nao_cumpriu(documento):
    tortas = [v for v in documento["vetores"] if v["esperado"]["veredito"] == DADO_INVALIDO]
    assert {v["caso_obrigatorio"] for v in tortas} == {"jogada_ilegal_com_os_dados", "vez_depois_do_fim"}


# ═══════════════════════════════════════════════════════════════════════════
# 2. As regras da medida, em casos montados à mão (nunca pula)
# ═══════════════════════════════════════════════════════════════════════════

#: Uma posição de partida qualquer, com 2 pedras do adversário já fora.
POSICAO = {"jogo": "gamao", "fen": "0,0,0,0,0,5,0,3,0,0,0,-5,5,0,0,0,-3,0,-5,0,0,0,0,2/0,0/0,2/1"}


def _fatos(**valores) -> dict:
    """Os fatos de uma vez, com o que não importa zerado (a forma do `aplicar`)."""
    base = {"comidas": [], "entradas_do_meio": 0, "fim": None, "jogador": 1, "maior_pilha": 0,
            "movimentos": [], "pilhas_na_reta_final": 0, "sem_jogada": False, "tiradas": 0}
    base.update(valores)
    return base


def _passo(fatos: dict, a_salvo: int = 0) -> dict:
    return {"lance": "", "dados": [1, 2], "fatos": fatos, "marcadas": [], "marcadas_a_salvo": a_salvo}


def test_sem_vez_nenhuma_so_as_pedras_do_adversario_valem():
    medidas = feitos_gamao.medir(POSICAO, [])
    assert medidas == {**{c: 0 for c in feitos_gamao.CHAVES_DAS_MEDIDAS}, "pedras_do_adversario_em_jogo": 13}


def test_as_tres_de_estado_sao_o_maior_visto_nas_vezes_da_pessoa():
    passos = [
        _passo(_fatos(pilhas_na_reta_final=3, maior_pilha=6), a_salvo=1),
        # A vez do adversário: os números dele não são da pessoa.
        _passo(_fatos(jogador=2, pilhas_na_reta_final=6, maior_pilha=9), a_salvo=2),
        _passo(_fatos(pilhas_na_reta_final=2, maior_pilha=4), a_salvo=0),
    ]
    medidas = feitos_gamao.medir(POSICAO, passos)
    assert (medidas["pilhas_na_reta_final"], medidas["maior_pilha"], medidas["marcadas_a_salvo"]) == (3, 6, 1)
    assert medidas["lances_do_jogador"] == 2


def test_as_comidas_e_as_tiradas_somam_so_as_da_pessoa():
    passos = [
        _passo(_fatos(comidas=[{"de": 2, "lugar": "3"}, {"de": 2, "lugar": "5"}], tiradas=1)),
        _passo(_fatos(jogador=2, comidas=[{"de": 1, "lugar": "20"}], tiradas=2)),
        _passo(_fatos(comidas=[{"de": 2, "lugar": "4"}], tiradas=3)),
    ]
    medidas = feitos_gamao.medir(POSICAO, passos)
    assert (medidas["pedras_comidas"], medidas["pedras_tiradas"]) == (3, 4)
    # As 2 tiradas do adversário saem das 13 dele em jogo.
    assert medidas["pedras_do_adversario_em_jogo"] == 11


def test_a_vitoria_e_o_empate_vem_do_fim_do_motor():
    ganhou = feitos_gamao.medir(POSICAO, [_passo(_fatos(fim={"vencedor": 1}))])
    perdeu = feitos_gamao.medir(POSICAO, [_passo(_fatos()), _passo(_fatos(jogador=2, fim={"vencedor": 2}))])
    assert (ganhou["vitoria"], perdeu["vitoria"], ganhou["empate"], perdeu["empate"]) == (1, 0, 0, 0)


def test_posicao_sem_texto_ou_torta_e_recusada():
    with pytest.raises(ValueError, match="fen"):
        feitos_gamao.medir({"jogo": "gamao"}, [])
    # A chave antiga, `posicao`, não vale mais (T911): a API só serve a `fen`.
    with pytest.raises(ValueError, match="fen"):
        feitos_gamao.medir({"jogo": "gamao", "posicao": "0,0/1"}, [])
    with pytest.raises(ValueError, match="4 blocos"):
        feitos_gamao.medir({"fen": "0,0/1"}, [])


def test_o_juiz_do_gamao_exige_a_semente(documento):
    """Sem a semente dos dados do dia, o juiz não julga: a jogada só vale com os
    dados (e o erro é ANTES de qualquer vez, defeito de quem chama)."""
    vetor = _validos(documento)[0]
    with pytest.raises(ValueError, match="nu_semente"):
        julgar_desafio(
            co_jogo="gamao", js_posicao_inicial=vetor["js_posicao_inicial"], js_chegada=vetor["js_chegada"],
            fita=vetor["lances"], co_modalidade=MODALIDADE,
        )


# ═══════════════════════════════════════════════════════════════════════════
# 3. O motor (pula só sem o executável)
# ═══════════════════════════════════════════════════════════════════════════


def test_o_executavel_ainda_devolve_os_fatos_gravados(documento, motor):
    for vetor in _validos(documento):
        passos = feitos_gamao.reproduzir(
            vetor["js_posicao_inicial"], [l["lance"] for l in vetor["lances"]],
            nu_semente=vetor["nu_semente"], co_modalidade=vetor["co_modalidade"], motor=motor,
        )
        assert passos == _passos(vetor), vetor["id"]


def test_o_juiz_inteiro_da_o_esperado(documento, motor):
    for vetor in documento["vetores"]:
        julgamento = _julgar_pelo_juiz(vetor)
        esperado = vetor["esperado"]
        assert julgamento.veredito == esperado["veredito"], vetor["id"]
        if esperado["veredito"] != DADO_INVALIDO:
            assert julgamento.feitos == esperado["feitos"], vetor["id"]
            assert julgamento.nu_lance_cumpre_desafio == esperado["nu_lance_cumpre_desafio"], vetor["id"]


def test_a_mesma_fita_com_outra_semente_e_dado_invalido(documento, motor):
    """Os dados são os da semente do DIA: a fita jogada com outros dados não é
    reproduzível, e isso é dado inválido, e não "não cumpriu"."""
    vetor = next(v for v in _validos(documento) if v["co_tipo_desafio"] == "gamao_comer")
    assert _julgar_pelo_juiz({**vetor, "nu_semente": vetor["nu_semente"] + 1}).veredito == DADO_INVALIDO


def test_modalidade_desconhecida_e_dado_invalido(documento, motor):
    vetor = _validos(documento)[0]
    assert _julgar_pelo_juiz({**vetor, "co_modalidade": "nenhuma"}).veredito == DADO_INVALIDO


def test_a_fita_fora_da_alternancia_e_dado_invalido(documento, motor):
    vetor = _validos(documento)[0]
    torta = [dict(l) for l in vetor["lances"]]
    torta[1]["jogador"] = 1
    assert _julgar_pelo_juiz({**vetor, "lances": torta}).veredito == DADO_INVALIDO


def test_o_gerador_reproduz_o_arquivo(documento, motor):
    """O arquivo gravado é o que o gerador produz com o motor de hoje: nenhum
    vetor foi editado à mão, e o motor não mudou de fatos calado."""
    import importlib.util

    caminho = RAIZ / "scripts" / "gerar_vetores_juiz_gamao.py"
    especificacao = importlib.util.spec_from_file_location("gerar_vetores_juiz_gamao", caminho)
    gerador = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(gerador)
    assert gerador.texto_do_documento(gerador.documento()) == VETORES.read_text(encoding="utf-8")


# ── A sonda pelo juiz (R-19, SC-017) ────────────────────────────────────────
#
# A sonda entra no juiz pela mesma porta da modalidade de verdade: o
# `co_modalidade` do desafio, conferido contra o que o EXECUTÁVEL anunciou. Se
# fazê-la passar exigisse uma linha em `motores/juiz.py` ou em
# `motores/gamao/feitos_gamao.py` que a citasse, seria o defeito que ela existe
# para achar. E ela tem o que a de verdade não tem: a reta final de 5.

#: J1 com pilhas de 2 nos triângulos 4, 5 e 6 depois da 1ª vez (dados 3 e 2 da
#: semente 1: `7-4,6-4`). No tradicional (reta final de 6) são 4 pilhas, e na
#: sonda (de 5), 3: o triângulo 6 não é reta final lá.
POSICAO_DA_RETA = {
    "jogo": "gamao",
    "fen": "1,0,2,0,2,3,3,2,2,0,0,0,0,0,0,0,0,0,0,-5,0,-5,0,-5/0,0/0,0/1",
}
CHEGADA_TRANCAR_4 = {
    "versao": 1,
    "janela": {"tipo": "lances_do_jogador", "n": 1},
    "clausulas": [{"tipo": "medida", "chave": "pilhas_na_reta_final", "comparador": "maior_ou_igual", "valor": 4}],
}
FITA_DA_RETA = [{"n": 1, "jogador": 1, "lance": "7-4,6-4"}]


def _julgar_a_reta(modalidade: str):
    return julgar_desafio(
        co_jogo="gamao", js_posicao_inicial=POSICAO_DA_RETA, js_chegada=CHEGADA_TRANCAR_4,
        fita=FITA_DA_RETA, co_modalidade=modalidade, nu_semente=1,
    )


def test_a_sonda_atravessa_o_juiz_e_a_reta_final_e_de_5(motor_da_sonda):
    sonda = motor_da_sonda.abertura["modalidades"][0]
    julgamento = _julgar_a_reta(sonda)
    assert julgamento.veredito == NAO_CUMPRIU
    assert julgamento.feitos["pilhas_na_reta_final"] == 3


def test_no_tradicional_a_mesma_fita_cumpre(motor):
    julgamento = _julgar_a_reta(MODALIDADE)
    assert julgamento.veredito == CUMPRIU
    assert julgamento.feitos["pilhas_na_reta_final"] == 4
    assert julgamento.nu_lance_cumpre_desafio == 1


def test_o_juiz_e_os_feitos_nao_citam_a_modalidade():
    """O cadeado de fonte: nem o juiz nem os feitos escrevem o nome da modalidade."""
    literal = f"'{MODALIDADE}'", f'"{MODALIDADE}"'
    for arquivo in (RAIZ / "motores" / "juiz.py", RAIZ / "motores" / "gamao" / "feitos_gamao.py"):
        texto = arquivo.read_text(encoding="utf-8")
        assert not any(l in texto for l in literal), arquivo
