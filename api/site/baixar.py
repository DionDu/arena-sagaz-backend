"""O ``/baixar``: um link só que leva cada celular para a loja certa.

Este módulo guarda a parte **pura** da rota (sem FastAPI, sem rede, sem disco):
decidir a loja pelo User-Agent, escolher o idioma pelo Accept-Language e montar
a página de escolha a partir do modelo ``site/baixar.html``. As rotas em si, e o
porquê de cada decisão (302, ``Vary``, iPad), estão em ``api/site/rotas.py``.

Separar assim deixa cada regra testável com uma chamada de função, sem subir
servidor nenhum.
"""
from __future__ import annotations

import html
import re
from urllib.parse import quote

from api.nucleo.idiomas import IDIOMAS_DO_APP

# ── As duas lojas ────────────────────────────────────────────────────────────
#
# Endereços https, e não `itms-apps://` nem `market://`: nos dois sistemas o https
# já abre o APP da loja quando ele está instalado, e continua funcionando (abre a
# loja no navegador) quando não está, ou quando o link é aberto num computador.
# Os esquemas próprios quebram com "endereço inválido" fora do celular certo.
#
# A App Store vai SEM o país na URL (nada de `/br/`): a Apple manda cada pessoa
# para a loja do país da conta dela. Com `/br/` fixo, um visitante de Portugal
# cairia na loja brasileira e veria "app indisponível no seu país".
#
# ⚠️ Os mesmos dois endereços estão também em `site/index.html` (STORE_APPLE e
# STORE_PLAY, no script da página). Se um app mudar de endereço, mudam os dois.
LOJA_APPLE = "https://apps.apple.com/app/id6790198320"
LOJA_PLAY = "https://play.google.com/store/apps/details?id=com.santiagodata.arenasagaz"

# ── A origem de cada instalação (decisão de 12/11/2026) ──────────────────────
#
# Cada link que nós espalhamos leva `?o=<origem>` (o story do dono, o card que o
# jogador compartilhou do desafio, o da partida). O `/baixar` REPASSA essa origem
# à loja, e quem conta as instalações por origem são as próprias lojas (Play
# Console e App Store Connect). Este servidor continua sem contar nem gravar nada.
#
# Só origens desta LISTA FECHADA passam. Qualquer outro valor é ignorado em
# silêncio (o link funciona do mesmo jeito, só sem a marcação): assim ninguém
# injeta texto arbitrário no endereço da loja, e o relatório das lojas não se
# enche de origens inventadas.
#
# ⚠️ O app (cards A e B) e a página do card do dia escrevem estes mesmos nomes.
# Mudar um aqui sem mudar lá faz a origem sumir dos relatórios, sem erro nenhum.
ORIGENS = frozenset({"story", "app-desafio", "app-partida"})

# O "provider token" (`pt`) da conta de desenvolvedor na Apple. A App Store só
# atribui a campanha (`ct`) quando o link traz os dois. Não é segredo: aparece em
# todo link de campanha público. Fica em App Store Connect → App Analytics →
# "Gerar link de campanha" (o número depois de `pt=`).
# Preenchido em 12/11/2026 com o número do link de campanha que o dono gerou
# (`...id6790198320?pt=129098190&ct=story&mt=8`). `None` desligaria a campanha:
# o iPhone iria para a loja SEM ela, como antes. A Google Play não precisa de
# nada parecido.
APPLE_PROVEDOR: str | None = "129098190"


def origem_valida(valor: str | None) -> str | None:
    """Devolve a origem se ela está na lista fechada; senão, ``None``.

    Aceita maiúsculas e espaços em volta (``" Story "`` vale ``story``): quem
    digita o link à mão erra assim, e não custa perdoar.
    """
    if not valor:
        return None
    limpo = valor.strip().lower()
    return limpo if limpo in ORIGENS else None


