"""Push do LANÇAMENTO DO GAMÃO (1.7.0): um aviso por idioma, nos cinco idiomas.

═══════════════════════════════════════════════════════════════════════════
O QUE ESTE SCRIPT FAZ
═══════════════════════════════════════════════════════════════════════════
Chama o `POST /v1/notificacoes/broadcast` uma vez por idioma (`pt`, `en`, `es`,
`de` e `fr`), cada uma com o seu texto: o FCM entrega o texto que recebe, e quem
sabe traduzir é o remetente. É o mesmo desenho do push do xadrez (1.6.0).

Cada chamada só chega a quem está nos DOIS tópicos:

* `todos_<idioma>` - o aparelho que lê o app naquele idioma;
* `novidades` - quem não desligou "Novidades" nos ajustes de notificação.

O toque abre a Home (`rota=/home`), que toda versão em campo conhece e onde
aparece o aviso de "versão nova disponível". Uma rota do gamão seria ignorada
pelas versões antigas, justamente as que precisam atualizar.

═══════════════════════════════════════════════════════════════════════════
COMO RODAR (no PowerShell, a partir de `arena-sagaz-backend/`)
═══════════════════════════════════════════════════════════════════════════
    # 1) ENSAIO - mostra os textos e o destino, e não envia nada:
    .venv\\Scripts\\python scripts\\push_lancamento_gamao.py --ambiente prd

    # 2) Envio no DES (chega só aos aparelhos de teste):
    .venv\\Scripts\\python scripts\\push_lancamento_gamao.py --ambiente des --enviar

    # 3) PRODUÇÃO - chega aos usuários (pede para digitar ENVIAR):
    .venv\\Scripts\\python scripts\\push_lancamento_gamao.py --ambiente prd --enviar

    # Só alguns idiomas, ou só uma loja:
    ... --idiomas de fr --plataforma android

O `X-Admin-Token` é pedido na tela e não aparece enquanto se digita. É o
`ADMIN_BROADCAST_TOKEN` do serviço da API no Railway, **diferente** entre `des`
e `prd` (inventário em `segredos/LEIA-ME.md`, na raiz do ecossistema).

⚠️ **Push enviado não se desfaz**, e rodar duas vezes avisa todo mundo duas
vezes. Por isso o padrão é o ensaio, e a produção pede a palavra ENVIAR.
"""
from __future__ import annotations

# `argparse` lê as opções da linha de comando; `getpass` pede o token sem
# mostrá-lo; `urllib` faz a chamada HTTP só com o que já vem no Python.
import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

# `Path(__file__).parents[1]` é a pasta `arena-sagaz-backend/`. Ela entra no
# `sys.path` para o `import api...` funcionar com o script chamado pelo caminho.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api.notificacoes.modelos import BroadcastRequest  # noqa: E402

# Os endereços da API, os mesmos de `config/dev.json` e `config/prod.json` do app.
URL_DA_API = {
    "des": "https://api-dev.arenasagaz.santiagodata.com",
    "prd": "https://api.arenasagaz.santiagodata.com",
}

# Para onde o toque leva (ver o cabeçalho do arquivo).
ROTA_DO_TOQUE = "/home"

# O tópico da categoria "Novidades" (o `topicoNovidades` do app).
TOPICO_NOVIDADES = "novidades"

# Os textos, um por idioma. Limites da API: título até 120 caracteres e corpo até
# 500; na bandeja do celular cabe bem menos, por isso são curtos.
# - O nome do jogo e o do app são os de cada idioma ("Sharp Arena" em inglês e
#   alemão, "Arène Sagace" em francês).
# - O Magno fica de fora: ele se recusa a jogar gamão.
# - Os nomes vão sem artigo, como nas fichas das lojas.
TEXTOS = {
    "pt": {
        "titulo": "🎲 O Gamão chegou na Arena Sagaz!",
        "corpo": "Role os dados contra Cacau, Pita e Tex. Nunca jogou? "
                 "O tutorial ensina do zero. Atualize o app e venha jogar!",
    },
    "en": {
        "titulo": "🎲 Backgammon has arrived at Sharp Arena!",
        "corpo": "Roll the dice against Cacau, Pita and Tex. Never played? "
                 "The tutorial starts from zero. Update the app and come play!",
    },
    "es": {
        "titulo": "🎲 ¡El Backgammon llegó a Arena Sagaz!",
        "corpo": "Tira los dados contra Cacau, Pita y Tex. ¿Nunca jugaste? "
                 "El tutorial enseña desde cero. ¡Actualiza la app y ven a jugar!",
    },
    "de": {
        "titulo": "🎲 Backgammon ist jetzt in Sharp Arena!",
        "corpo": "Würfle gegen Cacau, Pita und Tex. Noch nie gespielt? "
                 "Das Tutorial fängt bei null an. Aktualisiere die App und spiel mit!",
    },
    "fr": {
        "titulo": "🎲 Le Backgammon est arrivé dans l’Arène Sagace !",
        "corpo": "Lance les dés contre Cacau, Pita et Tex. Jamais joué ? "
                 "Le tutoriel part de zéro. Mets l’app à jour et viens jouer !",
    },
}


