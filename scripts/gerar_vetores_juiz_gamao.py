"""Gera `contratos/vetores-juiz-gamao.json` (e a cópia do app): as fitas, os fatos e o veredito do juiz
do gamão (spec 014, T049; `contracts/desafio-gamao.md` §4).

═══════════════════════════════════════════════════════════════════════════
PARA QUE SERVEM OS VETORES
═══════════════════════════════════════════════════════════════════════════

O mesmo desafio é julgado em dois lugares: no app, enquanto a pessoa joga (o
medidor da T050), e no servidor, na auditoria. Os dois leem os FATOS que o motor
escreve, e nenhum recalcula regra. Os vetores são as fitas gravadas com esses
fatos e o veredito esperado: o servidor os confere aqui (pytest), e o app os
confere com o mesmo arquivo (o SHA-256 das duas cópias é comparado na T050).

Cada vetor é uma partida jogada pelo executável, com os dados do dia de uma
semente: a pessoa (o J1) joga pela busca dirigida à meta do tipo, e o adversário
(o Tex) joga para vencer. O veredito sai do juiz do servidor (`julgar` do núcleo
sobre as medidas de `motores/gamao/feitos_gamao.py`).

═══════════════════════════════════════════════════════════════════════════
O QUE ELES COBREM
═══════════════════════════════════════════════════════════════════════════

- os cinco tipos, cada um com uma fita que **cumpre** e uma que **não cumpre**;
- `sem_jogada_conta`: a pessoa presa no meio, sem jogada, gasta a vez e a vez
  conta na janela de J jogadas (R-29);
- `fim_pelo_adversario`: o adversário tira as 15 antes de a meta cair, e a fita
  acaba ali: "não deu" (RF-GAM-240);
- `marcada_no_meio`: no `gamao_escapar`, a marcada que começa no meio;
- `jogada_ilegal_com_os_dados` e `vez_depois_do_fim`: as duas fitas tortas, que são
  `dado_invalido`, e nunca "não cumpriu".

⚠️ Vetor nunca é editado à mão: corrigir é rodar este script de novo, e o teste
de paridade (`test_feitos_gamao.py`) confere que o arquivo gravado é o que ele
produz com o motor de hoje.

COMO SE USA (~10 s)

    .venv\\Scripts\\python scripts\\gerar_vetores_juiz_gamao.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from motores.gamao import contrato_gamao, feitos_gamao  # noqa: E402
from motores.gamao.jogador_gamao import JogadorGamao  # noqa: E402
from motores.nucleo.chegada import LinhaDeChegada  # noqa: E402
from motores.nucleo.medidor_por_fita import julgar  # noqa: E402
from motores.nucleo.papeis import NivelDeMotor  # noqa: E402

DESTINO = RAIZ / "contratos" / "vetores-juiz-gamao.json"

#: O repositório do app, quando está ao lado (no CI cada repositório roda
#: sozinho, e a cópia de lá é conferida pelo SHA-256 no teste do app, T050).
FRONTEND = RAIZ.parent / "arena-sagaz-frontend"

#: A cópia do app, que o teste do medidor do app (T050) lê.
COPIA_DO_APP = FRONTEND / "test" / "modulos" / "jogos" / "gamao" / "vetores_juiz_gamao.json"
MODALIDADE = contrato_gamao.modalidades_declaradas()[0]

#: O número de cada tipo na `desafio.tb901_tipo_desafio` (a 0043).
NUMERO_DO_TIPO = {
    "gamao_comer": 80,
    "gamao_trancar": 81,
    "gamao_tirar": 82,
    "gamao_escapar": 83,
    "gamao_pilha": 84,
}

#: A medida de cada tipo (a cláusula `maior_ou_igual P`, R-29).
MEDIDA_DO_TIPO = {
    "gamao_comer": "pedras_comidas",
    "gamao_trancar": "pilhas_na_reta_final",
    "gamao_tirar": "pedras_tiradas",
    "gamao_escapar": "marcadas_a_salvo",
    "gamao_pilha": "maior_pilha",
}

#: Os casos que o contrato exige, um vetor cada (o teste cobra).
CASOS_OBRIGATORIOS = (
    "sem_jogada_conta",
    "fim_pelo_adversario",
    "marcada_no_meio",
    "jogada_ilegal_com_os_dados",
    "vez_depois_do_fim",
)


def _texto(j1: dict[int, int], j2: dict[int, int], meio=(0, 0), vez: int = 1) -> str:
    """O texto canônico (R-03) de uma posição: J1 positivo, J2 negativo, por
    triângulo (1 a 24, na numeração do J1), o meio, as pedras fora e a vez."""
    casas = [0] * 24
    for t, n in j1.items():
        casas[t - 1] += n
    for t, n in j2.items():
        casas[t - 1] -= n
    fora1 = 15 - sum(j1.values()) - meio[0]
    fora2 = 15 - sum(j2.values()) - meio[1]
    return f"{','.join(map(str, casas))}/{meio[0]},{meio[1]}/{fora1},{fora2}/{vez}"


#: O adversário da montagem inicial: o J2 nos seus quatro pontos de sempre.
J2_INICIAL = {1: 2, 12: 5, 17: 3, 19: 5}

#: As posições de cada tipo: (texto, marcadas). Pensadas para a meta poder cair
#: em poucas jogadas, como o job as escolhe (R-30).
POSICOES = {
    # Pedras sozinhas do adversário ao alcance das da pessoa.
    "gamao_comer": (_texto({6: 5, 8: 3, 13: 5, 24: 2}, {1: 2, 4: 1, 9: 1, 12: 4, 17: 2, 19: 5}), None),
    # A reta final quase pronta.
    "gamao_trancar": (_texto({1: 1, 3: 2, 5: 2, 6: 3, 7: 3, 8: 2, 9: 2}, {20: 5, 22: 5, 24: 5}), None),
    # Todas na reta final: a retirada já pode começar.
    "gamao_tirar": (_texto({1: 2, 2: 2, 3: 3, 4: 3, 5: 2, 6: 3}, {19: 3, 20: 4, 22: 4, 24: 4}), None),
    # Duas pedras da pessoa sozinhas no campo do adversário, marcadas.
    "gamao_escapar": (_texto({6: 5, 8: 3, 13: 5, 22: 1, 24: 1}, J2_INICIAL), ["24", "22"]),
    # Nenhuma pilha de 6 ou mais na posição publicada.
    "gamao_pilha": (_texto({4: 3, 6: 5, 8: 3, 13: 4}, J2_INICIAL), None),
}


def _semente_da_vez(mestra: int, ordem: int) -> int:
    """A fórmula do contrato (a mesma do app): ordem a partir de 1."""
    return (mestra + ordem * 2654435761) & 0x7FFFFFFF


def _chegada(tipo: str, p: int, j: int) -> dict[str, Any]:
    """A linha de chegada do tipo (R-29): a janela das J jogadas e a cláusula."""
    return {
        "versao": 1,
        "janela": {"tipo": "lances_do_jogador", "n": j},
        "clausulas": [
            {"tipo": "medida", "chave": MEDIDA_DO_TIPO[tipo], "comparador": "maior_ou_igual", "valor": p}
        ],
    }


def jogar(
    motor: JogadorGamao,
    texto: str,
    marcadas: list[str] | None,
    tipo: str,
    p: int,
    vezes_da_pessoa: int,
    semente: int,
) -> list[str]:
    """Os lances de uma partida a partir de [texto]: a pessoa dirigida à meta
    (enquanto ela não caiu) e o Tex do outro lado. Para no fim da partida ou
    depois de [vezes_da_pessoa] vezes da pessoa."""
    posicao = {"posicao": texto, "marcadas": marcadas}
    lances: list[str] = []
    atual = texto
    marcadas_agora = list(marcadas or [])
    indice = 0
    while True:
        da_pessoa = indice % 2 == 0
        if da_pessoa and indice // 2 >= vezes_da_pessoa:
            break
        dados = motor.rolar(modalidade=MODALIDADE, semente=semente, numero=indice)
        progresso = feitos_gamao.medir(
            posicao,
            feitos_gamao.reproduzir(posicao, lances, nu_semente=semente, co_modalidade=MODALIDADE, motor=motor),
        )[MEDIDA_DO_TIPO[tipo]]
        meta = None
        if da_pessoa and progresso < p:
            meta = {"tipo": tipo, "p": p, "progresso": progresso}
            if tipo == "gamao_escapar":
                meta["marcadas"] = marcadas_agora
        resposta = motor.buscar(
            modalidade=MODALIDADE,
            posicao=atual,
            dados=dados,
            nivel=NivelDeMotor.TEX,
            semente=_semente_da_vez(semente, indice + 1),
            meta=meta,
        )
        lances.append(",".join(resposta["movimentos"]))
        aplicada = motor.aplicar(
            modalidade=MODALIDADE, posicao=atual, movimentos=resposta["movimentos"], marcadas=marcadas_agora
        )
        atual, marcadas_agora = aplicada["posicao"], list(aplicada["marcadas"])
        indice += 1
        if aplicada["fatos"]["fim"] is not None:
            break
    return lances


def vetor(
    motor: JogadorGamao,
    *,
    ident: str,
    descricao: str,
    tipo: str,
    p: int,
    j: int,
    texto: str,
    marcadas: list[str] | None,
    semente: int,
    lances: list[str],
    caso_obrigatorio: str | None = None,
) -> dict[str, Any]:
    """Um vetor: a fita com os fatos de cada vez e o veredito que o juiz dá."""
    posicao: dict[str, Any] = {"jogo": "gamao", "posicao": texto}
    if marcadas:
        posicao["marcadas"] = marcadas
    chegada = _chegada(tipo, p, j)
    fita = [{"n": i + 1, "jogador": 1 if i % 2 == 0 else -1, "lance": lance} for i, lance in enumerate(lances)]
    try:
        passos = feitos_gamao.reproduzir(
            posicao, lances, nu_semente=semente, co_modalidade=MODALIDADE, motor=motor
        )
        erro = None
    except ValueError as e:
        # A fita torta: grava-se o que se reproduziu até o erro, sem fatos dali
        # em diante (o juiz a lê como `dado_invalido`).
        passos, erro = None, e
    if passos is not None:
        for entrada, passo in zip(fita, passos):
            entrada.update(
                dados=passo["dados"],
                fatos=passo["fatos"],
                marcadas=passo["marcadas"],
                marcadas_a_salvo=passo["marcadas_a_salvo"],
            )

    def medir_ate(quantos: int) -> dict[str, float]:
        if erro is not None:
            raise erro
        return feitos_gamao.medir(posicao, passos[:quantos])

    julgamento = julgar(chegada=LinhaDeChegada.de_dado(chegada), fita=fita, jogador=1, medir_ate=medir_ate)
    return {
        "id": ident,
        "de_vetor": descricao,
        "caso_obrigatorio": caso_obrigatorio,
        "co_jogo": "gamao",
        "co_modalidade": MODALIDADE,
        "nu_tipo_desafio": NUMERO_DO_TIPO[tipo],
        "co_tipo_desafio": tipo,
        "jogador": 1,
        "nu_semente": semente,
        "js_posicao_inicial": posicao,
        "lances": fita,
        "js_chegada": chegada,
        "esperado": {
            "veredito": julgamento.veredito,
            "feitos": dict(julgamento.feitos),
            "nu_lance_cumpre_desafio": julgamento.nu_lance_cumpre_desafio,
        },
    }


def _maximo_alcancado(motor, texto, marcadas, tipo, semente, lances) -> int:
    """O valor da medida do tipo ao fim de [lances]."""
    posicao = {"posicao": texto, "marcadas": marcadas}
    passos = feitos_gamao.reproduzir(posicao, lances, nu_semente=semente, co_modalidade=MODALIDADE, motor=motor)
    return feitos_gamao.medir(posicao, passos)[MEDIDA_DO_TIPO[tipo]]


def vetores_dos_tipos(motor: JogadorGamao) -> list[dict[str, Any]]:
    """Para cada tipo, um vetor que cumpre e um que não, na mesma posição.

    A semente é a 1ª (de 1 em diante) em que a pessoa, dirigida a uma meta alta,
    faz a medida andar em J jogadas: o que cumpre pede o que ela alcançou; o
    que não cumpre pede um a mais, com a mesma fita. ⚠️ Menos no `gamao_escapar`,
    em que P é o número de marcadas e não pode subir: lá o que não cumpre é OUTRA
    fita, com a pessoa jogando sem a meta, numa semente em que ela não salva as
    marcadas todas."""
    saida = []
    j = 4
    for tipo, (texto, marcadas) in POSICOES.items():
        alvo = len(marcadas) if marcadas else (7 if tipo == "gamao_pilha" else 6)
        for semente in range(1, 200):
            lances = jogar(motor, texto, marcadas, tipo, alvo, j, semente)
            alcancado = _maximo_alcancado(motor, texto, marcadas, tipo, semente, lances)
            # A medida tem de andar (sem vez nenhuma ela é 0), e a pilha, passar de 5.
            if alcancado > 0 and (tipo != "gamao_pilha" or alcancado > 5):
                break
        else:
            raise SystemExit(f"nenhuma semente fez a medida de {tipo} andar")
        saida.append(
            vetor(
                motor, ident=f"{tipo}-cumpre", tipo=tipo, p=alcancado, j=j, texto=texto, marcadas=marcadas,
                semente=semente, lances=lances,
                descricao=f"A pessoa alcança {MEDIDA_DO_TIPO[tipo]} = {alcancado} em até {j} jogadas: cumpre.",
            )
        )
        if tipo == "gamao_escapar":
            # P = as marcadas todas; a fita que não cumpre é a da pessoa sem meta
            # (`p = 0`: o `jogar` só dirige enquanto o progresso é menor que p).
            for outra in range(1, 200):
                sem_meta = jogar(motor, texto, marcadas, tipo, 0, j, outra)
                if _maximo_alcancado(motor, texto, marcadas, tipo, outra, sem_meta) < alcancado:
                    break
            else:
                raise SystemExit("nenhuma semente deixou uma marcada exposta")
            saida.append(
                vetor(
                    motor, ident=f"{tipo}-nao-cumpre", tipo=tipo, p=alcancado, j=j, texto=texto,
                    marcadas=marcadas, semente=outra, lances=sem_meta,
                    descricao=(
                        f"A pessoa joga sem pensar nas marcadas: em {j} jogadas não deixa as "
                        f"{alcancado} a salvo, e não cumpre."
                    ),
                )
            )
            continue
        saida.append(
            vetor(
                motor, ident=f"{tipo}-nao-cumpre", tipo=tipo, p=alcancado + 1, j=j, texto=texto,
                marcadas=marcadas, semente=semente, lances=lances,
                descricao=(
                    f"A mesma fita pede {MEDIDA_DO_TIPO[tipo]} = {alcancado + 1}: as {j} jogadas acabam "
                    "antes, e não cumpre."
                ),
            )
        )
    return saida


def vetores_dos_casos(motor: JogadorGamao) -> list[dict[str, Any]]:
    """Os casos que o contrato exige (`CASOS_OBRIGATORIOS`)."""
    saida = []

    # A pessoa presa no meio diante da reta final trancada do adversário: as
    # duas vezes dela passam sem jogada, e a janela de 2 jogadas se esgota.
    texto = _texto({6: 14}, {19: 2, 20: 2, 21: 2, 22: 2, 23: 2, 24: 2, 1: 3}, meio=(1, 0))
    lances = ["", "", ""]
    # O adversário também tem de jogar: pede-se a jogada dele ao Tex, com os
    # dados do dia (a pessoa fica sem jogada em qualquer rolada).
    semente = 7
    atual = texto
    for indice in range(3):
        dados = motor.rolar(modalidade=MODALIDADE, semente=semente, numero=indice)
        if indice % 2 == 1:
            busca = motor.buscar(
                modalidade=MODALIDADE, posicao=atual, dados=dados, nivel=NivelDeMotor.TEX,
                semente=_semente_da_vez(semente, indice + 1),
            )
            lances[indice] = ",".join(busca["movimentos"])
        atual = motor.aplicar(
            modalidade=MODALIDADE, posicao=atual, movimentos=feitos_gamao.movimentos_do_lance(lances[indice])
        )["posicao"]
    saida.append(
        vetor(
            motor, ident="sem-jogada-conta", caso_obrigatorio="sem_jogada_conta", tipo="gamao_tirar", p=1, j=2,
            texto=texto, marcadas=None, semente=semente, lances=lances,
            descricao=(
                "A pessoa está no meio, e a reta final do adversário está trancada: as duas vezes "
                "dela passam sem jogada, contam na janela, e o desafio de 2 jogadas não cumpre."
            ),
        )
    )

    # O adversário com uma pedra só, no último triângulo dele: na 1ª vez dele, ele
    # a tira e ganha. A fita acaba na 2ª vez, e a meta da pessoa "não deu".
    texto = _texto({13: 15}, {24: 1})
    semente = 3
    lances = jogar(motor, texto, None, "gamao_comer", 1, 4, semente)
    saida.append(
        vetor(
            motor, ident="fim-pelo-adversario", caso_obrigatorio="fim_pelo_adversario", tipo="gamao_comer", p=1,
            j=4, texto=texto, marcadas=None, semente=semente, lances=lances,
            descricao="O adversário tira a última pedra na 1ª vez dele: a partida acaba, e a meta não deu.",
        )
    )
    fim = saida[-1]

    # A marcada que começa no meio: a salvo quando entra e fica numa pilha.
    texto = _texto({6: 5, 8: 3, 13: 5, 24: 1}, J2_INICIAL, meio=(1, 0))
    for semente in range(1, 200):
        lances = jogar(motor, texto, ["m"], "gamao_escapar", 1, 4, semente)
        if _maximo_alcancado(motor, texto, ["m"], "gamao_escapar", semente, lances) >= 1:
            break
    saida.append(
        vetor(
            motor, ident="marcada-no-meio", caso_obrigatorio="marcada_no_meio", tipo="gamao_escapar", p=1, j=4,
            texto=texto, marcadas=["m"], semente=semente, lances=lances,
            descricao="A pedra marcada começa no meio, entra e fica a salvo: cumpre.",
        )
    )

    # A fita torta 1: a 1ª vez da pessoa com uma jogada que os dados não dão.
    texto_tipo, _ = POSICOES["gamao_comer"]
    saida.append(
        vetor(
            motor, ident="jogada-ilegal-com-os-dados", caso_obrigatorio="jogada_ilegal_com_os_dados",
            tipo="gamao_comer", p=1, j=4, texto=texto_tipo, marcadas=None, semente=1, lances=["13-12"],
            descricao="A 1ª vez anda um triângulo só, e nenhum dado deu 1 sozinho: dado inválido.",
        )
    )
    # A fita torta 2: uma vez depois de o adversário ter tirado a última pedra.
    saida.append(
        vetor(
            motor, ident="vez-depois-do-fim", caso_obrigatorio="vez_depois_do_fim", tipo="gamao_comer", p=1,
            j=4, texto=fim["js_posicao_inicial"]["posicao"], marcadas=None, semente=fim["nu_semente"],
            lances=[e["lance"] for e in fim["lances"]] + [""],
            descricao="A fita continua depois do fim da partida: dado inválido.",
        )
    )
    return saida


def documento() -> dict[str, Any]:
    """O arquivo inteiro, como ele deve ser gravado."""
    with JogadorGamao() as motor:
        vetores = vetores_dos_tipos(motor) + vetores_dos_casos(motor)
    return {
        "de_documento": (
            "Vetores do juiz do gamao (spec 014, T049; contracts/desafio-gamao.md §4): a fita com "
            "os fatos do motor, as medidas e o veredito. GERADO por "
            "scripts/gerar_vetores_juiz_gamao.py - nao edite a mao."
        ),
        "versao": 1,
        "versao_do_motor": contrato_gamao.versao_do_crate(),
        "casos_obrigatorios": list(CASOS_OBRIGATORIOS),
        "chaves_das_medidas": list(feitos_gamao.CHAVES_DAS_MEDIDAS),
        "vetores": vetores,
    }


def texto_do_documento(doc: dict[str, Any]) -> str:
    """O JSON com indentação e uma quebra de linha no fim (os bytes que o app
    compara por SHA-256)."""
    return json.dumps(doc, ensure_ascii=False, indent=1) + "\n"


def main() -> int:
    doc = documento()
    texto = texto_do_documento(doc)
    # As DUAS cópias saem da mesma execução, com os mesmos bytes (LF: `newline`
    # impede o Windows de converter, e o app compara por SHA-256).
    for destino in (DESTINO, COPIA_DO_APP):
        if destino == COPIA_DO_APP and not FRONTEND.is_dir():
            print(f"pulado (sem o repositório do app ao lado): {destino}")
            continue
        destino.write_text(texto, encoding="utf-8", newline="\n")
        print(f"escrito: {destino}")
    vereditos = [v["esperado"]["veredito"] for v in doc["vetores"]]
    print(f"{len(vereditos)} vetores: {vereditos.count('cumpriu')} cumprem, "
          f"{vereditos.count('nao_cumpriu')} nao, {vereditos.count('dado_invalido')} invalidos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