def com_origem(loja: str, origem: str | None) -> str:
    """Acrescenta a marcação de campanha ao endereço de UMA das duas lojas.

    - **Google Play:** o parâmetro ``referrer`` leva uma segunda query string
      *codificada dentro da primeira*: ``utm_source=story`` vira
      ``referrer=utm_source%3Dstory`` (o ``=`` de dentro precisa virar ``%3D``,
      senão a Play leria ``utm_source`` como parâmetro dela e descartaria).
    - **App Store:** ``pt`` (a conta) + ``ct`` (a campanha) + ``mt=8`` (o tipo
      de mídia "app", que a própria Apple põe nos links que gera). Sem o ``pt``
      preenchido, sai o endereço puro.

    ``origem`` ``None`` (ausente ou fora da lista) devolve ``loja`` intacto.
    """
    if origem is None:
        return loja
    if loja == LOJA_PLAY:
        # `quote` com safe="" codifica TAMBÉM o "=", que é o ponto todo.
        return f"{loja}&referrer={quote('utm_source=' + origem, safe='')}"
    if loja == LOJA_APPLE and APPLE_PROVEDOR:
        return f"{loja}?pt={APPLE_PROVEDOR}&ct={origem}&mt=8"
    return loja

# ── Detecção pelo User-Agent ─────────────────────────────────────────────────
#
# Regex (expressão regular) é um padrão de texto; `re.compile` prepara o padrão
# uma vez só, e `re.IGNORECASE` ignora maiúsculas/minúsculas.
#
# Por que procurar só o NOME DO APARELHO, e não o do navegador: a maioria dos
# cliques vem do navegador interno do Instagram, do Facebook e do Threads. Os
# User-Agents deles acrescentam "Instagram 337.0...", "FBAN/FBIOS", "FB_IAB",
# "Barcelona" (o Threads) etc., mas MANTÊM o "iPhone"/"Android" do sistema. Uma
# regra que exigisse "Safari" ou "Chrome" erraria justamente esses cliques.
#
# Nenhum User-Agent de iPhone contém "Android", e o de Android não contém
# "iPhone"; a ordem das perguntas só importa para aparelhos exóticos (o antigo
# Windows Phone se dizia as duas coisas), e nesses o iOS vence.
#
# ⚠️ O iPad moderno NÃO aparece aqui: desde o iPadOS 13 o Safari dele se
# apresenta como "Macintosh", idêntico a um Mac. Só o próprio navegador sabe a
# diferença (tela de toque), e por isso a página de escolha traz um script que
# cuida desse caso (ver `site/baixar.html`).
_RE_IOS = re.compile(r"iPhone|iPad|iPod", re.IGNORECASE)
_RE_ANDROID = re.compile(r"Android", re.IGNORECASE)


def loja_para(user_agent: str | None) -> str | None:
    """Devolve o endereço da loja do aparelho, ou ``None`` se não deu para saber.

    ``None`` cobre o computador, o iPad que se diz Mac, robôs (inclusive o que
    gera a prévia do link no WhatsApp, cujo User-Agent é só "WhatsApp/2.x A") e
    pedidos sem User-Agent. Nesses casos a rota mostra a página com os dois selos.
    """
    ua = user_agent or ""
    if _RE_IOS.search(ua):
        return LOJA_APPLE
    if _RE_ANDROID.search(ua):
        return LOJA_PLAY
    return None


# ── Idioma da página de escolha ──────────────────────────────────────────────

IDIOMAS = IDIOMAS_DO_APP
IDIOMA_PADRAO = "pt"

# Os idiomas que têm o selo oficial da App Store e do Google Play em
# `site/img/` (a imagem vem com o texto desenhado). Quem não tem, mostra o selo
# em inglês, para a página não ficar com imagem quebrada. Um selo novo entra aqui
# junto com o arquivo.
IDIOMAS_COM_SELO = ("pt", "en", "es")
IDIOMA_DO_SELO_DE_RESERVA = "en"


def escolher_idioma(accept_language: str | None) -> str:
    """Escolhe um idioma do app a partir do cabeçalho ``Accept-Language``.

    O cabeçalho é uma lista em ordem de preferência, cada item com um peso
    opcional ``q`` (de 0 a 1; sem ``q`` vale 1). Exemplo de um navegador em
    italiano que também lê inglês: ``it-IT,it;q=0.9,en;q=0.5`` → aqui dá ``en``,
    o primeiro idioma da lista que nós temos.

    Só a parte antes do hífen conta (``pt-BR`` e ``pt-PT`` são ``pt``; ``es-419``
    é ``es``). Nada que sirva, ou cabeçalho ausente → português.
    """
    candidatos: list[tuple[float, int, str]] = []
    for posicao, item in enumerate((accept_language or "").split(",")):
        partes = item.strip().split(";")
        idioma = partes[0].strip().lower().split("-")[0]
        peso = 1.0
        for parametro in partes[1:]:
            parametro = parametro.strip()
            if parametro.startswith("q="):
                try:
                    peso = float(parametro[2:])
                except ValueError:
                    peso = 0.0  # peso ilegível: trata como "não quero"
        if idioma in IDIOMAS and peso > 0:
            # Ordena por peso (maior primeiro, daí o sinal de menos) e, no
            # empate, pela posição na lista, que é a ordem que o navegador deu.
            candidatos.append((-peso, posicao, idioma))
    return min(candidatos)[2] if candidatos else IDIOMA_PADRAO


