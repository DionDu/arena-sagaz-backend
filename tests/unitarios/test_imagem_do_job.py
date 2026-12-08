"""T018 - a imagem e o servico do JOB EM BATCH do Desafio do Dia (RF-DES-011a).

═══════════════════════════════════════════════════════════════════════════
POR QUE ESTES TESTES EXISTEM
═══════════════════════════════════════════════════════════════════════════

Nao ha Docker nesta maquina (conferido em 09/09/2026), entao NENHUM teste aqui
constroi imagem. O que eles fazem e diferente, e e o que da para provar sem
Docker: **ler os arquivos que descrevem a imagem** e falhar quando eles deixam
de dizer o que precisam dizer.

Isso cobre uma classe de defeito bem especifica - a que **nao da erro**:

  - alguem acrescenta `fastapi` ao `requirements_job.txt` "para reaproveitar um
    modelo Pydantic" e a imagem do job vira meia API;
  - alguem apaga a linha do portao de runtime do `Dockerfile.job` porque "o
    build estava lento", e a partir dai a calibracao do desafio pode sair de um
    adversario que nao e o adversario do aplicativo (RF-DES-018b);
  - alguem poe `espelho_laboratorio/` no `.dockerignore` para "enxugar a imagem
    da API", e o job perde a `.tflite` - o build continua verde, e o job so
    quebra no Railway, uma vez por dia, as 6 da manha;
  - alguem sobe o SQLAlchemy num `requirements` e esquece o outro, e o MESMO
    codigo passa a se comportar diferente conforme a imagem;
  - alguem copia o `railway.json` da API para o servico do job, e o Railway sobe
    uma SEGUNDA API - deploy verde, healthcheck verde, desafio nunca gerado.

⚠️ Nenhuma dessas linhas quebra teste nenhum hoje. E esse o ponto.

═══════════════════════════════════════════════════════════════════════════
O QUE ELES NAO PROVAM
═══════════════════════════════════════════════════════════════════════════

Que a imagem CONSTROI, e que o `ai-edge-litert` executa em `linux/amd64`. Isso
so o build no Railway responde, e e exatamente o que o portao dentro do
`Dockerfile.job` existe para fechar.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

# `parents[2]` sobe tres niveis a partir deste arquivo:
#   tests/unitarios/test_imagem_do_job.py -> tests/unitarios -> tests -> raiz
RAIZ = Path(__file__).resolve().parents[2]

DOCKERFILE_API = RAIZ / "Dockerfile"
DOCKERFILE_JOB = RAIZ / "Dockerfile.job"
REQUIREMENTS_API = RAIZ / "requirements_api.txt"
REQUIREMENTS_JOB = RAIZ / "requirements_job.txt"
RAILWAY_API = RAIZ / "railway.json"
RAILWAY_JOB = RAIZ / "railway.job.json"
DOCKERIGNORE = RAIZ / ".dockerignore"


# ═══════════════════════════════════════════════════════════════════════════
# Auxiliares de leitura
# ═══════════════════════════════════════════════════════════════════════════


def linhas_de_instrucao(dockerfile: Path) -> list[str]:
    """Devolve as linhas do Dockerfile que sao INSTRUCAO, sem os comentarios.

    Por que filtrar: os comentarios deste projeto sao longos e citam os proprios
    nomes que os testes procuram (`fastapi`, `uvicorn`, `tensorflow`). Um teste
    que procurasse o texto cru encontraria a explicacao de por que a coisa NAO
    entra e se auto-reprovaria - foi assim que os cadeados do BLOCO 1 quebraram
    antes de serem reescritos.
    """
    saida: list[str] = []
    for linha in dockerfile.read_text(encoding="utf-8").splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("#"):
            continue
        saida.append(limpa)
    return saida


def pacotes_declarados(requirements: Path) -> dict[str, str]:
    """Le um `requirements.txt` e devolve {nome em minusculas: versao}.

    Ignora comentarios, linhas vazias e as diretivas `-r outro.txt`. Aceita so a
    forma `pacote==versao`, que e a unica usada neste repositorio - e se alguem
    escrever `pacote>=versao`, o teste de versoes casadas abaixo acusa, o que e
    o comportamento desejado (faixa de versao nao e reproduzivel).
    """
    achados: dict[str, str] = {}
    for linha in requirements.read_text(encoding="utf-8").splitlines():
        limpa = linha.strip()
        if not limpa or limpa.startswith("#") or limpa.startswith("-"):
            continue
        if "==" not in limpa:
            achados[limpa.lower()] = ""
            continue
        nome, versao = limpa.split("==", 1)
        achados[nome.strip().lower()] = versao.strip()
    return achados


def padroes_do_dockerignore() -> list[str]:
    """Os padroes ativos do `.dockerignore`, sem comentarios nem linhas vazias."""
    return [
        linha.strip()
        for linha in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if linha.strip() and not linha.strip().startswith("#")
    ]


# ═══════════════════════════════════════════════════════════════════════════
# 1. Os arquivos existem
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "caminho",
    [DOCKERFILE_JOB, REQUIREMENTS_JOB, RAILWAY_JOB],
    ids=["Dockerfile.job", "requirements_job.txt", "railway.job.json"],
)
def test_os_tres_arquivos_do_job_existem(caminho: Path) -> None:
    """Sem os tres, nao ha terceiro servico - so a intencao de ter um."""
    assert caminho.is_file(), f"faltando: {caminho.relative_to(RAIZ)}"


# ═══════════════════════════════════════════════════════════════════════════
# 2. O Dockerfile.job
# ═══════════════════════════════════════════════════════════════════════════


def test_a_base_de_RUNTIME_e_a_mesma_da_api() -> None:
    """Python 3.11-slim nos dois, e nao e gosto: quem manda e o `ai-edge-litert`.

    O runtime de inferencia publica wheel para `cp311` em `linux/amd64`; ele e a
    dependencia mais estreita do conjunto (`research.md` §R-03). Se um dia a base
    do job subir sozinha, o wheel deixa de resolver e o build quebra por um
    motivo que ninguem vai associar a esta linha.

    ⚠️ **O `FROM` que importa e o ULTIMO**, e ⛔ nao o primeiro. Desde 25/09/2026 o
    `Dockerfile.job` e multi-stage: o primeiro estagio e um `dart:stable` que
    compila o motor de damas, e ele ⛔ existe na imagem final. Ate ali este caso
    exigia um `FROM` unico, e foi ele que acusou a mudanca — corretamente, porque
    a pergunta que ele faz continua valendo; o que mudou foi onde ler a resposta.
    """
    froms_job = [ln for ln in linhas_de_instrucao(DOCKERFILE_JOB) if ln.startswith("FROM ")]
    froms_api = [ln for ln in linhas_de_instrucao(DOCKERFILE_API) if ln.startswith("FROM ")]
    assert froms_job, "o Dockerfile.job ficou sem nenhum `FROM`"
    assert froms_job[-1] == "FROM python:3.11-slim", (
        f"a base de runtime do job: {froms_job[-1]!r} (os estagios sao {froms_job})"
    )
    assert froms_job[-1] == froms_api[-1], (
        "as duas imagens deixaram de compartilhar a base de runtime: "
        f"API={froms_api[-1]} · job={froms_job[-1]}"
    )


# ═══════════════════════════════════════════════════════════════════════════
# ⛔ O MOTOR DE DAMAS DENTRO DA IMAGEM (25/09/2026)
# ═══════════════════════════════════════════════════════════════════════════
#
# Desde 25/09/2026 o job joga com o **motor Dart**, byte-identico ao que o
# aplicativo embarca — porque o gabarito precisa ser a partida que a CPU vai jogar
# no aparelho de quem resolve (`docs/investigacao_paridade_motores.md`). O binario
# da maquina do dono e um `.exe` de Windows, entao a imagem compila o dela.
#
# ⚠️ Os quatro casos abaixo travam as quatro partes disso, e cada um cobre um modo
# de falha diferente.


def test_um_estagio_compila_o_motor_de_damas() -> None:
    """🔒 O estagio `motor`, com o SDK do Dart, existe.

    ⛔ Sem ele a imagem sobe sem executavel, o job falha no primeiro lance de
    damas e o dia fica descoberto — com um erro que fala de compilar, dentro de
    uma imagem onde ninguem vai compilar nada a mao.
    """
    froms = [ln for ln in linhas_de_instrucao(DOCKERFILE_JOB) if ln.startswith("FROM ")]
    assert any(ln.startswith("FROM dart:") and " AS motor" in ln for ln in froms), (
        f"nenhum estagio compila o motor de damas. Os `FROM` sao: {froms}"
    )


def test_o_motor_e_compilado_PELO_PROGRAMA_QUE_CARIMBA() -> None:
    """🔒 `compilar_servidor_de_lances.dart`, e ⛔ um `dart compile` direto.

    ⛔ **E ele que carimba no binario o SHA-256 dos arquivos de `lib/`.** Um
    `dart compile exe` no lugar produziria um executavel que compila, roda e
    **abre a conversa afirmando um resumo velho** — e a trava de identidade
    passaria a proteger nada.
    """
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    compila = [ln for ln in instrucoes if ln.startswith("RUN ") and "dart " in ln]
    assert any("compilar_servidor_de_lances.dart" in ln for ln in compila), (
        "o estagio do motor deixou de usar `compilar_servidor_de_lances.dart`. "
        f"Comandos `dart` encontrados: {compila}"
    )
    assert not any(
        "dart compile" in ln and "compilar_servidor_de_lances" not in ln
        for ln in compila
    ), (
        "alguem trocou o programa que CARIMBA por um `dart compile` direto — o "
        "binario sairia sem o resumo dos fontes, e a trava de identidade do "
        "`jogador_dart.py` deixaria de provar coisa nenhuma."
    )


def test_o_executavel_atravessa_e_a_variavel_o_aponta() -> None:
    """🔒 O binario chega a imagem final, e o backend sabe onde ele esta.

    ⚠️ Sao **duas** coisas, e falhar em qualquer uma da o mesmo sintoma: o
    `COPY --from` traz o executavel, e o `ENV MOTOR_DART_DAMAS` e o que
    `motores/damas/jogador_dart.py` consulta primeiro. Sem a variavel ele
    procuraria o laboratorio vizinho, que ⛔ existe na nuvem.
    """
    instrucoes = " ".join(linhas_de_instrucao(DOCKERFILE_JOB))
    assert "COPY --from=motor" in instrucoes, (
        "o executavel compilado no estagio `motor` ⛔ atravessa para a imagem "
        "final — ela subiria sem motor nenhum."
    )
    assert "MOTOR_DART_DAMAS=" in instrucoes, (
        "falta o `ENV MOTOR_DART_DAMAS` apontando para o binario."
    )


def test_o_portao_do_motor_esta_no_build() -> None:
    """🔒 A linha que impede a imagem de JOGAR diferente do aplicativo.

    O irmao do portao do runtime de inferencia, e pela mesma razao escrita la: um
    comando avulso se roda uma vez e envelhece; o portao re-confere a cada imagem
    construida.

    ⛔ O risco que ele fecha ⛔ e "nao compilou" — isso falharia cedo e alto. E
    compilar, abrir e jogar **um pouco** diferente: o gabarito sairia de um
    adversario que nao e o adversario da pessoa, e nada no dado denunciaria. Foi
    exatamente o defeito de 25/09/2026.
    """
    portao = [
        ln
        for ln in linhas_de_instrucao(DOCKERFILE_JOB)
        if ln.startswith("RUN ") and "conferir_motor_dart.py" in ln
    ]
    assert portao, (
        "o Dockerfile.job perdeu o portao do motor de damas. Sem ele, uma imagem "
        "que joga diferente do aparelho chega ao Railway sem nada acusar."
    )


# ═══════════════════════════════════════════════════════════════════════════
# ⛔ O MOTOR DO PONTINHOS DENTRO DA IMAGEM (T093, 28/09/2026)
# ═══════════════════════════════════════════════════════════════════════════
#
# Os irmaos dos quatro casos acima, e existem pela mesma razao que o `CLAUDE.md`
# chama de "jogo novo entra nos cadeados": um cadeado com a lista escrita a mao
# fica verde e cego no dia em que o segundo jogo chega. O Pontinhos chegou.
#
# ⚠️ E aqui o defeito ⛔ da erro: o lance sai plausivel, a partida corre ate o
# fim, e a unica evidencia seria o gabarito nao ser seguivel lance a lance contra
# Cacau, Pita ou Tex.


def test_o_estagio_do_motor_compila_TAMBEM_o_do_pontinhos() -> None:
    """🔒 O mesmo estagio `dart:stable`, com o programa que CARIMBA.

    ⛔ Um `dart compile exe` no lugar produziria um executavel que compila, roda
    e **abre a conversa afirmando um resumo velho** - e a trava de identidade do
    `jogador_dart_pontinhos.py` passaria a proteger nada.
    """
    compila = [
        ln
        for ln in linhas_de_instrucao(DOCKERFILE_JOB)
        if ln.startswith("RUN ") and "dart " in ln
    ]
    assert any("compilar_servidor_de_lances_pontinhos.dart" in ln for ln in compila), (
        "o estagio do motor deixou de compilar o motor do Pontinhos. "
        f"Comandos `dart` encontrados: {compila}"
    )


def test_o_executavel_do_pontinhos_atravessa_e_a_variavel_o_aponta() -> None:
    """🔒 O binario chega a imagem final, e o backend sabe onde ele esta.

    ⚠️ Sem o `ENV MOTOR_DART_PONTINHOS` o backend procuraria o laboratorio
    vizinho, que ⛔ existe na nuvem - e a mensagem de erro mandaria compilar,
    dentro de uma imagem onde compilar ja foi feito.
    """
    instrucoes = " ".join(linhas_de_instrucao(DOCKERFILE_JOB))
    assert "servidor_de_lances_pontinhos /usr/local/bin/" in instrucoes, (
        "o executavel do Pontinhos ⛔ atravessa para a imagem final."
    )
    assert "MOTOR_DART_PONTINHOS=" in instrucoes, (
        "falta o `ENV MOTOR_DART_PONTINHOS` apontando para o binario."
    )


def test_o_portao_do_motor_do_pontinhos_esta_no_build() -> None:
    """🔒 A linha que impede a imagem de DECIDIR diferente do aplicativo.

    Ele refaz as 12 partidas da bancada de paridade aqui dentro, com a softmax
    gravada no arquivo - entao mede **so** o binario Dart desta imagem, e ⛔ a
    rede (essa e a pergunta do portao do runtime de inferencia, que roda antes).
    """
    portao = [
        ln
        for ln in linhas_de_instrucao(DOCKERFILE_JOB)
        if ln.startswith("RUN ") and "conferir_motor_dart_pontinhos.py" in ln
    ]
    assert portao, (
        "o Dockerfile.job perdeu o portao do motor do Pontinhos. Sem ele, uma "
        "imagem que decide diferente do aparelho chega ao Railway sem nada "
        "acusar."
    )


def test_o_job_instala_o_requirements_dele_e_nao_o_da_api() -> None:
    """Um `requirements` por imagem - a licao do `ipython` que nao cabia em 3.11."""
    instrucoes = " ".join(linhas_de_instrucao(DOCKERFILE_JOB))
    assert "requirements_job.txt" in instrucoes
    assert "requirements_api.txt" not in instrucoes, (
        "o Dockerfile.job passou a instalar a lista da API - as duas imagens "
        "voltaram a ser uma so"
    )


def test_o_portao_de_runtime_esta_no_build() -> None:
    """🔒 A linha que impede a imagem de calcular diferente do aplicativo.

    E a UNICA execucao em `linux/amd64` que o projeto tem: a maquina do dono nao
    tem Docker nem WSL. Ela precisa ser um `RUN` - um `CMD` ou `ENTRYPOINT` so
    rodaria na hora de executar, quando a imagem ruim ja estaria publicada.
    """
    portao = [
        ln
        for ln in linhas_de_instrucao(DOCKERFILE_JOB)
        if ln.startswith("RUN ") and "conferir_runtime_inferencia.py" in ln
    ]
    assert portao, (
        "o Dockerfile.job perdeu o portao da T001. Sem ele, uma versao nova do "
        "`ai-edge-litert` pode calibrar o desafio contra um adversario que NAO e "
        "o adversario que a pessoa enfrenta (RF-DES-018b), e nada denuncia."
    )
    assert "--runtime litert" in portao[0], (
        "o portao precisa conferir o runtime DA IMAGEM (`--runtime litert`); "
        f"encontrado: {portao[0]}"
    )


def test_o_portao_roda_depois_de_copiar_o_codigo() -> None:
    """Ordem importa: o script e a `.tflite` precisam ja estar dentro da imagem.

    Se o `RUN` do portao subisse para antes do `COPY . .`, ele falharia por
    arquivo faltando - um vermelho pelo motivo errado, que ensinaria a desligar
    o portao em vez de investigar.
    """
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    indice_copia = next(i for i, ln in enumerate(instrucoes) if ln.startswith("COPY . "))
    indice_portao = next(
        i for i, ln in enumerate(instrucoes) if "conferir_runtime_inferencia.py" in ln
    )
    assert indice_copia < indice_portao, (
        "o portao roda ANTES de o codigo entrar na imagem - ele vai falhar por "
        "arquivo faltando, nao por divergencia de numero"
    )


def test_o_job_nao_escuta_porta_nenhuma() -> None:
    """RF-DES-011a: sem porta, sem rota, sem healthcheck.

    O job e a API se falam pelo Postgres. Um `EXPOSE` ou um `uvicorn` no `CMD`
    seriam a primeira pedra de um caminho que a spec fechou de proposito.
    """
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    assert not [ln for ln in instrucoes if ln.startswith("EXPOSE")], (
        "o Dockerfile.job ganhou um EXPOSE - o job nao serve HTTP"
    )
    comandos = [ln for ln in instrucoes if ln.startswith(("CMD", "ENTRYPOINT"))]
    assert comandos, "o Dockerfile.job ficou sem CMD"
    for comando in comandos:
        assert "uvicorn" not in comando, f"o job virou servidor HTTP: {comando}"
        assert "PORT" not in comando, f"o job passou a ler $PORT: {comando}"
    assert any("job" in c for c in comandos), (
        f"o CMD nao aponta para o pacote `job`: {comandos}"
    )


def test_o_job_nao_roda_como_root() -> None:
    """Defesa em profundidade (MEL-01), igual a da API."""
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    usuarios = [ln for ln in instrucoes if ln.startswith("USER ")]
    assert usuarios, "o Dockerfile.job roda como root"
    assert usuarios[-1] != "USER root", f"ultimo USER: {usuarios[-1]}"


def test_o_pacote_job_e_executavel_por_modulo() -> None:
    """`python -m job` precisa achar um `__main__.py` - e o CMD da imagem."""
    assert (RAIZ / "job" / "__init__.py").is_file()
    assert (RAIZ / "job" / "__main__.py").is_file(), (
        "o CMD do Dockerfile.job e `python -m job`, e sem `job/__main__.py` isso "
        "falha no container, nao aqui"
    )


# ═══════════════════════════════════════════════════════════════════════════
# 3. O requirements_job.txt
# ═══════════════════════════════════════════════════════════════════════════


def test_o_runtime_de_inferencia_esta_preso_por_versao() -> None:
    """A versao medida pela T001 e a que vale - faixa de versao nao serve.

    `>=` deixaria o build de amanha instalar uma versao que ninguem comparou com
    o `tensorflow.lite` do aplicativo. O portao pegaria a divergencia, sim - mas
    so depois de alguem gastar um build descobrindo o porque.
    """
    pacotes = pacotes_declarados(REQUIREMENTS_JOB)
    assert "ai-edge-litert" in pacotes, "o job perdeu o runtime de inferencia"
    assert pacotes["ai-edge-litert"] == "2.2.0", (
        "a versao do `ai-edge-litert` mudou. Isso NAO e proibido - mas exige "
        "rodar `scripts/conferir_runtime_inferencia.py` e atualizar o registro "
        "em `docs/historico_decisoes.md`. Atualize este teste junto, "
        f"conscientemente. Encontrado: {pacotes['ai-edge-litert']!r}"
    )
    assert "numpy" in pacotes, "sem numpy nao ha como montar o tensor de entrada"


@pytest.mark.parametrize(
    "proibido, motivo",
    [
        ("fastapi", "o job NAO fala HTTP (RF-DES-011a)"),
        ("uvicorn", "o job NAO fala HTTP (RF-DES-011a)"),
        ("starlette", "o job NAO fala HTTP (RF-DES-011a)"),
        ("tensorflow", "a imagem RODA a rede, nao a treina - TF e o plano B"),
        ("tensorflow-cpu", "a imagem RODA a rede, nao a treina - TF e o plano B"),
        ("firebase-admin", "quem autentica pessoa e a API; o job nao ve ninguem"),
    ],
)
def test_o_que_nao_pode_entrar_na_imagem_do_job(proibido: str, motivo: str) -> None:
    """Cada linha aqui e uma fronteira que a spec desenhou - nao economia de MB."""
    assert proibido not in pacotes_declarados(REQUIREMENTS_JOB), (
        f"`{proibido}` entrou no requirements_job.txt: {motivo}"
    )


def test_a_api_nao_ganhou_o_runtime_de_inferencia() -> None:
    """O outro sentido da mesma fronteira, e o mais facil de esquecer.

    A API nunca abre a `.tflite`. Se o runtime aparecer na lista dela, alguem
    resolveu um erro de import no lugar errado - e a imagem enxuta de proposito
    (o comentario do `Dockerfile` diz isso desde 2026-07) engordou por engano.
    """
    assert "ai-edge-litert" not in pacotes_declarados(REQUIREMENTS_API)


def test_as_versoes_em_comum_nao_divergem_entre_as_duas_imagens() -> None:
    """🔒 O MESMO codigo nao pode se comportar diferente conforme a imagem.

    O job importa os *models* SQLAlchemy de `api/desafios/`. Duas versoes de
    SQLAlchemy no mesmo repositorio fariam o `INSERT` do job e o `SELECT` da API
    passarem por bibliotecas diferentes - e a divergencia apareceria como dado
    estranho no banco, nunca como erro de import.
    """
    api = pacotes_declarados(REQUIREMENTS_API)
    job = pacotes_declarados(REQUIREMENTS_JOB)

    divergentes = {
        nome: (api[nome], job[nome])
        for nome in set(api) & set(job)
        if api[nome] != job[nome]
    }
    assert not divergentes, (
        "pacotes com versoes diferentes nas duas imagens "
        f"(nome: API x job): {divergentes}"
    )


# ═══════════════════════════════════════════════════════════════════════════
# 4. O railway.job.json
# ═══════════════════════════════════════════════════════════════════════════


def test_o_servico_do_job_aponta_para_a_imagem_do_job() -> None:
    """Sem `dockerfilePath`, o Railway constroi o `Dockerfile` da API."""
    config = json.loads(RAILWAY_JOB.read_text(encoding="utf-8"))
    assert config["build"]["builder"] == "DOCKERFILE"
    assert config["build"]["dockerfilePath"] == "Dockerfile.job"


def test_terminar_e_sucesso() -> None:
    """`NEVER` e a diferenca entre um job e um servidor.

    Com `ON_FAILURE` ou `ALWAYS`, o container que termina o trabalho seria
    reiniciado - e o job rodaria em laco, gerando candidatos para sempre e
    queimando o teto do Railway.
    """
    config = json.loads(RAILWAY_JOB.read_text(encoding="utf-8"))
    assert config["deploy"]["restartPolicyType"] == "NEVER"


def test_o_job_nao_tem_healthcheck() -> None:
    """Healthcheck pressupoe porta; o job nao tem nenhuma (RF-DES-011a)."""
    config = json.loads(RAILWAY_JOB.read_text(encoding="utf-8"))
    assert "healthcheckPath" not in config["deploy"], (
        "o servico do job ganhou healthcheck - o Railway vai marcar como "
        "'nao saudavel' um job que simplesmente terminou o trabalho"
    )


def test_o_cron_existe_e_e_um_cron() -> None:
    """Quem acorda o job e o cron nativo do Railway (RF-DES-011a).

    ⚠️ O horario e cadencia de OPERACAO, nao regra de produto: RF-DES-011 diz
    que "a frequencia do job nao e a frequencia do desafio". Quem garante que
    nenhum dia fica descoberto e a folga de 7 a 30 dias da T038.
    """
    config = json.loads(RAILWAY_JOB.read_text(encoding="utf-8"))
    cron = config["deploy"].get("cronSchedule")
    assert cron, "o servico do job ficou sem cron - ninguem o acorda"
    # Cinco campos separados por espaco: minuto, hora, dia, mes, dia-da-semana.
    assert re.fullmatch(r"\S+( \S+){4}", cron), f"cron malformado: {cron!r}"


def test_os_dois_servicos_sao_arquivos_DIFERENTES() -> None:
    """🔒 O passo que nao da erro quando e esquecido.

    Se o servico do job for apontado para `railway.json`, o Railway sobe uma
    SEGUNDA API: deploy verde, healthcheck verde, e o desafio do dia nunca
    gerado. Este teste garante ao menos que os dois arquivos continuam dizendo
    coisas diferentes - a configuracao em si so existe na UI do Railway (o
    Config-as-code foi descontinuado, T049d), e por isso virou item do guia de
    producao da spec 009 (`specs/009-desafio-do-dia/guia-producao.md` §3).
    """
    api = json.loads(RAILWAY_API.read_text(encoding="utf-8"))
    job = json.loads(RAILWAY_JOB.read_text(encoding="utf-8"))
    assert api != job
    assert "healthcheckPath" in api["deploy"], (
        "a API perdeu o healthcheck - se os dois arquivos convergirem, o erro de "
        "apontamento no console deixa de ser detectavel"
    )
    assert api["deploy"]["restartPolicyType"] != job["deploy"]["restartPolicyType"]


# ═══════════════════════════════════════════════════════════════════════════
# 5. O .dockerignore, que serve as DUAS imagens
# ═══════════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize(
    "caminho, motivo",
    [
        ("espelho_laboratorio", "o job precisa da .tflite de 19,8 MB (RF-DES-148)"),
        ("scripts", "o portao de build roda scripts/conferir_runtime_inferencia.py"),
        ("motores", "e a camada que o job importa para jogar"),
        ("job", "e o codigo do proprio job"),
        (
            "dados",
            "guarda o acervo de posicoes de autoplay do Pontinhos (T049h) — e "
            "a nota historica do .dockerignore convida a exclui-lo por engano",
        ),
        ("requirements_job.txt", "e a lista que a imagem do job instala"),
    ],
)
def test_o_dockerignore_nao_barra_o_que_o_job_precisa(caminho: str, motivo: str) -> None:
    """🔒 A falha silenciosa mais cara desta tarefa.

    O Docker le o `.dockerignore` do CONTEXTO, nao do Dockerfile: as duas
    imagens compartilham a mesma lista. Alguem "enxugando a imagem da API"
    poderia excluir o espelho daqui - o build continuaria verde nas duas, e o
    job so quebraria no Railway, uma vez por dia, as 6 da manha.
    """
    padroes = padroes_do_dockerignore()
    barrados = [p for p in padroes if p.rstrip("/") == caminho.rstrip("/")]
    assert not barrados, (
        f"`{caminho}` esta no .dockerignore e nao pode estar: {motivo}. "
        f"Padrao encontrado: {barrados}"
    )


def test_o_log_do_job_sai_ENQUANTO_ele_roda() -> None:
    """🔒 Sem `PYTHONUNBUFFERED`, o painel do Railway fica em branco por 40 min.

    ⚠️ Fora de um terminal, o Python usa buffer de bloco no `stdout`: os `print()`
    ficam presos ate encher ~8 KB ou ate o processo terminar. Numa API isso passa
    despercebido; ⛔ **aqui a execucao cobre 7 dias e leva dezenas de minutos**, e
    um job sadio ficaria indistinguivel de um pendurado.

    ⚠️ E a assimetria seria pior que o silencio: `stderr` e de linha mesmo sem
    terminal, entao os `⛔` de erro apareceriam **ao vivo** e os `[job]` de
    sucesso so no fim - um log em que so as mas noticias chegam na hora.

    Aconteceu na primeira operacao real, em 10/09/2026.
    """
    ambiente = [
        ln for ln in linhas_de_instrucao(DOCKERFILE_JOB) if ln.startswith("ENV ")
    ]
    assert any("PYTHONUNBUFFERED" in ln for ln in ambiente), (
        "o Dockerfile.job perdeu `ENV PYTHONUNBUFFERED`. Sem ela o log do job so "
        f"aparece quando ele termina. ENVs encontradas: {ambiente}"
    )


# ═══════════════════════════════════════════════════════════════════════════
# 🔒 TODO MOTOR DART QUE O BACKEND ABRE ESTÁ NA IMAGEM (T110 da spec 010)
# ═══════════════════════════════════════════════════════════════════════════
#
# Os casos do Pontinhos lá em cima são a lista escrita à mão que o `CLAUDE.md`
# chama de "verde e cega": eles continuariam passando no dia em que o Quatro em
# Linha chegasse sem estágio na imagem. Aqui a lista sai do CÓDIGO: cada
# `motores/<jogo>/jogador_dart*.py` declara o nome do binário e a variável de
# ambiente que procura (os argumentos de `caminho_do_executavel`), e é a partir
# dessas declarações que se cobra o Dockerfile.

#: Os jogadores Dart do backend: um por jogo que joga pelo motor compilado.
JOGADORES_DART = sorted((RAIZ / "motores").glob("*/jogador_dart*.py"))


def _declaracao_do_jogador(arquivo: Path) -> tuple[str, str]:
    """`(variável de ambiente, nome do binário)` que o jogador procura.

    Lidos do texto, e não importando o módulo: o teste não deve depender de o
    executável existir nesta máquina.
    """
    texto = arquivo.read_text(encoding="utf-8")
    # `variavel_de_ambiente="MOTOR_DART_X"` e `nome_do_binario="servidor_..."`,
    # os dois argumentos nomeados de `caminho_do_executavel`.
    variavel = re.search(r'variavel_de_ambiente="([A-Z_]+)"', texto)
    binario = re.search(r'nome_do_binario="([a-z_]+)"', texto)
    assert variavel and binario, f"{arquivo.name} não declara variável e binário"
    return variavel.group(1), binario.group(1)


def test_o_controle_acha_os_tres_jogadores_dart() -> None:
    """Controle: a varredura enxerga os três motores, e não uma pasta vazia."""
    jogos = {arquivo.parent.name for arquivo in JOGADORES_DART}
    assert {"damas", "pontinhos", "quatro"} <= jogos, jogos


@pytest.mark.parametrize(
    "jogador", JOGADORES_DART, ids=[a.parent.name for a in JOGADORES_DART]
)
def test_todo_motor_dart_e_compilado_atravessa_e_e_apontado(jogador: Path) -> None:
    """🔒 Compilado PELO PROGRAMA QUE CARIMBA, copiado e apontado pela variável.

    ⚠️ Faltando qualquer um dos três, o job sobe na nuvem e falha no primeiro
    lance daquele jogo - às 6 da manhã, com o build verde.
    """
    variavel, binario = _declaracao_do_jogador(jogador)
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    texto = " ".join(instrucoes)
    # O programa que carimba e compila é o `bin/compilar_*.dart` do pacote
    # espelhado daquele jogo. ⚠️ Tirado do espelho, e não montado do nome do
    # binário: o das damas nasceu sem sufixo (`compilar_servidor_de_lances.dart`).
    pacote = RAIZ / "espelho_laboratorio" / "jogos" / f"jogo_{jogador.parent.name}"
    compiladores = [c.name for c in (pacote / "motor_dart" / "bin").glob("compilar_*.dart")]
    assert len(compiladores) == 1, compiladores
    assert any(
        ln.startswith("RUN ") and f"bin/{compiladores[0]}" in ln for ln in instrucoes
    ), f"o estágio do motor não compila `{binario}` pelo programa que carimba"
    assert f"/{binario} /usr/local/bin/{binario}" in texto, (
        f"o executável `{binario}` não atravessa para a imagem final"
    )
    assert f"{variavel}=/usr/local/bin/{binario}" in texto, (
        f"falta o `ENV {variavel}` apontando para o binário"
    )


@pytest.mark.parametrize(
    "jogador", JOGADORES_DART, ids=[a.parent.name for a in JOGADORES_DART]
)
def test_todo_motor_dart_tem_portao_depois_do_codigo(jogador: Path) -> None:
    """🔒 Um `RUN` de portão que abre ESTE jogador, depois do `COPY . .`.

    O portão é o script de `scripts/` que importa o módulo do jogador; ele tem
    de rodar como `RUN` (um `CMD` só rodaria com a imagem já publicada) e depois
    de o código entrar na imagem (antes, falharia por arquivo faltando).
    """
    modulo = f"motores.{jogador.parent.name}.{jogador.stem}"
    portoes = [
        script.name
        for script in (RAIZ / "scripts").glob("conferir_motor_dart*.py")
        if f"from {modulo} import" in script.read_text(encoding="utf-8")
    ]
    assert portoes, f"nenhum script de portão abre `{modulo}`"
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    indice_copia = next(
        i for i, ln in enumerate(instrucoes) if ln.startswith("COPY . ")
    )
    rodados = [
        i
        for i, ln in enumerate(instrucoes)
        if ln.startswith("RUN ") and any(p in ln for p in portoes)
    ]
    assert rodados, f"o Dockerfile.job não roda o portão {portoes}"
    assert all(i > indice_copia for i in rodados), (
        f"o portão {portoes} roda antes de o código entrar na imagem"
    )


ESPELHOS_DE_MOTOR = sorted((RAIZ / "espelho_laboratorio" / "jogos").glob("*/motor_dart"))


@pytest.mark.parametrize(
    "pasta", ESPELHOS_DE_MOTOR, ids=[p.parent.name for p in ESPELHOS_DE_MOTOR]
)
def test_o_lock_do_windows_nao_viaja_de_nenhum_motor(pasta: Path) -> None:
    """🔒 O `pubspec.lock` e o `.dart_tool/` de cada motor fora do Git e da imagem.

    O analisador do editor roda `pub get` sozinho ao abrir a pasta; um lock
    resolvido no Windows que chegasse ao build o faria falhar por um motivo que
    não tem nada a ver com o jogo.
    """
    relativo = pasta.relative_to(RAIZ).as_posix()
    gitignore = (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
    for lista, nome in ((padroes_do_dockerignore(), ".dockerignore"), (gitignore, ".gitignore")):
        for artefato in ("pubspec.lock", ".dart_tool/"):
            assert f"{relativo}/{artefato}" in lista, (
                f"falta `{relativo}/{artefato}` no {nome}"
            )


# ═══════════════════════════════════════════════════════════════════════════
# ⛔ O MOTOR DO XADREZ DENTRO DA IMAGEM (spec 012, T061)
# ═══════════════════════════════════════════════════════════════════════════
#
# O primeiro motor em Rust: dois estágios a mais (o carimbo, em Python, e a
# compilação, no Rust), e as mesmas três perguntas dos motores Dart - compila
# pelo caminho que carimba? atravessa com a variável? o portão está no build?

CRATE_DO_XADREZ = RAIZ / "espelho_laboratorio" / "jogos" / "jogo_xadrez" / "motor_rust"


def instrucoes_inteiras(dockerfile: Path) -> list[str]:
    """As instruções com as linhas continuadas (`\` no fim) juntadas numa só.

    O `cargo build` do xadrez vem quebrado em duas linhas; procurado linha a
    linha, o `CARIMBO_MOTOR_XADREZ` e o `--bin` ficariam em instruções
    diferentes e o teste não saberia que são o mesmo `RUN`.
    """
    saida: list[str] = []
    pendente = ""
    for linha in linhas_de_instrucao(dockerfile):
        if linha.endswith("\\"):
            pendente += linha[:-1].strip() + " "
            continue
        saida.append(pendente + linha)
        pendente = ""
    return saida


def canal_do_rust() -> str:
    """A versão do compilador que o crate pede (`rust-toolchain.toml`)."""
    texto = (CRATE_DO_XADREZ / "rust-toolchain.toml").read_text(encoding="utf-8")
    achado = re.search(r'^channel\s*=\s*"([^"]+)"', texto, re.M)
    assert achado, "o rust-toolchain.toml do xadrez nao declara o `channel`"
    return achado.group(1)


def test_o_rust_da_imagem_e_o_do_rust_toolchain_e_no_debian_do_job() -> None:
    """🔒 A versão do compilador da imagem é a do crate, e o Debian é o mais antigo.

    Outro compilador pode gerar outro binário dos mesmos fontes; e um binário
    compilado num Debian mais novo que o do job pediria uma glibc que o job não
    tem (`-bookworm`, ver o comentário do estágio).
    """
    canal = canal_do_rust()
    instrucoes = instrucoes_inteiras(DOCKERFILE_JOB)
    assert f"FROM rust:{canal}-slim-bookworm AS motor_xadrez" in instrucoes, (
        f"o estagio do xadrez tem de ser `rust:{canal}-slim-bookworm` (o canal do "
        f"rust-toolchain.toml). Os FROM sao: {[i for i in instrucoes if i.startswith('FROM ')]}"
    )
    assert f"ENV RUSTUP_TOOLCHAIN={canal}" in instrucoes, (
        "falta o `ENV RUSTUP_TOOLCHAIN` com o mesmo canal: sem ele o rustup baixa "
        "os alvos do Android que o rust-toolchain.toml pede"
    )


def test_o_carimbo_do_xadrez_sai_da_formula_do_backend_num_estagio_python() -> None:
    """🔒 O carimbo é calculado pela função que confere a abertura, e não em shell."""
    instrucoes = instrucoes_inteiras(DOCKERFILE_JOB)
    assert "FROM python:3.11-slim AS carimbo_xadrez" in instrucoes
    assert any(
        i.startswith("RUN ") and "compilar_motor_xadrez.py --so-o-carimbo" in i for i in instrucoes
    ), "o estagio do carimbo deixou de usar `compilar_motor_xadrez.py --so-o-carimbo`"
    assert not any("sha256sum" in i for i in instrucoes), (
        "uma segunda formula do resumo em shell e a segunda escrita que a trava existe para nao ter"
    )


def test_o_xadrez_e_compilado_com_o_carimbo_e_o_lock() -> None:
    """🔒 O `cargo build` recebe o carimbo e não resolve dependência nova."""
    # Desde a T909 da spec 014 são dois `cargo build` (o xadrez e o gamão): o
    # do xadrez é o que compila o binário dele.
    compila = [
        i for i in instrucoes_inteiras(DOCKERFILE_JOB)
        if i.startswith("RUN ") and "cargo build" in i and "servidor_de_lances_xadrez" in i
    ]
    assert len(compila) == 1, f"esperava um `cargo build` do xadrez, achei: {compila}"
    linha = compila[0]
    assert 'CARIMBO_MOTOR_XADREZ="$(cat /carimbo_xadrez.txt)"' in linha, (
        "o `cargo build` do xadrez saiu sem o carimbo: o executavel diria "
        "`sem_carimbo` e o portao o reprovaria"
    )
    for trecho in ("--release", "--locked", "--bin servidor_de_lances_xadrez"):
        assert trecho in linha, f"falta `{trecho}` no `cargo build` do xadrez"


def test_o_executavel_do_xadrez_atravessa_e_a_variavel_o_aponta() -> None:
    """🔒 O binário chega à imagem final, na variável que o jogador consulta."""
    from motores.xadrez.jogador_xadrez import VARIAVEL_DO_EXECUTAVEL

    instrucoes = " ".join(linhas_de_instrucao(DOCKERFILE_JOB))
    assert "COPY --from=motor_xadrez" in instrucoes
    assert f"{VARIAVEL_DO_EXECUTAVEL}=/usr/local/bin/servidor_de_lances_xadrez" in instrucoes


def test_o_portao_do_motor_do_xadrez_esta_no_build_depois_do_codigo() -> None:
    """🔒 O portão do xadrez roda, e roda depois de o código entrar na imagem."""
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    indice_copia = next(i for i, ln in enumerate(instrucoes) if ln.startswith("COPY . "))
    portao = [i for i, ln in enumerate(instrucoes) if ln == "RUN python scripts/conferir_motor_xadrez.py"]
    assert portao, "o Dockerfile.job perdeu o portao do motor do xadrez"
    assert indice_copia < portao[0]


def test_a_compilacao_local_do_xadrez_nao_vai_para_a_imagem() -> None:
    """🔒 O `build/` da máquina do dono (~90 MB, um `.exe`) fica fora do contexto."""
    padroes = padroes_do_dockerignore()
    assert "build/" in padroes
    assert "espelho_laboratorio/jogos/jogo_xadrez/motor_rust/target/" in padroes
    # E o crate em si continua entrando: sem ele o estágio do Rust não compila.
    assert not any(p.rstrip("/") in ("espelho_laboratorio", "espelho_laboratorio/jogos") for p in padroes)


# ═══════════════════════════════════════════════════════════════════════════
# O MOTOR DO GAMÃO DENTRO DA IMAGEM (spec 014, T909, F-18)
# ═══════════════════════════════════════════════════════════════════════════
#
# O 2º motor em Rust, compilado no MESMO estágio do xadrez, e as mesmas
# perguntas: compila pelo caminho que carimba? atravessa com a variável? o
# portão está no build, e depois do do xadrez?

CRATE_DO_GAMAO = RAIZ / "espelho_laboratorio" / "jogos" / "jogo_gamao" / "motor_rust"


def test_o_rust_do_gamao_e_o_mesmo_do_estagio() -> None:
    """🔒 O gamão compila no estágio do xadrez: o `rust-toolchain.toml` dele tem de
    pedir o mesmo canal, ou o binário sairia de outro compilador."""
    texto = (CRATE_DO_GAMAO / "rust-toolchain.toml").read_text(encoding="utf-8")
    achado = re.search(r'^channel\s*=\s*"([^"]+)"', texto, re.M)
    assert achado and achado.group(1) == canal_do_rust()


def test_o_gamao_e_carimbado_e_compilado_com_o_lock() -> None:
    instrucoes = instrucoes_inteiras(DOCKERFILE_JOB)
    assert any(
        i.startswith("RUN ") and "compilar_motor_gamao.py --so-o-carimbo > /carimbo_gamao.txt" in i
        for i in instrucoes
    ), "o carimbo do gamão deixou de sair da fórmula do backend"
    compila = [i for i in instrucoes if i.startswith("RUN ") and "servidor_de_jogadas_gamao" in i]
    assert len(compila) == 1, f"esperava um `cargo build` do gamão, achei: {compila}"
    assert 'CARIMBO_MOTOR_GAMAO="$(cat /carimbo_gamao.txt)"' in compila[0]
    for trecho in ("cargo build", "--release", "--locked", "--bin servidor_de_jogadas_gamao"):
        assert trecho in compila[0], f"falta `{trecho}` no `cargo build` do gamão"


def test_as_duas_compilacoes_rust_estao_no_mesmo_estagio_e_nesta_ordem() -> None:
    """🔒 O xadrez primeiro e o gamão depois, os dois no estágio `motor_xadrez`
    (nenhum `FROM` entre eles)."""
    instrucoes = instrucoes_inteiras(DOCKERFILE_JOB)
    inicio = instrucoes.index("FROM rust:" + canal_do_rust() + "-slim-bookworm AS motor_xadrez")
    xadrez = next(i for i, ln in enumerate(instrucoes) if "--bin servidor_de_lances_xadrez" in ln)
    gamao = next(i for i, ln in enumerate(instrucoes) if "--bin servidor_de_jogadas_gamao" in ln)
    assert inicio < xadrez < gamao
    assert not any(ln.startswith("FROM ") for ln in instrucoes[inicio + 1 : gamao])


def test_o_executavel_do_gamao_atravessa_e_a_variavel_o_aponta() -> None:
    from motores.gamao.jogador_gamao import NOME_DO_BINARIO, VARIAVEL_DO_EXECUTAVEL

    instrucoes = " ".join(linhas_de_instrucao(DOCKERFILE_JOB))
    assert f"/motor/gamao/motor_rust/target/release/{NOME_DO_BINARIO} /usr/local/bin/{NOME_DO_BINARIO}" in instrucoes
    assert f"{VARIAVEL_DO_EXECUTAVEL}=/usr/local/bin/{NOME_DO_BINARIO}" in instrucoes


def test_os_dois_portoes_rust_estao_no_build_nesta_ordem_depois_do_codigo() -> None:
    """🔒 A conferência do xadrez e, depois dela, a do gamão, as duas depois de o
    código entrar na imagem."""
    instrucoes = linhas_de_instrucao(DOCKERFILE_JOB)
    copia = next(i for i, ln in enumerate(instrucoes) if ln.startswith("COPY . "))
    xadrez = instrucoes.index("RUN python scripts/conferir_motor_xadrez.py")
    gamao = instrucoes.index("RUN python scripts/conferir_motor_gamao.py")
    assert copia < xadrez < gamao


def test_a_compilacao_local_do_gamao_nao_vai_para_a_imagem() -> None:
    padroes = padroes_do_dockerignore()
    assert "espelho_laboratorio/jogos/jogo_gamao/motor_rust/target/" in padroes