def montar_corpo(idioma: str, plataforma: str | None = None) -> dict:
    """Monta e valida o JSON de UMA chamada, para o [idioma] pedido.

    A validação usa o próprio `BroadcastRequest` da API: um texto longo demais ou
    um idioma fora da lista vira erro no ensaio, e não no meio do envio, com um
    idioma já entregue e os outros não.

    [plataforma] (`android` ou `ios`) restringe o aviso a uma loja.
    """
    corpo = {
        "titulo": TEXTOS[idioma]["titulo"],
        "corpo": TEXTOS[idioma]["corpo"],
        "idioma": idioma,
        "topicos": [TOPICO_NOVIDADES],
        "dados": {"rota": ROTA_DO_TOQUE},
    }
    if plataforma:
        corpo["plataforma"] = plataforma
    # `exclude_none=True` devolve só os campos preenchidos.
    return BroadcastRequest.model_validate(corpo).model_dump(exclude_none=True)


def enviar(url_base: str, token: str, corpo: dict) -> dict:
    """Faz o `POST` e devolve a resposta da API (o id da mensagem e o destino).

    O corpo vai como bytes UTF-8, e não como argumento de linha de comando: é o
    que impede o Windows de destruir os acentos.
    """
    requisicao = urllib.request.Request(
        f"{url_base}/v1/notificacoes/broadcast",
        data=json.dumps(corpo, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "X-Admin-Token": token,
        },
    )
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def main(argumentos: list[str] | None = None) -> int:
    """Mostra o plano e, só com `--enviar`, dispara. Devolve 0 se deu certo.

    [argumentos] existe para os testes; no uso normal vale a linha de comando.
    """
    # Um terminal em cp1252 não tem o 🎲: sem isto, o `print` quebraria.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    analisador = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    # Obrigatório de propósito: ninguém envia à produção por ter esquecido a opção.
    analisador.add_argument("--ambiente", choices=sorted(URL_DA_API), required=True)
    analisador.add_argument(
        "--idiomas", nargs="+", choices=list(TEXTOS), default=list(TEXTOS)
    )
    analisador.add_argument("--plataforma", choices=["android", "ios"], default=None)
    analisador.add_argument(
        "--enviar", action="store_true",
        help="dispara de verdade; sem isto, é só ensaio",
    )
    opcoes = analisador.parse_args(argumentos)

    # `dict.fromkeys` tira um idioma repetido (`--idiomas pt pt`), que avisaria
    # duas vezes. Todos os corpos são validados antes de o primeiro sair.
    idiomas = list(dict.fromkeys(opcoes.idiomas))
    corpos = {idioma: montar_corpo(idioma, opcoes.plataforma) for idioma in idiomas}

    url_base = URL_DA_API[opcoes.ambiente]
    print(f"Ambiente: {opcoes.ambiente.upper()}  ({url_base})")
    print(f"Loja: {opcoes.plataforma or 'as duas'}")
    for idioma, corpo in corpos.items():
        print(f"\n[{idioma}] {corpo['titulo']}\n     {corpo['corpo']}")

    if not opcoes.enviar:
        print("\nENSAIO: nada foi enviado. Para disparar, repita com --enviar.")
        return 0

    if opcoes.ambiente == "prd":
        print("\nIsto vai para os USUÁRIOS REAIS e não se desfaz.")
        if input("Digite ENVIAR para confirmar: ").strip() != "ENVIAR":
            print("Não confirmado: nada foi enviado.")
            return 1

    token = (
        os.environ.get("ADMIN_BROADCAST_TOKEN")
        or getpass.getpass(f"X-Admin-Token do {opcoes.ambiente.upper()}: ")
    ).strip()
    if not token:
        print("Sem token: nada foi enviado.")
        return 1

    for posicao, (idioma, corpo) in enumerate(corpos.items()):
        try:
            resposta = enviar(url_base, token, corpo)
        except urllib.error.HTTPError as erro:
            # A API recusou (token errado, por exemplo): este idioma não saiu.
            print(f"[{idioma}] RECUSADO - HTTP {erro.code}: "
                  f"{erro.read().decode('utf-8', 'replace')}")
            print("Faltam: --idiomas " + " ".join(idiomas[posicao:]))
            return 1
        except OSError as erro:
            # Rede ou tempo esgotado (`URLError` e `TimeoutError` são `OSError`).
            # O pedido pode ter chegado: repetir às cegas arriscaria avisar em dobro.
            print(f"[{idioma}] SEM RESPOSTA ({erro}): pode ter saído ou não. "
                  "Confira num aparelho antes de repetir este idioma.")
            depois = idiomas[posicao + 1:]
            if depois:
                print("Não saíram com certeza: --idiomas " + " ".join(depois))
            return 1
        # O destino devolvido é a conferência: `todos_<idioma>` e `novidades`.
        destino = resposta.get("condicao") or resposta.get("topico")
        print(f"[{idioma}] enviado - id {resposta.get('id_mensagem')} - destino: {destino}")
    print("\nPRONTO: todos os idiomas foram enviados. Não rode de novo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