# ── A página de escolha (computador, iPad-como-Mac, robôs) ───────────────────
#
# Os textos ficam aqui, e não no modelo, porque a página é montada no SERVIDOR
# (um HTML pronto por idioma), sem o dicionário em JavaScript do site principal.
# Regras herdadas do site: nome da marca "Sharp Arena" em inglês, nada de
# travessão longo, só o hífen comum.
TEXTOS = {
    "pt": {
        "titulo": "Baixe a Arena Sagaz",
        "descricao": "Damas, Jogo da Velha, Pontinhos e Quatro em Linha contra quatro rivais. Escolha a loja do seu celular:",
        "alt_apple": "Baixe na App Store",
        "alt_play": "Disponível no Google Play",
        "link_site": "Conhecer a Arena Sagaz",
    },
    "en": {
        "titulo": "Get Sharp Arena",
        "descricao": "Checkers, Tic Tac Toe, Dots and Boxes and Four in a Row against four rivals. Pick your phone's store:",
        "alt_apple": "Download on the App Store",
        "alt_play": "Get it on Google Play",
        "link_site": "Discover Sharp Arena",
    },
    "es": {
        "titulo": "Descarga Arena Sagaz",
        "descricao": "Damas, Tres en Raya, Puntos y Cajas y Cuatro en Raya contra cuatro rivales. Elige la tienda de tu móvil:",
        "alt_apple": "Descárgalo en la App Store",
        "alt_play": "Disponible en Google Play",
        "link_site": "Conocer Arena Sagaz",
    },
    # Alemão e francês ainda em inglês (cópia): a tradução é a tarefa T077 da
    # spec 013.
    "de": {
        "titulo": "Get Sharp Arena",
        "descricao": "Checkers, Tic Tac Toe, Dots and Boxes and Four in a Row against four rivals. Pick your phone's store:",
        "alt_apple": "Download on the App Store",
        "alt_play": "Get it on Google Play",
        "link_site": "Discover Sharp Arena",
    },
    "fr": {
        "titulo": "Get Sharp Arena",
        "descricao": "Checkers, Tic Tac Toe, Dots and Boxes and Four in a Row against four rivals. Pick your phone's store:",
        "alt_apple": "Download on the App Store",
        "alt_play": "Get it on Google Play",
        "link_site": "Discover Sharp Arena",
    },
}


def montar_pagina(modelo: str, idioma: str, origem: str | None = None) -> str:
    """Preenche o modelo ``site/baixar.html`` para um idioma (e uma origem).

    O modelo marca cada lacuna como ``{{chave}}`` (chaves duplas, para não se
    confundir com as chaves do CSS). Cada valor passa por ``html.escape``, que
    troca ``<``, ``>``, ``&`` e aspas pelas formas seguras do HTML: os textos são
    nossos, mas o hábito evita que um apóstrofo futuro quebre um atributo. É ele
    também que escreve o ``&`` da marcação de campanha como ``&amp;``, a forma
    correta dentro de um atributo (o navegador a decodifica ao seguir o link).

    Com ``origem``, os dois selos levam a marcação: quem abriu o link no
    computador e tocou no selo também conta como vindo daquela origem.
    """
    valores = {
        **TEXTOS[idioma],
        "idioma": idioma,
        "idioma_selo": (
            idioma if idioma in IDIOMAS_COM_SELO else IDIOMA_DO_SELO_DE_RESERVA
        ),
        "loja_apple": com_origem(LOJA_APPLE, origem),
        "loja_play": com_origem(LOJA_PLAY, origem),
    }
    pagina = modelo
    for chave, valor in valores.items():
        pagina = pagina.replace("{{" + chave + "}}", html.escape(valor, quote=True))
    return pagina
