"""T009 - A CÓPIA AUTORIZADA do laboratório para dentro do backend (RF-DES-148).

═══════════════════════════════════════════════════════════════════════════
POR QUE O BACKEND PRECISA DE UMA CÓPIA
═══════════════════════════════════════════════════════════════════════════

O job em batch joga damas e Pontinhos no servidor para gerar e calibrar os
desafios. O motor de damas é o Python do laboratório (RF-DES-018) — ele existe,
está medido, e reimplementá-lo seria criar uma segunda fonte da verdade.

Só que **o Railway constrói a imagem a partir do repositório do backend**: o que
não estiver dentro dele não existe na nuvem. Uma dependência de caminho para
`../ia/` funciona na máquina do dono e **falha em produção**, com um `ImportError`
no meio da madrugada em que o desafio do dia deveria ter sido gerado.

Então entra aqui uma **cópia versionada**, exatamente como o app já faz com os
quinze arquivos do motor Dart de damas. ⚠️ **Um mecanismo, não dois**: os mesmos
dois cadeados — o que prova a paridade por SHA-256 e o que impede alguém de
trocar a cópia por uma dependência de caminho para outro repositório.

═══════════════════════════════════════════════════════════════════════════
CÓPIA AUTORIZADA, NÃO POSSE (RF-DES-149)
═══════════════════════════════════════════════════════════════════════════

⛔ **A fonte da verdade não muda de dono.** Ela continua sendo o código em `ia/`.
Este script **copia**; ele nunca é a origem de nada. Editar um arquivo dentro de
`espelho_laboratorio/` é sempre erro: a próxima execução o desfaz, e o cadeado
(`tests/unitarios/test_espelho_laboratorio.py`) acusa antes disso.

═══════════════════════════════════════════════════════════════════════════
COMO SE USA
═══════════════════════════════════════════════════════════════════════════

    cd D:\\Desenvolvimento\\arena-sagaz\\arena-sagaz-backend
    .venv\\Scripts\\python scripts\\espelhar_laboratorio.py            # copia e regrava o manifesto
    .venv\\Scripts\\python scripts\\espelhar_laboratorio.py --conferir  # só confere, não escreve

⚠️ Ele **precisa do `ia/` e do `arena-sagaz-frontend/` no disco**, então roda na
máquina do dono, nunca no CI. O CI usa o outro lado do mecanismo: o manifesto,
que viaja junto com a cópia.

⚠️ **Duas origens, e não uma** (ver ARQUIVOS_DO_APP): o motor de damas vem do
laboratório; o contrato de dificuldade do Pontinhos vem do **aplicativo**, porque
é lá que a política dele vive (R-20).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

# `parents[1]` sobe de `scripts/este_arquivo.py` para a raiz do backend.
RAIZ_BACKEND = Path(__file__).resolve().parents[1]
RAIZ_ECOSSISTEMA = RAIZ_BACKEND.parent
RAIZ_LABORATORIO = RAIZ_ECOSSISTEMA / "ia"
RAIZ_APP = RAIZ_ECOSSISTEMA / "arena-sagaz-frontend"

ESPELHO = RAIZ_BACKEND / "espelho_laboratorio"
CAMINHO_DO_MANIFESTO = ESPELHO / "MANIFESTO_HASHES.json"

VERSAO_DO_MANIFESTO = "1.0.0"
"""Sobe quando a **forma** do manifesto mudar, não quando um hash mudar."""


# ═══════════════════════════════════════════════════════════════════════════
# O QUE SE ESPELHA
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **A lista é escrita à mão, e é de propósito.** Espelhar `ia/` inteiro traria
# notebooks, datasets e modelos de treino para dentro da imagem que o Railway
# constrói — centenas de megabytes que o job nunca abre. Cada arquivo aqui está
# porque **alguma linha do job o importa**, direta ou indiretamente.
#
# ⚠️ **O caminho de destino repete o de origem**, e isso não é enfeite: o motor do
# laboratório se importa por caminho absoluto (`jogos.jogo_damas.motor.regras_damas`).
# Achatar a estrutura obrigaria a editar os imports — e um arquivo editado deixa
# de ser byte-idêntico, que é justamente o que o cadeado prova.
#
# Quem garante que a lista está completa NÃO é esta lista: é o teste do backend
# que **importa** o motor a partir do espelho. Faltando um arquivo, ele quebra.

ARQUIVOS_ESPELHADOS: tuple[str, ...] = (
    # ── A cadeia de pacotes (arquivos vazios, mas sem eles nada importa) ──
    "jogos/__init__.py",
    "jogos/jogo_damas/__init__.py",
    "jogos/jogo_damas/motor/__init__.py",
    "jogos/jogo_damas/tablebase/__init__.py",
    "jogos/jogo_damas/treino/__init__.py",
    "nucleo/__init__.py",
    # ── O motor de damas (RF-DES-018) ──
    "jogos/jogo_damas/motor/avaliacao_damas.py",
    "jogos/jogo_damas/motor/avaliacao_treinada_damas.py",
    "jogos/jogo_damas/motor/busca_damas.py",
    "jogos/jogo_damas/motor/empates_por_historico_damas.py",
    "jogos/jogo_damas/motor/especificacao_captura_damas.py",
    "jogos/jogo_damas/motor/explicacao_de_recusa_damas.py",
    "jogos/jogo_damas/motor/notacao_algebrica_damas.py",
    "jogos/jogo_damas/motor/politica_dificuldade_damas.py",
    "jogos/jogo_damas/motor/regras_damas.py",
    "jogos/jogo_damas/motor/tabuleiro_damas.py",
    "jogos/jogo_damas/motor/zobrist_damas.py",
    # ── A base de finais: a BUSCA a importa, e sem ela o motor não carrega ──
    # ⚠️ Só o CÓDIGO entra. Os dados da base (9,5 MB de `.gz`) NÃO: o job calibra
    # posições de abertura e meio-jogo, e quem a quiser um dia acrescenta os
    # dados aqui pelo mesmo mecanismo.
    "jogos/jogo_damas/tablebase/carregar_base_damas.py",
    "jogos/jogo_damas/tablebase/empates_declarados_damas.py",
    "jogos/jogo_damas/tablebase/indice_damas.py",
    "jogos/jogo_damas/tablebase/retrograda_damas.py",
    # ── As janelas: a avaliação treinada as importa de `treino/` ──
    # Ela mora em `treino/` por história (dezoito arquivos já a importavam de
    # lá), não por pertencer ao treino. O comentário está no próprio arquivo.
    "jogos/jogo_damas/treino/janelas_damas.py",
    # ── O logger, que `retrograda_damas` usa ──
    "nucleo/log.py",
    # ── O motor do Pontinhos: as REGRAS e a CODIFICAÇÃO ──
    # ⛔ Nada aqui é reimplementado no backend (RF-DES-018b). A extração dos 12
    # canais tem BFS no grafo dual das caixas e é justamente o tipo de código que
    # uma segunda escrita erraria em silêncio: o tensor sairia plausível, a CNN
    # responderia, e o adversário do desafio seria outro.
    "jogos/jogo_pontinhos/__init__.py",
    "jogos/jogo_pontinhos/motor/__init__.py",
    "jogos/jogo_pontinhos/motor/tabuleiro_pontinhos.py",
    "jogos/jogo_pontinhos/motor/analisador_estrutural_pontinhos.py",
    # ── O contrato de damas e o seu manifesto (RF-DES-141/149) ──
    # O job LÊ o contrato em tempo de execução: é a declaração única dos
    # parâmetros de nível, e é ela que o motor consulta para saber o que é o
    # Sagaz. Sem o contrato dentro da imagem, o job não sabe jogar em nível
    # nenhum.
    "jogos/jogo_damas/contrato/__init__.py",
    "jogos/jogo_damas/contrato/contrato_damas.json",
    "jogos/jogo_damas/contrato/MANIFESTO_HASHES.json",
    # ── Os FONTES do motor Dart, que e quem joga de verdade (25/09/2026) ──
    #
    # ⛔ **Nao sao para rodar: sao para CONFERIR.** Desde 25/09/2026 o gabarito e
    # a regua sao jogados pelo executavel do motor Dart, e nao pelo port Python.
    # Um executavel e opaco - olhando para ele, ninguem sabe de que fontes veio.
    #
    # O executavel carrega um carimbo com o SHA-256 destes dezesseis arquivos
    # (gravado por `motor_dart/bin/compilar_servidor_de_lances.dart`), e o
    # backend recalcula o mesmo resumo a partir DESTAS copias na abertura do
    # processo. Divergiu, recusa a conversa.
    #
    # ⚠️ **E o que fecha a corrente ate o aparelho:** `paridade_motor_test.dart`
    # ja prova, por SHA-256, que os dezesseis arquivos do app sao byte-identicos
    # aos do laboratorio. Com o executavel preso aos mesmos dezesseis, o motor do
    # servidor e o motor do aparelho sao o mesmo codigo, e nao "a mesma versao".
    "jogos/jogo_damas/motor_dart/lib/avaliacao_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/avaliacao_treinada_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/bancada_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/base_empacotada_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/busca_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/consulta_base_finais_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/empates_declarados_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/empates_por_historico_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/espelho_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/explicacao_de_recusa_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/indice_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/oraculo_de_finais_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/politica_dificuldade_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/regras_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/retrograda_damas.dart",
    "jogos/jogo_damas/motor_dart/lib/tabuleiro_damas.dart",
    # ── ⛔ E O QUE COMPILA O EXECUTAVEL, desde 25/09/2026 ──────────────────
    #
    # Ate aqui o espelho levava so os fontes de `lib/`, para CONFERIR o carimbo
    # de um executavel compilado na maquina do dono. So que o Railway constroi a
    # imagem a partir deste repositorio, e o executavel de la e de Windows: o
    # job simplesmente nao tinha com que jogar na nuvem.
    #
    # ⚠️ **Com estes tres, a imagem compila o motor ela mesma** (ver
    # `Dockerfile.job`), e o binario Linux nasce carimbado com o SHA-256 dos
    # mesmos dezesseis arquivos de `lib/` que o aplicativo embarca. A corrente
    # nao afrouxa em lugar nenhum: quem carimba e o proprio
    # `compilar_servidor_de_lances.dart`, que tambem esta aqui.
    #
    # ⛔ **`pubspec.lock` NAO entra, de proposito.** Ele fixa versoes de
    # `dev_dependencies` resolvidas no Windows; o que o build precisa e de um
    # `pub get` que resolva na propria imagem. Um lock viajando daqui faria o
    # build falhar por um motivo que nao tem nada a ver com o motor.
    "jogos/jogo_damas/motor_dart/pubspec.yaml",
    "jogos/jogo_damas/motor_dart/bin/servidor_de_lances_damas.dart",
    "jogos/jogo_damas/motor_dart/bin/compilar_servidor_de_lances.dart",
    # ── O MOTOR DART DO PONTINHOS (T093, 28/09/2026) ───────────────────────
    #
    # ⛔ **A mesma corrente das damas, pelo mesmo motivo.** Ate 28/09/2026 a
    # politica de dificuldade do Pontinhos existia duas vezes - em Dart, no
    # aplicativo, e em Python, em `motores/pontinhos/politica.py` -, e as duas
    # divergiam no sorteador (Mersenne Twister × xorshift: mesma semente,
    # sequencias diferentes) e na ordem das listas sorteadas.
    #
    # ⚠️ **E aqui a divergencia ⛔ dava erro**: o lance saia plausivel, a partida
    # corria ate o fim, e a unica evidencia seria o gabarito do desafio nao ser
    # seguivel lance a lance contra Cacau, Pita ou Tex.
    #
    # Os cinco arquivos de `lib/` sao os que o executavel carimba e os que o
    # aplicativo embarca (`paridade_motor_pontinhos_test.dart`); o `pubspec` e os
    # dois de `bin/` sao o que a imagem do job precisa para compilar o binario
    # Linux ela mesma, com o mesmo programa que compila na maquina do dono.
    #
    # ⛔ **A INFERENCIA nao esta aqui, e nao e esquecimento**: a CNN continua
    # rodando no `ai-edge-litert` deste backend, que ja tem prova de paridade
    # contra o runtime do aplicativo (`conferir_runtime_inferencia.py`, portao do
    # build). O que atravessa a fronteira sao os numeros da rede.
    "jogos/jogo_pontinhos/motor_dart/lib/analise_tabuleiro_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/lib/dificuldade_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/lib/encoding_cnn_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/lib/politica_dificuldade_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/lib/tabuleiro_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/pubspec.yaml",
    "jogos/jogo_pontinhos/motor_dart/bin/servidor_de_lances_pontinhos.dart",
    "jogos/jogo_pontinhos/motor_dart/bin/compilar_servidor_de_lances_pontinhos.dart",
    # ── O MOTOR DART DO QUATRO EM LINHA (spec 010, T103, 20/10/2026) ───────
    #
    # ⚠️ **O primeiro jogo que já nasce sem segunda escrita.** O Quatro em Linha
    # não tem motor Python: o árbitro do servidor (`motores/quatro/`) só sabe as
    # regras, e quem escolhe lance é este pacote compilado - os onze arquivos de
    # `lib/` que o aplicativo embarca byte a byte
    # (`paridade_motor_quatro_test.dart`) e que o executável carimba.
    #
    # O `pubspec` e os dois de `bin/` são o que a imagem do job precisa para
    # compilar o binário Linux ela mesma. ⚠️ O carimbo gerado
    # (`_resumo_do_motor_quatro.g.dart`) NAO viaja: o compilador o reescreve no
    # build, a partir destes mesmos `lib/`, e um carimbo copiado daqui poderia
    # descrever outro conjunto.
    #
    # ⚠️ **E o contrato do jogo viaja junto**, do laboratório (que é a fonte; o
    # do app é cópia): as dimensões da modalidade e os números de cada nível
    # moram nele, e o executável o recebe por `--contrato`.
    "jogos/jogo_quatro/motor_dart/lib/ameacas_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/busca_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/catalogo_modalidades_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/contagem_posicoes_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/heuristica_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/medidas_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/modalidade_gravidade_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/politica_dificuldade_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/posicao_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/regiao_quatro.dart",
    "jogos/jogo_quatro/motor_dart/lib/regras_da_modalidade_quatro.dart",
    "jogos/jogo_quatro/motor_dart/pubspec.yaml",
    "jogos/jogo_quatro/motor_dart/bin/servidor_de_lances_quatro.dart",
    "jogos/jogo_quatro/motor_dart/bin/compilar_servidor_de_lances_quatro.dart",
    "jogos/jogo_quatro/contrato/contrato_quatro.json",
    # ── O MOTOR RUST DO XADREZ (spec 012, T060, 17/11/2026) ────────────────
    #
    # ⚠️ **O primeiro motor em Rust do servidor**, e o mesmo crate que o app
    # embarca (`libmotor_xadrez.so`): o executável `servidor_de_lances_xadrez`
    # é compilado dentro da imagem do job a partir DESTES arquivos (T061), e o
    # `ProcessoDart` recalcula o carimbo deles (`PADROES_RUST`,
    # `motores/nucleo/processo_dart.py`).
    #
    # Vai só o que a compilação lê: `src/` inteiro (com `src/bin/`, de onde sai
    # o executável), o `Cargo.toml`, o `Cargo.lock` (as versões travadas: sem
    # ele a imagem poderia baixar outra `cozy-chess`) e o `rust-toolchain.toml`
    # (a versão do compilador). ⛔ `tests/`, `target/` e os scripts de build do
    # app ficam de fora: nenhuma linha do job os abre.
    #
    # ⚠️ A lista é escrita à mão como as outras, e um `.rs` novo no laboratório
    # que não entre aqui é pego por `test_espelho_laboratorio.py` (a lista tem de
    # ser exatamente o que o `PADROES_RUST` acha no crate).
    "jogos/jogo_xadrez/motor_rust/Cargo.toml",
    "jogos/jogo_xadrez/motor_rust/Cargo.lock",
    "jogos/jogo_xadrez/motor_rust/rust-toolchain.toml",
    "jogos/jogo_xadrez/motor_rust/src/aleatorio.rs",
    "jogos/jogo_xadrez/motor_rust/src/avaliacao.rs",
    "jogos/jogo_xadrez/motor_rust/src/busca.rs",
    "jogos/jogo_xadrez/motor_rust/src/contrato.rs",
    "jogos/jogo_xadrez/motor_rust/src/despacho.rs",
    "jogos/jogo_xadrez/motor_rust/src/fatos.rs",
    "jogos/jogo_xadrez/motor_rust/src/ffi.rs",
    "jogos/jogo_xadrez/motor_rust/src/fim_de_partida.rs",
    # O modelo humano (T051c, motor 0.6.0, 18/11/2026): as características de
    # cada lance e o softmax inteiro do sorteio do erro.
    "jogos/jogo_xadrez/motor_rust/src/humano.rs",
    "jogos/jogo_xadrez/motor_rust/src/lib.rs",
    "jogos/jogo_xadrez/motor_rust/src/niveis.rs",
    "jogos/jogo_xadrez/motor_rust/src/posicao.rs",
    "jogos/jogo_xadrez/motor_rust/src/radar.rs",
    "jogos/jogo_xadrez/motor_rust/src/recusa.rs",
    "jogos/jogo_xadrez/motor_rust/src/relogio.rs",
    "jogos/jogo_xadrez/motor_rust/src/bin/servidor_de_lances_xadrez.rs",
    # O contrato do xadrez, do laboratório (a fonte; a do app é cópia), que o
    # executável recebe por `--contrato`, como no Quatro.
    "jogos/jogo_xadrez/contrato/contrato_xadrez.json",
    # A base adiantada (T047, 17/11/2026): 3 000 FEN equilibrados, um por
    # linha, só LF. O job sorteia dela as posições dos desafios (T073), e é a
    # mesma base que o app embarca (`assets/jogos/xadrez/`, T048): o FEN que vai
    # ao log tem de existir dos dois lados. O espelho é `-text`, e o manifesto
    # confere o SHA-256 dos bytes.
    "jogos/jogo_xadrez/posicoes/posicoes_adiantadas.txt",
    # ── O MOTOR RUST DO GAMÃO (spec 014, T044, 08/12/2026) ─────────────────
    #
    # ⚠️ **O 2º motor em Rust do servidor, no molde do xadrez**: o mesmo crate
    # que o app embarca (`libmotor_gamao.so`), do qual a imagem do job compila o
    # executável `servidor_de_jogadas_gamao` (T909) e cujo carimbo o backend
    # recalcula pelos mesmos `PADROES_RUST` (`motores/nucleo/processo_dart.py`,
    # sem nenhuma mudança no núcleo). É ele quem joga as 60 partidas da
    # calibração e o gabarito do desafio do gamão.
    #
    # Vai só o que a compilação lê: `src/` inteiro (com `src/bin/`), o
    # `Cargo.toml`, o `Cargo.lock` e o `rust-toolchain.toml`. ⛔ `tests/`,
    # `target/` e os scripts de build do app ficam de fora, como no xadrez.
    #
    # ⛔ **E NADA da `calibracao/` nem de `ia/ferramentas_externas/`**: ali mora a
    # conversa com o GNU Backgammon, que é GPL e fica SÓ no PC do dono, como
    # régua (RF-GAM-036). O cadeado `test_o_espelho_do_gamao_nao_traz_o_gnubg`
    # (em `test_espelho_laboratorio.py`) reprova qualquer arquivo de lá.
    "jogos/jogo_gamao/motor_rust/Cargo.toml",
    "jogos/jogo_gamao/motor_rust/Cargo.lock",
    "jogos/jogo_gamao/motor_rust/rust-toolchain.toml",
    "jogos/jogo_gamao/motor_rust/src/aleatorio.rs",
    "jogos/jogo_gamao/motor_rust/src/avaliacao.rs",
    "jogos/jogo_gamao/motor_rust/src/busca.rs",
    "jogos/jogo_gamao/motor_rust/src/contrato.rs",
    "jogos/jogo_gamao/motor_rust/src/corrida.rs",
    "jogos/jogo_gamao/motor_rust/src/dados.rs",
    "jogos/jogo_gamao/motor_rust/src/despacho.rs",
    "jogos/jogo_gamao/motor_rust/src/fatos.rs",
    "jogos/jogo_gamao/motor_rust/src/ffi.rs",
    "jogos/jogo_gamao/motor_rust/src/gerador.rs",
    "jogos/jogo_gamao/motor_rust/src/lib.rs",
    "jogos/jogo_gamao/motor_rust/src/meta.rs",
    "jogos/jogo_gamao/motor_rust/src/niveis.rs",
    # A escrita padrão internacional (T043a, motor 0.7.0): o GNU Backgammon ID e
    # a notação `8/5* 6/5` que o log e o banco guardam (data-model §2.0).
    "jogos/jogo_gamao/motor_rust/src/padrao.rs",
    "jogos/jogo_gamao/motor_rust/src/posicao.rs",
    "jogos/jogo_gamao/motor_rust/src/recusa.rs",
    "jogos/jogo_gamao/motor_rust/src/regras.rs",
    "jogos/jogo_gamao/motor_rust/src/relogio.rs",
    "jogos/jogo_gamao/motor_rust/src/retirada.rs",
    "jogos/jogo_gamao/motor_rust/src/vez.rs",
    "jogos/jogo_gamao/motor_rust/src/bin/servidor_de_jogadas_gamao.rs",
    # O contrato do gamão, do laboratório (a fonte; a do app é cópia), que o
    # executável recebe por `--contrato`, como o do xadrez. ⚠️ Ele fica na MESMA
    # posição relativa ao crate que no laboratório: o `ffi.rs` o lê, só no
    # teste, por `include_str!("../../contrato/contrato_gamao.json")`.
    "jogos/jogo_gamao/contrato/contrato_gamao.json",
    # Os três arquivos de vetores (T045): os dados e a abertura, as jogadas da
    # CPU e as dicas, e a escrita padrão. O portão da imagem
    # (`scripts/conferir_motor_gamao.py`, T909) e o pytest os refazem pelo
    # executável (a 3ª ponta de SC-002). ⚠️ Moram no espelho, e não numa cópia à
    # mão em `contratos/` como os do xadrez: assim o mesmo mecanismo os copia e o
    # mesmo manifesto os confere, e um vetor regerado no laboratório chega aqui no
    # próximo espelhamento, sem ninguém lembrar.
    "jogos/jogo_gamao/vetores/vetores_dados_gamao.json",
    "jogos/jogo_gamao/vetores/vetores_paridade_gamao.json",
    "jogos/jogo_gamao/vetores/vetores_padrao_gamao.json",
)


# ═══════════════════════════════════════════════════════════════════════════
# O QUE VEM DO APLICATIVO, E NÃO DO LABORATÓRIO
# ═══════════════════════════════════════════════════════════════════════════
#
# ⚠️ **A fonte da verdade de cada jogo está num lugar diferente, e isso é
# deliberado** (R-20). No damas, a política de dificuldade vive no Python do
# laboratório e o contrato é **gerado** dela. No Pontinhos, ela vive em **Dart**,
# no enum `Dificuldade` do **motor Dart** (`jogo_pontinhos/motor_dart/lib/
# dificuldade_pontinhos.dart`, que o aplicativo embarca byte a byte desde a
# T093) — o aplicativo é a origem, e o contrato é a declaração dela.
#
# Então o espelho tem duas origens. ⛔ Não "uniformize": fingir que o Pontinhos
# vem do laboratório criaria uma segunda fonte de números de dificuldade, que é
# exatamente o que o contrato existe para impedir.
#
# ⚠️ Estes vão para a **raiz do espelho**, e não para dentro de `jogos/`: aquela
# subárvore é a estrutura de pacotes Python do laboratório, e o motor se importa
# por caminho absoluto dentro dela. Um JSON do app ali dentro seria mentira sobre
# de onde ele veio.

#: As PASTAS que vêm do aplicativo inteiras: `(origem no app, destino no espelho)`.
#:
#: ═══════════════════════════════════════════════════════════════════════════
#: ⛔ A BASE DE FINAIS — e é a do APLICATIVO, não a do laboratório
#: ═══════════════════════════════════════════════════════════════════════════
#:
#: Desde 25/09/2026 o Magno do servidor consulta a base de finais, como o do
#: aparelho consulta: sem ela, os dois divergem em todo final de até 4 peças. E
#: ⛔ **tem de ser a mesma base**, não uma equivalente — é a mesma exigência do
#: `.tflite` do Pontinhos logo abaixo, e pelo mesmo motivo.
#:
#: ⚠️ **A do laboratório NÃO serve.** `ia/dados/jogo_damas/` tem as 41 fatias
#: cruas de cada modalidade; o que viaja no APK tem 23 (metade sai por simetria
#: de cor, e cada uma é comprimida). Onde falta uma fatia a base responde
#: `foraDaBase` — *"não sei"* — e o motor **busca** em vez de responder. Ou seja:
#: a base crua daria MAIS base e ainda assim divergiria.
#:
#: ⚠️ São 9,5 MB entrando no Git, e é o mesmo preço declarado de RF-DES-148 que o
#: `.tflite` de 19,8 MB já paga: o Railway constrói a imagem a partir deste
#: repositório, e o que não estiver aqui dentro não existe na nuvem.
#:
#: ⚠️ **Pasta, e não arquivo a arquivo**, e a diferença importa: são 188 arquivos.
#: A lista escrita à mão dos outros existe para que apagar uma origem quebre o
#: espelho em vez de encolhê-lo em silêncio; aqui quem cumpre esse papel é o
#: **manifesto**, que guarda o SHA-256 de cada um dos 188 e é versionado — uma
#: fatia que sumisse apareceria no `git diff` dele.
PASTAS_DO_APP: tuple[tuple[str, str], ...] = tuple(
    (
        f"assets/jogos/damas/base_finais/{modalidade}_4",
        f"base_finais_damas/{modalidade}_4",
    )
    # ⚠️ As quatro modalidades, sempre. O rodízio publica qualquer uma delas, e
    # descobrir que falta a `casa` no dia em que ela sai é descobrir tarde.
    for modalidade in ("anglo", "brasileira", "casa", "portuguesa")
)


ARQUIVOS_DO_APP: tuple[tuple[str, str], ...] = (
    (
        "assets/jogos/pontinhos/contrato_dificuldade_pontinhos.json",
        "contrato_dificuldade_pontinhos.json",
    ),
    # ── A CNN do Pontinhos: os MESMOS arquivos que vão no aparelho ──
    #
    # ⚠️ RF-DES-018b não diz "um modelo equivalente": diz **o mesmo**. O job tem
    # de enfrentar o adversário que a pessoa enfrenta, e um `.tflite` diferente
    # — ainda que treinado igual — daria outro jogador.
    #
    # ⚠️ São 19,8 MB entrando no Git, e é o preço declarado de RF-DES-148: o
    # Railway constrói a imagem a partir deste repositório, e o que não estiver
    # aqui dentro não existe na nuvem.
    (
        "assets/jogos/pontinhos/modelos/"
        "pontinhos_pequeno_cnn_12canais_boxnetv4_oraculo_exato_refinamento2_8p3M.tflite",
        "modelos/"
        "pontinhos_pequeno_cnn_12canais_boxnetv4_oraculo_exato_refinamento2_8p3M.tflite",
    ),
    # O mapeamento diz qual neurônio de saída é qual traço. ⚠️ A ordem é a
    # varredura canônica da matriz, que INTERCALA H_ e V_; a ordem alfabética
    # inutilizaria 28 das 31 predições, e já inutilizou uma vez.
    (
        "assets/jogos/pontinhos/ia_mappings/mapeamento_pequeno.json",
        "ia_mappings/mapeamento_pequeno.json",
    ),
    # O contrato de codificação: a fonte única sobre como o tabuleiro vira
    # tensor. ⚠️ **Este arquivo tem o SHA-256 travado no CI**, e é conferido
    # contra a cópia da API — a que vive em `gerador_dados/`. A cópia daqui é uma
    # terceira, dentro do espelho, e o manifesto é quem a trava.
    (
        "assets/jogos/pontinhos/contrato_codificacao_pontinhos.json",
        "contrato_codificacao_pontinhos.json",
    ),
)
"""Pares `(caminho no frontend, caminho dentro do espelho)`."""


def _origem(relativo: str) -> Path:
    """Onde o arquivo vive no laboratório."""
    return RAIZ_LABORATORIO / relativo


def _destino(relativo: str) -> Path:
    """Onde a cópia vive no backend — mesma estrutura, outra raiz."""
    return ESPELHO / relativo


def _todos_os_pares() -> list[tuple[Path, Path, str]]:
    """Todos os arquivos espelhados: `(origem, destino, caminho no espelho)`.

    Junta as duas origens numa lista só, para que copiar, conferir e manifestar
    percorram exatamente o mesmo conjunto. ⚠️ Três funções percorrendo listas
    separadas é como um arquivo acaba copiado e fora do manifesto — e o cadeado
    do outro lado não teria o que conferir.
    """
    pares = [(_origem(r), _destino(r), r) for r in ARQUIVOS_ESPELHADOS]
    pares += [(RAIZ_APP / o, _destino(d), d) for o, d in ARQUIVOS_DO_APP]

    # ⚠️ As pastas são expandidas **ordenadas por nome**: sem isso, o manifesto
    # sairia numa ordem diferente em cada sistema de arquivos e o `git diff` dele
    # acusaria mudança onde não houve.
    for origem_relativa, destino_relativo in PASTAS_DO_APP:
        origem = RAIZ_APP / origem_relativa
        if not origem.is_dir():
            raise SystemExit(
                f"PASTA DE ORIGEM AUSENTE: {origem}\n"
                "Ajuste PASTAS_DO_APP antes de espelhar."
            )
        for arquivo in sorted(origem.rglob("*")):
            if not arquivo.is_file():
                continue
            dentro = arquivo.relative_to(origem).as_posix()
            relativo = f"{destino_relativo}/{dentro}"
            pares.append((arquivo, _destino(relativo), relativo))
    return pares


def _sha256(caminho: Path) -> str:
    """SHA-256 dos **bytes** do arquivo, sem interpretar nada.

    Bytes, e não texto: interpretar como texto reintroduziria a tradução de fim
    de linha que este mecanismo existe para tornar irrelevante.
    """
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def copiar() -> list[str]:
    """Copia todos os arquivos declarados e devolve os que mudaram.

    Usa `shutil.copyfile`, que copia **os bytes** e não os metadados — nada de
    horário de modificação viajando junto e produzindo diferença onde não há.
    """
    mudaram: list[str] = []
    for origem, destino, relativo in _todos_os_pares():
        if not origem.exists():
            raise SystemExit(
                f"ORIGEM AUSENTE: {origem}\n"
                "A origem mudou de forma. Ajuste ARQUIVOS_ESPELHADOS ou "
                "ARQUIVOS_DO_APP antes de espelhar — copiar por adivinhação é "
                "pior que não copiar."
            )
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not destino.exists() or destino.read_bytes() != origem.read_bytes():
            shutil.copyfile(origem, destino)
            mudaram.append(relativo)
    return mudaram


def montar_manifesto() -> dict:
    """O manifesto de hashes do espelho inteiro (RF-DES-143a).

    É o **nível de CI** da conferência: qualquer repositório, sozinho, confere as
    suas cópias contra estes valores. ⛔ Sem carimbo de hora — ele é regerado e
    comparado, e uma hora dentro faria o arquivo diferir de si mesmo sempre.
    """
    return {
        "versao_do_manifesto": VERSAO_DO_MANIFESTO,
        "sobre": (
            "SHA-256 de cada arquivo copiado do laboratório para dentro do "
            "backend. A fonte da verdade continua sendo o código em ia/ - esta é "
            "uma cópia autorizada, não a posse (RF-DES-148/149). O cadeado "
            "tests/unitarios/test_espelho_laboratorio.py confere estes valores "
            "SEM precisar do ia/ no disco, e por isso NUNCA pula."
        ),
        "origens": [
            "ia/ (repositório arena-sagaz) - os motores (damas, Pontinhos, Quatro, xadrez, gamão) e os contratos deles",
            "arena-sagaz-frontend/ - o contrato de dificuldade do Pontinhos, cuja fonte da verdade é o Dart do aplicativo (R-20)",
        ],
        "como_atualizar": (
            "Não edite nada dentro de espelho_laboratorio/. Mexa no laboratório e "
            "rode, na máquina do dono: "
            ".venv\\\\Scripts\\\\python scripts\\\\espelhar_laboratorio.py"
        ),
        "arquivos": [
            {
                "caminho": relativo,
                "sha256": _sha256(destino),
                "tamanho_bytes": destino.stat().st_size,
            }
            for _, destino, relativo in _todos_os_pares()
        ],
    }


def escrever_manifesto() -> Path:
    """Grava o manifesto com fim de linha LF, em qualquer sistema.

    ⚠️ `newline=""` desliga a tradução do Python. No Windows, sem isso, cada
    quebra vira CR+LF e o arquivo passa a ter bytes diferentes em cada máquina —
    num arquivo cuja razão de existir é comparar bytes.
    """
    texto = json.dumps(montar_manifesto(), ensure_ascii=False, indent=2) + "\n"
    CAMINHO_DO_MANIFESTO.write_text(texto, encoding="utf-8", newline="")
    return CAMINHO_DO_MANIFESTO


def conferir() -> list[str]:
    """Compara o espelho com o laboratório e devolve as divergências.

    É o **nível local** da conferência (RF-DES-143a): só funciona onde o `ia/`
    está no disco. Quando ele não está, quem responde é o manifesto.
    """
    divergentes: list[str] = []
    for origem, destino, relativo in _todos_os_pares():
        if not destino.exists():
            divergentes.append(f"{relativo}  (falta no espelho)")
        elif not origem.exists():
            divergentes.append(f"{relativo}  (falta na origem: {origem})")
        elif origem.read_bytes() != destino.read_bytes():
            divergentes.append(f"{relativo}  (bytes diferentes)")
    return divergentes


def main() -> int:
    analisador = argparse.ArgumentParser(
        description="Copia do laboratório para espelho_laboratorio/ e regrava o manifesto."
    )
    analisador.add_argument(
        "--conferir",
        action="store_true",
        help="só compara com o laboratório; não escreve nada",
    )
    args = analisador.parse_args()

    for nome, raiz in (("LABORATÓRIO", RAIZ_LABORATORIO), ("APLICATIVO", RAIZ_APP)):
        if not raiz.is_dir():
            raise SystemExit(
                f"{nome} NÃO ENCONTRADO em {raiz}.\n"
                "Este script roda na máquina do dono, onde os três repositórios "
                "convivem. No CI, quem confere é o manifesto."
            )

    if args.conferir:
        divergentes = conferir()
        if divergentes:
            print("ESPELHO DIVERGENTE do laboratório:")
            for linha in divergentes:
                print(f"  {linha}")
            print("\nRode sem --conferir para atualizar.")
            return 1
        print(f"OK - os {len(_todos_os_pares())} arquivos do espelho conferem.")
        return 0

    mudaram = copiar()
    escrever_manifesto()

    print(f"espelho_laboratorio/  -  {len(_todos_os_pares())} arquivos")
    if mudaram:
        print(f"  {len(mudaram)} atualizado(s):")
        for relativo in mudaram:
            print(f"    {relativo}")
    else:
        print("  nada mudou (o manifesto foi regravado assim mesmo)")
    print(f"\nmanifesto: {CAMINHO_DO_MANIFESTO}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
