# Histórico de decisões — API (backend)

> **Onde está o histórico anterior a 21/07/2026:** em
> **`../ia/docs/historico_decisoes.md`**.
>
> Este arquivo nasceu vazio nessa data. O histórico antigo tinha ~160 KB e cerca
> de 95% dele era história do laboratório de IA (geração de dados, oráculo,
> arquitetura da CNN, rodadas de treino) — então foi junto com o laboratório
> quando ele saiu deste repositório. Fatiar aquele documento à mão para separar
> as poucas entradas de backend seria muito risco por muito pouco ganho: quem
> procura uma decisão antiga acha tudo lá, e a busca é a mesma.
>
> As entradas de backend que ficaram lá e vale conhecer:
> - **2026-07-13** — `co_anonimo` era coluna morta; removida das filhas (migração 0007)
> - **2026-07-12** — Redesenho do log de partidas/treino (migração 0006)
> - **2026-04-24** — Autenticação via Firebase Auth + limpeza da `api/` gerada por SpecKit
> - **2026-07-20** — Chama (sequência de dias) autoritativa no servidor, com fuso local

Daqui para a frente, **decisões de API entram aqui**. Cada entrada leva data,
contexto, decisão, alternativas consideradas e motivo.

---

## 2026-12-19 — A pedra marcada do gamão numa pilha de verdade (motor 0.8.0)

**Contexto.** No desafio de deixar a salvo, saía da pilha primeiro uma pedra não
marcada, e o dono viu a estrela trocar de pedra (`DECISOES-do-dono.md` §8zzzz136 do
aplicativo).

**Decisão.** Quem chega fica em cima, e sai a de cima. O motor escreve a marcada
coberta como `8+1` (uma pedra por cima dela). O job, o juiz e o painel só repassam esse
texto; quem o lê é o desenho (`desenho_gamao.py`). O espelho, o carimbo e os vetores do
juiz foram regerados. O banco não muda: a posição publicada só diz o lugar das marcadas,
que começam sozinhas, e os gabaritos já gravados continuam cumprindo.

**Alternativa recusada.** A marcada sempre no topo: uma pedra comum passando por cima
dela levaria a estrela embora.

---

## 2026-12-15 — O desafio do gamão nasce aprovado, e o quadro dele não tem o Magno (spec 014, T058)

**Contexto.** Desde 09/12 o gamão era o único jogo cujo desafio nascia `candidato`,
à espera do tabuleiro desenhado no painel (T085, feita). O dono decidiu que os
desafios são pré-aprovados também no gamão (`DECISOES-do-dono.md` §8zzzz110 do
aplicativo).

**Decisão.**
- `job/gravacao.JOGOS_QUE_NASCEM_CANDIDATOS` e
  `painel/repositorio.JOGOS_COM_APROVACAO_ADIADA` deixam de existir. Nenhum jogo
  nasce `candidato`, e `test_nenhum_jogo_nasce_candidato` prende isso pelo código.
- `conferir_portao_t050.py --jogo gamao` lê e resolve pela API um desafio de gamão,
  como no Quatro e no xadrez. `--com-curadoria` saiu.
- Os quatro candidatos do `des` foram aprovados pelo botão do painel.

**O que a trava escondia.** Sem ela, a condição (c) leu pela primeira vez o quadro de
um desafio de gamão, e ele vinha com o Magno, que não joga gamão (RF-GAM-303). Agora
`mascotes.FORA_DO_JOGO` diz quem não joga cada jogo, e a escada do gamão tem os dois
que não são o adversário. A alternativa era deixar para a T931, na fase 5, mas ela é
do aplicativo: a lista do quadro é montada aqui. Nos outros jogos a escada é a mesma,
linha a linha, e um teste compara.

**Também corrigido:** o aviso do `rodar_job_local.py` para o `prd` dizia que tudo
nascia `candidato` e passava por aprovação. Desde 02/10/2026 o desafio vai ao ar no
dia dele.

## 2026-12-15 - O gamão desenhado na Gestão do Desafio do Dia (spec 014, T085)

**Contexto.** A Gestão mostrava a posição e o gabarito do gamão em texto; os outros
jogos aparecem desenhados, e a fila que o dono joga precisa do painel completo
(`DECISOES-do-dono.md` §8zzzz110).

**Decisão.** Um desenho em SVG na própria API (`api/desafios/painel/desenho_gamao.py`):
a posição grande no cartão e, no gabarito e no raio-x de quem jogou, um tabuleiro por
vez, com os dados, o caminho de cada pedra e o × da comida. A lista em texto ficou
recolhida. Os dados de cada vez do raio-x vêm de uma consulta própria; a `SQL_LANCES`,
que o aplicativo também usa, não mudou.

**Alternativas.** Embutir o replay em Flutter (o `TabuleiroGamao` do app): a página
também é servida no Railway, onde não há Flutter nem o executável do motor. O risco de
dois desenhos divergirem fica coberto por `test_desenho_gamao_no_painel.py`, que lê as
medidas e as cores dos arquivos do aplicativo.

**Nenhuma regra.** A comida sai da diferença entre as duas posições gravadas, e a
pedra marcada do "escapar" só é seguida quando o executável refaz as vezes.

## 2026-12-09 — O portão do gamão: a condição (e) e o portão 3 (spec 014, T054)

**Contexto.** O `scripts/conferir_portao_t050.py --jogo <jogo>` é o portão de cada
jogo em adoção contra o `des` (as quatro condições da T050). O gamão chega com três
coisas que o portão não sabia tratar:
- a posição dele não tem `vez_de`;
- a régua tem só três personagens e o Magno nunca aparece;
- o desafio nasce `candidato` (§8zzzz101 item 2), e a API só serve `aprovado`.

**Decisão.**
- **(a)** A posição do gamão é cobrada pela chave `fen` e pelo GNU Backgammon ID,
  e não pelo `vez_de`. A vez está no fim do texto, e o job já a confere.
- **Uma condição a mais, só do gamão: (e).** Ela vale para todo desafio de gamão com
  dia (menos os descartados):
  - a régua com Cacau, Pita e Tex, com as 20 repetições do contrato, a Cacau e o Tex
    nas faixas e a Pita só registrada (§8zzzz105);
  - o gabarito **reproduzido pelo executável** com a semente, pelo mesmo
    `painel/gabarito_gamao.reproduzir` da curadoria;
  - o adversário nunca o Magno e diferente do da véspera, de qualquer jogo.
- **(c) sem `--com-curadoria`** confere o dia de hoje, como sem `--jogo`, e o
  relatório diz por quê. Com `--com-curadoria` (o portão 3), (c) lê e resolve um
  gamão **aprovado**, e (e) cobra um aprovado de cada tipo no ar (o `gamao_tirar`
  fica de fora). A opção só existe com `--jogo gamao`.
- **No quadro do gamão**, os mascotes esperados são os dois que não são o
  adversário, sem o Magno (R-18; a T931 os põe lá).
- **Os cadeados do gamão** passam de 6 para 9: a adoção 0 com a fila de 365 dias,
  a curadoria (T053) e a 1.6.1 (T911).
- **Um cadeado que pulava deixou de pular.** O caso "jogo em adoção sem publicação"
  de `test_adocao_nao_muda_a_fila.py` lia o editorial de verdade e pulava desde a
  T052. Ao entrar nos cadeados do gamão, ele reprovaria o portão (pular conta como
  vermelho, RF-DES-143a). Agora ele tira o editorial do gamão de mentira e vale
  para sempre.

**Medido contra o `des` em 09/12/2026, ainda na 0041, sem o schema `jogo_gamao`.**
`--jogo quatro` e `--jogo xadrez` saem com 0 (a prova da F-27). `--jogo gamao` sai
com 1, só em (a) e (e), por falta do gamão: é a prova de que ele reprova. Nas três
rodadas, a escrita foi desfeita.

**Alternativas.**
- Cobrar o gamão em (c) também no portão 2. Reprovaria sempre até a T085: a
  aprovação espera o tabuleiro desenhado, e a API não serve candidato.
- Reproduzir só o desafio de hoje. Um gabarito torto num dia que ninguém olhou é o
  que o portão existe para pegar, e reproduzir um leva segundos.

## 2026-12-09 — O gamão na curadoria: a lista de vezes reproduzida, e o desafio nascendo candidato (spec 014, T053)

**Contexto.** A curadoria (`api/desafios/painel/`) desenharia a posição do gamão
como um tabuleiro de damas, porque os dois gravam o formato `fen`. E o dono decidiu
(`DECISOES-do-dono.md` §8zzzz101 item 2) que aprova o gabarito do gamão só com o
tabuleiro desenhado no replay (fase 3, T085), e não pela lista em texto; um 2º
desenho, só para o painel, foi descartado lá.

**Decisão.**
- A posição do gamão sai **em lista** (`desenho.gamao_em_texto`): as pilhas de
  cada lado por triângulo, o meio, as tiradas, as marcadas e o GNU Backgammon ID.
- O gabarito sai como **lista de vezes** (`painel/gabarito_gamao.py`): quem jogou,
  os dados, a jogada no padrão e a posição depois. Ele é **reproduzido pelo
  executável** quando o executável está na máquina (a semente refaz os dados, o
  motor refaz as posições, o juiz confirma a meta na vez marcada), e a página diz
  "reproduzido", "DIVERGIU" ou "não reproduzido" (o Railway, cuja imagem da API
  não tem os motores Rust). Nunca levanta: a curadoria é a página que se abre
  quando algo está errado.
- **O desafio do gamão nasce `candidato`** (`job/gravacao.JOGOS_QUE_NASCEM_CANDIDATOS`),
  e não `aprovado` como os outros desde 02/10/2026: nascendo aprovado, a condição
  do portão 3 (`--com-curadoria`) seria vazia. As duas aprovações da curadoria (o
  botão e o "aprovar todos") deixam o gamão de fora no `WHERE`
  (`JOGOS_COM_APROVACAO_ADIADA`); a página esconde o botão e diz por quê. A T085
  tira o gamão das duas listas.
- ⚠️ **Consequência:** a API só serve `aprovado`, e o dia de um candidato conta
  como coberto para o job. Um dia de gamão fica sem desafio no app até o dono o
  aprovar. No `des` o gamão só entra pela sequência de tipos (a adoção dele é zero
  até existir aparelho na 1.7.0).

**Alternativas consideradas.** Deixar nascer aprovado e confiar no dono para não
aprovar (descartada: a condição do portão 3 ficaria vazia). Bloquear só na página
(descartada: o `POST` à mão, ou o "aprovar todos", passariam; quem recusa é o
banco). Reproduzir o gabarito no job e só mostrar aqui (descartada: o job já o
fez; a curadoria refazer é a prova independente que a RF-GAM-236 pede).

---

## 2026-12-09 — O gamão no job: caminho próprio de geração, a régua vinda da calibração (spec 014, T052 e o resto da T908)

**Contexto.** Nos outros jogos o job gera uma posição e uma solução, prova que a
partida acaba e mede a régua depois (os mascotes jogando 20 vezes). No gamão a
dificuldade não se mede depois: ela se **escolhe** antes, na sequência de dados
publicada (§8zzzz105). Medir pela régua comum mediria outras sequências de dados,
e não o desafio que vai ao ar.

**Decisão.**
- `job/gerador_gamao.py` (novo): `gerar_candidatos` desvia para ele quando o jogo
  do dia é o gamão, depois de escolher o tipo e o adversário como sempre (sem
  repetir o da véspera, nunca o Magno pelo editorial). Por tentativa: a posição, a
  calibração, o gabarito refeito vez a vez (os dados, o `gnubg_id` antes, a jogada
  no padrão e a posição depois, para o painel) e **o juiz julgando o gabarito com a
  semente** antes de aceitar. O `Candidato` ganhou o campo opcional
  `regua_da_calibracao`, que só o gamão preenche.
- `job/__main__.py`: com `regua_da_calibracao`, as três linhas da régua saem dela
  (a Cacau e a Pita, quantas das 20 repetições cumpriram; o Tex, 20 de 20, porque
  não tem acaso e joga uma vez), e a escada é a do contrato (só a Cacau e o Tex). Não
  há bancada, prova de término nem régua de novo.
- O carimbo do motor do gamão no desafio é `gamao-rust-<8 hex>`, dos arquivos do
  espelho, como o do xadrez (decifrável pela `tb904_motor`). O perfil, o motor e a
  versão do motor (`job/perfil.py`, `job/motor.py`, `versao_do_motor_de`) conhecem
  o gamão; a adoção o tem por último na tupla (deslocamento 2/3).
- A auditoria lê `jogo_gamao.vw002_jogada` (`co_movimentos`) e passa o
  `nu_semente` ao juiz; o replay do quadro (`api/desafios/quadro.py`) lê a mesma
  view, com `co_posicao_antes`. ⚠️ **As duas consultas exigem a migração 0042
  aplicada ANTES do deploy** (o `LEFT JOIN` num schema que não existe quebra a
  consulta de todos os jogos): é a ordem da T055.
- **A máquina da calibração saiu de `motores/gamao/calibrar_desafio_gamao.py` para
  `job/calibracao_gamao.py`.** A camada de motores não conhece desafio (RF-DES-165,
  `test_motores_nao_conhecem_desafio.py`), e o nome dela reprovava o cadeado desde
  a T051, sem ninguém ver: o recorte de testes da T051 não o incluía.
- `nu_lances_solucao` é o tamanho da fita **com os dois lados**, como nos outros
  jogos (a gravação confere a coluna contra o JSON); as jogadas da pessoa saem
  pela `lances_do_solucionador`.

**Alternativas consideradas.** Medir o gamão pela régua comum, com a bancada de
cada jogo (descartada: mediria sequências que não são a publicada). Gravar a régua
do Tex com uma execução só (descartada: o `data-model` pede 20 nas três linhas, e
as 20 do Tex seriam iguais). Carimbar com `rust_<versão>` (descartada: a
`tb904_motor` não o decifraria).

**Medido.** Os quatro tipos calibraram em dois dias seguidos, de 4 a 30 s por
candidato; `scripts/medir_variantes_do_editorial.py no-ar:gamao_trancar --com-regua
--dias=3` pôs 3 de 3 dias na escada em 30 s.

---

## 2026-12-09 — O desafio do gamão calibrado pela sequência publicada (spec 014, §8zzzz105 do app)

**Contexto.** A calibração da T051 media cada proposta em 20 sequências de dados
diferentes, com faixas por personagem, e nada fechava (os três personagens acertam
quase o mesmo na média). O dono observou que o desafio publicado tem uma sequência
fixa, e a medição por sequência (`scripts/medir_sequencias_desafio_gamao.py`)
mostrou que sequências em que o Tex cumpre e a Cacau quase não existem em quatro
dos cinco tipos.

**Decisão.** `job/calibracao_gamao.py` passa a buscar a sequência
boa: `buscar_sequencia` testa 60 candidatas na ordem sorteada pela semente da
receita; em cada uma, `medir_sequencia` joga o Tex uma vez (ele não tem acaso no
contrato) e, se ele cumpre, a Cacau 20 vezes na mesma sequência, variando só
`semente_das_escolhas` (`semente_das_repeticoes`). `e_boa`: o Tex cumpre e a Cacau
cabe na faixa dela. Publicada a 1ª boa, a Pita a repete para a régua. Sem boa,
`Busca.veredito`: o Tex em menos de 25% das candidatas é difícil demais, senão
fácil demais, e o `ajustar` de sempre. O `gamao_tirar` sai do rodízio (o código
fica). **O contrato não mudou:** o motor Rust valida o bloco `desafio`, e mudar as
chaves obrigaria a regerar os binários. Os campos ganham sentido novo (a faixa da
Cacau é o teto dela; a do Tex, "cumpre"; a da Pita, referência; `sequencias`, as
repetições). Nas posições reais, 68 de 72 calibrações fecharam, de 1 a 56 s cada.

**Alternativas.** Mudar o motor (sem garantia de fechar), calibrar só pelo Tex
(sem separar os personagens) e exigir a Pita no meio (quase nenhuma sequência
sobraria). O registro completo está em `DECISOES-do-dono.md` §8zzzz105 do app.

## 2026-12-09 — A 1.6.1 e o gamão: o mesmo destino no ingestor, e a posição na chave `fen` (spec 014, T911)

**Contexto.** A T048 pôs o ingestor do gamão em `api/sincronizacao/repositorio.py`,
que é código publicado. A T911 tem de provar que a 1.6.1 (a versão em campo) não
vê diferença nenhuma: nas partidas que ela sobe e no desafio que ela baixa.

**Decisão 1: a prova do ingestor é diferencial.** `scripts/fotografar_ingestor_da_main.py`
carrega o `repositorio.py` da `origin/main` pelo `git show`, passa por ele o corpo
exato da 1.6.1 nos cinco jogos (`tests/unitarios/corpos_da_1_6_1.py`, montado como o
`_montarPayload` da `main` do app) e grava cada comando SQL com os parâmetros em
`tests/dados/ingestor_1_6_1_na_main.json`. `test_ingestor_1_6_1.py` exige que o
ingestor desta branch execute os mesmos comandos, com os mesmos parâmetros e na mesma
ordem. A fotografia guarda também a outra travessia: a partida de gamão de um app
mais novo, no backend da `main`, é gravada sem o detalhe, com três avisos, e nunca é
recusada. **Alternativa descartada:** conferir a forma do corpo, campo a campo. Isso
provaria que o corpo é aceito, mas não que o destino dele é o mesmo.

**Decisão 2 (um defeito achado): o texto da posição do gamão vai na chave `fen`.**
A calibração gravava `{"jogo": "gamao", "posicao": texto}`, como dizia o contrato
`desafio-gamao.md` §1. Mas a API, no formato `fen`, serve `js_posicao_inicial["fen"]`
no `tabuleiro`. O desafio de gamão sairia com `tabuleiro` nulo, e a 1.6.1 recusa isso
como `DesafioInvalido`. Aí o app não chega à tela de atualizar, o dia impedido não é
gravado, e a chama cai num dia em que a pessoa não podia jogar. **O conserto ficou
do lado não publicado:** a calibração, o juiz (`feitos_gamao.texto_da_posicao`), o
gerador dos vetores do juiz (as duas cópias regeradas) e o medidor do app leem e
escrevem `fen`. A API não mudou uma linha. **Alternativa descartada:** ensinar a
`posicao_publicada` a ler `posicao` no gamão. Isso mexeria em código publicado para
servir uma chave que só o gamão teria. A chave `fen` é a do xadrez, e o item 14 da
folha de aval pediu o gamão "como o xadrez". Cadeado: `test_gamao_versao_antiga_1_6_1.py`.

## 2026-12-08 — A calibração do desafio do gamão: a máquina feita, as faixas sem fechar (spec 014, T051)

**Contexto.** O desafio do gamão é calibrado pela taxa de acerto dos três
personagens (D-22 da spec 014): Cacau ≤ 35%, Pita de 45% a 75%, Tex ≥ 85%, nas
mesmas 20 sequências de dados.

**Decisão.** `job/calibracao_gamao.py`: a peneira de posições por
tipo (geometria do texto, que só escolhe candidatas; quem decide é a medição pelo
motor), as 60 partidas (a pessoa dirigida à meta, o adversário jogando para vencer,
as duas buscas com a semente da vez de `ordem = índice + 1`, a fórmula do contrato),
a apuração pelas faixas do contrato, o ajuste que nunca volta a uma proposta já
medida (sem isso P oscilaria entre duas até o máximo), e a sequência publicada
sorteada entre as que o Tex cumpriu, com um sorteio separado do das sementes. Os
testes conferem que o veredito de cada tentativa é o do juiz, na mesma vez.

**O que a medição mostrou.** Com o motor 0.7.0, nenhuma de 180 calibrações fechou: os
três personagens dirigidos acertam quase o mesmo (a tabela está na R-30 da spec 014).
O desenho da busca dirigida (o avanço domina a nota) e o peso dos dados explicam. A
decisão de mudar o motor ou o critério é do dono, e fica pendente antes da T052.

**Alternativas.** (a) A semente da vez com `ordem = índice`: diferente do contrato e
do app, e a resposta do adversário mudaria entre a calibração e a partida de verdade.
(b) Ajustar alternando P e J sem lembrar as propostas medidas: oscila.

## 2026-12-08 — O juiz do gamão: a semente do dia entra no juiz, e a modalidade é a que o executável leu (spec 014, T049)

**Contexto.** Nos outros jogos a fita basta para reproduzir a partida: o lance é
legal ou não pela posição. No gamão não: a mesma jogada vale com uns dados e não
com outros, e os dados do desafio saem da semente do dia (`rolar(nu_semente, i)`
para a vez `i`, `contracts/desafio-gamao.md` §2).

**Decisão.**
1. `julgar_desafio` ganhou o parâmetro `nu_semente` (opcional, com default
   `None`). Só o gamão o lê, e sem ele o gamão recusa julgar com `ValueError`,
   antes de qualquer vez. Os outros quatro jogos não mudam.
2. `feitos_gamao.reproduzir` confere cada vez da fita contra as jogadas legais
   **com os dados daquela rolada** (pela posição final, então a mesma jogada em
   outra ordem vale). A fita com outros dados, a vez depois do fim e a vez com
   movimentos quando não havia jogada são `dado_invalido`, e nunca "não cumpriu".
3. A modalidade (`co_modalidade` do desafio, ou a da posição) é conferida contra
   as modalidades que o **executável anunciou na abertura**, e não contra um
   caminho de contrato no Python. É o que deixa a sonda entrar no juiz trocando só
   o executável (o teste da reta final de 5: a mesma fita cumpre no tradicional e
   não na sonda).
4. Os vetores (`contratos/vetores-juiz-gamao.json`, 15) são partidas jogadas pelo
   executável, com a pessoa pela busca dirigida à meta e o Tex do outro lado,
   geradas por `scripts/gerar_vetores_juiz_gamao.py`. Um teste confere que o
   arquivo é o que o gerador produz com o motor de hoje.

**Alternativas.** (a) Gravar os dados na fita e conferir só a legalidade: o app
poderia mandar dados quaisquer, e o desafio deixaria de ser o mesmo para todos.
(b) Ler a modalidade de `contrato_gamao.modalidades_declaradas()`: o default de
caminho fica preso na definição da função, e a sonda precisaria de um caminho
especial no juiz, que é o defeito que ela existe para achar.

## 2026-12-08 — Gamão no servidor: o 2º motor Rust, os vetores pelo espelho (spec 014, T044 e T045)

**Contexto.** O Desafio do Dia do gamão precisa que o servidor role os dados e
jogue exatamente como o aparelho. Como no xadrez, não há regra de gamão em Python:
o backend conversa com o executável `servidor_de_jogadas_gamao`, compilado do
mesmo crate que o app embarca.

**Decisão.**
- O espelho (`scripts/espelhar_laboratorio.py`) passa a levar o crate do gamão, o
  contrato e os **três arquivos de vetores** (dados, paridade e escrita padrão).
  ⛔ Nada da `calibracao/` nem de `ia/ferramentas_externas/`: o GNU Backgammon é
  GPL e fica só no PC do dono (cadeado `test_o_espelho_do_gamao_nao_traz_o_gnubg`).
- `motores/gamao/`: `contrato_gamao.py` (o único arquivo Python com o nome da
  modalidade), `jogador_gamao.py` (as três travas da abertura e as operações) e
  `vetores_gamao.py` (a 3ª ponta de SC-002). `scripts/compilar_motor_gamao.py` e
  `scripts/conferir_motor_gamao.py` (o portão da imagem, T909) no molde do xadrez.
- O 4º degrau (`NivelDeMotor.SAGAZ`, o Magno) nunca está na escada do gamão, nem
  se um contrato o escrevesse; o executável, pedido cru, responde `nivel_desconhecido`.

**Alternativas consideradas.** Copiar os vetores à mão para `contratos/`, como os
do xadrez. Rejeitada: o espelho já copia e confere por SHA-256, e um vetor regerado
no laboratório chega no próximo espelhamento, sem ninguém lembrar.

**Dois achados no caminho.**
1. A prova da F-25 (o espelho de antes byte-idêntico) pegou a cópia de trabalho do
   xadrez no laboratório em CRLF: o espelho trocaria os 19 fontes do xadrez por
   cópias com outro carimbo. Corrigido na origem com `-text` nos crates Rust
   (`.gitattributes` da raiz).
2. A sonda do gamão (reta final de 5) tem os pesos da avaliação zerados, menos o
   da corrida; Cacau contra Pita nela dura milhares de vezes (no tradicional, de 46
   a 132). Não é defeito de produção: o teste da sonda faz um lado andar o 1º
   destino legal, como o do laboratório.

## 2026-11-11 — ⛔ A auditoria do Desafio do Dia não conhecia o Quatro, e o job caía todo dia

**Contexto.** O job do Desafio do Dia terminava em erro todo dia, em `des` e
`prd` (no `prd`, pelo menos desde 09/11), com `TypeError: expected string or
bytes-like object, got 'NoneType'` em `motor_quatro._ler_lance`. O dia **era**
gerado e publicado (cada dia se confirma sozinho no `repositorio.py`); o que
caía era o **último passo**, a auditoria das resoluções, e o job saía com código
de erro. A mensagem dizia "a execução nem começou", o que confunde: o estouro
foi no passo 5, não nos três primeiros.

**Causa-raiz.** `SQL_FITA` (`job/auditoria.py`) juntava só as extensões de
jogada do Pontinhos (`co_aresta`) e das damas (`co_lance`). O Quatro não guarda
o lance escrito: guarda o tipo e a coluna (`jogo_quatro.vw002_jogada`). Então
**todo lance do Quatro chegava `NULL`** ao juiz. A irmã dela, `SQL_LANCES` do
replay (`api/desafios/quadro.py`), aprendeu o Quatro na T153; a auditoria ficou
de fora. Bastou a primeira resolução de Desafio do Dia do Quatro entrar na fila
(ordem por `dh_resolucao`) para o lote estourar nela, **todo dia**, e nenhuma
resolução, de jogo nenhum, foi auditada depois dela.

**Três camadas falharam juntas, e as três foram consertadas:**

1. **A consulta.** `SQL_FITA` ganhou o `LEFT JOIN jogo_quatro.vw002_jogada q` e
   o mesmo `CASE` do replay (`'s' || nu_coluna`). O `CASE` virou público
   (`LETRA_DO_LANCE_QUATRO_SQL`) e a auditoria **importa** o do quadro, em vez
   de copiar: são duas consultas e uma letra.
2. **O motor.** `_ler_lance` recusa lance que não é texto com `ValueError`. É a
   recusa que o juiz já traduz em **dado inválido** (divergente, "fita
   irreproduzível"), que era o que o comentário da `SQL_FITA` sempre prometeu
   para um `NULL`.
3. **O lote.** A docstring de `auditar_lote` prometia "uma resolução que estoura
   não derruba o lote", mas só o `AuditoriaImpossivel` era pego. Agora qualquer
   exceção conta como **impossível**, a resolução fica **pendente** (o defeito é
   do código, não da pessoa) e o rastro de pilha vai inteiro para o log.

**E uma quarta, que só apareceria depois das três.** A auditoria julgava com
`jogador = +1` fixo e com a fita nas **cores do app** (`nu_jogador` do log). O
gerador e o app julgam com `jogador = vez_de` e a fita nos **sinais do motor**
(`+1` = quem abriu a sequência). Nas damas e no Pontinhos as duas coisas
coincidem; no Quatro, quando a posição publicada tem um número **ímpar** de
lances, a pessoa (sempre o Jogador 1 do app) é o `-1` do motor. Consertado só o
`NULL`, todas essas resoluções sairiam **divergentes** para sempre, acusando
quem jogou. Agora `jogador_do_desafio` lê o `vez_de` (sem o campo, `+1`, como no
app) e `fita_nos_sinais_do_motor_quatro` multiplica o sinal da fita do Quatro
pelo `vez_de`. ⚠️ A tradução é **só do Quatro**: no Pontinhos o app põe a pessoa
como Jogador 2 quando a vez é do `-1`, e o log já sai no sinal do jogo.

**Alternativas consideradas.**
- *Montar a letra em Python, a partir do contrato* (`motores/quatro/contrato_quatro.py`):
  descartada porque criaria uma terceira cópia da tradução tipo→letra, e o
  cadeado `test_a_letra_do_lance_do_quatro_e_a_do_contrato` já amarra a do
  quadro ao contrato.
- *Só o `try/except` genérico no lote*: descartada sozinha. O job pararia de
  cair, mas toda resolução do Quatro ficaria pendente para sempre, sem ninguém
  notar.

**Efeito ao publicar.** As resoluções que ficaram pendentes desde a primeira do
Quatro são auditadas na próxima execução, de uma vez (lote de `LOTE_PADRAO`).
Se aparecer `divergentes` alto no Quatro, a próxima suspeita é a fita: a
`SQL_FITA` nunca tinha visto uma partida de verdade do Quatro.

**Cadeados.** `test_a_fita_une_a_coluna_dos_tres_jogos` (o SQL usa a view e o
mesmo `CASE` do replay), `test_lance_NULO_do_quatro_e_divergencia_de_DADO_e_nao_estouro`
(a regressão exata), `test_um_estouro_INESPERADO_tambem_NAO_derruba_o_lote`,
`test_a_resolucao_do_QUATRO_confere_pelo_lote` e
`test_no_QUATRO_a_pessoa_e_o_J1_do_app_mesmo_quando_e_o_menos_um_do_motor`
(a fita montada como o log a entrega).

---

## 2026-09-30 — `vitorias_por_jogo`: o CARIMBO DO JOGO passa a viajar com o número

**Contexto.** O dono venceu uma partida de **damas** e recebeu a conquista
*"100 vitórias no Pontinhos"*, tendo **11** vitórias reais no Pontinhos. Provado
no `des`: a conquista foi carimbada no mesmo microssegundo em que aquela partida
de damas terminou.

**O defeito é do lado do app, mas a raiz é uma assimetria daqui**, e é a mesma
forma do `nu_dias_jogados` (13/08/2026):

| | o total de vitórias | o detalhe por jogo |
|---|---|---|
| onde mora | `nu_vitorias`, coluna no servidor | dentro de `js_estado_local`, **só no aparelho** |
| viaja para um aparelho novo? | **sim** | **não** |
| reconstrução | acumulada por evento | **não existia** |

O log tem `co_jogo` em **cada** partida desde sempre, e ninguém perguntava. Numa
instalação nova o total chegava sem carimbo nenhum, e o app adivinhava por
subtração - *"o que não está atribuído a jogo nenhum só pode ser do Pontinhos"*,
verdade em 08/2026, quando havia um jogo só, falsa com três jogos e o desafio.

**Decisão.** `obter_progressao` passa a devolver `vitorias_por_jogo`, um mapa
`{co_jogo: n}` **derivado do log a cada leitura** - sem coluna nova, sem migração,
campo **aditivo** que apps antigos ignoram. É literalmente o molde do
`nu_dias_jogados`, e pelo mesmo motivo: guardar o número criaria uma segunda cópia
da mesma verdade, que é a origem do defeito que isto conserta.

```sql
SELECT co_jogo, count(*) FROM partida.vw001_partida
 WHERE id_usuario = :id
   AND co_modo = 'vs_cpu' AND co_status = 'concluida'
   AND co_resultado = 'venceu_j1'
 GROUP BY co_jogo
```

**Os filtros, e por que cada um.** `co_modo = 'vs_cpu'` tira o **desafio** (que
não incrementa vitórias no app - decisão do dono, §8k-9 do `DECISOES-do-dono.md`
do frontend) e o **pvp_local** (que nunca pagou XP nem contou vitória);
`co_status = 'concluida'` repete o recorte de `recalcular_chama`, porque
`co_resultado` é **derivado do placar** pela VIEW e uma partida aberta com o
humano à frente já se parece com vitória; `co_resultado = 'venceu_j1'` porque
contra a CPU o humano é sempre o J1. ⚠️ **Não** se filtra por `ic_pontua`: ele já
é consequência do modo, e depender dele criaria uma segunda regra para a mesma
coisa.

**Medido na conta do relato (`des`, 30/09/2026):** `{velha: 42, pontinhos: 11,
damas: 9}` - contra `nu_vitorias = 104`. E o filtro de modo tira 2 desafios
vencidos no Pontinhos e 5 nas damas, que é a prova de que ele não é decorativo.

**Alternativas consideradas.** (a) *Uma coluna por jogo, ou uma tabela de
contadores* - rejeitada: é a segunda cópia da verdade outra vez, e obrigaria
migração a cada jogo novo. (b) *O app subir o mapa dele no `js_estado_local`* -
rejeitada: o rascunho é de cálculo local por desenho, e subi-lo faria o servidor
confiar no aparelho justamente no número que o aparelho erra. (c) *Reparar os
contadores já gravados* - fora de questão: o projeto não reescreve histórico, e
não há o que reparar (medição no `prd` em 30/09: nenhuma conquista de vitórias
sem lastro no log).

**Cadeados.** `tests/unitarios/test_vitorias_por_jogo.py` - 7 casos que rodam o
**SQL de verdade**, num SQLite de memória com o schema `partida` anexado por
`ATTACH`. Uma sessão falsa provaria só que linhas viram dicionário e deixaria
passar exatamente a mutação que importa, a de alguém apagar um `AND`. Os três
filtros foram **provados por mutação** antes de valerem.

**Do outro lado:** `arena-sagaz-frontend/specs/009-desafio-do-dia/CONSERTO-vitorias-por-jogo.md`
(o dossiê completo) e a T098.

---

## 2026-09-17 — O acervo do `damas_coroar` deixa de ser truncado, e três cadeados cegos aparecem

**Contexto.** A pescaria de teto 26 que o dono rodou na máquina dele terminou:
4.881 posições reais peneiradas, 834 medidas nas quatro modalidades, zero
pendentes. Ela existia para responder a uma pergunta dele, de 16/09: *"eu
imaginei que o teto de 20 meios lances nos daria uma liberdade para escolher este
`p` da frase do desafio. Este P poderia ser 6, 7, 8, 9, 10, 11, 12, 13 etc."*.

✅ **A liberdade existe, e agora está medida.** O acervo anterior (133 moldes,
pescado com o teto de 12) tinha a distância **truncada na parede da peneira**:
nenhum molde passava de 11 meios-lances, e 42% resolviam em dois lances. Com o
teto de 26 a distribuição mudou de forma - de 9 a 25 meios-lances, isto é, de 5 a
13 lances de quem joga.

**Decisão 1 - o acervo foi trocado: 133 → 307 moldes.** O funil:

```
4.881  posições reais com 12+ peças (as mesmas do prd + des)
  834  passaram a peneira em ao menos um alvo
  449  serviram a três ou mais modalidades em "coroar 1 dama"
  341  com solução a partir do piso de 9 meios-lances
  311  depois de tirar as 30 que outros tipos já usam
  307  depois de tirar 4 que entregavam o objetivo no 1º lance
```

⚠️ **Os três alvos foram pescados na MESMA fita**, porque a fita é uma só:
coroar 1 dama rendeu 449 moldes, coroar 2 rendeu 62 e coroar 3 rendeu **2**. Só o
de uma dama entra - a variante de duas damas foi aposentada pelo dono em 16/09, e
dois moldes não sustentam variante nenhuma.

⛔ **Nenhum molde abaixo do piso entra na lista.** A pescaria achou 108 deles;
mantê-los faria o desafio de dez segundos voltar sozinho no dia em que alguém
desligasse o piso. Eles não se perdem: estão no diário, com a distância medida, e
voltam com uma releitura - não com uma repescagem.

**Decisão 2 - a variante `{damas: 1, lances: 4}` saiu do editorial, porque ela
não podia gerar nada.** O comentário que estava lá quase disse isso:

> *"Com o piso de 9 esta variante ficou quase impossível, e por aritmética: a
> janela de 4 lances do jogador são **8** meios-lances no melhor caso, e o piso
> pede 9. Ela só fecha quando o adversário gasta meios-lances sem que o jogador
> precise de mais que 4 - o que existe, mas é raro."*

⛔ **São 7, e não 8.** O p-ésimo lance do jogador é o meio-lance `2p - 1`. Com 7,
a conclusão não é *"raro"*: é **impossível**, e nenhum adversário gastando
meios-lances muda isso, porque os meios-lances dele já estão contados nos 7.
⚠️ **Um erro de uma unidade virou a diferença entre "raro" e "nunca"**, e foi por
isso que a variante ficou publicada.

⛔ **E o gerador não tenta outra variante quando a do dia falha** - ela é
escolhida por odômetro. Em metade dos dias em que o rodízio caísse no
`damas_coroar`, o tipo não tinha como produzir candidato, e o log diria *"sem
candidato"*: a mesma frase que ele usa quando o acervo é pequeno ou o jogo não
permite.

**Decisão 3 - três cadeados que estavam verdes e cegos.**

1. ⛔ **O piso era conferido contra o teto, e nunca contra a janela da frase.** É
   o buraco acima. Agora `test_o_piso_nunca_passa_da_JANELA_DA_FRASE` faz a conta
   `piso <= 2p - 1` em toda variante do editorial que tenha piso.
2. ⛔ **`test_nenhum_molde_APARECE_NOS_DOIS_tipos` comparava um par escrito à
   mão** (`coroar` × `capturar_multipla`) e nada mais. Havia **22 colisões reais**
   que ele não via: 13 entre coroar e sacrifício, 8 entre sacrifício e sobreviver,
   1 entre sacrifício e captura. Agora ele percorre todos os pares. As 9 que não
   morreram com a troca do acervo saíram do `damas_sacrificio` (188 → 179), que é
   quem tinha mais folga.
3. ⛔ **`TIPOS` listava dois tipos à mão**, e o `damas_sacrificio` (188 moldes) e o
   `damas_sobreviver` (112), que entraram em 15 e 16/09, **não passavam por
   cadeado nenhum** daquele arquivo - nem posição legal, nem molde trivial, nem
   FEN repetida. Agora a lista sai do próprio catálogo, e o tipo que nascer amanhã
   já entra conferido. O arquivo foi de 19 para 33 casos.

**Decisão 4 - a peneira de vários alvos não perguntava pelo molde trivial.** O
modo `_peneirar_varios` nasceu em 16/09 sem a pergunta que a irmã de um alvo só
sempre fez. A prova está no funil: **nenhuma** linha de `objetivo_no_lance_1_em_*`
nesta pescaria, contra 59 na anterior. Quatro moldes triviais chegaram ao acervo,
um deles medindo 18 meios-lances e cumprindo no lance 1 **nas quatro
modalidades**.

⚠️ **E o disfarce é o ponto:** o Sagaz joga a PARTIDA, não o DESAFIO. Coroar de
cara costuma ser mau lance, então ele coroa mais tarde e a fita anota um número
**alto** - o molde trivial se apresenta como molde longo. ✅ Quem os pegou foi o
cadeado, que é a rede embaixo da peneira; os dois lados foram consertados.

⚠️ **E a proxy escondia isso.** A pescaria de 16/09 usava `--minimo-fileiras 3`,
que barrava de lado os moldes que coroam de cara (pedra a três fileiras não coroa
num lance). Esta pescaria não a usou - com o teto de 26 a distância é **medida**
em vez de estimada -, e o buraco apareceu. ⓘ Um filtro que acerta pelo motivo
errado é o pior tipo de rede: ele cala o defeito em vez de corrigi-lo.

**Alternativas consideradas.**

- *Baixar o piso para a variante de 4 lances voltar a gerar.* ⛔ Descartada, e o
  próprio editorial já mandava não fazer isso: *"a decisão, quando o acervo não
  comportar, é trocar a janela, e não afrouxar o piso"*. O piso é o que impede o
  desafio de dez segundos.
- *Já trocar a janela de 6 para 10 lances junto com o acervo.* ⛔ Descartada:
  ⛔ **nenhuma variante entra sem ser medida**, e essa é a decisão que a medição
  do `p` responde. As candidatas estão escritas em `A_MEDIR`; até o resultado
  chegar, o tipo publica **uma** variante, que gera.
- *Manter os 108 moldes curtos "por precaução".* Descartada - ver a Decisão 1.
- *Consertar só as colisões e deixar o cadeado como estava.* Descartada: o cadeado
  de par escrito à mão é o mesmo defeito, e voltaria no quinto tipo.

**O que fica pendente.** ⏳ **A escolha do `p`**, que depende de medição (~10 min
de máquina, comando do dono). Com `lances: 6` a frase admite 11 meios-lances, e
**236 dos 307 moldes continuam sem poder sair** - não por serem curtos, mas por
serem longos demais para a frase prometida. A parede do teto virou a parede da
janela, e é a última que resta.

⚠️ **E o `damas_sacrificio` perdeu 9 dos 188 moldes** (4,8%). Não é variante nova,
mas o acervo dele mudou; a remedição dele cabe na mesma rodada do `p`.

---

## 2026-09-16 (madrugada) — ⛔ `Q` estava sendo auditada pela METADE, e o mérito sem régua

**Contexto.** Escrever a peça do aplicativo que calcula `Q` (`qualidade.dart`,
T055) obrigou a ler a fórmula linha a linha no `data-model.md`, e ela revelou
**dois defeitos deste lado** - achados do mesmo jeito que a régua de tempo horas
antes: escrevendo o consumidor.

A fórmula é

```
XP = 18 + 12 x Q
Q  = 0,30 q_tentativas + 0,20 q_tempo + 0,25 q_dica + 0,25 q_merito
```

e `api/desafios/extrato_xp.py` (T043) fazia duas coisas diferentes disso:

| | o `data-model.md` diz | o código fazia |
|---|---|---|
| as três parcelas de **sessão** | linhas `tentativas`, `tempo` e `dica`, somando **0,75** de `Q` | não as gerava |
| o peso do **mérito** | relativo `0,600` x `0,25` = **0,150** | usava `0,600` cru |

⚠️ **As duas somadas faziam a auditoria discordar do aplicativo em TODA
resolução.** E o efeito não seria XP errado na tela - vale o aplicativo (D-05,
RF-DES-032) -, seria o **alerta de divergência do painel de curadoria aceso
sempre**, que é como um alerta deixa de ser lido. Os códigos `XP_TENTATIVAS`,
`XP_TEMPO` e `XP_DICA` já existiam na dimensão desde a `0019`, sem ninguém os
usar: a omissão era esquecimento, e não desenho.

**E havia um terceiro buraco, do outro lado do fio:** as **medidas de saída**
(`tb003_feito_desafio`) - que definem o mérito - **não eram publicadas**. Elas
existem desde a `0018`, o job as grava (`job/medidas_de_saida.py`), e nenhuma
chegava ao aplicativo. Sem elas, o aparelho mede tentativas, tempo e dica sozinho
e fica **sem régua** para o que a pessoa fez no jogo - com a SC-002 exigindo que
`Q` feche sem rede.

**Decisão.** Três mudanças, todas **aditivas** e ⛔ **sem migração**:

1. **`extrato_xp.py` passa a gerar as quatro parcelas.** `parcelas_de_sessao`
   monta tentativas (`1/n`), tempo (`(teto-t)/(teto-piso)`) e dica
   (`1 - dicas/2`); `montar_extrato` multiplica cada peso de mérito por
   `PESO_MERITO` num lugar só. A soma dos pesos de uma resolução volta a fechar
   em `1,000`, e `soma_dos_pesos` é o cadeado barato que o `data-model.md` pedia.
2. **A resposta publicada ganha `medidas_de_saida`**, uma lista com `chave`,
   `peso` (relativo), `normalizacao` e os campos dela. Uma consulta só para o
   lote (`= ANY(:ids)`), e as três leituras passam pelo mesmo `_com_medidas`.
3. **O job recusa medida de SESSÃO entre os pesos do mérito.** Tempo, tentativas
   e dicas já têm peso próprio em `Q`; pesá-las também no mérito faria a mesma
   medida contar **duas vezes** - e a soma dos relativos continuaria 1,000, então
   nenhuma outra conferência veria.

⛔ **A DIREÇÃO não é publicada, e isso é decisão, não esquecimento.** Ela já
está declarada nos dois catálogos (`tb902_catalogo_feito.co_direcao` e
`lib/core/feitos/catalogo_feitos.dart`); mandá-la junto seria escrevê-la uma
segunda vez, e no dia em que as duas discordassem ninguém perceberia - uma
parcela na direção errada **não dá erro**, só paga mais a quem jogou pior. Pelo
mesmo motivo, as três parcelas de sessão leem a direção **da dimensão**
(`direcoes_de_sessao`) em vez de trazerem um `1 - x` escrito na fórmula.

**Alternativas consideradas.**

- *Deixar a auditoria como estava e só publicar as medidas.* Recusada: a
  divergência permanente é pior que auditoria nenhuma, porque ensina a ignorar o
  painel.
- *Publicar o peso já multiplicado por 0,25.* Recusada: esconderia que os
  relativos somam `1,000` entre si, que é a conferência barata do outro lado.
- *Arbitrar um padrão quando a régua ou as medidas faltam.* Recusada pelo mesmo
  motivo da régua de tempo: a resposta sairia **plausível e errada**. Hoje falta
  estoura - `medidas_de_saida` exige pelo menos uma, e a régua ausente vira
  `regua_ausente` no envio.

**Como se sabe que os dois lados concordam.** O mesmo caso de ouro roda nos dois:
a tabela *"Um dia inteiro, linha a linha"* do `data-model.md` (2 tentativas, 74 s,
sem dica, 4 caixas, 3 lances ótimos de 6) fecha em **26,896 → 27** no Python e no
Dart, parcela a parcela. Se um dia divergirem, o alerta do painel acende com
razão.

⚠️ **Provado por mutação, sete vezes**, e três delas sobreviveram à primeira
rodada - cada uma apontando um teste que faltava: as medidas anexadas às leituras
(o `RepoFalso` substituía o repositório inteiro, então a junção nunca rodava),
a direção publicada (a guarda olhava a resposta, e precisava olhar o **modelo**) e
a medida de sessão no mérito (regra nova, sem caso). ⚠️ **Testar a rota não testa
o repositório.**

**Suite:** 1846 passando, 9 pulados.

---

## 2026-09-16 (noite) — ⛔ A RÉGUA DE TEMPO não era publicada: o conserto aditivo

**Contexto.** Ao escrever `lib/core/desafios/desafio.dart` no app (T051 da fase
3), o modelo foi montado lendo o contrato `desafio-publicado.md` campo a campo -
e faltou um. A parcela `q_tempo` de `Q` é `(teto − t) / (teto − piso)`, cortada
em [0, 1] (`data-model.md`), e ela **fecha no aparelho**: a SC-002 exige veredito
e XP sem rede no caminho crítico. O piso e o teto existem em `tb001_desafio`
desde a migração `0018`, `vw001_desafio` os expõe, `mascotes.py` e `quadro.py` os
consomem - **e nenhum dos dois entrava em `DesafioPublicado`**.

⚠️ **O buraco não aparecia em lugar nenhum.** Nada falhava: o contrato descrevia
a resposta como ela era, os testes conferiam o que o contrato dizia, e a primeira
notícia só chegaria com o XP do primeiro desafio saindo torto - e torto de um
jeito plausível, que ninguém liga a uma causa.

**Decisão.** Publicar `tempo_piso_ms` e `tempo_teto_ms` na resposta, crus, em
milissegundos. São três lugares: as duas colunas nas consultas de
`api/desafios/repositorio.py`, os dois campos em `modelos_resposta.py` e a
passagem em `publicacao.py`. ⚠️ **Nenhuma migração**: a VIEW já os entregava.

**Aditivo, e por isso seguro.** Campo só se acrescenta (diretriz de
versionamento): um app já publicado continua lendo a mesma resposta e apenas
ignora os dois novos - que é exatamente o que ele fazia antes.

**Por que sem valor padrão.** A tentação era `tempo_piso_ms: int = 30_000`, os
números do exemplo do `data-model.md`. ⛔ Um padrão transforma a consulta que
esquece a coluna numa resposta **plausível e errada** - a mutação foi feita e o
servidor respondeu `200` com a régua inventada, e só dois casos de teste
acusaram. Sem padrão, a falta estoura como `KeyError`, na hora, em teste. É o
mesmo desenho de `RegrasXp.calcularGanho` no app, que exige o perfil do jogo sem
default, e a mesma razão de RF-DES-223 mandar vigiar a direção das parcelas: o
defeito que não dá erro é o caro.

**Por que crus, em ms.** Quem divide é o app. Converter para segundos aqui
obrigaria os dois lados a concordarem sobre o arredondamento, e a discordância
apareceria como alguns centésimos de XP - de novo, sem erro nenhum.

**Alternativas consideradas.** (a) O app arbitrar uma régua própria - descartada:
é inventar o número que decide o XP. (b) O servidor calcular `q_tempo` e mandar
pronto - descartada: mata a SC-002, porque sem rede não haveria parcela. (c)
Deixar como estava e tratar na T055 - descartada: a T055 é a fórmula, e ela não
tem como nascer sem o dado.

**Cadeados.** Três casos novos em `tests/unitarios/test_rotas_desafio_publicado.py`:
a régua viaja com os valores da linha (⚠️ a fixture usa `12000`/`95000`, e não os
`30000`/`180000` do exemplo, justamente para que um padrão inventado não passe);
a falta estoura; e **as três consultas públicas trazem as duas colunas**, lido no
texto do SQL - o mesmo desenho do cadeado da curadoria, para que uma quarta rota
não nasça sem elas.

---

## 2026-09-16 — ✅ O portão T050 fechou, e a folha de aceite virou SCRIPT

**Contexto.** A T050 é o portão de aceite do servidor: ⛔ nenhuma tarefa de tela
começa antes dela. Ela fecha quando quatro condições valem ao mesmo tempo **no
`des`** e estão registradas na folha de aceite (`quickstart.md` §8). A folha
existia desde 09/09 com todas as linhas em `⏳`.

**Decisão.** As quatro condições foram medidas e a folha foi preenchida com a
evidência — e, além disso, **virou `scripts/conferir_portao_t050.py`**, que refaz
as quatro em cerca de um minuto e sai com código 0 só quando as quatro fecham.

**Por que um script, e não só o texto.** Uma folha escrita à mão descreve o banco
de um dia. No dia seguinte alguém roda o job, limpa a fila ou mexe numa rota, e o
texto continua dizendo que está tudo certo — o pior tipo de registro, porque
*parece* evidência. É a mesma lição que já custou caro neste projeto com listas
escritas à mão (o painel que não perguntava ao banco quais schemas existem, os
cadeados com a lista de telas no código).

**Como ele prova, e o que ele não finge.** Sobe `api.main:app` em memória por
`ASGITransport` — sem abrir porta, sem depender do Railway — com a `DATABASE_URL`
apontando para o `des`. ⚠️ **Uma única coisa é substituída: a verificação do token
do Firebase.** O `usuario_autenticado` continua indo ao banco resolver o dono pelo
`co_identidade_externa`, que é justamente a ida que a condição (c) quer provar; o
que se pula é a assinatura, que é do Firebase e não deste servidor.

**Ele escreve no `des`, e não tem como não escrever.** A condição (c) exige que
`POST /v1/desafios/{id}/resolucao` responda com dado vindo do banco, e essa rota
grava. ⛔ **Só no `des`**: a URL é sempre `DATABASE_URL_DES`, lida do catálogo fora
do Git, e o script confere os schemas `desafio`/`desafio_dia` antes de escrever.

**Dois achados da primeira execução, que valem mais que o veredito.**

1. ⛔ **`co_evento` é UUID, e não texto livre.** O script mandou
   `portao-t050-<uuid>`; o evento caiu como `falha_processamento` — ⚠️ **com 200 na
   resposta**, porque um evento não pode derrubar o lote —, e a evidência ficou em
   `log.tb001_evento_sync_rejeitado`. ✅ A blindagem por SAVEPOINT funcionou
   exatamente como está documentada em `ingerir_eventos`.
2. ✅ **Três execuções deixaram UMA resolução.** A idempotência não é só por
   `co_evento` dentro de uma execução: a resolução é única por
   (`id_desafio_dia`, `id_usuario`), e as execuções seguintes devolveram a mesma
   linha. É isso que impede o outbox de encher o quadro de duplicatas.

**Alternativas consideradas.**

- *Preencher a folha à mão e seguir.* Descartada pelo motivo acima.
- *Subir um servidor de verdade e chamar por `curl`.* Custaria uma porta, um
  processo e um token válido, e não provaria nada a mais: o `ASGITransport` entrega
  a requisição ao **mesmo** app.
- *Substituir `usuario_autenticado` por um objeto pronto.* Seria mais simples e
  pularia a resolução no banco — a metade da condição (c) que importa.

**Três correções de leitura minhas, registradas porque a lição é a mesma.** A
primeira versão do conferidor cobrou campos que eu **supus** em vez de ler nos
contratos: (a) os nomes da resposta não são os das colunas (`jogo` × `co_jogo`);
(b) a régua dos mascotes **não** é campo do quadro, vem dentro de `linhas` como
itens de `sujeito: "mascote"`; (c) e são **três** mascotes por desafio, não quatro,
porque `regua.medir` pula o adversário do dia de propósito (RF-DES-204). ⚠️ Nos três
casos o portão ficou vermelho **por a rota estar certa** — um portão assim ensina a
ignorá-lo, que é o pior resultado possível.

⛔ **E a calibração dos desafios nunca foi condição do portão.** A condição (b) pede
a régua *gravada e conferindo*, não o conteúdo bom. Foi o dono quem cobrou a
distinção: *"Se formos esperá-las ficar perfeito, nunca chegaremos nas próximas
tarefas do projeto."* Pescaria, escada e remedição correm em paralelo.

---

## 2026-09-16 — ⛔ O acervo do `damas_coroar` foi TROCADO, e não cortado

**Contexto.** O dono olhou o desafio publicado de 17/09 e reprovou: *"Ele é
extremamente fácil. Ele é simplesmente empurrar as 2 peças azuis para frente. Não
há desafio algum nisso. Não há barreiras de peças."* A §8k-13 mediu a causa e ela
era estrutural, não o azar do dia: nos 515 moldes do acervo, **82% (422) tinham a
pedra mais adiantada a uma ou duas fileiras da coroação**, e o material médio era
**7,3** - tabuleiro quase vazio.

**Decisão.** ⛔ **Os 515 saíram inteiros; entraram 133 outros**, pescados da união
das posições reais do `prd` e do `des`.

**Por que trocar, e não cortar - que era o plano escrito.** A §8k-13 terminava com
*"com `>= 3`, 92 dos 515 moldes sobrevivem"*. ⚠️ **Aplicando os dois filtros de
hoje, sobrevivem 27**, não 92: o piso de distância sozinho deixa 93, e o piso de
material (12+ peças) derruba a maioria deles. Um acervo de 27 moldes repetiria a
mesma posição em meses, que é exatamente o defeito que T049g existiu para resolver.

**O funil da pescaria** (duas fases, ~3 h, com diário retomável):

    7.823  posições reais, sem repetição (união prd + des)
    4.881  com 12+ peças                      ← o piso de material
    4.871  com a pedra a 6 fileiras ou menos  ← o teto, `--alcancavel`
    4.096  com a pedra a 3+ fileiras          ← o piso da §8k-13
      234  passaram a peneira
      142  serviram a três ou mais modalidades
      133  depois de tirar as 9 do `damas_capturar_multipla`

**Consequências.**

- ✅ **A troca não perdeu nada, e isso foi conferido, não presumido.** Os 27
  sobreviventes do acervo antigo **já estavam** entre os 142 pescados. Os outros
  488 são o acervo reprovado.
- ✅ **Material médio 16,1** (min 12, max 24), contra 7,3 - agora na faixa dos
  outros três tipos de damas (17,0 · 18,9 · 15,2). ⚠️ O filtro de distância trouxe
  o tabuleiro cheio junto, como a §8k-13 previu: peça menos adiantada e tabuleiro
  mais cheio andam juntos.
- ⚠️ **A distância NÃO abriu como eu li primeiro.** Os "3 a 11" são
  **meios-lances**, não lances do jogador - e a distribuição está **truncada pelo
  teto de 12**, não pelo jogo (3.674 das 4.096 posições saíram com
  `nao_cumpriu_no_teto`). Em lances de quem joga: **42% (56 moldes) acabam em
  dois**. ⛔ A troca de acervo consertou a **dificuldade**, e não o
  **comprimento**.
- ⛔ **O piso do cadeado desceu de 250 para 100**, e só por isso: o comentário do
  próprio piso diz que ele **não é o tamanho do acervo**, é uma **fração** (~75%)
  que pega *"um pedaço da lista apagado por engano"*. A fração se manteve. ⚠️ E o
  que o piso protege - repetição na fila - **folgou**: o coroar sai a cada ~8 dias,
  então 133 moldes distintos são anos até uma posição poder voltar.

**⚠️ Um cadeado teve a premissa envelhecida, e ela valia quando foi escrita.**
`test_nenhum_molde_APARECE_NOS_DOIS_tipos` dizia que uma FEN nos dois acervos *"quase
certamente é erro de colagem"*, porque as candidatas vinham de **funções geradoras
diferentes**. ⛔ Desde 12/09 os dois são **pescados da mesma base de posições
reais**, e uma posição de partida humana comporta perfeitamente coroar uma pedra
**e** capturar duas em sequência - foram 9 delas, todas legítimas.

✅ **O teste ficou, com outra razão de ser:** ninguém deve reencontrar o **mesmo
tabuleiro** na quinta sob outro enunciado, porque *"mesma posição, outro objetivo"*
é repetição para quem joga. ⚠️ **Quem cede é o coroar**, o acervo novo - o
`damas_capturar_multipla` já está no ar e medido, e tirar molde dele obrigaria a
remedir a variante junto.

**⏳ O que isto NÃO fecha.** ⛔ **Nenhum número do editorial do coroar vale**, por
dois motivos independentes: eles descrevem o acervo que saiu, **e** foram tirados
pela **média**, que a §8k-15 substituiu pela **escada**. O aviso está no topo do
bloco em `job/editorial.py`; as variantes seguem publicando porque tirá-las deixaria
dia descoberto, mas nenhuma decisão nova se apoia nelas. A remedição
(`scripts/medir_variantes_do_editorial.py no-ar-damas --com-regua`, ~2h20) é comando
do dono.

**Onde está.** `job/tipos_de_desafio.py` (o acervo e o porquê),
`tests/unitarios/test_moldes_de_damas.py` (o piso e a premissa nova),
`job/editorial.py` (o aviso), `../arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8k-13.

---

## 2026-09-16 — ⛔ A régua media o candidato errado, e o relatório saiu pessimista

**Contexto.** A rodada com régua (2.754 s) trouxe os números das seis variantes. Ao
lê-los, um padrão não fechava: no `damas_sacrificio`, o dia **03/10 deu taxa 1,00
nas três variantes**, com `cacau 10/10 · pita 10/10 · tex 10/10` idêntico - e
mudar o alvo de `capturar: 2` para `3`, ou `entregar: 1` para `2`, não movia nada.

⚠️ **Alvo que muda e taxa que não muda quer dizer que a chegada está sendo
cumprida por outra coisa** - e nas damas essa outra coisa tem nome: **a captura é
obrigatória**. Se a posição oferece uma cadeia forçada, qualquer um a executa,
inclusive a Cacau.

### ⛔ E aí apareceu o defeito da ferramenta, que é meu e é de ontem

`_linha_da_regua` media **só o primeiro candidato de cada dia**. ⚠️ O job pede 3 e
**escolhe**: percorre na ordem e publica **o primeiro que cai na banda**
(`job/__main__.py`). Uma variante cujo segundo candidato encaixaria aparecia como
reprovada, e nada no relatório dizia que a leitura era pessimista.

✅ **Corrigido para imitar o job:** a régua percorre os candidatos e **para** no
primeiro que encaixa. ⚠️ **O custo não triplica**, pela mesma razão que o job não
paga triplo - quando o primeiro cai na banda, os outros nem são medidos. O preço
sobe só nos dias ruins, que são exatamente os que precisam ser investigados.

⚠️ E a linha passou a dizer **qual** candidato encaixou (`✅ candidato 2 de 3`) ou,
quando nenhum encaixa, as três taxas e **o erro do menos pior** - que é o que o
job publicaria. ⛔ Dizer só *"nenhum na banda"* esconderia a diferença entre errar
por 0,03, que é afinar um número, e errar por 0,40, que é repensar o tipo.

### ⚠️ O que os números de 15/09 dizem, com a ressalva do defeito

⛔ **São o primeiro candidato de cada dia, e não a decisão do job** - a rodada tem
de ser refeita. O que dá para ler mesmo assim:

| variante | 01/10 | 03/10 | 05/10 |
|---|---|---|---|
| `sacrificio {3,1}` | 0,37 duro | 1,00 banal | **0,73 ✅** |
| `sacrificio {2,1}` | 0,57 duro | 1,00 banal | 0,83 banal |
| `sacrificio {3,2}` | 0,27 duro | 1,00 banal | **0,73 ✅** |
| `sobreviver {8,2}` | **0,80 ✅** | **0,73 ✅** | 0,57 duro |
| `sobreviver {8,1}` | 0,67 duro | 0,57 duro | **0,77 ✅** |
| `sobreviver {10,2}` | 0,37 duro | 0,63 duro | 0,60 duro |

✅ **`sobreviver {lances: 8, entregar: 2}` é a melhor de todas** - 2 dos 3 dias na
banda, com escada monótona nos dois. O piso relativo funcionou.

⛔ **`{lances: 10}` é duro demais nos três dias**, e isso é informação boa: prova
que esticar o tempo endurece de verdade, ou seja, **o botão funciona**.

⚠️ **E o `sacrificio` tem variância altíssima entre dias** (0,27 a 1,00 na mesma
variante), o que aponta para a posição, e não para o número. É o que a régua
escolhendo entre os três candidatos vai responder.

### Também nesta rodada

Um `SyntaxWarning` que eu introduzi ontem na docstring (`\S` em vez de `\S`) e
que aparecia em toda execução do script.

---

## 2026-09-15 (noite) — ⛔ FOLGA não é aprovação: a régua desmentiu as seis variantes

**Contexto.** A medição de variantes dos dois tipos novos de damas saiu **`✅ FOLGA
3 de 3` nas seis**. Parecia aprovação unânime. Não era.

### ⛔ O que a régua mostrou, e o script não podia mostrar

`medir_variantes_do_editorial.py` responde *"a variante gera candidato?"*. ⚠️ **Quem
decide o que vai ao ar é outra pergunta**: o job pede 3 candidatos e publica **o
primeiro que cai na banda de dificuldade**. Uma variante pode dar FOLGA nos três
dias e publicar **sempre fora da banda**.

| tipo | medição de variantes | régua (banda `[0,70; 0,80]`) |
|---|---|---|
| `damas_sacrificio` | ✅ FOLGA 3 de 3 | **0,37** - ⛔ duro demais |
| `damas_sobreviver` | ✅ FOLGA 3 de 3 | **0,93 · 1,00 · 0,80** - ⛔ banal |

### ⛔ E no `sobreviver` a escada do produto estava INVERTIDA

    piso `>= 1`   cacau 10/10 · tex  8/10 · magno 10/10   taxa 0,93
                  cacau 10/10 · pita 10/10 · tex 10/10    taxa 1,00
                  cacau 10/10 · tex  7/10 · magno  7/10   taxa 0,80

A Cacau resolveu **30 de 30**; o Magno ficou em 7 de 10. ⚠️ **A razão é
estrutural: resistir não é vencer.** Quem joga para vencer troca peças e às vezes
se liquida; quem anda ao acaso só empurra pedra, e a partida arrasta até o oitavo
lance sozinha. *"Ter pelo menos uma peça depois de 8 lances"* não cobra habilidade
nenhuma num tabuleiro com 15 peças.

### ✅ Decisão 1 — o piso de material do `sobreviver` passa a ser RELATIVO

`material_restante >= M - 2` no lugar de `>= 1`, pelo mesmo mecanismo do
`damas_sacrificio` com o comparador virado: lá a perda é **exigida**, aqui é
**limitada**. Medido:

    piso `>= M-2`  cacau  6/10 · tex  8/10 · magno 10/10   taxa 0,80
                   cacau  4/10 · pita 8/10 · tex   10/10   taxa 0,73

✅ Escada monótona nas duas amostras, e taxa dentro da banda. A frase passa a ser
*"Resista 8 lances a Tex perdendo no máximo 2 peças"*.

### ✅ Decisão 2 — `--com-regua` no medidor de variantes

⛔ **O buraco era da ferramenta, e não desta rodada.** Nada no fluxo de medição
podia avisar que uma variante publicaria fora da banda - e é a explicação mais
provável para o job de 13/09, em que **6 dos 7 dias** saíram fora, com taxas de
0,02 a 1,00.

⚠️ **Bandeira e não padrão, por preço:** a régua roda 3 mascotes × 10 execuções
por candidato por dia. A regra prática passa a ser: rodada padrão para escolher a
faixa de números; **rodada com régua antes de promover**.

### ⛔ Decisão 3 — a borda da banda tinha um defeito de ponto flutuante

Achado escrevendo o teste da bandeira: três mascotes resolvendo 8 de 10 dão
`0.8000000000000002`, que é **maior** que o teto `0,80`. O candidato
perfeitamente calibrado era recusado, guardado como "menos pior", e o job seguia
procurando.

⚠️ **E nada no log acusaria** - ele imprime a taxa arredondada, então a linha
diria *"taxa 0.80, fora da banda [0.70, 0.80]"*. `TOLERANCIA_DA_BANDA = 1e-9`,
dez milhões de vezes menor que o menor passo que a régua consegue produzir
(1/60 ≈ 0,017), com quatro cadeados incluindo a varredura da grade inteira.

---

## 2026-09-15 — As duas pescarias, e o acervo que saiu melhor que o da captura

**Contexto.** O dono rodou as duas pescarias no `des` (1.777 posições únicas de
damas). A do sacrifício foi interrompida e retomada no dia seguinte - o diário
fez o trabalho para que foi escrito.

### Os dois funis

| | `damas_sacrificio` | `damas_sobreviver` |
|---|---|---|
| filtro | `--minimo-pecas 12` | `--desvantagem 2 --minimo-pecas 10` |
| passaram o filtro | 1.205 | 207 |
| passaram a peneira | **415** (34%) | **118** (57%) |
| serviram a 3+ modalidades | **203** | **112** |
| servem as quatro | 124 | 107 |
| material médio | 18,9 | 15,2 |

### ✅ A distribuição do sacrifício saiu invertida, e a favor

Onde a captura múltipla tinha **97 dos 184** moldes caindo em 3 lances, aqui o
grupo maior é o de **8 lances**:

    3 lances: 12 · 4: 9 · 5: 26 · 6: 29 · 7: 32 · 8: 46 · 9: 21 · 10: 19 · 11: 9

⛔ **E só os 188 de 4 lances ou mais entraram**, pelo mesmo critério que o dono
fixou em 12/09 para a captura múltipla. Os 12 curtos ficam no diário.

### ⚠️ O que o `sobreviver` ensinou sobre o próprio teto

Os **89 descartes da peneira são todos `partida_acabou`** - nenhum é
`nao_cumpriu_no_teto`. ✅ Isso prova que o teto de 18 meios-lances está certo:
quando este tipo falha, é porque a pessoa foi liquidada antes do oitavo lance,
nunca por falta de tempo de busca.

⚠️ **E o aproveitamento de 57% não quer dizer que o tipo é fácil** - quer dizer
que *"dá para resistir daqui?"* é mais frequentemente sim do que *"dá para coroar
daqui?"*. ⛔ Quem diz se é difícil continua sendo a régua.

### Duas correções de ferramenta, das que o próprio log pediu

1. ⛔ **A fase 2 não se anunciava.** O dono perguntou se a pescaria tinha travado,
   e a suspeita era razoável: o passo de 25 posições foi calibrado na fase barata
   (~45 s de silêncio) e na medição as mesmas 25 viram ~8 minutos - começando
   logo depois do resumo da peneira, que na tela **parece um encerramento**.
2. ⛔ **O `--bloco` imprimia só a FEN.** O acervo da captura múltipla, colado à
   mão em 12/09, tinha `# 4/4 · lance 7.0` em cada linha - e foi por essa
   informação que o dono pôde decidir cortar os curtos. Sem ela a única saída
   seria reler o diário ou repescar.

---

## 2026-09-14 (noite, 3) — O sacrifício e o sobreviver saem do papel, e nasce o alvo que vem do material

**Contexto.** O dono corrigiu o agrupamento que eu tinha feito: *"Por que estamos
deixando o sacrificio e sobreviver de fora? Eu não decidi isso. Minha decisão é
que deveríamos ter a maior variedade possível de desafios, que eles sejam
resolvíveis, não se repitam."* Os dois tipos (5 e 9) já tinham linha na `tb901`
desde a `0018` e esperavam apenas por uma receita.

### Decisão 1 — o alvo que sai do MATERIAL, irmão do `acima_do_guloso`

`damas_sacrificio` pede *"troque 1 peça por 3"*, e isso é uma afirmação sobre
**quanto sobrou dos dois lados**. O editorial publica `{capturar: 3, entregar: 1}`
e o gerador, que tem a posição, traduz em tetos absolutos
(`material_do_adversario <= A - 3`, `material_restante <= M - 1`).

**Alternativa considerada e recusada:** escrever `material_restante <= 4` à mão no
editorial. ⛔ Os moldes reais têm de 5 a 12 peças por lado, então um teto fixo
publicaria ora um desafio que já nasce cumprido, ora um impossível - e **nenhum
dos dois dá erro**: o primeiro vira desafio de um toque, o segundo vira dia
descoberto semanas depois.

⚠️ E `MaterialInsuficiente` sobe em vez de produzir uma cláusula impossível: o
gerador descarta a tentativa **com uma linha no log**, e a pescaria conta o
descarte como motivo próprio, em vez de o confundir com *"o Sagaz não resolveu"*.

### Decisão 2 — a chegada do sacrifício conta MATERIAL, e não `capturas_extras`

O primeiro desenho usava `capturas_extras >= 2`. ⛔ Ela conta `capturas - 1` **por
lance**, então `>= 2` casa tanto com uma cadeia tripla quanto com duas cadeias
duplas - que somam **quatro** peças. A frase diria 3 e o juiz aceitaria 4.

⚠️ **E o enunciado mudou junto:** *"Entregue uma peça e capture 3"* promete uma
**ordem**, e a conjunção de chegada não sabe cobrar ordem - o juiz para no
primeiro lance em que as duas cláusulas valem. O texto publicado é *"Troque 1 peça
por 3 de Pita"*, que fala do saldo, que é o que se mede.

### Três coisas que só apareceram medindo

1. ⛔ **O teto de meios-lances é o botão do `sobreviver`.** `lances: 8` são 16
   meios-lances, e o padrão é 12: medir sem mexer nele devolve zero candidato por
   aritmética. É o defeito nº 1 da caçada de moldes se repetindo cinco dias
   depois, num tipo novo - por isso agora há `TETO_POR_TIPO`.
2. ⛔ **A desvantagem do `sobreviver` não pode ser grande.** As duas primeiras
   sementes (2 brancas contra 4 pretas) davam **zero candidato**: não resistem,
   perdem antes do oitavo lance. Medido: 5 contra 7 resistiu em 6 de 6.
3. ⛔ **Neste tipo, "em que lance o objetivo cai" não mede nada** - ele cai sempre
   em 15 meios-lances, o piso aritmético da janela. Quem julga é a régua.

### O estado

✅ Os dois geram **3 candidatos de 3**: `sobreviver` em 15 meios-lances (a tarefa
mais longa das damas) e `sacrificio` em 9 a 11. As chaves de i18n entraram nos
três `.arb` - é o item de caminho mais longo, porque viaja numa release.

⏳ **O que falta é acervo**, e nada de código: são 2 e 4 moldes-semente, todos
medidos, nenhum escrito à mão. O plano e os comandos estão em
`../arena-sagaz-frontend/specs/009-desafio-do-dia/PLANO-sacrificio-e-sobreviver.md`.

---

## 2026-09-14 (noite, 2) — A rodada do Pontinhos, e a variante que veio de graça

O dono rodou a RODADA 3 (`pontinhos`, 725 s) e aplicou a migração `0024` no `des`
(revisão `0023` → `0024_tres_tipos_de_pontinhos`, veredito `DES` conferido antes).

### O que as 20 tentativas resolveram, e o que não resolveram

| variante | antes (6 tentativas) | agora (20) |
|---|---|---|
| `fechar_caixas {3, t2}` | ⚠️ NO LIMITE | ✅ **FOLGA** |
| `fechar_caixas {4, t3}` | ⚠️ NO LIMITE | ✅ **FOLGA** |
| `fechar_caixas {5, t3}` | ⚠️ NO LIMITE | ✅ **FOLGA** |
| `chegar_ao_placar {7}` | ⚠️ NO LIMITE | ⚠️ NO LIMITE `[3,1,3]` |
| `chegar_ao_placar {6}` | ⚠️ NO LIMITE | ⚠️ NO LIMITE `[3,1,3]` |
| `chegar_ao_placar {5}` | ⚠️ NO LIMITE | ⚠️ NO LIMITE `[3,1,3]` |

✅ **As três variantes publicadas de `fechar_caixas` subiram para FOLGA** - o
aumento de `TENTATIVAS_POR_JOGO` de 6 para 20 fez o que se esperava dele, e o dia
descoberto de 2026-09-18 tinha mesmo causa de orçamento.

⛔ **Mas as de `chegar_ao_placar` com caixas fixas NÃO subiram.** Todas em
`[3, 1, 3]`: dois dias com folga cheia e um com um candidato só. ⚠️ **Mais
tentativas não ajudam ali** - o dia do meio é duro por outro motivo, e a
assinatura idêntica nas quatro variantes (`{5}`, `{6}`, `{7}`, `{8}`) diz que o
que aperta é o **dia**, não o alvo.

### Decisão — `acima_do_guloso: 2` entra, e é ganho puro

    {acima_do_guloso: 1}   ✅ FOLGA (3 de 3)   15,6 meios-lances   12s   ← ja no ar
    {acima_do_guloso: 2}   ✅ FOLGA (3 de 3)   16,1 meios-lances   16s   ← entra

⚠️ **As duas dão folga cheia, e a de 2 é mais longa.** Ela entra porque o tipo
precisava de uma **segunda** variante de alvo variável: as quatro de caixas fixas
ficaram todas em NO LIMITE, e um tipo cujo odômetro só passa por variantes
apertadas publica dia descoberto mais cedo ou mais tarde.

⛔ **`acima_do_guloso: 3` não foi medida, e por isso não entra.** O salto de 1
para 2 custou 0,5 meio-lance; supor que o de 2 para 3 custe o mesmo é a
extrapolação que o editorial existe para impedir.

### ⚠️ E as soluções mais longas do catálogo estão aqui

`cadeia_longa` mede **20,6 a 21,4** meios-lances, e `chegar_ao_placar` com caixas
fixas, **20,1 a 22,8** - contra os 5,0 a 11,3 de todo o resto. ⛔ Vale lembrar
disso quando se discutir aposentar alguma delas: são as tarefas mais longas que o
app tem.

---

## 2026-09-14 (noite) — O catálogo dobrou: 9 tipos publicáveis, 21 variantes

> **O dono:** *"implemente quaisquer desafios novos que ainda não estejam
> implementados, consolide todos os tipos de desafios que planejamos,
> disponibilize os mesmos no 'catálogo' de desafios que o JOB-DESAFIO possa
> gerar, a gente limpa o banco DES dos desafios antigos e rodamos tudo
> novamente."*

### O que o catálogo era, e o que passou a ser

| | antes | depois |
|---|---|---|
| tipos publicáveis | 5 | **9** |
| variantes no editorial | 13 | **21** |
| vetores de verificação | 16 | **29** |
| tipos na `tb901` sem receita | 6 | **2** |

### Decisão 1 — os quatro tipos que entraram, e por que só estes

| tipo | nº | rótulo medido | solução |
|---|---|---|---|
| `pontinhos_nao_entregar` | 2 | ✅ FOLGA | 6,6 |
| `pontinhos_economia_de_lances` | 14 | ✅ FOLGA nas 3 variantes | 10,1 |
| `pontinhos_troca_favoravel` | 12 | ⚠️ APERTADO / ✅ FOLGA | 10,0 / 7,6 |
| `pontinhos_paciencia` | 15 | ✅ FOLGA | 5,0 |

⚠️ **O critério de corte não foi a qualidade da ideia: foi o custo de código.**
Os quatro consultam só medidas que **os dois medidores já produzem**
(`caixas_fechadas`, `caixas_do_adversario`, `lances_do_jogador`,
`maior_cadeia_capturada`), então não exigiram uma linha de Dart. O que custaram
foi migração, chave de i18n e vetor.

⛔ **Os tipos de damas ficaram de fora, e por dois motivos diferentes:**

- `damas_sacrificio` (5) e `damas_sobreviver` (9) precisam de **moldes próprios**
  - posições de onde aquele objetivo é alcançável -, e moldes são pescaria:
  trabalho de código sobre o acervo, não de relógio;
- `damas_final_da_base` (7) e `damas_vencer` (10) consultam `vitoria`, que ⛔ **o
  medidor Dart não produz** (`medidor_desafio_damas.dart` declara isso no
  cabeçalho). Publicá-los hoje faria o app levantar `ChegadaInvalida` na cara de
  quem jogasse.

### Decisão 2 — `pontinhos_nao_entregar` não custou migração

O tipo **2** já estava na `tb901` desde a `0018`, e passou quatro dias na
dimensão **sem receita**. O que faltava não era linha de banco: era a receita.

⚠️ **E ela subiu corrigida.** A proposta original (`pontinhos_nao_entregar_nada`)
tinha o defeito da família *"impeça"/"aguente"*: a cláusula *"o adversário não
fechou caixa"* já é verdade antes de ele jogar, e o juiz para no primeiro lance
em que as cláusulas valem. Medido, antes: **1 meio-lance** com qualquer número no
enunciado.

### Decisão 3 — promover é MOVER, não copiar

As quatro propostas saíram de `job/tipos_propostos.py` ao subir para `RECEITAS`.
⛔ Uma receita escrita em dois lugares seria duas fontes da verdade para a mesma
regra, e há três cadeados que falham se uma proposta aparecer também em
`RECEITAS`.

⚠️ **E isso quebrou um cadeado por SUCESSO**, o que mereceu conserto próprio:
`test_ha_propostas_para_os_dois_jogos` exige ≥4 propostas de Pontinhos, e com as
promoções sobrou **uma**. ⛔ Quanto mais propostas fossem aprovadas, mais perto
do vermelho ele ficaria, e a leitura óbvia (*"faltam propostas de Pontinhos"*)
seria o contrário da verdade. Agora há `PROMOVIDAS`, que soma as que subiram e
confere que cada uma está mesmo em `RECEITAS`.

### Decisão 4 — a direção do feito é GLOBAL, e dois tipos a invertem

⛔ `lances_do_jogador` é `menor_melhor` no catálogo, porque em quase todo desafio
economizar lance é mérito. ⚠️ **Em `nao_entregar` e `paciencia` isso se inverte**:
quem resiste mais joga melhor. Pontuá-la ali pagaria mais a quem aguentou menos.

**Decisão:** nos dois tipos ela entra com **peso zero** (`linha_so_medida`) - fica
no extrato e no Raio-X, e o peso inteiro vai para `caixas_do_adversario`, a única
cuja direção do catálogo coincide com a do desafio.

⛔ **Alternativa descartada: mudar `co_direcao` no catálogo.** Ela quebraria os
cinco tipos em que economizar lance é mérito de verdade. A direção é do **feito**,
não do desafio.

### O que os vetores novos guardam, e o erro que um deles pegou

Treze vetores novos (29 no total), e dois deles travam a cláusula de
`lances_do_jogador` que faz a família *"aguente"* funcionar.

⚠️ **E o P12 pegou um erro meu antes de ser publicado.** A primeira versão do
caso *"não cumpre"* fechava quatro caixas e **só depois** cedia três. O juiz disse
*"cumpriu"*, e com razão: no quarto lance já valiam `4 >= 4` e `0 <= 2`. ✅ **Ceder
depois não desfaz o que já foi cumprido**, e essa é a semântica certa - o vetor é
que estava errado. Ele virou dois: um ataca a cláusula de fechar, o outro a de
ceder.

---

## 2026-09-14 — As medições chegaram: o TETO era o gargalo, e três tipos novos vivem

O dono rodou as rodadas do `ROTEIRO-medicoes-13-e-14-09.md`. As duas primeiras
responderam tudo o que precisava ser respondido.

### ⛔ Decisão 1 — a variante de captura no ar era a mais curta do catálogo por causa do TETO

A rodada com teto maior foi desenhada para responder sobre **três** peças. Quem
deu a melhor resposta foi o **controle** de duas:

| variante | teto | rótulo | dias | solução |
|---|---|---|---|---|
| `{pecas:2, lances:4}` (no ar) | 12 | NO LIMITE | `[3,1,2]` | 3,7 |
| `{pecas:2, lances:8}` | **16** | ✅ **FOLGA** | `[3,3,3]` | **9,0** |
| `{pecas:3, lances:8}` | 16 | NO LIMITE | `[1,1,1]` | 10,3 |
| `{pecas:3, lances:10}` | **20** | NO LIMITE | `[3,1,1]` | **13,8** |

⛔ **Com 12 meios-lances o gerador só achava as capturas que caem em 3,7.** Com
16 ele acha as de 9,0: a **mesma tarefa**, duas vezes e meia mais longa, e com
folga de candidato em vez de nenhuma.

**Decisão:** `{pecas: 2, lances: 8}` com teto 16 substitui a `{pecas: 2,
lances: 4}`, e `{pecas: 3, lances: 10}` com teto 20 entra como segunda variante -
13,8 meios-lances, **a tarefa mais longa de todo o catálogo**.

⚠️ **A de três peças entra em NO LIMITE, e é decisão consciente.** Os dias são
`[3, 1, 1]`, melhores que os `[1, 1, 1]` da versão de teto 16; NO LIMITE publica,
e o contrapeso é que o tipo agora tem **duas** variantes, então o odômetro não
depende só dela.

⚠️ **Custou zero em vocabulário**: sem tipo novo, sem migração, sem chave de
i18n. Dois números. E o preço de máquina está medido: 923 s para 3 dias, ~5 min
por dia de damas, contra o teto de ~27 min/dia da §8k-8.

**Alternativa descartada:** manter a variante curta e esperar a de três peças
amadurecer. ⛔ O critério 6 do dono (*"de preferência muitos lances"*) já
decidia isso, e a medição mostrou que não havia troca a fazer - a variante longa
é também a que tem mais folga.

### Decisão 2 — `damas_coroar {damas:2}` sobe para teto 16

⚠️ **O teto padrão estrangulava a própria janela da variante.** Ela promete 8
lances do jogador, que são 16 meios-lances; com o gerador parando em 12, a
promessa nunca era exercida. ⛔ **Era essa a causa** de `lances: 8` e `lances: 10`
medirem idêntico - este arquivo já registrava o sintoma sem saber o motivo.

| teto | rótulo | dias | solução |
|---|---|---|---|
| 12 | NO LIMITE | `[1,2,3]` | 9,3 |
| **16** | NO LIMITE | `[1,3,3]` | **11,3** |

O rótulo não mudou e a tarefa ficou **21% mais longa**. ⚠️ E não custou Railway:
525 s contra 630 s - o gerador acha solução mais cedo quando pode aceitar as
longas, em vez de esgotar as tentativas.

### ✅ Decisão 3 — três tipos novos do Pontinhos vivem, e um morreu

Rodada de 254 segundos (quatro minutos), medindo tipos que **nunca estiveram no
ar**:

| tipo | melhor variante | rótulo | solução |
|---|---|---|---|
| `pontinhos_economia_de_lances` | `{caixas:5, lances:8}` prep 14 | ✅ **FOLGA nas três** | **10,1** |
| `pontinhos_troca_favoravel` | `{ganhar:5, ceder:2}` prep 14 | ⚠️ APERTADO | **10,0** |
| `pontinhos_nao_entregar_nada` | `{turnos: 4}` | ✅ FOLGA | 6,6 |
| `pontinhos_paciencia` | `{turnos: 3}` | ✅ FOLGA | 5,0 |

⚠️ **`economia_de_lances` é o melhor resultado possível**: FOLGA em `3 de 3` nas
três variantes medidas, com soluções de 9,0 a 10,1. Não há variante ruim para
escolher.

⛔ **E `nao_entregar_nada` só vive na faixa baixa:** `turnos: 4` dá FOLGA, mas 6 e
8 dão **zero nos três dias**. ⚠️ A sondagem de **um** dia tinha sugerido
`turnos: 6` (11 meios-lances) - é a mesma lição do dia 2026-09-18, e o motivo de
a rodada de verdade ter três dias.

⏳ **Os três não entram ainda**, e não é hesitação: tipo novo precisa de linha na
`tb901` (migração), chave nos três `.arb` (versão nova do aplicativo) e vetor de
verificação. As três são decisão do dono, e agora ele tem o número para decidir.

### ⚠️ E um erro meu no roteiro

A RODADA 4 (a rodada cheia das damas) está escrita lá como **~80 minutos**. ⛔ O
número está errado: quando o escrevi, eu já tinha acrescentado quatro candidatas
de teto próprio ao mesmo tipo, e não refiz a conta. São **~135 minutos**.

⚠️ **E ela ficou redundante**, o que é pior que lenta: as linhas de teto próprio
dela são exatamente as da RODADA 2, e as outras nove já foram medidas duas vezes
em 12/09 com resultado idêntico ao dígito. ⛔ Rodar a 2 dispensa a 4, e isso
tinha de estar escrito no roteiro.

---

## 2026-09-12 (noite, 2) — Medir os tipos PROPOSTOS: um defeito, duas duplicatas e três tipos vivos

**Contexto:** o dono tem dois dias de máquina e nenhum dia de assistente. A
pergunta passou a ser *"o que dá para deixar rodando?"*, e a resposta mais valiosa
não era espremer as variantes dos cinco tipos no ar: era **medir os onze tipos
propostos** (`job/tipos_propostos.py`), que nunca tinham sido medidos.

### Decisão 1 — o gerador aceita uma receita EM AVALIAÇÃO

`gerar_candidatos` ganhou `receita_em_avaliacao`. Quando ela vem, o gerador usa
aquela receita em vez de escolher o tipo pelo dia, e ⛔ **não chama
`exigir_vetor`**.

**Por quê:** o vetor de verificação é pré-requisito de **publicar**, não de medir.
Um tipo proposto não tem vetor, não tem linha na `tb901` e não tem chave de i18n
- as três custam migração, release e trabalho dos dois lados. ⚠️ Gastar isso num
tipo que talvez não gere candidato nenhum é a ordem errada: a pergunta barata
vem primeiro.

**Três coisas impedem que isso vire porta dos fundos:** o job nunca passa o
argumento (há cadeado), um tipo que já está em `RECEITAS` é recusado no ramo, e
toda linha do log sai marcada como não publicável.

### ⛔ Decisão 2 — A JANELA É UM TETO, e três tipos dependiam dela ser um piso

**O achado, e ele é o mais importante desta sessão.** Medidos pela primeira vez,
`pontinhos_nao_entregar_nada` e `pontinhos_paciencia` deram solução de **1
meio-lance** com *qualquer* número no enunciado - `[1,1,1]` com turnos 2, 4, 6 e 8.

**A causa é estrutural:** `julgar` varre a fita e para **no primeiro** lance em
que as cláusulas valem. Uma cláusula que diz *"o adversário não fechou caixa"* já
é verdadeira **antes de o adversário jogar**. A janela é um teto (*"dentro de até
n"*), e toda a família *"impeça"* / *"aguente"* precisa de um **piso**.

⚠️ **E isso atinge `damas_sobreviver`, um dos quatro tipos que o dono aprovou
nesta mesma tarde.** A proposta de texto dizia que *"uma cláusula só cobre as duas
derrotas"* - ⛔ errado: `material_restante >= 1` é verdade no lance 1, e o desafio
seria cumprido antes de a pessoa resistir a coisa alguma.

**A cura não custa vocabulário novo**, e é por isso que ela é a decisão certa:
`lances_do_jogador` é uma **medida** que os dois medidores já produzem. Juntando
`lances_do_jogador >= n` à conjunção, o juiz só pode fechar a conta no n-ésimo
lance. Medido, o mesmo tipo, antes e depois:

| | solução |
|---|---|
| `turnos_do_adversario: 4` + cláusula sozinha | **1** meio-lance |
| `partida` + `lances_do_jogador >= 4` + a cláusula | **7** meios-lances |
| `partida` + `lances_do_jogador >= 6` + a cláusula | **11** meios-lances |

⛔ **Alternativa descartada: janela nova no vocabulário** (`apos_turnos_do_jogador`).
Ela exigiria código nos dois lados, vetor novo e versão nova do aplicativo - e é
exatamente a fronteira que o Bloco Y protege. A conjunção resolve com dado.

**Cadeado:** `test_NENHUM_tipo_proposto_e_cumprido_por_quem_nao_fez_NADA` avalia
cada chegada contra as medidas de quem ainda não jogou (deltas em zero, material
cheio). ⚠️ O detalhe que faz o cadeado funcionar é **não** zerar tudo: com
`material_restante = 0` a cláusula *"ainda tenho peças"* daria falsa e o tipo
passaria escondendo o defeito. O mesmo caso roda sobre os cinco tipos **no ar**.

### Decisão 3 — duas propostas são parâmetro de tipos que já existem

Um segundo cadeado compara a **forma** de cada chegada (janela + chaves e
comparadores) com as dos tipos publicados. Ele achou duas, nenhuma notada em
revisão de código:

- ⛔ `pontinhos_escada_em_um_turno` **é** `pontinhos_fechar_caixas` com `turnos: 1`.
  E medido, ele dá **zero** em 24 tentativas, com preparo 8 e 14, com o Sagaz e
  com o solucionador do arquiteto: `turnos_do_jogador n=1` limita a fita ao
  primeiro turno, e nele as caixas ainda não existem. ⚠️ A intenção dele
  (*"feche N de uma vez"*) já está publicada como `pontinhos_cadeia_longa`, com a
  forma certa - `maior_cadeia_capturada >= N`, janela de partida inteira.
- ⛔ `damas_dupla_coroacao` **é** `damas_coroar` com `damas: 2`, que o dono pediu
  em 11/09 e que **já está no ar**.

Nenhuma é apagada; as duas ganharam o aviso na receita e ficam fora de
`EM_AVALIACAO`. O cadeado passa com a lista registrada e falha para qualquer
duplicata nova.

### ✅ Decisão 4 — três tipos vivem, e o botão certo é o PREPARO

Sondagem à mão (1 dia, 8 tentativas - a rodada real tem 3 dias e 20):

| tipo | melhor faixa | candidatos | solução |
|---|---|---|---|
| `pontinhos_nao_entregar_nada` | `turnos: 6`, preparo 8 | 1 de 3 | **11** meios-lances |
| `pontinhos_troca_favoravel` | `{ganhar:5, ceder:2}`, **preparo 14** | 3 de 3 | **10-11** |
| `pontinhos_economia_de_lances` | `{caixas:5, lances:8}`, **preparo 14** | 3 de 3 | **10-11** |
| `pontinhos_paciencia` | `turnos: 3`, preparo 8 | 3 de 3 | 5,0 |

⚠️ **O botão que decide é o preparo, e não o número do enunciado.** Com 8 traços o
tabuleiro 4×3 está quase vazio e não há o que fechar; com 14 os mesmos parâmetros
vão de **0** para **3 de 3**. É a mesma lição que o editorial já registrava para
`pontinhos_fechar_caixas`, e ela custou uma sondagem para ser reaprendida.

⚠️ **E as soluções de 10-11 meios-lances são as segundas mais longas do
catálogo**, atrás só do `chegar_ao_placar` - o critério 6 do dono (*"de
preferência muitos lances"*) em cheio. Três tipos novos de Pontinhos valem mais,
pelo critério 1 dele, do que qualquer variante a mais dos tipos existentes.

**Rodada completa já feita de `pontinhos_paciencia`** (3 dias, 20 tentativas,
56 s): FOLGA com `turnos: 3`, NO LIMITE com 4, SEM DESAFIO com 6.

⚠️ **As propostas de damas não entram nesta rodada**, e o motivo é estrutural:
elas precisam de **moldes** próprios (posições de onde aquele objetivo é
alcançável), e moldes são pescaria - trabalho de código, não de relógio. As do
Pontinhos nascem do autoplay que já está no disco.

---

## 2026-09-12 (noite) — A medição das damas REPETIDA: reprodutível, e o aperto tem nome

O dono rodou `medir_variantes_do_editorial.py damas` uma segunda vez, com a
máquina livre, ~2 h depois da primeira. A rodada custou **80 minutos** (4.809 s
contra 4.599 s).

### O que saiu, lado a lado

| variante | 1ª rodada | 2ª rodada |
|---|---|---|
| `{damas:1, lances: 6}` | FOLGA `[3,3,3]` · 6,8 · 103s | **idêntica** |
| `{damas:1, lances: 4}` | FOLGA `[3,3,3]` · 6,1 · 176s | FOLGA · 6,1 · 177s |
| `{damas:2, lances: 8}` | NO LIMITE `[1,3,3]` · 9,6 · 525s | NO LIMITE `[1,2,3]` · 9,3 · 636s |
| `{damas:2, lances:10}` | NO LIMITE `[1,3,3]` · 9,6 · 532s | NO LIMITE `[1,2,3]` · 9,3 · 636s |
| `{pecas:2, lances: 4}` | NO LIMITE `[3,1,2]` · 3,7 · 603s | **idêntica** (602s) |
| `{pecas:2, lances: 2}` | NO LIMITE `[1,1,2]` · 3,0 · 671s | **idêntica** (669s) |
| `{pecas:2, lances: 3}` | NO LIMITE `[3,1,2]` · 3,7 · 602s | **idêntica** (600s) |
| `{pecas:3, lances: 4}` | ⛔ SEM DESAFIO `[0,0,0]` · 696s | **idêntica** (694s) |
| `{pecas:3, lances: 6}` | NO LIMITE `[1,1,1]` · **10,3** · 691s | **idêntica** (692s) |

### Decisão 1 — a ressalva da "máquina dividida" CAI

**Contexto:** as duas linhas de `{damas: 2}` tinham sido medidas com o computador
dividido com a suíte do aplicativo, e a queda de FOLGA para NO LIMITE ficou com
duas hipóteses abertas: acervo mais difícil ou relógio disputado.

**Decisão:** era o **acervo**. Sete das nove linhas saíram idênticas dígito a
dígito, o rótulo não mudou em nenhuma, e a rodada "livre" foi até **mais lenta**
(636 s contra 525 s), o que derruba a hipótese do relógio pelo avesso.

**O que isso ensina sobre o método:** o que varia entre rodadas é a **régua**
(3 mascotes × 20 execuções sorteadas), e não a posição — as posições saem da
semente do dia e são sempre as mesmas. Uma variante que muda de rótulo entre duas
rodadas está na fronteira da banda de dificuldade, não sofrendo de ruído de
máquina.

### Decisão 2 — o que segura `{pecas: 3}` é o TETO, e o log prova

**O achado:** das 18 posições tentadas por dia, só **três** aparecem no log
descartadas por *"o objetivo cai no lance 1"*. As outras ~14 morrem em
`_resolver`, que é o Sagaz **não achando a captura de três dentro dos 12
meios-lances de teto**. E as que passam vêm com solução **10,3**, colada nele.

⛔ Para `{pecas: 3, lances: 6}` **a janela e o teto são o mesmo limite**: 6 lances
do jogador são 12 meios-lances, exatamente o teto. Subir só um não traz candidato
de volta — e a janela de 4 prova a direção contrária, com **0 de 3** no mesmo
acervo e nas mesmas posições.

**Decisão:** medir com o teto maior, que é o que o dono já autorizou em
`DECISOES-do-dono.md` §8k-5 (*"se precisarmos subir o teto de lances para
comportar desafios mais interessantes e de maior qualidade, eu não vejo problema
algum"*), com **janela e teto subindo juntos**. Quatro candidatas novas no
script: `{pecas:3, lances:8, teto:16}`, `{pecas:3, lances:10, teto:20}`,
`{damas:2, lances:8, teto:16}` e o controle `{pecas:2, lances:8, teto:16}`.

**Por que vale a pena:** `{pecas: 3}` tem a solução **mais longa das damas** -
10,3 meios-lances contra 3,0 a 9,6 de todas as outras -, e é a única que
ampliaria `damas_capturar_multipla`, que hoje publica uma variante só. Os dois
critérios do dono (§8k-0) apontam para ela: *"de preferência muitos lances"* e
*"entre duas aprovadas, entra a mais longa"*.

**Alternativa descartada:** subir `TENTATIVAS_POR_JOGO["damas"]` de 6 para 10.
Mais tentativas dariam mais posições, mas todas cairiam no mesmo teto - o
orçamento não é o que falta aqui, diferente do caso do Pontinhos em 18/09.

### Decisão 3 — o alvo da medição passa a aceitar UM TIPO

**Contexto:** medir um botão de `damas_capturar_multipla` custava os 80 minutos
da rodada inteira, reimprimindo quatro linhas já decididas.

**Decisão:** `principal` aceita `todos`, um **jogo** ou um **tipo**:

```
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py damas_capturar_multipla
```

A seleção saiu de dentro de `principal` para a função pura `tipos_do_alvo`, e o
motivo é testabilidade: testá-la de dentro de `principal` obrigaria a **rodar a
medição**, e um cadeado que ninguém aguenta rodar não é cadeado.

### O cadeado novo, e o erro que ele pegou no dia em que nasceu

`tests/unitarios/test_medidor_de_variantes.py`, 34 casos, dois provados por
mutação. O que ele guarda:

1. **Toda candidata monta chegada e frase.** Um parâmetro mal escrito
   (`{'peca': 3}`) hoje só estoura depois que o gerador encontra uma posição, no
   meio de um relatório de uma hora.
2. **A janela cabe no teto com que ela será medida.** ⚠️ Este pegou um defeito
   meu na mesma resposta: a primeira versão de `{damas:2, lances:10, teto:16}`
   pedia 20 meios-lances de janela com 16 de teto. A medição teria rodado, saído
   bonita, e descrito uma execução que o gerador não faz.
3. **A seleção pelo alvo**, nas três granularidades.

⚠️ O caso 2 só cobra de quem escreve **teto próprio**, e isso é deliberado: as
variantes que herdam o teto do tipo podem prometer janela maior do que o gerador
alcança - `{damas:2, lances:8}` está no ar assim - e **é por isso que as janelas
de 8 e de 10 medem idêntico**: nenhuma das duas chega a ser exercida, a folga só
está escrita na frase.

---

## 2026-09-12 (tarde) — O dia descoberto, o container de 10 horas, e a régua de qualidade

A primeira execução automática do job no Railway depois da remedição trouxe três
coisas, e nenhuma delas era o que se estava olhando.

### ⛔ 1. Um dia sem desafio, e ele ensina o que `NO LIMITE` significa

Em **2026-09-18** o job tentou `6 × 3 = 18` posições para
`pontinhos_chegar_ao_placar` com `{caixas: 5}`, **recusou as 18** por erro do
adversário, e não houve reprise elegível. A fila ficou com um buraco.

⚠️ **E a variante estava aprovada.** Ela fora medida no mesmo dia, com a regra de
recusa ligada, e deu `1 de 3 no dia mais fraco` — ✅ pelo critério do script. A
lição é sobre o que a medição **é**: uma amostra de **3 dias**. O ano tem 365, e
a quarta amostra deu zero.

⚠️ **O detalhe que apontou a saída: as 18 tentativas custaram 2 segundos.** O
gerador não desistiu por falta de tempo — desistiu porque `tentativas_por_candidato`
valia **6**, global, e o orçamento acabou.

✅ **Decisão do dono:** o número passa a ser **por jogo** — `TENTATIVAS_POR_JOGO`
em `job/gerador.py`, com **Pontinhos 20** e **damas 6**. ⛔ Não pode ser global:
nas damas cada tentativa custa ~30 s de busca, e 20 seriam dez minutos por dia.

⛔ **E a ordem de ataque ficou escrita** (`DECISOES-do-dono.md` §8k-3): mais
tentativas → mais moldes → trocar a variante. **Afrouxar a recusa por erro do
adversário é o último recurso**, e só com decisão dele.

⚠️ **A reprise não é rede, e não vai ser por meses.** Os filtros são ≥20
tentativas, taxa ≥70% e publicação até 2026-07-20 — no `des` não há tentativa
nenhuma, e no `prd` não haverá até existir gente jogando.

### ⛔ 2. O container ficou 10 h 27 min de pé para 3 segundos de trabalho

    06:01:00  Starting Container
    06:01:03  último log do job      ← o trabalho acabou aqui
    16:28:11  Stopping Container

`sys.exit` levanta `SystemExit`, e o interpretador só encerra **depois que toda
thread não-daemon termina**. O `ai-edge-litert` abre um threadpool de XNNPACK na
primeira inferência do Pontinhos (a linha `Created TensorFlow Lite XNNPACK
delegate for CPU` está no log), e esse pool não é nosso para fechar.

⚠️ **Por isso o defeito nunca apareceu antes:** execução que só toca as damas não
carrega o LiteRT e morre sozinha. O dono relatava *"a mais longa foi 12 minutos"*
— eram as execuções sem Pontinhos.

✅ **`os._exit(codigo)`** depois de `flush` nos dois descritores, com a sessão
fechada e a `engine` já descartada. Cadeado que lê o arquivo: quem voltar a
`sys.exit` vê a suíte vermelha.

⛔ **CORREÇÃO, no mesmo dia:** o dono trouxe a fatura (14/08 a 14/09) e ela
desmente a conta acima. O `job-desafio` acumulou **6,86 GB-min de RAM** e custou
**$0,0196** no mês — se o container tivesse ficado 10 h por dia de pé, seriam
~9.405 GB-min e ~$2,18. ⚠️ **Eu li um evento de plataforma (`Stopping Container`)
como tempo cobrado.** O processo já morria. O conserto fica, porque um processo
que não termina é defeito; **mas ele não era o custo**, e afirmar que era mandaria
olhar o lugar errado. ⛔ A medida certa estava a um clique, no painel de uso, e eu
não a pedi antes de afirmar.

✅ **E o job passou a se cronometrar** (`Relatorio.segundos_por_dia`), com
`finally` para o dia que **estourou** entrar também — é justamente o dia caro.
⛔ Sem esse número, *"o job demorou"* e *"o processo não morreu"* são
indistinguíveis no painel do Railway.

### ⛔ 4. Desafio NÃO gera conquista - decisão do dono, e lacuna da spec

> *"Tem que lembrar que estes desafios não podem gerar conquistas. Vencer o Magno
> em qualquer jogo é quase impossível. (...) **Conquista só vale começando jogo do
> zero.**"*

⚠️ **A spec não trata disso** (conferido: `spec.md` só menciona conquista de
passagem, ao citar uma linha antecipada do PRD). É lacuna real, e o
`damas_final_da_base` a tornou urgente: ele entrega uma posição **quase ganha**
contra o Magno, e converter dali não é o que a conquista promete.

⛔ **Não há guarda hoje.** `ProgressaoProvider.registrarPartida` (no app) não
distingue desafio de partida comum. Nada está quebrado porque a tela de desafio
não existe - mas a guarda entra **junto** dela, com parâmetro **obrigatório, sem
valor padrão**, pelo mesmo motivo já escrito no código sobre o `usouPoder`.

⚠️ **Não confundir com XP:** o desafio paga XP (é o laço diário inteiro, com
`tb004_xp_desafio` e teto de 30/dia). O que não vale é **conquista**. E o
`ic_pontua = FALSE` do log é o anti-farm do XP de **partida**, outro caminho e
outro código.

Registro completo em `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8k-9.

### ✅ A FATURA REAL, e o teto de tempo do job

| serviço | RAM média | custo/mês |
|---|---|---|
| `postgres-prd` | 118 MB | $1,20 |
| API prd | 102 MB | $1,11 |
| API des | 89 MB | $0,90 |
| `postgres-des` | 62 MB | $0,63 |
| `job-desafio` | — | **$0,0196** |
| | | **$3,86** |

✅ Dentro dos US$ 5, com **$1,14** de folga. ⛔ **Os quatro serviços de pé 24/7
são 99,5% da conta** — eles vivem 43.200 min/mês; o job viveu ~14.

⚠️ **No job quem custa é CPU, não RAM** ($0,0180 contra $0,0016): o perfil medido
é ~2,8 vCPU durante a execução, que é a busca das damas usando os núcleos que
encontra.

⛔ **O teto é ~27 min/dia** antes de estourar os $5 — e o regime normal fica muito
abaixo, porque o job gera **um** dia por execução (o pico é a recuperação depois
de a fila ser limpa). ⚠️ **Consequência:** o critério *"sem tempos exagerados no
Railway"* não deve ser usado para recusar qualidade; ele existe para pegar
execução fora de controle.

### ✅ 3. A régua de qualidade, dita pelo dono

> *"É resolvível, o usuário vai gastar um tempinho resolvendo ela. O desafio não
> já aparece praticamente resolvido na cara do usuário. Isso é realmente um
> desafio de qualidade."* · *"Se precisarmos subir o teto de lances para
> comportar desafios mais interessantes e de maior qualidade, eu não vejo
> problema algum."*

⛔ **Qualidade do desafio ganha de custo de geração**, e isso agora é regra
escrita (`DECISOES-do-dono.md` §8k). ⚠️ Ela nasceu de um erro meu: apresentei
duas vezes no mesmo dia um custo operacional como se fosse impedimento de
produto — uma variante **aprovada** descrita como pendente por causa da margem, e
um teto descrito como trava.

### O vocabulário, e a unidade que valia duas coisas

⚠️ **`pior 1` / `pior 3` saíram**, a pedido dele: *"tem hora que eu acho que
entendi, mas depois de um tempo não lembro mais o que isso significa"*. ⛔ E o
incômodo era justo — `pior 3` era **bom** e `pior 1` era **ruim**. Viraram
`FOLGA (3 de 3)` · `APERTADO (2 de 3)` · `NO LIMITE (1 de 3)` ·
`SEM DESAFIO (0 de 3)`, com a consequência dita em termos de fila.

⚠️ **E `nu_maximo_de_lances` contava MEIOS-lances.** O dono leu *"teto de 12"*
como doze lances dele — são **seis**, nas damas. Renomeado para
`nu_maximo_de_meios_lances`. ⛔ **Consequência que mudou uma recomendação:** para
`{pecas: 3, lances: 6}` a janela de 6 lances do jogador e o teto de 12
meios-lances são **o mesmo limite**; subir só um não traz candidato de volta.

⏳ **`nu_lances_solucao` ficou com o nome antigo** — é coluna de banco (0018) e
atravessa a API e o contrato do app. Renomeá-la é migração nova.

---

## 2026-09-12 — A remedição das damas: o acervo real ALONGA e ENCARECE, e o "2" pode virar 3

`scripts/medir_variantes_do_editorial.py damas` rodou de novo (77 min, 4.599 s),
e esta é a **primeira medição em que os dois acervos são outros**: o do coroar
somou 185 moldes reais (330 → 515) e o da captura múltipla foi **trocado** por
295 moldes reais. ⚠️ **Medição não é selo vitalício** — o número descreve a
variante *com o acervo daquele dia*, e é exatamente por isso que esta rodada
existe.

Três dias medidos (2026-10-01 / 03 / 05), 3 candidatos pedidos por dia.

### `damas_coroar` — a linha de controle não se moveu

| variante | 11/09 (330 sintéticos) | 12/09 (515, com 185 reais) |
|---|---|---|
| `{damas:1, lances:6}` ← no ar | pior 3 · 7,4 · 88 s | pior **3** · 6,8 · 103 s |
| `{damas:1, lances:4}` ← no ar | pior 3 · 5,2 · 132 s | pior **3** · 6,1 · 176 s |
| `{damas:2, lances:8}` ← no ar | pior 3 · 9,7 · 314 s | pior **1** · 9,6 · 525 s |
| `{damas:2, lances:10}` | pior 3 · 9,4 · 265 s | pior **1** · 9,6 · 532 s |

✅ **A variante de controle saiu idêntica** — pior 3, solução 6,8, e até um pouco
mais rápida. O acervo cresceu 56% e a tarefa que está no ar não mudou de tamanho
nem de disponibilidade. Era o que se queria da soma: acrescentar sem deslocar.

⚠️ **`{lances:10}` continua sendo a mesma tarefa que `{lances:8}`** — 9,6 contra
9,6, `[1,3,3]` contra `[1,3,3]`, 525 s contra 532 s. A decisão de 11/09 (publicar
só a de 8) se confirma no acervo novo, e não por inércia.

⚠️ **A `{damas:1, lances:4}` deixou de apertar tanto, e isso enfraquece a
justificativa dela.** Ela entrou no editorial porque *apertava*: a solução caía
de 6,8 para 4,3 e a geração custava o dobro. Agora a solução cai de 6,8 para
**6,1** — sete décimos de meio-lance. O custo ainda sinaliza aperto (176 s contra
103 s, +71%: o gerador segue recusando candidato), mas o que a pessoa **joga**
quase não difere. ⏳ Não é motivo para tirá-la hoje; é motivo para olhá-la de
novo na próxima mudança de acervo.

### `damas_capturar_multipla` — o acervo consertou o que parâmetro nenhum consertava

| variante | 11/09 (9 sintéticos limpos) | 12/09 (295 reais) |
|---|---|---|
| `{pecas:2, lances:4}` ← no ar | pior 3 · 3,0 · 69 s | pior **1** · 3,7 · 603 s |
| `{pecas:2, lances:3}` | pior 3 · 3,0 · 70 s | pior **1** · 3,7 · 602 s |
| `{pecas:2, lances:2}` | pior 3 · 3,0 · 70 s | pior **1** · **3,0** · 671 s |
| `{pecas:3, lances:4}` | — | ⛔ **0** · 696 s |
| `{pecas:3, lances:6}` | — | pior **1** · **10,3** · 691 s |

✅ **A conclusão de 11/09 caiu, e caiu do jeito que ela própria previu.** Aquela
entrada dizia: *"o tipo é estruturalmente curto, e ⛔ isso não se conserta com
parâmetro: é o que a posição pede"*, e apontava a saída nos **moldes**. Os moldes
mudaram, e o número mudou com eles.

⚠️ **A janela de 2 virou variante de verdade.** Em 11/09 as três janelas davam o
mesmo número **e o mesmo tempo** (3,0 · 70 s), o que é a assinatura de uma janela
que não descarta nada. Hoje `lances:2` se separa das outras duas: 3,0 contra 3,7,
com 70 s a mais de geração. Ela passou a recusar candidato — que é o único
critério pelo qual uma janela merece linha própria no editorial.

### ⚠️ A pergunta do dono, respondida: o "2" pode variar, mas só com janela 6

> *"o capture 2 peças num só lance, este 2 é fixo ou varia?"*

**Varia — e a janela decide se é possível.**

- ⛔ `{pecas:3, lances:4}` dá **zero nos três dias**. Não entra: publicaria dia
  descoberto, e o log diria "sem candidato", que é sintoma e não causa.
- ✅ `{pecas:3, lances:6}` dá pior 1, com solução média **10,3 meios-lances ≈ 5,2
  lances do jogador**.

⚠️ **É a tarefa mais longa que as damas têm** — mais longa até que o coroar de
duas damas (9,6). E é a resposta direta à outra reclamação dele, de 11/09:
*"o usuário entra pra resolver um desafio e não joga praticamente nada"*.
Capturar três de uma vez não é *ver* a cadeia: é **armá-la** durante cinco
lances.

⚠️ **E o aperto tem nome:** 10,3 meios-lances contra um teto de geração de **12**.
A margem é de menos de dois meios-lances. Um molde um pouco mais distante do
objetivo estoura o teto e vira candidato recusado — é isso, e não o acervo, que
explica o `pior 1` dessa linha.

### ⚠️ O preço do acervo real: o pior dia caiu de 3 para 1 em SETE linhas

Sete das oito linhas remedidas saíram com `pior 1` onde antes havia `pior 3`, e o
tempo de geração da captura subiu **9×** (69 s → 603 s). Duas leituras concorrem,
e vale dizer as duas:

1. **É o acervo** — moldes reais, com material 17,3 contra ~7 dos sintéticos,
   exigem busca de verdade, e o gerador recusa muito mais candidato. Um fator 9
   no tempo não se explica por outra coisa.
2. ⚠️ **Pode haver disputa de máquina** — a rodada dividiu o computador com a
   suíte do aplicativo (`flutter test`, 2.715 casos, e `flutter analyze`), e o
   gerador tem teto de **2 s por lance**: sob disputa ele desiste de candidatos
   que teria achado sozinho.

O que separa as duas: ✅ **a linha de controle saiu limpa** (pior 3, 103 s, mais
rápida que em 11/09). Se a máquina estivesse estrangulada, ela cairia junto.
⏳ Ainda assim, `pior 1` é folga zero — uma remedição com a máquina livre é o
único jeito de saber se o número é 1 ou se é 1 **porque eu estava rodando teste
ao lado**. ⛔ E a diferença importa: `pior 1` publica, `pior 0` deixa o dia
descoberto.

### O que fica pendente de decisão

⛔ **Este script não escreve no editorial** — quem lê o número decide. Sobre a
mesa, para o dono:

1. **Entra `{pecas:3, lances:6}`?** Ela dobra a variedade do tipo mais reclamado
   (hoje ele tem **uma** variante só) e é a tarefa mais longa do jogo. O preço é
   `pior 1` com margem de teto apertada.
2. **Entra `{pecas:2, lances:2}`?** Agora que ela se separou, é variante legítima
   pelo critério do projeto — e é barata: mesma tarefa, um terço mais curta.
3. **Remedir com a máquina livre**, antes de qualquer uma das duas, para saber se
   o `pior 1` é do acervo ou da disputa.

---

## 2026-09-12 — A pescaria do COROAR: 185 moldes reais SOMAM, e não substituem

A segunda pescaria na base de produção terminou (`pescar_moldes_de_partidas.py
--tipo damas_coroar`), no mesmo CSV de 4.090 posições de partidas humanas que já
tinha dado o acervo da captura múltipla.

**Funil:** 2.842 nunca coroaram dentro do teto · 636 com a partida já acabada ·
212 já nasciam coroando (166 na brasileira, 46 na anglo) · **400 passaram a
peneira** · **295 serviram a três ou mais modalidades** (220 servem às quatro).

Distância até o objetivo, nos 295: 3L:63 · 4L:38 · 5L:40 · 6L:43 · 7L:32 ·
8L:40 · 9L:18 · 10L:16 · 11L:5.

### A decisão: somar, não trocar

⛔ **O acervo sintético do coroar NÃO saiu**, e é aqui que este caso se separa
do da captura múltipla, medido três horas antes. Lá a troca foi obrigatória
porque a premissa do acervo estava errada — tabuleiros quase vazios (material
~7) nunca concedem cadeia, e por isso os 29 moldes cabiam **todos** em 3 lances.
⚠️ O coroar nunca teve esse defeito: os 330 moldes publicados foram medidos,
cobrem de 5 a 10 lances e estão no ar desde 11/09. Não havia o que corrigir.

**Entraram os 194 de lance 5 ou depois** — o mesmo corte da T049s, que é do dono
(*"o usuário entra pra resolver um desafio e não joga praticamente nada"*). Os
101 mais curtos ficaram de fora apesar de aprovados, e nada foi recaçado: a
medição já anota a distância, então o corte é uma leitura do diário.

⚠️ **Nove dos 194 já estavam no acervo**, achados pela caçada sintética meses
antes. Não é problema — é o sinal de que as duas fontes olham para o mesmo tipo
de final. Sobraram **185**, e o acervo do coroar foi de 330 para **515**.

### O número que explica os dois casos

| | material dos moldes reais | o que se fez |
|---|---|---|
| captura múltipla | **17,3** (sintéticos: ~7) | trocou o acervo inteiro |
| coroar | **9,7** (sintéticos: equivalente) | somou ao acervo |

A diferença de material era a **causa** do problema na captura múltipla. No
coroar não há diferença — porque não havia problema.

---

## 2026-09-12 — A CADEIA LONGA entra no ar: o primeiro tipo com adversario fixo

**A ideia e do dono**, no mesmo dia: *"deixa o usuario conectar tracos de tal
forma que consiga montar uma cadeia extremamente longa, e depois captura-la, ao
inves do adversario"*. E a medida veio com ela: *"talvez voce possa avaliar o
cumprimento pela quantidade de lances seguidos, ja que ao capturar caixa o
humano/CPU continuam jogando"*.

⚠️ **Essa observacao dispensa geometria.** Quem fecha caixa joga de novo, entao
uma **corrida de lances consecutivos e, literalmente, uma cadeia sendo
capturada** — basta ler a fita. ⛔ Mas a medida conta **caixas**, e nao lances: um
unico traco pode fechar duas.

### O que o tipo obrigou a inventar

1. **Uma medida que le o CAMINHO** (`maior_cadeia_capturada`, feito 12). Todas as
   anteriores se leem no estado final; *"em sequencia"* e uma pergunta sobre a
   ordem dos lances, e duas partidas que terminam na mesma posicao podem ter uma
   cadeia de sete e outra de duas.
2. **Um solucionador que NAO e o Sagaz** (`SOLUCIONADOR_POR_TIPO`). ⛔ O Sagaz e o
   pior gabarito possivel aqui: vencer no Pontinhos e partir o tabuleiro em
   cadeias curtas e controlar a paridade — o oposto do que o desafio pede. O
   **arquiteto** joga com tres regras: fecha se ha caixa; senao marca o traco
   seguro que deixa a maior cadeia; em zugzwang entrega a menor.
3. **Um adversario restrito** (`Publicacao.co_personagens`). ⛔ Contra o Magno o
   desafio e **impossivel**: 0 de 30 posicoes. Ele fica com a Cacau e a Pita.

### As medidas que sustentam cada escolha

    quem resolve        >= 5 caixas   >= 6   >= 7
    Magno (para vencer)     33%         7%     0%
    arquiteto               57%        43%    30%

⚠️ **O placar final e o MESMO nos dois** (9,1 e 9,3 de 12): o desafio nao e ganhar
mais, e jogar diferente — exatamente como o dono o descreveu.

    adversario   >= 5   >= 6
    Cacau         57%    43%
    Pita          67%    57%
    Tex           20%    20%
    Magno          0%     0%

**Publicadas:** `{caixas: 6}` (pior dia 3, solucao 20,6 meios-lances) e
`{caixas: 7}` (pior 3, 21,4). ⛔ **`{caixas: 5}` ficou de fora** apesar de medir
pior 3: o criterio nao e gerar, e **separar** — com cinco, um terco dos dias
seria cumprido por quem jogou normal.

⚠️ **Preparo 4, contra os 14 dos outros tipos de Pontinhos.** Cadeia longa se
**constroi**; com o tabuleiro cheio nao ha o que moldar, e o desafio viraria
*"capture o que ja esta la"*.

### ⛔ E a regra de recusa NAO se aplica aqui — pelo segundo motivo

Com ela ligada, as tres variantes deram **pior dia 0**; sem ela, **pior 3**. A
causa e estrutural: no Pontinhos **alguem tem de abrir** uma cadeia — e o
zugzwang, a regra central do jogo —, e a pergunta *"havia um traco seguro?"*
acusa como erro algo inevitavel. Num tabuleiro de quatro tracos ela acusa
**todo** lance que entrega.

⚠️ **Honestamente: aqui o desafio DEPENDE de um adversario que nao joga
perfeito** — e isso e diferente do caso `acima_do_guloso`, em que o erro entra
nos dois lados da conta e se cancela. Nao esta disfarcado: esta **declarado** em
`co_personagens`, e a frase diz contra quem se joga. O que a regra protege e
outra coisa — o desafio que parece dificil por causa de um erro **pontual e
improvavel**.

**E um defeito que a primeira execucao achou:** o arquiteto estourava com
`min() iterable argument is empty` quando a partida acabava antes do teto de
lances. Ele passou a levantar `ValueError`, o mesmo vocabulario da politica, para
quem chama tratar o fim da partida num lugar so.

---

## 2026-09-12 — A regra de recusa derruba TODAS as variantes do Pontinhos

**Contexto.** Com a regra de recusa por erro do adversario ja no gerador (a que o
dono escreveu: *"se ele entregou caixas e existia um traco livre que entregaria
zero, recusa o desafio"*), o medidor de variantes foi rodado duas vezes sobre as
mesmas onze candidatas — uma com a regra ligada, outra com ela desligada e nada
mais mudado. ⚠️ **Foi a primeira medicao pareada**: ate aqui os numeros do
editorial eram todos anteriores a regra.

    variante                        SEM a regra      COM a regra
    ------------------------------  ---------------  ---------------
    fechar_caixas  {4 caixas, 2 t}  pior 2  ← no ar  pior 0   ⛔
    fechar_caixas  {3 caixas, 2 t}  pior 3  ← no ar  pior 1
    fechar_caixas  {5 caixas, 2 t}  pior 2           pior 0   ⛔
    fechar_caixas  {4 caixas, 3 t}  pior 3  ← no ar  pior 3
    fechar_caixas  {6 caixas, 3 t}  pior 1           pior 0   ⛔
    chegar_placar  {7 caixas}       pior 3  ← no ar  pior 1
    chegar_placar  {6 caixas}       pior 3  ← no ar  pior 1
    chegar_placar  {5 caixas}       pior 3  ← no ar  pior 1
    chegar_placar  {8 caixas}       pior 2           pior 0   ⛔
    chegar_placar  {9 caixas}       pior 2           pior 0   ⛔
    chegar_placar  {acima_do_guloso 1, preparo 14}  pior 3 → pior 0   ⛔
    chegar_placar  {acima_do_guloso 2, preparo 14}  pior 3 → pior 0   ⛔

⛔ **Onze de onze caem, e seis vao a zero** — incluindo `{4 caixas, 2 turnos}`,
que **esta publicada**. Uma variante com pior 0 nao e "mais dificil": e dia
descoberto na fila, e o log so dira *"sem candidato"*.

**Por que.** Ja estava medido em 11/09 e agora tem consequencia: nas partidas
reais, **71%** dos lances que entregam 1 caixa tinham um traco seguro
disponivel. Entregar caixa e comum, e o adversario do desafio nao e o Sagaz — e o
personagem do dia, que pode ser a Cacau, que erra de proposito em 80% dos lances.
A regra, aplicada a **toda** a fita do gabarito, exige do personagem uma
perfeicao que o proprio produto decidiu que ele nao tem.

⚠️ **E no tipo `acima_do_guloso` a regra e redundante, nao so cara.** O alvo
publicado e `G + k`, e `G` e calculado **na mesma posicao, contra o mesmo
adversario**: um erro do personagem levanta os dois lados da conta e se cancela.
E por isso que `guloso.py` ja dizia, desde o primeiro dia, que este desenho
*"dispensa o filtro de erro do adversario"* — a dificuldade deixou de vir do erro
dele e passou a vir da escolha de quem resolve.

**Decisao do dono, 12/09/2026: a regra sai SO no tipo em que o alvo vem da
posicao.** Ela continua valendo em *"feche N caixas"*, onde o erro do personagem
entrega o desafio de graca e nao ha nada do outro lado da conta para compensar.
Sai em `acima_do_guloso`, onde ha. No codigo e uma linha nomeada no gerador
(`objetivo_cancela_o_erro`), e nao um `if` no meio do laco; travada por
`test_acima_do_guloso.py`, **com controle** — o mesmo caso confere que a regra
**continua** sendo consultada no tipo de alvo fixo, senao ele passaria igual se
alguem a tivesse desligado para todo mundo.

**Consequencias, no mesmo dia:**

- ⛔ **`{caixas: 4, turnos: 2}` saiu do editorial.** Entrou em 11/09 com pior dia
  2, medido antes de a regra existir; remedida com ela, deu **0**. ⚠️ **Medicao
  nao e selo vitalicio** — o numero descreve a variante *com o gerador daquele
  dia*, e quem nao remede publica um ⛔ achando que publica um ✅.
- ✅ **`{acima_do_guloso: 1}` entrou**, com pior dia **3**, preparo 14 e teto 34.
- ⚠️ **`{caixas: 5}` e `{caixas: 5, turnos: 3}` estavam no ar e nao estavam na
  lista do medidor.** Entraram: variante publicada fora da lista deixa de ser
  remedida justamente quando o gerador muda.
- ⛔ **E um defeito que so apareceu ao publicar a variante:** `job/__main__.py`
  montava as medidas de saida com `publicacao.parametros`, que nesta variante nem
  tem a chave `caixas` (`KeyError` **depois** de gerar, medir e aprovar o
  candidato). O `Candidato` passa a carregar os `parametros` com que foi montado —
  **sem valor padrao**, para quem esquecer descobrir na construcao — e a traducao
  `acima_do_guloso → caixas` virou funcao unica em `editorial.parametros_efetivos`,
  com uma irma (`parametros_para_conferencia`) para os testes que rodam sem
  posicao nenhuma. ⚠️ Havia duas contas para manter iguais; uma discordancia entre
  elas publicaria a frase pedindo 7 com a nota calibrada para outro alvo.

O medidor tambem passou a aceitar botoes de geracao **por candidata**
(`Candidata`): sem isso a variante seria medida com o preparo 8 da publicacao no
ar e levaria um ⛔ pela medicao errada, e nao pela variante.

⚠️ **E a variante `{caixas: 5}` faltava na lista do medidor** apesar de estar no
ar desde 11/09. Variante publicada fora da lista deixa de ser remedida quando o
gerador muda — que e exatamente quando o numero dela pode ter mudado. Entrou.

---

## 2026-09-12 — A pescaria terminou: 184 moldes REAIS, e a premissa que caiu

**Contexto.** A pescaria de `damas_capturar_multipla` nas partidas humanas do
`prd` rodou ate o fim (interrompida uma vez com Ctrl+C e retomada pelo diario,
como previsto). 4.090 posicoes reais peneiradas, 408 aprovadas, **184 moldes**
com tres ou mais modalidades — 128 deles servem as quatro.

⛔ **E ela derrubou o que este documento afirmava em 11/09.** O comentario do
acervo dizia, com medicao por tras, que *"este tipo resiste a geracao automatica,
e o motivo e o jogo, nao a ferramenta"*: capturar duas em sequencia ou estaria
armado de imediato, ou nunca aconteceria, porque a captura obrigatoria e
justamente o que um Sagaz usa para nao conceder cadeia. **Era a FONTE, e nao o
jogo.**

    sinteticas (11/09)    939 candidatas →  29 moldes, TODOS cumprindo em 3 lances
    reais      (12/09)  4.090 candidatas → 184 moldes,  87 deles em 4 lances ou mais

⚠️ **O que separava os dois acervos era o material**, o mesmo diagnostico que ja
tinha explicado os desafios faceis de coroar: as candidatas sinteticas nasciam de
tabuleiros quase vazios (material ~7), onde o adversario tem espaco de sobra para
recusar; as posicoes reais tem material **17,3**, e ai a cadeia se forma. A
distancia ate o objetivo deixou de ser uma coluna so:

    3 lances: 97 · 4: 35 · 5: 30 · 6: 9 · 7: 13

**Decisao.** O acervo sintetico de 29 moldes **saiu inteiro** e foi substituido
pelos 184 pescados. ⚠️ **Substituido, e nao somado:** o gerador sorteia entre os
moldes, entao manter os 29 antigos reintroduziria, em ~14% das publicacoes,
exatamente o desafio banal que a pescaria existe para acabar.

⚠️ **E isso reabriu a §8j do `DECISOES-do-dono.md`**, decidida quando todo molde
cumpria no lance 3 e nao havia escolha a fazer. **O dono decidiu em 12/09/2026:
so os 87 moldes de 4 lances ou mais entram.** A captura multipla deixa de ser *"o
tipo rapido"* da fila e passa a durar como o coroar.

⚠️ **Os 97 curtos nao foram apagados** — saem do diario da pescaria com um
comando, e o comentario do acervo diz qual. ⛔ Mas nao voltam por descuido: um
molde curto no meio do acervo publicaria, de vez em quando, exatamente o desafio
de um toque que a decisao acabou de recusar.

⚠️ **A pescaria de `damas_coroar` ainda nao rodou** (~4,5 h estimadas). Ate la,
aquele acervo continua sintetico — e e o unico dos dois que ainda esta.

---

## 2026-09-11 — A PARIDADE DE CADEIAS LONGAS e o eixo certo do Pontinhos

⛔ **Duas recomendacoes minhas foram derrubadas pelo dono no mesmo dia, e as duas
pelo mesmo motivo: eu estava contando caixas onde o jogo conta CONTROLE.**

**A primeira.** Propus subir o limiar da recusa de 1 para 3 caixas, com o
argumento de que ceder 2 caixas e o proprio double-cross e seria punido. O dono:
*"pra mim isso nao faz sentido"*. **A segunda**, logo depois: afirmei que o
double-cross acontece sempre em zugzwang, e portanto a regra nunca dispararia
sobre ele. ⚠️ **Medido nas partidas reais do `prd` (80 partidas), e falso:**

    entregou | zugzwang (forcado) | tinha saida | % com saida
    ---------+--------------------+-------------+------------
       1     |         44         |     106     |     71%
       2     |         69         |      53     |     43%
       3     |         17         |      10     |     37%
       6+    |         35         |       4     |     10%

⚠️ **Ceder 1 ou 2 caixas COM alternativa segura acontece 159 vezes** — e a
contagem de caixas nao diz se aquilo foi sacrificio de proposito ou burrice. ⛔
**Nenhum limiar separa as duas coisas**, porque a diferenca nao esta no tamanho
do presente: esta em quem fica no controle depois dele.

### O que o dono disse, e que e a teoria do jogo

> *"O jogador que controla a paridade das cadeias longas e quem vence o jogo. (…)
> O jogador inexperiente vai capturar as cadeias longas ate o final e sera
> obrigado a abrir a proxima cadeia longa para a CPU. Ja o jogador experiente vai
> fazer o double dealing (…) ou capturar a cadeia longa ate faltarem somente 2
> caixas (…) e deixa estas 2 ultimas para o adversario, que sera obrigado a
> captura-las e abrir a cadeia longa."*

✅ **E a medida ja existe, e ja esta no backend.**
`analisador_estrutural_pontinhos.extrair_stats_cadeias(M)` devolve
`(qtd_cadeias_longas, total_de_caixas, maior_cadeia)`, e chega aqui pelo
**espelho do laboratorio** que `motores/pontinhos/motor_pontinhos.py` ja poe no
`sys.path` — nao ha nada para portar.

⛔ **A armadilha, custou uma medicao inteira:** `extrair_stats_cadeias` espera a
matriz no formato do **dataset** (`{0,1,8,9}`), e nao a matriz crua da partida
(que tem `-1`). Passando a crua ela devolve **zero cadeias em toda posicao**, sem
erro nenhum — a primeira medicao "provou" que nao havia cadeia longa em lugar
algum. A conversao e `motor_pontinhos.partida_para_dataset(matriz)`.

### Ha material de sobra (80 partidas reais do `prd`)

    posicoes de zugzwang, por cadeias longas no tabuleiro:
        0 cadeias:  30
        1 cadeia : 135
        2 cadeias:  49      <- e aqui que a paridade decide

    **30 das 80 partidas (38%)** chegam a um zugzwang com 2+ cadeias longas.
    A maior cadeia dessas posicoes chega a **10 caixas**.

Projetado nas 4.316 partidas do acervo: ~1.600 partidas com o momento de
paridade.

### ⚠️ E a forma de desafio que o dono desenhou dispensa o filtro

> *"1. Entregamos um estado com caixas a capturar. Se ele capturar de forma
> gulosa ele fecha o jogo com 5 caixas. 2. Se capturar usando double dealing ele
> fecha com 7. 3. O desafio seria: capture 7 ou mais caixas."*

⚠️ **O objetivo passa a excluir a solucao ingenua por construcao.** Nao se
pergunta mais "o adversario errou?", porque a dificuldade deixa de depender do
adversario: ela vem da escolha de **quem resolve**. Duas simulacoes dao o numero:
guloso → `G`; com controle de paridade → `D`; publica-se *"capture `D` ou mais"*
**se, e somente se, `D > G`**.

⛔ **E isso torna o desafio auto-verificavel**: um desafio em que `D == G` nao tem
graça e nao e publicado, sem ninguem precisar opinar sobre dificuldade.

### ✅ MEDIDO em 60 posicoes reais (o dono decidiu: `D` sai do Magno)

O guloso e o **proprio Magno com uma unica diferenca**: quando ha caixa
disponivel, ele a pega. ⚠️ Assim a comparacao isola exatamente a decisao de
**recusar**, em vez de misturar "jogou pior em tudo" com "nao sabe fazer double
dealing". E o adversario e o Magno nos dois casos — se ele mudasse junto, a
diferenca nao seria atribuivel a nada.

    com D > G (viram desafio): 16 de 60  (27%)

    D - G:  +0: 44 | +1: 5 | +2: 6 | +3: 4 | +5: 1

⚠️ **Um dos exemplos saiu `(guloso 5, magno 7)`** — exatamente o numero que o dono
usou ao descrever a ideia, sem ter visto o dado. Projetado nas 87.945 posicoes do
acervo real: **~23 mil** posicoes candidatas.

⛔ **Duas correcoes de desenho que a medicao revelou:**

  1. **`D` e `G` tem de ser calculados contra o PERSONAGEM DO DIA**, e nao contra
     o Magno. O adversario publicado pode ser a Cacau (epsilon 0,80); um `D`
     medido contra o Magno descreveria outra partida, e o numero publicado nao
     valeria para o desafio que foi ao ar.
  2. **`D` ser alcancavel pelo Magno nao quer dizer alcancavel por gente.** Quem
     responde isso e a regua (`job/regua.py`), medindo os mascotes — e aqui ela
     finalmente tem um trabalho de verdade, em vez de confirmar o obvio.

---

## 2026-09-11 — A pesca medida no acervo do `prd`, e o pescador do Pontinhos

O dono exportou do `prd` os lances de damas (4.519 posicoes, contra 2.034 do
`des`) e pediu: *"para os 2 jogos, se conseguirmos pescar os desafios da base de
producao sera o melhor dos mundos, pois dispensaria mecanismos complexos de
geracao de desafios."*

### ✅ Damas: medido, e funciona

Calibracao em amostras de 48 posicoes sorteadas do acervo real (4.090 unicas
depois do espelho), com 14 processos:

    tipo                     | rendimento | material medio | distancias
    -------------------------+------------+----------------+--------------
    damas_capturar_multipla  | 4 de 48    | 16,8 pecas     | 3, 4, 4, 7
    damas_coroar             | 3 de 48    | 10,0 pecas     | 3, 7, 8

⚠️ **Compare com o acervo sorteado:** 7,0 e 6,0 pecas, sempre. E o de captura
tinha **zero** moldes com distancia ≥5 — a pesca achou um de 7 na primeira
amostra de 48.

**Projecao para o acervo inteiro:** ~340 moldes de captura e ~208 de coroar.
⛔ **Custo: ~11 h de CPU** (peneira + medicao nas quatro modalidades), que e
comando do dono, nao do assistente.

### ⚠️ Pontinhos: a pesca e conversao, mas NAO conserta o que o dono relatou

A posicao do Pontinhos **e o conjunto de tracos marcados**, e marcar um traco
nunca desmarca outro. Logo **todo prefixo de uma partida real e uma posicao
real** — sem motor, sem busca, sem custo. `scripts/pescar_posicoes_pontinhos.py`
converte o CSV de lances no NPZ que `posicoes_de_autoplay_pontinhos.carregar` ja
le. Provado com os dados do `des`: 167 partidas, **4.251 posicoes distintas**, bem
distribuidas em todas as fases, e ⚠️ **as 167 reproduziram sem um unico traco
repetido** — o log e integro.

⛔ **Mas trocar a fonte nao resolve o relato** *"os desafios dos pontinhos sao
quase sempre baseados numa jogada errada do personagem"*. Quem seleciona e o
gerador, pela pergunta *"o objetivo cai aqui?"*; como o objetivo e *"feche N
caixas"* e fechar cadeia **exige que o adversario abra**, a selecao continua
concentrada no instante seguinte a uma abertura, venha a posicao de onde vier.
⚠️ O problema esta no **objetivo**, nao na fonte.

⚠️ **E o acervo de autoplay tem 897 mil posicoes** contra as ~4 mil por
167 partidas reais: no Pontinhos a pesca troca variedade por representatividade,
e essa troca e uma decisao de produto, nao uma correcao de defeito.

### ⛔ O cadeado do `consultar_des.py` recusava portugues

A consulta que pesca lances do Pontinhos foi recusada pelo proprio script:
*"isto nao e uma consulta de leitura: **do**"*. A palavra vinha do comentario
*"os lances **do** Jogo dos Pontinhos"*, e `DO` e palavra-chave do Postgres.

⚠️ **Todo comentario em portugues tem "do", "da" ou "com"**, e a diretriz do
projeto manda comentar tudo — o cadeado recusaria praticamente qualquer SQL
comentado. `sem_comentarios()` agora tira `--` e `/* */` antes da conferencia.
⚠️ O preco, dito em voz alta no teste: `-- DELETE` deixa de ser recusado. Esta
certo — e comentario, o banco nao o executa, e **quem defende de verdade e a
transacao `READ ONLY`**.

---

## 2026-09-11 — Por que os desafios de damas sao faceis: o MATERIAL

**O relato.** *"Os desafios de coroar damas tem muitos lances agora, no entanto
estao absurdamente faceis. E basicamente so seguir em linha reta com a peca ate o
final, nao tem desafio algum."*

⛔ **Ele estava certo, e a causa nao era a distancia — era o material.** Medida
tirada do `des`, comparando o que o acervo produz com o que acontece em partida:

    posicao de...                   | nos MOLDES sorteados | em PARTIDAS REAIS
    --------------------------------+----------------------+------------------
    coroar                          |  6,0 pecas (SEMPRE)  | 12,3 pecas
    captura de 3+ pecas             |  7,0 pecas (SEMPRE)  | 17,6 pecas

⚠️ **O "sempre" e literal:** os 330 moldes de `damas_coroar` tem exatamente 3
brancas e 3 pretas, e os 29 de `damas_capturar_multipla`, 3 e 4. Nao e tendencia
estatistica — e parametro escrito a mao em `cacar_moldes_damas`.

⛔ **E ha um defeito pior dentro dele.** `candidatas_para_coroar` sorteia a ponta
de lanca em 5..12 e as pretas em **13..24**. As brancas coroam em 1..4 e andam
para numeros menores; as pretas andam para numeros maiores. ⚠️ **As pretas
nasciam ATRAS da peca que ia coroar, em todos os 330 moldes** — nao havia como
interceptar. O comentario da funcao dizia *"tres pretas no miolo, que e onde elas
atrapalham sem fechar o caminho"*; elas nao atrapalhavam nada.

### ⚠️ A licao, que ja custou duas correcoes erradas

Foram tres criterios tentados, e os dois primeiros mediam a coisa errada:

  1. **distancia ate o objetivo** — mede COMPRIMENTO. Produziu desafios longos e
     vazios, que foi o relato acima;
  2. **material minimo** — mede POPULACAO. E so uma hipotese de que ha oposicao;
  3. ✅ **a regua** (`job/regua.py`) — mede o que os mascotes conseguem, que e a
     unica definicao operacional de dificuldade que o projeto tem. ⚠️ E ela ja
     vinha avisando: os desafios de coroar saiam com *"banal por 0,07"* no log, e
     a selecao de moldes nao a consultava.

### A pesca em partidas reais (ideia do dono, medida no mesmo dia)

`scripts/pescar_moldes_de_partidas.py` troca **so a fonte** das candidatas: em vez
de sortear, le posicoes que aconteceram. ⚠️ **As damas ja gravam a posicao** —
`jogo_damas.tb002_jogada.co_fen_antes` guarda a FEN antes de cada lance —, entao
nao ha o que reconstruir. A peneira e a medicao sao as mesmas, importadas de
`cacar_moldes_damas`, e nao copiadas.

**O que a sondagem mediu** (37 partidas de damas no `des` → 1.777 posicoes unicas
depois do espelho, 1.421 com 10+ pecas e uma pedra a ate 6 fileiras):

  · **rendimento: 1 em 36** (~2,8%), a ~2,5 s de parede por posicao com 12 processos;
  · a unica aprovada tem **14 pecas** e distancia **10 lances** — exatamente o
    perfil que faltava;
  · ⚠️ **o motivo das 34 reprovas foi `nao_cumpriu_no_teto`**: numa posicao real
    com material, o Sagaz jogando os dois lados **nao consegue** coroar em doze
    lances. Isso e a confirmacao de que a posicao tem oposicao — e ao mesmo tempo
    o aviso de que *coroar* e um objetivo caro em meio de jogo.

⛔ **Consequencia de volume:** ~1 molde por partida real. Um acervo de 300 moldes
pede ~300 partidas de damas, e o `prd` e que as tem. A extracao e do dono (⛔ o
assistente nao conecta no `prd`).

### ⚠️ E o Pontinhos: a cadeia entregue NAO e anomalia do gerador

O dono estranhou um lance do adversario que entregava 6 caixas. Medida das
cadeias reais nas 167 partidas do `des` (ilhas de lances consecutivos do mesmo
jogador):

    1 caixa: 318 | 2: 258 | 3: 68 | 4: 92 | 5: 24 | 6: 38 | 7: 15 | 8: 7 | 9: 3 | 10: 4 | 11: 2

**253 turnos fecharam 3 ou mais caixas; 69 fecharam 6 ou mais.** Entregar uma
cadeia e como o Jogo dos Pontinhos termina — alguem e obrigado a abrir. ⚠️ O que
resta de vies nao e a cadeia existir: e o gerador **selecionar** posicoes por
"existe cadeia grande aqui", o que concentra a fila no instante imediatamente
posterior a abertura. Pescar de partidas reais ataca justamente isso, porque a
posicao entra por ter acontecido, e nao por ser conveniente.

---

## 2026-09-11 — A varredura por funcoes sem teste, e o que ela achou

**De onde veio.** No mesmo dia, `regua.tentativa_com_motor` revelou um defeito de
meses: aplicava o nivel do mascote medido aos **dois lados** do tabuleiro, e a
regua media *"Cacau contra Cacau"*. ⛔ **O comentario no topo do modulo descrevia
o comportamento certo** — so o codigo nunca o cumpriu.

⚠️ **O que deixou isso durar foi a ausencia de teste:** a funcao nao era
mencionada em lugar nenhum da suite. Entao a pergunta natural virou uma
varredura: *quais outras funcoes publicas nao aparecem uma unica vez nos
testes?*

**Nove.** Duas de infraestrutura (`banco.py`), uma criada no mesmo dia
(`regua.taxa_media`, ja coberta indiretamente), e seis de dominio.

### (a) `estado_terminal.provar_termino` ganhou cadeado

⚠️ Ela guarda uma garantia declarada em documento — *"toda partida de desafio
chega a estado terminal, provado **na geracao**"* (`CLAUDE.md`, Bloco 1c) — e
nao tinha um caso sequer. Quatro entraram, todos com dubles (⛔ sem motor de
verdade, para caberem na suite):

  · partida que ja nasce terminada;
  · ⚠️ **a contagem e de lances JOGADOS**, e nao de perguntas ao arbitro — o laco
    pergunta antes de cada lance, entao a quarta pergunta responde "acabou" numa
    partida de **tres** lances. Um erro de um aqui nao quebraria nada
    visivelmente;
  · ⛔ partida que nao acaba dentro do teto **reprova** — e o caso que a funcao
    existe para pegar;
  · ⚠️ motor sem lance legal **pergunta ao arbitro** em vez de supor: se o motor
    nao tem lance e o arbitro diz que a partida segue, isso e contradicao, e a
    prova nao pode passar por cima dela.

### (b) ⛔ `gabarito.lance_chave_padrao` era CODIGO MORTO — e foi removida

Ninguem a chamava: o gerador ja recebe o numero pronto do julgamento
(`julgamento.nu_lance_cumpre_desafio or numero`).

⚠️ **A prova de que nunca foi exercitada estava nela mesma:** a docstring
declarava um parametro `(quantos) -> Julgamento` e o corpo chamava a funcao **sem
argumento nenhum**. Uma unica execucao teria levantado `TypeError` — e foi
exatamente o que aconteceu ao escrever o primeiro teste dela.

⛔ **Codigo morto com docstring divergente e pior que codigo morto:** quem
precisasse do lance chave um dia leria a docstring, escreveria o chamador
conforme ela, e descobriria a divergencia em producao. A nota ficou no lugar da
funcao — quem a procurar daqui a um ano acha o motivo, e nao um vazio.

⚠️ **As outras quatro ficaram sem cadeado, e isso e escolha:** `versao_do_motor_de`
e `modalidades_declaradas` sao leitura de constante, `tracos_da_mascara` ja e
exercitada de lado pelos testes do acervo de autoplay, e `reprise.linha_para_copia`
so tem o que provar quando houver desafio antigo com tentativas reais — hoje ela
devolveria vazio em qualquer teste, que e o que ela ja faz em producao.

---

## 2026-09-11 — A cacada de 1.000, e o acervo de moldes refeito por DISTANCIA

**1.000 candidatas por tipo, 14 processos, ~1 h de maquina.** E a primeira
cacada grande do projeto, e ela so coube numa noite por causa da paralelizacao
da mesma tarde.

### `damas_coroar`: o problema do dono estava no acervo, e acabou

> *"Todos sao resolviveis em 3 lances no total. O usuario entra pra resolver um
> desafio e nao joga praticamente nada. Consegue resolve-los em uns 10 segundos
> e sai do App?"*

Ele tinha razao, e a causa nao era o gerador: **os moldes em uso tinham sido
cacados com o alvo *"objetivo no lance 3"*** (`LANCE_MINIMO`), e a fila mostrava
exatamente o que se pediu a cacada.

Dos 999 candidatos: 549 passaram a peneira (335 s), 540 serviram a tres ou mais
modalidades. A distribuicao da **distancia ate o objetivo**:

    lance  3 ->  90     lance  7 ->  41
    lance  4 -> 120     lance  8 ->  69
    lance  5 ->  83     lance  9 ->   6
    lance  6 -> 127     lance 10 ->   4

✅ **Ficaram os 330 com objetivo no lance 5 ou depois** — o dobro do acervo
anterior **inteiro** (161). ⛔ Os 210 mais curtos foram descartados **apesar de
aprovados pela cacada**: eles publicariam o desafio de dez segundos de novo.

⚠️ **E nao se recacou nada para isso.** A cacada ja anota a distancia molde a
molde; quem corta e `scripts/selecionar_moldes_damas.py`, em segundos. ⚠️ **A
separacao importa:** medir custa horas e o criterio pode mudar — misturar os dois
faria toda mudanca de criterio custar outra noite.

**Medido depois da troca**, gerando quatro dias reais: solucoes de **9, 3, 5 e 9**
meios-lances, contra **3, 3, 3** antes. A media dobrou.

### `damas_capturar_multipla`: agora esta medido que nao tem jeito

O funil das 939 candidatas conta a historia inteira:

    621  nunca cumpriram dentro do teto
    200  ja nasciam com a cadeia armada (objetivo no lance 1)
     51  partida acabada
     67  passaram a peneira
     29  serviram a tres ou mais modalidades

⛔ **Dos 29, vinte e oito cumprem no lance 3 e um no lance 4. Zero com distancia
5 ou mais** — contra 330 no `damas_coroar`, na mesma cacada e com o mesmo
esforco.

⚠️ **Nao e falta de cacada, e o jogo.** Capturar duas em sequencia ou esta
disponivel de imediato, ou nao acontece: a captura obrigatoria das damas e
justamente o que o adversario usa para nao conceder. As tres janelas medidas
(`lances` 2, 3 e 4) deram **3,0 meios-lances** em todas, com ate o tempo
identico.

⏳ **Fica uma decisao para o dono, e ela nao e tecnica:** aceitar que este e o
tipo rapido da fila, ou tira-lo do rodizio. Enquanto nao decidir, ele publica —
com 29 moldes, tres vezes o acervo anterior.

### ⛔ E o job nao pode morrer por causa de uma MENSAGEM

Ao medir o acervo novo, um `print` de descarte derrubou o processo:

    UnicodeEncodeError: 'charmap' codec can't encode characters

⚠️ O console do Windows e cp1252, e o log deste job e cheio de `⚠️` e `⛔`. No
Railway nao ha problema (stdout e UTF-8), mas **localmente o primeiro emoji mata
o processo — no meio do trabalho**, depois de gerar e medir.

`job/__init__.py` passou a reconfigurar `stdout`/`stderr` para UTF-8 com
`errors="replace"`. ⚠️ **Ali, e nao em cada ponto de entrada**: o job e rodado de
quatro lugares (o `-m job`, os dois scripts, os testes), e uma chamada em cada um
envelheceria torto — bastaria um script novo esquecer.

---

## 2026-09-11 — A cacada de moldes passa a usar todos os nucleos

**A pergunta do dono:** *"Para recacar moldes com alvo de distancia maior essas
horas nao seriam reduzidas se seu script passar a usar 14 nucleos do meu Ryzen
5700X?"*

Seriam. A cacada e um caso de livro: cada candidata e independente de todas as
outras, nao ha estado compartilhado e o trabalho e 100% CPU.

⛔ **`threading` nao serve** — o motor e Python puro, e o GIL faria catorze
threads se revezarem num nucleo so; o programa ficaria **mais lento** que a
versao sequencial. E `multiprocessing`.

### ⚠️ O que quase passou despercebido: o teto de TEMPO invalidaria a medicao

O orcamento do motor para **no que vier primeiro** — nos ou segundos. Medido
antes de paralelizar: **~0,66 s por lance**, contra um teto de 2,0 s. Numa
maquina ociosa o teto de tempo nunca mordia, e o criterio efetivo era o numero
de nos.

⛔ **Em paralelo isso deixa de valer.** Catorze processos disputando oito nucleos
fisicos deixam cada busca mais lenta em tempo de **parede**, sem mudar o numero
de nos. Com o teto antigo, a busca pararia mais cedo — e ⛔ **o resultado da
cacada passaria a depender do quanto a maquina estava ocupada**. Uma "medicao"
que muda conforme o dono abre o navegador nao e medicao.

**Decisao: o teto de tempo sobe (30 s na peneira, 60 s na medicao) e passa a ser
rede de seguranca**, nunca criterio. Quem manda e o numero de nos, que e
identico em qualquer maquina e com qualquer carga.

⚠️ **Isto tambem melhora a versao sequencial**, e de graca: os poucos lances
caros que estouravam os 2 s agora terminam a busca.

### Detalhes que o Windows impoe

  · ⚠️ **as funcoes de trabalho sao de MODULO**, e nao closures: o `spawn` do
    Windows re-importa o arquivo em cada processo e localiza a funcao pelo nome.
    Uma closure daria `PicklingError` depois de o Pool ja ter aberto;
  · ⚠️ **o `if __name__ == "__main__"` deixa de ser estilo**: sem ele, cada
    processo filho re-executaria a cacada inteira ao importar o modulo;
  · ⚠️ **os motivos de descarte voltam no RETORNO** de cada tarefa. Um `Counter`
    global seria incrementado em catorze copias, e nenhuma delas chegaria ao pai.

### O padrao

`--processos N`, com padrao `cpu_count() - 2`. ⚠️ **Dois de fora de proposito**:
o dono roda isto na maquina que ele usa, e uma cacada que trava o computador e
uma cacada que ninguem deixa terminar. `--processos 1` roda em sequencia, e e o
modo de depurar — o rastro de uma excecao aparece inteiro.

---

## 2026-09-11 (madrugada) — O espelho, e a correcao de uma correcao

**Contexto.** A correcao da vespera (*"a variacao passa a ser par, para a pessoa
ser o jogador 1"*) estava certa no diagnostico e **errada na saida**. A execucao
seguinte mostrou o preco, no mesmo log:

  · ⛔ **2026-09-11 ficou SEM DESAFIO.** `damas_capturar_multipla` descartou nove
    posicoes seguidas por *"o objetivo cai no lance 1"*, nao sobrou candidato, e
    a reprise tambem nao tinha o que copiar - o pior caso operacional previsto;
  · ⛔ **as damas viraram desafios de dois lances.** As tres linhas de damas da
    fila sairam com `nu_lances_solucao = 3` (tres **meios**-lances). O dono: *"o
    usuario entra pra resolver um desafio e nao joga praticamente nada. Consegue
    resolve-los em uns 10 segundos e sai do App?"*.

⚠️ **A causa das duas coisas e a mesma: o preparo CONSOME a distancia ate o
objetivo.** Os moldes foram cacados como posicoes a ~3 lances do alvo; gastar
dois deles em variacao deixa o desafio a um lance - ou a zero, e ai ele e
descartado pelo cadeado de trivialidade.

### A saida: variar UM lance e ESPELHAR

`job/espelho_de_damas.py` gira o tabuleiro 180 graus e troca as cores. A posicao
resultante e **a mesma tarefa vista do outro lado**, com o lado a jogar tambem
trocado - entao um lance de variacao (que preserva a distancia) seguido do
espelho devolve uma posicao com as **brancas** a jogar, que e o jogador 1.

⚠️ **Isto so vale porque as damas sao simetricas sob essa transformacao**, e isso
e afirmacao sobre o **motor**, nao sobre a aritmetica: o cadeado pergunta ao
motor o numero de lances legais dos dois lados do espelho, nas quatro
modalidades, sobre os 170 moldes. ⛔ Num jogo com regras assimetricas por cor o
espelho estaria errado - por isso o modulo leva o nome do jogo.

⚠️ **A casa `n` vira `33 - n`**, e a casa escura continua escura: a rotacao leva
`(l, c)` para `(7-l, 7-c)`, e `14 - (l+c)` tem a mesma paridade que `l + c`.

⛔ **O `K` viaja junto.** Uma dama espelhada que virasse pedra daria uma posicao
legal e silenciosamente diferente - a pior especie de defeito desta feature.

### O que continua em aberto: as damas ainda sao curtas

⚠️ **O espelho nao conserta isso, e nao deveria.** Com um lance de variacao as
solucoes voltaram a 3 e 5 meios-lances - melhor, mas ainda curto para o gosto do
dono. A razao e anterior ao preparo: **os moldes foram cacados com o alvo
*"objetivo no lance 3"***, entao a fila reflete exatamente o que se pediu a
cacada.

Os dois caminhos, ambos medicao longa e portanto **comando do dono**:

  1. medir a variante `{damas: 2}` (coroar **duas** damas), ja escrita em
     `A_MEDIR` de `scripts/medir_variantes_do_editorial.py` - e literalmente o
     que o dono sugeriu (*"se fosse ao menos coroar 2 damas"*);
  2. cacar moldes com alvo de distancia maior.

## 2026-09-11 (madrugada) — O painel ganhou o id, rotulos legiveis e o erro de proposito

Tres pedidos do dono na primeira curadoria de verdade, e o terceiro veio de uma
pergunta que valia mais que o pedido.

### (a) O `id_desafio` no cartao

> *"Traga o id_desafio para o Painel para que possamos discutir os desafios sem
> que eu precise printar telas."*

Inteiro, em monospace e com `user-select: all`. ⛔ Encurtar para oito caracteres
obrigaria a voltar ao banco para saber de qual linha se fala - o trabalho que ele
esta tentando evitar.

### (b) Os rotulos das arestas se sobrepunham

O rotulo de uma vertical, deitado, tem a largura de uma casa inteira e encosta no
da horizontal vizinha. Agora ele vai **de pe** (`rotate(-90)`), na mesma direcao
do traco que nomeia, e o tabuleiro da fita e maior que o da miniatura **porque
leva texto**.

### (c) ⚠️ O lance que a CPU erra de proposito agora aparece

> *"Este desafio depende do Tex fazer uma jogada muito ruim e ate mesmo improvavel
> (...) Nao entra na minha cabeca como pode ter feito esta escolha? Sera que este
> lance caiu no epsilon que ele joga errado?"*

Caiu: o Tex tem `epsilon = 0,14` no contrato de dificuldade. A cada jogada
tatica ele sorteia, e em 14% das vezes joga **fora** do melhor lance.

⚠️ **A informacao ja existia e era jogada fora.** `politica.py` devolve um
`co_acao` por lance (`cnn_epsilon_aleatorio` quando errou de proposito), e o
gerador guardava so a notacao. Agora o `co_acao` entra no gabarito e o painel
marca o quadro.

⛔ **E a pergunta seguinte dele e a boa:** *"e se nao cair neste epsilon na
partida real?"*. Com a semente publicada, cai — mesmo nivel e mesma semente
escolhem o mesmo lance. Mas isso vale enquanto a pessoa seguir o gabarito; por
outro caminho o sorteio encontra outra posicao. ⚠️ **Quem responde se o desafio
depende do erro e a REGUA**, que mede 20 execucoes com sorteios diferentes - e e
por isso que a marca no painel nao decide nada sozinha: ela diz onde olhar.

### (d) E o assistente passou a consultar o banco sozinho

> *"Estou cansado de ficar consultando o banco e trazendo os dados das tabelas
> para voce."*

`scripts/consultar_des.py` le `DATABASE_URL_DES` de
`ferramentas/debug-bancos/ambientes.env` (fora do Git, ja e o catalogo dos dois
bancos) e roda a consulta numa transacao `READ ONLY`. ⛔ Tres travas: so a URL do
`des`, a transacao somente-leitura imposta **pelo banco**, e a conferencia de
palavra - que e a mais fraca das tres e existe para dar a mensagem boa, nao para
ser a defesa.

---

## 2026-09-11 (noite) — Tres perguntas do dono sobre o painel, e duas eram defeitos

O dono curou a primeira fila de verdade e voltou com tres observacoes. Duas
viraram correcao; a terceira virou descarte.

### (a) ⛔ Nas damas a pessoa estava jogando de jogador 2

> *"No App eu sou sempre as pecas e arestas azuis. Nas damas o humano sempre joga
> com as pecas iniciando na parte de baixo do tabuleiro, nao no topo. No painel
> isso aparece tudo invertido."*

⚠️ **Nao era o painel.** Todo desafio de damas saía com `vez_de: -1` - a pessoa
como **jogador 2**, vermelho, com as pecas no topo. O `CLAUDE.md` diz o
contrario com todas as letras: *"jogador 1 = AZUL e jogador 2 = VERMELHO.
Sempre. (...) No modo contra a CPU, o humano e o Jogador 1"*.

**A causa era aritmetica.** O molde tem as brancas a jogar, e os moldes foram
cacados para que **as brancas** cumpram o objetivo; sobre ele o gerador jogava
**um** lance de variacao, e um lance troca o lado. Numero impar de lances =
solucionador trocado.

**Decisao: a variacao passa a ser par** (`2` com preparo 8). ⛔ Zero foi recusado:
sem variacao, todo desafio tirado do mesmo molde seria a mesma posicao.

⚠️ **O Pontinhos ja estava certo** (`vez_de: 1` em toda linha), e foi isso que
escondeu o defeito - metade da fila parecia bem.

### (b) ⛔ O gabarito nao se reproduzia, e a regua media outra partida

> *"E garantido que o adversario fara os lances que estao postos no gabarito caso
> o humano jogue as mesmas jogadas do gabarito no seu turno?"*

A resposta, antes desta correcao, era **nao** - e por dois motivos independentes:

  · ⛔ **o gabarito era Sagaz contra Sagaz.** `_resolver` recebia
    `nivel=NivelDeMotor.SAGAZ` e o usava para **todos** os lances. Mas o desafio
    publica `co_personagem` como adversario: nos dias da Pita, a pessoa enfrenta
    uma Pita, que nao responde o que um Sagaz responderia;
  · ⛔ **a regua media "Cacau contra Cacau".** `tentativa_com_motor` aplicava o
    nivel do mascote medido aos dois lados do tabuleiro.

⚠️ **O mais desconfortavel do segundo caso: o comentario estava certo.** O
cabecalho de `regua.py` ja dizia *"o adversario do dia esta do outro lado do
tabuleiro; medir com ele seria perguntar 'a Pita resolve um desafio contra a
Pita?', que nao e a pergunta"* - e era exatamente isso que o codigo fazia, ha
meses. ⚠️ `tentativa_com_motor` **nao tinha teste nenhum**; e a licao a levar.

**Decisao: cada lado joga com o seu nivel**, na geracao e na medicao. O lado de
quem resolve usa o nivel de quem resolve (Sagaz no gabarito, o mascote medido na
regua) e o outro lado usa sempre `NIVEL_POR_PERSONAGEM[co_personagem]`.

⚠️ **A semente e o que torna isso uma garantia**: ela e publicada (RF-DES-206) e
derivada por lance, entao o mesmo nivel com a mesma semente escolhe o mesmo
lance - inclusive nos niveis que erram de proposito, cujo `epsilon` e sorteado a
partir dela.

⛔ **Consequencia obrigatoria: a fila inteira precisa ser regerada**, e a
calibracao anterior nao vale mais. As taxas mudam porque o adversario mudou.

### (c) A solucao "banal" - e o dono tem razao, mas o job ja tinha dito

> *"Esta solucao me parece extremamente banal. Ate um macaco treinado conseguiria
> resolver. Se fosse ao menos coroar 2 damas (...) Este e um tipo de desafio que
> eu recusaria."*

Era o `55a03cfd` (coroar 1 dama, casa): Cacau 90%, Pita 95%, Tex 100%, media
**0,95**. ⚠️ **O job ja o tinha marcado**: *"taxa media 0.95 (acima por 0.15)
fora da banda"*. O julgamento do dono e o da regua bateram - o que e a melhor
evidencia, ate aqui, de que a banda de 70-80% esta no lugar certo.

⏳ **E o "coroar 2 damas" que ele sugere e a variante `{damas: 2}`**, ja escrita
em `A_MEDIR` de `scripts/medir_variantes_do_editorial.py` e ainda **nao medida**.
E a proxima medicao a pedir.

---

## 2026-09-11 — A primeira execucao real no Railway, e os quatro defeitos que so ela achou

**Contexto.** Ate aqui o job tinha rodado **local**, contra o mesmo banco `des`.
O dono contestou essa escolha - *"nao e melhor roda-lo no servidor do Railway
pra ja corrigir qualquer problema la?"* - e estava certo: rodar local prova o
codigo e nao prova a operacao. A primeira execucao no servico do Railway gerou
**6 dias de 7** e terminou em `crashed`. Os quatro achados abaixo saem dela.

### (a) ⛔ Um desafio de UM lance, com os moldes ja limpos

`72542794` foi publicado com `js_solucao` de um unico lance (`21x30x23`) e a
regua marcando **20/20 nos tres mascotes**. T049g tinha removido os moldes
triviais na vespera, e mesmo assim.

⚠️ **O cadeado olhava a posicao errada.** O que vai ao ar nao e o molde: e o
molde **mais um lance de variacao** (`gerador._preparar_damas`). Um lance basta
para armar uma cadeia de captura que o molde nao tinha - e ninguem perguntava
nada sobre o resultado dessa soma.

⛔ **E havia um segundo erro dentro do primeiro: a variacao troca o lado.** O
molde tem as brancas a jogar (`W:`); depois de um lance quem joga sao as
**pretas**, e e com elas que a pessoa resolve (`vez_de: -1` em toda linha de
damas ja gravada). `job/moldes_de_damas.py`, escrito para perguntar *"as brancas
cumprem?"*, perguntava pelo lado que nao resolve nada.

**Decisao.** As duas metades foram consertadas juntas, porque uma sozinha nao
resolve: as perguntas passaram a ser sobre **quem esta a jogar** na FEN recebida
(`_lado_e_adversario`), o que as torna validas para molde **e** para posicao
publicada; e o gerador passou a fazer a pergunta **na posicao preparada**,
descartando a tentativa. O cadeado do molde continua, como peneira barata.

⚠️ **Alternativa considerada e recusada:** deixar so o cadeado do gerador. Ele
pegaria tudo, mas gastaria a variacao inteira antes de recusar - e o molde ruim
voltaria a ser sorteado no dia seguinte.

### (b) ⛔ `InternalClientError` matou o dia 7/7

    asyncpg.exceptions._base.InternalClientError:
    cannot switch to state 15; another operation (2) is in progress

A engine do job tinha `pool_size=1` + `pool_pre_ping=True`, e o comentario que
justificava o ping descrevia o problema **certo**: a geracao de um dia passa
minutos em CPU sem tocar no banco, e o proxy do Railway derruba a conexao parada.

⛔ **A defesa e que estava errada.** O pre-ping abre uma transacao para testar a
conexao; numa conexao derrubada o asyncpg devolve um `InternalClientError`, que
o dialeto do SQLAlchemy **nao reconhece como desconexao**. Em vez de trocar a
conexao (que e o que o pre-ping existe para fazer), o erro sobe.

**Decisao: `NullPool`.** Sem pool nao ha conexao dormindo, e o problema deixa de
existir por construcao. O preco - uma conexao TCP nova por operacao - e
irrelevante num processo que acorda uma vez por dia e passa a maior parte do
tempo em CPU. ⛔ `pool_recycle` foi recusado (so encurta a janela) e um
`try/except` em volta da consulta tambem (reintroduz o erro em cada chamada nova
que alguem escrever).

### (c) ⚠️ O relatorio trocava o SINAL do problema

A linha `⚠️ [job] FORA DA BANDA: ['2026-09-11: taxa media 0.10 fora da banda
[0.70, 0.80]']` nao dizia a taxa: `0.10` era a **distancia**. O caso real era
taxa **0.90** - dez pontos **acima** do teto, um desafio banal - e o log se lia
como um desafio duríssimo. ⛔ Um relatorio que troca o sinal manda investigar o
lado errado.

A media virou `regua.taxa_media()` - ela ja existia identica em `dentro_da_banda`
e `distancia_da_banda` - e a linha passou a dizer taxa, lado e distancia.

### (d) A curadoria era impossivel na pratica

O dono abriu o painel e relatou: *"realmente fica muito dificil para mim aprovar
sem conseguir ver as possibilidades de jogadas. O painel deveria ao menos exibir
a solucao de gabarito, lance por lance. Olhando so o JSON dos lances fica muito
dificil para mim visualizar isso."*

**Decisao: o gabarito passa a carregar a posicao depois de cada lance**, e o
painel desenha a sequencia.

⛔ **Quem grava a posicao e quem TEM o motor.** Aplicar `21x30x23` e trabalho do
motor de damas, e a imagem da API nao o importa - ela nao instala `numpy`, e nao
vai instalar por causa de uma pagina interna. Reescrever as regras no painel
seria a **segunda implementacao**.

⚠️ **E no Pontinhos nao ha nada a gravar**, o que parece incoerente e nao e: a
posicao de la **e** a lista de lances (`co_formato_posicao = sequencia_lances`),
entao o quadro k e a concatenacao - sem aplicar regra nenhuma. A posse das caixas
ja era calculada por `_donos_das_caixas`, que desenha a posicao inicial desde o
primeiro dia.

⚠️ **`js_solucao.posicoes` e aditivo, e por isso nao houve migracao** (a coluna e
`JSONB`). A chave nasce ausente nas linhas antigas, e o painel **recusa desenhar
meia sequencia**: ou tem todas as posicoes, ou diz que faltam e manda regerar.
⛔ Desenhar os quadros que existem seria pior - o salto entre dois lances
apareceria como se fosse um lance.

Junto entraram a **numeracao** que o dono pediu: casas 1 a 32 nas damas (com o
caminho do lance aceso) e o rotulo de cada traco livre no Pontinhos (`V_3_4`).
Sem elas a notacao do gabarito nao se liga a desenho nenhum.

---

## 2026-09-10 — O quadro do dia: a escada tem TRÊS degraus, não quatro

**Contexto.** Ao implementar T044, RF-DES-060a mandava pôr *"os quatro"* mascotes
no quadro desde 00:00 UTC. Foi o que fiz — e estava errado.

**RF-DES-203, de 04/09/2026, reescreve aquela leitura:** ⛔ **o personagem do dia
não joga contra si mesmo, logo não é régua naquele dia.** A escada tem **três**
degraus, e ela **roda junto** com o adversário:

    dia de Magno  →  Cacau · Pita · Tex     (mais encorajadora)
    dia de Cacau  →  Pita · Tex · Magno     (mais dura)

A regra de precedência da spec é explícita — *onde os blocos discordarem, vale o
mais recente* —, e é ela que resolve. Corrigido, com a precedência citada no
código para que a próxima leitura não refaça o mesmo caminho.

⚠️ **E RF-DES-204 fecha a consequência:** a banda *"a Pita resolve, a Cacau não"*
pressupunha adversário fixo; com rotação, a régua é a taxa dos **três que não são
o adversário**.

**Decisão de implementação — o tempo é encenado por SHA-256, e não por `random`.**
⛔ `hash()` do Python não serve: ele é salgado por processo desde a 3.3, e dois
reinícios do servidor dariam tempos diferentes para o mesmo mascote no mesmo dia
— o Magno mudaria de tempo no meio da tarde, e a conversa *"o Magno fez em 21
segundos"* deixaria de fazer sentido.

⚠️ **O XP dos mascotes também é encenado, e isso é decisão.** Calcular `Q` pela
fórmula real daria `1` para os quatro: `Q` soma parcelas de tentativas, tempo e
dicas, e o mascote não tem nenhuma das três de verdade. A **taxa medida** da
régua entra como modulador — é o único número real ali, e é o que faz um desafio
duro para o Magno lhe dar XP no pé da faixa.

**⛔ A trava de spoiler responde 403, e não 404.** O replay **existe**; o que
falta é o direito de vê-lo. Um 404 faria a tela dizer "não encontrado" para algo
que está lá, e a pessoa concluiria que o app perdeu a partida dela.

---

## 2026-09-10 — O ingestor completa a partida, e o `WHERE` é o que impede o estrago

**Contexto.** RF-DES-213: quando a linha de chegada cai antes do fim, a resolução
sobe com a partida ainda `em_andamento` e o resto dos lances sobe depois. Com
`ON CONFLICT (co_evento) DO NOTHING`, o segundo envio era **descartado em
silêncio**: a partida ficava `em_andamento` para sempre, sem `dh_fim` e sem
replay (RF-DES-187).

**Decisão 1 — `DO UPDATE`, com `WHERE co_status = 'em_andamento'`.** ⛔ O `WHERE`
não é detalhe: sem ele, a idempotência do `co_evento` viraria *"o último envio
manda"*, e um reenvio antigo do outbox **reabriria** uma partida já concluída —
pior que o defeito que a mudança conserta. Com ele, a mudança é de mão única:
`em_andamento → concluida/abandonada`, e nunca de volta.

**Decisão 2 — `RETURNING id_partida, (xmax = 0)`.** É o truque do Postgres para
distinguir INSERT de UPDATE: na linha recém-inserida `xmax` é zero. Sem isso não
daria para saber se o envio é o primeiro (grava tudo) ou a completação (grava só
o que falta) — e gravar tudo de novo **dobraria o XP da partida**.

**Decisão 3 — as jogadas viraram append-only.** `ON CONFLICT DO NOTHING`, ⛔ **sem
nomear a constraint**: o app reenvia a fita inteira com o **mesmo `id_jogada`**, e
esse conflito é na chave primária — nomear só `(id_partida, nu_ordem)` deixaria o
erro passar e o evento inteiro seria rejeitado.

**Decisão 4 — a sentinela do XP é a própria ausência.** `partida.tb003_xp_partida`
não tem chave natural, então nada no banco impede gravar as mesmas parcelas duas
vezes. Na completação, o XP e a progressão só entram se ainda não houver parcela
nenhuma.

**O job de expiração (T046) é o outro lado disso.** ⚠️ `dh_fim = COALESCE(dh_fim,
dh_inicio)`, e não `now()`: a partida parou quando a pessoa parou, e carimbar o
instante da expiração poria no log uma partida de sete dias de duração — qualquer
análise de tempo passaria a mentir. Sete dias porque **a fila do app segura
eventos sem rede**: fechar antes marcaria como abandonada uma partida que ainda
vai chegar completa, e aí o `WHERE` do ingestor barraria a completação, com razão,
por causa de uma decisão tomada cedo demais.

---

## 2026-09-10 — O cadeado 8 tem duas metades, e uma delas não cabe no CI

**Contexto.** T048 pede que *"toda resolução aponte para partida em estado
terminal, e **sem resolução para conferir é falha**"*. A segunda parte é sobre
**dados**, e o CI não tem Postgres.

**Decisão.** Duas metades, e a divisão é a mesma "conferência em dois níveis" que
o projeto já usa nas migrações:

- `tests/unitarios/test_partida_de_desafio_fechada.py` prova a **estrutura**: as
  três saídas de `em_andamento` existem, o replay recusa partida sem desfecho,
  abandonar não desfaz nada. Roda no CI, sempre.
- `scripts/conferir_desafio_no_banco.py` prova o **dado**, e ⛔ **reprova banco
  vazio** — porque um conferidor que aprova o nada ensina a confiar nele
  exatamente quando ele não está olhando nada. O portão T050 o executa.

⛔ **E há um caso no CI que falha se aquele script sumir.** Sem ele, a metade de
dados poderia desaparecer num commit e o CI continuaria verde — que é a cegueira
que os cadeados existem para impedir.

**O cadeado 7 (união de XP) e a regra contra listas escritas à mão.** A proibição
do projeto é contra cadeado que *acha* que sabe o que existe. Aqui o padrão é o
oposto: `api/nucleo/uniao_xp.py` é o **contrato** (o que a união cobre) e a
varredura das migrações é a **realidade** — o cadeado falha quando a realidade tem
algo que o contrato não tem. Uma tabela de XP nova quebra o CI, e o conserto é uma
linha tomada com decisão consciente.

---

## 2026-09-10 — O quinto buraco: cadeado que lê texto em vez de `ast`

**Contexto.** Ao escrever o cadeado de *"validar não é jogar"* (T043a), usei
`assert "escolher_lance" not in fonte`. Ele **reprovou o código correto** — porque
a docstring do módulo auditado menciona `escolher_lance` justamente para dizer que
não o chama.

**É a quinta ocorrência da mesma espécie neste projeto**, e a primeira fora das
migrações. As quatro anteriores estão na docstring de
`tests/unitarios/leitura_de_migracao.py`; esta entrou lá junto.

**A regra, generalizada:** todo cadeado que pergunta *"este arquivo faz X?"* lê
`ast`, e nunca texto. Um `in fonte` acerta enquanto ninguém escrever um comentário
sobre o assunto — e o comentário sobre o assunto é justamente o que um arquivo bem
documentado tem.

⚠️ O mesmo cuidado apareceu duas vezes mais no mesmo dia, e as duas foram
consertadas do mesmo jeito: o cadeado do `DO UPDATE` recorta o comando `INSERT`
em vez de ler o arquivo (a docstring do módulo descreve as três formas de
idempotência que ele usa), e o do `DO NOTHING` das jogadas busca um trecho longo o
bastante para não casar com outro.

---

## 2026-09-10 — Onze tipos novos de desafio, e o que eles revelaram do formato

**Contexto.** RF-DES-128, pedido do dono em 03/09: *"eu espero na fase de
implementação que se proponha diversos outros tipos criativos de desafios para os
2 jogos"*.

**Decisão — a proposta é código validável, e não prosa.** `job/tipos_propostos.py`
traz onze receitas (cinco de Pontinhos, seis de damas), e cada `js_chegada` passa
pelo **mesmo avaliador** que julgaria o desafio de verdade. 60 testes provam duas
coisas: que cada uma é formalmente válida, e ⛔ que **nenhuma exige vocabulário
novo** — o critério de ser publicável como **dado**, e não como release.

**⛔ Nenhuma entrou em `RECEITAS`**, e há cadeado que falha se alguém as importar.
Faltam três coisas, e nenhuma é minha: linha em `desafio.tb901_tipo_desafio` (é
migração, e o `data-model.md` é o que o dono pré-validou), chave de i18n nos três
`.arb` (BLOCO 3) e vetor de verificação.

**O que o exercício revelou** — três folgas do formato que o catálogo atual não
mostrava:

1. **A janela `turnos_do_adversario` nunca foi usada.** Dois dos onze a usam, e
   ela abre uma família inteira de objetivos **defensivos** — *impedir* em vez de
   *fazer*, que é metade do Pontinhos e das damas.
2. **A conjunção de cláusulas nunca foi exercitada.** Três dos onze usam duas, e é
   isso que separa *"feche caixas"* de *"feche caixas sem entregar"*.
3. ⚠️ **Nenhum precisou de medida nova** — é a prova prática de que o catálogo de
   tipos é estrutura de dados, e não `enum` de código. Era a promessa de
   RF-DES-128; agora está medida.

---

## 2026-09-10 — O painel de curadoria é HTML servido pela API, sem framework e sem dependência nova

**Contexto.** RF-DES-012e pede *"página administrativa servida pelo próprio
backend, protegida por token, sem app novo e sem build de Flutter Web"*. O
Flutter Web foi descontinuado como alvo em 2026-07, e ressuscitá-lo para uma
ferramenta interna de **um** usuário criaria um segundo pipeline de build, um
segundo deploy e um segundo lugar onde a identidade visual envelhece.

**Decisão.** `api/desafios/painel/`, servido em `/painel/desafios` — HTML gerado
por string, CSS embutido, **zero JavaScript**, toda ação num `<form method=post>`
com o padrão POST → 303 → GET.

**Três dependências que NÃO entraram, e o motivo de cada uma:**

- **Jinja2** — seria conforto de escrita, ao preço de um pacote novo na imagem
  que serve o app em produção. A troca foi escapar à mão, com uma regra única:
  *todo* valor vindo do banco passa por `_txt()`. Sem exceção — nem para o que
  "claramente" é um UUID, porque a próxima coluna a entrar não será.
- **`python-multipart`** — `Form(...)` do FastAPI e até `await request.form()` do
  Starlette 1.0 o exigem, mesmo para `application/x-www-form-urlencoded`. O corpo
  de um `<form>` sem `enctype` é lido pela **biblioteca padrão**
  (`urllib.parse.parse_qsl`), que trata percent-encoding, `+` como espaço e
  chaves repetidas. ⛔ Isso não aceita `multipart/form-data`, e não precisa: não
  há campo de arquivo neste painel.
- **o motor de jogo** — a posição é desenhada em SVG a partir do JSON cru
  (`painel/desenho.py`), sem importar `motores/`. A imagem da API instala
  `requirements_api.txt`; quem instala o runtime de inferência é o
  `Dockerfile.job`. Um `from motores.pontinhos...` derrubaria a API inteira no
  import — e a rota que quebraria primeiro seria o `/health`, que é o
  `healthcheckPath` do Railway.
  ⚠️ **Desenhar não é conferir:** quem prova que a posição é alcançável, que a
  vez bate e que o placar fecha é `job/posicao_inicial.conferir()`, na geração,
  com o motor de verdade. Se aquilo passou, o JSON é confiável.

**A precisão que virou duas ações.** RF-DES-153 diz que aprovar acontece *antes*
de o desafio entrar em qualquer coleção, e que agendar é ato separado. O painel
reflete isso: **aprovar** mexe em `desafio.tb001_desafio.co_curadoria`;
**agendar** cria ou move a linha de `desafio_dia.tb001_desafio_dia`.

⛔ **Só aprovado entra no calendário**, e a regra vive em `painel/servico.py`, não
num botão desabilitado. Um `<form>` ausente na tela é decoração que um `curl`
ignora; e o estrago seria silencioso — um candidato agendado ocupa a data
(`un001_dia` recusa outro) e a rota não o serve, então o app abriria com o dia em
branco e **nada** acusaria.

**Segredo próprio, e não o do broadcast.** `PAINEL_CURADORIA_TOKEN`, vazio por
padrão (= painel desabilitado, como o broadcast). São dois porque quem pode
disparar notificação para toda a base não deveria, pelo mesmo token, poder
aprovar conteúdo que vai ao ar. Entrou no `.env.example` e no
`specs/006-conta-nuvem/checklist-producao.md`.

**O cookie, e por que ele existe.** Navegador não manda cabeçalho próprio ao
seguir um link, e `?token=` em toda URL deixaria o segredo no histórico e no
`Referer`. A primeira visita traz o token na query; o servidor confere, grava um
cookie `HttpOnly`/`SameSite=strict` (`Secure` só em produção — em
`http://localhost` o navegador o descartaria **sem avisar**) e redireciona para a
URL limpa.

**Alternativas consideradas.** (a) Papel de administrador no banco: exigiria
coluna nova em `conta`, migração em schema **de produção** e uma superfície de
escalonamento de privilégio, tudo para uma página que uma pessoa abre. (b)
Servir o painel sob `/v1`: `/v1` é a promessa feita aos apps em campo, e uma tela
interna não participa dela — o painel mora ao lado de `/legal`, que também é
conteúdo web.

---

## 2026-09-10 — A vigilância avisa antes de a fila acabar, e conta dias consecutivos

**Contexto.** RF-DES-012f pede duas seções de alerta no painel, vistas na **mesma
visita** em que os candidatos são aprovados. Elas moram ali, e não num canal
próprio, porque o SDK de telemetria saiu de escopo em 02/09/2026 e o backend
**não tem canal de alerta**: sem um lugar que o dono já abre por outro motivo,
"alerta" vira linha de log que ninguém lê.

**Decisão 1 — o limiar do aviso é o `DIAS_MINIMOS` do job (7).** O mesmo número,
de propósito. Se divergissem, o painel chamaria de confortável uma fila que o job
considera curta, e um dos dois estaria mentindo. Abaixo de 7 é atenção; 3 ou
menos, crítico.

**Decisão 2 — a cobertura conta dias CONSECUTIVOS a partir de hoje.** Um
calendário com hoje e o dia 20 preenchidos tem **um** dia de folga, não dois: é a
sequência sem buraco que diz quando o app abre vazio pela primeira vez. Somar
dias soltos daria um número maior e uma promessa falsa.

**Decisão 3 — ⛔ candidato agendado NÃO conta como dia coberto.** É a armadilha
silenciosa desta feature: a data fica ocupada (`un001_dia` impede outro desafio
de entrar), a rota só serve `aprovado`, e o app abre com o dia em branco. Contar
essa data como coberta faria o painel jurar que está tudo bem exatamente no dia
em que não está.

**Decisão 4 — os três contadores de auditoria aparecem juntos.** `divergente = 0`
sozinho significa duas coisas opostas — *"conferimos tudo e está certo"* e
*"ninguém conferiu nada"* —, e é o contador de **pendentes** que as separa. Há
aviso vermelho próprio para o caso de haver resoluções e nenhuma conferida: é o
sinal de que o avaliador (T043a) não está rodando, e como `co_auditoria` tem
`DEFAULT 'pendente'`, **nada mais no sistema acusaria**.

---

## 2026-09-10 — A reprise copia com `INSERT ... SELECT`, e os feitos vão antes do dia

**Contexto.** RF-DES-152, precisado pelo dono em 04/09/2026: a reprise é uma
**cópia** — identificador próprio, ponteiro para a origem, marca de reprise —, e
não o mesmo desafio publicado de novo. É essa regra que mantém o vínculo
dia↔desafio em 1:1, o quadro da reprise limpo e o teto de duas dicas por desafio
sem exceção.

**Decisão 1 — `INSERT ... SELECT`, e não ler em Python e reescrever campo a
campo.** Uma coluna nova em `tb001_desafio` entraria na tabela e ficaria de fora
da cópia **sem que nada acusasse**: a reprise sairia com um campo `NULL` que
ninguém procuraria. Só as cinco colunas que mudam estão escritas, cada uma com o
motivo ao lado.

**Decisão 2 — os feitos de saída são copiados ANTES de o dia ser publicado.** Sem
`tb003_feito_desafio`, a reprise vai ao ar pagando **só o piso de 18 XP**, e nada
dá erro: o `INSERT` do desafio passa, o app baixa a linha, e a diferença só
aparece no extrato de quem jogou — que ninguém confere. Publicar o dia antes
abriria uma janela curta, intermitente e impossível de reproduzir depois.

**Decisão 3 — não há cadeia de cópias.** A origem apontada é sempre a linha
**original**: `COALESCE(id_desafio_origem, id_desafio)`. Sem isso, *"quantas vezes
este desafio já foi ao ar"* deixaria de ser uma consulta e viraria travessia
recursiva.

**Os números da elegibilidade, e de onde cada um veio.** ≥ 20 tentativas (o mesmo
piso de RF-DES-063: "2 de 3 resolveram" não é uma medida), taxa ≥ 70% (o alvo de
RF-DES-014), e ≥ 60 dias desde a estreia — repetir o desafio da semana passada
parece o job travado. Entre as elegíveis, ganha a de **menor participação**
(RF-DES-029, textual).

**⛔ Sem candidata, exceção — não `None`.** `RepriseImpossivel` existe porque este
é o pior caso operacional da spec: a fila acabou **e** não há reprise. Um `None`
devolvido calado faria o job "terminar bem" no dia em que o app abre sem desafio
— indistinguível, no painel do Railway, de um dia normal.

---

## 2026-09-10 — Aplicar migração tem runbook próprio, e um conferidor que lê as migrações

**Contexto.** O dono perguntou como executar o `alembic upgrade` das `0018`,
`0019` e `0020`. A resposta não cabia numa mensagem: `upgrade` que termina sem
erro **não prova** que o banco ficou como deveria — foi a lição da `0017`, em que
o defeito perigoso era o silencioso (VIEW que deixa de enxergar coluna, dimensão
que ninguém populou).

**Decisão.** O procedimento vira arquivo — `docs/runbook-migracoes-desafio.md` —
e a conferência vira script: `scripts/conferir_migracao_desafio.py`, somente
leitura, com código de saída (`0` confere · `2` reprovou · `1` não conectou).

⛔ **E ele não tem lista de tabelas escrita à mão.** O esperado é extraído das
próprias migrações (`CREATE TABLE` / `CREATE VIEW`), porque lista à mão envelhece
calada: alguém acrescenta uma tabela, esquece de acrescentá-la no conferidor, e
ele fica **verde e cego** — o defeito que já custou quatro fluxos de fim de
partida no app.

**O que ele confere:** a revisão do alembic · as 15 tabelas e as 15 VIEWs · as
cinco dimensões populadas pela migração · a `tb903_perfil_dificuldade` **vazia**,
que é o certo (quem a preenche é o job) · o `CHECK` `ck_partida_modo` aceitando
`'desafio'`. Coluna que a VIEW irmã não expõe sai como **AVISO**, não como falha:
há VIEW que reduz de propósito, e um portão que acusa o que é correto ensina a
ser ignorado.

**Mudança de uma linha, no mesmo passo:** `scripts/identificar_banco.py` passou a
listar `desafio` e `desafio_dia` entre os schemas do projeto — sem isso, o
diagnóstico rodado **depois** da migração não mostraria o que ela criou.

**✅ Aplicado no `des` no mesmo dia**, revisão `0017` → `0020`, e conferido: 15
tabelas, 15 VIEWs, **126 colunas na ordem**, cinco dimensões populadas,
`tb903_perfil_dificuldade` vazia e `ck_partida_modo` aceitando `'desafio'`. ⛔ No
`prd` não, e não vai antes do portão T050.

**A conferência de colunas (2b) nasceu depois de aplicar, e por causa disso.**
Com o `des` migrado, o dropa-e-recria da §8b ganhou um passo silencioso: editar a
`0018` e rodar `upgrade head` **não faz nada** — o alembic não reaplica revisão
aplicada —, e o cadeado contra o `data-model.md` continuaria verde, porque ele
compara o documento com o arquivo e **nenhum dos dois é o banco**. A 2b é o único
lugar do projeto onde o banco entra na comparação. ⚠️ Ela **não escreve o próprio
parser**: importa o do cadeado, porque ler SQL de migração tem sutileza bastante
(f-string, strings adjacentes, comentário dentro do SQL) para duas
implementações discordarem — e a que discordasse calada seria esta, a que não
roda no CI.

**E aí apareceu o quarto buraco da mesma espécie.** Atualizar o cabeçalho da
`0020` — que menciona `tb903_perfil_dificuldade` justamente para dizer que **não**
a toca — fez `test_o_sentinela_9999_existe_se_ha_dimensao` reprovar: ele lia o
**arquivo inteiro**, e não distinguia o que a migração diz do que ela faz. Ao
corrigi-lo, a cegueira oposta apareceu: a `0013`, a `0015` e a `0017` passavam
**porque a palavra "9999" estava numa docstring** — nenhuma delas cria dimensão,
todas apenas fazem `JOIN` com uma. Duas cegueiras que se anulavam, e por isso
nunca deram sinal.

Agora a marca é **criar** (`CREATE TABLE …tb9NN_`), não mencionar, e o SQL vem de
`ast`. O extrator saiu de dentro do cadeado e virou
`tests/unitarios/leitura_de_migracao.py` — **um** lugar, usado pelos dois
cadeados e pelo script, com o histórico dos quatro buracos escrito na docstring.
Todos foram o mesmo defeito: o cadeado confundiu o texto do arquivo com o
comando executado.

---

## 2026-09-09 — A migração deixa de esperar leitura, e ganha um cadeado contra o modelo

**Decisão do dono:** *"Eu não vou conferir código de Alembic. Eu já pré validei o
data-model.md."*

Os cabeçalhos das três migrações pediam leitura e aprovação antes de rodar. Isso
saiu: o que foi aprovado é o **modelo**, e a migração é a tradução dele.

⚠️ **A decisão transfere o peso da prova**, e a contrapartida entrou junto:
`tests/unitarios/test_migracao_bate_com_data_model.py` compara o `data-model.md`
com as migrações `0018` e `0019` — tabela a tabela, coluna a coluna **na ordem**,
constraint a constraint, índice a índice.

**Por que a ordem das colunas entra na comparação:** a regra §8b diz que campo
importante não fica no fim da tabela. Uma comparação de conjuntos perderia
exatamente isso — uma coluna que escorregasse para o fim passaria por qualquer
teste que só olhasse *quais* colunas existem.

**O que ele deliberadamente não compara** é o texto dos `CHECK`: o documento os
escreve com outra indentação, e comparar texto formatado geraria alarme falso a
cada reindentação — e alarme falso é o começo de todo teste ignorado. Quem guarda
o **conteúdo** dos `CHECK` é `test_modelos_desafio.py`, que lê os valores e os
compara com os `Literal` do código. Dois cadeados, duas metades.

⚠️ **E ele não pode ganhar saída de emergência.** Um caso do próprio arquivo lê a
árvore de si mesmo com `ast` e falha se aparecer um `skip`, `skipif` ou `xfail` —
porque um `skip` aqui devolveria a pré-validação ao estado de cheque em branco.

**Provado que reprova**, com três sabotagens simultâneas na `0018`:
`nu_versao_catalogo` movida para o fim da tabela, `co_versao_minima` alargada de
`VARCHAR(20)` para `VARCHAR(30)`, e `ck005_solucao` apagada. As três foram
apontadas pelo nome.

⚠️ **O `ast` foi necessário de novo**, e pelo mesmo motivo da terceira vez: as
migrações escrevem comandos curtos como strings adjacentes (`"CREATE INDEX x "`
`"ON tabela (coluna)"`), e no arquivo há uma aspa e uma quebra de linha entre o
nome e o `ON` — nenhum regex de SQL casa com isso. O cadeado tem de ler o que o
código **executa**, e não como ele está escrito.

**O que continua valendo:** `scripts/identificar_banco.py` antes de qualquer
`alembic upgrade`. Isso nunca foi sobre aprovar conteúdo — é sobre não escrever
no banco errado.

---

## 2026-09-09 — O job do Desafio do Dia: três decisões que saíram de medida, não de gosto

O BLOCO 2 (T018 a T038) trouxe `job/` para o backend. As três decisões abaixo
apareceram **durante** a implementação, cada uma a partir de um número.

### 1. A geração precisa de ORÇAMENTO de busca — medido, não suposto

Sem teto, **uma única geração de damas passou de 6 minutos sem terminar**. O
motivo não é o motor estar lento: o contrato do nível foi calibrado para o
**aparelho de alguém** esperando ~0,8 s por lance, e no job são dezenas de
candidatos × vários lances cada.

O motor usa o **menor** entre o teto do contrato e o do orçamento — um define o
*nível*, o outro protege o *job*. Deixar o maior mandar anularia um dos dois.

⚠️ **O preço, dito em voz alta:** com teto baixo o Sagaz joga um pouco pior, e o
gabarito pode não ser a solução mais curta. É aceitável — o gabarito prova que o
desafio **tem** solução (RF-DES-196), e não que aquela é a melhor.

Três orçamentos diferentes, e a diferença entre eles é a frequência: geração
(60 mil nós), medição da régua (20 mil, porque ela roda 3 × 20 vezes) e prova de
término (8 mil, porque ali não se quer jogar bem, se quer **acabar**).

### 2. Os MOLDES de posição, e por que o gerador ingênuo não serve para damas

O gerador ingênuo parte da posição inicial e joga lances aleatórios até chegar a
algo interessante. Isso funciona no Pontinhos e **não funciona nas damas**:
medido, três tentativas de gerar *"coroe uma dama em 6 lances"* a partir de 40
lances aleatórios deram **zero** candidatos em 35 segundos.

A razão é do jogo: coroar exige atravessar o tabuleiro, e uma abertura aleatória
quase nunca deixa uma peça perto da oitava fileira com caminho livre.

**Molde** é uma posição de onde o objetivo é alcançável, escrita à mão e validada
pelo motor; o gerador a **varia** com poucos lances legais. ⚠️ Molde **não é
garantia**: se a variação destruir o objetivo, o gerador não acha solução e tenta
outra. Com moldes, dois candidatos de damas saem em 12 segundos.

### 3. O perfil de dificuldade é um CARIMBO, e não uma tabela de parâmetros

`co_versao_perfil` não tinha dono no código. A tentação era criar
`motores/perfis/perfil-2026-09.json` com os números de cada mascote — e isso
seria uma **segunda fonte da verdade**: os números já existem nos dois contratos
do espelho, e as duas cópias divergiriam no primeiro ajuste.

`job/perfil.py` lê os contratos vigentes, tira o SHA-256 de cada um e monta as
oito linhas de `desafio.tb903_perfil_dificuldade`. O `js_perfil` de cada linha
traz os números **extraídos** dos contratos — copiar para *explicar* não é
segunda fonte: quem **roda** continua sendo o contrato, e o hash ao lado prova
qual foi.

⚠️ **A versão deriva dos hashes** (`perfil-<8 hex>`), como `co_versao_motor`. Um
`perfil-2026-09` escrito à mão envelheceria calado: alguém afina a Pita, esquece
de subir a versão, e as medições novas ficam indistinguíveis das velhas.

### O que o cadeado 2 pegou, e por que isso é uma boa notícia

O arquivo que liga a linha de chegada aos motores nasceu como
`motores/juiz_do_desafio.py`, e o cadeado recusou: **a camada de motores não
conhece desafio** (RF-DES-165). Ele virou `motores/juiz.py` — o nome diz o que a
peça faz, e não para quem ela serve.

⚠️ Dois buracos de cadeado foram consertados no caminho, ambos da mesma espécie —
o teste que deixa de olhar sem avisar: o extrator de comandos de migração
ignorava `op.execute(f"...")` **inteiro**, e o parser de `INSERT`, sem
ponto-e-vírgula, esticava o corpo até o fim do arquivo e lia as colunas da tabela
seguinte como valores.

---

## 2026-09-09 — Os modelos do Desafio do Dia não são ORM, e o catálogo de feitos vira manifesto

Duas decisões da mesma tarde, ao escrever `api/desafios/` (T024 a T026).

### 1. Não há `class Desafio(Base)` — e não deveria haver

As tarefas T024/T025 pediam *"models SQLAlchemy"*. Ao implementar, isso não se
sustenta neste repositório: **o projeto não tem ORM declarativo em lugar nenhum**.
Toda a API fala com o banco por `sqlalchemy.text(...)` com parâmetros nomeados,
lendo pelas VIEWs — `api/sincronizacao/repositorio.py` tem mais de mil linhas
assim, e `api/nucleo/banco.py` entrega uma `AsyncSession`, não uma
`DeclarativeBase`.

Introduzir mapeamento declarativo agora criaria **duas formas** de falar com o
mesmo banco, e as duas discordariam em silêncio no primeiro ponto em que o
mapeamento envelhecesse. E há um agravante de convenção: um `Mapped[...]` mapeia
**tabela**, enquanto a regra do projeto é que a leitura nunca toca a tabela.

**O que os dois módulos entregam, então:** os vocabulários fechados como
`Literal` (o mesmo recurso que `api/conta/modelos.py` usa para `IdiomaSuportado`),
os nomes das VIEWs em constantes, e os modelos Pydantic do que cruza fronteira.

⚠️ **O preço declarado:** os vocabulários passam a existir duas vezes — como
`CHECK` na migração e como `Literal` no modelo. É proposital (cada um pega o erro
num momento diferente), mas as duas cópias podem se separar sem dar erro. Por
isso `tests/unitarios/test_modelos_desafio.py` lê o `CHECK` da migração e o
`Literal` do modelo e exige que digam a mesma coisa — inclusive os números da
dimensão de tipo de XP, que o código guarda como constantes nomeadas em vez de
espalhar `nu_tipo_xp == 5`.

### 2. O catálogo de feitos passa por um manifesto, e não por comparação direta

⚠️ **O CI não pode comparar Dart com Python.** Cada repositório roda sozinho, sem
o outro no disco. É a mesma lição do RF-DES-143a, que já produziu o
`MANIFESTO_HASHES.json` do espelho: a comparação entre repositórios **não é
executável**; o que é executável é cada lado conferir a sua cópia contra um
manifesto versionado.

```text
fonte da verdade   lib/core/feitos/catalogo_feitos.dart      (o aplicativo)
        ↓ dart run tool/gerar_manifesto_feitos.dart
manifesto          catalogo_feitos.json, em DUAS cópias byte-idênticas
        ↓                                    ↓
cadeado do app     cadeado do backend (T026, migração 0018)
```

Os dois são de **nível de CI e ⛔ nunca pulam**: manifesto ausente é falha, não
motivo para pular. Um cadeado que se desliga quando o alvo some não guarda nada.

**O que o gerador acrescenta ao que o Dart já tem**, e por isso ele existe em vez
de um `jsonEncode` de três linhas: o `nu_feito` (numeração por blocos, com folga:
comuns 1-9, Pontinhos 10-19, velha 20-29, damas 30-39, sessão 40-49), o rótulo
para o painel de curadoria, o sentinela `9999` — que ⛔ **não** vem do catálogo do
app, de propósito: declará-lo lá ofereceria a alguém a chance de usá-lo como
feito de verdade — e a tradução dos `enum` de camelCase para o snake_case do
banco (`marcoAtingido` → `marco_atingido`).

⚠️ **O atributo mais perigoso é `co_direcao`.** Um feito marcado `maior_melhor`
de um lado e `menor_melhor` do outro **não produz erro nenhum**: só paga mais XP
a quem jogou pior. Ele tem caso próprio nos dois cadeados, e os dois foram
provados que reprovam.

---

## 2026-09-09 — O serviço do job se declara em `railway.job.json`, não dentro do `railway.json`

**Contexto.** A T018 pedia "declarar o **terceiro serviço** do Railway em
`arena-sagaz-backend/railway.json`". Ao implementar, a frase não se sustenta ao pé
da letra, e vale registrar por quê antes que alguém tente de novo.

**O fato.** O `railway.json` **não modela vários serviços**. O schema
(`railway.schema.json`) descreve **um** serviço: um `build` e um `deploy`. Não há
chave `services`, nem lista. O que o Railway oferece é *config as code* **por
serviço**: cada serviço aponta, nas suas configurações, para **qual arquivo** do
repositório ele lê.

**Decisão.** Dois arquivos, um por serviço:

| arquivo | serviço | o que declara |
|---|---|---|
| `railway.json` | API | `Dockerfile`, `healthcheckPath: /v1/health`, reinício `ON_FAILURE` |
| `railway.job.json` | job | `Dockerfile.job`, `cronSchedule`, reinício **`NEVER`**, sem healthcheck |

⚠️ **O passo que não dá erro quando é esquecido** está no console, e por isso
entrou no `checklist-producao.md`: se o serviço do job não for apontado para
`railway.job.json`, ele lê o `railway.json` e sobe **uma segunda API** — deploy
verde, healthcheck verde, e o desafio do dia nunca gerado. É exatamente a classe
de falha silenciosa que o projeto vem catalogando desde o push que dizia
`Everything up-to-date`.

**Alternativa descartada:** um `railway.json` com um objeto por serviço e um
script que o traduz. Inventaria um formato que o Railway não lê, e a tradução
seria mais uma peça a manter entre o que está escrito e o que roda.

**O cron entra aqui, e não em T038.** `cronSchedule: "0 6 * * *"` (06:00 UTC =
03:00 em Brasília) é **cadência de operação**, não regra de produto — RF-DES-011
diz isso com todas as letras: *"a frequência do job não é a frequência do
desafio"*. Quem garante que nenhum dia fica descoberto é a folga de 7 a 30 dias da
T038, não este horário; mudá-lo não muda o conteúdo de nada.

---

## 2026-09-09 — A camada de motores nasce: quatro decisões que o código não conta sozinho

**Contexto.** O BLOCO 1 do Desafio do Dia (T004 a T017) trouxe `motores/` e
`espelho_laboratorio/` para o backend. O que segue são as decisões que apareceram
**durante** a implementação e não estavam escritas em lugar nenhum.

### 1. A versão do motor sai dos hashes do espelho, não de um número à mão

`co_versao_motor` é `damas-py-<8 hex>` e `pontinhos-py-<8 hex>`, onde os oito
dígitos são o começo do SHA-256 da lista de hashes dos arquivos daquele motor no
manifesto do espelho.

**Por quê.** Um número escrito à mão envelhece calado: alguém reespelha um motor
novo, esquece de subir a versão, e as medições novas ficam indistinguíveis das
velhas no banco. É exatamente a armadilha registrada em 26/08/2026, e o campo
existe para não cair nela.

**Alternativa descartada:** usar a versão do contrato. Ela descreve a **forma** do
contrato, não o motor — dois motores diferentes podem gerar contratos de mesma
versão.

### 2. O adaptador traduz o motivo de empate; o espelho não se toca

O motor de damas do laboratório devolve o motivo em **prosa** — `"posicao repetida
3 vezes (art. 98)"` —, porque o destino dele é o PDN da partida, onde "empatou"
sem dizer o artigo é o registro que não deixa auditar depois.

RF-DES-019b exige que o servidor devolva **identificador**, com o app traduzindo
pelo `l10n`. ⛔ Consertar isso dentro do espelho está fora de questão: ele é cópia
byte-idêntica, e editá-lo derruba o cadeado 6. Então a tradução mora no adaptador
(`_MOTIVOS_DE_EMPATE`), e ela **falha alto** em motivo desconhecido — deixar a
prosa passar mandaria português para dentro de `co_motivo`, e o app cairia na tela
de "motivo desconhecido" sem que ninguém soubesse por quê.

⚠️ **Nota de fato:** o app hoje mostra essa prosa crua no subtítulo da tela de
resultado das damas, então quem joga em inglês ou espanhol vê português sem
acento. É defeito do app, tem tarefa própria (T003), e não se conserta daqui.

### 3. O espelho tem DUAS origens, e elas não se fundem

`espelho_laboratorio/` recebe do `ia/` (o motor de damas, o contrato dele, a
extração dos 12 canais e as regras do Pontinhos) **e** do
`arena-sagaz-frontend/` (o contrato de dificuldade do Pontinhos, o `.tflite` de
19,8 MB, o mapeamento de rótulos e o contrato de codificação).

**Por quê.** A fonte da verdade de cada jogo está num lugar diferente, de
propósito (`research.md` §R-20): no damas a política vive no Python e o contrato é
gerado dela; no Pontinhos ela vive em Dart e o contrato é a declaração dela. ⛔
Fingir que os dois vêm do laboratório criaria uma segunda fonte de números de
dificuldade — o que o contrato existe para impedir.

Os arquivos do laboratório preservam a **estrutura de pacotes**
(`jogos/jogo_damas/motor/...`), porque o motor se importa por caminho absoluto e
editar esses imports quebraria a cópia byte-idêntica. Os do app vão para a raiz
do espelho: um JSON do aplicativo dentro de `jogos/` seria mentira sobre de onde
ele veio.

### 4. `newline=""` em todo arquivo que é comparado por hash

O `write_text` do Python converte cada quebra de linha em CR+LF no Windows. O
contrato de damas gravado assim tinha **667 bytes a mais** que o texto medido, e o
hash declarado no manifesto não descrevia o arquivo declarado — o manifesto pegou
o próprio defeito no dia em que nasceu.

Todo arquivo que atravessa repositórios e é comparado por SHA-256 agora é gravado
com `newline=""` e marcado `-text` no `.gitattributes` dos três repositórios. ⛔
Não troque `-text` por `text eol=lf`: `text` ainda **normaliza** na entrada, e
normalizar é a operação que se quer ausente dos dois lados de uma comparação de
bytes.

**Custo aceito, dito em voz alta:** 19,8 MB de `.tflite` entram no Git do backend.
É o preço declarado de RF-DES-148 — o Railway constrói a imagem a partir deste
repositório, e o que não estiver aqui dentro não existe na nuvem.

---

## 2026-09-09 — O runtime de inferência do job: `ai-edge-litert` confere com o do app

**Contexto.** O `research.md` §R-03 da spec 009 escolheu `python:3.11-slim` +
`ai-edge-litert` para a imagem do job em batch, e deixou um ponto explícito a
confirmar antes de qualquer outra coisa (tarefa **T001**): a versão que instala em
`linux/amd64` + Python 3.11 e abre o `.tflite` de 19,8 MB. O plano B declarado era
`tensorflow-cpu` — imagem muito maior, mesmo resultado. ⛔ Reimplementar a
inferência nunca foi opção (RF-DES-018b).

**O que se mediu.** Duas coisas, e a segunda é a que importa:

1. **O wheel existe.** `ai-edge-litert` 2.2.0 publica
   `cp311-manylinux_2_27_x86_64` (21,3 MB). O `python:3.11-slim` é Debian
   bookworm, glibc 2.36 — folgado sobre o 2.27 exigido.
2. **Os números batem.** `scripts/conferir_runtime_inferencia.py` roda 12 tensores
   determinísticos `(1,4,3,12)` pelo modelo pequeno e compara a saída dos 31
   neurônios, arredondada a 6 casas. O `ai-edge-litert` 2.2.0 e o
   `tensorflow.lite` 2.21.0 — a **mesma** biblioteca C que o `tflite_flutter` do
   app embrulha — produziram saída **idêntica, número por número**.

**Decisão.** Vale o **plano A**: `ai-edge-litert==2.2.0` no `requirements_job.txt`.
`tensorflow` não entra na imagem do job.

**Por que a conferência é por número, e não por "abriu".** "Abrir" falha alto e
cedo; o risco de verdade era abrir e devolver números **um pouco** diferentes. A
calibração do desafio sairia então de um adversário que não é o adversário que a
pessoa enfrenta, e nada no sistema denunciaria — é o mesmo tipo de defeito
silencioso que o contrato de codificação existe para impedir.

**A execução em `linux/amd64` virou PORTÃO DE BUILD.** A prova rodou em Windows
(Python 3.12 para o TensorFlow, 3.14 para o LiteRT), e a máquina do dono **não tem
Docker, nem WSL, nem Python 3.11** — os três foram conferidos em 09/09/2026. Rodar
o script dentro de `python:3.11-slim` exigiria instalar um deles só para isso.

Em vez disso, a conferência entra no **`Dockerfile.job`** (T018): depois do
`pip install`, a imagem roda `scripts/conferir_runtime_inferencia.py` contra o
`scripts/referencia_runtime_inferencia.json` versionado, e **o build falha** se
divergir.

⚠️ **É melhor que o comando avulso, e não um contorno.** Um comando manual se roda
uma vez e envelhece; o portão re-confere a cada imagem construída — inclusive no
dia em que alguém subir a versão do `ai-edge-litert` sem pensar. E é a **única**
execução em `linux/amd64` que o projeto tem.

**O que sustenta a decisão enquanto o build não roda**, medido em 09/09/2026:

| evidência | resultado |
|---|---|
| o wheel existe para o alvo | `ai_edge_litert-2.2.0-cp311-cp311-manylinux_2_27_x86_64.whl`, 21,3 MB |
| é o binário certo | ELF de 64 bits, máquina x86-64 |
| a glibc cabe | a maior versão exigida pelos `.so` é **2.26**; `python:3.11-slim` é bookworm, glibc **2.36** |
| os números batem | saída idêntica à do `tensorflow.lite` 2.21.0, os 31 neurônios, 12 tensores |

O que **não** está provado, dito com todas as letras: que o wheel *executa* em
Python 3.11. É risco baixo — mesma família de wheels, mesma biblioteca C, ABI
declarada — e é exatamente o que o portão de build vai fechar.

**Alternativa considerada e descartada:** comparar contra a saída do app rodando
em `flutter test`. Descartada porque o `tflite_flutter` depende de `dart:ffi` e a
biblioteca nativa não existe na VM de teste — `carregarOraculoCnn()` devolve `null`
lá de propósito. O `tensorflow.lite` do laboratório é o mesmo runtime C, e está
disponível.

---

## 2026-09-08 — O ingestor precisa aceitar a MESMA partida duas vezes

**Contexto.** O Desafio do Dia (spec 009 do frontend) traz um caso que o log de
partidas nunca teve: uma partida que sobe **antes de terminar**. Quando a linha de
chegada do desafio cai antes do fim natural - *"feche 4 caixas em 2 turnos"* deixa
8 caixas em aberto -, o desafio fecha no objetivo, o XP é creditado ali, e o app
**não interrompe** a partida de quem quiser continuar. Então o envio é em dois
tempos: no objetivo, com `co_status = 'em_andamento'`; depois, o resto.

O dono perguntou, ao revisar o `data-model.md`, se a coluna de status aguentava
isso, e o que aconteceria com uma partida abandonada.

**O que se descobriu.** A coluna aguenta desde a `0006` - `ck_partida_status` já
aceita `('concluida', 'abandonada', 'em_andamento')`. **O defeito estava no
ingestor**, em `api/sincronizacao/repositorio.py`:

```sql
INSERT INTO partida.tb001_partida (…) VALUES (…)
ON CONFLICT (co_evento) DO NOTHING
```

`DO NOTHING`. O segundo envio - o que completaria a partida - seria descartado
**em silêncio**: as jogadas novas subiriam (a `tb002_jogada` é append-only, com
`UNIQUE (id_partida, nu_ordem)`), mas `co_status`, `dh_fim` e os placares
ficariam congelados no primeiro envio. A partida ficaria `em_andamento` para
sempre, sem erro nenhum no log.

**Decisão.** Trocar por `DO UPDATE`, **restrito à transição legítima**:

```sql
ON CONFLICT (co_evento) DO UPDATE SET
       co_status     = EXCLUDED.co_status,
       dh_fim        = EXCLUDED.dh_fim,
       nu_placar_j1  = EXCLUDED.nu_placar_j1,
       nu_placar_j2  = EXCLUDED.nu_placar_j2,
       qt_usos_poder = EXCLUDED.qt_usos_poder
 WHERE partida.tb001_partida.co_status = 'em_andamento'
```

⚠️ **O `WHERE` é a decisão, não um detalhe.** Só uma partida `em_andamento` pode
ser alterada, e ela sai desse estado uma vez só; `concluida` e `abandonada` voltam
a ser imutáveis. Um reenvio antigo - o que a fila de sincronização faz o tempo
todo - não reabre nada nem reescreve um placar fechado.

**Alternativa considerada e descartada:** `DO UPDATE` sem o `WHERE`. Transformaria
a idempotência do `co_evento` em *"o último envio manda"*, que é pior que o defeito
que conserta - qualquer reenvio de fila poderia sobrescrever um resultado final com
um estado intermediário guardado no aparelho.

**E o job de expiração.** A pessoa pode cumprir o objetivo e fechar o app; o
segundo envio nunca vem, e nenhuma regra do aparelho alcança isso (desinstalou,
trocou de aparelho, limpou o armazenamento). Entra um job diário, junto com o de
publicação do desafio:

```sql
UPDATE partida.tb001_partida
   SET co_status = 'abandonada',
       dh_fim    = COALESCE(dh_fim, dh_inicio)
 WHERE co_modo   = 'desafio'
   AND co_status = 'em_andamento'
   AND dh_inicio < now() - INTERVAL '7 days';
```

Sete dias, e não sete horas, porque a fila de sincronização segura eventos
enquanto o aparelho está sem rede - fechar cedo demais marcaria como abandonada
uma partida que esperava Wi-Fi. Se um envio atrasado chegar depois disso, o `WHERE`
do ingestor o recusa, que é o comportamento certo: a partida já foi arquivada.

⛔ **Abandonar não desfaz nada** - a resolução, o XP e a linha do quadro foram
creditados no instante do objetivo e não dependem do desfecho da partida.

**Onde está:** `arena-sagaz-frontend/specs/009-desafio-do-dia/data-model.md`,
§*"O que muda no schema `partida`"*, e os requisitos RF-DES-225 da spec. Nada foi
implementado ainda - a migração do Desafio do Dia não foi escrita.

---

## 2026-09-02 (3) — A reconciliação dos tópicos exclusivos: rastro + faxina

**Contexto.** Horas depois de os tópicos de fuso entrarem, o dono leu a frase
"o fuso sai só do anterior" e reconheceu um padrão que já custou caro:

> *"fiquei preocupado de só excluir o que ficou salvo no aparelho. Já tivemos
> muito problema com isso na assinatura dos termos. (…) O que acontece se houver
> alguma falha na hora de apagar o tópico anterior e cadastrar o novo? Nestas
> situações de erro teremos o usuário em vários tópicos de fuso e ele poderá
> receber várias mensagens repetidas."*

Ele estava certo, e o furo é maior que uma falha isolada. Guardando só "o
anterior": estando em `X` e indo para `Y`, o app inscreve em `Y`, falha ao sair
de `X` e **não grava** (a marca continua `X`). Numa segunda viagem, para `Z`:
inscreve em `Z`, tenta sair de `X`, falha. O aparelho está nos três, e a memória
local só conhece `X` — **o `Y` nunca mais seria limpo**.

**Decisão.** Duas camadas, as duas no app:

1. **Rastro** (`<chave>_rastro`): antes de falar com o FCM, grava-se em disco o
   conjunto de tudo o que *pode* estar assinado. Como é escrito **antes**, uma
   falha no meio não o perde — a próxima sincronização sabe de onde sair. Só
   depois do sucesso completo o conjunto encolhe para um item.
2. **Faxina** (`<chave>_faxina`): a cada **30 dias**, a saída passa pela família
   **inteira**, e não só pelo rastro. É o que cura o que nenhuma memória local
   conhece — tópico assinado por versão anterior do app, aparelho restaurado de
   backup, falha ocorrida antes deste código existir. E ela roda **mesmo quando
   nada mudou**, que é justamente quando serve.

**Sobre "excluir vários tópicos de uma vez", que o dono perguntou.** Não existe:
o SDK do app aceita **um tópico por chamada**, e não há versão em lote. O que
existe é do lado do servidor — `unsubscribe_from_topic(tokens, topic)` do Admin
SDK, que agrupa **até 1000 tokens** para *um* tópico. É lote em token, não em
tópico. Serviria a uma limpeza em massa feita pelo backend (varrendo
`conta.tb005`), e fica registrada aqui como opção **não implementada**: hoje a
reconciliação no aparelho resolve, e ela não depende de o backend conhecer o
token certo.

**Alternativas consideradas.**

1. **Varrer a família inteira em toda sincronização.** São ~40 chamadas de rede
   por troca de fuso (viagem, horário de verão) e ~40 na primeira abertura de
   cada instalação, para sair de tópicos onde nunca se esteve. Rejeitada pelo
   custo, e porque o `subscribe`/`unsubscribe` do cliente tem limite de taxa.
2. **Reconciliar pelo servidor**, com o backend perguntando ao FCM em que
   tópicos um token está. A API de Instance ID que fazia isso foi descontinuada;
   não há como consultar as inscrições de forma suportada.
3. **Não guardar estado e sempre reinscrever.** Não resolve: reinscrever no
   certo não tira do errado.

**⚠️ O que fica valendo para o resto do app.** Este é o segundo caso (depois dos
termos) em que confiar num único valor local produziu um estado que ninguém
consegue corrigir depois. A forma da solução — **rastro escrito antes da ação +
reconciliação periódica que não depende do histórico local** — é a que deve ser
copiada na próxima vez que houver estado espelhado num serviço de terceiro.

---

## 2026-09-02 (2) — Os tópicos de PÚBLICO (idioma · fuso · plataforma) e o envio por combinação

**Contexto.** Poucas horas depois de o broadcast ganhar destino por idioma, o
dono pediu o resto do desenho: tópicos por **fuso** e por **plataforma**, e um
envio que aceite **combinar** tópicos. O objetivo declarado, nas palavras dele:

> *"o que eu quero destes tópicos é que no futuro a gente possa ter um JOB ou
> rotina que consiga fazer um loop por todos os fusos possíveis e vai
> disparando os pushes num horário razoável (ex: 20h no fuso de cada usuário)"*
> — e, sobre a alternativa: *"Teria como fazer a nível de usuário, mas pode cair
> no token do FCM que mudou para alguns usuários."*

**Decisão.** Três famílias de tópico, com regras diferentes de propósito:

| família | exemplo | exclusiva? | de onde sai |
|---|---|---|---|
| idioma | `todos_pt` | sim - entra num, sai dos outros | idioma efetivo do app |
| fuso | `fuso_utc_menos_3` | sim - entra num, sai do **anterior** | offset do aparelho, em minutos |
| plataforma | `plataforma_ios` | **não** | a plataforma do aparelho |

E o envio: `POST /v1/notificacoes/broadcast` aceita `idioma`, `fuso`,
`plataforma` e `topicos` (avulsos). **Nenhum critério** → `todos`, como sempre.
**Um** → aquele tópico (`topic=`). **Dois ou mais** → uma condição
(`condition=`), com `&&`: só recebe quem está em todos.

**Alternativas consideradas.**

1. **Varrer os tokens do banco** (`conta.tb005` tem `co_idioma`, `co_fuso` e
   `nu_offset_minuto`). É a que o dono levantou e descartou pelo motivo certo:
   **token roda**. Um token velho falha no envio e a pessoa não recebe nada;
   quem varre tokens precisa tratar token morto, paginar e limpar a tabela. A
   inscrição em tópico é do FCM, e ele a mantém quando o token da instalação
   muda.
2. **Fuso pelo nome IANA** (`America/Sao_Paulo`), que resolve horário de verão
   sozinho. Descartada como chave de tópico: são ~400 nomes, e o job teria de
   percorrer 400 disparos em vez de ~38. O IANA continua no banco, onde é útil
   para relatório.
3. **`fuso` em horas na API** (`-3`, `+5:30`). Descartada depois de o dono dizer
   que não vai digitar fuso à mão: quem consome é um job, e ele tem o offset em
   **minutos** - que é também como o aparelho o reporta. Sem parser no meio e
   sem a ambiguidade de `5.5` para UTC+5:30.
4. **Nome de tópico `fuso_+3`.** Impossível: o FCM só aceita
   `[a-zA-Z0-9-_.~%]`, e o `+` está fora. Daí `menos`/`mais` por extenso.

**⚠️ O que o teste pegou antes de o job existir.** A janela de tolerância de
`fusos_na_hora_local` nasceu **fechada dos dois lados**, e os oito fusos de meia
hora (Índia, Nepal, Terra Nova, Chatham, Marquesas…) caíam na borda de **duas**
janelas consecutivas - o job entregaria o mesmo push duas vezes para eles, e
para mais ninguém. A janela é semiaberta desde então, e
`test_a_janela_do_job_cobre_o_dia_sem_repetir` percorre as 24 horas conferindo
que cada fuso é atingido **exatamente uma vez**.

**⚠️ O que ainda NÃO existe: o job.** O FCM não agenda nada; ele entrega no
instante da chamada. O backend saiu com as duas peças que a rotina vai pedir -
`OFFSETS_DE_FUSO` (a lista a percorrer) e `fusos_na_hora_local(hora, agora_utc)`
(quem está naquela hora agora, com a hora como **parâmetro**, não como
constante). Falta quem as chame de tempos em tempos.

---

## 2026-09-02 — O broadcast passa a ter destino por idioma (`todos_pt` · `todos_en` · `todos_es`)

**Contexto.** O broadcast sempre foi **um tópico só** (`todos`): o servidor manda
uma mensagem, o FCM entrega a todos os inscritos, e não guardamos token de
aparelho no banco. O preço disso é que **todo aviso saía num idioma só** — o
mesmo texto para quem lê o app em português, inglês ou espanhol. O dono pediu a
separação para poder avisar cada pessoa no idioma dela.

**Decisão.** Três tópicos novos, um por idioma suportado, **somados** ao `todos`:

* o **app** inscreve o aparelho em `todos_<idioma>` e o **desinscreve dos
  outros** (`lib/core/notificacoes/topico_de_idioma.dart`);
* o `POST /v1/notificacoes/broadcast` ganhou o campo opcional
  `idioma: "pt" | "en" | "es"`. Com ele, o destino é `todos_<idioma>`; **sem
  ele, nada muda** — vai para `todos`, como sempre foi.

Avisar nos três idiomas são **três chamadas**, cada uma com o seu texto. Não
existe envio "em três idiomas de uma vez": o FCM entrega o texto que recebe.

**Alternativas consideradas.**

1. **Guardar o idioma no banco e enviar por token** (`log.tb00x_dispositivo` já
   tem `co_idioma`). Descartada: exigiria iterar tokens, tratar token expirado e
   paginar o envio — trabalho de infraestrutura para resolver o que um tópico
   resolve de graça. O `co_idioma` continua útil para **relatório**, não para
   entrega.
2. **Mandar os três textos numa mensagem só**, com o app escolhendo. Descartada:
   o texto viajaria três vezes maior para todo mundo, e a escolha ficaria no
   cliente — versões antigas do app em campo mostrariam o idioma errado para
   sempre.
3. **`idioma: str` livre.** Descartada em favor de
   `Literal["pt","en","es"]`: com `str`, um `"pr"` digitado errado viraria um
   envio para `todos_pr` — e o FCM **devolve sucesso e um id de mensagem** para
   tópico sem inscritos. A falha seria perfeita: ninguém recebe, e o log diz que
   deu certo. Com `Literal`, é `422` com a lista dos aceitos.

**⚠️ O que descobrimos no caminho, e valia mais que a tarefa.** O app mandava
`co_idioma` no registro do dispositivo como
`locale?.languageCode ?? 'pt'`. O `locale` é **nulo** em "seguir o sistema", que
é o padrão de quem nunca abriu os Ajustes — então **toda essa gente estava
gravada como falante de português**, inclusive quem via o app em inglês. Os
dados de `co_idioma` anteriores a 02/09/2026 estão enviesados para `pt` e não
servem para dimensionar público por idioma. Corrigido no app
(`lib/core/i18n/idioma_efetivo.dart`); o banco se corrige sozinho conforme os
aparelhos reabrem o app e reenviam o registro.

---

## 2026-08-27 — O poder "voltar jogada" mora em `partida`, e não em `jogo_damas`

**Contexto.** O app ganhou o poder **voltar jogada**: a pessoa assiste a um
anúncio premiado e desfaz o próprio lance mais a resposta do personagem. Ele
estreia nas damas, mas nasceu em `lib/core/poderes/` — a tela de qualquer jogo do
hub pode chamá-lo. O log precisa registrar que aquilo aconteceu; se não
registrar, a partida sobe como se a pessoa tivesse acertado de primeira.

**Decisão.** As quatro colunas do cancelamento (`nu_lance`, `ic_cancelada`,
`co_poder`, `dh_cancelamento`) entram em **`partida.tb002_jogada`**, e
`qt_usos_poder` em **`partida.tb001_partida`** — as tabelas **genéricas**.
Migração `0017_poder_e_probing_base.py`.

**Alternativa considerada e descartada:** `jogo_damas.tb004_retorno`, uma tabela
de eventos de retorno com o par `(nu_ordem_apos, nu_ordem_alvo)`. Ela estava
esboçada no `data-model.md` §7.1 da spec 008 desde 15/08, e caiu por dois
motivos que só apareceram quando a feature foi escrita:

1. **O poder não é das damas.** Uma tabela em `jogo_damas` obrigaria a copiá-la
   para `jogo_velha` e `jogo_pontinhos` no dia em que o dono ligasse o poder
   neles — e a escrever a consulta de reputação três vezes. É a armadilha que o
   frontend já pagou caro três vezes (*"tela igual em dois jogos é UM widget,
   não dois parecidos"*), aparecendo agora no banco.
2. **A pergunta que se faz ao log é por LINHA**: *"esta jogada valeu?"*.
   Respondê-la a partir de uma tabela de retornos exige reconstruir a sequência
   inteira; uma marca na própria jogada responde direto.

### ⚠️ `nu_ordem` e `nu_lance` são dois números, e confundi-los é o erro mais provável de quem mexer nisto depois

`nu_ordem` é **sequência contínua de eventos**: nunca recua, nunca se repete —
`partida.tb002_jogada` tem `UNIQUE (id_partida, nu_ordem)` desde a `0003`, e
reaproveitar o número quebraria a chave. Mexer nessa constraint seria alterar uma
tabela **já publicada**, contra a regra aditiva que vale desde a `0011`.

`nu_lance` é o número do lance **no tabuleiro**, e recua com o desfazer:

```
nu_ordem  |  1 2 3 4 5 6   7    8    9  10
nu_lance  |  1 2 3 4 5 6   7    8    7   8
cancelada |  . . . . . .   X    X    .   .
```

`nu_lance` é **anulável e sem backfill**: o Pontinhos e a velha não o informam
(não têm poder, então lá `nu_lance` **é** `nu_ordem`), e o app só o envia quando
o jogo o preenche — é isso que mantém o payload dos dois jogos publicados byte a
byte idêntico ao que já está em campo. A leitura correta é
`COALESCE(nu_lance, nu_ordem)`, e a VIEW `partida.vw002_jogada` já a entrega
pronta em `nu_lance_efetivo`, para ninguém precisar lembrar.

**Um `UPDATE ... SET nu_lance = nu_ordem` foi considerado e recusado** — pelo
mesmo argumento com que a `0014` recusou consertar 25 linhas de teste no `des`:
custaria pôr `UPDATE` na lista de comandos permitidos do cadeado, e um `UPDATE`
mal escrito destrói dado tão bem quanto um `DELETE`.

### A linha cancelada não é apagada

O log é *append-only*, e a jogada desfeita **aconteceu**: a pessoa a viu no
tabuleiro, o personagem respondeu a ela, o relógio andou. Apagar esconderia
justamente o que a reputação do Magno precisa enxergar, e tornaria impossível
saber se o poder está sendo usado para consertar um deslize ou para procurar o
lance certo por tentativa e erro.

**Consequência para toda consulta já escrita:** contar lances passa a ser
`WHERE NOT ic_cancelada`. A coluna nasce `NOT NULL DEFAULT FALSE`, então nenhuma
consulta antiga muda de resultado hoje — mas é dívida, e ela tem dono (**T208**).

### O XP e a reputação foram decididos, e são coisas diferentes

Do dono, em 27/08/2026:

- **XP: igual com e sem poder.** *"O poder existe para a pessoa continuar
  jogando, e cortar o XP dela puniria exatamente o comportamento que se quer."*
- **Reputação: só sem poder.** *"Conta como vitória. Mas não leva a conquista SEM
  USO DE PODER. A reputação do Magno passa a ser contada pelas vitórias sem uso
  de poder pelo humano."*

Daí `qt_usos_poder` na partida, e o índice parcial `ix_partida_sem_poder` sobre
`(co_jogo, co_dificuldade) WHERE qt_usos_poder = 0` — o filtro exato dessa
consulta. Derivar de `EXISTS (SELECT 1 FROM tb002_jogada WHERE ic_cancelada)`
funcionaria, e rodaria uma subconsulta por partida em todo levantamento.

⚠️ **A coluna conta USOS, e não jogadas canceladas.** Um uso de "voltar jogada"
desfaz **duas** jogadas; um poder futuro (uma dica) pode não desfazer nenhuma.
Contar linhas canceladas responderia outra pergunta, e responderia errado no dia
em que o segundo poder chegar.

⚠️ **Uma coluna, e não duas.** Um `ic_com_poder` ao lado seria `qt_usos_poder >
0` escrito de novo. Duas verdades sobre o mesmo fato divergem no dia em que
alguém atualizar só uma — e a VIEW já entrega o booleano derivado de graça.

### `co_poder` é `VARCHAR` com `CHECK`, e não dimensão

Mesma escolha, e pelo mesmo motivo, do `co_motor_busca` na `0013` e do
`co_motivo` na `0016`: pouquíssimos valores fechados, e uma dimensão custaria um
JOIN em toda consulta para não entregar nada. Se um dia a lista crescer ou
precisar de rótulo traduzido, o CHECK vira dimensão — e aí o JOIN se paga.

Consequência: **nenhum sentinela `9999` novo**. Ele existe para o caso de um app
mais novo mandar um código que a dimensão ainda não conhece — sem ele a FK
estoura, o endpoint devolve 500, e o evento fica preso para sempre na fila do
aparelho. Com um `CHECK`, esse risco não se aplica.

---

## 2026-08-27 (2) — O *probing* da base de finais: dois contadores, e `NULL` ≠ `0`

**Contexto.** A base de finais entrou na busca dos dois motores em 27/08/2026
(Dart 1.4.0, Rust 0.4.0). Perguntar à base **custa**: é um acesso a arquivo no
disco, no meio da árvore. Os dois números já chegavam à tela desde então
(`RespostaDaBuscaDamas`); não havia onde gravá-los.

**Decisão.** `qt_consultas_base` e `qt_acertos_base` em
`jogo_damas.tb002_jogada`, na mesma migração `0017` — por pedido explícito do
dono: *"Lembre-se que aqueles 2 campos de quantidade de busca de base devem
entrar juntos nestas tarefas."*

**São dois, e não um**, porque é a **razão** entre eles que diz se o probing se
paga: muitas consultas com poucos acertos significa que a árvore quase nunca
alcança finais de 4 peças naquele tipo de partida, e aí o esforço custa mais do
que rende. Com um número só, esse diagnóstico não existe.

⚠️ **`NULL` não é `0`.** `NULL` = *"não houve busca"* (lance do humano, lance
único, lance que veio pronto da base); `0` = *"houve busca e ela não consultou
uma vez sequer"* — o estado normal com o probing desligado, e o sintoma a
investigar com ele ligado. O ingestor **não** tem `.get(..., 0)` nesses dois
campos, de propósito: colapsá-los repetiria, numa coluna nova, o defeito que
custou caro na T197 — a telemetria que responde `0` onde a verdade é "não sei".

⚠️ **Um lance vindo da base NÃO grava `1`/`1`.** É o erro tentador — a base
respondeu, afinal. Mas ela respondeu na **raiz**, antes de qualquer nó, e estes
dois contam o probing **dentro** da árvore. Marcar 1/1 faria a razão incluir
lances de 100% de acerto em que busca nenhuma houve. O motivo de parada já diz de
onde o lance veio: `6 = base_finais`.

⚠️ **Não há motivo de parada novo.** O `tasks.md` da spec 008 falava em
`7 = decidido_por_base`; conferido no motor, **ele não existe** — o probing não
encerra a busca.

### O que a `0017` obrigou a aprender sobre VIEWs

`partida.vw001_partida` e `partida.vw002_jogada` foram criadas com `SELECT p.*`,
e o PostgreSQL expande o `*` no momento da criação. Sem recriá-las, as colunas
novas existiriam na tabela e seriam **invisíveis** para quem lê pela VIEW — que é
como o projeto manda ler. Nenhum erro, nenhuma falha: só a coluna nunca
aparecendo, e alguém concluindo meses depois que "o app não está gravando".

E o conserto é `DROP VIEW` + `CREATE VIEW`, e não `CREATE OR REPLACE`: as duas
terminam numa coluna **derivada** (`co_resultado`, `ic_cpu`), e as colunas novas
do `p.*` entrariam **antes** dela — `CREATE OR REPLACE VIEW` só aceita
acrescentar ao fim. É a exceção que a `0014` abriu, e é segura: VIEW não guarda
dado, e o DDL do Postgres é transacional.

⚠️ **E os `DROP VIEW` vêm ANTES dos `ALTER TABLE`.** `test_migracoes_aditivas.py`
procura `ALTER TABLE …DROP` com `re.DOTALL`, então qualquer `DROP` **depois** de
um `ALTER TABLE` no mesmo `upgrade()` é recusado — mesmo sendo um `DROP VIEW`
legítimo. O cadeado pegou a primeira versão do arquivo; a `0014` já usava essa
ordem.

⚠️ **`qt_usos_poder` é sanitizado no ingestor** (`_inteiro_nao_negativo`), pela
mesma assimetria da decisão V-5 e a mesma escolha que `_offset` já fazia: um
valor podre do cliente estouraria o `CHECK` ou o `SMALLINT`, a partida voltaria
500, e o evento ficaria preso para sempre na fila daquele aparelho. Perder um
número de telemetria é barato; perder a partida não é. ⚠️ `bool` é `int` em
Python, e é recusado explicitamente: `"qt_usos_poder": true` viraria "um uso" em
silêncio.

⛔ **A `0017` está ESCRITA e NÃO APLICADA**, à espera do OK do dono. Ordem de
deploy: **migração em `des` → conferir → `prd` → backend com o ingestor novo →
só então o app às lojas.** Antes de qualquer `alembic upgrade`, rodar
`scripts/identificar_banco.py` — o `AMBIENTE` do `.env` não é prova.

---

## 2026-08-27 — Diagnóstico de campo: um endpoint novo, e não o `js_extra`

**Contexto.** Desde 25/08 o app esconde o nível **Sagaz** das damas quando o
motor nativo (Rust) não carrega — porque o orçamento daquele nível foi
dimensionado para ele. A trava funciona. O problema é que ela esconde **em
silêncio**, que é exatamente o defeito que veio consertar: o Release do iOS
jogou semanas no motor Dart sem que nada denunciasse.

**Decisão 1: endpoint novo — `POST /v1/diagnosticos/motor-nativo`.** Do dono:

> *"Não vejo sentido em mandar logs de erros no `js_extra` de outras partidas
> que não têm nada a ver com isso. Vamos criar esse novo endpoint."*

**Descartado: pendurar o aviso no `js_extra` do log de partida.** Era a
recomendação anterior, por ser aditiva e não pedir migração. O argumento que a
derrubou é bom: **com a trava ligada, ninguém joga no Sagaz naquele aparelho** —
o aviso viajaria preso a partidas de outros níveis, misturando dado de
diagnóstico com dado de jogo, num lugar onde ninguém o procuraria.

**Decisão 2: schema `log`, e `co_jogo` como COLUNA.** "O binário não carregou" é
problema do **app**, não do jogo. O TFLite do Pontinhos é igualmente nativo e a
mesma pergunta vale para ele; uma tabela em `jogo_damas` obrigaria a copiar a
estrutura por jogo. Tabela: `log.tb002_diagnostico_motor_nativo` (migração
`0016`, aditiva).

**Decisão 3: as cinco regras, e cada uma é um modo de falha real.**

1. **Deduplicar no APP.** Sem isso, um aparelho quebrado relata a cada abertura,
   para sempre — e a tabela passa a medir *aberturas* em vez de *aparelhos*,
   respondendo outra pergunta sem que ninguém perceba. A assinatura é
   jogo + motor + motivo + versão do app + versão do binário encontrada.
2. **Sem login.** `id_usuario` é nulo-ável e **sem FK**. Uma FK obrigaria login,
   e o relato mais valioso — o de quem está experimentando o app pela primeira
   vez — seria o único impossível.
3. **Nunca lançar nem bloquear.** `202 Accepted`, e o app não trata a resposta.
4. **Tolerar servidor antigo.** `404`/`501` é silêncio, pela diretriz de
   versionamento da API.
5. **Nada de identificador estável de aparelho.** Sem IMEI, sem `androidId`, sem
   `identifierForVendor`: modelo e ABI bastam para saber qual build refazer e
   não permitem seguir uma pessoa. ⚠️ **É esta regra que obriga o dedupe a morar
   no app** — no servidor ele exigiria justamente o identificador proibido.

**O motivo é gravado duas vezes, e não é redundância.** `co_motivo` é a
categoria (o que se agrupa numa consulta); `de_motivo` é o texto cru (o que diz
**onde olhar** — o nome do símbolo que faltou, o caminho, a mensagem do
`dlopen`). Guardar só a categoria perderia o diagnóstico; guardar só o texto
tornaria impossível contar.

**`co_motivo` é `VARCHAR` com `CHECK`, e não dimensão `tb9xx`** — mesma escolha,
e pelo mesmo motivo, do `co_motor_busca` na `0013`: cinco valores fechados, e uma
dimensão custaria um `JOIN` em toda consulta para não entregar nada.

⚠️ **`plataforma_sem_motor` está na lista de motivos e NÃO é defeito.** É o que a
VM do `flutter test` e qualquer desktop respondem. Existe como categoria própria
para não cair em `falha_desconhecida` e poluir a contagem do que importa.

**Efeito colateral bom:** `usuario_atual_opcional` subiu de
`api/notificacoes/rotas.py` para `api/nucleo/dependencias.py`, ao lado da irmã
obrigatória. Era a segunda rota sem login, e copiá-la seria a armadilha que o
projeto já pagou caro. `api.notificacoes.rotas` reexporta o **mesmo objeto**, e
os `dependency_overrides` dos testes de lá continuam valendo sem uma linha de
mudança.

### ⚠️ Revisao no mesmo dia — quatro correcoes do dono, e uma delas derrubou um argumento meu

**1. `co_jogo` era `VARCHAR(20)` e virou `(30)`.** *"Precisa manter um padrao de
dados nos campos correlatos."* E `(30)` em `partida.tb001_partida` e nas duas
tabelas de `log_treino`. Larguras diferentes para a mesma coisa sao a primeira
rachadura de um JOIN que um dia trunca.

**2. `co_versao_motor` nova — sao TRES versoes, e nao duas.** *"Tem `co_motor`. E
a versao do motor? O codigo do App tem uma versao esperada e podemos ter outra
compilada no App?"* Sim: o motor **logico** (`dart_1.3.0`), o **minimo** que ele
exige do binario (`0.3.0`) e o que o binario **declarou** (`0.2.0`). O `.so`/`.a`
e compilado por script a parte, entao "Dart novo com binario velho" e um estado
real — foi o do iOS entre 26 e 27/08/2026.

**3. `de_motivo` era `VARCHAR(300)` e virou `TEXT`.** *"E suficiente para trazer
todo o stacktrace de um erro?"* **Nao era** — um stacktrace de Dart tem alguns
milhares de caracteres. No Postgres, `TEXT` e `VARCHAR(n)` tem o mesmo desempenho
e o mesmo armazenamento. O corte continua no app (4000), onde ele serve para
alguma coisa: evitar a viagem, e nao a gravacao.

**4. ⚠️ `co_assinatura UNIQUE` — e aqui um argumento meu estava errado.**

*"O que vai garantir ai que um mesmo telefone de 1 usuario nao vai ficar
alimentando essa tabela indefinidamente com o mesmo registro?"*

Eu havia escrito, em tres lugares, que *"deduplicar no servidor exigiria um
identificador estavel de aparelho, que a regra 5 proibe"*. **Falso.** Deduplicar
por **configuracao** — modelo, ABI, SO, versoes, motivo — nao precisa de
identificador de pessoa nenhum, e e justamente a unidade que se quer contar.

O desenho antigo apostava so no dedupe do app, que vive no `shared_preferences`:
some numa reinstalacao, some num "limpar dados", e nao e gravado quando o envio
falha (corretamente). Cada caso desses gerava linha nova.

⚠️ **E o problema nao era volume; era leitura.** Com uma linha por relato, a
consulta *"quantas configuracoes estao quebradas?"* passa a responder *"quantas
vezes alguem reinstalou o app num aparelho quebrado"* — outra pergunta, sem que
nada denuncie a troca.

**Conserto:** `co_assinatura CHAR(64) UNIQUE` (SHA-256 de doze colunas, calculado
**no servidor**) + `ON CONFLICT DO UPDATE`, com `qt_ocorrencias`, `dh_primeiro` e
`dh_ultimo`. Um telefone em laco incrementa um contador.

A assinatura **nao** inclui `id_usuario` (a tabela conta configuracoes quebradas,
nao pessoas) nem `de_motivo` (varia entre execucoes, e faria a garantia sumir em
silencio). `dh_primeiro` **nao** e atualizado: e ele que diz ha quanto tempo a
configuracao esta quebrada.

**O que se perde, e e honesto dizer:** nao se sabe quantos aparelhos
**distintos** sofreram. Isso ja era verdade — sem identificador estavel nao ha
como contar aparelhos distintos de jeito nenhum.

**5. Descartado: um motivo de parada `base_finais_dentro_busca`.** O
`co_motivo_parada_busca` responde *"por que a busca parou"*, e um *probing*
dentro da arvore nao faz a busca parar. O que entra junto com a T185 parte 2b sao
outras duas coisas: `qt_consultas_base` + `qt_acertos_base` (quantidades, nao
motivo) e um `7 = decidido_por_base`, que separa *"a busca achou um mate
forcado"* de *"a resposta estava gravada"*. Nenhum dos dois entra antes de o app
produzir o dado.

---

## 2026-08-27 (2) — O motivo de parada `6 = base_finais`

**Contexto.** Desde 26/08 o Magno das damas consulta uma **base de finais** antes
de pensar: em toda posição de até 4 peças a resposta já está gravada no asset,
com veredito exato e distância até o fim. Esses lances gravam
`co_motivo_parada_busca = 'base_finais'`, um valor que não existia na dimensão.

**Decisão: `6` na `jogo_damas.tb902_motivo_parada_busca`** (migração `0015`), no
molde exato do `5 = lance_unico` da `0013`.

⚠️ **Isto nunca quebrou nada.** O sentinela `9999 = desconhecido` existe
justamente para um app **mais novo** que o backend: o valor caía nele e o texto
cru ia para o `js_extra`. Foi assim que o `lance_unico` viveu até a `0013`. O que
se ganha não é integridade — é poder **contar** quantos lances vieram da base.

**Não acrescenta coluna e não mexe em view.** A `0013` precisou refazer a
`vw002_jogada` porque acrescentava `co_motor_busca` à tabela, e o `SELECT j.*`
não enxerga coluna criada depois. Aqui o valor entra na **dimensão**, que a view
já lê pelo `JOIN`.

**Os campos de busca continuam indo a `NULL`, não a zero.** `base_finais` é irmão
de `lance_unico`: nos dois não houve árvore, nós nem avaliação. Zero em
`nu_avaliacao_brancas` significaria **posição equilibrada** — afirmação falsa
sobre uma posição que ninguém olhou. Foi o defeito que a `0013` corrigiu.

⚠️ **`co_motor_busca` fica nulo também.** `dart` e `rust` respondem *"quem
escolheu"*, e na base ninguém escolheu: a resposta estava gravada. Marcar um dos
dois inflaria a contagem "lances por motor" justamente nos **finais**, que é onde
os dois motores mais divergem — num levantamento que existe para compará-los.

**Nada converte os dados já gravados.** Os lances anteriores continuam como
`desconhecido` com o texto no `js_extra`: o projeto não reescreve histórico
de log.

---

## 2026-08-13 — `nu_dias_jogados`: o total de dias vira número DERIVADO, como a chama

**Contexto.** Relato de campo: uma usuária (Android, 1.0.1+3) com **21 dias de
chama** nunca recebeu a conquista "10 Dias na Arena". A investigação no banco de
`prd` confirmou 21 dias locais distintos e consecutivos (23/07 a 12/08), num
único aparelho, com as conquistas de **sequência** (3, 7, 14) desbloqueadas nas
datas certas — e nenhuma conquista de **dias jogados**.

A assimetria tem uma causa só: os dois números são de naturezas diferentes.

| | chama | dias jogados |
|---|---|---|
| natureza | **derivada** do histórico de partidas | **acumulador** `+1` por dia novo |
| onde mora | `nu_sequencia_atual`, no servidor | dentro de `js_estado_local`, **só no aparelho** |
| reconstrução | `recalcular_chama`, a cada leitura | **não existia** |

Um acumulador não se reconstrói; uma derivação sim. Quando o rascunho local do
app era sobrescrito (ver a entrada correspondente no frontend), a chama voltava
certa e o contador de dias não voltava nunca.

Sinal de que era sistêmico, e não daquela usuária: `dias_10` havia sido concedida
**3 vezes em toda a produção**, e o único usuário com ≥10 dias que a tinha também
tinha `dias_30` com apenas 14 dias jogados — resíduo do bug de inflação corrigido
em 20/07. Ou seja, a conquista provavelmente **nunca foi ganha legitimamente**.

**Decisão.** `recalcular_chama` passa a devolver também o total de dias
(`len(dias)` — a mesma lista `DISTINCT` que a sequência já usa, sem consulta
extra), e `obter_progressao` publica `nu_dias_jogados` na resposta de
`GET /estado` e `POST /eventos`. O app adota por `GREATEST`.

**Alternativas consideradas.**

- *Persistir o total numa coluna nova.* Recusada: exigiria migração em produção
  para não ganhar nada — o número é recalculável a cada leitura, e guardá-lo
  criaria uma **segunda cópia da mesma verdade**, que é exatamente a origem do
  defeito. Derivar é mais barato **e** mais correto aqui.
- *Deixar o app contar e só consertar a corrida no cliente.* Insuficiente: a
  trava do cliente impede a perda catastrófica, mas ainda perde 1 dia por
  ocorrência (o `dt_ultimo_dia_jogado` sobrevive à corrida e suprime o
  recontar). Medido em teste: 12 dias em vez de 21. As duas metades são
  necessárias.
- *Backfill único, como o `recalcular_chama_todos.py`.* Desnecessário: como o
  número é recalculado a cada leitura, todo mundo se corrige sozinho no próximo
  acesso — inclusive retroativamente.

**Compatibilidade.** Campo **aditivo**. Apps em campo ignoram chaves
desconhecidas (diretriz de versionamento da API), e as rotas devolvem
`dict[str, Any]` sem `response_model`, então nada é filtrado. Vai sempre,
inclusive zero, para o app não ter de distinguir "ausente" de "zero" — só a
ausência (servidor antigo) significa "não sei", e aí o app mantém o local.

**Efeito para quem já jogava.** A conquista sai na próxima partida depois do
deploy, sem rejogar nada. A avaliação de conquistas continua acontecendo no fim
de partida (não no sync), de propósito: é lá que mora a celebração na tela.

**Testes.** `tests/unitarios/test_dias_jogados_autoritativo.py` — sem partidas dá
zero e não escreve na linha; sem buracos o total iguala a chama (o caso dela);
com buracos o total supera a chama (é o que distingue dedicação de constância).

---

## 2026-08-06 — Schema `jogo_velha`: o 2o jogo do hub grava log, sem tocar em nada do 1o

**Contexto.** O Jogo da Velha (spec 007) e o segundo jogo da Arena Sagaz. Como o
Pontinhos, ele grava a jogada GENERICA em `partida.tb002_jogada` e uma extensao
especifica num schema proprio. **Ha usuarios reais em `prd` desde 04/08/2026**, e
o dono cravou a regra na mesma data:

> "Tome muito cuidado para nao usar DELETE, TRUNCATE, DROP. Nos ja temos usuarios
> no ambiente PRD. Todas as alteracoes que estamos fazendo com este novo jogo nao
> devem quebrar o App das pessoas que estao jogando versao mais antiga e nao vao
> atualizar o App."

**Decisao.** Migracao `0011_schema_jogo_velha`, **puramente aditiva**: `CREATE
SCHEMA`, `CREATE TABLE` x2 (`tb002_jogada` e a dimensao `tb901_jogada_acao`),
`INSERT` dos 6 codigos + `9999`, e `CREATE VIEW` x2. Nenhuma tabela, coluna ou
view existente e tocada.

E "aditiva" deixou de ser palavra do autor: `tests/unitarios/
test_migracao_aditiva_velha.py` **le o arquivo da migracao** e falha se achar
`DELETE`, `TRUNCATE` ou `DROP` no `upgrade()` — e ainda vira a regra do avesso,
conferindo que TODO comando executado comeca por um dos quatro permitidos. O
`downgrade()` e ignorado de proposito: ele derruba o schema, existe para o
ambiente local e nunca roda em producao.

**Por que a extensao existe, se a velha nao tem treino.** A do Pontinhos alimenta
a CNN. Esta nao — e por isso e tao menor (sem matriz, sem softmax, sem score de
busca, sem profundidade). Ela existe por **auditoria**:

1. **o XP passa a depender de `ic_otimo`** (RF-VLH-045/046). Um numero que decide
   recompensa e nao e verificavel no servidor e a palavra do aparelho;
2. **reconstruir a partida para suporte** — com a celula e a ordem, a partida
   inteira se remonta.

**Tres detalhes que divergem do irmao, e um copiar-colar apagaria:**

- `co_jogador` e **+1 / -1** (o SINAL), nao 1 / 2. O generico usa 1/2; a extensao
  usa o sinal, exatamente como no Pontinhos. Ha um `CHECK` que impede a confusao.
- `co_celula` e `VARCHAR(15)`, e nao o `VARCHAR(3)` que o PRD §7.2 escrevia — com
  3, **todo INSERT seria rejeitado**, porque `'C_1_2'` tem 5 caracteres. A largura
  ficou igual a do `co_aresta` do Pontinhos (validacao V-1 do dono).
- `ic_otimo` e **anulavel**, e `NULL` significa "lance da CPU". Um `false` ali
  significaria "a CPU jogou mal" e falsearia qualquer analise de qualidade feita
  sobre a tabela.

**Dimensoes qualificadas por jogo.** `api/sincronizacao/dimensoes.py` ganhou
`acao_pontinhos`, `situacao_pontinhos` e `acao_velha`, mantendo `"acao"` e
`"situacao"` como **apelidos** do Pontinhos para nenhum chamador quebrar no mesmo
commit (expand/contract). Sem isso, as acoes da velha seriam procuradas na tabela
do Pontinhos, cairiam **todas** no sentinela `9999`, e a telemetria do jogo novo
nasceria cega — sem erro, sem log de falha, so uma coluna inteira de
"desconhecido".

**Alternativa considerada e recusada: rejeitar a extensao desconhecida.** A
RF-VLH-064 pedia, na letra, que o backend rejeitasse o que nao conhece. Nao foi
o que se fez, e a assimetria e o motivo: rejeitar faz o app **descartar o evento
inteiro** — contrato escrito no proprio `validacao.py` — jogando fora a **partida
completa** do usuario para nao perder um detalhe que este backend nao saberia
guardar de todo modo. **Ignorar perde o detalhe; rejeitar perde a partida.** O
ingestor ignora e emite um `logger.warning` estruturado, que e o unico sinal de
que ha um app em campo mais novo que o backend. Divergencia deliberada da letra,
cumprindo a intencao (validacao V-5 do dono).

**Alternativa considerada e recusada: um `co_tipo_xp` proprio para a velha.** A
parcela de qualidade da velha (lances otimos) sobe como `caixas`, o codigo que o
Pontinhos usa. A dimensao `partida.vw902_tipo_xp` e **generica** (do schema
`partida`, nao de um jogo), e um codigo novo ali exigiria migracao e backend novo
em campo **antes** deste app — a ordem inversa da que a producao permite. Trocar
depois e possivel, com a migracao e o deploy na ordem certa.

**⚠️ ORDEM DE DEPLOY — sem inversao possivel** (RF-VLH-060):

1. migracao `0011` em **`des`** → conferir → **`prd`**;
2. backend com o ingestor novo (aceita `jogada["velha"]`);
3. **so entao** o app as lojas.

**Por que 2 antes de 3:** um backend antigo recebendo `jogada["velha"]` ignora a
chave (por desenho). A partida entra, mas o `ic_otimo` **evapora** — e e dele que
o XP depende. Ninguem quebra, mas o dado que justifica a recompensa se perde em
silencio, e nao volta.


## 2026-08-01 — Conta sem nome nasce batizada com o próprio `co_usuario`

**Contexto.** A App Review recusou a versão **1.0.1 (4)** pela **diretriz 4
(Design)**: *"users are required to provide their name and/or email address after
using Sign in with Apple even though that information is already provided by the
Authentication Services framework"*. A causa raiz é do app (ele pedia à Apple só o
escopo `email`, nunca o `name`), mas a correção respinga aqui.

O problema não se resolve só pedindo o escopo. A Apple entrega o nome **uma única
vez**, na primeira autorização de cada Apple ID para o App ID — numa reautorização
(quem excluiu a conta e voltou, por exemplo) ele chega nulo, sem erro. Por isso o
app passou a **esconder** o campo de nome quando o provedor não manda nome, em vez
de mostrá-lo vazio e obrigatório. Consequência para a API: `no_exibicao` agora
chega **ausente** num caminho legítimo e comum de criação de conta.

Até aqui, o serviço criava a conta com `no_exibicao = NULL` — e o app, sem nome,
exibia **"Convidado"** para quem tinha acabado de criar conta (`usuario_local.dart`
usa esse rótulo como fallback).

**Decisão.** Em `_criar_com_codigo_unico`, sem nome a conta é batizada com o
**próprio `co_usuario`** recém-gerado (`no_exibicao=dados.no_exibicao or codigo`).
O código já é a identidade pública da conta, é único (não cria uma multidão de
homônimos no ranking) e não depende de idioma. Trocar continua sendo pelo
`PATCH /conta/perfil`, e `_atualizar_existente` segue sem sobrescrever nome já
gravado.

Isso vale para **qualquer** caminho sem nome, não só o da Apple: nome reprovado
pela moderação (NEG-01) também cai no código, em vez de virar `NULL`.

**Alternativas consideradas.**
1. *O app manda um nome padrão* — descartada: o `co_usuario` só nasce **aqui**, na
   criação. Enquanto o portão de perfil está na tela, a conta não existe e o app
   não tem esse valor para enviar.
2. *Um rótulo traduzido ("Jogador"/"Player"/"Jugador") com número sorteado* —
   descartada: exige chave nos três `.arb`, pode colidir entre contas e obrigaria
   a decidir qual idioma usar num dado que é do servidor.
3. *Deixar `NULL` e o app tratar* — descartada: era o estado anterior, e o
   resultado visível era "Convidado" numa conta logada.

**Compatibilidade.** Mudança puramente aditiva no valor gravado; nenhum contrato
muda, nenhum campo entra ou sai da resposta. A build 1.0.1 (4) em campo continua
funcionando — ela só passa a receber um nome onde antes recebia `null`.

---

## 2026-07-30 — A data de nascimento sai; entra uma declaração de idade (13+)

**Contexto.** A App Review recusou a versão 1.0 (2) do app pela diretriz
**5.1.1(v)**: *"o app exige que o usuário forneça informação pessoal que não é
diretamente relevante para a funcionalidade principal"*, apontando nominalmente a
**data de nascimento**.

Ao conferir, a crítica procede. A data tinha exatamente dois usos: a trava de
idade mínima (13+, FR-005a) e o `ic_publico` do ranking global. Nenhum dos dois
precisa da **data** — os dois precisam apenas da resposta *"tem 13 anos ou mais?"*.
E ela não influenciava anúncio nenhum: o app serve não personalizados para todo
mundo, e convidado (sem data) já recebia o mesmo tratamento de quem tinha data.
Guardar a data era coletar mais do que se usava.

**Decisão.** Coluna `conta.tb001_usuario.ic_idade_minima_declarada` (migração
`0010_declaracao_idade`). A idade passa a ser **declarada** — mecanismo que a
própria Apple admite (*"verified or declared age"*, diretrizes 1.2.1(a) e 4.7.5).
A migração deriva a flag das datas existentes, **zera `dt_nascimento` em todas as
linhas** (decisão do dono: padronizar, ninguém fica com data) e recria as duas
views afetadas — `vw001_usuario`, cujo `SELECT *` é expandido na criação e não
enxergaria a coluna nova, e `vw101_ranking_global_geral`, cujo `ic_publico`
passaria a excluir todo mundo se continuasse olhando a data.

**Compatibilidade — o ponto delicado.** Há ~20 testadores com a build 1.0 (2)
instalada, e ela **só sabe enviar `dt_nascimento`**. Expand/contract: o serviço
aceita as duas formas (`resolver_declaracao_idade` centraliza a decisão), a data
recebida serve para **derivar** a declaração e é descartada, a coluna continua
existindo, e o 422 de "falta idade" mantém o código antigo
`data_nascimento_obrigatoria` — é por ele que o app 1.0 (2) decide abrir o portão
"Completar perfil". Renomear agora prenderia aqueles aparelhos num login que
nunca completa. A limpeza (dropar coluna, renomear o código) sai em `/v2`, depois
que o force-update retirar as versões antigas de campo.

**Alternativas descartadas.** (a) *Responder à App Review argumentando que a
diretriz 5.1.4(a) permite pedir data de nascimento para cumprir COPPA/LGPD*:
permite mesmo, mas o revisor aplicou 5.1.1(v) sabendo disso — risco alto de nova
recusa, sem ganho. (b) *Manter a data como campo opcional*: o revisor continuaria
vendo um campo "Date of Birth" na tela, e perderíamos a garantia de que toda conta
é 13+. (c) *Declared Age Range API da Apple (iOS 26+)*: é o caminho mais forte a
médio prazo, mas hoje só é obrigatória para apps 18+ e exigiria canal nativo — fica
para uma versão futura, com a declaração como fallback universal.

**Efeito colateral limpo.** `UsuarioAutenticado.dt_nascimento` foi removido: nenhuma
rota o lia, e a migração o deixaria permanentemente `None` — campo sem leitor e sem
valor só engana quem for confiar nele depois.

---

## 2026-07-21 — O laboratório de IA saiu deste repositório

**Contexto.** Este repositório era, na prática, dois projetos convivendo: a API
FastAPI (~2 MB de código) e um laboratório de IA (~2,7 GB entre datasets,
notebooks, geradores, oráculo tablebase e relatórios de treino). Mexer numa
coisa exigia rolar por cima da outra, e o `requirements.txt` misturava
`asyncpg` com `pygame`.

Os dois já viviam separados **de fato**, o que tornou a conta fácil:

- nenhum arquivo de `api/` importava `gerador_dados`;
- nenhum arquivo de `api/` lia `.tflite` ou o contrato de codificação;
- o `.dockerignore` já excluía `dados/ modelos/ notebooks/ resultados/ analise/
  visualizacoes/` da imagem;
- `requirements_api.txt` já era separado de `requirements.txt`;
- todo uso de `numpy` estava nos testes do Pontinhos.

O único acoplamento real eram **três** imports de `api.nucleo.log` feitos pelo
laboratório — um gerador de dataset importando código do servidor só para ter um
`print` organizado.

**Decisão.** O laboratório passa a viver em `../ia/`, dentro do repositório
guarda-chuva `arena-sagaz` (novo, privado no GitHub). Este repositório fica só
com a API. O logger virou `ia/nucleo/log.py`, cortando o último laço.

**Alternativas consideradas.**
1. *Deixar como estava* — descartada: o incômodo crescia a cada rodada de treino,
   e um novo jogo (damas, tabuleiros maiores) multiplicaria a bagunça.
2. *Criar um terceiro repositório `arena-sagaz-ia`* — descartada: mais um remoto
   para lembrar de empurrar, num projeto de uma pessoa só. O guarda-chuva já
   precisava existir para versionar design e documentação, que não estavam em git
   nenhum.
3. *Reescrever o histórico com `git filter-repo`* para levar os commits junto —
   descartada: o histórico continua acessível aqui até o commit da separação, e o
   custo/risco não se pagava.

**O que NÃO veio junto, de propósito.** O `.tflite` e o contrato da CNN. Hoje
nada em `api/` os lê — quem precisa do modelo é o app, que já o traz em
`assets/`. Se um dia o servidor precisar validar jogadas, o laboratório publica
em `ia/entregaveis/` e aí se copia.

**Rastro.** Todo arquivo movido está registrado, com SHA-256 de origem e destino,
em `../docs/reorganizacao/de_para_reorganizacao.csv`.

---

## 2026-08-04 — A vitrine deixa de ser um HTML único: imagens em `/img/`

**Contexto.** O app iOS foi publicado em 04/08/2026 (o Android seguia em revisão
na Play). O site precisava, no mesmo dia, de três coisas que só existem depois da
publicação: os **selos oficiais** das lojas no lugar da arte provisória, as
**capturas de tela** nas molduras que estavam vazias, e textos que parassem de
dizer "em breve" para uma loja onde o app já está.

Até aqui o site era **um único HTML autocontido** — decisão de 13/07, tomada
quando ele só tinha texto e fontes. Com as imagens, isso deixou de se pagar: são
9 capturas (3 telas × 3 idiomas) e 6 selos de loja. Em base64 dentro do HTML,
o arquivo saltaria de ~210 KB para ~450 KB, e **todo** visitante baixaria tudo —
inclusive as capturas dos dois idiomas que ele não vai ver.

**Decisão.** Uma terceira rota explícita, `GET /img/{nome}`, servindo de
`site/img/`. Os arquivos são lidos **no import** para um dicionário
(`_IMAGENS`), que **é** a lista de permissão: o que não está nele responde 404.
Cache de um dia (as capturas só mudam quando o app muda de cara) e o idioma vai
no **nome do arquivo**, então o cache nunca serve a imagem do idioma errado.

As **fontes continuam embutidas** em base64 — elas são necessárias no primeiro
quadro, e buscá-las de fora deixaria o texto invisível enquanto carregam. O teste
`test_landing_nao_depende_de_CDN` continua guardando isso.

**Alternativas consideradas.**
1. *Manter tudo em base64* — descartada pelo peso, acima.
2. *`StaticFiles` montado em `/img`* — descartada pela mesma razão que já barrava
   o mount em `/`: é uma superfície que serve o que estiver na pasta, hoje e no
   futuro. Um dicionário montado no import não tem "caminho" para percorrer.
3. *Hospedar as imagens fora (CDN/bucket)* — descartada: reintroduziria a
   dependência externa que o site existe para não ter, e a vitrine é também a
   **Support URL** que a Apple exige.

**Sobre os selos, que são marca de terceiro.** São as artes oficiais (Apple:
`tools.applemediaservices.com`; Google: `play.google.com/intl/<idioma>/badges`),
apenas redimensionadas — o que as duas diretrizes permitem. Não recolorir, não
recortar, não redesenhar. Usa-se a variante **preta** da Apple nos dois temas: o
selo do Google só existe em preto, e o branco da Apple ao lado dele deixava os
dois com aparências opostas no tema escuro.

⚠️ **O selo do Google Play entrou antes de o app estar na Play** — pedido do dono
em 04/08, ciente de que a diretriz de marca pede o app já publicado e o link
levando à ficha. Mitigação adotada: o `href` aponta desde já para a ficha
definitiva (passa a funcionar sozinho quando a Play publicar) e a nota sob os
selos diz, nos três idiomas, que o Android ainda está por vir.

*Ainda em 04/08, algumas horas depois, o dono reviu essa decisão e pediu para
**ocultar** o selo da Play até a confirmação — ver a entrada de 06/08 abaixo, que
o traz de volta.*

---

## 2026-08-06 — O selo da Google Play volta ao ar: os dois apps publicados

**Contexto.** A Play confirmou a publicação do app Android em 06/08/2026. O selo
estava comentado no HTML desde 04/08, quando o dono preferiu não exibir um botão
cujo link ainda daria em ficha inexistente. Com a publicação, ocultá-lo passou a
ser o defeito: o visitante de Android chegava à vitrine sem ter por onde baixar.

**Decisão.** Selo da Play reativado — bloco descomentado em `site/index.html` — e
a nota sob os selos (`hero_nota`) reescrita nos três idiomas: sai "Em breve na
Google Play", entra "Já disponível na App Store e na Google Play".

**O que NÃO foi preciso mexer,** porque já tinha sido preparado em 04/08: o
`href` do selo (sempre apontou para a ficha definitiva), os PNGs em `site/img/`,
a rota `/img/`, o `atualizarSelosDasLojas` (trata cada selo como opcional) e a
altura de 64px da classe `loja-selo-play` — que é 12px maior que a da Apple **de
propósito**, porque o PNG oficial do Google embute 10px de margem transparente em
cima e embaixo (arte de 84px num arquivo de 104px); com caixas iguais, a arte do
Google desenharia 42px contra 52px e pareceria menor.

**Alternativa considerada e descartada:** trocar o bloco comentado por um `hidden`
controlado no JS, para alternar sem editar HTML. Descartada — o comentário é o
mecanismo mais óbvio para quem lê o arquivo, e uma flag no JS convidaria a deixar
o selo servido e escondido, que é pior do que não servi-lo.

**Rede de segurança.** `test_os_dois_selos_de_loja_estao_visiveis` varre o HTML
**sem os comentários** e exige `linkApple`/`seloApple` e `linkPlay`/`seloPlay`. O
teste antigo (`..._conteudo_esperado`) não pegava isto: ele procura o domínio
`play.google.com` no texto, que continuava aparecendo **dentro** do comentário.

---

## 2026-09-10 — O dia impedido, e o defeito que ele desenterrou

**Contexto.** O dono escolheu a **Opção A** da proposta de registro de visita:
tabela nova em `desafio_dia`, com a chama continuando **derivada**. Ele pediu
dois ajustes, e os dois procediam.

**Decisão 1 — o nome é `tb007_desafio_impedido`.** O rascunho dizia
`tb007_visita`, e ele recusou: *"fica parecendo que registrará a visita de todos
os usuários"*. Eu propus `visita_impedida`; ele preferiu `desafio_impedido`,
porque *"visita impedida me remete ao App ter rejeitado o usuário a abrir a
Home"*. ⚠️ Ele está certo sobre o que o nome sugere: o que foi impedido não foi a
pessoa de entrar — foi **o desafio de chegar até ela**.

**Decisão 2 — os motores vão em `js_motores` JSONB, como LISTA.** O pedido dele
foi guardar *"o que o usuário tinha naquele momento contra o que o backend
exigia"*, notando que os motores são **vários e por jogo**.

⛔ **A forma composta plana não escala, e o projeto já tem a cicatriz.**
`partida.tb001_partida.co_versao_motor` guarda `dart_X|rust_Y` porque uma partida
é de **um** jogo com **dois** motores conhecidos — e mesmo assim
`_versoes_do_motor()` existe só para impedir que duas formas convivam na mesma
coluna. Estendê-la daria `damas:dart_1.4.0|rust_0.4.0;pontinhos:tflite_2.2.0`:
uma mini-linguagem que ninguém valida. ⛔ E coluna por motor faria **jogo novo
exigir migração**, o acoplamento que *"modalidade é DADO, não `enum`"* ensinou a
evitar.

⚠️ **Lista, e não dicionário por jogo**, porque é a mesma forma que uma tabela
filha teria: `jsonb_to_recordset` a abre em linhas e devolve o relacional de
graça. Um `{"damas": {"rust": "0.4.0"}}` põe o jogo na **posição de chave**, e
toda consulta agregada passa a ter de saber os jogos de antemão.

⛔ **Sem `CHECK` de vocabulário em `co_motor`**, e é o lado certo da troca: um
aplicativo **mais novo** que o servidor vai reportar motor que ele nunca ouviu
falar, e recusar perderia o diagnóstico exatamente quando ele é mais
interessante. O `ck003_motores` é guarda **estrutural** (é uma lista?), não de
vocabulário.

**Decisão 3 — migração nova, e não edição da `0019`.** *"Não quero que você
modifique migração já aplicada."* ⚠️ E não há contradição com a §8b: aquela regra
é contra **remendar modelagem defeituosa com `ALTER`**; aqui é uma tabela
**nova**, aditiva por natureza.

### ⚠️ O `CHECK` que era mais estreito que o cabeçalho

O primeiro rascunho da migração aceitava `co_plataforma IN ('android', 'ios')`.
`PLATAFORMAS_VALIDAS` tem **três** valores — `web` continua no vocabulário do
`exigir_cabecalhos`, mesmo tendo deixado de ser alvo do produto. Uma requisição
**válida** viraria erro de banco, e ⛔ **nenhum teste de unidade veria**, porque
eles não passam pelo Postgres. Cadeado escrito no mesmo padrão "contrato ×
realidade" do da união de XP.

### ⛔ O defeito que isto desenterrou: o uid do Firebase não é o `id_usuario`

As rotas de desafio que eu entreguei na T043/T044 passavam `identidade.uid` — a
string do Firebase — para colunas `UUID` que são chave estrangeira de
`conta.tb001_usuario`. **Toda resolução e toda dica teriam estourado no `des`.**

⚠️ **E a suíte passava, antes e depois da correção.** Os testes trocam a
dependência por um fake e nunca veem o tipo real — o defeito era invisível ao CI
por construção, e só apareceria no portão T050.

Quem resolve o id interno é `usuario_autenticado` / `usuario_opcional`
(`api/nucleo/dependencias_conta_nuvem.py`), que busca a linha pelo
`co_identidade_externa`. As quatro chamadas foram corrigidas, e o cadeado novo lê
`ast` — um `"identidade.uid" in fonte` reprovaria a própria docstring que explica
o defeito, que é a **sexta** vez que esse padrão apareceria neste projeto.

### 🔒 E o cadeado do `data-model` estava cego

`test_migracao_bate_com_data_model.py` nomeava `0018` e `0019` **em duas linhas
fixas**. A `0021` criou uma tabela, e o cadeado passou **verde sem nunca tê-la
visto** — o único teste do projeto cuja falha significa *"o que foi aprovado não
é o que vai rodar"* estava aprovando uma tabela que o dono não tinha visto.

Passou a **descobrir** as migrações que criam tabela nesses dois schemas, e há
caso que falha se a lista fixa voltar disfarçada.

---

## 2026-09-10 — O job passa a rodar: a conexão, a ordem das escritas e o editorial

**Contexto.** Todas as peças do BLOCO 2 existiam e eram testadas, e **nenhuma
falava com o Postgres**. `job/__main__.py` era um esqueleto que saía com 2. O
`tasks.md` ia de T038 direto ao portão T050 sem nenhuma tarefa que abrisse
conexão nem que encadeasse os passos — ⛔ o portão era inalcançável por
impossibilidade física, e não por dependência declarada. Daí T049b, T049c e
T049d.

### Decisão 1 — o job tem engine PRÓPRIA (`job/banco.py`)

⛔ **Não se importa `api/nucleo/banco.py`.** Aquele módulo **constrói a engine no
import**, com o pool dimensionado para um servidor web que fica de pé. Importá-lo
faria duas coisas erradas de uma vez: a engine da API nasceria dentro do
container do job só por importar, e a gravação do job passaria a depender da
afinação do **servidor** — mudar o pool da API para aguentar mais gente mudaria,
calado, como o job escreve. É a fronteira RF-DES-011a: os dois se falam **pelo
Postgres**.

⚠️ **E `DATABASE_URL` aqui não tem padrão de fábrica.** O de `api/configuracao.py`
existe por um motivo bom — a app precisa importar sem banco, e os testes fazem
isso o tempo todo. ⛔ Herdá-lo seria caro: um container sem a Variable tentaria
`localhost:5432`, não acharia ninguém, e morreria com `ConnectionRefusedError` —
que no log do Railway **se lê como "o banco caiu"**. A causa real (alguém
esqueceu a Variable no serviço novo) só apareceria depois de investigar um banco
que está perfeitamente de pé. Agora a ausência tem exceção própria, com recado
que diz **onde arrumar**, e vira saída 2.

⚠️ **`dispose()` ao sair não é zelo: é o que permite o processo TERMINAR.** A
política de reinício do serviço é `NEVER`, e sair com 0 é o comportamento
correto; uma engine viva segura conexões e o loop de eventos, e o container
ficaria de pé depois de o trabalho acabar — indistinguível, no painel, de um job
travado.

⚠️ **A normalização da URL está escrita duas vezes**, porque não dá para importar
a da API sem construir a engine dela. Duas cópias de uma regra envelhecem torto,
então há cadeado comparando as duas funções sobre as mesmas entradas. Sem ele, o
esquecimento seria um job escolhendo o driver **síncrono** (`psycopg2`, que nem
está na imagem) e morrendo com `ModuleNotFoundError` no meio da primeira
consulta.

### Decisão 2 — a ordem das escritas é parte da modelagem, não arrumação

    perfil → desafio → régua → medidas → **dia**

**O perfil vem primeiro** porque `fk001_perfil` é uma FK composta e recusa o
desafio sem ele — e recusaria **depois** de o candidato ter sido gerado e medido
pelos três mascotes. A parte cara feita e jogada fora, uma vez por dia. Gravar o
perfil custa milissegundos.

**O dia vem por último**, depois dos feitos de saída: publicar antes abriria uma
janela em que o aplicativo baixaria um desafio **sem medidas**, pagando só o piso
de XP. ⚠️ **Nada daria erro** — o `INSERT` passa, a resposta sai, e a diferença só
apareceria no extrato de quem jogou. É a mesma lição que `reprise.py` já
registrava sobre `SQL_COPIAR_FEITOS`; agora ela é teste.

**Um `commit` só, no fim.** Commitar a cada passo deixaria, se a máquina caísse no
meio, um desafio sem medidas no banco — e a curadoria o aprovaria sem que nada
aparentasse estar errado.

⚠️ **`co_feito` é texto aqui e `nu_feito` no banco**, e a tradução acontece **no
próprio `INSERT`**, por subconsulta na VIEW do catálogo: chave que não existe
devolve `NULL` numa coluna `NOT NULL`, e o banco recusa. Traduzir em Python antes
exigiria reimplementar a mesma recusa — e a primeira versão esquecida dela
gravaria uma medida que nenhum jogo produz, pagando zero para sempre, sem erro
nenhum.

### 🔒 O cadeado que importa: o `INSERT` contra a MIGRAÇÃO

`test_banco_e_repositorio_do_job.py` lê a migração com `ast` e exige que **toda
coluna `NOT NULL` sem `DEFAULT`** de `desafio.tb001_desafio` (são 21) apareça no
`INSERT` do job. ⛔ Uma coluna nova esquecida ali **não daria erro no CI** — nada
do CI passa pelo Postgres —, e o estouro chegaria no Railway, uma vez por dia,
depois da parte cara. Há caso que prova a varredura reprovando.

⚠️ **E o leitor de DDL subiu** de `test_migracao_bate_com_data_model.py` para
`tests/unitarios/leitura_de_migracao.py`. Escrever um segundo seria exatamente a
segunda fonte que aquele módulo existe para evitar — a docstring dele já dizia
que três cadeados o usam e que três implementações acabariam discordando. Agora
são quatro.

### Decisão 3 — RECEITA e EDITORIAL são coisas diferentes

    `tipos_de_desafio.py`  → a RECEITA: como um tipo vira linha de chegada
    `editorial.py`         → com QUE NÚMEROS ele vai ao ar, o que MEDE, que
                             versão EXIGE, qual é o teto do log

⚠️ Trocar 4 caixas por 6 é mudança de **DADO** (SC-027): não toca `.arb`, não toca
código do aplicativo, não muda `co_versao_minima`. Se os números morassem dentro
da receita, mexer na dificuldade **pareceria** mexer na regra que julga. ⛔ E não
cabia em `gravacao.py`, que é sobre a fila.

⛔ **Sem padrão de fábrica também aqui.** Um *"se não souber, use 3"* poria no ar
um desafio cuja dificuldade ninguém escolheu, e ele pareceria igual aos outros na
tela. `TipoSemEditorial` falha alto; há caso garantindo que todo tipo publicável
tem editorial, e o inverso.

⚠️ **`MILISSEGUNDOS_POR_LANCE_DO_GABARITO = 6000` não é chute.** É o número que
reproduz o exemplo **pré-validado** do `data-model.md`: `nu_lances_solucao = 5` →
piso 30000, teto 180000 (a folga de 6× é de `regua_de_tempo`). Há caso travando
isso — sem ele, alguém ajustaria a constante sem saber que existe um documento
aprovado do outro lado.

### Decisão 4 — a convenção de saída, e o que ela protege

    0 → fez · 1 → fez e algo divergiu · 2 → nem começou

⛔ **Dia descoberto sai com 1**, mesmo com todo o resto certo. Era a única coisa
que o esqueleto antigo protegia, e não podia se perder na troca: um job que
*"termina bem"* sem gerar nada é indistinguível, no painel do Railway, de um que
funcionou — e a fila secaria em silêncio até alguém abrir o aplicativo e ver o dia
vazio.

⚠️ **`2` é reservado ao que aconteceu ANTES do trabalho.** Um estouro no quarto
dia, com três publicados, **não** é "nem começou": vira dia descoberto, o log diz
qual foi o erro, e o código é 1. Confundir os dois faria alguém reiniciar o job
achando que nada tinha sido gravado.

⚠️ **`impossiveis` da auditoria também acende a luz.** Uma resolução que a
auditoria não consegue reproduzir é sintoma de **desafio publicado quebrado**, e
não de trapaça — e ele fica no ar enquanto ninguém olhar, com `co_auditoria` em
`pendente`, que na tela de divergências se lê como *"está tudo certo"*.

### Duas peças novas no gerador

**`Candidato.estado_inicial`** — a posição de partida **como objeto do motor**. A
régua e a prova de término precisam jogar de novo a partir dali, e reconstruir a
posição a partir de `js_posicao_inicial` seria uma segunda travessia do mesmo
caminho, capaz de discordar da primeira. ⛔ **Isso não dispensa
`posicao_inicial.conferir()`**, que o `principal()` chama antes de gravar: é ele
que faz `vez_de` e `placar` valerem alguma coisa.

**`bancada(candidato)`** — jogador **e** árbitro, montados para o jogo dele. ⛔ E
os dois nem sempre são o mesmo objeto: nas damas `MotorDamas` faz as duas coisas;
no Pontinhos quem escolhe lance é `JogadorPontinhos` (que não tem `veredito`) e
quem arbitra é `MotorPontinhos`. Deixar isso para o chamador adivinhar plantaria
um `AttributeError` no meio da medição.

---

## 2026-09-10 — O portão T001 reprovou o primeiro build real, e o defeito era dele

**O que aconteceu.** O primeiro build do serviço `job-desafio` no Railway — o
primeiro que de fato usou o `Dockerfile.job` — reprovou no portão de runtime:

```
[X] DIVERGIU. O runtime do job NAO reproduz o do app:
    vetor  1: desvio maximo 0.000001000
    vetor  2: desvio maximo 0.000001000
    vetor  3: desvio maximo 0.000001000
    vetor 10: desvio maximo 0.000001000
```

⚠️ **Os quatro desvios eram idênticos e exatamente 1e-6** — um passo da sexta casa
decimal, nunca dois. E os outros oito vetores bateram **dígito a dígito**: 248
valores exatos.

### O diagnóstico

O portão arredondava a saída a **6 casas** e exigia igualdade **exata**
(`if desvio > 0`). A intenção estava escrita na docstring e estava certa:
absorver a divergência de último bit que dois interpretadores corretos têm por
ordem de soma.

⛔ **Mas arredondar não absorve nada — apenas muda o problema de lugar.** Um
valor a 1e-7 de uma fronteira `x.xxxxxx5` arredonda para lados opostos nas duas
máquinas, e a diferença medida vira um degrau inteiro da última casa.

**Medido**, rodando o runtime de referência (`tensorflow`, no `ia/.venv_tf`) e
guardando a saída crua: **65 dos 372 neurônios — 17% — ficam a menos de 1e-7 de
uma fronteira de arredondamento**, distribuídos por 11 dos 12 vetores.

⚠️ **A comparação anterior era incapaz de passar.** Nem dois runtimes idênticos
em CPUs diferentes a satisfariam — e um portão sem condição de aprovação
alcançável é um portão que se aprende a ignorar.

### A correção

- `inferir()` deixa de arredondar e guarda o valor **cru**;
- a comparação passa a ser por **tolerância absoluta**, `TOLERANCIA = 1e-5`;
- a referência foi **regerada** com valores crus, pelo mesmo `tensorflow` de
  antes (mesma semente, mesmo modelo, mesmos 12 vetores);
- ⚠️ **o pior desvio passa a ser impresso SEMPRE**, inclusive quando aprova. Um
  portão que só diz "sim" ou "não" esconde a deriva: o dia em que esse número
  pular de 1e-7 para 1e-6 é o dia de olhar, mesmo dentro da tolerância.

**Por que 1e-5.** Fica **100× acima** do ruído de último bit observado (~1e-7) e
ao menos **10× abaixo** do que uma implementação de fato diferente produziria —
kernel outro, quantização outra, grafo outro aparecem em 1e-4 ou mais.

### ⛔ Isto NÃO é afrouxar o portão, e a distinção precisa ficar registrada

O próprio projeto tem a regra de que *"alguém 'consertaria' o teste afrouxando a
comparação, que é como uma regra vira decoração"*. A diferença aqui:

- **afrouxar** seria aumentar a tolerância porque o número não passa;
- **consertar** é trocar uma comparação matematicamente impossível de satisfazer
  por uma que tem significado — e o portão saiu mais informativo do que entrou.

⚠️ **A prova de que os runtimes concordam veio do que PASSOU**, e não do que
falhou: 248 valores exatos a 6 casas. Um runtime calculando outro grafo não faz
isso. O plano B de `research.md` §R-03 (`tensorflow-cpu` na imagem) ⛔ **não é
necessário**.

⚠️ **O que ainda não foi verificado**: a máquina do dono não roda o
`ai-edge-litert` (ele publica wheel para cp311, e o `.venv` do backend é 3.14).
A conferência local prova o encanamento — `tensorflow` contra a própria
referência dá desvio **0.000000000** —, e ⛔ **quem prova a concordância entre os
dois runtimes continua sendo o build no Railway**, que é a única execução em
`linux/amd64` que o projeto tem.

---

## 2026-09-10 — As modalidades rodiziam, e o enunciado passa a dizer por quais regras se joga

**Contexto.** O dono reparou que as três partidas de damas geradas eram **todas
brasileiras** e perguntou se era coincidência. Não era: estava fixo no código
(`co_modalidade = "brasileira"`). Ele decidiu (`DECISOES-do-dono.md` §8g):
*"precisamos de toda variabilidade de desafios possíveis. Quanto mais variado,
melhor."*

### A medição veio antes da decisão

Os quatro regulamentos — `brasileira`, `anglo`, `portuguesa`, `casa` — rodam nos
**mesmos moldes**: todos são damas de 32 casas, e o que muda são as regras, não o
tabuleiro. Testei os 8 moldes existentes contra cada um:

| modalidade | moldes com solução |
|---|---|
| brasileira | 4 de 8 |
| anglo | 5 de 8 |
| **portuguesa** | **7 de 8** |
| casa | 4 de 8 |

⚠️ Rodiziar não só quadruplica a variedade: **alivia o gargalo**, que é achar
candidato. A portuguesa gera quase o dobro da brasileira com os mesmos moldes.

### ⛔ O ponto perigoso era o motor, e ele não daria erro nenhum

`MotorDamas()` tem `brasileira` por padrão, e ele é construído em **três**
lugares: a geração, o preparo (lances "legais" dependem do regulamento) e a
bancada de medição. Esquecer um deles faria o gabarito ser buscado por um
regulamento enquanto o desafio publicado dizia outro — ⚠️ **e os dois lados
seriam internamente coerentes**. A divergência só apareceria no aparelho de quem
jogasse, como "lance ilegal" num gabarito que o servidor jurava válido. É a mesma
classe do defeito do `uid` do Firebase.

### ⛔ E o rodízio quase travou em fase de novo

Se a modalidade usasse o contador do tipo, metade das combinações
(tipo × modalidade) nunca sairia — e seria **pior de enxergar** que o travamento
anterior, porque a fila *pareceria* variada: tipos alternando, modalidades
alternando, e só uma contagem revelaria os pares ausentes.

Virou um **odômetro**: o dígito da direita (o tipo) gira rápido, o da esquerda (a
modalidade) gira quando o da direita completa a volta. Cadeado conta as 8
combinações em 200 dias.

### `js_objetivo` carrega ONDE e COMO se joga

`variante` sempre, `modalidade` quando existe. ⛔ **Acrescentados por fora de
`valores_da_frase`**, e isso é estrutural: modalidade e variante não são
conhecimento do **tipo**, são fatos do candidato. Se cada receita tivesse de
lembrar de incluí-los, a primeira que esquecesse publicaria uma frase que não diz
por quais regras se joga — e **nada acusaria**, porque a frase sairia bem formada.

### A mentira antiga que isso desenterrou

`co_variante` das damas era `"brasileiras"` fixo. Mas o `data-model.md` diz que
essa coluna usa *"o mesmo vocabulário de `partida.tb001`"*, e lá o aplicativo
grava a **modalidade** (`coVariante: config.modalidade`); a migração `0012`
afirma o mesmo com todas as letras. Enquanto havia um regulamento só, a mentira
era invisível; com o rodízio, o desafio sairia com `variante: brasileiras` ao
lado de `modalidade: casa`, e ⛔ um `JOIN` com o log de partidas nunca casaria.

⚠️ **Fica uma redundância não resolvida:** nas damas, `co_variante` e
`co_modalidade` guardam agora a mesma string. A própria `0012` avisa que *"a
segunda cópia é a que fica errada quando as duas discordam"*. Largar uma das duas
colunas é migração nova, e decisão do dono.

### ⛔ E o Jogo da Velha saiu do Desafio do Dia

*"Jogo da velha não teremos no desafio pois ele não tem muita variação. É um jogo
chato, não há formas diferentes de jogar para caber num desafio."*

⚠️ Até aqui a ausência dela no rodízio era **pendência técnica** (sem medidor no
juiz, sem vetores) e parecia uma tarefa esperando a vez. Agora é **escolha de
produto**: ela não ganha medidor nem vetores para este fim, e a T050(a) deixou de
pedir *"os três jogos"* — são dois.

## 2026-09-11 — A posição inicial do Pontinhos passa a vir do AUTOPLAY (T049h)

**Contexto.** O gerador sorteava os traços da posição de partida **às cegas**, e
o comentário que justificava isso dizia que *"uma partida bem jogada dos dois
lados converge para posições parecidas; o acaso é o que dá variedade à fila"*.

⛔ **É o mesmo argumento que o projeto já testou e descartou.** O dono o
relembrou: no começo do Jogo dos Pontinhos o dataset era de traços aleatórios, a
CNN treinada assim jogava mal *"pois 2 jogadores jogando quase nunca chegavam
àqueles estados aleatórios"*, e foi por isso que se passou ao **autoplay de
minimax** — com o melhor lance de cada estado definido depois pelo oráculo
perfeito. É essa a rede que joga no aplicativo hoje.

**O que torna a reincidência cara aqui**, e não apenas incoerente: **o gabarito
do desafio é produzido pela própria CNN** (o backend roda o mesmo `.tflite` do
aplicativo, e o portão T001 existe para provar que os dois runtimes concordam).
Posição fora da distribuição de treino ⇒ solução de referência subótima ⇒ a régua
mede a coisa errada — e ⚠️ **nada no log denuncia**.

### ⚠️ A ponte não era direta, e o obstáculo é de modelagem

O desafio guarda uma **sequência de lances** (`co_formato_posicao =
'sequencia_lances'`), não uma matriz: a posse de uma caixa é **histórico**, e de
quem é a vez depende de quem fechou caixa. Os NPZ têm só a matriz `9×7`, e os
valores `{0, 1, 8, 9}` dizem *que* uma caixa está fechada, **não de quem** ela é.

✅ **A saída são as posições sem caixa fechada nenhuma.** Nelas o placar é 0-0, a
vez sai da paridade, e **qualquer ordem dos mesmos traços dá o mesmo estado** —
porque "sem caixa fechada" é **monótono**: se o conjunto final não fecha caixa
nenhuma, nenhum prefixo dele fecha. É essa propriedade que devolve um conjunto de
traços à forma de sequência legal.

### O que foi medido, e o que entrou

Dos **3.423.460** estados dos 419 NPZ de
`ia/dados/jogo_pontinhos/profundidade_minimax_11_adaptativo/`, **1.362.893** não
têm caixa fechada, e destes **897.125 são distintos** — 107.577 com 8 traços e
36.000 com 14, as duas fases que o editorial usa hoje.

⚠️ **As três pastas de `ia/dados/jogo_pontinhos/` carregam os mesmos estados** —
3.423.460 em cada uma, com as mesmas 897.125 posições. O que muda entre elas são
os rótulos e os canais, não os tabuleiros. A escolhida é a que **nomeia a
procedência**.

**Formato** (escolha de implementação; o critério do dono foi *"o que fique mais
limpo, claro e de fácil manutenção"*): um `uint32` por posição, um bit por traço.
`dados/jogo_pontinhos/posicoes_de_autoplay_pequeno.npz` — **2,58 MB**, contra
106 MB dos NPZ de origem.

⚠️ **A ordem canônica dos 31 rótulos viaja DENTRO do arquivo** (`co_rotulo`), e
não combinada de boca entre o script e o módulo. Ler um bit com a ordem errada
daria um tabuleiro diferente e **igualmente válido** — a falha mais cara que
existe, porque nada a acusa. `test_posicoes_de_autoplay_pontinhos.py` compara
essa ordem com a do motor do backend.

**Onde está:**

| peça | arquivo |
|---|---|
| constrói o acervo | `scripts/extrair_posicoes_de_autoplay_pontinhos.py` |
| o acervo | `dados/jogo_pontinhos/posicoes_de_autoplay_pequeno.npz` + `LEIA-ME.md` |
| sorteia a posição do dia | `job/posicoes_de_autoplay_pontinhos.py` |
| consome | `job/gerador.py::_preparar_pontinhos` |

### Decisões menores, ditas em voz alta

- ⚠️ **A ordem sai embaralhada, e não a canônica.** Sem caixa fechada os jogadores
  se alternam estritamente, então a ordem decide **de quem é cada traço** — e é
  isso que o aplicativo pinta de azul e vermelho. A ordem canônica é uma varredura
  geométrica do tabuleiro e daria sempre o mesmo padrão. Embaralhar **não** tira a
  posição da distribuição da CNN: a rede não vê dono de traço
  (`partida_para_dataset` manda todo traço ocupado para `9`).
- ⛔ **Pedir uma fase sem acervo falha alto**, com a mensagem dizendo o teto real
  (20 traços no 4×3) e onde se ajusta (`nu_lances_de_preparo`, no editorial).
  Cair de volta no sorteio às cegas resolveria o sintoma e reintroduziria,
  calado, o defeito que a tarefa veio corrigir.
- ⛔ **A semente continua vindo do dia.** O módulo não cria gerador próprio —
  trocar a fonte da posição não podia custar a idempotência de T038.
- ⚠️ **`dados/` não pode voltar ao `.dockerignore`.** A nota histórica daquele
  arquivo diz que `dados/` saiu por ter se mudado para o laboratório, e isso
  convida alguém a reexcluí-lo; sem o acervo na imagem, o job quebra no Railway
  às 6 da manhã e o build fica verde. Cadeado em `test_imagem_do_job.py`.

## 2026-09-11 — ⛔ Nenhum desafio se repete, e a reprise é a única exceção (T049i)

> *"Não podemos ter desafios repetidos, a não ser como fallback de reprise."*
> — o dono, 11/09/2026

**Contexto.** ⚠️ Nada impedia a repetição, e ela **já tinha acontecido**:
`SQL_TIPOS_RECENTES` evita repetir o **tipo**, não a **posição** — e a mesma FEN
`B:W25,26,29:B2,13,17,21` saiu duas vezes em sete dias no `des`, com sementes
diferentes e sem que nada acusasse.

**A regra.** Um candidato só é publicável se a sua **assinatura** —
`(co_tipo_desafio, co_modalidade, js_posicao_inicial, js_chegada)` — não existir
em nenhum desafio já publicado.

⚠️ **Contra o histórico inteiro, não contra os 7 dias da fila.** Um desafio é
publicado **uma vez só** (determinação do dono, 04/09/2026), e repetir o de três
meses atrás é exatamente o que a regra proíbe. É por isso que
`SQL_ASSINATURA_JA_PUBLICADA` ⛔ **não tem `BETWEEN`**, e é a única das três
consultas de leitura do job que não tem — as outras duas têm de propósito.

⚠️ **A modalidade não é redundante com o tipo.** `damas_coroar` roda nas quatro
modalidades sobre os **mesmos** moldes: a mesma posição inicial jogada por
regulamentos diferentes é um desafio diferente. Tirá-la da assinatura recusaria
três candidatos legítimos por dia de damas.

### Três decisões que evitam falha silenciosa

- ⛔ **`IS NOT DISTINCT FROM` e não `=` na modalidade.** `co_modalidade` é **nula**
  no Pontinhos, e em SQL `NULL = NULL` dá `NULL`, não `TRUE`. Com um `=` simples,
  **todo** desafio de Pontinhos pareceria inédito para sempre: a consulta rodaria,
  não acusaria nada, e o cadeado protegeria apenas as damas.
- ⚠️ **Comparação de `jsonb`, não de texto.** O Postgres normaliza `jsonb` — ordem
  de chave e espaço em branco não contam. Comparar `::text` diria "inédito" para o
  mesmo tabuleiro com as chaves em outra ordem.
- ⚠️ **A consulta devolve o `id_desafio` anterior, e não um booleano.** *"Recusado
  por repetição"* não ajuda ninguém a investigar; *"repetiria o desafio `<uuid>`"*
  leva direto à linha que já existe.

### Sem migração, e a conta

`tb001_desafio` cresce **uma linha por dia**: em dez anos são 3.650. A consulta de
unicidade cabe num `SELECT` com `LIMIT 1` sem índice novo, e uma coluna de hash
com `UNIQUE` seria migração para resolver problema que não existe.

### Onde a pergunta entra, e por que ali

**Antes de tudo**, no laço de candidatos de `cobrir_um_dia`. Provar o término
custa até 200 lances e medir a régua custa `3 mascotes × 20 execuções`; esta
pergunta custa um `SELECT` com `LIMIT 1`. Perguntar depois seria pagar o caro
antes do barato — e o candidato seria jogado fora do mesmo jeito.

### ⛔ A recusa não sai calada

Entra em `Relatorio.repetidos`, grita no `stderr` e aparece no resumo. ⚠️ **Sem
isso, o dia em que o acervo de um tipo se esgotar pareceria um dia sem sorte**: o
log diria *"sem candidato"*, a reprise entraria, e ninguém saberia que a causa tem
conserto.

⛔ **Mas repetição sozinha não sai com código 1.** É a mesma lição que
`fora_da_banda` já registra: sinal que dispara sempre é sinal que ninguém lê. O
que acende o painel continua sendo **dia descoberto** — o único defeito deste job
que a pessoa vê na tela.

### ⚠️ E a reprise continua permitida, de propósito

Ela é **cópia com identificador próprio**, e o caminho dela (`job/reprise.py`)
⛔ **não passa por esta consulta** — senão a saída de emergência se recusaria a si
mesma, e o dia ficaria descoberto justamente quando mais precisa de cobertura.

⚠️ As reprises já gravadas **contam** como histórico, e não há por que excluí-las:
uma reprise tem a mesma assinatura da origem, que já está lá.

## 2026-09-11 — Os parâmetros do desafio passam a VARIAR (T049f)

> *"É muito importante que estes parâmetros variem, senão os desafios viram pura
> repetição."* — o dono, 10/09/2026

**Contexto.** O `EDITORIAL` tinha **um** dicionário por tipo: todo
`chegar_ao_placar` era "7 caixas", todo `coroar` era "1 dama em 6 lances". A
**posição** variava; a **tarefa**, não.

**A mudança.** `EDITORIAL` passa a guardar uma **lista de variantes** por tipo, e
a escolha do dia é do **odômetro** — o mesmo mecanismo que já roda tipo e
modalidade —, nunca sorteada: sortear faria a idempotência de T038 depender de
sorte, e duas execuções do job para o mesmo dia gerariam desafios diferentes.

### ⛔ O terceiro dígito, e a armadilha que já pegou duas vezes

O odômetro ganhou um dígito, e é o mesmo erro que apareceu duas vezes em
10/09/2026:

1. `dias % 2` escolhia o jogo **e** o tipo. Um jogo só aparece numa das paridades
   de `dias`, então para ele `dias % 2` era **constante** — sete dias seguidos com
   o mesmo tipo, e os outros nunca.
2. A modalidade quase usou `vez_do_jogo % 4` enquanto o tipo usava
   `vez_do_jogo % 2`: metade das combinações nunca sairia. ⚠️ E esse seria **pior
   de enxergar** — a fila *pareceria* variada, e só uma contagem revelaria os
   pares ausentes.

A regra: o dígito da direita gira rápido; o da esquerda gira quando o da direita
completa a volta. A variante divide pelo **produto** dos dois dígitos à sua
direita — `tipos × modalidades`. Cadeado conta o produto esperado em 400 dias e
exige que **todas** as combinações saiam; dois cadeados irmãos dizem **qual**
dígito ficou em fase, quando algum ficar.

⚠️ **O divisor usa os tipos publicáveis, não os `frescos`** de `escolher_tipo` —
esses variam com `tipos_recentes`, e um divisor que dependesse disso deixaria de
ser reproduzível.

### ⛔ Nenhuma variante entrou sem ser medida

`scripts/medir_variantes_do_editorial.py` roda cada candidata em **oito dias
diferentes** (dias diferentes são posições de partida diferentes) e reporta o
**pior dia**. ⚠️ **A média esconderia o que importa:** 3 candidatos num dia e 0 no
outro publica dia descoberto a cada duas aparições, e a média de 1,5 pareceria
saudável.

**Medido em 11/09/2026 — `pontinhos_fechar_caixas`** (preparo 14, teto 12):

| parâmetros | pior dia | solução média | |
|---|---:|---:|---|
| `{caixas: 4, turnos: 2}` | 2 | 6,6 | ✅ entra (a atual) |
| `{caixas: 3, turnos: 2}` | 3 | 5,7 | ✅ entra |
| `{caixas: 4, turnos: 3}` | 3 | 8,6 | ✅ entra |
| `{caixas: 5, turnos: 3}` | 3 | 9,8 | ✅ entra |
| `{caixas: 5, turnos: 2}` | **0** | — | ⛔ recusada |
| `{caixas: 6, turnos: 3}` | **1** | 10,2 | ⛔ recusada (margem nenhuma) |

**`pontinhos_chegar_ao_placar`** (preparo 8, teto 34):

| parâmetros | pior dia | solução média | |
|---|---:|---:|---|
| `{caixas: 7}` | 2 | 21,5 | ✅ entra (a atual) |
| `{caixas: 6}` | 3 | 20,2 | ✅ entra |
| `{caixas: 5}` | 3 | 18,9 | ✅ entra |
| `{caixas: 8}` | **0** | — | ⛔ recusada |
| `{caixas: 9}` | **0** | — | ⛔ recusada (nada em três dias) |

### ⬜ As damas continuam com UMA variante, e isso é pendência declarada

Uma geração de damas custa **~26 s** (medido), então medir as candidatas é
trabalho de outra janela. As candidatas já estão escritas em
`A_MEDIR` do script; ⛔ **até o número chegar, elas não entram**. Uma variante de
damas não medida é pior que nenhuma: os moldes foram escritos e validados contra
*"coroar em 6 lances"*, e uma janela mais curta pode não ser alcançável a partir
de nenhum deles — o que viraria dia descoberto, e não erro.

### Duas decisões de API que evitam o congelamento silencioso

- ⛔ **`publicacao_de(co_tipo, nu_variante)` exige o índice, sem valor padrão.** Um
  padrão `0` faria uma chamada esquecida publicar a primeira variante para
  sempre, e ⚠️ nada denunciaria: o desafio sairia bem formado, com posição nova
  todo dia, só que sempre com a mesma tarefa. É o mesmo motivo pelo qual
  `RegrasXp.calcularGanho` exige o perfil do jogo sem padrão.
- ⛔ **`parametros_de()` foi removida.** Ela devolvia "os números daquele tipo"
  sem passar pela variante — uma segunda porta que voltaria a congelar a fila.
  Não tinha nenhum chamador.
- ⚠️ **`quantas_variantes` entra por parâmetro em `escolher_variante`:** o gerador
  ⛔ não conhece o editorial, e se conhecesse passaria a depender de com que
  números as coisas vão ao ar — a fronteira que `editorial.py` existe para
  desenhar.

---

## 2026-09-11 — T049e: o `co_versao_motor` deixa de ser um resumo mudo

**Contexto.** `desafio.tb001_desafio.co_versao_motor` guarda `damas-py-2f8e15cd`.
Os oito dígitos são o começo de um SHA-256 da lista de hashes dos arquivos do
motor dentro do espelho do laboratório. ⛔ **Isso não se inverte, e nada no banco
diz de que arquivos saiu.**

O dono viu as primeiras linhas geradas no `des` e pediu a tabela
(`DECISOES-do-dono.md` §8f, 10/09/2026). O argumento que fecha o caso é a
comparação com a irmã:

| | como se decifra |
|---|---|
| `co_versao_perfil` = `perfil-50aede72` | ✅ **sem o Git** — `js_perfil` traz os números, `co_arquivo` e `co_sha256` dizem de onde |
| `co_versao_motor` = `damas-py-2f8e15cd` | ⛔ **de jeito nenhum** |

**Decisão.** `desafio.tb904_motor`, na migração **`0022`** (nova — a `0021` já
estabeleceu que migração aplicada não se edita). Uma linha por
`(co_versao_motor, co_jogo)`, com `js_motores`, o `co_sha256` do
`MANIFESTO_HASHES.json` e `js_arquivos`.

### O formato de `js_motores` não é livre — ele fecha o par de diagnóstico

    o aparelho reporta  →  dart_1.4.0|rust_0.4.0   (tb007_desafio_impedido)
    o servidor guardava →  damas-py-2f8e15cd       (tb001_desafio)

Uma é versão semântica de dois motores; a outra é um hash de um terceiro. ⚠️ **As
duas metades não se cruzavam**, e a pergunta *"por que este desafio não coube no
aparelho desta pessoa?"* ficava sem resposta exatamente quando alguém a fazia.

Por isso a coluna usa a **mesma lista de registros** da `tb007` —
`[{co_jogo, co_motor, co_versao}]` sob a chave `motores`, com `"versao": 1` —, e
as duas se abrem com o mesmo `jsonb_to_recordset`.

⚠️ **São dois registros por jogo, e o contrato entra de propósito:**

| jogo | registros |
|---|---|
| damas | `python` (o port do laboratório) · `contrato` (`contrato_damas.json`, `1.0.0`) |
| pontinhos | `tflite` (SHA-256 do modelo) · `codificacao` (o contrato, `1.0.0`) |

O port Python do servidor e o Dart do aparelho são implementações diferentes e
⛔ **não têm número em comum**. O que os dois lados obedecem, byte a byte — e
onde a comparação é possível — é o contrato.

### A lista de arquivos subiu para os motores, e esse é o ponto delicado

Até aqui o filtro que escolhe os arquivos do resumo era **variável local** dentro
de `versao_do_motor()`. Montar a linha do banco exigiria reescrevê-lo noutro
módulo, e ⛔ **as duas cópias divergiriam no primeiro arquivo novo do motor** —
com o pior sintoma possível: a linha do banco afirmando que o resumo saiu de um
conjunto de arquivos, quando ele saiu de outro, e nada acusando.

Então nasceu `arquivos_do_motor()` nos dois motores, e `versao_do_motor()` passou
a resumir **essa** lista. ⚠️ **A ordem do digesto continua sendo a dos hashes, e
não a dos caminhos** — trocá-la daria outro carimbo sem que um byte do motor
tivesse mudado. Conferido antes e depois: `damas-py-2f8e15cd` e
`pontinhos-py-cd28a45b`, iguais.

### O cadeado que vale por todos: a linha se decifra sozinha

`test_motor_decifravel.py` soma os hashes de `js_arquivos`, recalcula o resumo e
exige chegar de volta ao `co_versao_motor` — com uma **segunda implementação** da
conta, porque reusar a de produção provaria apenas que ela é igual a si mesma. E
um caso **estraga a lista de propósito** (tira um arquivo) e exige que a conta
deixe de bater, para o cadeado não virar decoração.

⚠️ **É isso que liberta a decifração da fórmula de hoje.** Enquanto a única forma
fosse *"descobrir o commit e refazer a conta"*, no dia em que alguém mudasse a
derivação **toda string antiga ficaria irresolvível para sempre** — e ninguém
notaria, porque nada quebra.

### As duas `fk002_motor`, e por que são `NOT VALID`

*"Um catálogo que ninguém referencia não é catálogo"* (o dono, 08/09). A FK
entrou em `tb001_desafio` **e** em `tb002_medicao_regua`: o desafio diz com que
motor foi gerado, a medição diz com que motor a taxa da Pita foi medida.

⚠️ **`NOT VALID` porque o `des` já tem desafios de antes da dimensão.** Validá-los
agora exigiria **inventar** para eles uma linha com um `co_sha256` de manifesto
que ninguém conferiu — ⛔ o oposto do que a tabela existe para fazer. A cláusula
confere toda linha nova e não revarre as antigas; no `prd` a diferença nem
existe, porque lá a tabela nasce vazia.

⚠️ **A reprise é o caso a vigiar, e ganhou vigia.** Ela copia o `co_versao_motor`
da origem, e cópia é **linha nova**: se a origem for anterior à `0022`, o
`INSERT` bate na FK ⛔ **no pior dia operacional** — aquele em que a fila de
aprovados secou e a reprise é o único caminho. Por isso o job pergunta, no começo
de cada execução, se há versão publicada fora da dimensão (`motores_orfaos`) e
**grita no resumo**; ⛔ sem mudar o código de saída, pela mesma lição de
`fora_da_banda`.

### Dois cadeados de migração ficaram menos cegos no caminho

- **O sentinela `9999`** era pergunta de **arquivo**: bastava a palavra aparecer
  em qualquer lugar do SQL. A `0018` cria **quatro** dimensões e só **uma** leva o
  sentinela — as outras três passavam de carona, e uma dimensão nova que
  precisasse dele passaria igual. Agora a pergunta é **tabela a tabela**, sobre os
  `INSERT` daquela tabela, e a isenção é declarada em `DIMENSOES_SO_DO_SERVIDOR`
  com o motivo. ⚠️ **O padrão é exigir**: dimensão nova que não estiver na lista
  reprova — a omissão falha fechada.
- **`test_toda_VW_declarada_e_criada_pela_migracao`** comparava as constantes com
  **uma** migração escolhida à mão, e teria acusado a `vw904_motor` (que existe)
  de não existir. Passou a varrer a pasta. ⚠️ É a sétima aparição do mesmo
  defeito no projeto: cadeado que sabe de antemão onde olhar fica cego
  exatamente quando algo novo chega.

### ✅ Aplicada no `des` em 11/09/2026

`alembic current` → `0022_motor_decifravel`, e o conferidor: **17 tabelas / 17
VIEWs, 17/17 com as colunas na ordem**, `tb904_motor` com **0 linhas** (o estado
certo — quem preenche é o job). ⛔ **No `prd` não**, e não vai antes do portão
T050. ⚠️ A migração vem **antes** do deploy do backend, a lição da `0017`.

### E o conferidor virou alarme falso no mesmo dia — consertado

`scripts/conferir_migracao_desafio.py` reprovava
`desafio.tb903_perfil_dificuldade` por **ter linha**. A regra estava escrita para
um banco recém-migrado, e no `des` o job já havia rodado em 10/09: as 8 linhas
são o resultado **certo** de uma execução. ⚠️ Ele reprovaria assim em toda
conferência dali em diante — e um portão que acusa sempre ensina a ser ignorado,
a mesma lição do `--reporter compact` e do `fora_da_banda`.

⚠️ **A pergunta certa não é *"está vazia?"* — é *"quem pôs isto aqui?"***. Linha
de dimensão só pode ter vindo da migração se o banco **não tiver desafio nenhum**:
sem desafio, o job nunca gravou, e não há outra mão. É isso que ele pergunta
agora. O cadeado principal continua sendo o que lê a **migração**, e esse não
depende de banco nem de ordem de execução.

---

## 2026-09-11 — T049j: o job parava de falar com o banco sem terminar a transação

**O sintoma, visto na operação real:** a sessão do job aparecia
`idle in transaction` por minutos, e o `dh_geracao` dos sete desafios de uma
execução saía com carimbos quase iguais - todos anteriores ao instante em que as
linhas de fato nasceram.

**A causa.** No Postgres a transação começa na **primeira consulta** e só termina
no `commit`/`rollback`. O job lê (plano, taxa observada, rodízio de tipos e, desde
T049i, a pergunta de unicidade) e só depois faz o trabalho caro - gerar
candidatos, provar o término, medir a régua -, que não toca no banco. A transação
aberta atravessava tudo isso.

⛔ **Três consequências, e nenhuma delas dá erro:**

1. `dh_geracao` tem `DEFAULT now()`, e `now()` é o instante em que a **transação**
   começou. O painel de curadoria ordena por `dh_geracao ASC` e mostra *"gerado
   em"* - os dois passam a mentir por minutos.
2. Uma sessão aberta segura o `xmin` e **impede o `VACUUM` de limpar linhas
   mortas no banco inteiro**, não só nestas tabelas.
3. Se o provedor tiver `idle_in_transaction_session_timeout`, ele derruba a
   conexão **no meio** - e o trabalho caro já feito se perde, uma vez por dia,
   sem nada no log explicando por quê.

**A correção** são duas linhas: `await sessao.rollback()` antes da geração e
outro depois da pergunta de unicidade, cada um com o motivo escrito ao lado.

⚠️ **`rollback` e não `commit`, de propósito.** Nada foi escrito desde o último
`commit`, e o verbo diz isso. Um `commit` ali gravaria, sem querer, qualquer
escrita que alguém viesse a acrescentar acima dele - e um `commit` silencioso é
pior que um `rollback` explícito, porque ele **funciona**, e só se descobre o que
ele gravou quando alguém for procurar outra coisa.

⚠️ **O dublê ganhou uma linha do tempo.** `executadas` diz o que foi consultado e
em que ordem, mas **não onde a transação terminou** - e era exatamente isso que
precisava ser visto: uma sessão aberta durante a geração não muda consulta
nenhuma, só segura a conexão. `linha_do_tempo` guarda consultas e fins de
transação na mesma lista, e é lista própria porque vários testes leem
`executadas` por índice.

Conferido que os três cadeados ficam **vermelhos** com o defeito reintroduzido.

⚠️ **O que continua valendo:** a pergunta *"já foi publicado?"* nunca foi atômica
com o `INSERT` - entre as duas está a geração inteira -, e este job roda uma vez
por dia, sozinho.

---

## 2026-09-11 — T049g: o Sagaz joga a PARTIDA, e o desafio é outra coisa

A caçada de 300 candidatas terminou (2h15 de uma thread) e rendeu **161 moldes
para `damas_coroar`** e **9 para `damas_capturar_multipla`**, contra os 4+4
escritos à mão em 09/09.

| tipo | candidatas | passaram na peneira | serviram a 3+ modalidades |
|---|---:|---:|---:|
| `damas_coroar` | 300 | 188 | **167** (156 nas quatro) |
| `damas_capturar_multipla` | 295 | 17 | **8** (as oito nas quatro) |

⚠️ **Os 2,7% do `capturar_multipla` confirmam o diagnóstico do jogo, e não da
ferramenta**: 185 das 295 nunca cumpriram dentro do teto e 73 já nasciam com a
cadeia armada. Capturar duas em sequência é objetivo **adversarial**.

### ⛔ O achado que importa: 13 moldes aprovados publicavam desafio de um lance

O cadeado novo (`tests/unitarios/test_moldes_de_damas.py`) reprovou **10 dos 171
moldes de coroar** e **3 dos 12 de captura** — e os 10 tinham passado pela peneira
com Sagaz deste mesmo script.

⚠️ **A causa é sutil, e vale para qualquer medição futura: o Sagaz joga a
PARTIDA, não o DESAFIO.** Ele escolhe o melhor lance para vencer, e coroar de cara
costuma ser mau lance — a pedra avança sozinha e é capturada na resposta. Então a
medição anotava *"objetivo no lance 3"* em posições onde **qualquer pessoa cumpre
no lance 1**: quem joga o desafio não está jogando para vencer, está cumprindo a
tarefa.

⛔ **E o desafio sairia bem formado:** posição legal, solução achada, régua
medida, XP calculado — e resolvido no primeiro toque, sem nada no log acusar.

Os 3 de captura eram fundadores escritos à mão, o que responde **por medição** a
pergunta que estava aberta sobre eles. ⚠️ E note a assimetria que justifica ter
mantido os outros fundadores: um molde **trivial** publica um desafio ruim; um
molde de que o objetivo é **inalcançável** só faz o gerador tentar outro.

### A pergunta certa é direta, e não custa um nó de busca

*"Existe um lance legal, agora, que cumpre o objetivo?"* — uma geração de lances
por modalidade. Por isso ela cabe **na suíte** e **na peneira** do script, antes
de gastar o Sagaz.

⛔ **Um módulo só** (`job/moldes_de_damas.py`), usado pelos dois. Duas cópias do
critério divergiriam, e no dia em que discordassem quem estivesse errado mandaria
— a mesma lição que `leitura_de_migracao.py` já carrega.

⚠️ **A pergunta é feita nas QUATRO modalidades**, porque a peneira com Sagaz roda
só na brasileira — foi assim que dois moldes entraram com a portuguesa cumprindo
no lance 1, publicando um desafio de um lance **num dia de cada quatro**.

⚠️ **E o verificador olha a POSIÇÃO RESULTANTE, não a notação.** Contar casas de
chegada em `{1,2,3,4}` erraria nas regras em que uma captura que *atravessa* a
última fileira não coroa. (Escrevendo este módulo eu errei o parser da FEN uma
vez: o primeiro campo de `B:W…:B…` é o **lado a jogar**, não uma cor de peça, e um
`startswith("B")` ingênuo conta zero peça preta — o que transforma qualquer lance
numa captura de quatro.)

### A medição das variantes de damas ficou contaminada

`scripts/medir_variantes_do_editorial.py damas` rodou **antes** desta limpeza:
`damas_coroar` aprovou as quatro candidatas (pior 3), mas
`damas_capturar_multipla` deu `[3, 2, 1]` nas três, com solução média de **2,0
lances** — o sintoma de que 3 dos 5 moldes daquele tipo eram triviais. ⏳ Refazer
depois da limpeza; ⛔ variante escolhida sobre medição contaminada é pior que
nenhuma, porque parece fundamentada.

---

## 2026-09-11 — T049f fecha: o que é variante, e o que é só um número na frase

A medição das damas foi **refeita** depois da limpeza dos moldes triviais, e a
contaminação era exatamente o que se supunha:

| tipo | antes (moldes sujos) | depois (moldes limpos) |
|---|---|---|
| `damas_coroar` | pior 3, solução média **3,9** | pior 3, solução média **6,8** |
| `damas_capturar_multipla` | **`[3,2,1]`**, média **2,0** | **`[3,3,3]`**, média **2,8** |

⚠️ A fragilidade do `capturar_multipla` era dos **moldes**, não do tipo. Três dos
cinco entregavam o objetivo no primeiro lance.

### ⚠️ A unidade que não estava clara, e sem a qual os números enganam

`lances`, no `js_chegada`, é a janela em **lances do jogador**
(`{"tipo": "lances_do_jogador"}`). Já o `nu_lances_solucao` que o script imprime
é `len(js_solucao["lances"])` — e a fita do gabarito **inclui os lances do
adversário**, de propósito (sem eles a sequência não é reproduzível). São
**meios-lances**.

Por isso uma solução de 6,8 cabe numa janela de 6: são ~3,4 lances do jogador.

### O que isso revelou: janela que não aperta não é variante

Medindo `coroar` com janelas 4, 6, 8 e 10, as três últimas saíram **idênticas —
inclusive no tempo de geração** (117s, solução 6,8). ⚠️ Números iguais ali não são
coincidência: é o gerador **não descartando candidato nenhum** por causa da
janela. Só a de 4 apertou — 210s contra 117s, com a solução caindo para 4,3 —, e é
esse custo que prova que ela muda o que é aceito.

Em `capturar_multipla` as três janelas medidas deram o mesmo número (116s, 2,8),
porque a captura encadeada cai em ~1,4 lances do jogador.

⛔ **Então entraram duas variantes em `coroar` e uma em `capturar_multipla`.**
Publicar `{lances: 8}` e `{lances: 10}` seria a mesma tarefa com outro número na
frase — e a frase é o que a pessoa lê, mas não é o que ela joga. Era essa
repetição que a prioridade do dono (*"é muito importante que estes parâmetros
variem"*) mandou acabar.

⏳ **A variação que falta muda a TAREFA, e não a folga**, e está escrita em
`A_MEDIR`: `{damas: 2}` no coroar e `{lances: 2}` / `{lances: 3}` na captura.
⚠️ `{damas: 2}` pode não ser alcançável a partir de moldes escritos para uma dama;
se der `pior 0`, a resposta é caçar moldes próprios, ⛔ nunca afrouxar a janela
para o número passar.

---

## 2026-09-16 — `damas_sacrificio` e `damas_sobreviver` vão ao ar, e a régua escolhe quais variantes

**Contexto.** Os dois tipos voltaram à mesa por correção do dono (§8k-12,
14/09/2026): *"Por que estamos deixando o sacrificio e sobreviver de fora? Eu não
decidi isso. Minha decisão é que deveríamos ter a maior variedade possível de
desafios, que eles sejam resolvíveis, não se repitam."* Desde então eles ganharam
receita, i18n nos três idiomas, dois acervos pescados de partidas reais do `des`
(188 e 112 moldes) e seis vetores de verificação. Faltava a medição.

### A decisão: cinco variantes sobem, uma não

A medição com régua (5.005 s) mediu os dois eixos pela primeira vez:

| variante | candidatos | dias na banda `[0,70; 0,80]` | solução |
|---|---|---|---|
| `sacrificio {capturar 2, entregar 1}` | ✅ 3 de 3 | ✅ 2 de 3, erra por **0,03** | 6,1 |
| `sacrificio {3, 1}` | ✅ 3 de 3 | ✅ 2 de 3, erra por 0,10 (**banal**) | 6,3 |
| `sacrificio {3, 2}` | ✅ 3 de 3 | ✅ 2 de 3, erra por 0,07 | 7,7 |
| `sobreviver {lances 8, entregar 2}` | ✅ 3 de 3 | ✅ **3 de 3** | 15,0 |
| `sobreviver {8, 1}` | ✅ 3 de 3 | ✅ 2 de 3, erra por 0,13 (**duro**) | 15,0 |
| `sobreviver {10, 2}` | ✅ 3 de 3 | ⛔ **1 de 3**, erra por 0,23 | 19,0 |

⛔ **`{lances: 10, entregar: 2}` é a primeira variante recusada pela RÉGUA, e não
por falta de candidato.** Pela pergunta antiga — *"gera candidato?"* — as seis
eram idênticas. Ela custava ainda 1.407 s, a mais cara do catálogo.

**Alternativas consideradas.** (a) Subir as seis: rejeitada, porque a régua
existe para decidir e recusar nada a tornaria decoração. (b) Subir só a melhor de
cada tipo: rejeitada, porque uma variante só por tipo é o que o dono mandou
acabar em 10/09 (*"é muito importante que estes parâmetros variem"*), e porque
duas variantes são a rede de um dia fraco da outra.

### ⚠️ O relatório de 15/09 era PESSIMISTA, e o defeito era da ferramenta

A primeira rodada com régua mediu só o **primeiro** dos três candidatos. ⛔ O job
percorre os três e publica o primeiro que cai na banda. Corrigido para imitar o
job, `{capturar: 3, entregar: 1}` foi de 1 dia bom para 2, e `{2, 1}` também.

⚠️ **Duas perguntas diferentes, e é a segunda que decide o que a pessoa vê:**

    "a variante gera candidato?"   → FOLGA 3 de 3 nas seis
    "o candidato está calibrado?"  → de 1 a 3 dias de 3, conforme a variante

### As medidas de saída: nos dois tipos, a medida óbvia NÃO pontua

⛔ **Sacrifício:** `material_restante` é `maior_melhor` no catálogo, e aqui perder
peça é **exigido** — pontuá-la pagaria exatamente a quem não sacrificou nada. É a
mesma direção virada da `pontinhos_paciencia`, no outro jogo. Pontua
`material_do_adversario` (0,700, faixa do estado de partida ao alvo) e
`lances_do_jogador` (0,300).

⛔ **Sobreviver:** `lances_do_jogador` tem direção virada (aguentar mais é
melhor), e `material_do_adversario` *poderia* pontuar — a direção coincide —,
mas ⚠️ **ela pagaria por trocar peças, que estando atrás é como se perde**.
*Resistir não é vencer*, e o XP não pode dizer o contrário do enunciado. Sobra
`material_restante`, com peso 1,000: como a paciência, o tipo é binário por
natureza.

### ⛔ E a promoção criou uma duplicata que ninguém escreveu

`damas_armadilha` (proposta de 13/09) **virou** duplicata de `damas_sobreviver`
no instante em que este subiu: a forma dos dois é a mesma conjunção
(`lances_do_jogador >= n` + `material_restante >= p`, janela `partida`).

⚠️ **Ela nasceu original** — aquela forma não existia no ar quando foi escrita. E
é por isso que nenhuma revisão de código pegaria: **o arquivo que mudou não foi o
dela**. Quem pegou foi `test_nenhuma_proposta_repete_a_CHEGADA_de_um_tipo_que_ja_esta_no_ar`.

⚠️ **O que separaria a armadilha de verdade é vocabulário que não existe:** uma
janela `turnos_do_adversario` com medida própria, ou um predicado *"nenhuma
captura disponível"*. ⛔ Predicado é código compilado no aparelho — release, e não
dado (RF-DES-192). A proposta ficou onde estava, com o aviso na receita.

### Onde isso está

| arquivo | o quê |
|---|---|
| `job/tipos_de_desafio.py` | as duas receitas, **movidas** (e os 300 moldes junto) |
| `job/tipos_propostos.py` | `PROMOVIDAS` +2; aviso de duplicata na `damas_armadilha` |
| `job/editorial.py` | as duas funções de medidas e as cinco variantes |
| `scripts/medir_variantes_do_editorial.py` | os dois de `EM_AVALIACAO` para `A_MEDIR` |

⚠️ **`EM_AVALIACAO` ficou vazia**, e é estado legítimo: nenhuma proposta espera
medição — as que sobram esperam por **acervo**, que é pescaria, não relógio.

⛔ **Nenhuma migração.** Os números 5 e 9 estão na `tb901` desde a `0018`.

---

## 2026-09-16 — O job de 15/09 fora da banda: o que os dados do `des` dizem, e o que eles NÃO dizem

**Contexto.** O job rodou com os 11 tipos e publicou 7 dias. ⚠️ **6 dos 7 saíram
fora da banda `[0,70; 0,80]`, e todos para o mesmo lado — abaixo.** O dono
autorizou a consulta ao banco: *"Se você quiser avaliar, veja diretamente no
banco de dados."*

### ✅ O que a régua gravou (`desafio.tb002_medicao_regua`, 21 linhas)

| dia | tipo | adversário | cacau | pita | tex | magno | média |
|---|---|---|---|---|---|---|---|
| 15/09 | `damas_capturar_multipla` | pita | 0,10 | — | 0,60 | 0,85 | 0,52 |
| 16/09 | `pontinhos_fechar_caixas` | tex | 0,35 | 0,60 | — | 0,80 | 0,58 |
| 17/09 | `damas_coroar {damas 2}` | magno | 0,05 | 0,05 | 0,05 | — | **0,05** |
| 18/09 | `pontinhos_paciencia` | cacau | — | 0,45 | 0,45 | 0,60 | 0,50 |
| 19/09 | `damas_sacrificio {3,2}` | pita | 0,40 | — | 0,85 | 0,80 | 0,68 |
| 20/09 | `pontinhos_chegar_ao_placar` | tex | 0,10 | 0,15 | — | 1,00 | 0,42 |
| 21/09 | `damas_sobreviver {8,2}` | magno | 0,50 | 0,90 | 1,00 | — | **0,80 ✅** |

### ✅ O sinal de saúde está VERDE, e é o que quase se perdeu na média

⚠️ **A escada do produto está monótona e na ordem certa em 6 dos 7 dias** —
Cacau < Pita < Tex < Magno. É exatamente o que 14/09 mostrou estar **invertido**
no `sobreviver` antes da correção do piso. ⛔ A média de três mascotes esconde
isso: `0,05 · 0,05 · 0,05` e `0,00 · 0,05 · 0,10` dão a mesma média e são coisas
completamente diferentes.

### ⛔ Um defeito real, e é de VARIANTE: `damas_coroar {damas: 2, lances: 8}`

1 de 20 nos **três** mascotes, com a escada **plana**. Não é "duro": é quase
impossível — nem o Tex, que resolve 0,60 a 1,00 em todo o resto, chega lá. ⚠️ E
custou **1.157 s**, o dia mais caro dos sete.

⚠️ Ela entrou no editorial em 12/09 com rótulo **NO LIMITE** (1 de 3 candidatos),
e ⛔ **nunca passou pela régua** — como 20 das 27 variantes no ar.

⛔ **Não foi removida.** O dado é de **uma** posição, e a regra que vale para
entrar vale para sair: ninguém decide por uma amostra de 1. A medição está
encomendada.

### ⚠️ E a métrica tem uma confusão estrutural — que os dados NÃO provam ser a causa

Quem mede são **os três que não são o adversário do dia** (RF-DES-204). Logo, o
conjunto de medidores muda conforme o adversário sorteado:

    adversário magno  →  medem cacau, pita, tex   (os três mais fracos)
    adversário cacau  →  medem pita, tex, magno   (os três mais fortes)

⚠️ **Dois efeitos empurram para o mesmo lado e se somam:** adversário forte torna
o desafio mais difícil (legítimo) **e** deixa a medição com os mascotes mais
fracos (artefato).

⛔ **E os dados de 7 dias não sustentam que seja isso.** 18/09 mediu com os três
mais fortes e deu 0,50; 21/09 mediu com os três mais fracos e deu 0,80. Com sete
pontos e sete tipos diferentes, a variação entre tipos domina. ⚠️ **O artefato é
fato de código; ser ele a causa é hipótese** — e é assim que fica registrado.

### ⚠️ A banda é REQUISITO, e a tradução dela para "média" não está na spec

RF-DES-016 nasceu como afirmação sobre a **forma da escada**: *"a PITA precisa
resolver, e a CACAU não"*. RF-DES-204 a reescreveu para *"a taxa de resolução dos
três mascotes que não são o adversário"* — e ⛔ **não diz taxa média**. Quem
escolheu a média foi o código.

⚠️ Aplicando o critério original de RF-DES-016 aos 7 dias, **17/09 e 20/09 seriam
reprovados** — exatamente os dois que a leitura por mascote aponta (escada plana
em 0,05; salto de 0,15 para 1,00). Os outros cinco passariam.

⛔ **Trocar a métrica é decisão do dono**, não minha: a banda é requisito e ele
validou a spec. Registrado aqui como achado, e levado a ele como pergunta.

### ✅ A previsão da medição de 16/09 acertou

`damas_sobreviver {8,2}` foi **o único dia dentro da banda** — e é a única
variante do catálogo que a medição com régua tinha aprovado em **3 de 3 dias**.
`damas_sacrificio {3,2}`, medida com "2 de 3 dias na banda", saiu em 0,68,
errando por 0,02. ⚠️ **As duas previsões bateram**, e isso é o que dá confiança
para encomendar a medição do resto.

### ✅ O que foi feito no código: o alvo `no-ar`

⛔ **A investigação esbarrou numa lacuna da ferramenta.** `A_MEDIR` é uma tabela
**paralela** ao editorial, e as duas já divergiram: `pontinhos_paciencia` e
`pontinhos_nao_entregar` estão no ar desde 14/09 e **não estão nela**. A paciência
publicou em 18/09 com taxa 0,50, e ⛔ nenhuma rodada de medição a examinaria.

⚠️ **O próprio comentário de `A_MEDIR` avisa desse defeito.** O aviso estava
escrito; faltava quem o cobrasse.

✅ `no-ar`, `no-ar-damas` e `no-ar-pontinhos` leem o **editorial na hora**, com os
botões de **cada** publicação — e não os da variante 0, que mediriam
`acima_do_guloso` com preparo 8 e `damas_sobreviver` com teto 12. Três cadeados
novos.

⚠️ **`A_MEDIR` não sai:** ela guarda as candidatas em **estudo**, incluindo as
recusadas. São perguntas diferentes.

### ✅ E as medidas de saída dos dois tipos novos entraram certas na produção

Conferido no `des`: o sacrifício de 19/09 gravou faixa **9 → 12** (adversário com
12 peças, capturar 3) e o sobreviver de 21/09 faixa **0 → 8** (jogador com 10,
entregar 2). ⚠️ Os números saíram da **posição**, como projetado — o mecanismo do
alvo relativo funcionou ponta a ponta.

---

## 2026-09-16 (noite) — ⛔ A RÉGUA NÃO MEDE O QUE A PESSOA FAZ: o dono desmentiu o "difícil demais"

**Contexto.** Eu havia registrado, horas antes, que `damas_coroar {damas: 2,
lances: 8}` era *"quase impossível"* — 1 de 20 nos três mascotes. ⛔ **Estava
errado, e o dono viu olhando a posição no painel:**

> *"Você está dizendo que o desafio (...) está muito difícil? Sério isso? (...)
> Ele é extremamente fácil. Ele é simplesmente empurrar as 2 peças azuis para
> frente. Não há desafio algum nisso. Não há barreiras de peças. A única jogada
> errada que eu vejo é deixar a pedra da casa 11 parada ou movê-la para a casa 7."*

### ✅ Reproduzido, 20 execuções por mascote, e a causa é limpa

A posição é `W:W11,20:B5,10,13` — duas peças brancas contra três pretas, caminho
livre. **Onde cada execução travou:**

| mascote | cumpriu | **coroou 1 e travou** | coroou 0 | perdeu peça |
|---|---|---|---|---|
| Cacau | 1 | 3 | **0** | 16 |
| Pita | 1 | 14 | **0** | 5 |
| Tex | 1 | **18** | **0** | 1 |

⛔ **Ninguém falha por não conseguir coroar: `coroou 0` é ZERO nos três.** O Tex
coroa a primeira dama em 19 de 20 execuções e trava em 18 delas.

⚠️ **E a fita diz por quê.** Uma execução típica do Tex:

    11-8 · 10-15 · 8-4 (coroou!) · 15-19 · 4-18 · 13-17 · 18-11 · 19-23 ·
    11-4 · 23-27 · 20-16 (a segunda peça ENFIM anda, no 6º lance) · …

⛔ **Depois de coroar a primeira, o motor joga com a DAMA** — ela é a peça mais
valiosa, e usá-la é o melhor lance *da partida*. A segunda peça fica parada até
não haver mais tempo. ✅ **O dono também acertou o erro da Cacau em cheio:** ela
joga `11-7` e perde a peça para `10x3` — e com duas peças, perder uma encerra o
desafio.

### ⛔ A causa é a que o projeto já nomeou duas vezes, e a régua não a conhece

> *"O Sagaz busca a vitória, e nem todo desafio pede vitória."*
> — `gerador.SOLUCIONADOR_POR_TIPO`, 12/09/2026

⚠️ **O mascote não sabe qual é o desafio.** Ele joga a partida. Um humano lê
*"coroe 2 damas em 8 lances"* na tela e empurra as duas peças — informação que o
medidor não tem. ⛔ A régua mede **cumprimento acidental**, e a banda de
RF-DES-016 é comparada contra isso.

⚠️ **E isso explica o viés sistemático do job**, em que 6 dos 7 dias saíram
abaixo da banda. Ordenando os dias por *"o objetivo coincide com jogar bem?"*:

| dia | tipo | coincide? | taxa |
|---|---|---|---|
| 21/09 | `sobreviver` | ✅ resistir é jogar bem | **0,80 ✅** |
| 19/09 | `sacrificio` | ~ parcial (capturar sim, entregar não) | 0,68 |
| 16/09 | `fechar_caixas` | ✅ | 0,58 |
| 15/09 | `capturar_multipla` | ✅ | 0,52 |
| 18/09 | `paciencia` | ⛔ **não fechar caixa é contra o jogo** | 0,50 |
| 20/09 | `chegar_ao_placar` (guloso) | ⛔ exige double dealing | 0,42 |
| 17/09 | `coroar {damas: 2}` | ⛔ usar a dama é melhor | **0,05** |

⚠️ **A ordenação é quase perfeita**, e a hipótese ganhou muito mais força que a
do "conjunto de medidores" registrada hoje de manhã.

### ✅ O que foi corrigido agora: a régua usa o solucionador DO TIPO

⛔ **Defeito inequívoco, e do mesmo formato do de 11/09.** `SOLUCIONADOR_POR_TIPO`
existe desde 12/09 e era consultado **só na geração**. Então
`pontinhos_cadeia_longa` era **gerada pelo arquiteto e medida pelo Sagaz** — que
ali é o pior solucionador possível, e o próprio registro mede a diferença:
**7% contra 43%** em 30 posições.

⚠️ A régua dela diria taxa ~0,07 (banda `[0,70; 0,80]`) sobre um candidato que o
gerador produz com folga, e o descarte cairia sobre a variante.

`Bancada` passa a carregar `solucionador`, e `tentativa_com_motor` o usa **só na
vez de quem resolve** — o adversário continua sendo o personagem do dia, no nível
dele. Três cadeados novos em `test_regua_e_alvo.py`.

⚠️ **Limitação declarada:** o solucionador próprio **não tem nível** — joga igual
para Cacau e para Magno, e a escada daquele tipo passa a depender só do
adversário. ⛔ Ainda assim é melhor que medir com o solucionador errado.

⏳ **E a taxa da cadeia longa vai MUDAR com isso**: ela precisa ser remedida antes
de qualquer leitura nova (`no-ar-pontinhos --com-regua`).

### ⏳ O que NÃO foi corrigido, porque é decisão do dono

Dez dos onze tipos não têm solucionador próprio, e para eles a régua continua
medindo cumprimento acidental. ⛔ **Escrever um solucionador por tipo é caro e
tem um efeito colateral sério: o solucionador não tem nível**, então a escada dos
mascotes — que é o sinal de saúde do produto — se perderia.

⚠️ **E a pergunta anterior a essa é de produto:** a banda deve medir *"quem joga
bem cumpre por acidente?"* ou *"quem LÊ o enunciado cumpre?"*. São coisas
diferentes, e só a segunda descreve a pessoa. Levado ao dono.

### ⚠️ E `damas_coroar {damas: 2, lances: 8}` continua no editorial

⛔ Ela não é "quase impossível": é **fácil**, e o dono a rejeitaria por isso —
curadoria, não calibração. Mas remover é decisão dele, e com a régua nesse estado
nenhum número dela merece confiança.

---

## 2026-09-16 (noite) — ⛔ O acervo do `damas_coroar` é o ÚNICO que ficou no mundo vazio

**Contexto.** Vendo o desafio de 17/09, o dono perguntou: *"Conseguimos deixar o
coroar 1 dama, porém iniciar com tabuleiros mais cheios? Para o usuário não
precisa cumprir o desafio apenas arrastando a peça até o final, sem obstáculo e
desafio?"*

### ✅ Medido, e a intuição dele bate com o número

| tipo | moldes | **material médio** | mín | máx |
|---|---|---|---|---|
| `damas_coroar` | 515 | **7,3** | 3 | 24 |
| `damas_capturar_multipla` | 87 | 17,0 | 6 | 24 |
| `damas_sacrificio` | 188 | 18,9 | 12 | 24 |
| `damas_sobreviver` | 112 | 15,2 | 10 | 22 |

⛔ **72% dos moldes do coroar têm 6 peças ou menos** (369 de 515). A posição de
17/09, com cinco peças, é o caso **típico** — não a exceção.

### ⚠️ É a mesma lição de 12/09, e o coroar foi o único tipo que não a recebeu

> *"As candidatas sintéticas nasciam de tabuleiros quase vazios (material ~7),
> onde um Sagaz com espaço de sobra nunca concede cadeia; as posições reais têm
> material 17,3."* — o acervo do `capturar_multipla`, 12/09/2026

Os três tipos pescados em partidas reais têm material 15 a 19. ⚠️ **O coroar ficou
com 7,3 porque nunca foi repescado** — o acervo dele é anterior à descoberta.

### ⛔ E aqui "comprimento da solução" NÃO mede dificuldade

A posição de 17/09 tem solução de **6 lances do jogador** — não é curta, e mesmo
assim é um passeio. ⚠️ O que falta não é distância: é **oposição**. Então o corte
do acervo tem de ser por **material**, e não pelo número de lances, que foi o
critério usado no `sacrificio` e no `capturar_multipla`.

⚠️ É a terceira vez que uma grandeza óbvia não mede o que parece: já aconteceu com
`lances_do_jogador` no `sobreviver` (todos caem no lance 15) e com
`capturas_extras` no `sacrificio`.

### ⏳ O caminho, e a tensão que ele tem

A pescaria já sabe fazer isso — `--tipo damas_coroar` é o **padrão** do
`pescar_moldes_de_partidas.py`, e `--minimo-pecas` e `--alcancavel` já existem.
⛔ Nenhum código novo.

⚠️ **Mas "cheio" e "alcançável" puxam em direções opostas:** coroar exige uma peça
adiantada, e num tabuleiro cheio as peças estão atrás. Uma peça infiltrada num
tabuleiro cheio é **rara** — e é exatamente a posição em que coroar é façanha.
✅ Por isso a ordem é **sondagem primeiro** (`--amostra 200 --embaralhar`), que
responde em minutos se o filtro rende, antes de pagar horas.

### ⏳ E `{damas: 2, lances: 8}` provavelmente não sobrevive a isso

Com tabuleiro vazio ela é trivial (o dono a rejeitaria); com tabuleiro cheio,
atravessar duas vezes em 8 lances é quase certamente impossível. ⚠️ Ela vive de uma
faixa estreita que talvez não exista. ⛔ **Não foi removida:** a decisão espera a
medição do acervo novo, e é do dono.

---

## 2026-09-16 (noite) — ⛔ `damas_coroar {damas: 2}` aposentada, e o filtro que faltava era um PISO

**Decisão do dono:** *"Então vamos abandonar por hora o coroar 2 damas."*

⚠️ **E ele chegou nisso pelo caminho contrário do que o editorial registrava.**
Tudo lá dizia que a variante era **dura** — NO LIMITE nas três medições, folga
zero. Olhando o desafio de 17/09 no painel, ele viu que é **fácil**.

⛔ **As duas coisas eram verdade ao mesmo tempo**, e é isso que torna o caso
instrutivo: ela era difícil de **gerar** (poucos moldes comportam duas coroações
na janela) e trivial de **resolver** (os moldes que comportam são justamente os
de tabuleiro vazio). ⚠️ O rótulo NO LIMITE media a escassez, e ninguém leu que
escassez e facilidade eram, ali, a mesma coisa.

### ✅ O critério do dono, e o que a medição fez com ele

> *"O adversário precisa ter algumas peças nas fileiras de trás. Se deixar as
> fileiras de trás totalmente livres e a peça do humano avançada demais, fica um
> desafio de simplesmente mover a peça pra frente. Se tiver peças a serem
> comidas (...) pode ser necessário comer peças para chegar na última casa."*

**Duas leituras foram medidas no acervo que já existe, sem pescar nada.**

⛔ **A primeira MORREU: "a solução exige captura" não separa.** Medido em 80
moldes, 20 por faixa de material:

    3-6 peças    80% das soluções têm captura do jogador
    7-9 peças    45%
    10-13 peças  85%
    14+ peças    75%

⚠️ **A razão é uma regra do jogo:** nas damas brasileiras a captura é
**obrigatória**. Quase toda partida tem capturas, e elas dizem *"fui forçado a
comer no caminho"* muito mais vezes que *"precisei comer para chegar"*.

✅ **A segunda ACERTOU, e é a distância.** Onde está a pedra mais adiantada, nos
515 moldes:

    1 fileira:    76        ⛔ um lance e acabou
    2 fileiras:  346        ⛔ dois lances
    3 fileiras:   66
    4 fileiras:   24
    5+:            3

⛔ **82% do acervo (422 de 515) coroa em um ou dois lances.** O desafio de 17/09
estava a **2 fileiras** — o caso típico, não o azar do dia.

### ✅ E o mesmo filtro pega as DUAS coisas que o dono pediu

Cruzando distância com material:

    1-2 fileiras   material médio 6,9
    3 fileiras     material médio 9,3
    4 fileiras     material médio 10,1

⚠️ **Peça menos adiantada e tabuleiro mais cheio andam juntos** — não era óbvio, e
significa que um filtro só resolve o que parecia exigir dois.

### O que entrou: `--minimo-fileiras`

O pescador tinha o **teto** (`--alcancavel N`, aritmética contra o impossível) e
não tinha o **piso**. ⛔ Agora tem, e ele entra na assinatura do diário como os
outros — retomar uma pescaria com filtro diferente misturaria dois acervos.

✅ **E dá para consertar o acervo sem pescar:** com `>= 3 fileiras`, **92 dos 515
moldes** sobrevivem. É pouco, mas não é zero — o `damas_capturar_multipla` vive
com 87. ⏳ A variante precisa ser remedida com o acervo cortado antes de qualquer
corte virar commit.

⚠️ E a pescaria nova continua valendo: 92 moldes com material ~9,5 ainda estão
longe dos 15-19 dos outros três tipos.

## 2026-09-16 (noite) — ⛔ O dono abre o `prd` para LEITURA, e o acervo do coroar quadruplica

**Contexto.** A sondagem do acervo do `damas_coroar` estava rodando no `des`, e o
dono leu o cabeçalho da saída antes de mim:

    posicoes reais, sem repeticao: 1777
    com 12+ pecas: 1205
    com pedra a 3+ fileira(s) da coroacao: 1054

> *"No entanto vejo que você está usando a base de DES como referência. Nela tem
> poucas partidas (todas jogadas por mim em alguns testes). Talvez fosse mais
> assertivo rodar no banco de Produção onde tem muitas partidas de usuários reais
> no App. (...) Como você está rodando apenas SELECT no banco, não vejo problema
> em acessar o banco de produção. Só tomar cuidado pra não rodar nem um DDL,
> DELETE, UPDATE ou INSERT."*

⚠️ **Ele estava certo sobre a origem do acervo, e o número prova.** Todas as 1.777
posições do `des` saíram das partidas de teste dele; o acervo do coroar era, no
fundo, um retrato de como **uma pessoa** joga damas.

### ⛔ A regra que mudou, e a que NÃO mudou

Até hoje valia *"o assistente não conecta no `prd`"*. O que o dono abriu foi
**leitura**, e só; escrita em produção continua sendo comando dele, como sempre.

⛔ **E a exceção virou código, não memória.** Uma autorização dada em conversa
vira "mas da outra vez pôde" no dia seguinte — então ela entrou como
`scripts/consultar_prd.py`, **arquivo novo**, com a trava do irmão intacta.

### Por que um arquivo novo, e não um `--ambiente` no script do `des`

A trava número 1 de `consultar_des.py` é literalmente *"a URL usada é sempre
`DATABASE_URL_DES`"*: hoje aquele script **não consegue** apontar para produção
nem se alguém quiser. ⛔ Transformar o banco em argumento destruiria exatamente
essa propriedade, e faria um erro de digitação virar escrita em produção.

⚠️ **A lógica de conferência, essa sim, é importada** — `sem_comentarios` nasceu
de um falso positivo real (a palavra "do" de um comentário em português), e
duplicá-la significaria consertar o mesmo defeito duas vezes, esquecendo uma.

**No `prd` a trava é quádrupla**, e a quarta é a que o irmão não tem:

    1. só DATABASE_URL_PRD
    2. SET TRANSACTION READ ONLY        ← a defesa de verdade, imposta pelo banco
    3. as palavras de escrita           ← importada do irmão
    4. tem de COMEÇAR com SELECT ou WITH  ← ⛔ só aqui

⚠️ **A quarta existe por causa do `EXPLAIN ANALYZE`**, que passa nas outras três e
**executa o plano de verdade**. No `des` uma consulta esquisita é um erro; aqui é
um incidente.

⛔ **E o cadeado que vale por todos** (`tests/unitarios/test_consultar_prd.py`)
trava o recorte: cada script cita **só a sua** variável de ambiente. ⚠️ Ele lê a
fonte pela **AST**, e não por linha, porque os dois arquivos *explicam um ao
outro* na prosa — o do `prd` cita `DATABASE_URL_DES` no cabeçalho para dizer por
que não a usa, e uma busca ingênua acusaria a própria explicação. A AST descarta
comentário e docstring e **mantém as strings do código**, que é onde o nome da
variável de fato está.

### ✅ O que o `prd` tinha: as damas estão em campo desde 03/09

| modalidade | partidas | jogadas | FENs únicas | primeira | última |
|---|---|---|---|---|---|
| brasileira | 65 | 3.791 | 3.515 | 03/09 | 16/09 |
| portuguesa | 23 | 1.246 | 1.129 | 03/09 | 10/09 |
| casa | 23 | 1.147 | 1.039 | 04/09 | 12/09 |
| anglo | 7 | 548 | 539 | 03/09 | 14/09 |

⚠️ **As quatro modalidades entram no acervo, e isso é de propósito.** Uma FEN é um
arranjo de peças; o que a modalidade muda é como se *chega* nela, não se ela é
uma posição brasileira válida. O molde é publicado e resolvido em brasileira de
qualquer forma — e o pescador recusa sozinho o que não montar.

### ✅ O acervo peneirado quadruplicou, e o material entrou na faixa certa

| banco | FENs únicas | 12+ peças | alcançável ≤6 | **≥3 fileiras** |
|---|---|---|---|---|
| `prd` | 6.117 | 3.747 | 3.738 | **3.113** |
| `des` | 1.777 | 1.205 | 1.204 | **1.054** |
| **união** | 7.823 | — | — | **4.096** |

⛔ **4.096 contra 1.054 — e 3.042 delas não existiam no `des`.**

✅ **E o material pós-peneira é 17,7 (de 12 a 24)** — a faixa dos outros três
tipos (`capturar_multipla` 17,0 · `sacrificio` 18,9 · `sobreviver` 15,2), contra
os **7,3** do acervo atual do coroar. ⚠️ O filtro de distância trouxe o tabuleiro
cheio junto, como a medição de mais cedo previa.

Distância da pedra mais adiantada, no acervo peneirado do `prd`:

    3 fileiras:  863
    4 fileiras: 1631
    5 fileiras:  572
    6 fileiras:   47

### ⚠️ Os arquivos de FEN do `prd` NÃO entram no Git

`fens_damas_prd.json` e `fens_damas_prd_e_des.json` são dado de produção. O
`.gitignore` já os pega pelo padrão `fens_*.json` — conferido com
`git check-ignore -v`, e não por inspeção.

⚠️ **E o JSON gravado pelo PowerShell 5.1 sai em UTF-16**, porque o `>` do shell
usa a codificação dele e não a do script. O pescador já trata isso
(`_texto_do_arquivo`); um `json.load` direto quebra com
`'utf-8' codec can't decode byte 0xff in position 0`.

### ⏳ O que fica em aberto

A pescaria do acervo novo, que é processo de horas. ⛔ **E ela precisa de
`--diario` próprio**: a assinatura inclui o arquivo de origem e os filtros, e o
diário do `des` recusaria a retomada — que é o cadeado funcionando.

⚠️ **Sem `--amostra`, e com `--embaralhar`:** como o diário grava por FEN e
retoma, embaralhar faz de **qualquer parada** uma amostra não-viesada. Amostrar
de antemão só jogaria trabalho fora.

## 2026-09-16 (tarde) — ⛔ O ESPELHO INVERTE O LADO DO JOGADOR: o `sobreviver` é publicado ao avesso

**Contexto.** O dono avaliou a fila no painel de curadoria e reprovou os de damas:

> *"Já os de Dama, no geral são muito fáceis. Mesmo os desafios de sobreviver
> contra o Magno, começam com estados de tabuleiro onde o Magno está totalmente
> fragilizado. É extremamente fácil vencer a partida a partir dali. Ainda mais
> fácil é sobreviver por N jogadas. (...) Eu não sei se você está focando demais
> em deixar o desafio resolvível para Cacau e/ou Pita."*

⚠️ **A hipótese dele (a banda) é real e está descrita na seção seguinte. Mas a
causa do que ele viu é outra, e é pior: um defeito.**

### ⛔ O que a curadoria dele mostrou, antes de qualquer medição

| tipo | veredito | jogador | adversário |
|---|---|---|---|
| `damas_sacrificio` | ✅ aprovado | 12 | 12 |
| `damas_capturar_multipla` | ✅ aprovado | 11 | 12 |
| `damas_sobreviver` | ⛔ descartado | 7 | **6** |
| `damas_sobreviver` | ⛔ descartado | 10 **+ dama** | **7** |
| `damas_coroar` | ⛔ descartado | 1 | 3 |

⛔ **Nos dois `sobreviver` o jogador tem MAIS peças que o adversário** — e o
acervo de moldes tem **0%** desses (jogador 6,2 × adversário 9,0, pescado com
`--desvantagem`). Nenhuma das duas posições publicadas está no acervo.

### ⛔ A causa: `_preparar_damas` troca o lado, e o comentário dele não sabia

O preparo faz **um** lance de variação (ímpar, de propósito: dois consomem a
distância até o objetivo, e isso já deixou 11/09/2026 sem desafio) e depois
normaliza com `com_as_brancas_a_jogar`, porque o humano é sempre o Jogador 1.

⚠️ **Um número ímpar de lances troca a vez, e a normalização troca o LADO.** O
comentário do código diz que espelhar é *"a mesma tarefa vista do outro lado"* —
verdade para a **geometria** (há cadeado comparando os lances legais), ⛔ **e
falso para quem é quem**: depois do espelho, o jogador do desafio é o lado que,
no molde, era o adversário.

Medido em 300 gerações por tipo:

| tipo | no molde | **publicado** | jogador com mais peças |
|---|---|---|---|
| `damas_sobreviver` | **-2,8** | **+2,3** | **89%** |
| `damas_sacrificio` | +0,2 | -1,1 | 6% |
| `damas_coroar` | +0,5 | -1,1 | 4% |
| `damas_capturar_multipla` | -0,2 | -0,0 | 24% |

⛔ **O `sobreviver` é o caso agudo porque é o único tipo cujo OBJETIVO depende de
quem está atrás.** Nos outros três o objetivo é simétrico (coroar, capturar e
sacrificar servem a qualquer lado), então a troca só desloca material. No
`sobreviver`, ela publica o avesso do desafio: *"resista 8 lances perdendo no
máximo 2"* com dez peças e uma dama contra sete.

⚠️ **E é por isso que nenhuma revisão de código pegaria.** O acervo está certo, o
espelho está certo, a régua está certa — cada peça faz o que promete. O defeito
mora na **composição**, e só aparece no tipo cuja semântica é assimétrica.

### ✅ A correção medida: o lance de variação é do ADVERSÁRIO

Espelhar o molde **antes** não resolve (a normalização final desfaz, medido). As
duas saídas reais, em 400 sorteios:

| | saldo publicado | jogador com mais | posições distintas |
|---|---|---|---|
| hoje | **+2,3** ⛔ | 89% ⛔ | 283 |
| A) variação zero | -2,8 ✅ | 0% ✅ | **110** ⚠️ |
| **B) variação do adversário** | **-3,1** ✅ | **0%** ✅ | **283** ✅ |

⚠️ **A (B) inverte a vez na FEN do molde**, joga um lance legal das pretas e chega
naturalmente com as brancas a jogar — **sem espelho nenhum**. Ela preserva as
três coisas ao mesmo tempo: o lado do jogador, a distância até o objetivo (o
lance gasto é do adversário) e a variedade (283 posições, contra 110 da (A)).

⚠️ E ela é mais fiel ao que o molde representa: numa partida, quem responde
primeiro é o adversário.

⛔ **A mudança invalida todas as medições de damas** — 4 tipos, 9 variantes —
pela regra *"nenhuma variante entra sem ser medida"*. Não foi implementada nesta
resposta: o dono pediu avaliação, e a decisão de insistir ou seguir para o
frontend é dele.

### ⚠️ A segunda metade, que é a hipótese do dono, e é real

`regua.dentro_da_banda` compara a **média** das taxas dos três mascotes contra
[0,70 - 0,80]. ⛔ Junte isso com o achado de ontem — **a régua mede cumprimento
ACIDENTAL**, porque o mascote não lê o enunciado — e sai o viés que ele intuiu:

> para a média dos três chegar a 0,75 **com a Cacau dentro**, o objetivo tem de
> acontecer sozinho em ~70% das partidas de um jogador fraco. Um objetivo que
> acontece sozinho nessa frequência é, por definição, quase inevitável.

⚠️ **A banda está selecionando os desafios cujo objetivo mais se confunde com
"jogar normalmente"** — é viés de seleção, não erro de calibração. E explica por
que o `sobreviver` batia a banda com folga (0,80 em 3 de 3): resistir **é** jogar
bem, então a régua o aprova justamente por ele ser o menos exigente.

⚠️ **RF-DES-016 nasceu como ESCADA** (*"a PITA precisa resolver, e a CACAU
não"*); RF-DES-204 reescreveu para *"a taxa dos três"* e **não diz média** — a
média foi escolha do código. Voltar à escada é mudança pequena no mesmo lugar, e
é decisão do dono, não minha.

## 2026-09-16 (tarde) — ⛔ A ESCADA substitui a MÉDIA, e mais três decisões do dono

O dono respondeu à avaliação do defeito do espelho com quatro determinações.
Esta entrada registra as três que viraram código hoje; a quarta virou a **T092**.

### 1. ⛔ A régua muda — e ele deu o perfil, não só a direção

> *"Com relação a régua, se ela está impactando na dificuldade, mesmo tendo sido
> uma decisão minha no passado, precisamos ajustá-la. Pouquíssimos ou quase
> nenhum dos desafios serem resolvíveis pela Cacau, poucos pela Pita, uma
> quantidade maior pelo Tex (talvez mais da metade) e quase sempre o Magno
> resolve os desafios."*

⚠️ **Isto não é "deixe mais difícil": é uma FORMA.** Quatro patamares, um por
mascote, e a decisão passou a ser sobre a escada inteira em vez da média dela:

    cacau  0,00 - 0,20    "quase nenhum"
    pita   0,05 - 0,45    "poucos"
    tex    0,45 - 0,85    "mais da metade"
    magno  0,75 - 1,00    "quase sempre" — e é o piso de RESOLUBILIDADE

⚠️ **As faixas se sobrepõem de propósito.** Com 20 execuções o passo é 0,05; um
perfil de pontos exatos seria inalcançável, e um sem sobreposição obrigaria a
escada a ser íngreme em todos os tipos, quando ela só precisa ser **crescente**.

**A prova de que as duas régua discordam onde importa:** o `damas_sobreviver` de
21/09 foi o **único** dos sete dias que caiu na banda (média 0,80) — e foi o que
o dono mais reprovou. Pela escada ele erra os três degraus de uma vez. ⚠️ E a
escada que ele descreveu tem média **0,37**, que a banda antiga recusaria como
duríssima. ⛔ As duas não discordam na margem: discordam no meio.

⚠️ **A média não foi apagada** — continua calculada, gravada e impressa. O que
mudou é **quem decide**.

⚠️ **E a escada é INJETÁVEL pelo `Alvo`**, o que nasceu de um defeito de desenho
meu no mesmo dia: fixa no módulo, ela quebrou dois testes de encadeamento do job
que nada tinham a ver com calibração — eles injetavam uma banda `[0,00 - 1,00]`
para dizer *"aceite qualquer coisa"*, e a alavanca tinha sumido. ⛔ Critério que
não se consegue injetar é critério que não se consegue testar.

### 2. ✅ O job passa a rodar na máquina do dono

> *"hoje ele roda agendado no Railway. Mas eventualmente eu posso 'economizar'
> dinheiro e rodá-los na minha máquina. (...) eu deixo minha máquina ligada
> rodando os desafios dos próximos 14 dias, por exemplo."*

✅ **O job não precisou mudar para isso** — ele já é um processo que lê
`DATABASE_URL`, faz o trabalho e morre. Faltavam duas coisas:

- **`DESAFIO_DIAS_A_COBRIR`** (variável de ambiente), que estica a fila além dos
  7 dias padrão. ⛔ **Variável, e não argumento de linha de comando**, porque o
  `CMD` do `Dockerfile.job` é `["python", "-m", "job"]` e não passa argumento
  nenhum — um `sys.argv` daria duas formas de configurar a mesma coisa, e a do
  Railway ficaria sendo a que ninguém testa. ⚠️ Valor inválido **avisa e segue com
  o padrão**: um job que não roda por causa de um `"14 "` com espaço deixaria o
  dia descoberto, que é o único defeito deste job que a pessoa vê na tela.
- **`scripts/rodar_job_local.py`**, que escolhe o banco pelo nome e prepara o
  ambiente.

⛔ **E aqui não há o que travar: o job existe para GRAVAR.** Ao contrário dos
scripts de consulta, a defesa é outra — o ambiente é explícito (`des` por padrão)
e produção exige `--confirmo-escrita-em-producao`, uma flag longa e feia de
propósito: quem a digita não a digitou por engano, e ela fica no histórico do
shell para quem for investigar depois.

⚠️ **E mesmo no `prd` o estrago possível é pequeno, por desenho:** tudo o que o
job grava nasce `candidato` (RF-DES-012a), e nada vai ao ar sem a curadoria.

### 3. ✅ A fila se COMPACTA: o aprovado distante desce para o buraco perto (T049k)

> *"Se eu rejeitar o desafio de amanhã e depois de amanhã, nenhum outro desafio
> já aprovado passa a ocupar o 'buraco' que ficou. Seria interessante que os
> desafios aprovados preenchessem buracos das datas mais recentes mantendo a
> variabilidade, sem repetir desafios muito semelhantes em dias consecutivos."*

⚠️ **O job JÁ regenerava o buraco** — a execução de 16/09 gerou exatamente os dias
17 e 21, que eram os descartados. ⛔ **Mas ele acorda uma vez por dia.** Uma
reprovação às dez da noite deixa o dia seguinte vazio, com um aprovado parado em
D+5 que resolveria agora.

⚠️ **E compactar é mais barato que gerar:** um dia gerado custa minutos de Railway
(1.024 s num único `damas_sobreviver`, medido hoje); mover uma linha custa um
`UPDATE`.

As regras, todas em `job/compactar_fila.py`, que **não conhece banco**:

- ⛔ **só o `aprovado` desce** — um candidato pode ser reprovado amanhã, e
  adiantá-lo só adianta o problema;
- ⚠️ **dia com candidato não é buraco** — ele tem conteúdo esperando decisão;
- ⛔ **nunca move para a frente**, e ⛔ **nunca toca no passado** (desafio
  publicado é imutável, e reescrever a data de um dia vivido apagaria a história
  de quem o resolveu);
- ⚠️ **o doador é o mais DISTANTE**, e não o vizinho: as duas escolhas preenchem o
  buraco, e a diferença é **onde fica o buraco novo**. Puxando do fim da fila ele
  sobra no dia menos urgente que existe;
- ⚠️ **"semelhante" é o mesmo TIPO**, não o mesmo jogo: com dois jogos no ar,
  proibir jogos iguais em dias consecutivos tornaria quase toda compactação
  impossível;
- ⚠️ **a vizinhança é recalculada a cada movimento** — sem isso, duas mudanças na
  mesma execução poderiam encostar dois `damas_coroar`.

⛔ **E ela roda ANTES de ler os dias publicados.** A ordem é o ponto: a compactação
muda quais dias estão cobertos, e ler antes faria o job gerar para um dia que ele
mesmo acabou de preencher.

⚠️ **`dh_encerramento` anda junto com `dt_dia`**, e esquecê-lo seria o defeito
silencioso perfeito: um desafio movido de D+5 para D+1 que mantivesse o
encerramento de D+5 ficaria aberto por cinco dias, e nada na tela denunciaria.

### ⚠️ O defeito que o fake de SQL escondia

A consulta nova da fila trouxe uma segunda ocorrência de `co_tipo_desafio`, e um
teste que preparava esse trecho no dublê de sessão passou a **responder a
pergunta errada** — o job estourou com `KeyError: 'dt_dia'`. ⛔ Casar por trecho
curto é ambíguo, e a correção foi tornar o trecho inequívoco
(`SELECT t.co_tipo_desafio`, com o alias). ⚠️ Fica o aviso para quem acrescentar
consulta: **trecho genérico no dublê é uma armadilha que só dispara meses
depois**.

### ⏳ A quarta decisão virou tarefa

A bancada de desafios no painel (montar a posição à mão, simular e aprovar na
hora) foi registrada como **T092**, explicitamente para **depois do frontend**.
⚠️ Ela é o único juiz que mede a coisa certa — a régua mede cumprimento
**acidental**, e o dono lê o enunciado.

## 2026-09-16 (noite) — ✅ O painel ganha a FRASE e o BOTÃO de gerar (T040b/T040c)

Duas respostas do dono ao lançador de linha de comando que entregamos de tarde.

### 1. ⛔ *"eu não vou conseguir memorizar"*

> *"O comando `.venv\Scripts\python scripts\rodar_job_local.py --dias 14` eu não
> vou conseguir memorizar. Ele precisava estar dentro do painel de curadoria."*

⚠️ **Ele está certo, e o motivo é o próprio desenho do painel.** A ferramenta
existe para ele *"abrir uma vez por dia"* e decidir; um passo que exige decorar um
caminho de venv e um nome de script não é um passo da ferramenta, é um imposto
sobre usá-la.

⛔ **Mas o botão não pode existir em produção.** O painel é servido pela API, e um
botão que dispara vinte minutos de CPU dentro do processo que atende o aplicativo
é um risco que não se corre por conveniência — o job foi feito para ser um
container próprio, que sobe, trabalha e morre, justamente para não disputar
recurso com quem está jogando.

A trava é `PAINEL_PODE_GERAR`, e ela vale **nos dois lugares**: o botão não é
desenhado e a rota recusa. ⚠️ Esconder o botão sem fechar a rota é segurança de
fachada.

⚠️ **E ela desliga com `0`**, e não liga só por existir: uma variável que liga por
estar presente é uma armadilha — alguém a define como `0` para desligar e obtém o
contrário.

**Thread, e não `asyncio.create_task`:** o job é trabalho de CPU com `asyncio.run`
próprio lá dentro, e uma corrotina no mesmo laço travaria o servidor por vinte
minutos sem atender mais ninguém. ⚠️ A rota volta na hora, e a página passa a
mostrar o estado — o painel não tem JavaScript (decisão de `pagina.py`), então o
dono recarrega quando quiser. Para uma tarefa de vinte minutos isso basta, e
mantém a propriedade de que *"o que está na tela é o que está no banco"*.

⛔ **Uma execução de cada vez.** Duas escreveriam nos mesmos dias, e a segunda
perderia tudo no `un001_dia` **depois** de gastar os minutos caros — custo pago,
resultado zero.

⚠️ **E abrir o painel local também era um comando para decorar**, então entrou
`painel-local.cmd`: um duplo-clique sobe a API em `127.0.0.1:8099`, liga a
variável e abre o navegador já autenticado.

### 2. ✅ A FRASE do desafio, como a pessoa a lê

> *"Eu gostaria de ver no painel de curadoria também a frase completa de cada
> desafio, como o usuário irá lê-la no App, em pt-br apenas."*

Até hoje o card dizia:

    objetivo  desafioObjetivoPaciencia {'lances': 3, 'variante': 'pequeno', ...}

⚠️ **E o dono precisou PERGUNTAR o que aquilo queria dizer**, no meio de uma
sessão. ⛔ O pedido é maior do que parece: **a frase é parte do desafio**. Uma
chegada perfeita com enunciado ambíguo é um desafio ruim, e a curadoria não tinha
como ver isso — foi assim que a `damas_sobreviver` ganhou o teto de perdas no
enunciado, em 15/09: alguém leu a frase montada e viu que faltava.

**De onde vem o texto.** A fonte da verdade é `app_pt.arb`, ⛔ **mas o painel roda
dentro da imagem da API**, onde o repositório do aplicativo não existe — ler o
`.arb` em runtime funcionaria na máquina do dono e falharia em produção, que é o
pior modo de falhar que há. ✅ Então há uma cópia,
`contratos/frases_objetivo_pt.json`, gerada por `scripts/gerar_frases_objetivo.py`
e travada por um teste que compara e **falha** quando divergem. ⚠️ É o mesmo
padrão do contrato da CNN e dos vetores: o projeto já resolveu isto duas vezes.

**O formato é ICU, e ele não é decorativo.**

    '{damas, plural, =1{Coroe 1 dama} other{Coroe {damas} damas}} em até ...'

O plural existe porque *"Coroe 1 damas"* é errado em português. ⛔ Renderizar com
`str.format()` imprimiria as chaves na tela, e a frase deixaria de ser *"a frase
como o usuário a lê"* — que é a única coisa que ela precisa ser. ⚠️ O renderizador
cobre `{var}` e `{var, plural, ...}` com recursão de um nível, e **levanta** diante
do que não conhece em vez de imprimir lixo.

⚠️ **Contar chaves, e não procurar o próximo `}`**: os ramos do plural contêm
`{damas}` dentro, então o primeiro `}` quase nunca é o certo.

### ✅ A feature se pagou no primeiro uso

Ao renderizar as onze frases apareceu **`cedendo no maximo`** — sem acento, em
`app_pt.arb` **e** em `app_es.arb`, numa chave **já publicada**. ⚠️ Ninguém tinha
lido aquela frase montada antes; no `.arb` ela é um `{ganhar, plural, =1{...}}`
que o olho atravessa. Corrigido nos dois (o `en` não tinha o problema).

⚠️ **E só na linha do VALOR:** as `description` deste projeto são escritas sem
acento de propósito, e um `sed` no arquivo inteiro teria mudado as duas.

### ⚠️ O caractere que quase entrou

Ao escrever `execucao_do_job.py` digitei `_travа` com um **`а` cirílico**
(`а`). ⛔ Python 3 aceita letras Unicode em identificadores, então isso
compila, roda e é **invisível** em qualquer revisão. Pegou-se comparando o
conjunto de caracteres do arquivo contra as letras do português — e fica a
varredura como hábito para arquivo novo.

### ✅ E o job local é o MESMO que sobe para o Railway

Pergunta do dono, e a resposta é sim, com prova: `rodar_job_local.py` e o botão do
painel chamam `job.__main__.principal()`, exatamente o que
`CMD ["python", "-m", "job"]` executa na imagem. ⚠️ **E o runtime de inferência
confere:** `conferir_runtime_inferencia.py --runtime litert` roda no venv local
com **desvio 0,000000000** em 12 vetores contra a referência do TensorFlow — que
é o mesmo portão que o `Dockerfile.job` executa na construção da imagem.


## 2026-09-18 — `GET /v1/desafios/meu-mes`: a rota que a tela do histórico pediu

**Contexto.** Ao escrever a T072 no aplicativo (a trava de spoiler), a segunda
metade da tarefa — a fatia **Histórico** da aba — esbarrou em **falta de fonte**.
Ela mostra o calendário do mês e o total resolvido (RF-DES-067), e ⛔ não havia de
onde tirá-los: o contador de tentativas do aplicativo guarda **um** dia, o
corrente, **de propósito**; o cache só tem hoje e os próximos; e ⛔ nenhuma das
rotas de `/v1/desafios` (hoje · próximos · `{id}` · resolução · dica · impedido ·
quadro · replay) servia os dias resolvidos.

**Decisão.** Rota nova, **aditiva e sem migração**:
`GET /v1/desafios/meu-mes`, em `api/desafios/mes.py`, servindo o mês corrente -
os dias publicados **até hoje**, o que houve em cada um para aquela pessoa, e o
total resolvido. O contrato está em
`arena-sagaz-frontend/specs/009-desafio-do-dia/contracts/resumo-do-mes.md`.

**Alternativa considerada e recusada:** guardar o histórico **no aparelho**. ⛔ Ela
contradiz RF-DES-114 (o histórico fica *indefinidamente*), e o sintoma seria o
pior possível - quem joga há três meses trocaria de aparelho e veria um mês vazio,
com o calendário afirmando que nunca jogou.

**Quatro detalhes que são decisão, e ⛔ não implementação:**

1. ⚠️ **A rota é declarada ANTES de `/{id_desafio}`.** O FastAPI casa a
   **primeira** que serve: com o caminho genérico na frente, `meu-mes` seria lido
   como `UUID` e responderia **422** - um erro de validação onde existe uma rota
   válida. Há um teste que compara os índices das duas.
2. ⚠️ **A resolução é filtrada no `ON`, e ⛔ não no `WHERE`.** No `WHERE`, o
   `LEFT JOIN` vira um `JOIN` disfarçado e descarta justamente os dias **sem**
   resolução dela - o calendário ficaria só com os dias bons, **sem erro nenhum**.
   Um teste parte o SQL no `WHERE` e exige que `r.id_usuario` ⛔ não apareça
   depois.
3. ⛔ **Nada de amanhã** (RF-DES-009): a fila tem dias futuros publicados **nesta
   mesma tabela**, e o corte superior é **hoje**.
4. ⚠️ **Exige conta**, e ⛔ não tem versão pública: o histórico é pessoal. O
   convidado joga e vê o quadro (RF-DES-080), mas o que ele resolveu vive no
   aparelho até o login migrar o lote (RF-DES-083).

⚠️ **E o zero aparece aqui**, ao contrário do quadro: RF-DES-064 proíbe o zero
onde o número conta sobre o **tamanho da base**; aqui ele é sobre a própria
pessoa, e a tela o traduz em convite.

---

## 2026-09-18 — O replay passa a dizer **onde o objetivo caiu** e se está truncado

**Contexto.** Ao escrever a **T073** no aplicativo (o Raio-X), a rota de replay
(`GET /v1/desafios/{id}/replay/{sujeito}`, da T044) mostrou **três buracos** -
e um deles ⛔ não era ausência, era **afirmação falsa**:

1. ⛔ **`truncado` era `False` escrito à mão.** A resposta **afirmava** que a
   partida veio inteira sem ter como saber. RF-DES-039 diz o contrário: o teto de
   log corta o começo das partidas longas, e *"o replay mostra o que coube,
   dizendo honestamente que está truncado"*.
2. ⛔ **⛔ Nenhum campo dizia ONDE o objetivo caiu**, embora
   `tb003_resolucao.nu_lance_cumpre_desafio` guarde o número desde a `0019`
   (RF-DES-213/214). Sem ele, o lance que **explica** a resolução seria
   indistinguível dos outros na barra do replay.
3. ⛔ **⛔ Nenhum campo dizia o tamanho da partida inteira** - só os lances
   servidos.

**Decisão.** Os três campos passam a ser servidos, **sem coluna nova e sem
migração**: `nu_lance_objetivo`, `nu_primeiro_lance` e `nu_lances`, com
`truncado` **derivado**. O contrato está em
`arena-sagaz-frontend/specs/009-desafio-do-dia/contracts/raio-x.md`.

⚠️ **O truncamento sai da NUMERAÇÃO.** O teto corta o **começo**, e a numeração
⛔ não se refaz - o primeiro lance guardado carrega o `nu_ordem` original. Então
`nu_primeiro_lance > 1` **é** o truncamento, e o último `nu_ordem` é o tamanho da
partida inteira.

**Alternativa considerada e recusada:** uma coluna `ic_truncado` em
`tb001_partida`. ⛔ Ela seria uma **segunda fonte para o mesmo fato**, e as duas
discordariam **em silêncio** no dia em que uma fosse gravada errada - o defeito
que este projeto mais paga. O log é append-only desde a `0006`; ele já sabe.

**Dois detalhes que são decisão:**

1. ⚠️ **`nu_lances` é a partida INTEIRA, ⛔ não quantos lances vieram.** Com o
   começo cortado os dois números são diferentes, e é o primeiro que a barra
   precisa para dizer *"lance 19 de 24"*. Dizer *"19 de 11"* seria um número
   impossível na tela.
2. ⚠️ **O gabarito ⛔ não tem `nu_lance_objetivo`**, e vem `null`. A solução de
   referência **é** o caminho até o objetivo: o último lance dela é o que cumpre,
   por definição - e uma estrela desenhada sempre no fim diria como **fato** o que
   é tautologia.

🔒 **O `ORDER BY nu_ordem` do SQL de lances virou cadeado**, porque agora as
**pontas** da lista decidem: sem ele, uma lista embaralhada daria *"lance 3 de 7"*
numa partida de 24, ⛔ sem erro nenhum.

---

## 2026-09-18 — O replay do Raio-X vira AUTO-CONTIDO (T074a)

**Contexto.** Ao montar o **player** de replay no aplicativo (T074), a resposta
de `GET /v1/desafios/{id}/replay/{sujeito}` mostrou não ter o suficiente para um
lance virar tabuleiro. `"18-22"` não desenha nada sozinho: é preciso saber **qual
jogo** é, **por qual regulamento** um lance se lê (um lance legal na casa é ilegal
na brasileira) e **de que posição** aquela peça partiu.

**E nada disso estava ao alcance de quem abre o Raio-X.** Ele tem três portas, e
só uma tinha o desafio em mãos:

| a porta | tinha o desafio? |
|---|---|
| o botão "meu raio-x" da tela de resultado | sim |
| uma linha do **quadro do dia** | ⛔ não - o quadro nunca teve o desafio |
| o **histórico**, num dia que já passou | ⛔ não - o aplicativo nem guarda aquele dia |

A modalidade chegava **por parâmetro da tela**: a pílula do regulamento aparecia
numa porta e sumia nas outras duas, sem nada denunciar. Era um defeito já em
campo desde a T073, e só apareceu ao escrever o player.

**Decisão.** A resposta passa a servir, nos **dois** ramos (quem jogou e o
gabarito): `jogo`, `modalidade`, `formato_posicao` e `tabuleiro`/`posicao`. E
cada lance passa a trazer `co_fen_antes`. Mudança **aditiva, sem coluna nova e
sem migração**.

**Três detalhes que são decisão:**

1. ⛔ **O gabarito viajava SEM JOGO.** Uma lista de lances que ninguém sabia
   desenhar - nem qual tabuleiro montar, nem por qual regulamento ler um lance. A
   ausência não aparecia porque não havia player: a lista crua nunca chegou a ser
   um tabuleiro.
2. ⚠️ **`jogo` sai do DESAFIO, e não da partida**, embora `partida.vw001_partida`
   também o tenha. São a mesma coisa, e duas fontes para um fato só discordam em
   silêncio: no dia em que discordassem, a tela desenharia o tabuleiro de um jogo
   com os lances de outro. E o gabarito não tem partida nenhuma para consultar.
3. ⚠️ **A posição inicial vem na MESMA forma do desafio publicado** -
   `formato_posicao` mais `tabuleiro`/`posicao`, excludentes. Uma forma reduzida
   só para esta rota obrigaria o aplicativo a ter um **segundo** leitor de posição
   inicial. Em vez disso, o `if` de formato virou **função** (`posicao_publicada`),
   porque agora há dois leitores.

**`co_fen_antes`: o que torna o replay truncado possível.** RF-DES-039: o teto de
log corta o **começo** da partida. Sem a posição por lance, não há de onde
reproduzir o primeiro lance guardado - a posição inicial do desafio é a do lance
1, e o filme começa no 14. ⛔ **Vem `NULL` no Pontinhos**, e isso não é falta: lá
a posição **é** a sequência de traços, e uma "FEN do Pontinhos" seria um formato
inventado para caber neste campo.

**Alternativa considerada e recusada:** deixar a modalidade como parâmetro da
tela e servir só a posição. ⛔ Ela mantém o defeito de origem - duas das três
portas continuariam sem ter o que passar -, e cria duas fontes para o mesmo fato
no dia em que a terceira porta passasse uma modalidade diferente da gravada.

🔒 **O dublê do teste passou a carregar os quatro campos do desafio**, lendo por
chave e não por `.get`: uma coluna esquecida no `SELECT` estoura no teste, em vez
de virar um `None` silencioso na tela.

---

## 2026-09-18 - O solucionador das damas joga a PARTIDA, e o desafio pede o OBJETIVO

**Contexto.** A medição das cinco candidatas do `damas_coroar` reprovou as duas
de X=2 (0 de 3 dias na escada, com o pior erro do relatório: 0,17 em 03/10, com
Pita 0,00 e Tex 0,00). O dono levantou a hipótese: *"será que o personagem, após
coroar a primeira dama, prefere jogar com a primeira dama coroada ao invés de
tentar coroar a segunda?"*

**O que a leitura do código confirmou.** `job/gerador.py` tem
`SOLUCIONADOR_POR_TIPO` com **uma** entrada, `pontinhos_cadeia_longa`. Sem
entrada, quem resolve joga com `motor.escolher_lance(..., SAGAZ, ...)`, tanto na
régua (`job/regua.py`) quanto na pescaria (`scripts/cacar_moldes_damas.py`).
⛔ **O objetivo do desafio não entra na escolha do lance** - e o comentário de
`resolve_varios_alvos` já dizia isso em voz alta, como explicação de uma
economia: *"a fita de lances é idêntica quer se procure uma coroação ou duas"*.

⚠️ **Isso reinterpreta a lição de 16/09/2026.** Registrou-se então que "escassez
e facilidade eram a mesma coisa" no X=2, porque os únicos moldes que comportavam
duas coroações eram os de tabuleiro vazio (material 7,3). A causa era outra: é só
no tabuleiro vazio que **vencer e coroar são a mesma jogada**. Não era o jogo, era
o objetivo da busca - o mesmo tipo de erro que o teto de 12 causou no acervo.

**Decisão: medir antes de mexer, e com controle.** Entra
`scripts/medir_perseguir_vs_vencer.py`, que compara modos de solucionador de
forma **pareada** (mesma posição, mesma modalidade, mesmo adversário, mesmo
orçamento; muda só a cabeça de quem resolve).

⛔ **E TODO SOLUCIONADOR PASSA POR UM CONTROLE.** A primeira versão do script
mediu "5 de 163" e parecia refutar a hipótese do dono - até o controle mostrar
que aquele mesmo solucionador coroava **uma** dama em apenas 51 das 163 posições
em que o Sagaz coroava nas 163. ⚠️ A nota era lexicográfica, com material em
último, então qualquer avanço valia mais que a peça que ele custava: o
solucionador entregava material, a partida acabava, e nada coroava. **Um teste
cujo controle desaba não mede o que foi perguntado** - ele mede a incompetência
do instrumento, e teria encerrado a investigação com um número que parecia
resposta. A coluna `X=1` do relatório existe para essa pergunta.

**Alternativas consideradas.**

1. **Publicar o X=2 assim mesmo**, já que o dono reabriu o tipo. ⛔ Recusada:
   `NENHUMA VARIANTE ENTRA SEM SER MEDIDA`, e medida com o solucionador errado
   não é medida - é a lição que `gerador.py:1355` já registra ao exigir que a
   régua use o mesmo solucionador da geração.
2. **Ligar um solucionador sem nível**, como o do Pontinhos. ⛔ Recusada: o mapa
   é **por tipo**, e X=1 e X=2 são o mesmo `damas_coroar`. O solucionador do
   Pontinhos joga igual para Cacau e para Magno (limitação declarada em
   `regua.py`), então ligá-lo mataria a escada do X=1, **que hoje funciona**
   (Cacau 0,10 · Magno 1,00). Se um solucionador entrar nas damas, ele precisa
   enxergar mais longe conforme o nível.

⏳ **Pendente, e é o que decide:** rodar o script. Se um modo aprovado no
controle achar muito mais moldes de X=2 que o `sagaz`, a pescaria do
`damas_coroar` inteiro precisa ser refeita com ele - o acervo dos 307 foi
filtrado por uma busca que jogava para vencer.

---

## 2026-09-18 (2) - O `damas_coroar` publica duas variantes, e o X=2 fica medido e fora

**O que entrou.** `{damas:1, lances:8}` com piso 12 e `{damas:1, lances:10}` com
piso 16. **O que saiu:** `{damas:1, lances:6}`, piso 9.

⛔ **A de seis lances media um DIA VAZIO** - `dias [3, 0, 3]`: num dos três dias o
job não produziu candidato nenhum. Não é "desafio mais fácil", é um buraco na fila
que a pessoa vê na tela. ⚠️ O dono havia aprovado `p >= 6` para X=1 em 17/09, e a
medição mostrou que o **6 exato** não sobrevive: com piso de 9 meios-lances, uma
janela de 11 quase não deixa espaço.

| X | p | piso | faixa | dia mais fraco | pior erro de escada |
|---|---|---|---|---|---|
| 1 | 6 | 9 | 9..11 | 0 de 3 ⛔ | um dia vazio |
| 1 | 8 | 12 | 12..15 | 3 de 3 ✅ | 0,03 |
| 1 | 10 | 16 | 16..19 | 2 de 3 ⚠️ | 0,05 |
| 2 | 10 | 12 | 12..19 | 0 de 3 ⛔ | 0,17 |
| 2 | 10 | 9 | 9..19 | 0 de 3 ⛔ | 0,17 |

⚠️ **As duas de X=2 mediram idêntico** - mesma solução (17,8), mesmos dias, mesmas
escadas. Piso 9 e piso 12 com `p=10` são a mesma variante; o odômetro pegou os
mesmos moldes. A escolha entre elas nunca existiu.

⚠️ **O erro residual de 0,02 a 0,05 aparece nas CINCO candidatas**, com o Magno
parando em 0,70 onde a escada pede 0,75. Um desvio que não distingue variante
nenhuma é sinal da **régua**, não delas - quem responde é a remedição geral das
damas, ainda pendente.

**A hipótese do dono, e por que ela não salvou o X=2.** Ele perguntou se o X=2 não
estaria morrendo porque o personagem, depois de coroar a primeira dama, prefere
jogar com ela a buscar a segunda. ✅ **O mecanismo existe** (ver a entrada
anterior de hoje), e o solucionador que persegue a coroação acha o **dobro** de
moldes de duas damas - 6 contra 3 em 300 posições, com 5 posições que o Sagaz não
acha. ⛔ **Mas são 6 em 300**, e a diferença de três casos ainda cabe no acaso;
extrapolado, o acervo iria de 37 para talvez 70, contra 307 do X=1.

**Decisão do dono (18/09):** publicar as duas de X=1 agora e **repescar o X=2 com
o solucionador defensivo** antes de decidir sobre ele.

**O que isso criou.** `motores/damas/perseguir_coroacao.py` - o solucionador, com
a assinatura de `SOLUCIONADOR_POR_TIPO` para que ligá-lo um dia seja uma linha - e
a opção `--perseguir` em `scripts/pescar_moldes_de_partidas.py`. ⚠️ **O medidor
importa o mesmo módulo**, em vez de manter uma cópia da heurística: duas cópias
divergiriam no dia em que uma fosse ajustada, e o número medido deixaria de
descrever o que a pescaria faz.

⛔ **E ele NÃO está ligado em `SOLUCIONADOR_POR_TIPO`, de propósito.** O mapa é por
**tipo**, e X=1 e X=2 são o mesmo `damas_coroar`; um solucionador sem nível joga
igual para Cacau e para Magno, então ligá-lo mataria a escada do X=1, **que hoje
funciona** (Cacau 0,10 · Magno 1,00). Se a repescagem render, a mudança necessária
é estrutural: solucionador escolhido por **variante**, e com nível.

**Alternativa considerada e recusada:** pescar com o solucionador novo e gerar com
o Sagaz. ⛔ Os moldes achados assim seriam recusados pelo gerador todo dia, com o
log dizendo apenas *"sem candidato"* - `gerador.py` exige que a régua use o mesmo
solucionador da geração, e a pescaria é a terceira ponta da mesma regra.

---

## 2026-09-18 (3) - A repescagem do X=2 encerra o assunto, e revela um `max` que estava certo por acidente

**O número.** A pescaria com `--perseguir` varreu as mesmas 4.881 posições:

```
peneira perseguindo o objetivo:  96 posições com solução
   5L:5  7L:3  9L:3  11L:12  13L:15  15L:18  17L:15  19L:25
medidas:  40  ->  16 viraram molde (taxa de 40%)

extrapolando a taxa aos pisos que não chegaram à medição:
   piso  9:  88 elegíveis  ->  ~35 moldes
   piso 12:  73 elegíveis  ->  ~29 moldes
contra os 37 que o SAGAZ já achava, com teto 26.
```

⛔ **Perseguir o objetivo não ampliou o acervo de duas damas.** A medição pareada
já apontava isso (6 contra 3 em 300 posições); a pescaria completa confirmou no
tamanho real. ⚠️ O critério de ~40 moldes foi escrito **antes** de o número sair,
e nenhum caminho o alcança.

**O X=2 está encerrado** - aposentado em 16/09, reaberto em 17/09, medido em 18/09,
e a única hipótese que o explicaria testada duas vezes. Reabri-lo pede um fato
novo, não uma ideia nova.

### ⛔ O defeito que a repescagem expôs: `max` onde devia ser `min`

`scripts/pescar_moldes_de_partidas.py` lia o piso do editorial com **`max`** sobre
as variantes do tipo. ⚠️ **Enquanto o `damas_coroar` teve uma variante só, `max` e
`min` sobre a mesma lista deram o mesmo número** - a função estava certa por
acidente, e nenhum teste podia distingui-la da errada.

Ele quebrou **no mesmo dia** em que o tipo passou a ter duas variantes (pisos 12 e
16): a pescaria seguinte mandou **56 posições elegíveis** para fora da medição, e
nenhuma delas era curta demais para o acervo. ⛔ Um molde serve ao acervo se
**alguma** variante puder publicá-lo; cortar pelo maior piso joga fora o que a
variante de piso menor usaria.

⚠️ **E o sintoma não acusa a causa:** as posições descartadas aparecem no log como
*"abaixo do piso"*, que é exatamente o que o script diz quando o corte está certo.
A única pista era alguém reparar num número grande demais de descartes.

**Os dois cadeados** (`tests/unitarios/test_piso_de_meios_lances.py`): um trava o
`min`; o outro trava a **condição que torna o primeiro observável** - que o
`damas_coroar` tenha variantes com pisos diferentes -, e falha avisando disso em
vez de virar um cadeado verde e cego no dia em que o tipo voltar a ter um piso só.

---

## 2026-09-22 — O primeiro envio direcionado: a notificação de reações (T079)

**Contexto.** Até aqui **todo** push do servidor saía por **tópico** do FCM, e isso
estava escrito como vantagem em `api/notificacoes/servico.py`: *"não precisamos
guardar tokens de dispositivo no banco"*. A notificação de reações do Desafio do Dia
(RF-DES-074) rompe isso por necessidade - ela traz o número **de uma pessoa**, e
tópico entrega a todos os inscritos.

**Decisão.** Push **por token**, lido de `conta.tb005_dispositivo_notificacao`, num
**quarto serviço** do Railway com cron de hora em hora.

### O serviço reusa a imagem da API, e não a do job

| serviço | arquivo de config | imagem | cadência |
|---|---|---|---|
| API | `railway.json` | `Dockerfile` | de pé |
| job do desafio | `railway.job.json` | `Dockerfile.job` | `0 6 * * *` |
| **notificações** | **`railway.notificacoes.json`** | **`Dockerfile`** (a da API) | **`0 * * * *`** |

⛔ **A imagem do job não serve**, e o motivo está escrito nela mesma:
`requirements_job.txt` diz em voz alta que `firebase-admin` **não entra** porque
*"quem autentica pessoa é a API. O job não vê ninguém."* Pôr a lib lá contrariaria a
única razão pela qual aquela lista é curta - e ela carrega 19,8 MB de `.tflite` e o
runtime de inferência, dos quais este disparo não usa uma linha.

✅ A imagem da API já tem `firebase-admin` (verifica token desde a US2), o SQLAlchemy
e o código de `api/`. O que muda é o **comando de partida**: `python -m
api.notificacoes.disparo_de_reacoes` em vez do `uvicorn`.

⛔ **E não é uma rota administrativa:** o Railway não tem cron de HTTP, só cron de
processo - alguém teria de chamar a rota de hora em hora. Além disso, um laço que
fala com o FCM dezenas de vezes não cabe num tempo de resposta.

⛔ **E o arquivo é DOCUMENTAÇÃO, não configuração** - a lição que a T049d pagou em
16/09/2026: o Config-as-code do Railway foi **descontinuado** (*"services that have
never used Config as Code cannot opt in"*, e os arquivos existentes param em
2026-12-01). O serviço novo será configurado **na UI**, e o arquivo existe para dizer,
versionado, o que tem de estar lá - com um teste comparando-o ao módulo que ele
nomeia.

⚠️ **O passo que não dá erro quando é esquecido existe agora DUAS vezes:** sem o
*Custom Start Command* na UI, o serviço sobe o `uvicorn` do `CMD` da imagem - uma
**terceira API**, verde e inútil, e nenhuma notificação sai. Está no
`checklist-producao.md`, ao lado do irmão do job, e com a mesma conclusão: ⛔ **confira
pelo estado** (a linha na `tb008`), e nunca pela tela de configuração.

### *"Ontem"* é do calendário de quem lê — e isso não é `hoje_utc - 1`

O desafio é do dia **UTC** (RF-DES-007), então a conta ingênua parece equivalente.
⛔ **Ela não é:**

> Em **UTC+13**, o meio-dia local de 23/09 acontece às **23:00 UTC de 22/09**.
> `hoje_utc - 1` daria **21/09** — um desafio de anteontem para ela —, e o de 22/09,
> que ela acabou de jogar, **nunca seria notificado**.

O dia alvo é o **dia local menos um**, por offset. Naquele fuso isso dá o dia UTC
**corrente**, e está certo: lá o desafio de 22/09 começou às 13:00 locais.

⚠️ **Nada nesse defeito daria erro:** a notificação sairia, no horário certo, com o
número de outro dia. É a mesma classe de falha silenciosa que o `dt_dia_local` da
`0021` já tinha coberto para a chama.

### Uma por desafio: o `UNIQUE`, e a ordem entre reservar e enviar

`desafio_dia.tb008_notificacao_reacao` (migração **0026**) guarda o **fato** de a
notificação ter saído, com `UNIQUE (id_resolucao)`. Como a resolução já é única por
(desafio, pessoa), uma linha por resolução **é** uma notificação por desafio.

⛔ **Não serve contar reações.** *"Notifiquei quando eram 3, agora são 5"* renderia
uma notificação nova a cada pessoa que reagisse — exatamente o que RF-DES-074b
proíbe.

⚠️ **A reserva é confirmada ANTES do envio**, e isso é uma troca explícita:

| ordem | o que se perde |
|---|---|
| reservar → enviar (**escolhida**) | FCM fora do ar naquela hora = a pessoa perde a notificação daquele dia |
| enviar → reservar | processo que morre no meio = **duas** notificações |

*"Uma por desafio"* é requisito escrito; *"chega sempre"* não é.

⚠️ **Mas quando nenhum aparelho aceita, a reserva é desfeita** — e aqui a faxina de
tokens deixou de ser manual: o token que responde `UNREGISTERED` ou
`SENDER_ID_MISMATCH` sai da `tb005` no mesmo instante. Era o que o cabeçalho de
`scripts/faxina_tokens_fcm.py` chamava de *"o certo quando fizermos envio
direcionado"*. O script continua servindo para varrer a tabela **inteira**; a faxina
automática só toca em quem recebeu reação ontem.

⛔ **`InvalidArgumentError` não é token morto**, e a distinção tem caso próprio: ela
também aparece quando o **payload** está errado, e apagar o token nesse caso
destruiria a base de tokens por um defeito nosso — um por hora, sem que nada
denunciasse.

### O texto é texto, e não nomeia o tipo de reação

RF-DES-074 escreve *"3 pessoas aplaudiram"* como exemplo. A frase entregue diz
**"reagiram"**: *"aplaudiram"* é o verbo das palmas, e dizê-lo quando as três reações
foram 🔥 seria falso. Conjugar por tipo pediria 5 tipos × 3 idiomas ×
singular/plural, com reação nova no banco caindo num vazio.

⚠️ **E nenhum emoticon carrega significado** — a lição da T078, agora num lugar onde
ela é ainda mais direta: o leitor de tela lê o título e o corpo da notificação
exatamente como estão, e emoticon em voz alta sai com o nome técnico do sistema.

⚠️ **O idioma é do APARELHO** (`co_idioma` da `tb005`), não da conta; idioma que não
publicamos cai no **inglês**, o mesmo fallback do aplicativo.

### O `data` leva o assunto, e não a rota

O aplicativo navega por `data['rota']`, e o aplicativo em campo fica congelado no
aparelho: uma rota que a versão instalada não registrou cai na tela de erro do
`go_router`. O servidor manda `tipo: reacao_desafio` e `id_desafio`; quem tem as
telas escolhe a tela (T079b). Sem o lado do aplicativo, o toque abre o aplicativo
normalmente — e nada quebra.

> **Atualização 22/09/2026 (T079b feita):** o aplicativo traduz o assunto em
> `/desafio/quadro/<id>` e pergunta ao roteador se conhece a rota antes de navegar;
> a rota só é registrada na T083. A linha *"Reações ao seu desafio"* entrou na tela
> de notificações, e um teste do app lê `TIPO_DO_PUSH` e `CATEGORIA_REACOES` deste
> repositório e compara. **Nada mudou no servidor.**

### ⚠️ `token=` e não `fid=`, apesar do aviso do SDK

O `firebase-admin` **7.x** avisa que `Message.token` está depreciado *"em favor de
`fid`"*. ⛔ **Trocar seria erro de identidade, não modernização:** `co_token_fcm` é o
**registration token** (`FirebaseMessaging.getToken()` no app), e `fid` é o
**Firebase Installation ID** — que o aplicativo nem reporta. A imagem instala a
**6.9.0**, presa em `requirements_api.txt`, onde o campo não é depreciado; o aviso
aparece só no venv da máquina, que tem a 7.5.0. Se um dia a imagem subir para a 7.x e
o campo sair, a mudança é dos **dois lados**.

### ⛔ O sétimo cadeado cego: a varredura que lia um arquivo só

`test_modelos_desafio.test_toda_TB_declarada_e_criada_pela_migracao` lia **apenas a
`0019`**. A versão irmã, das VIEWs, já varria a pasta desde 11/09 — e o comentário
dela explicava por quê. A das tabelas ficou atrás, e a primeira tabela criada fora
daquele arquivo (`tb008`) foi acusada de não existir.

⚠️ **Aqui o defeito falhou para o lado bom** (vermelho falso, e não verde cego), mas
o sentido inverso é o perigoso: uma constante `TB_` com o nome errado passaria calada
se a migração que cria a tabela certa não fosse a lida. A varredura agora é da pasta,
com um caso que exige que ela enxergue tabela criada **fora** da `0019`.

### A prova por mutação: 50 mutações, e o que as 8 sobreviventes ensinaram

**51 casos novos** em `tests/unitarios/test_notificacao_de_reacao.py`, e **nenhuma
sobrevivente** na segunda rodada. As da primeira valeram a corrida:

1. ⛔ **Um comentário meu estava ERRADO, e a mutação o desmentiu.** Eu havia escrito
   em `grupos_por_dia_alvo` que *"com a hora alvo em 12h os offsets da janela caem
   todos no mesmo dia local"*. **O mundo tem 26 horas de fusos:** às 23:00 UTC,
   UTC+13 está ao meio-dia de 23/09 e UTC-11 ao meio-dia de 22/09 — **na mesma
   janela, em dias diferentes**. Trocar o offset pelo `0` no cálculo do dia deixava a
   suíte verde. ⚠️ É a armadilha do **comentário quase certo que encerra a
   investigação**: escrito com confiança, ele desencoraja justamente o caso que
   faltava.
2. ⛔ **"As duas frases são diferentes" não é "cada uma é a sua".** O caso do singular
   comparava `uma != varias`; com uma pessoa jogada no plural, *"1 pessoas
   reagiram"* e *"2 pessoas reagiram"* continuam diferentes. Cada frase passou a ser
   comparada com a **sua**.
3. ⛔ **O repositório real não era alcançado por caso nenhum.** O duplo do serviço
   implementa a própria reserva, então `return True` no lugar de
   `bool(resultado.rowcount)` deixava a suíte **inteira** verde — e o defeito seria o
   pior possível: toda execução acharia que reservou, e duas rodadas mandariam a
   mesma notificação duas vezes, com as duas dizendo sucesso no log. Entraram quatro
   casos com uma `SessaoFalsa` que anota SQL e parâmetros. É a outra ponta da lição
   de `memory/fonte-falsa-nao-tem-rota`: **o duplo não prova o código que ele
   substitui.**
4. **O vizinho de UMA hora é o que mede a largura da janela.** Os casos conferiam
   offsets a 3h e 6h do meio-dia, e a tolerância aberta de 30 para 90 minutos
   sobrevivia. Entrou UTC-2, que está a uma hora.
5. **Cinto só se prova com o valor que ele existe para pegar.** `data=dados` sem
   `str(v)` passava porque todo caso já mandava strings.
6. ⛔ **O cadeado do `data-model.md` não lê conteúdo de `CHECK` nem corpo de VIEW** —
   por isso `ck001_pessoa >= 0` e um `SELECT *` na `vw008` sobreviveram. ⚠️ E o caso
   do `SELECT *` só funciona lendo o SQL **sem comentários**: pelo texto cru do
   arquivo, ele reprovava por causa do **próprio comentário** que explica por que não
   se usa `SELECT *`.

⚠️ **Quatro dos casos cobrem o enviador real** — a montagem da mensagem do FCM e a
conversão das exceções —, porque o duplo nunca monta requisição nenhuma: é a lição
das quatro mutações da T078 que sobreviveram exatamente por isso.

## 2026-09-22 (2) — A credencial do Firebase é conferida ANTES do banco (T079, adendo)

**Contexto.** Ao detalhar o passo a passo do quarto serviço no guia de produção da
spec 009, a frase *"sem `FIREBASE_CREDENTIALS` o processo sai com `2`"* não resistiu
à leitura do código. A credencial só era lida dentro do enviador, e o enviador só
roda **depois** de a reserva da `tb008` estar confirmada (de propósito: é o que
impede dois avisos). A exceção virava falha daquela pessoa, e o resultado de um erro
de **configuração** era o pior possível:

| hora | sem a conferência | com a conferência |
|---|---|---|
| com gente a avisar | cada pessoa **perdia o aviso do dia** (reserva gasta, nada enviado), saída **1** | saída **2**, nenhuma reserva |
| vazia (a mais comum) | saída **0** — o serviço mal configurado parecia saudável | saída **2** desde a primeira hora |

**Decisão.** `disparo_de_reacoes.conferir_credencial_do_firebase()` chama
`garantir_app_firebase()` antes de abrir a sessão, e troca a mensagem da API
(*"Verificação de identidade indisponível"*, escrita para um 401 que não vaza infra)
por uma que nomeia a variável. Credencial colada pela metade falha ali do mesmo
jeito, porque `garantir_app_firebase` lê o JSON.

**Alternativa descartada.** Desfazer a reserva em qualquer exceção do envio. Isso
mexeria na decisão central da T079 (FCM fora do ar = a pessoa perde o dia; o
contrário arrisca **dois** avisos), e ela continua certa para falha do FCM. O defeito
não era a ordem reservar → enviar; era um erro de configuração chegar até ela.

**Prova.** Três casos novos (sem credencial: saída 2 e banco **nem aberto**; a
mensagem nomeia a variável; e o controle — com credencial, o disparo segue até o
banco). Três mutações (tirar a chamada; conferência que recusa sempre; mensagem sem
o nome da variável), as três mortas. Suíte: 1976 passam.

---

## 2026-09-22 (3) — O merge do convidado no desafio já existia: é a fila do aparelho depois do login (T079a)

**Contexto.** A T079a previa um `api/desafios/migrar_lote_convidado.py` para passar à
conta as resoluções feitas como convidado. Ao ler o caminho real, o módulo não tinha
o que fazer: a rota da resolução **exige conta** desde a T043, então o convidado ⛔
não envia nada enquanto é convidado. O que ele resolve espera na `sync_outbox` do
aparelho, junto com a partida de desafio, e sobe depois do login, com o token da conta
nova. É o caminho pelo qual as partidas comuns do convidado migram desde a spec 006.

**Decisão.** Nenhum código novo de produção, e nenhuma tabela de lote:

- o dono é sempre o `id_usuario` **do token** (partida e resolução);
- "uma vez só" já é a chave natural `(id_desafio_dia, id_usuario)` de `tb003_resolucao`,
  o `id_partida UNIQUE` da tentativa e o `co_evento` da partida;
- o `LoteConvidado` continua levando o que só ele leva (chama e conquistas, pelo
  `/merge-convidado`, idempotente pelo `co_lote_migracao`);
- ⚠️ `origem.lote` do envio da resolução é **aceito e não lido**. Ler o dono do corpo
  daria a quem monta o corpo o poder de escolher em nome de quem a resolução entra.

**Alternativa descartada.** Deixar o convidado enviar a resolução com `origem.lote` e
guardá-la numa tabela do lote até o login. Seria uma segunda fonte da verdade para a
mesma resolução, com dono provisório, e a rota perderia a garantia de que tudo o que
ela grava tem conta. E seria preciso decidir o que fazer com o lote de quem nunca entra.

**Prova.** `scripts/conferir_merge_convidado_t079a.py` roda a API em memória contra o
`des`, **dentro de uma transação desfeita no fim**. As sessões das rotas nascem com
`join_transaction_mode="create_savepoint"`, e o `commit` delas só fecha um savepoint.
Uma conexão nova confere depois que nada ficou. O script refaz o login do convidado
(a conta nasce, uma resolução chega antes da partida e recebe 409, o merge do lote,
partidas de dias passados, as resoluções, e tudo de novo) e confere contagens, resumo
do mês, quadro público de cada dia e a regra da primeira resolução. **5 mutações,
5 mortas.**

⚠️ **E ele achou outra coisa, que não é desta tarefa.** Nove dos treze dias publicados
no `des` (15 a 27/09) têm um desafio com `lances_do_jogador` em `fracao` **sobre
`lances_da_solucao`**. O denominador não é medida da partida e não está no catálogo.
Por isso ninguém consegue resolver esses desafios: o servidor recusa a chave
(`feito_desconhecido`) ou a falta dela (`medida_invalida`), e o aplicativo não
calcula `Q`. O defeito vem do editorial do job desde a T049c. Nenhum portão o pegou,
porque o T050 manda só as medidas de sessão e `co_sobre` não tem FK. Registrado como
**T049t**, com a recomendação ao dono: `faixa` com piso = lances da solução, a mesma
forma da régua de tempo. Enquanto isso, o script pula esses dias, **dizendo quais**,
e mediu a migração com 3 dias em vez de 5.

## 2026-09-22 (4) — O XP do desafio chega à conta, e o desafio conta para a chama (T082)

**Contexto.** A T082 (economia de XP, bloco de código publicado) era descrita como
tarefa só do aplicativo. Ao ler o caminho real, **o servidor não creditava nada**: a
rota da resolução gravava `tb003_resolucao.nu_xp` e as parcelas de `tb004_xp_desafio`,
e nenhuma linha somava em `progressao.tb001_progressao_usuario.nu_xp_total`, que é o
que o ranking ordena. O consolo de 10 (RF-DES-041) e a linha de `ajuste` do teto de
30/dia (RF-DES-181) existiam na dimensão `tb901_tipo_xp_desafio` e **nunca eram
gravados**. E `recalcular_chama` só lia partidas que pontuam: a partida de desafio tem
`ic_pontua = FALSE`, então quem só resolvia o desafio num dia perdia a chama (cenário
4 da US8, RF-DES-048).

A reconciliação por `GREATEST` do aplicativo **não servia de caminho**: ela é o
fallback anti-perda, e com dois aparelhos um `GREATEST` que chega depois de uma
partida do outro aparelho engole o XP do desafio. Evento se credita como evento.

**Decisão.**

- **O envio credita** (`api/desafios/credito_do_dia.py`, puro): cada evento do dia
  põe na conta `min(valor, 30 − já creditado no dia)`. "Já creditado" é o `nu_xp` da
  resolução mais as linhas de consolo e de ajuste do dia (`SQL_CREDITADO_NO_DIA`, pelas
  VIEWs). A conta fecha em 30 **em qualquer ordem de chegada**: 10 + 20 ou 27 + 3.
- **A primeira falha do dia grava o consolo** (+10, ancorado na tentativa). ⚠️ A guarda
  é "já há consolo hoje?", e não "a tentativa é nova?": `gravar_tentativa` devolve
  `escreveu=True` também quando o reenvio atualiza uma tentativa não resolvida. O valor
  é a constante da regra, e ⛔ nunca a `pontuacao` do corpo.
- **O corte vira linha de `ajuste`**, negativa e sem âncora (é do dia). O `nu_xp` da
  resolução ⛔ nunca é cortado: é o que o quadro ordena (RF-DES-155).
- **O crédito soma** em `nu_xp_total` (`INSERT ... ON CONFLICT DO UPDATE`, como o
  ingestor de partidas), e o `INSERT` cria a linha de quem nunca pontuou numa partida.
  O reenvio ⛔ credita de novo.
- **A chama** passa a ler `(ic_pontua AND concluida) OR co_modo = 'desafio'`, em
  qualquer status: a tentativa que parou no objetivo fica `em_andamento`, a que saiu
  pela seta fica `abandonada`, e as duas foram uma visita de verdade. `nu_dias_jogados`
  sai da mesma lista, então passa a contar os dias de desafio também.
- ⚠️ **O Raio-X continua mostrando a resolução**, e ⛔ o dia: `SQL_EXTRATO` filtra por
  `id_resolucao`, e o consolo e o ajuste não têm essa âncora. A conta do dia inteiro é
  mostrada pelo aplicativo, na tela de resultado.

**Alternativas descartadas.** (1) Creditar só no aparelho e deixar o `GREATEST` subir:
perde XP com dois aparelhos, como descrito acima. (2) Ancorar o ajuste na resolução,
para o Raio-X o mostrar: com o consolo ancorado em outra tentativa, o Raio-X mostraria
"27 − 7 = 20" sem o +10, e a conta pareceria punição. (3) Recusar um dia que já passou
do teto: a função roda dentro da rota do envio, e recusar faria o outbox tentar de
novo até desistir, por um defeito que não é da pessoa. Ela credita zero.

**Prova.** 14 funções de teste novas em `tests/unitarios/test_envio_de_resolucao.py`
(19 casos coletados, 6 deles da tabela parametrizada da regra pura) e o cadeado do
`OR` em `test_desafio_impedido.py`.
`scripts/conferir_credito_do_dia_t082.py` roda a API contra o `des`, em transação
desfeita, numa conta que ⛔ joga partida comum nenhuma: 0 → 10 → 10 (segunda falha)
→ 30 (resolução com ajuste de −7), reenvio sem mudança, ordem inversa 27 + 3, e a
chama com 2 dias jogados e zero partidas que pontuam. **Controle:** sem o `nu_xp` na
soma do dia, a ordem inversa pagou 27 + 10; sem o `OR`, a chama deu zero dias. As
duas mutações reprovaram o script.

## 2026-09-24 — `qt_usos_poder` passa a contar a DICA (T085i, frontend)

**Contexto.** A coluna nasceu na `0017` para o "voltar jogada" das damas, e é o
filtro da reputação *"ninguém derrotou o Magno"* (vitórias com
`qt_usos_poder = 0`, índice parcial `ix_partida_sem_poder`). Na análise dos
poderes de 24/09/2026 apareceram dois buracos, os dois no **app**: o Pontinhos
⛔ mandava o número (as 6 partidas do dono contra o Magno no `des` subiram com
zero, uma com 8 jogadas canceladas), e a dica ⛔ contava em jogo nenhum.

**Decisão do dono** (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8x.3):
**a dica conta como uso de poder.** A coluna passa a significar "quantos poderes
a pessoa usou nesta partida" - voltar jogada + dicas -, nas damas e no Pontinhos.

**O que mudou aqui: nada de código.** O ingestor já grava o que chega
(`_inteiro_nao_negativo`) e o `DO UPDATE` da leva que completa já sobrescreve com
`EXCLUDED.qt_usos_poder`. ⚠️ É por esse `DO UPDATE` que o app manda o número em
**toda** leva, inclusive a do fim: uma leva sem o campo gravaria zero por cima do
que a primeira gravou.

**Alternativa considerada:** uma coluna separada para a dica (`qt_dicas`).
Descartada pelo mesmo motivo que descartou o `ic_com_poder` na `0017`: duas
colunas para o mesmo fato viram duas verdades, e a pergunta da reputação é uma só
("usou algum poder?"). Quem quiser o detalhe por poder tem as dicas do desafio em
`desafio_dia` e os cancelamentos em `tb002_jogada.co_poder`.

⚠️ **O histórico do `des` fica como está**: as partidas antigas do Pontinhos com
poder continuam com zero. O `prd` ⛔ foi afetado - os poderes do Pontinhos ainda
⛔ saíram em versão publicada.

## 2026-09-24 (2) — O retrato da resolução (`js_feito`, a `0027`) e a rota "o meu dia" (T085za)

**Contexto.** O cartão de quem resolveu diz o FEITO da pessoa (*"4 caixas em 2
turnos"*). Esses números moravam **só no celular**, numa chave sem dono: a conta
que entrasse no mesmo aparelho via o dia da anterior, e o outro aparelho da mesma
pessoa não via nada. O servidor recebia as medidas (o `feitos` do envio), mas
gravava em `tb004_xp_desafio` só as que PESAM no desafio; os turnos gastos nem
subiam. O dono: *"Eu não gosto destes dados que ficam sendo salvos apenas
localmente no celular [...] É preciso isolar isso tudo muito bem."*

**Decisão do dono** (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8z item 13,
*"Está ótima a proposta toda"*):

1. **`desafio_dia.tb003_resolucao.js_feito JSONB`** (migração `0027`, por `ALTER`,
   no fim da tabela - a regra de 10/09 proíbe editar a `0019`): `{"medidas": {...},
   "janela_gasta": n}`, montado **pelo servidor** a partir do próprio envio
   (`api/desafios/retrato.py`) - todas as medidas de tabuleiro, menos as três de
   sessão e `desafio_concluido`. O envio ganha só `janela_gasta` (opcional: o app
   anterior não o manda, e recusar faria o outbox descartar a resolução).
2. **`GET /v1/desafios/{id}/meu-dia`** (`api/desafios/meu_dia.py`), com conta:
   tentativas fechadas, dicas, e a primeira resolução com o retrato.
3. **O manifesto `contratos/medidas_do_feito.json`** (gerado no app): o que cada
   frase de feito lê. O job o exige em `gravacao.montar_linha`
   (`job/medidas_do_feito.py`) - tipo novo sem frase declarada ⛔ é gravado.

**Alternativas consideradas.** (a) Linhas de XP zero na `tb004` para as medidas
que ⛔ pesam, mais uma coluna `nu_janela_gasta` - fiel à §8b (feito relacional),
mas o Raio-X passaria a listar medidas que hoje não mostra, e medida nova seria
linha de catálogo; o dono preferiu o JSON. (b) O app mandar o retrato pronto -
seria a segunda cópia das medidas que o `feitos` já traz, e as duas poderiam
discordar.

⚠️ **Duas armadilhas achadas no caminho:**

- **A dica cria a linha da tentativa DURANTE a partida** (`registrar_dica`, com
  `nu_tempo_ms = 0`). Se a pessoa larga a partida, a linha fica - e a partida
  largada ⛔ entra no `1/n` (§8q). Por isso a contagem do "meu dia" tira a linha
  que só a dica criou, e o "resolveu na N-ª" vem da parcela `tentativas` do
  extrato (o `n` que o app mandou), e ⛔ de `nu_sequencia`.
- **Os cadeados de migração só liam `CREATE TABLE`.** A `0027` chega por `ALTER
  TABLE ... ADD COLUMN`, e o cadeado do `data-model.md` e o conferidor do banco
  ficariam VERDES sem vê-la. `tests/unitarios/leitura_de_migracao.py` ganhou
  `colunas_acrescentadas`/`acrescentar_colunas`, e os dois passaram a usar
  `tabelas_das_migracoes()` (a consolidação, uma só).

⛔ **A migração vem ANTES do push** (o push é o deploy): a API nova grava
`js_feito` e lê a `vw003_resolucao` com ela.

## 2026-09-25 — A partida deixada ABERTA tem replay até o objetivo (T085f)

**Contexto.** O replay (`GET /v1/desafios/{id}/replay/{sujeito}`,
`servico_quadro.replay`) recusava com 404 `partida_em_andamento` a partida de
desafio que ainda estava `em_andamento` (RF-DES-187/SC-024). Depois da T085c (a
poda do aparelho), esse caso só sobra quando o aplicativo é fechado à força no
meio da partida - e a pessoa lia *"o replay aparece quando ela fechar"* por até
7 dias, até o job de expiração (T046) agir.

**Decisão do dono** (23/09/2026, `arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8w.1): quem cumpriu e deixou a partida sem terminar vê o replay **até o
objetivo** e o XP, ⛔ sem aviso. O servidor deixa de olhar `co_status`: serve os
lances que subiram (a leva do objetivo, RF-DES-213) e o extrato, com a **mesma
forma** da partida fechada. `co_status` saiu do `SQL_PARTIDA_DO_SUJEITO`, porque
só existia para a recusa.

**Alternativas consideradas.** (a) Um campo `partida_aberta` na resposta, para a
tela avisar - recusado pelo dono ("sem aviso"), e o que subiu termina na estrela,
então ⛔ falta a parte que decidiu o desafio. (b) Manter o 404 até o job fechar a
partida - era o comportamento anterior, e escondia por dias um replay que já
existe.

⚠️ **O que continua valendo do RF-DES-187:** a garantia da **geração** (o jogo
tem fim alcançável) e as três saídas de `em_andamento` (fim natural, sair da
tela, job de 7 dias) - `test_partida_de_desafio_fechada.py` e
`scripts/conferir_desafio_no_banco.py` seguem cobrando. Só o replay deixou de
exigir o fim.

⚠️ **Aplicativo antigo em campo:** a resposta tem a forma de sempre, então ele
desenha o replay; o texto de "partida ainda não encerrada" que ele tem compilado
deixa de aparecer. O aplicativo novo removeu as duas chaves
(`desafioRaioXPartidaAberta` e `...Corpo`).

## 2026-09-25 (2) — Três campos aditivos: o dia passado e "Quem reagiu" (T085zc)

**Contexto.** O dono redesenhou no Claude Design as telas de um dia passado (o
card do histórico, o "Ver quadro" e a "Solução oficial", que passaram a dizer
**de que dia** e **de que desafio** se trata) e pediu um lugar para ver **quem**
reagiu à própria resolução - o quadro só servia quantas reações cada linha tinha.
E pediu que o toque na notificação de reações abrisse o Raio-X da própria
resolução (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zc).

**Decisão.** Três campos **aditivos**, ⛔ nenhuma mudança de banco (as VIEWs já
tinham tudo):

1. `GET /v1/desafios/meu-mes` - cada dia traz `personagem` e `objetivo`
   (`{chave, valores}`, a forma do desafio publicado). Sem isso, cada card do
   histórico buscaria o próprio desafio: uma chamada por dia do mês, só para
   escrever a frase.
2. `GET /v1/desafios/{id}/replay/eu` - traz `quem_reagiu`, da reação mais recente
   para a mais antiga. ⛔ **Só no sujeito `eu`**, e o campo ⛔ viaja nos outros. Quem
   reagiu com o perfil escondido vem `{oculto: true, tipo}` (a regra de público é a
   MESMA `CLAUSULA_APARECE_EM_PUBLICO` do quadro, calculada sobre quem reagiu, ⛔
   como filtro - a lista tem de bater com a contagem da pilha). `id` e `posicao` só
   de quem tem linha no quadro daquele dia; a posição sai da **mesma chave de
   ordem** do quadro (`_chave_da_ordem`, extraída) e da mesma escada de mascotes
   (`_mascotes`, extraído). ⚠️ **Lista vazia quando a dona se escondeu do quadro**:
   a barra VOCÊ já vem sem pilha nesse caso (RF-DES-077).
3. O desafio publicado (`/hoje`, `/proximos`, `/{id}`) traz `dia` (o `dt_dia` do
   vínculo): o toque na notificação abre o Raio-X de um dia passado com o card do
   dia, e o app só tem o `id_desafio`. ⛔ Deduzir a data de `encerra_em` no app o
   amarraria a `encerramento_do_dia`, que é regra do job.

**Alternativas consideradas.** (a) Uma rota própria `GET /{id}/reacoes` - recusada:
a lista só aparece no Raio-X do "Você", que já é uma resposta, e uma segunda chamada
na mesma tela seria mais um lugar para a trava de spoiler divergir. (b) Filtrar quem
reagiu escondido - a lista discordaria da pilha do quadro, que conta a reação dele.
(c) Buscar o desafio por id em cada card do histórico - N chamadas por mês.

⚠️ **Aplicativo antigo em campo** ignora os três campos. Contratos:
`contracts/resumo-do-mes.md` §5, `contracts/raio-x.md` §7,
`contracts/desafio-publicado.md`. Testes: `test_resumo_do_mes.py`,
`test_quadro_do_dia.py` (6 mutações do serviço, todas pegas),
`test_rotas_desafio_publicado.py`.

## 2026-09-25 (3) — Um pool que fecha não fecha os processos das threads dele

**Contexto.** No mesmo dia em que a régua passou a medir as 60 execuções de um
candidato de damas em 8 threads (e ganhou 2,8× com isso), o dono gerou os 7 dias
da fila pelo painel de curadoria. Deu certo: 7 desafios aprovados no `des`, das
22:04 às 22:17, ~13 minutos no total, contra os ~15 minutos **por dia** de antes.

Doze minutos depois de a geração terminar, a máquina dele tinha:

```
motores: 81  ·  memoria: 5416 MB  ·  CPU somada: 2091.8s
depois de 15s: 81 motores  ·  CPU somada: 2091.8s  ·  variacao: 0s
```

**81 processos do motor Dart vivos, 5,4 GB de RAM, zero de CPU** — todos parados,
todos filhos do uvicorn do painel.

**O defeito.** `jogador_dart.jogador_compartilhado()` abre **um motor por thread**,
e isso está certo: a fronteira com o motor é um `stdin`/`stdout` de linha única, e
duas threads no mesmo processo receberiam as respostas trocadas, sem erro nenhum.
O que faltava era o fim.

Um `with ThreadPoolExecutor(...)` cria threads **novas** a cada bloco. Quando o
bloco fecha, as threads morrem — e o `threading.local()` delas é coletado sem
fechar `subprocess` nenhum. Pior: a lista que guardava os motores para o `atexit`
continuava apontando para eles, então nem coletados eram. Sete dias × ~1,4
candidatos × 8 threads ≈ 81, que é exatamente o que apareceu.

⚠️ **Por que ninguém tinha visto:** `rodar_job_local.py` é processo **curto**, e o
`atexit` fechava tudo ao sair. O painel fica no ar por horas, e ali o vazamento é
cumulativo — cada geração soma outros 8 por candidato.

**Decisão.** A limpeza é de um módulo **genérico**, `motores/nucleo/recursos_por_thread.py`,
e ⛔ não de uma lista dentro do `jogador_dart`. Dois motivos:

1. **Quem sabe que um pool terminou é a régua** — e ela mede qualquer jogo, então
   ⛔ não pode importar o motor de damas. O registro é estrutural (`Protocol` com
   `encerrar()`), e a régua fecha o que não conhece. No dia em que o Pontinhos
   tiver processo por thread, ele se anota ali e a régua não muda.
2. **A defesa principal não depende de ninguém lembrar de chamar.** Quem abre um
   motor novo varre os mortos **antes** (`jogador_compartilhado` chama
   `liberar_de_threads_mortas()`), então o pico fica no número de threads
   **vivas**, e não no total histórico. A chamada explícita da régua é o que zera
   entre candidatos; a varredura na abertura é o que impede o acúmulo mesmo em
   quem nunca ouviu falar dela.

⛔ **O critério é `Thread.is_alive()`, e guarda-se o objeto `Thread`, não o
`ident`.** O sistema **reaproveita** identificadores de thread: um recurso órfão
passaria por vivo porque outra thread nasceu com o mesmo número.

⛔ **Nunca se fecha o recurso de uma thread viva** — nem o de quem pediu a
limpeza. Fechar o motor de quem está no meio de uma busca daria resposta
truncada, e sem erro nenhum.

**Alternativas consideradas.**

| alternativa | por que não |
|---|---|
| um `ThreadPoolExecutor` só, vivo pelo processo inteiro | resolve o acúmulo, mas mantém 8 motores presos para sempre no painel, e muda o desenho da régua por um motivo que é de limpeza |
| submeter, ao fim do pool, uma tarefa de "feche o seu" por worker | ⛔ não é determinístico: uma thread pode pegar duas dessas tarefas e outra nenhuma |
| a régua importar `jogador_dart` e fechar os motores | inverte o acoplamento — a régua mede Pontinhos também |
| `weakref.finalize` no motor | o objeto não fica inalcançável: a lista do `atexit` o segura, e foi justamente isso que vazou |

**Cadeados, os dois conferidos MORDENDO** (não só passando):

- `tests/unitarios/test_recursos_por_thread.py` — 6 casos: thread morta fecha ·
  thread **viva** não é tocada · a própria thread que limpa não é tocada · o
  recurso fechado **sai** da lista (fechar duas vezes é lista que não encolhe) ·
  uma falha ao fechar não derruba a limpeza nem deixa o recurso pendurado · dez
  pools de quatro threads não fazem a lista crescer.
- `tests/unitarios/test_regua_e_alvo.py::test_a_regua_paralela_FECHA_os_motores_das_threads` —
  com um duplo por thread, no desenho exato do `jogador_compartilhado`. Trocar a
  limpeza por `fechados = 0` reprova.
- `tests/unitarios/test_jogador_dart.py::test_o_motor_de_uma_thread_MORTA_e_enterrado_ao_abrir_o_seguinte` —
  com motores **de verdade**, porque o que se mede é o processo filho sobrevivendo
  à thread. Ele confere primeiro que o órfão está no ar (senão o caso não mediria
  nada) e depois que a segunda thread o enterrou. Tirar a varredura da abertura
  reprova.

## 2026-09-26 — Rota que escreve CONFIRMA: as reações e o dia impedido ⛔ ficavam (T085ze)

**Contexto.** O dono relatou: *"as reações não estão ficando salvas"* - a reação
aparecia ao lado do nome e sumia ao reabrir o Quadro. O banco `des` tinha **zero**
linhas em `desafio_dia.tb006_reacao`.

**Causa.** `obter_sessao` (`api/nucleo/banco.py`) entrega uma sessão que **⛔
confirma sozinha**: ao fechar, ela desfaz o que ⛔ foi confirmado. As rotas que
escrevem chamam `commit` (a do envio pelo `repo.confirmar()` do serviço; conta,
ranking e sincronização na rota). O `ServicoReacao` ⛔ chamava - e a resposta
enganava, porque a contagem nova era lida DENTRO da mesma transação: a tela recebia
*"fogo: 1"* de uma gravação que sumia em seguida.

**A varredura dos irmãos** (todo módulo de `api/` com `INSERT`/`UPDATE`/`DELETE`
contra quem chama `commit`) achou um segundo: `POST /v1/desafios/impedido` - o dia em
que o desafio ⛔ coube na versão, que protege a chama (RF-DES-024). Respondia 204 e ⛔
gravava nada (`des`: zero linhas).

**Decisão.** `RepositorioReacao.confirmar()` chamado pelo serviço depois da escrita e
**antes** de montar a resposta (a contagem devolvida tem de ser a que o próximo
quadro lê); `RepositorioImpedido.confirmar()` chamado pela rota, inclusive na
repetição (`ON CONFLICT DO NOTHING`) - um `if` ali seria só mais um caminho.

**Alternativas.** Uma sessão que confirma sozinha ao fim da requisição - recusada:
mudaria a transação de TODA rota (a sincronização depende de ser atômica e confirmada
na rota), e o defeito era de duas rotas.

**Cadeados.** `test_reacoes_do_quadro.py` (a ordem `INSERT/DELETE → commit →
contagem` pela `linha_do_tempo` da sessão falsa, e nenhum `commit` quando uma guarda
recusa) e `test_desafio_impedido.py::test_a_rota_CONFIRMA_a_gravacao` (a rota
chamada de verdade, na primeira vez e na repetição). 5 mutações, 5 pegas.

## 2026-09-26 (2) — O "resolvi" do aplicativo abre a trava de spoiler, e o mês atende o convidado (T085ze)

**Contexto.** Relato do dono, resolvendo como **convidado**: o Quadro dizia
*"resolva o desafio"* (com o botão de jogar), e o Raio-X e a solução oficial ficavam
trancados. A trava de spoiler (RF-DES-076) decidia "quem resolveu" pelo banco, e a
resolução do convidado mora na fila do aparelho até o login (RF-DES-083). Quem tem
conta sofria o mesmo enquanto a fila ⛔ subia. O dono decidiu
(`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8ze): o convidado vê **tudo**, menos
aparecer no Quadro e reagir - e a trava continua valendo para ele.

**Decisão.**
- `GET .../quadro` e `GET .../replay/{sujeito}` aceitam `?resolvi=true`: o aplicativo
  declara que quem olha já resolveu, e `replays_liberados` abre com isso como abre
  com a resolução gravada. ⚠️ A declaração ⛔ põe linha no quadro: `minha_linha` e
  `eu` continuam saindo só do banco. Ausente, vale `False` - o aplicativo publicado
  antes ⛔ o manda e tem a trava de sempre.
- `GET /meu-mes` passa a `usuario_opcional`: sem conta, os dias vêm todos com
  `resolvido: false` (o `LEFT JOIN` com `id_usuario = NULL` ⛔ casa com nada), e o
  aplicativo marca os que o aparelho resolveu. O calendário (dia, jogo, enunciado) é
  o que o desafio publicou - ⛔ é dado de pessoa.

**Alternativa recusada: o passe do dia assinado.** O servidor devolveria um token
(HMAC com segredo no Railway) ao receber a resolução do convidado, e o token abriria
a trava. O dono perguntou por que ⛔ simplesmente confiar no que o aplicativo diz - e
a resposta é que o passe ⛔ protege mais: o servidor já aceita a palavra do aplicativo
sobre a resolução (RF-DES-032, *"vale o aplicativo"*), então quem forjasse o pedido
do passe o receberia igual. Só somaria um segredo e uma ida ao servidor.

**Cadeados.** `test_quadro_do_dia.py` (convidado que declara vê a solução; que ⛔
declara continua em 403; a conta com a fila por subir também vê; no quadro a
declaração abre a trava e ⛔ põe linha; as duas rotas repassam o parâmetro; ausente
vale `False`) e `test_resumo_do_mes.py` (a rota atende sem conta e pergunta por
ninguém; a dependência é a opcional). 7 mutações: 6 pegas, 1 equivalente (consultar
a própria linha com `id_usuario` nulo ⛔ acha nada, nem no banco).

## 2026-09-26 (3) — A resolução usa a MAIOR contagem de tentativas e dicas: a do app ou a do servidor (T085zf)

**Contexto.** Pergunta do dono: sair da conta, resolver como convidado e entrar de novo
serve para melhorar a nota? Com a resolução da conta já gravada, ⛔ (a chave natural
`(dia, pessoa)` guarda a primeira, e o reenvio credita zero). Sem ela, **servia**: a
`pontuacao` sai do app, com as tentativas e as dicas que o aparelho viu, e o convidado
começa o dia do zero no aparelho (a chave local tem dono, T085za). Três erros com a
conta e um acerto como convidado chegavam aqui como "de primeira e sem dica", e o
servidor, que tinha as três tentativas, só as gravava. Dois aparelhos sem rede dão o
mesmo efeito, com menos frequência.

**Decisão** (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zf). Ao gravar uma
resolução, `ServicoEnvio._sessao_que_vale` pergunta a `SQL_SESSAO_NO_SERVIDOR` e fica,
para cada contagem, com **a maior** entre o envio e o servidor:
- **tentativas**: as do dia com `dh_inicio` ≤ o desta (a hora do jogo, ⛔ a ordem de
  chegada - a falha jogada depois, subida antes, ⛔ foi antes), sem a linha que só a
  dica criou e nada fechou (tempo 0, ⛔ resolveu: é a partida largada, que o app ⛔
  conta no `1/n`);
- **dicas**: as do dia com `dh_consumo` ≤ `resolvido_em`, presas no teto de 2.

Contagem igual à do envio vale a `pontuacao` do envio, sem conta nenhuma. Maior,
`pontuacao_com_a_sessao_do_servidor` desconta da `qualidade` do app **só** as parcelas
de tentativas e de dica (a de tempo se anula; o mérito ⛔ é tocado), arredonda o meio
para cima como o `round()` do Dart e prende em 18..30. `nu_xp`, crédito e extrato
usam o resultado.

**Alternativas recusadas.**
- *Recalcular `Q` inteira no servidor*: faria qualquer divergência de normalização do
  mérito virar XP diferente - é o que D-05 proíbe. A exceção é só a contagem.
- *Usar `nu_sequencia`*: é a ordem de chegada, e conta a linha nascida da dica numa
  partida largada, que puniria quem jogou honesto.
- *Corrigir no app, no login*: o convidado ⛔ tem como saber, e o servidor é o único
  que vê todas as fontes (os dois aparelhos, a conta e o convidado).
- *Bloquear o convidado no aparelho onde a conta jogou*: o aparelho pode ter pessoas
  diferentes (§8ze.6).

**Cadeados.** 13 casos em `test_envio_de_resolucao.py` (contou mais → nota desce, nos
três sentidos; o extrato mostra a contagem que vale; contou menos → vale o envio;
igual ⛔ refaz arredondamento; a pergunta é sobre esta tentativa e até a resolução;
dicas acima do teto ficam no teto; o reenvio continua sem crédito; a conta pura: meio
para cima, o tempo se anula, a perda parte da contagem do app, piso de 18). 13
mutações, 13 pegas. ⚠️ O SQL ⛔ tem teste automatizado (os unitários usam repositório
falso): rodou no `des` com o texto exato da constante e bate com o extrato nas duas
resoluções que existem lá.

## 2026-09-26 (4) — A maratona do gerador fechou: o acervo que ela dá, e o piso que falta em três tipos

**Contexto.** A maratona (`scripts/maratona_do_gerador.py`) rodou de 18/09 a
26/09, com o computador desligado à noite e o processo retomado no dia seguinte.
As cinco etapas fecharam: `regua-damas-no-ar` (180 min), `regua-pontinhos-no-ar`
(34 min), `pescaria-sacrificio` (44 min), `pescaria-sobreviver` (274 min) e
`pescaria-capturar-multipla` (190 min). Cada pescaria varreu as mesmas **4.881**
posições de `fens_damas_prd_e_des.json`, com teto de 26 meios-lances — mais fundo
que o do editorial de propósito, para permitir escolher o `p` da frase depois sem
repescar.

⚠️ **A maratona atravessou a troca do motor.** Desde `7eb77b3aa` (25/09 18:38) o
`MotorDamas` delega ao Dart, que faz **288.001** nós por lance contra os ~24.576
do Python. Então `sacrificio` e `sobreviver` inteiros, mais a peneira e as 128
primeiras medições de `capturar_multipla`, foram medidos com o motor antigo.

⛔ **Isso NÃO contamina desafio publicado, e a razão é estrutural.** A pescaria é
um **filtro de candidatas**; o gabarito sai de `job/gerador.py:1122-1123`
(`gabarito_mod.montar(fita, ...)`), que joga a partida de novo, na geração, com o
motor do dia — e recusa na hora o que não atende o piso. O viés do motor antigo
afeta **qual FEN entra na lista**, nunca o conteúdo do desafio.

⚠️ **E o que ele afeta é só um motivo de descarte.** A peneira registra a causa, e
três das quatro não usam busca nenhuma: `partida_acabou`, `material_insuficiente`
e `objetivo_no_lance_1_em_*` (o código diz que essa pergunta "nao custa um no").
Só `nao_cumpriu_no_teto` vem da busca. No `sacrificio` isso é **~84 posições de
4.881 (1,7%)**; no `capturar_multipla`, 1.991 (41%); no `sobreviver`, 2.889 (59%).

⛔ **A direção do viés não é previsível, e por isso não se "corrige" no papel.** Em
`resolve_varios_alvos` (`scripts/cacar_moldes_damas.py:583`) o Sagaz joga **os dois
lados**, sem `perseguir` — um motor mais forte joga melhor o ataque **e** a defesa.
Com motor diferente a fita é outra partida, nem mais fácil nem mais difícil.

### O acervo que a maratona entrega

Molde utilizável é o critério do próprio script: solução em **3+ das 4
modalidades** (`MINIMO_DE_MODALIDADES`) e não trivial (`LANCE_MINIMO = 3`).

| tipo | moldes hoje em `tipos_de_desafio.py` | a maratona deu | com algum alvo ≥ 9 meios-lances |
|---|---|---|---|
| `damas_sacrificio` | 179 | **4.203** | 3.761 |
| `damas_capturar_multipla` | 87 | **706** | 251 |
| `damas_sobreviver` | 112 | **408** | 408 |

Por alvo, com a distribuição de distâncias (meios-lances):

- **`sacrificio`** — `capturar=2,entregar=1`: 4.203 moldes, de 3 a 23, com **44%
  abaixo de 9**. `capturar=3,entregar=1`: 3.666 (16% curtos). `capturar=3,entregar=2`:
  3.377 (9% curtos). ✅ O acervo mais rico e mais bem distribuído dos três.
- **`sobreviver`** — `entregar=1,lances=10`: 195 moldes, **todos em 19**.
  `entregar=2,lances=12`: 364, **todos em 23**. ⚠️ A distância é **constante por
  construção**: "sobreviver N lances" cai no meio-lance `2N-1` e em nenhum outro,
  então esta pescaria mede **se** a posição resiste, não quanto. O `p` da frase
  aqui é o parâmetro do alvo, não uma escolha do acervo.
  ⚠️ E os alvos pescados (`lances` 10 e 12) são **mais duros** que os publicados
  (`lances: 8`): como material só decresce numa partida de damas, quem resiste 10
  lances resiste 8 com o mesmo `entregar`. O acervo serve, com margem.
- **`capturar_multipla`** — `pecas=2`: 706 moldes (65% curtos). `pecas=3`: **55
  moldes, 53 deles curtos (96%)**, e 1.553 das 1.876 medidas não cumpriram em
  modalidade nenhuma.

### ⛔ O achado que pede decisão: o piso de 16/09 vale para UM tipo só

`MINIMO_DE_MEIOS_LANCES_PADRAO = 0` (`job/editorial.py:143`), e o único tipo que
declara piso é o `damas_coroar` (`nu_minimo_de_meios_lances=12`). `damas_sacrificio`,
`damas_capturar_multipla` e `damas_sobreviver` publicam **sem piso**.

⛔ **No `capturar_multipla` com `pecas=3` isso é quase certeza de desafio de dez
segundos:** com 96% do acervo abaixo de 9 meios-lances, o gerador tem 53 moldes
banais e 2 aproveitáveis para escolher. É exatamente o defeito que o dono cobrou
por semanas em 16/09 (*"3 meios lances e muito ruim. O usuario entra no App e em
10 segundos conclui o desafio"*), num tipo em que o remédio não foi aplicado.

⚠️ **No `sobreviver` o piso é inócuo** (tudo cai em 19 ou 23) e no `sacrificio`
um piso de 9 ainda deixa 3.761 moldes — folga de sobra. **A decisão fica com o
dono**; o dado está aqui para ela não ser chute.

### Alternativas consideradas

| alternativa | por que não |
|---|---|
| Repescar `sacrificio` e `sobreviver` com o motor Dart | ~8h15 de CPU para trocar o viés de um único motivo de descarte, que no `sacrificio` pesa 1,7%. O acervo de 4.203 já excede qualquer necessidade de publicação |
| Usar o motor Rust na pescaria | ⛔ Não existe ponte Python→Rust no backend, nem binário para Windows: `ia/jogos/jogo_damas/motor_rust/` só tem `build_android.ps1` e `build_ios.sh` |
| Cortar os moldes curtos do acervo em vez de pôr piso | É o que as duas "correções" de antes de 16/09 fizeram, e nenhuma impediu o gerador de escolher o mais curto que **sobrou** |

## 2026-09-26 (5) — A faixa de duração é do HUB, e o acervo do sacrifício foi trocado para ela caber

**Contexto.** Ao apresentar o resultado da maratona (entrada anterior), eu disse
que o piso de 9 meios-lances pedido em 16/09 *"só foi declarado no `damas_coroar`"*
como se o pedido fosse daquele tipo. ⛔ **O dono corrigiu:**

> *"Isso não é verdade eu falei no geral, em qualquer jogo ou modalidade. O que eu
> quis dizer é que os desafios devem ser longos o suficiente para prender
> minimamente o usuário no App. Entrar no App para ficar 10 segundos vai gastar
> mais tempo iniciando o App do que jogando em si. Também não pode ser tão longo
> quanto uma partida cheia."*

**Decisão.** A faixa é **5 a 10 lances do jogador** - nas damas, **9 a 20
meios-lances** -, e ela vive no **padrão** (`MINIMO_DE_MEIOS_LANCES_PADRAO = 9`,
`MAXIMO_DE_MEIOS_LANCES_PADRAO = 20`), não em cada tipo. ⛔ **É o padrão que faz um
tipo novo nascer dentro da regra**; enquanto ele era zero, cada tipo herdava a
ausência dela - foi assim que as três variantes do `damas_sacrificio` chegaram a
6,1 meios-lances sem nada acusar.

### ⛔ O Pontinhos fica fora, por decisão do dono

> *"deixe os Pontinhos da forma que está hoje. Lá os desafios estão sendo gerados
> de uma forma mais interessante. Não tenho visto tantos problemas lá. Como o
> tabuleiro ainda é pequeno os desafios não ficam extremamente longos e também não
> têm saído muito curtos."*

✅ **O tabuleiro pequeno faz o trabalho que o piso faria:** o 4x3 tem 31 lances ao
todo, então não cabe nem o desafio de dez segundos nem a partida cheia. As 17
publicações de Pontinhos declaram `SEM_PISO_NO_PONTINHOS` e
`MAXIMO_DE_HOJE_NO_PONTINHOS` (o 12 que elas já tinham) - ⚠️ **sem a segunda,
"deixar como está" teria mudado o Pontinhos em silêncio**, porque o teto padrão
subiu de 12 para 20 junto com o piso.

⚠️ **E duas razões técnicas dizem o mesmo.** Lá a conversão meio-lance → lance do
jogador **não é 2:1** (quem fecha caixa joga de novo), e duas variantes não
caberiam por aritmética: `pontinhos_nao_entregar` promete 4 lances (no máximo 7
meios-lances) e `pontinhos_paciencia` promete 3 (no máximo 5). O cadeado
`test_o_piso_nunca_passa_da_JANELA_DA_FRASE` já acusava as duas.

### ⛔ O acervo do `damas_sacrificio` foi trocado: 179 → 1.437 moldes

**Não é melhoria: é o que faz o piso funcionar.** O editorial registra a solução
medida das três variantes - **6,1 · 6,3 · 7,7** meios-lances -, todas **abaixo** do
piso. Com o piso ligado e o acervo velho, nenhuma das três geraria candidato, e o
log diria só *"sem candidato"*.

Os moldes novos saíram da maratona, com três condições e todas as três (1.543
aprovaram, e 106 saíram depois para o cadeado de colisão entre tipos - a mesma FEN
em dois tipos é repetição para quem joga, e o acervo mais novo é quem cede):

    solução em 3+ das 4 modalidades   (MINIMO_DE_MODALIDADES)
    distância de 9 a 20 meios-lances  (a faixa do dono)
    nas TRÊS variantes, e não em uma  ← esta cortou mais

⛔ **A terceira condição existe porque o acervo é da RECEITA, e não da variante.**
O gerador sorteia um molde e monta a variante do dia: um molde bom só para
`capturar=2` deixaria o dia de `capturar=3` descoberto. Por variante isolada havia
2.324, 2.911 e 2.889; **a interseção é 1.543**, e 1.437 sobreviveram ao cadeado de colisão; 1.092 resolvem nas quatro
modalidades. A ordem do acervo é por modalidades e depois pelo mais longo - o
critério 6 do dono (*"de preferência muitos lances"*).

### ✅ O que não precisou de nada

- **`damas_sobreviver`** - solução medida **15,0**, dentro da faixa. E não poderia
  ser outra: *"sobreviva N lances"* cumpre no meio-lance `2N-1` e em nenhum outro.
- **`damas_capturar_multipla` `{pecas: 3}`** - solução medida **13,8**, a mais longa
  do catálogo. ⚠️ **Eu havia proposto aposentar exatamente esta variante**, por ler
  a distribuição da pescaria (55 moldes, 96% curtos) como se fosse o acervo em
  produção. São populações diferentes: a pescaria varreu 4.881 FENs novas, e os 87
  moldes que esta variante usa foram caçados antes e medem 13,8 com o alvo dela.
  ⛔ A proposta estava errada e não foi aplicada.
- **`damas_coroar`** - pisos 12 e 16, mais restritos que 9, medidos em 18/09.

### ⏳ A única pendência, e ela é decisão de produto

✅ **DECIDIDA em 30/09/2026: o dono escolheu separar o acervo por variante.** O
que foi feito está na entrada 2026-09-30 (2); o texto abaixo é o registro da
pendência como ela estava.

**`damas_capturar_multipla` `{pecas: 2, lances: 8}` ficou fora da faixa**, com
`nu_minimo_de_meios_lances=0` escrito e o motivo ao lado. Os 87 moldes do tipo
foram caçados para o alvo antigo (`pecas: 2, lances: 4`) e anotam **4 a 7**
meios-lances - abaixo do piso. ⛔ E trocar o acervo resolveria esta e quebraria a
de três peças: na faixa, a maratona dá **237** moldes para `pecas=2` e **2** para
`pecas=3`. Um acervo só não serve as duas.

As três saídas, para quando o dono decidir:

| saída | o que custa |
|---|---|
| Aposentar a `{pecas: 2}` | Deixa a de três peças sozinha, e ela é `NO LIMITE` (1 candidato no dia mais fraco) - o contrapeso de ter duas variantes era justamente isso |
| Separar o acervo **por variante** (`moldes` sai da `Receita` e vai para a `Publicacao`) | Mudança de estrutura; resolve de vez e serve a todo tipo futuro com variantes de exigência diferente |
| Deixá-la fora da faixa, como está | Um desafio curto continua possível nos dias dela |

⚠️ **Nada disso está medido no gerador ainda.** Quem responde *"a variante ainda
gera candidato todo dia com o piso?"* é `scripts/medir_variantes_do_editorial.py`,
e é processo longo - comando para o dono.

---

## 2026-09-26 (6) — A semente de cada lance passa a ser A CONTA DO APLICATIVO

**Contexto.** Relato do dono, à noite: *"O lance 2, da CPU, do gabarito do
desafio atual está divergindo do que a CPU fez jogando contra mim na resolução de
hoje, mesmo nossos primeiros lances (meu e do gabarito) sendo idênticos. Você
disse que havia resolvido este problema ontem. O desafio atual foi gerado após
você ter dito que havia resolvido os problemas."*

Ele está certo nas duas coisas. O desafio (`449864e6`, *damas_sobreviver* anglo)
foi gerado em 25/09 às 22:08, e o último commit da correção de ontem é das 19:17.
⚠️ **Mas a causa é outra, e a correção de ontem foi condição para ela aparecer.**

**O que mudou de um relato para o outro: o adversário.** O de 25/09 era contra o
**Magno**; este é contra a **Pita**. O Magno é o único nível com `ruido = 0` e
`chance_de_errar = 0,0` — ⛔ o único que **não consulta o sorteador**. Cacau, Pita
e Tex consultam, e o Tex raramente, que é o pior caso: ele diverge de forma
**intermitente**.

**A causa.** O aplicativo deriva a semente de cada lance por Knuth
(`(mestra + ordem * 2654435761) & 0x7FFFFFFF`, em `SementeDaPartida.para`); o job
derivava por SHA-256. Com a semente publicada deste desafio (`697571591`):

| ordem | o aplicativo | o job |
|---|---|---|
| 1 | 1204523704 | 1960240702 |
| **2** | **1711475817** | **2857670330** |

O lance 1 é de quem resolve — por isso batia. O 2 é o primeiro da CPU.

⚠️ **E isso estava escrito como decisão** (RF-DES-211, no cabeçalho de
`job/semente.py`): *"não precisam ser iguais: o papel do job é calibrar, não
prever a partida de ninguém"*. ⛔ **A premissa era verdadeira e deixou de ser sem
que nada denunciasse.** Ela vale enquanto o servidor joga com outro motor — dois
sorteadores diferentes não dão a mesma sequência nem com a mesma semente, e
igualar o número não compraria nada. Em 25/09 o servidor passou a jogar com **o
motor do aparelho**, o sorteador virou o mesmo, e a semente virou a única peça
fora do lugar.

**Decisão 1 - `semente_do_lance` é copia da conta do aplicativo.** `sortear` (a
semente da *partida*) continua SHA-256, e pode: ela não tem par do outro lado -
quem nasce ali é o número **publicado**, que o aplicativo recebe pronto.

⚠️ **A faixa da semente do lance mudou**, de `[1, 2^32-1]` para `[0, 2^31-1]`, que
é o domínio do `Random`. **Zero é resposta legítima**, e há um caso no vetor que
cai exatamente nele, para que ninguém "conserte" a conta somando 1 como faz a
semente da partida (que tem `CHECK` no banco e por isso começa em 1).

**Decisão 2 - o cadeado é um ARQUIVO lido pelos dois lados.** Igualdade que só
existe em comentário volta a divergir. `contratos/vetores-verificacao-desafio.json`
subiu para a **versão 2**, com um bloco `sementes` de oito pares
`(semente, lance) -> esperado`, conferido em
`tests/unitarios/test_gabarito_e_semente.py` e em
`test/core/jogos/semente_da_partida_test.dart`. ✅ Visto **mordendo**: trocada a
constante de Knuth no aplicativo, o teste Dart reprovou nomeando o caso.

⛔ **É o elo que faltava na corrente de 25/09.** Aquela corrente prova que o
**código** é o mesmo nos dois lados (SHA-256 dos 16 arquivos do motor); ela não
olhava para os **argumentos** que esse código recebe. Semente é argumento.

**Alternativas rejeitadas.**

| alternativa | por que não |
|---|---|
| Fazer o aplicativo adotar o SHA-256 do job | O aplicativo está **em campo**. Uma versão nova mudaria o adversário de quem não atualizasse, e a promessa da semente publicada é justamente que todos enfrentem o mesmo |
| Publicar a semente já derivada, lance a lance | Guardar N números em vez de 1, e o replay divergiria ao perder-se um (é a razão de a derivação existir) |
| Deixar como está e aceitar que o gabarito é "só uma referência" | O Raio-X mostra a "Solução oficial" lance a lance ao lado da resolução da pessoa. Um gabarito que a CPU real não joga não é referência: é erro na tela |

**⚠️ Achado novo, NÃO consertado: o Pontinhos tem a camada anterior aberta.** A
correção vale para as damas. No Pontinhos o servidor ainda joga com
`motores/pontinhos/politica.py`, em **Python** — logo o sorteador é o Mersenne
Twister, e o do aparelho é o xorshift do Dart. ⛔ **Mesma semente, sequências
diferentes:** o gabarito do Pontinhos contra Cacau, Pita ou Tex continua não
seguível, ainda que a CNN seja a mesma (ela viaja no espelho). Não há conserto de
uma linha: ou o Pontinhos ganha um servidor de lances em Dart, como as damas, ou o
Python reimplementa o `Random` do Dart. **É decisão do dono.**

**⚠️ Consequência operacional: a fila do `des` precisa ser regerada.** Nada disto
muda desafio já gravado. Dos 8 dias publicados: 2 do Magno (✅ jogáveis, não
sorteiam), 2 de damas contra a Pita (⛔ conserta regerando) e 4 de Pontinhos
(⛔ regerar não basta).

---

## 2026-09-26 (7) — O Pontinhos leva o Dart ao servidor, e nasce a bancada de paridade

**Contexto.** Decisões do dono na mesma conversa da entrada (6), depois do
**terceiro** episódio de divergência entre o motor do aplicativo e o do servidor.
Os três têm a mesma forma, e é ela que importa:

| # | episódio | o que divergia |
|---|---|---|
| 1 | a rede de segurança de 10 s mordia no servidor | o **relógio** |
| 2 | o teto da camada (60 mil nós) cortava antes do contrato (288 mil) | o **teto** |
| 3 | a semente do lance era SHA-256 no job e Knuth no aplicativo | a **semente** |

⛔ **Nenhum dos três é código diferente: os três são o MESMO código recebendo
argumentos diferentes.** E nenhuma das travas existentes olha para argumentos -
elas comparam SHA-256 de **arquivo** (espelho = laboratório = aplicativo). Elas
provam que o código é o mesmo; não provam que ele é **chamado** do mesmo jeito.

**Decisão 1 - o Pontinhos passa a jogar com o motor Dart no servidor**, com a
corrente de travas inteira que as damas ganharam em 25/09. ⚠️ **O diagnóstico
mudou desde então, e foi dito ao dono:** a CNN já está provada idêntica nos dois
lados (`scripts/conferir_runtime_inferencia.py`, contra referência versionada). O
que diverge é a **política** e, sobretudo, o **sorteador** - Mersenne Twister do
Python contra o xorshift do Dart, ⛔ mesma semente e sequências diferentes.

⚠️ **Risco técnico a enfrentar na tarefa:** o `tflite_flutter` é pacote
**Flutter**; um servidor de lances em Dart puro precisa abrir a
`libtensorflowlite_c` por **FFI**, e ela passa a ser mais um artefato da imagem do
job, com trava própria - como a base de finais das damas.

**Alternativa rejeitada pelo dono:** reimplementar em Python o `Random` do Dart e
deixar a política onde está. É bem menor, e mantém **duas escritas da mesma
regra** - que é exatamente a forma dos três episódios.

**Decisão 2 - a bancada de paridade**, ideia do dono: o servidor roda N partidas
de autoplay guardando a semente, o aplicativo roda as mesmas, e **100% dos lances**
são comparados - nos dois jogos e em todas as modalidades.

⚠️ **O que foi acrescentado à ideia:**

1. ⛔ **A prova é um TESTE**, com o arquivo de partidas versionado nas duas
   pontas, como os vetores de verificação. Cadeado que depende de alguém abrir uma
   tela envelhece.
2. ⚠️ **A tela é o complemento, onde o teste ⛔ alcança:** o Pontinhos precisa do
   TFLite (plugin nativo - conferido que **nenhum teste do aplicativo roda a CNN
   hoje**) e o Rust só existe no aparelho.
3. ⛔ **Os níveis fracos entram na varredura** - os três episódios moraram neles,
   e foi um cadeado só do Magno que deixou a semente passar.
4. ⚠️ **Quando divergirem, quem cede é o SERVIDOR.**
5. ⚠️ **A semente vem pelo caminho do desafio**, e ⛔ de uma semente própria da
   bancada: senão ela prova um caminho que o desafio ⛔ percorre.

⚠️ **E a bancada responde uma pergunta aberta desde a parte 2 da investigação:**
se Dart e Rust divergirem sob o teto real de 288 mil nós, **dois aparelhos já
divergem hoje**, sem o servidor entrar na história - e o único cadeado que os
compara roda **sem teto e sem relógio**, a única condição em que isso ⛔ aparece.

➡️ Tarefas **T093** (o Pontinhos em Dart), **T094** (o formato, o gerador e o
teste) e **T094a** (a tela do aparelho), em
`arena-sagaz-frontend/specs/009-desafio-do-dia/tasks.md`. Decisões do dono em
`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zj.


## 2026-09-28 — A bancada de paridade está no ar, e os dois motores jogam idêntico (T094)

**Contexto.** A decisão 2 de 26/09 (a entrada acima) virou código. O servidor
joga partidas inteiras de CPU contra CPU, guarda a semente-mestra e **todos** os
lances, e o aplicativo reproduz cada uma delas em `flutter test`.

| peça | onde |
|---|---|
| o gerador | `scripts/gerar_vetores_paridade_motores.py` |
| o arquivo, duas cópias byte-idênticas | `contratos/vetores-paridade-motores.json` e `specs/009-desafio-do-dia/contracts/vetores-paridade-motores.json` |
| o contrato, em prosa | `specs/009-desafio-do-dia/contracts/vetores-paridade-motores.md` |
| a forma e o envelhecimento | `tests/unitarios/test_vetores_paridade_motores.py` |
| quem reproduz os lances | `test/modulos/jogos/damas/paridade_da_bancada_test.dart` |

✅ **O resultado da primeira rodada: 40 partidas, 3.381 meios-lances, as quatro
modalidades vezes os quatro níveis - lance a lance e nó a nó, sem uma
divergência.** É a primeira vez que existe prova automática de que o motor do
aparelho e o do servidor **jogam** igual; as travas de antes provavam que eles
**são** o mesmo código.

⚠️ **O que esta bancada olha e nenhuma outra olhava: os ARGUMENTOS.** Os três
episódios (o relógio e o teto da camada, em 25/09; a semente, em 26/09) foram o
mesmo código recebendo argumentos diferentes, e a corrente de SHA-256 de arquivo
não tem como enxergar isso. Aqui há dois caminhos: um grupo compara os números do
nível campo a campo contra o `niveisPorIdentificador` do aplicativo (o defeito
**pelo nome**), e as partidas comparam lance e nós (o defeito **pelo sintoma**,
inclusive quando o argumento que diverge é um em que ninguém pensou).

**Decisões minhas, tomadas na implementação e registradas no contrato:**

1. ⛔ **O Sagaz joga UMA partida por modalidade, e não três.** Ele tem `ruido=0`
   e `chance_de_errar=0`: não consulta o sorteador, e a semente não muda um lance.
   ⚠️ **Medido em 28/09**, na brasileira, com as sementes `697571591` e `12345`:
   os 30 lances e os 30 números de nós saíram idênticos. É o mesmo fato que
   tornou o defeito da semente **invisível contra o Magno** em 26/09 - e guardar
   a mesma partida três vezes engordaria o arquivo sem acrescentar comparação.
2. ⚠️ **O teto do Sagaz é 30 meios-lances, e é custo - não cobertura.** Cada
   lance dele são 288 mil nós, ~0,43 s dos dois lados; uma partida inteira em
   cada modalidade acrescentaria dezenas de minutos à suíte que o dono roda o dia
   inteiro, e ⛔ cadeado que ninguém aguenta rodar é cadeado desligado. O que o
   Sagaz acrescenta é a **busca funda**, que diverge na abertura quando diverge -
   foram os dois primeiros episódios, e os dois apareceram ali. Os níveis fracos
   jogam partidas inteiras (até 160 meios-lances), três sementes cada.
3. ⚠️ **O número de nós entra na comparação, junto do lance.** Dois motores podem
   escolher o mesmo lance parando em pontos diferentes da busca; foi comparando
   nós que o defeito do relógio apareceu. E o `motivoDaParada` entra na mensagem
   de falha: *"esta máquina é lenta demais para o orçamento"* é um diagnóstico
   diferente de *"os dois motores discordam"*.
4. ⚠️ **O documento carrega o SHA-256 dos fontes do motor**, e o `pytest` o
   confere contra o espelho. Sem isso, mexer no motor sem regerar deixaria a
   bancada comparando o aplicativo de hoje com um adversário que já não existe -
   e ela **passaria**, porque os dois lados mudaram juntos.

⛔ **O que ela ainda não cobre:** o Pontinhos (o servidor ainda joga com política
e sorteador próprios - é a **T093**), a CNN no aplicativo e o motor Rust (não há
TFLite nem binário nativo em `flutter test` - é a **T094a**, a tela do `des`).

⚠️ **Regerar leva ~90 s** e é obrigatório sempre que o motor mudar; o comando
está no cabeçalho do gerador e no contrato.

---

## 2026-09-28 (2) — O Pontinhos passa a DECIDIR com o motor Dart, e o defeito era 37% dos lances (T093)

**Contexto.** A decisão do dono de 26/09/2026 (`arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8zj item 1): *"Com relação ao pontinhos, vamos levar o Dart pra dentro do
servidor como foi feito com Damas. É preciso todas as travas para que não
corremos o risco de ter uma versão compilada diferente da do App."*

Até aqui a política de dificuldade do Pontinhos existia **duas vezes**: em Dart,
no aplicativo (`logica/oraculo.dart`), e em Python, no servidor
(`motores/pontinhos/politica.py`). O porte era fiel, linha a linha.

### ⛔ O defeito, medido

Duas coisas que nenhum porte fiel resolve:

1. ⛔ **O SORTEADOR.** `random.Random` é o Mersenne Twister; o `Random` do Dart é
   um xorshift. **Mesma semente, sequências diferentes** - então nem a semente
   publicada do desafio (RF-DES-210) fazia os dois jogarem a mesma partida.
2. ⚠️ **A ORDEM das listas sorteadas.** O `topo` e o `resto` saem do
   ranqueamento, e o servidor o ordenava com desempate por rótulo
   (`key=(-p, rótulo)`) enquanto o aplicativo ordena só pela nota.

> **Medido em 28/09/2026, sobre a bancada de paridade: 139 dos 372 meios-lances
> (37%) divergiriam, e 11 das 12 partidas se separavam já no lance 1.**

⚠️ **E nada disso dava erro.** Nas damas a divergência aparece - o gabarito não
bate e o lance recusado grita. No Pontinhos o lance sai plausível, a partida
corre até o fim, e a única evidência seria o gabarito do Desafio do Dia não ser
seguível lance a lance contra Cacau, Pita ou Tex.

### A decisão: a fronteira fica nos NÚMEROS DA REDE

O motor Dart do Pontinhos nasceu em `ia/jogos/jogo_pontinhos/motor_dart/`, com
cinco arquivos em `lib/` - o tabuleiro, a análise estrutural, os 12 canais, o
enum `Dificuldade` e a política. O aplicativo embarca a cópia byte-idêntica; o
servidor decide com o executável carimbado.

⚠️ **A inferência ⛔ atravessou, e é decisão.** O diálogo por lance é: o Dart
monta o tensor (12 canais) → o `ai-edge-litert` daqui roda a rede → o Dart
renormaliza, ordena e decide. Três razões, em ordem de peso:

1. ⚠️ **A inferência é a única peça do Pontinhos que JÁ TINHA prova de
   paridade** - `scripts/conferir_runtime_inferencia.py` compara os dois runtimes
   contra referência versionada, e é portão do build desde a T001. O que **não**
   tinha prova - política, ordenação e sorteador - é exatamente o que passou
   para o Dart.
2. ⛔ **O FFI para a `libtensorflowlite_c` foi considerado e NÃO feito.** O
   `tflite_flutter` é pacote Flutter e não compila em Dart puro; abrir a
   biblioteca C por FFI traria um **terceiro** runtime (Linux x86-64, dentro da
   imagem), diferente tanto do `ai-edge-litert` quanto do que o aparelho Android
   carrega. Ou seja: ⛔ compraria paridade de inferência nenhuma, e ainda
   acrescentaria um artefato binário à imagem, com trava própria para manter.
   ⚠️ **É a alternativa que a T093 antecipava como "o risco técnico a
   enfrentar"**, e ela fica registrada como recusada, com o motivo.
3. ⚠️ A `.tflite` e o mapeamento já viajam no espelho e já entram no
   `co_versao_motor`.

**Alternativa que o dono já havia recusado, e continua recusada:** reimplementar
em Python o `Random` do Dart e deixar a política onde estava. Menor, e mantém
duas escritas da mesma regra - a forma de todos os episódios.

### A corrente de travas, inteira

    app        == laboratório   `paridade_motor_pontinhos_test.dart` (SHA-256 dos 5)
    espelho    == laboratório   `scripts/espelhar_laboratorio.py` + o manifesto
    executável == espelho       `jogador_dart_pontinhos.py`, na abertura
    ───────────────────────────────────────────────────────────────────────
    logo, executável == app

⚠️ **A fronteira comum saiu para `motores/nucleo/processo_dart.py`.** Subir o
processo, conferir protocolo e carimbo, mandar pedido e encerrar é o mesmo dos
dois jogos - e ⛔ a trava de identidade ⛔ pode existir duas vezes, que é o
defeito que ela existe para impedir. `motores/damas/jogador_dart.py` passou a
herdar dela, com a API pública intacta.

### O que mudou de valor no banco

⚠️ **O `co_versao_motor` do Pontinhos mudou**, e está certo: os cinco arquivos
do motor Dart entraram em `PREFIXOS_DO_MOTOR`, porque agora **eles** decidem o
lance. ⛔ `motor_dart/bin/` e o `pubspec.yaml` ficaram de fora: eles constroem o
executável, mas não definem o jogador - um comentário corrigido no compilador
mudaria a versão de todos os desafios do dia.

⏳ **Ficou aberto o prefixo `pontinhos-py-`**: quem decide é o Dart, e o "py" só
descreve quem roda a inferência. É transversal (as damas têm `damas-py-` pelo
mesmo motivo desde 25/09) e ⛔ era desta tarefa. ✅ **Fechado no dia seguinte, em
29/09/2026 (T095)** - ver a entrada abaixo.

### A prova

A **bancada de paridade do Pontinhos**: 12 partidas (4 níveis × 3
sementes-mestras), 372 meios-lances, reproduzidos pelo aplicativo lance a lance e
`co_acao` a `co_acao`, **sem uma divergência**.

⚠️ **A softmax de cada lance viaja no arquivo**, e é o que torna a bancada
possível: em `flutter test` ⛔ há TFLite. Com os 31 números gravados, o teste
reproduz tudo o que a T093 mudou sem inferir nada. O contrato em prosa está em
`arena-sagaz-frontend/specs/009-desafio-do-dia/contracts/vetores-paridade-pontinhos.md`.

E o **terceiro portão** entrou no `Dockerfile.job`
(`scripts/conferir_motor_dart_pontinhos.py`): ele refaz as 12 partidas dentro da
imagem Linux, com a softmax gravada - medindo **só** o binário compilado ali.

### Dois cadeados que nasceram junto

- 🔒 `test_arbitro_pontinhos_concorda_com_o_dart.py` - o árbitro Python (o
  `EstadoTabuleiro` do laboratório, que ficou porque é o mesmo código que gerou o
  dataset de treino) e o motor Dart contam a mesma partida: traços disponíveis
  **e na mesma ordem**, vez, placar, fim de partida e o tensor dos 12 canais, em
  12 partidas inteiras.
- ⚠️ **As duas bancadas ganharam regra de fim de linha** (`-text`) nos dois
  repositórios. ⛔ **Ela faltava desde a T094**, e o defeito só apareceria num
  clone novo: quem gera os arquivos escreve LF nos dois, então na máquina de quem
  gerou eles batem; depois de um checkout com `core.autocrlf=true` de um lado só,
  as duas cópias deixariam de bater por um motivo que não tem nada a ver com o
  conteúdo.


---

## 2026-09-29 — O carimbo do motor para de dizer "py" (T095)

**Contexto.** O dono leu a pendência que a T093 deixou registrada e mandou
fechá-la: *"o prefixo `co_versao_motor`: `pontinhos-py-` e `damas-py-` dizem
'py', e quem joga é o Dart nos dois"*.

### O que o rótulo afirmava, e desde quando era falso

`desafio.tb001_desafio.co_versao_motor` é a resposta à pergunta *"quem decidiu
este lance?"* - é para isso que ele foi criado, em 26/08/2026, quando se
descobriu que recalibrar sem ele apaga a evidência de como o número saiu.

O "py" foi honesto enquanto durou:

| quando | quem escolhia o lance no servidor | o carimbo dizia |
|---|---|---|
| até 25/09/2026 | o port **Python** do motor de damas | `damas-py-` ✅ |
| 25/09 → 28/09 | o motor **Dart** compilado (T091) | `damas-py-` ⛔ |
| até 28/09/2026 | o port **Python** da política do Pontinhos | `pontinhos-py-` ✅ |
| desde 28/09 | o motor **Dart** compilado (T093) | `pontinhos-py-` ⛔ |

⚠️ **E o defeito de um rótulo que envelhece é que ele ⛔ dá erro.** A linha
continua válida, o `INSERT` passa, o painel mostra o desafio. O preço se paga
meses depois, quando alguém investiga uma divergência de lance: `damas-py-` manda
abrir `motores/damas/motor_damas.py`, que desde 25/09 ⛔ escolhe lance nenhum -
ele virou **árbitro**, valida regras. É a mesma família do comentário
desatualizado, que o `CLAUDE.md` chama de *"pior que nenhum"*.

### A decisão

**`damas-py-` → `damas-dart-`** e **`pontinhos-py-` → `pontinhos-dart-`**.

⚠️ **Os 8 dígitos ⛔ mudaram: a conta é a mesma.** Foi deliberado. Assim
`damas-py-99ff17e7` e `damas-dart-99ff17e7` são reconhecivelmente **o mesmo
espelho**, e a troca de rótulo ⛔ se disfarça de troca de motor - que é
exatamente o que o comentário de `versao_do_motor` sempre advertiu contra.

⛔ **Nada foi reescrito no banco.** As linhas antigas continuam com `-py-`, e
estão **certas para a época delas**: naqueles dias era mesmo o Python quem
escolhia o lance - e, no Pontinhos, é esse justamente o defeito que a T093 mediu
(139 de 372 meios-lances divergentes). Reescrevê-las apagaria a evidência que a
coluna existe para guardar.

⚠️ **Consequência operacional, e ela é desejada:** o job grava uma linha nova em
`desafio.tb904_motor` na primeira execução, e o `motores_novos` do relatório sai
diferente de zero - *"este job mediu com um motor que nunca tinha medido"*. Não é
verdade sobre o motor (ele não mudou), mas é verdade sobre o **carimbo**, e é
assim que se lê.

### O segundo achado: a lista ⛔ mencionava o Dart

Investigando o prefixo apareceu um defeito da mesma família em `js_motores`, a
lista que fecha o par de diagnóstico com o aparelho:

| jogo | o que a lista declarava | o que faltava |
|---|---|---|
| damas | `python` + `contrato` | o `python` ⛔ joga desde 25/09 |
| pontinhos | `tflite` + `codificacao` | ⛔ **o decisor não estava na lista** |

⚠️ **No Pontinhos, quem escolhe o lance simplesmente não aparecia** - desde que a
T093 o instalou, um dia antes. A lista descrevia os pesos e o contrato, e o motor
compilado ficava de fora.

**A forma nova**, e cada registro responde por uma peça:

    damas      → dart               o motor compilado, que escolhe o lance
                 resumo_do_carimbo  o SHA-256 dos fontes Dart
                 contrato           contrato_damas.json
    pontinhos  → dart               tensor, política, sorteador
                 resumo_do_carimbo  o mesmo cadeado, para o motor do Pontinhos
                 tflite             os pesos que produzem a softmax
                 codificacao        o contrato de codificação

⚠️ **O `resumo_do_carimbo` é a peça que vale mais, e é nova.** Até 25/09 o
servidor e o aparelho eram implementações diferentes, **sem número em comum**: a
única metade comparável era o contrato que ambos obedecem. Hoje é o **mesmo
código**, e esse resumo existe em três lugares ao mesmo tempo - carimbado dentro
do executável, conferido na abertura do processo, e exigido idêntico no
aplicativo pelos testes de paridade. Com ele na linha, *"o servidor e o aparelho
rodaram o mesmo motor?"* se responde comparando dois hexadecimais.

### Os cadeados

- 🔒 `test_TODO_jogo_declara_o_motor_DART_que_escolheu_o_lance`
- 🔒 `test_nenhum_registro_chama_o_decisor_de_PYTHON` - o port Python continua no
  repositório, arbitrando, e é a coisa mais natural do mundo alguém reescrever
  `python` aqui ao mexer na lista. O nome do caso diz o que ele impede.
- 🔒 `test_o_resumo_do_carimbo_e_o_MESMO_que_o_executavel_confere`

⚠️ **Os três foram provados contra uma mutação de controle** antes de valer: com
`dart` renomeado de volta para `python` e o resumo trocado por um literal, os
três falham. Um cadeado que não se testou pode estar verde por não alcançar nada.

### ⏳ O que NÃO entrou, e por quê

⚠️ **As damas e o Pontinhos filtram o manifesto com critérios diferentes**, e
isto apareceu ao medir o carimbo:

| jogo | o que entra no `co_versao_motor` |
|---|---|
| damas | `jogos/jogo_damas/` **inteiro**, inclusive `motor_dart/bin/` |
| pontinhos | `motor/`, `motor_dart/lib/`, `modelos/`, `ia_mappings/` - ⛔ o `bin/` |

O corte do Pontinhos é o deliberado (T093): `bin/` constrói o executável, mas ⛔
define o jogador - *"um comentário corrigido no compilador mudaria a versão de
todos os desafios do dia"*. O mesmo argumento vale para as damas, e lá o `bin/`
está dentro.

⛔ **Não foi corrigido nesta tarefa, e é decisão.** Mudar o filtro muda o
`co_versao_motor` das damas **sem que um byte do motor mude** - é uma segunda
mudança, com argumento próprio, e juntá-la a esta tornaria impossível dizer,
olhando o histórico, qual das duas mudou o quê. Fica registrada como pendência
nomeada, para o dono decidir.

---

## 2026-09-30 — A bancada de paridade rodou no APARELHO, e confere nos dois jogos (T094a)

**Contexto.** A T094 provou em `flutter test` que o motor Dart do aplicativo e o
do servidor jogam igual; ela ⛔ alcançava as duas peças que só existem no
aparelho: a **CNN do Pontinhos** (TFLite, plugin nativo) e o **motor Rust das
damas**. A tela `/bancada-paridade` do flavor `des` (T094a) roda as mesmas
partidas de `contratos/vetores-paridade-motores.json` no aparelho. O dono a rodou
num iPhone em 30/09/2026 e mandou as capturas.

| jogo | o que conferiu | resultado |
|---|---|---|
| Pontinhos | 12 partidas, **372 de 372** lances; a softmax número a número contra a do `ai-edge-litert` do servidor | ✅ confere lance a lance · pior desvio **1,07e-6** (tolerância 1e-5) |
| damas | 40 partidas, **3.381 de 3.381** lances, lance e nós; as quatro modalidades vezes os quatro níveis | ✅ confere lance a lance · respondeu o Dart em 3.261, o **Rust em 120** |

✅ **Fecha a pergunta que a T094a deixou aberta.** Se Dart e Rust divergissem sob
o teto real de 288 mil nós, dois aparelhos já divergiriam entre si, sem o
servidor entrar na história; o único cadeado que os comparava
(`conferir_equivalencia_com_rust.dart`) roda sem teto e sem relógio. Não
divergem.

⚠️ **Os 120 do Rust são exatamente as partidas do Sagaz** - 4 modalidades vezes o
teto de 30 meios-lances da bancada (decisão 2 da entrada de 28/09). É o Rust que
joga o Magno onde há biblioteca nativa, e a conta fechar confirma que ele
respondeu a todos esses lances, e não só a alguns. ✅ E é a primeira prova de que
o motor Rust **carrega e joga no iOS**: até aqui o `build_ios.sh` estava escrito
e o lado iOS do portão nativo nunca tinha sido visto rodando.

⚠️ **O desvio de 1,07e-6 é a distância entre a rede no ARM do aparelho e no
x86-64 do servidor**, e fica dez vezes abaixo da tolerância de
`conferir_runtime_inferencia.py`. Ele não mudou lance nenhum.

⛔ **O que continua sem prova de aparelho:** o Android. O dono não tem Android
físico (a bancada de nós das damas já usou o Samsung RTL, onde só há a tela), e
esta rodada foi no iOS. O motor Rust do Android tem o portão do Gradle desde
01/09, mas a paridade sob teto real só foi vista no iPhone.

---

## 2026-09-30 (2) — O acervo de moldes passa a ser POR VARIANTE, e a captura de duas entra na faixa

**Contexto.** A entrada 2026-09-26 (5) deixou uma pendência de produto: a
variante `{pecas: 2, lances: 8}` do `damas_capturar_multipla` era a única de
damas fora da faixa do hub, porque o acervo era da **receita** e servia às duas
variantes do tipo. Os 87 moldes dele anotam de 4 a 7 meios-lances; na faixa, a
maratona dá 237 moldes para duas peças e 2 para três. Três saídas estavam na
mesa. **O dono escolheu, em 30/09/2026: "separe o acervo por variante".**

### A decisão

`Publicacao` ganhou o campo `moldes: tuple[str, ...] | None = None`. ⚠️ **`None`
é o caminho normal** - a variante usa o acervo da receita, e nada muda para as
outras 25 variantes do editorial. Quem declara acervo próprio o substitui
inteiro; não há soma com o da receita.

O caminho, peça a peça:

| peça | o que mudou |
|---|---|
| `job/editorial.py` | o campo, e a variante de duas peças apontando para o acervo dela |
| `job/tipos_de_desafio.py` | `MOLDES_DA_CAPTURA_DE_DUAS_EM_OITO`, 105 FENs, no fim do arquivo - todo molde do projeto mora ali |
| `job/gerador.py` | `gerar_candidatos(..., moldes=None)`; ⛔ lista vazia **recusa alto**, porque `_preparar_damas` trataria "sem moldes" como "parta da posição inicial" sem erro |
| `job/__main__.py` | repassa `moldes=publicacao.moldes` |
| `scripts/medir_variantes_do_editorial.py` | a `Candidata` carrega o acervo, e o alvo novo `no-ar:<tipo>` mede o editorial de **um** tipo |

### O acervo da variante: 105 moldes, e por quê

Do diário `maratona_damas_capturar_multipla.jsonl`, o mesmo critério da troca do
sacrifício em 26/09:

    706  cumprem `pecas=2` em 3+ das 4 modalidades
    198  distância média de 9 a 15 meios-lances
    109  não estão no acervo de OUTRO tipo        (89 saíram)
    105  não estão no acervo da RECEITA do tipo   (4 saíram)

⚠️ **15, e não 20.** A faixa do hub vai a 20, mas a frase desta variante promete
*"em até 8 lances"*, e o 8º lance de quem resolve é o meio-lance 15; o teto de
busca dela é 16. Um molde que só cumpre em 17 seria recusado pela própria janela,
todo dia em que fosse sorteado. ⛔ Alargar a frase para caber os 237 seria mudar a
tarefa, e isso não foi pedido.

⚠️ **As 89 colisões cedem deste lado** pela regra de
`test_nenhum_molde_APARECE_NOS_DOIS_tipos`: o acervo mais novo cede. E os 4 que já
estavam na receita saíram pela mesma razão dentro do tipo - a de três peças os
publica, e seria o mesmo tabuleiro em dois dias.

Nenhum dos 105 é trivial (objetivo no lance 1) nem ilegal, nas quatro
modalidades. Distribuição (meios-lances, média das modalidades): 9: 12 · 10: 25 ·
11: 12 · 12: 25 · 13: 9 · 14: 19 · 15: 3. São 43 que resolvem nas quatro
modalidades.

✅ **Com acervo próprio o piso volta a valer:** a variante perdeu o
`nu_minimo_de_meios_lances=0` e herda o 9 do padrão. `test_toda_variante_FORA_da_
faixa_declara_o_zero_explicitamente` perdeu a exceção dela e agora só admite o
Pontinhos - ⛔ uma exceção que ninguém usa é porta aberta para a próxima.

### Os cadeados

- `test_moldes_de_damas.py` passou a perguntar ao **editorial** também: os
  acervos próprios entram nas conferências de posição legal, molde trivial e FEN
  repetida (dentro do tipo **e** entre tipos), e cada um tem piso próprio (80 para
  este). ⚠️ Sem isso o acervo novo teria entrado sem conferência nenhuma - o
  mesmo defeito que a lista de `TIPOS` escrita à mão já teve em 17/09.
- `test_acervo_por_variante.py`, novo: o acervo chega ao `_preparar_damas`, a
  lista vazia recusa, o medidor o repassa, o alvo `no-ar:<tipo>` funciona.
- `test_o_ACERVO_de_cada_variante_chega_a_geracao`, no teste do job: um espião
  confere, chamada a chamada, que o acervo recebido é o da publicação sorteada, e
  só passa se a variante de acervo próprio saiu ao menos uma vez.
- ✅ **Vistos mordendo**, com cópia dos arquivos antes: sem a linha do job,
  reprovam os dois casos do job; com o gerador lendo só a receita, reprovam o da
  substituição e o da lista vazia.

### Alternativas consideradas

| alternativa | por que não |
|---|---|
| Aposentar a `{pecas: 2}` | Deixa a de três peças sozinha, e ela é `NO LIMITE` |
| Deixá-la fora da faixa | Um desafio curto continuaria possível nos dias dela - o defeito que o dono cobrou em 16/09 |
| Mover `moldes` da `Receita` para a `Publicacao` (todas) | Obrigaria a repetir o mesmo acervo em cada variante de cada tipo; o `None` que herda dá o mesmo resultado sem copiar as 1.943 FENs das receitas |
| Alargar a frase para `lances: 10`, teto 20, e usar os 237 | Muda a tarefa publicada; a decisão do dono foi sobre o acervo, e não sobre a frase |

### ✅ MEDIDA no mesmo dia - ver 2026-09-30 (3)

APERTADO `[3, 2, 3]`, solução **12,8** meios-lances. O texto abaixo fica como
estava quando a medição ainda faltava.

### ⏳ O que falta: medir

⛔ **Esta variante ainda não foi medida com o acervo novo.** A régua que roda hoje
(`no-ar --com-regua`, lançada antes desta mudança) mede o acervo antigo e o piso
zero, e a linha dela para esta variante já nasce desatualizada. O comando para
depois que ela terminar:

    .venv\Scripts\python -u scripts\medir_variantes_do_editorial.py no-ar:damas_capturar_multipla --com-regua

O que olhar: o veredito da `{pecas: 2, lances: 8}` e o número do **dia mais
fraco**. `NO LIMITE` ou `SEM DESAFIO` pede leitura antes do próximo passo.

---

## 2026-09-30 (3) — A régua do catálogo inteiro, a captura de duas medida, e a de TRES peças sai do ar

**Contexto.** Duas medições com régua no mesmo dia, ambas do dono:

- `no-ar --com-regua` (11:40 às 13:23, 26 variantes, 6.159 s) - lançada **antes**
  da entrada 2026-09-30 (2), então a linha da `{pecas: 2}` mede o acervo antigo.
  Log: `logs/regua-no-ar-2026-09-30.log`.
- `no-ar:damas_capturar_multipla --com-regua` (1.067 s), depois do acervo novo.
  Log: `logs/regua-captura-acervo-novo.log`.

### O catálogo, na régua de 30/09

| resultado | quantas | quais |
|---|---|---|
| ✅ FOLGA | 16 | sacrifício ×3 · cadeia longa ×2 · fechar caixas ×3 · não entregar · paciência · economia 5/8 e 4/6 · chegar ao placar acima do guloso ×2 · sobreviver 8/2 · troca favorável 4/2 |
| ⚠️ APERTADO | 5 | chegar ao placar 5, 6 e 7 caixas · economia 5/7 · sobreviver 8/1 |
| ⚠️ NO LIMITE | 3 | coroar 8 e 10 lances · troca favorável 5/2 |
| ⛔ SEM DESAFIO | 1 | captura `{pecas: 3, lances: 10}` |

(A 26ª é a `{pecas: 2}` com o acervo antigo, que não conta: solução 5,9, abaixo
do piso.) ⏳ **Os três NO LIMITE continuam publicando** e ficam para leitura
própria: o coroar tem piso 12 e descarta muito, e a troca 5/2 teve um dia com
um candidato só.

### A captura de duas com o acervo novo: fica

| | acervo da receita (manhã) | acervo próprio (tarde) |
|---|---|---|
| veredito | FOLGA `[3, 3, 3]` | ⚠️ APERTADO `[3, 2, 3]` |
| solução média | 5,9 meios-lances | **12,8** meios-lances |
| dias na escada | 1 de 3 | 1 de 3 |
| os dias fora erram por | 0,05 e 0,05, **fácil demais** (Tex 10 de 10) | 0,03 e 0,15, **difícil** |

⚠️ **A tarefa mais que dobrou, e a calibração não piorou em contagem**: continua
1 dia de 3 na escada, com o erro trocando de lado. APERTADO publica. É o
critério 6 do dono (§8k-0, *"de preferência muitos lances"*) sem violar o 4.

### ⛔ A de TRES peças sai do ar

Entrou em 14/09 como NO LIMITE `[3, 1, 1]` com 13,8 meios-lances, numa medição
**sem régua e sem piso**. A primeira com os dois reprovou nos dois critérios:

    SEM DESAFIO   dias [1, 0, 1]   solução 11,0   NENHUM dia na escada
    01/10: Tex 2 de 10, Magno 2 de 10      05/10: os três, 0 de 10

**Decisão (minha, pela delegação do dono de 12/09, §8k-0):** aposentar a variante.
O critério dele pede desafio *"resolvível, não muito difícil"*, e ela publicaria,
nos dias em que gerasse, um desafio que nem o Magno resolve - e nos outros, dia
descoberto até a reprise.

⛔ **O acervo próprio não a salva**, como salvou a de duas: a maratona, em 4.881
FENs reais, achou **2** moldes de três peças na faixa do hub, e o acervo da
receita é 96% de moldes curtos que o piso descarta. A volta dela depende de uma
pescaria **dirigida** a três peças, e não de outra rodada da maratona.

⚠️ **Nada se perde:** o código dela está no Git e a candidata continua em
`A_MEDIR`, no medidor, com a nota de que precisa de `moldes=...` para medir outro
acervo. O tipo fica com uma variante só; o rodízio de variantes (`escolher_variante`)
passa a devolver sempre a 0 para ele.

### ⛔ O defeito do medidor que esta medição achou

Na segunda rodada **o mesmo FEN apareceu nas duas variantes no mesmo dia**, e ele
é do acervo novo. `medir()` herdava da **variante 0** todo botão que a candidata
não declarasse - e fazia o mesmo com o acervo. A variante 0 deste tipo é a de duas
peças, com acervo próprio: a de três foi medida com os moldes da de duas. O job
nunca teve esse defeito (ele passa `publicacao.moldes` de cada publicação).

⚠️ **Por isso a medição que vale para a de três é a da manhã**, feita antes da
mudança. A da tarde (`[1, 0, 3]`, 13,0) descreve uma execução que não existe.

✅ Corrigido: `moldes=getattr(candidata, "moldes", None)`, com `None` significando
a receita - o que o docstring da `Candidata` já dizia. ⛔ **O caso que eu tinha
escrito lia a FONTE, e travava justamente a linha errada.** Virou um caso de
comportamento: duas candidatas no mesmo tipo (uma sem acervo, outra com um acervo
diferente do da variante 0), e um espião na geração que confere o que chega.
Visto mordendo: com a herança da variante 0 de volta, ele reprova.

### Alternativas consideradas

| alternativa | por que não |
|---|---|
| Manter a de três em SEM DESAFIO | Publica desafio que ninguém resolve, e deixa dia descoberto - os dois defeitos que o critério do dono proíbe |
| Tirar o piso só dela | Volta o desafio de 3 meios-lances, o defeito cobrado em 16/09 |
| Remedir antes de decidir | A amostra é pequena, mas os dois defeitos têm causa estrutural (2 moldes na faixa em 4.881), e uma remedição com o mesmo acervo mede a mesma coisa |

---

## 2026-10-02 — O consolo do Desafio do Dia é PISO, e não soma (T082b)

**Contexto.** Desde a T082 (22/09) cada evento do dia creditava
`min(valor, 30 - já creditado)`: o consolo de 10 **somava** com a resolução, e o teto
de 30 cortava o dia. O dono reabriu a regra ao ver a mesma partida pagar 27 de
primeira e 30 na segunda tentativa (10 + 25, cortado) - falhar de propósito pagava
mais (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zp).

**Decisão.** O dia vale o **maior** evento. `api/desafios/credito_do_dia.py` passa a
creditar `max(0, min(valor, teto) - max(0, já creditado))`: cada evento só põe o que
falta para o dia chegar ao valor dele. Consolo e depois resolução de 27 dão 10 + 17;
a ordem inversa dá 27 + 0; a linha `ajuste` (negativa, sem âncora) é -10 nas duas, e
o extrato continua fechando com a conta. O `nu_xp` da resolução não muda.

- **Sem migração**: o formato das linhas é o mesmo; só o valor do `ajuste` muda de
  motivo. Linhas `ajuste` gravadas antes de 02/10 no `des` são cortes do teto antigo.
- **Quem resolve fica sempre acima de quem só tentou**: o `nu_xp` tem piso de 18
  (`ge=XP_PISO_POR_RESOLVER`) e 18 > 10. Cadeados:
  `test_o_dia_fecha_na_PONTUACAO_em_qualquer_ordem` (18 a 30) e
  `test_falhar_antes_NUNCA_paga_mais_que_resolver_de_primeira`.
- `scripts/conferir_credito_do_dia_t082.py` foi ajustado e passa 7 de 7 no `des`. O
  caso (c) agora compara a conta com o `nu_xp` **gravado**: o servidor viu as duas
  falhas e recalculou a nota com 3 tentativas (24, não os 27 do corpo, T085zf) - o
  corte em 30 da regra antiga escondia essa diferença.

**Alternativas consideradas.**

| alternativa | por que não |
|---|---|
| Manter a soma (§8o) | Paga mais a quem falha antes; foi o motivo de reabrir |
| Consolo só para quem termina o dia sem resolver | Exigiria um evento de "fim do dia" no servidor, que o app não manda; o piso dá o mesmo total sem ele |
| Descontar o consolo da pontuação | Quem resolvesse com 18 depois de falhar ficaria com 8, abaixo de quem só tentou |

## 2026-10-02 (2) — O desafio nasce APROVADO, a alternância vira regra, e a curadoria vira painel de GESTÃO

**Contexto.** Até aqui o job gravava tudo como `candidato` (RF-DES-012a) e só o
aprovado à mão ia ao ar. Na operação, o painel passava os dias em "fila crítica" com
cinco candidatos prontos esperando um clique. O dono pediu a inversão, com duas
condições: a geração seguinte tapa primeiro os buracos mais próximos, e dois dias
seguidos nunca ficam parecidos (jogo, modalidade, personagem). E pediu que a página
de curadoria virasse um painel de gestão (`arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8zq).

**Decisão.**

- `job/gravacao.py`: `LinhaDeDesafio.co_curadoria` nasce `aprovado`. O descarte é o
  ato de curadoria; ele desagenda, e a execução seguinte cobre o dia.
- `job/vizinhanca.py` (novo, puro): conflitam, entre dias consecutivos, o mesmo
  **jogo**, **personagem**, **modalidade** ou **tipo**; `None` desliga só aquela
  comparação. Consumido por `compactar_fila.remanejar` (o doador tem de caber entre
  os vizinhos do buraco, e sai do próprio lugar antes de ser comparado) e por
  `gerador.escolher_jogo/_modalidade/_personagem` (parâmetro `evitar`, que desvia do
  rodízio pela data só quando ele repetiria um vizinho). `cobrir_um_dia` lê a
  vizinhança **uma vez** (`RepositorioDoJob.vizinhanca`) e a passa às duas escolhas.
- Painel (`api/desafios/painel/`): calendário + dia aberto, estatísticas do dia jogado
  (`estatisticas.py`, só leitura pelas VIEWs; lances e extrato reaproveitados de
  `quadro.py`), raio-x por **tentativa**, datas brasileiras (`datas.py`, Brasília como
  UTC-3 fixo - `zoneinfo` exigiria `tzdata` no Windows), o lance das damas com
  trajeto e condenadas (diferença entre FENs, sem regra de jogo), 7/14/21/28 dias,
  JavaScript leve só de leitura, e `aprovar-candidatos` para a transição.
- ⛔ `servico._exigir_dia_nao_jogado`: descartar, trocar a data e tirar do calendário
  recusam dia que passou ou que tem tentativa hoje. Descartar/desagendar estourariam
  na FK de `tb002_tentativa` (500); **trocar a data o banco aceitaria**, movendo as
  tentativas de quem jogou para outro dia.

- **Sem migração**: o `CHECK` de `co_curadoria` já aceitava `aprovado`.
- Conferido no `des` (transação desfeita): as consultas novas rodam, e
  `aprovar_candidatos` acharia os 5 candidatos que sobraram.
- Cadeados: `test_vizinhanca.py`, a seção 5 de `test_compactar_fila.py`,
  `test_painel_gestao.py` (duas mutações conferidas: tirar a guarda de trocar a data
  e desenhar os selos de captura por baixo do tracejado - as duas pegas).

**Alternativas consideradas.**

| alternativa | por que não |
|---|---|
| Tapar o buraco no clique do descarte | O dono escolheu a próxima geração |
| Alternância só pelo jogo, como em 16/09 | O dono pediu jogo, modalidade **e** personagem; com tudo aprovado, sobra doador |
| Painel em Flutter Web ou pelo Claude Design | Ferramenta interna de uma pessoa; o dono dispensou o Claude Design |
| Aprovar os candidatos antigos por migração | Seria publicar conteúdo por `UPDATE` de deploy; o botão deixa a decisão na tela |

**Correção no mesmo dia: o tabuleiro do Pontinhos saía com uma fileira a menos.**
O dono abriu o desafio de 04/10 e viu o 4x3 desenhado como 3x3. O desafio estava
certo (o motor joga com `LINHAS, COLUNAS = 4, 3`); o defeito era do
`desenho.pontinhos`, que **deduzia o tamanho do maior traço já marcado** - e
nenhum traço da última fileira estava marcado. Agora o tamanho vem da
`co_variante` do desafio, por `TAMANHOS_DO_PONTINHOS`, cópia da `TAMANHOS` do
motor do laboratório (cópia e não `import`, porque o módulo importa numpy e a
imagem da API não o instala; `test_painel_gestao.py` lê a tabela do espelho com
`ast` e compara). A dedução ficou só como **piso**, para variante desconhecida
nunca cortar um traço. A variante chega às três portas do desenho - a posição
do dia, a fita do gabarito e o raio-x (`_SQL_RAIO_X` passou a trazer
`d.co_variante`) -, e as três mutações (tirar a variante de cada chamada) foram
pegas.

**Correção no mesmo dia: a geração de 14 dias gerava 7, e a compactação nunca
gravou.** O dono pediu 14 dias no painel e nada novo apareceu. Eram dois
defeitos, e o segundo era antigo (desde a T049k, 16/09/2026):

1. `montar_plano` **recalculava a janela** com o padrão (7) em vez de receber a
   que o job já tinha calculado com `DESAFIO_DIAS_A_COBRIR` (14). O log dizia
   "fila esticada: 14 dia(s)" e logo depois "dia 7/7". Agora o plano recebe os
   mesmos `dias`. Isso expôs um terceiro defeito, que ficava escondido: a
   variável aceitava de 1 a 30 dias, e `conferir_plano` recusa menos que
   `DIAS_MINIMOS` (7); o piso da variável passou a ser 7.
2. `mover_o_dia` **não confirmava o `UPDATE`**, e o `rollback` com que
   `cobrir_um_dia` solta a conexão antes da geração (T049j) o desfazia. Em
   cadeia: o log anunciava "08/10 → 04/10"; o plano, lido dentro da transação,
   via 08/10 livre e gerava para ele; o rollback devolvia o desafio a 08/10; a
   gravação do novo batia no `un001_dia`. Resultado no `des`: 04/10 vazio, e
   dois desafios aprovados **sem dia** (`177831d2`, `f3d483a8`), um por execução.
   A compactação só chegava ao banco nas execuções sem nada a gerar, em que o
   `commit` da auditoria a levava junto. Agora cada movimento se confirma
   sozinho (é válido isolado: um aprovado descendo para um dia vazio).

Cadeados em `test_principal_do_job.py` (o primeiro fim de transação depois do
`UPDATE` é `commit`; 14 dias pedidos geram 14; a variável fora de 7..30 cai no
padrão) e `test_saida_do_job.py` (o plano usa os dias que recebe). As três
mutações - tirar o `commit`, tirar `dias=dias`, voltar o piso a 1 - foram pegas.

## 2026-10-04 — A pontuação do desafio vai de 12 a 30, e a régua de tempo aperta (migração 0028)

**Contexto.** O dono mostrou o print de uma resolução na 3ª tentativa, sem dica,
valendo 28, e apontou que o quadro ia empatar no topo. A conta era
`18 + 12 x Q`: só 12 XP moviam, a dica (3) se ganhava sem fazer nada e o tempo
(2,4) saía cheio para quase todos. Quem não pedia dica ficava entre 26 e 30. As
6 resoluções do `des` caíram entre 28 e 30.

A causa do tempo era a régua: `MILISSEGUNDOS_POR_LANCE_DO_GABARITO = 6000` sobre
um `nu_lances_solucao` que conta os **dois** lados dá ~12 s por jogada da pessoa
antes de a parcela cair. O piso das 6 resoluções foi de 60 a 78 s; só uma passou
dele.

**Decisão** (`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zs):

- `XP = 12 + 18 x Q` (`XP_PISO_POR_RESOLVER = 12`);
- pesos de `Q`: tentativas 0,30 · tempo 0,30 · dica 0,15 · mérito 0,25;
- tentativas linear até a 4ª (`TENTATIVAS_QUE_ZERAM_A_PARCELA = 4`), no lugar
  de `1/n`;
- régua de tempo a 2 s por lance do gabarito (teto continua 6x o piso);
- faixas dos mascotes reescaladas por `12 + (x - 18) x 1,5`;
- `ck001_xp` passa a `BETWEEN 12 AND 30` pela **`0028_piso_de_xp_do_desafio`**
  (derruba e recria o `CHECK` de mesmo nome, como a `0020`; a regra nova contém
  a antiga, então nenhuma linha gravada deixa de valer).

**Alternativas.** Reponderar sem mexer no piso (12 XP móveis não abrem a faixa);
ordenar o quadro por `Q` com decimais (recusado pelo dono - o quadro continua
no XP inteiro, com o tempo de desempate).

**Cadeados.** `test_o_piso_e_o_teto_batem_com_o_check_de_nu_xp` passou a ler o
`CHECK` **vigente** - o `upgrade()` da última migração que o define, com o novo
`sql_do_upgrade` de `leitura_de_migracao.py` (o `downgrade()` da `0028` recria a
regra antiga, e ler o arquivo inteiro pegaria a errada). E
`test_cada_troca_do_check_de_nu_xp_so_ALARGA_a_faixa` cobre o que o cadeado
aditivo declara não ver: o conteúdo do `CHECK` trocado. O caso de ouro foi
refeito nos dois lados (27 s numa régua de 10 s/60 s: 25,464 → 25).

⚠️ **Ordem de publicação**: a `0028` entra no `des` **antes** do push - o
Railway publica a cada push, e o código novo com o `CHECK` antigo recusaria com
500 toda resolução abaixo de 18. ⚠️ Os desafios já gerados guardam a régua de
tempo antiga; a nova vale para o que o job gerar daqui em diante.

## 2026-10-05 — As conquistas do Desafio do Dia: o servidor devolve os DIAS e credita o BÔNUS

**Contexto.** O dono pediu seis conquistas próprias do desafio (1º, 10, 50 e 100
resolvidos, semana completa e mês completo), com duas exigências: o total de
desafios resolvidos **não pode viver só no aparelho** (logoff e outra conta no
mesmo celular; a mesma conta em dois aparelhos) e **não se mistura com vitória
em partida** (a §8k-9 de `arena-sagaz-frontend/docs/DECISOES-do-dono.md`
continua absoluta: desafio não incrementa vitórias nem credita conquista de
jogo).

**Decisão.**

- `obter_progressao` ganha o campo **aditivo** `dias_desafio_resolvido`: a lista
  ordenada de `AAAA-MM-DD`, o `dt_dia` (UTC) de cada desafio que a pessoa
  resolveu, derivada de `desafio_dia.vw003_resolucao` ⨝ `vw001_desafio_dia`
  (`RepositorioSincronizacao.dias_com_desafio_resolvido`). ⛔ Sem coluna nova e
  sem migração - o mesmo molde do `nu_dias_jogados` e das `vitorias_por_jogo`.
- O app conta a **união** desta lista com os dias que ele mesmo viu resolver.
  Por isso **dias, e não contador**: unir dias é idempotente (o dia que está
  nos dois lados conta uma vez); um contador somaria o mesmo dia duas vezes ou,
  pelo `GREATEST`, perderia o dia resolvido no outro aparelho. E semana e mês
  são perguntas sobre QUAIS dias.
- O **bônus de XP** das seis é creditado **pelo servidor**, ao INSERIR a
  conquista - no evento `conquista` (`gravar_conquista`, `xmax = 0`) e na
  migração do convidado (`aplicar_merge_se_novo`, `RETURNING`), que roda antes
  de a fila dele subir. O valor mora em
  `api/sincronizacao/conquistas_do_desafio.py`, ⛔ nunca no evento. A
  reconciliação ⛔ credita (o `GREATEST` dela já traz o bônus do aparelho). O SQL
  é o `SQL_CREDITAR_NA_CONTA` da resolução, que cria a linha de quem só joga o
  desafio.

**Alternativas consideradas.** Sem bônus (só o selo) - recusada pelo dono, que
quis o XP no ranking. Bônus como parcela da partida de desafio - ela sobe com
`ic_pontua = FALSE` (o anti-farm), e abrir uma exceção ali misturaria os dois
caminhos que a §8k-9 separa. Contador no servidor (`nu_desafios_resolvidos`) -
ver acima: não une sem inflar.

**Cadeados.** `tests/unitarios/test_conquistas_do_desafio.py`: a consulta dos
dias roda de verdade (SQLite com o schema anexado); o crédito é provado por uma
sessão que anota (paga na inserção, ⛔ no reenvio, ⛔ conquista de jogo, ⛔ na
reconciliação); e `test_os_bonus_batem_com_o_catalogo_do_app` lê
`lib/core/progressao/conquistas.dart` do app e compara os bônus código a código.
A consulta foi conferida no `des` (somente leitura) em 05/10/2026: o dono tem 4
dias resolvidos, de 30/09 a 04/10.

## 2026-10-07 — O que já está nos aparelhos não sai do dia dele: a janela baixada trava a curadoria

**Contexto.** O app guarda o desafio de hoje e os dos próximos `DIAS_DE_CACHE` (3)
dias para jogar sem rede (`/v1/desafios/proximos`). O dono perguntou o que
acontece se ele substituir no servidor um desafio que um aparelho já guardou,
enquanto esse aparelho está sem rede. A leitura do código deu dois defeitos
silenciosos:

- **Descartar** (`painel/servico.descartar`) apaga a linha de
  `desafio_dia.tb001_desafio_dia`. O envio de quem resolveu sem rede chega com um
  `id_desafio_dia` que não existe mais: `servico_envio` responde 400
  (`vinculo_invalido`), o outbox do app o trata como dado impossível e o tira da
  fila. Sem quadro e sem XP do desafio, e nada avisa a pessoa.
- **Trocar a data** (`painel/servico.agendar`, ou a compactação do job) mantém o
  `id_desafio_dia` e muda o `dt_dia`. O envio passa no `SQL_DIA_DO_DESAFIO` e é
  aceito: a pessoa entra no quadro de um dia que não jogou.

A guarda `_exigir_dia_nao_jogado` não pegava nenhum dos dois: ela conta as
tentativas que o servidor tem, e as de quem está sem rede ainda estão no
aparelho.

**Decisão** (do dono: *"travar quaisquer formas de mexer em desafios dos próximos
3 dias"*; registro em `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zx).

- A regra mora em **`api/desafios/janela_baixada.py`**, lida pelo painel e pelo
  job. A janela vai de hoje até o MAIOR entre `hoje + DIAS_DE_CACHE` e o último
  dia que o `/proximos` entrega agora (`SQL_FIM_DOS_PROXIMOS`, com o mesmo filtro
  e a mesma ordem do `SQL_PROXIMOS`). Com buraco na fila (amanhã vazio), o
  `/proximos` entrega o D+4, e a conta simples o deixaria destravado.
- **Painel:** `_exigir_fora_da_janela_baixada` recusa descartar, trocar a data e
  tirar do calendário um desafio cujo dia está na janela (`dia_ja_baixado`, 400),
  antes de qualquer escrita. O `dt_hoje` de `descartar` e `desagendar` deixou de
  ser opcional. A página espelha a regra: no lugar dos botões, a nota 🔒 com a
  data em que a curadoria volta a valer.
- **Job:** `compactar_fila.remanejar` ganhou `dt_fim_janela_baixada` (obrigatório,
  sem padrão): nenhum doador sai de dentro da janela. O `SQL_MOVER_O_DIA` ganhou a
  mesma condição como rede do banco.
- ⚠️ **Só a ORIGEM é travada.** Tapar um dia VAZIO da janela com um desafio de
  fora dela (agendar da reserva, compactação, geração) continua permitido:
  ninguém tem aquele dia guardado, e recusar deixaria um dia em branco no app.

**Por que o fim de hoje basta**, se um aparelho pode ter sincronizado há dias: o
fim da janela só anda para a frente. O que alguém baixou ontem estava entre os
próximos de ontem, que hoje são passado, hoje, ou estão entre os próximos de hoje,
desde que nada saia de dentro da janela, que é o que a regra garante.

**Alternativas consideradas.** Avisar no app quando o envio volta 400 (a pessoa
ao menos saberia): não conserta a troca de data, que é aceita, e transforma um
erro de operação em mensagem para o usuário. Travar também o DESTINO (nenhum
movimento para dentro da janela): deixaria em branco um dia que poderia ser
tapado sem risco. Só registrar a regra no roteiro: depende de o dono lembrar dela
a cada curadoria.

**Cadeados.** `tests/unitarios/test_janela_baixada.py` (25 casos): a regra pura,
o filtro igual ao do `/proximos`, o `MAX` de nada, a recusa das três ações de
hoje a D+3, o D+4 livre, o buraco que estende a janela, tapar por dentro, a
página, a compactação, a rede do `UPDATE` e as duas rotas que desenham o dia.
Sete mutações (tirar cada guarda, a extensão pelo buraco, a rede do banco, o
espelho da página, destravar hoje) foram todas pegas.

## 2026-10-10 — O servidor é o dono do XP do DESAFIO, a nota perde os tetos, e a dica vira por tentativa

**Contexto.** Relato de produção: a usuária @bk3hxjtv resolveu o desafio com 2
dicas, e `desafio_dia.tb005_poder_consumido` estava vazia - de todo mundo, sempre.
A causa é do app: a dica sai com o `co_evento` da partida, que só existe depois da
1ª leva (no instante do objetivo), e o envio desiste em silêncio quando ele é nulo.
O XP não foi afetado (vale a contagem que o app manda na resolução). A conversa que
seguiu reformulou a nota. ⚠️ **O registro completo, com números, simulações e as
citações do dono, está em `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzo**,
e as tarefas em `arena-sagaz-frontend/specs/009-desafio-do-dia/tasks.md`, Phase 7
(T102 a T115). Branch `dica-por-tentativa-xp-servidor` nos dois repositórios.

**Decisão (o que toca a API).**
- **O XP do desafio passa a ser calculado SEMPRE pelo servidor**, que prevalece
  quando diverge. Hoje `_pontuacao_que_vale` devolve a pontuação do app quando a
  sessão bate (`servico_envio.py`, citando a D-05). A D-05 fica **delimitada**: o
  app tem a palavra final sobre **resolvido**; o número é do servidor. ⛔ O XP das
  partidas normais não muda.
- **Pesos 50/15/20/15** (tentativas · tempo · dicas · mérito; eram 30/30/15/25) e
  **réguas sem teto** `q(x) = 1/(1 + k·(x − x₀))`: tentativas `1/n`, dicas
  `2/(2+d)` sobre **todas as dicas de todas as tentativas**, tempo em múltiplos do
  piso com `k = 0,5`. `nu_tempo_teto_ms` sai da nota.
- **Pesos e constantes vêm com o desafio publicado** (campos aditivos), de uma
  régua versionada por **vigência** (proposta; a modelagem vai ao dono antes da
  `0030`). Por vigência porque apontar desafios existentes seria `UPDATE`, e
  `test_migracoes_aditivas` não permite.
- **Teto de 2 dicas por TENTATIVA** em `registrar_dica` (era por dia).
- **A `tb005` tem de ser preenchida** (decisão do dono). ⚠️ Proposta inicial: pelo
  servidor, a partir de `partida.qt_usos_poder` - **implementada e DESFEITA no mesmo
  dia**: o dono decidiu que ela é preenchida **pelo app**, como o desenho original
  previa (*"Não quero gambiarra da tabela sendo preenchida com dados que já estão
  sendo enviados para o servidor junto às tentativas/partidas"*). O conserto é no
  app (o `co_evento` nasce no início da partida); a API só ganhou o teto por
  tentativa. Prova no `des`: `scripts/conferir_dica_por_tentativa_t108.py`.
- **A partida abandonada com ≥ 1 lance conta como tentativa**, sem consolo (veredito
  próprio no envio).
- A resposta do `POST .../resolucao` passa a devolver o XP do servidor (aditivo) -
  confirmado pelo dono (R5), como a abandonada sem consolo (R3).
- **A régua no banco (migração `0030_regua_da_nota`, aprovada pelo dono):** cabeçalho
  `desafio_dia.tb904_regua_nota` (versão + `dt_inicio_vigencia`) e detalhe
  `tb905_parcela_regua_nota`, **uma linha por parcela** (pedido do dono, para poder
  ter mais ou menos parcelas), com `nu_tipo_xp` da `tb901` existente, peso, forma
  (`linear` · `hiperbolica` · `merito`), `vr_x0` e `vr_escala` (escala = 1/k, exata).
  Versão 1 (a régua de 04/10) desde 01/09/2026; versão 2 (a §8zzo) do **dia seguinte
  à aplicação**, em UTC, calculado na própria migração. Versão do app: **1.3.1** nas
  duas lojas (a revisão iOS da 1.3.1 foi cancelada pelo dono para levar isto).

**Alternativas consideradas.** Manter o app como dono do número: toda mudança de
fórmula deixaria versões antigas pontuando com a régua velha no mesmo quadro.
Pesos 40/10/30/10: somavam 90% e empatavam de novo os dois casos reais (21,81 ×
21,80). XP decimal no quadro: recusado pelo dono; o desempate já é pelo tempo.
Contar só as dicas da tentativa que resolveu: recusado - a ajuda continua custando.

**Motivo.** A régua de tentativas `(n − 1)/3` zerava na 4ª: 9 tentativas valiam o
mesmo que 4, e @2smgkp2h (9 tentativas, 0 dica) empatou com @bk3hxjtv (2
tentativas, 2 dicas) em 25. Com a régua nova: 22 e 23.

## 2026-10-10 (2) — A nota do desafio lida da régua do banco (T103 a T106)

**Contexto.** Com a `0030` no banco, faltava o código que a lê: o servidor como dono do
XP do desafio (T103), a régua publicada com o desafio (T104), a resposta do envio com o
número do servidor (T105) e a estimativa do app com a mesma régua (T106, no frontend).

**Decisões técnicas** (dentro do que o dono decidiu na §8zzo/§8zzq do frontend):

- **Um módulo só entende a régua**, `api/desafios/regua_da_nota.py`: agrupa as linhas da
  `vw905` em versões (recusa a que não soma 1,000), escolhe a **vigente no `dt_dia` do
  desafio** e aplica as curvas. O envio e a publicação usam a mesma função de vigência -
  e por isso o servidor **lê todas as versões e escolhe em Python**, em vez de repetir a
  regra num `WHERE`. A consulta mora no módulo porque dois repositórios a usam.
- **O tempo é medido em múltiplos do piso** (`x = t / piso`), e a conta é feita em ms
  com uma divisão só (`(t − x0·piso) / (escala·piso)`): a régua 1 dá exatamente o número
  antigo `(t − piso)/(teto − piso)`, sem resíduo de duas divisões.
- **A forma da curva é conferida ANTES da conta**: dentro de `x0` toda curva dá 1, e uma
  forma desconhecida passaria calada na resolução perfeita. Achado pelo teste do app.
- **A direção do catálogo virou conferência** nas três parcelas de sessão: as curvas só
  descem, e um catálogo dizendo `maior_melhor` é conflito de dados (`MedidaInvalida`).
  Até ali ela era aplicada (`1 − fração`).
- **`pontuacao_do_extrato`** (soma do extrato, `ROUND_HALF_UP`, 12..30) substituiu
  `pontuacao_com_a_sessao_do_servidor` (T085zf): o servidor recalcula sempre, então a
  correção "só das contagens" deixou de existir. O extrato é montado **antes** de gravar
  a resolução, porque o `nu_xp` é a soma dele.
- **Divergência entre a estimativa do app e o servidor vai para o LOG**, e não para
  `co_auditoria`: essa coluna é do avaliador de lances (`job/auditoria.py`) e diz se os
  LANCES cumprem; uma estimativa diferente não é suspeita (sessões diferentes, ou a
  1.3.0 com a régua antiga).
- **Régua faltando é 500 (`ReguaDaNotaInvalida`), e nunca 400**: o app trata 400 como
  "desista", e a pessoa perderia a resolução por um defeito do servidor.
- **`dicas_usadas` sem `le=2`** no modelo do envio: com 2 dicas por tentativa, a 1.3.1
  manda 3 ou 4, e o 422 faria a fila descartar a resolução.
- **A resposta traz `pontuacao`** (aditivo): o `nu_xp` gravado, inclusive no reenvio.
- **Vetores da nota** (`contratos/vetores-nota-desafio.json`, duas cópias, gerados por
  `scripts/gerar_vetores_nota.py` com os `esperado` da conta do servidor): a régua vai
  DENTRO de cada vetor, e o gerador recusa caso a menos de 0,000001 do meio do
  arredondamento (Decimal × double). Dart e Python bateram nos 16 casos de primeira.

**Alternativas consideradas.** Escolher a versão vigente no SQL (`ORDER BY ... LIMIT 1`):
duplicaria a regra, que a publicação também precisa. Gravar a divergência em
`co_auditoria`: misturaria dois significados numa coluna que o painel conta. Manter a
direção aplicada pelo catálogo: as curvas novas não são "1 − fração", e a inversão
ficaria escrita duas vezes.

**Motivo.** O dono decidiu que o servidor é a fonte da verdade do XP do desafio e que os
pesos e as constantes vêm do desafio publicado (§8zzo, decisões 7 e 8; R5 na §8zzq).

## 2026-10-11 — A partida abandonada vira tentativa, sem consolo (T110)

**Contexto.** O dono decidiu (§8zzo, decisão 5; R3 da §8zzq, no frontend) que a partida
de desafio largada no meio, com pelo menos 1 lance, **conta como tentativa** e **não paga
consolo**. Até a 1.3.0 ela era só a chama: o app gravava a partida `abandonada` pelo log
e não mandava envio nenhum.

**Decisões técnicas:**

- **Veredito próprio, `abandonada`**, no `EnvioDeResolucao`. Com `tentativa`, o
  servidor pagaria os 10 do consolo a quem saiu na primeira jogada. Em
  `registrar_resolucao` ela grava a tentativa (o `DO UPDATE` completa, com o tempo
  jogado, a linha que a dica tinha criado com tempo zero) e confirma - sem consolo, sem
  resolução, sem crédito. A contagem de `SQL_SESSAO_NO_SERVIDOR` e do `meu-dia` já
  contava a linha com `nu_tempo_ms > 0`, e não mudou.
- **`meu-dia` ganhou `consolo`** (aditivo, `SQL_TEM_CONSOLO`, pela `vw004` e pelo
  `co_tipo_xp`): o app não consegue mais deduzir o consolo de `tentativas`, porque
  "fechou uma e não resolveu" deixou de querer dizer "ganhou os 10".

**Alternativas consideradas.** Mandar a abandonada como `tentativa` com um campo extra:
um servidor que ignorasse o campo pagaria o consolo. Deixar o app deduzir o consolo:
ficaria errado no dia em que a pessoa larga e depois resolve.

**Motivo.** Fechar a brecha de sair antes de perder, que com a parcela de tentativas a
50% (régua 2) viraria estratégia, sem transformar sair em XP (§8q).

## 2026-10-11 (2) — O conserto da vigência da régua: `0031` e `0032`

**Contexto.** A `0030` entrou no `prd` em 11/10/2026, às 01h03 UTC, antes do código que
a lê, e a data calculada ("o dia seguinte") pôs a versão 2 da régua valendo desde
12/10. O dono decidiu (§8zzr, no frontend) que a régua nova vale da **liberação da
1.3.1 nas lojas**, e não do deploy: entre um e outro a 1.3.0 continua em campo,
estimando com os números da versão 1.

**Decisões técnicas:**

- **Duas migrações, só `INSERT`.** A `0031_regua_antiga_ate_liberar` insere a versão 3
  (os números da 1) desde **13/10/2026**, data fixa: 12/10 já é da versão 2, e a
  `un001_inicio_vigencia` não deixa repetir o dia. A `0032_regua_nova_na_liberacao`
  insere a versão 4 (os números da 2) desde `GREATEST(amanhã em UTC, 14/10/2026)`.
- **O piso de 14/10 na `0032`.** Aplicada antes de 13/10 (o `des`, onde as duas entram
  juntas), sem o piso ela nasceria em 12/10, antes da versão 3; pela regra da
  vigência, a 3 venceria para sempre, sem erro nenhum. Em 12/10 o `INSERT` bateria na
  `un001`. No `prd` o piso não decide: a liberação vem dias depois.
- **No `prd`, a `0031` sobe pelo NOME da revisão**: com a `0032` no repositório,
  `upgrade head` aplicaria as duas. O deploy não roda migração (só `uvicorn`), então
  ter a `0032` na `main` é seguro.
- Os nomes cabem na `alembic_version.version_num` (`VARCHAR(32)`); um caso confere.

**Alternativas consideradas.** `UPDATE` da vigência da versão 2: o cadeado de migração
aditiva proíbe, e apagaria a história do banco. Uma migração só, com as versões 3 e 4:
a 4 teria de nascer no dia do deploy, e não no da liberação, que depende da revisão
da Apple. Deixar a data da `0032` sem piso e confiar na ordem de aplicação: o `des`
já estaria errado hoje.

**Motivo.** O número que a pessoa vê na 1.3.0 e o que o servidor grava continuam o
mesmo até a 1.3.1 chegar a ela. Passo a passo em `docs/runbook-migracoes-desafio.md`.

## 2026-10-11 (3) — O `meu-dia` devolve as parcelas gravadas da resolução (T111)

**Contexto.** O servidor é a fonte da verdade do XP do desafio (§8zzo, decisão 7), e o
app mostra o número na hora como ESTIMATIVA. Perguntado sobre o que a tela de
resultado faria com as parcelas quando o número do servidor viesse diferente, o dono
pediu (§8zzs, no frontend): *"Não é possível que os dados do servidor desçam para o App
e corrijam o dado 'errado', para que as parcelas corretas sejam exibidas?"*

**Decisões técnicas:**

- **`primeira.parcelas` no `meu-dia`** (aditivo): as linhas de `tb004_xp_desafio` da
  resolução somadas por `co_tipo_xp` (`SQL_PARCELAS_DA_RESOLUCAO`, pela `vw004`), só
  as que somam a pontuação: `base`, `tentativas`, `tempo`, `dica`, `merito` (o mérito
  tem uma linha por feito). `medida`, `consolo` e `ajuste` ficam de fora.
- **`float`, e não `Decimal`**, no corpo: o Pydantic serializa `Decimal` como texto no
  JSON, e o app leria uma string onde espera número.
- **Só no `meu-dia`, e não na resposta do `POST .../resolucao`**: o app relê o
  `meu-dia` depois de subir a fila (com rede) e na próxima leitura (sem rede) - um
  caminho só. A `pontuacao` da resposta (T105) continua lá, sem consumidor no app.

**Alternativas consideradas.** Esconder as parcelas quando o total do servidor
diferisse (a regra do hub em `detalhamento_xp.dart`): ficou só como reserva, para um
servidor que não mande as parcelas. Mandar as parcelas também na resposta do envio:
dois caminhos para o mesmo dado.

**Motivo.** A tela de resultado mostra a conta, e a conta tem de ser a que valeu.

## 2026-10-11 (4) — A resposta do envio diz se a resolução é DESTA partida (T112)

**Contexto.** O aparelho credita o XP do desafio na hora, com a estimativa, e o
servidor credita o número dele (§8zzo, decisão 7). Os dois se acertam por
`GREATEST`, que nunca abaixa um total: uma estimativa maior que a do servidor
ficava no aparelho para sempre e subia ao ranking na reconciliação seguinte. O
aparelho passou a corrigir o total quando a resposta chega, e para isso precisa
saber se o servidor creditou POR ESTE EVENTO.

**Decisão.** `RespostaDeResolucao.desta_partida` (aditivo): `True` quando a
resolução nasceu agora, ou quando o reenvio é da mesma partida (a tentativa da
resolução gravada é a deste envio, e a tentativa é única por partida); `False`
quando outra partida resolveu antes; `None` fora da resolução.
`RepositorioEnvio.xp_da_resolucao` devolve `(nu_xp, id_tentativa)`.

**Alternativas consideradas.** Só `ja_existia`: não separa o reenvio de quem
perdeu a primeira resposta (o crédito entrou por ele) da resolução de outro
aparelho (não creditou nada). Devolver o crédito exato do evento também no
reenvio: o crédito de cada evento não é guardado (o `ajuste` é do dia, sem
âncora), e reconstruí-lo exigiria mudança de schema.

**Motivo.** É o mínimo que deixa o aparelho trocar a estimativa pelo crédito
do servidor sem corrigir um crédito que não houve.

## 2026-10-13 — Notificação de reações: o fuso é da PESSOA, e o aviso vai para todos os aparelhos

**Contexto.** O dono teve 1, 2 e 3 reações nos desafios de 10, 11 e 12/10 e não
recebeu nenhum aviso no iPhone. O log do Railway estava verde (`falhas=0`). A
`tb008_notificacao_reacao` mostrou os quatro envios da conta às 9h de Brasília,
com `nu_offset_minuto = 0` e `qt_dispositivo = 1`. A causa estava na
`tb005`: um Android de teste com relógio em GMT, registrado na conta em 02/09 e
nunca mais aberto. O FCM continua aceitando esse token (só recusa depois de
desinstalação ou de ~270 dias parado).

A regra da T079 (RF-DES-074c) usava o meio-dia **de cada aparelho**, mas a
reserva é **uma por resolução** (`un001_notificacao_reacao`). Às 12:00 UTC era
meio-dia só para o Android: o envio saía para ele e a reserva era gravada. Às
15:00 UTC, meio-dia do iPhone, a resolução já não aparecia como pendente, e o
iPhone nunca era tentado. O primeiro relógio a chegar ao meio-dia gastava o
aviso de todos os outros aparelhos da pessoa.

**Decisão** (do dono, nesta data):

1. **O fuso é o da pessoa**: o do aparelho com `dh_atualizacao` mais recente
   que informou fuso. Vem de uma subconsulta (`DISTINCT ON (id_usuario)`) dentro
   de `SQL_PENDENTES`, e não de uma VIEW: só este disparo usa o dado, e objeto
   novo no banco exigiria migração.
2. **Na hora da pessoa, todos os aparelhos dela recebem**, cada um no seu
   idioma. Os tokens mortos são recusados pelo FCM e apagados na mesma passada.
3. **A janela ganhou repescagem**: de 11:30 a 14:30 locais, três execuções por
   fuso. Antes, uma hora pulada pelo cron custava o aviso para sempre, porque no
   dia seguinte o "ontem" já é outro desafio. A reserva continua garantindo um
   aviso só.
4. **O título diz quando a pessoa resolveu**: "O seu desafio resolvido hoje /
   ontem / anteontem" (en: "The challenge you solved…"; es: "El desafío que
   resolviste…"). O desafio vira à meia-noite UTC, 21h em Brasília: quem resolve
   às 23:48 de 12/10 resolveu o desafio de 13/10 e é avisado em 14/10, e para
   essa pessoa foi anteontem. A conta usa a data local da resolução no fuso atual
   da pessoa.

A consulta passou a trazer os pendentes de todos os `dt_dia` que algum fuso pode
querer (`dias_candidatos`), e quem decide se é a vez de cada pessoa é
`deve_avisar_agora`, em Python. O log do Railway mudou de forma:
`dias=[…] fusos=[…] pendentes=N aguardando=M …`, em que `aguardando` conta os
pendentes cuja hora ainda não chegou.

**Alternativas consideradas.**
- *Reserva por aparelho*, cada um ao meio-dia do próprio relógio: muda a
  `tb008` (unicidade e coluna nova) e manda à mesma pessoa avisos em horas
  diferentes. O que o fuso protege é a pessoa, não o aparelho.
- *Mandar só aos aparelhos atualizados nos últimos N dias*, para evitar aviso
  duplicado num iPhone reinstalado: deixado de fora a pedido do dono, por ser
  mais uma regra a depurar quando um aviso não chegar. Volta se aparecer
  duplicata.
- *Manter a janela de uma hora*: descartada pelo risco de execução pulada.

**Motivo.** O fuso existe para não cutucar a pessoa em hora ruim, e a pessoa
está onde está o aparelho que ela acabou de usar. Um aparelho esquecido não pode
decidir a hora nem gastar o aviso dos outros.

**Operação.** Precisa de deploy do serviço de notificações no Railway (ele usa a
imagem da API). Os avisos já enviados não são reenviados: estão na `tb008`.

## 2026-10-14 — O schema `jogo_quatro` e o ingestor do Quatro em Linha (T076, T077 da spec 010)

**Contexto.** O 4º jogo do hub grava a partida e a jogada genéricas como os
outros, e o que é só dele num schema próprio. O desenho foi validado pelo dono no
`data-model.md` §2 da spec 010 (13/10/2026, folha de aval da T003), sem
retificação nos itens do log.

**Decisão.**
1. **A `0033_schema_jogo_quatro`** cria três dimensões (a ação da CPU, o motivo
   de parada da busca, o TIPO do lance), a extensão 1:1 da partida
   (`co_lances_iniciais` como sequência de lances, quem abriu, a preferência do
   "quem começa") e a da jogada (`{tipo, coluna}` + a telemetria anulável), com
   as cinco views. Só acrescenta. Os números das dimensões repetem os dos outros
   schemas para os mesmos significados.
2. **O ingestor** (`_gravar_partida_quatro`, `_gravar_jogada_quatro`) traduz os
   três códigos pelas dimensões **do Quatro** (`acao_quatro`,
   `motivo_parada_quatro`, `tipo_lance_quatro`), e o desconhecido vai ao 9999
   com a string crua em `js_extra`. Dois cuidados que as damas não precisavam:
   `co_lances_iniciais` `None` vira `''` (a coluna é `NOT NULL DEFAULT ''`, e um
   `None` explícito passaria por cima do default), e o tipo de lance AUSENTE vai
   ao 9999 em vez de estourar o `NOT NULL` com 500.
3. **Dois cadeados novos.** `test_migracao_quatro_bate_com_data_model.py` lê o
   `data-model.md` da spec 010 (que escreve as tabelas em markdown, e não em SQL
   como o da 009) e compara colunas na ordem, `ck_quatro_*` e as linhas das
   dimensões. `test_contrato_extensao_quatro.py` confere o que o ingestor grava
   com uma sessão que anota os comandos, e que toda ação e todo motivo de parada
   que o **motor do app** emite tem linha na `0033` (lido do código do motor, e
   não de uma lista).

**Alternativas consideradas.** Estender o cadeado da spec 009 para ler os dois
documentos: descartado, porque os formatos são diferentes, e um leitor para os
dois seria mais difícil de conferir que dois leitores curtos.

**Operação.** A `0033` vai ao `des` antes do push (T078): o push do backend é
deploy, e o `des` passa a acompanhar a branch `jogo-quatro` só depois de a
migração estar aplicada (R-26 da spec 010).

## 2026-10-20 — O juiz do Quatro em Linha: predicado por prefixo e medidas da pessoa (T112 da spec 010)

**Contexto.** O Quatro em Linha é o primeiro jogo cujos tipos de desafio usam
**predicado** (`quatro_perdeu`, em "Segure o Magno", "A única coluna" e
"Bloqueie as ameaças"). O avaliador de chegada já previa predicados, mas como
respostas **fixas** para a fita inteira, e nenhum tipo em produção os usava. O
juiz avalia a chegada a cada lance da pessoa e para no primeiro em que ela vale:
com `quatro_perdeu = false` no meio da partida, "não perca" valeria no 1º lance,
e quem abandonasse no 2º teria "segurado o Magno". É a armadilha do
`damas_sobreviver` (§8k-10), que lá foi fechada com um piso de lances.

**Decisão.**
1. **Respostas de predicado por prefixo.** `julgar` (`motores/nucleo/
   medidor_por_fita.py`) ganha `predicados_ate(quantos)`, irmã de `medir_ate`,
   que vence as respostas fixas quando as duas respondem o mesmo nome. Genérica:
   o núcleo continua sem conhecer jogo nenhum, e as chamadas antigas não mudam.
2. **`quatro_perdeu` sem resposta (`None`) antes do fim.** `True` quando o
   adversário venceu, `False` quando a partida terminou sem isso, e `None`
   enquanto não terminou; `comparar(None, "igual", False)` é falso, então "não
   perca" só vale no fim. O campo do motor (`perdeu`, nos vetores da T106)
   continua booleano: o filtro é de quem responde o predicado.
3. **As medidas do fim são da pessoa.** `vitoria_diagonal`,
   `linhas_no_lance_final` e `maior_linha` valem 0 quando ela não venceu: a
   linha de cinco do adversário não entra no extrato dela. Nas chegadas elas
   sempre vêm com `vitoria`, então nenhum objetivo muda.
4. **O juiz lê a posição pelo árbitro** (`MotorQuatro.de_dado`), e confere que
   o jogador do desafio é quem tem a vez na posição publicada; o contrário é
   dado inválido, e não "não cumpriu".

5. **O lance do adversário que ENCERRA a partida também é avaliado** (T113,
   achado pela modalidade-sonda). O `julgar` só olhava os lances da pessoa, e o
   fim pode cair num lance do adversário: o empate que ele fecha na última casa,
   ou (no Pop Out) a peça que ele tira e forma a linha de quem resolve. Sem
   isso, quem segurou o Magno até o empate não cumpriria nunca. É uma porta
   opcional, `terminou_ate(quantos)`, que só o Quatro passa: as damas e o
   Pontinhos ficam com a regra de sempre (nenhum tipo deles em produção usa
   cláusula que só vale no fim; as medidas deles mudam nos lances da pessoa).

**Alternativas consideradas.** (a) Um piso de lances, como nas damas: no Quatro
o número de lances até o fim não é conhecido na publicação. (b) Um predicado
novo, `quatro_segurou` ("terminou e não perdeu"): mudaria o nome nos vetores da
T106 e no motor espelhado, que carimba o executável, por um ganho que o `None`
já dá. (c) Uma cláusula `OU` (vitória ou empate): fora do vocabulário fechado
de propósito (a fronteira entre publicar dado e publicar código).

**Consequência no app.** O acompanhamento do desafio (`lib/core/desafios/`)
recebe os predicados do desafio como respostas fixas, e só avalia os lances da
pessoa; o Quatro precisa das mesmas duas portas, o predicado por prefixo e o
lance que encerra (T127, T129 da spec 010).

## 2026-10-20 (2) — Os dez tipos do Quatro em Linha entram no job FORA DO AR (T115 da spec 010)

**Contexto.** A T115 pedia os dez tipos `quatro_*` em `job/tipos_de_desafio.py`
e as medidas de saída no editorial. Mas um tipo em `RECEITAS` é publicável, e
os cadeados do job cobram de todo tipo publicável o **vetor de verificação**
(`test_todo_tipo_com_receita_TEM_vetor`) e a **frase declarada no app**
(`test_todo_tipo_do_gerador_tem_frase_declarada`, mais a trava
`exigir_frase_do_feito`). Nenhum dos dois existe ainda para o Quatro, e R-22 da
spec diz que um tipo só ganha receita depois de passar na régua.

**Decisão.**
1. **Dois dicionários irmãos, fora do ar:** `RECEITAS_FORA_DO_AR`
   (`job/tipos_de_desafio.py`) e `EDITORIAL_FORA_DO_AR` (`job/editorial.py`).
   Promover é **mover** dos dois para `RECEITAS`/`EDITORIAL` na mesma resposta,
   como em `tipos_propostos.py`. `tests/unitarios/test_receitas_do_quatro.py`
   aplica a eles os cadeados dos tipos no ar e confere cada tipo contra
   partidas reais dos vetores da T106.
2. **Sem vocabulário novo.** "Atingido" é `igual 1`; a "janela até o fim" é a
   janela `partida` com o predicado nulo antes do fim (T112).
3. **O N do `quatro_encostadas` é relativo** (`a_mais`), traduzido em
   `parametros_efetivos(..., encostadas=E)`. A porta nova só age quando
   `encostadas` vem; o Pontinhos e as damas nunca a passam, e a saída deles é a
   de sempre (caso de teste).
4. **Medidas de saída:** `pecas_encostadas` em faixa de `E` (as encostadas da
   pessoa na posição publicada) a `E + 4` (`ENCOSTADAS_PARA_NOTA_CHEIA`), ou ao
   alvo no `quatro_encostadas`; peso 1,000, e 0,600 + 0,400 de economia de
   lances no `quatro_vencer_em_n`. O resto com peso zero.
5. **`co_versao_minima = 1.4.0`** (`VERSAO_MINIMA_DO_QUATRO`) nos dez.

**Alternativas consideradas.** (a) Pôr em `RECEITAS` e escrever os vetores de
verificação já: o `vetores_verificacao_test.dart` do app monta o medidor de
cada `co_jogo` dos vetores, e ficaria vermelho até a T127 (o medidor do app).
(b) Pôr em `tipos_propostos.py`: lá ficam propostas à espera do dono, e estes
já foram aprovados e estão na `tb901` (`0035`). (c) Faixa de encostadas a
partir de zero: pagaria a quem não fez nada a parte que a posição já trazia.

**Motivo.** Os tipos ficam escritos e conferidos sem que a fila possa
publicá-los antes do vetor e da frase, que é a falha silenciosa que as duas
portas existem para impedir. ⚠️ O furo de ordem que isso revela (a T125 precisa
do vetor e do manifesto, que dependem da T127 e da T131 do app) está anotado na
T115 de `specs/010-jogo-quatro-em-linha/tasks.md`.

## 2026-10-20 (3) — As provas do Quatro em Linha: a busca do executável é o oráculo (T116 da spec 010)

**Contexto.** A T116 pede, por tipo, a prova de que uma posição serve ao
desafio: "vença em N" (vitória forçada em N e não em N-1), "segure o Magno" (o
empate existe e a maioria das colunas perde), "única coluna", "sem o meio" (a
vitória existe com a coluna do meio proibida) e "virada" (a heurística favorece
o adversário e a busca prova a vitória da pessoa). O Python não tem busca do
Quatro, e escrever uma seria a segunda escrita que o projeto proíbe (§8zj).

**Decisão.**
1. **A busca é a do executável (`buscar`), e o Python só combina.** A distância
   sai da avaliação decidida (`1000 - lances no fim`), e é a mínima porque a
   busca aprofunda de um em um. Empate provado = motivo `profundidade` com
   avaliação zero. Estourar o teto (2 milhões de nós por pergunta) é "não
   provado", e a posição sai como qualquer outra.
2. **O "sem o meio" é uma árvore E/OU em Python, podada pela busca livre**, em
   vez de ensinar a busca do motor a proibir coluna: isso mudaria `lib/`, o
   carimbo, o espelho do app e a bancada de paridade, para uma pergunta que só
   o job faz. Teto: 8 lances e 400 perguntas (sem teto, uma posição de meio de
   jogo pediu 15.820 buscas).
3. **Um comando novo no executável, `avaliar`** (a heurística, sem busca), para
   a "virada". Mora em `bin/`, e não em `lib/`: o carimbo e o espelho do app não
   mudam. Aditivo, sem subir o protocolo; o Python confere na abertura que o
   executável o declara.
4. **A posição do Quatro usa o formato `sequencia_lances`, o do Pontinhos**, e a
   conferência separa os dois pelo `co_jogo` de dentro da posição
   (`job/posicao_inicial.do_quatro`/`_conferir_quatro`).

**Alternativas consideradas.** Uma busca do Quatro em Python (segunda escrita);
o parâmetro "colunas proibidas" na busca do motor (mexe em `lib/`); estimar a
"virada" pela avaliação da busca rasa (o número depende da profundidade, e não
diria "à primeira vista").

**Achado no caminho.** A 1ª versão do "sem o meio" dizia "a vitória existe, mas
não sem a coluna 4" para uma posição cuja vitória livre levava 11 lances, acima
do teto de 8: o laço nem rodava. Pego por mutação; a vitória longa demais
ganhou motivo próprio. Testes: `tests/unitarios/test_provas_quatro.py` (cada
tipo com uma posição que passa e uma que falha pelo motivo dele; 16 de 16
mutações pegas).

## 2026-10-20 (4) — O autoplay do Quatro, o ramo dele no gerador e a régua em paralelo (T117 da spec 010)

**Contexto.** A T117 pede as posições do Quatro vindas do autoplay Magno × Tex
(RF-QTR-162) e a régua "a Pita resolve, a Cacau não", e a T124b promove só os
tipos que passarem nela. Para a régua medir um tipo, alguém tem de GERAR o
candidato dele - e o gerador só conhecia o Pontinhos e as damas. O ramo do
Quatro em `gerar_candidatos` não estava em tarefa nenhuma; entrou aqui, porque
sem ele a pergunta da T117 não tem resposta.

**Decisão.**
1. **O acervo são PARTIDAS inteiras, e não posições** (`dados/jogo_quatro/
   partidas_de_autoplay_tradicional.json`, 41 KB, viaja no repositório). A
   posição é um prefixo; o resto da partida é a continuação que a prova do
   `quatro_bloquear` lê. 400 partidas jogadas pelo executável (396 distintas;
   o Magno venceu 318, o Tex 56, empates 22), o Magno trocando de cor a cada
   partida, semente fixa por índice: o arquivo é reproduzível byte a byte.
   Script: `scripts/extrair_posicoes_de_autoplay_quatro.py` (~90 s, 8 threads).
2. **No Quatro o preparo é o INÍCIO de uma faixa de seis lances**
   (`gerador.JANELA_DO_PREPARO_QUATRO`): com comprimento fixo a vez seria
   sempre do mesmo jogador, e as aberturas repetidas dariam a mesma posição.
3. **A ordem no laço do gerador**: vitória no 1º lance → recusa; os parâmetros
   passam pela posição (as encostadas `E`); **a prova do tipo (T116) vem antes
   do gabarito**; o gabarito é o de sempre (o Sagaz/Magno contra o adversário
   do dia). Sem recusa por erro do adversário no Quatro (`RECUSA_POR_JOGO` não
   o tem): os descuidos da política ficam marcados no gabarito (`co_acao`:
   `bloqueio_perdido`, `epsilon_aleatorio`...), para a curadoria ver.
4. **Os botões de geração dos dez tipos** no `EDITORIAL_FORA_DO_AR`: os tipos
   julgados no FIM da partida (os três de "não perca" e os que pedem uma forma
   de vencer) têm teto `42 - preparo`; com o teto padrão de 20 o gabarito muitas
   vezes não chegaria ao fim. Palpite de partida, a medir.
5. **A régua do Quatro roda em paralelo** (`PARALELISMO_POR_JOGO["quatro"] =
   "maquina"`), e a vez passa a ser lida por `regua.vez_de(jogador, estado)`,
   que pergunta ao árbitro quando o estado não a carrega.

**Dois defeitos achados no caminho.**
- ⛔ **O `JogadorQuatro` guardava no objeto o processo da 1ª thread** que
  perguntou. Com a régua em paralelo, as oito threads escreveriam no mesmo
  `stdin` e leriam respostas trocadas, sem erro. Agora o processo é pedido à
  thread a cada lance; cadeado em `test_regua_do_quatro.py`.
- ⛔ **O juiz do Quatro custava 11 s por tentativa da régua.** Ele reproduz a
  partida para cada prefixo da fita, e a régua julga a cada lance; 32 dos 35 s
  de três tentativas eram `linhas_alinhadas` varrendo o mesmo tabuleiro. A
  resposta passou a ser guardada por tabuleiro (`lru_cache`; o tabuleiro e as
  dimensões são valores imutáveis), e o mesmo em `casas_de_ameaca`: 35 s → 2,9 s,
  com as mesmas taxas. E o `medir_variantes_do_editorial.py` não passava o
  `co_jogo` à régua: media TUDO em série, inclusive as damas (mesmo resultado,
  mais lento).

**Alternativas consideradas.** Guardar só as posições (perde a continuação do
bloquear); preparo exato (uma cor só); tornar o juiz incremental (mais
invasivo: a memória por tabuleiro resolve sem mudar o desenho); medir a régua
por um script novo (seria a segunda forma de gerar candidato - o medidor de
variantes passou a medir o Quatro pelo `EDITORIAL_FORA_DO_AR`).

**O que falta.** A rodada da régua nos dez tipos é comando do dono
(`medir_variantes_do_editorial.py quatro --com-regua`, dezenas de minutos); a
T124b promove o que cair na escada. Testes: `test_posicoes_de_autoplay_quatro.py`,
`test_regua_do_quatro.py`, `test_gerador_do_quatro.py`.

---

## 2026-10-20 (5) — A régua nos dez tipos do Quatro: três sobem, sete ficam fora do ar (T117 → T124b da spec 010)

**Contexto.** O dono rodou `medir_variantes_do_editorial.py quatro --com-regua`
(11 variantes, 3 dias cada, 1.241 s). É a medição que a T124b usa para promover.

**O resultado**, nas duas perguntas de sempre (a variante gera candidato? o
candidato cai na escada `cacau 0,00-0,20 · pita 0,05-0,45 · tex 0,45-0,85 ·
magno 0,75-1,00`?):

| tipo | variante | candidatos `[d1,d2,d3]` | dias na escada | solução | veredito |
|---|---|---|---|---|---|
| `quatro_encostadas` | `{a_mais: 3}` | ✅ FOLGA `[3,3,3]` | ✅ **3 de 3** | 14,6 | **sobe** |
| `quatro_virada` | `{}` | ✅ FOLGA `[3,3,3]` | ✅ **3 de 3** | 14,8 | **sobe** |
| `quatro_unica_coluna` | `{}` | ✅ FOLGA `[3,3,3]` | ✅ 2 de 3 (o 3º erra por 0,03) | 17,9 | **sobe** |
| `quatro_vencer_diagonal` | `{}` | ✅ FOLGA `[3,3,3]` | ⛔ 1 de 3 (não medido: ver o defeito 1) | 20,3 | fica fora |
| `quatro_bloquear` | `{ameacas: 3}` | ✅ FOLGA `[3,3,3]` | ⛔ 0 de 3 (não medido: ver o defeito 1) | 25,7 | fica fora |
| `quatro_golpe_duplo` | `{linhas: 2}` | ⛔ SEM DESAFIO `[0,0,2]` | ⛔ 0 | 19,0 | fica fora |
| `quatro_linha_de_cinco` | `{tamanho: 5}` | ⛔ SEM DESAFIO `[0,2,3]` | ⛔ 0 (não medido) | 24,2 | fica fora |
| `quatro_segurar_magno` | `{}` | ⛔ SEM DESAFIO `[3,0,0]` | ⛔ 0 (erra por 0,02) | 19,0 | fica fora |
| `quatro_sem_o_meio` | `{}` | ⛔ SEM DESAFIO `[1,1,0]` | ⛔ 0 (fácil: Cacau 0,30) | 9,0 | fica fora |
| `quatro_vencer_em_n` | `{lances: 5}` | ⛔ SEM DESAFIO `[0,0,0]` | - | - | fica fora |
| `quatro_vencer_em_n` | `{lances: 6}` | ⛔ SEM DESAFIO `[1,0,0]` | ⛔ 0 (fácil: Cacau 0,70) | 9,0 | fica fora |

**Decisão (minha, pela delegação de 12/09, `DECISOES-do-dono.md` §8k-0, e pelo
critério que já vale desde 16/09):** sobe quem tem candidato **e** cai na escada
em **2 ou 3 dias de 3**. ⛔ Uma variante NOVA com 1 de 3 não entra - foi o que
recusou o `damas_sobreviver {10, 2}` (entrada de 16/09); a `damas_capturar_multipla
{2,8}` com 1 de 3 ficou porque já estava no ar, e não é precedente para entrar.
A T124b promove `quatro_virada` e `quatro_unica_coluna`; a `quatro_encostadas`
passou, mas por acaso (defeito 1), e sobe ou espera conforme o dono decidir; os
sete restantes continuam em `RECEITAS_FORA_DO_AR` / `EDITORIAL_FORA_DO_AR`.

**Os dois defeitos que a medição mostra** (motivos de `posicao descartada`
agregados por tipo):

1. ⛔ **Nos tipos que pedem um JEITO de vencer, a régua não mediu nada** (correção
   do dono no mesmo dia, depois da 1ª versão desta entrada, que dizia "difícil").
   Os personagens são o **substituto de uma pessoa** em quatro níveis de força, e
   jogam para vencer sem ler o objetivo; a pessoa joga **perseguindo** o
   objetivo. Então "Pita 0 de 10" em *"Vença com cinco em linha"* quer dizer
   "a Pita não fez cinco em linha por acaso", e não "é difícil para a Pita".
   Afeta `vencer_diagonal`, `golpe_duplo`, `linha_de_cinco`, `sem_o_meio`,
   `bloquear` **e também a `encostadas`**, que passou 3 de 3 pelo mesmo acaso
   (para quem persegue o objetivo, ela tende a ser mais fácil do que medido).
   A régua só vale como está onde o objetivo é vencer ou não perder: `virada`,
   `unica_coluna`, `segurar_magno`, `vencer_em_n`. É a lição do 18/09 das damas
   (*"medida com o solucionador errado não é medida"*); o conserto é um
   solucionador que **persiga o objetivo e erre conforme o nível**, medido de forma
   pareada e com controle (`medir_perseguir_vs_vencer.py` como molde) - o único
   que existe hoje (`pontinhos_cadeia_longa`) não tem nível.
2. ⚠️ **O acervo é de partidas que o Magno vence 80% das vezes.** "A posição está
   provada perdida para a pessoa" é o motivo dominante no `golpe_duplo` (29 de
   31) e na `linha_de_cinco` (29 de 36); no `segurar_magno` falta o empate
   provado (108 de 138); no `vencer_em_n` falta a vitória forçada em N (238 de
   359) ou ela vem em outro N (91). São tipos que pedem um lado da posição que o
   sorteio do autoplay raramente entrega.

**Alternativas consideradas.** (a) Subir também a `vencer_diagonal` (FOLGA, 1 de
3): recusada pelo precedente acima. (b) Segurar a T124b até os sete passarem:
recusada - a calibração nunca foi condição de portão (§8c), e pescaria/remedição
correm em paralelo, como na 009. Os sete viram tarefa própria (T124c).

---

## 2026-10-20 (6) — Os textos do Quatro em Linha chegam antes da régua (T131/T131a da spec 010)

**Contexto.** A decisão §8zzz do dono pede todos os textos do Quatro na 1.4.0, mesmo
dos tipos que ainda não passaram na régua: o que exige versão nova do app é TEXTO, e
assim o tipo sobe depois (T124b/T124c) sem outra versão. São nove tipos: a única
coluna foi aposentada (§8zzzl).

**Decisão.** As chaves de objetivo e de feito dos nove entram nos três `.arb`, e as
frases de feito no manifesto `contratos/medidas_do_feito.json` (regerado pelo app);
`contratos/frases_objetivo_pt.json` regerado para o painel. ⚠️ O cadeado
`test_nenhuma_entrada_sobra_sem_tipo` exigia entrada só de tipo em `RECEITAS`; agora
aceita também `RECEITAS_FORA_DO_AR` - a receita existe, só não está no ar -, com dois
casos novos: a entrada adiantada obedece ao jogo e à janela da receita (para o
defeito aparecer hoje, e não no dia da promoção), e são exatamente nove do Quatro com
entrada.

**Alternativas consideradas.** (a) Deixar as frases de feito para quando o tipo
subir: recusada, porque o feito também é texto do app e precisaria de versão nova.
(b) Uma lista à mão de "tipos com texto adiantado" no teste: recusada, porque é o
cadeado de lista escrita à mão que fica verde e cego; o registro fora do ar já diz
quem são.

---

## 2026-10-20 (7) — A virada é o primeiro tipo do Quatro no ar, e o jogo ainda fora do rodízio (T124b da spec 010)

**Contexto.** A régua de 20/10 e o dono (§8zzzl) deixaram só a `quatro_virada` para
subir. Promover é mover a receita e o editorial para `RECEITAS`/`EDITORIAL`, com os
vetores de verificação.

**Decisão.** (1) A virada no ar, com cinco vetores de posição pequena (o vetor prova o
julgamento; a virada é provada na geração). (2) Campo novo `jogador` nos vetores do
Quatro, lido pelos dois julgadores com `+1` por padrão: no Quatro a vez pode ser do J2,
e um caso de cada lado prova que o campo é lido. (3) O jogo continua fora de
`JOGOS_DO_RODIZIO` até a T125: o job não gera Quatro por estar em `RECEITAS`, porque o
jogo vem da data. (4) ⛔ O medidor de variantes recusa medir pelo alvo `no-ar` o tipo no
ar de jogo fora do rodízio (`no_ar_e_fora_do_rodizio`): pelo caminho normal ele mediria
um desafio do jogo da data com o nome da virada, sem erro. (5) O cadeado "todo tipo
publicável tem parâmetros" aprende o tipo sem número na frase (a receita diz: só o
personagem), exigindo o botão próprio de preparo ou teto.

**Alternativas consideradas.** (a) Pôr o Quatro no rodízio já: recusada, a ordem do
dono põe as migrações (T118-T124) e o portão antes da T125. (b) Deixar o caminho de
"tipo em avaliação" aceitar o tipo no ar para medir: recusada, ele existe para o que não
foi publicado, e o publicado exige o vetor. (c) Tirar a virada só do alvo `no-ar` por
lista: recusada, a regra é do jogo fora do rodízio, e vale para o próximo jogo.

## 2026-10-20 (8) — O aparelho e o uso de cada dia: a amostra da adoção nasce no `GET /hoje` (T118 da spec 010)

**Contexto.** A adoção gradual do Quatro no Desafio do Dia (RF-QTR-164a, research
R-23) precisa da fração dos aparelhos com a versão nova, e a versão não era gravada em
lugar nenhum que servisse de amostra. O dono validou duas tabelas no schema `log`
(`tb003_aparelho`, `tb004_aparelho_dia`, §8zzz; `data-model.md` §4 da spec 010). A
T118 escreve a `0036_log_aparelho` e as duas escritas: a leitura do desafio de hoje
(qualquer app, inclusive o 1.3) e o envio diário dos detalhes (só a 1.4).

**Decisão.** (1) A migração é a do documento, coluna a coluna, conferida por
`tests/unitarios/test_migracao_aparelho_bate_com_data_model.py`. (2) O `GET
/v1/desafios/hoje` anota a visita **depois** da leitura e **antes** do 404 (o dia sem
desafio também é um dia visto), e a anotação **nunca derruba o desafio**: qualquer
falha vira log e `rollback`. (3) Os dois cabeçalhos novos da 1.4 são `X-Install-Id`
(UUID **v4**; qualquer outra versão vale como ausente, para ninguém escrever na linha
legada de outra pessoa, que é v5) e `X-Utc-Offset` (minutos à frente de UTC, ±840). A
rota nova é `POST /v1/aparelhos/detalhes` (`api/aparelhos/`), `202`, com as cinco
regras da 0016; sem `X-Install-Id` ela devolve 400 `aparelho_invalido`. (4) **O dia
local**: o fuso do cabeçalho; sem ele (o app 1.3), o da **última partida** da pessoa
(`nu_offset_minuto_j1`, o mesmo relógio da chama); sem nenhum, UTC. (5) A linha legada
é `uuid5(ESPACO_DA_LINHA_LEGADA, "<id_usuario>|<plataforma>")`, com o espaço de nomes
escrito por extenso em `api/aparelhos/regras.py` e travado por teste. (6) **A maior
versão** se decide em Python (`chave_da_versao`: quatro números, porque `"1.10.0" <
"1.9.0"` no texto) e se grava por *compare-and-swap* (`UPDATE ... WHERE co_versao_app =
:versao_lida`, até três voltas), e não pelo `ON CONFLICT ... WHERE` em SQL que o
`data-model.md` §4.3 descrevia: a comparação em SQL seria uma segunda escrita da regra.
(7) Versão fora da forma `1.2.3+4` não é gravada. (8) A exclusão de conta zera o
`id_usuario` da `tb004` (`remover_dados_vinculados`), e a linha fica como amostra.
(9) `ESPACO_APP_DETALHE_MB_ANDROID` e `_IOS` em `api/configuracao.py`, padrão 150,
lidos a cada pedido.

**Alternativas consideradas.** (a) O fuso do 1.3 pelo `conta.tb005` (o dispositivo de
notificação): recusada, ele só existe para quem registrou o token, e a partida é o
relógio que a chama já usa. (b) Comparar as versões em SQL (`string_to_array(...)::int[]`):
recusada pela segunda escrita da regra, e porque o SQLite dos testes não a roda. (c)
Recusar com 400 o `X-Install-Id` ilegível também no `GET /hoje`: recusada, um cabeçalho
de analytics com defeito não pode esconder o desafio de ninguém. (d) Guardar a versão
como texto e comparar texto: recusada pelo `1.10.0`.

**Ordem.** A API nova grava em tabelas que só existem depois da `0036`, e a exclusão de
conta escreve na `tb004`: o push do backend (o deploy do `des`) só vem **depois** de o
dono aplicar a `0035` e a `0036` no `des`. Testes: 108 casos novos (regras, SQL em
SQLite, as duas rotas, a migração contra o documento); 29/29 mutações pegas.


## 2026-10-21 (1) — A conta da adoção e as faixas, sem banco (T119 da spec 010)

**Contexto.** A amostra existe desde a T118 (`log.tb004_aparelho_dia`, uma linha por
aparelho por dia local, inclusive as legadas do app 1.3). Falta a conta que a T120 vai
consultar para decidir os dias do jogo novo: a adoção de uma versão mínima e a faixa de
frequência que ela autoriza (research R-23 da spec 010; limiares ratificados na T003).

**Decisão.** `job/adocao.py`, puro (não lê banco, não escolhe jogo). (1)
`medir_adocao(avistamentos, versao_minima)` recebe os pares `(id_aparelho,
co_versao_app)` da janela e devolve `Adocao(aparelhos, adotaram)` - os **dois** números,
para o log da execução dizer o tamanho da amostra junto com o resultado. Cada aparelho
entra uma vez, com a **maior** versão da janela, comparada por números
(`api.aparelhos.regras.chave_da_versao`, a mesma da T118: uma regra só). (2) A fração é
`Fraction`, exata: 286 de 715 são 40% e já valem 1 em 4, sem depender de arredondamento.
(3) **Sem amostra, a adoção é zero**: nenhum aparelho visto não prova que a versão
chegou (na T120, zero aparelhos na versão passou a ser "o jogo novo não aparece", e não
a faixa mais rara - entrada seguinte). (4) Versão ilegível numa linha: o aparelho conta no denominador e
não alcança a mínima; uma linha legível do mesmo aparelho vence a ilegível, e a ilegível
nunca rebaixa. Versão **mínima** ilegível é `ValueError` (defeito do catálogo). (5)
`frequencia_do_jogo_novo` devolve `Frequencia(um_dia_em=6 | 4 | 3 | None)`, com `None` =
rodízio pleno; o limite inferior de cada faixa entra nela (40% exatos = 1 em 4). Os
limiares (`LIMIAR_UM_EM_QUATRO`, `LIMIAR_UM_EM_TRES`, `LIMIAR_RODIZIO_PLENO`) e os "1 em
N" são constantes nomeadas. (6) **A janela** (`janela_da_adocao`) são os 7 dias
**fechados** antes do dia da execução (`hoje - 7` a `hoje - 1`): o dia de hoje ainda está
sendo escrito, e duas execuções no mesmo dia leriam amostras diferentes.

**Efeito conhecido, aceito.** Quem atualiza do 1.3 para o 1.4 aparece como **dois**
aparelhos por até 7 dias (a linha legada `uuid5` e o código novo `uuid4`): a adoção sai
um pouco abaixo da real durante a transição. É o lado conservador e some sozinho.

**Alternativas consideradas.** (a) Juntar a linha legada e a nova pela conta e pela
plataforma: recusada, esconderia o segundo Android da mesma pessoa ainda no 1.3, que é
exatamente o aparelho que não abriria o desafio. (b) `float` com porcentagem: recusada
pelo `Fraction`, que torna o limiar exato por construção (nenhum caso medido errava com
`float`, mas a garantia deixaria de depender disso). (c) Sem amostra = rodízio pleno, ou
"não decidir": recusadas, um banco vazio ou uma leitura quebrada mandaria o jogo novo a
todo mundo. (d) Incluir o dia de hoje na janela: recusada pela estabilidade entre
execuções.

**Testes.** `tests/unitarios/test_adocao.py`, 39 casos: os limiares dos dois lados numa
amostra de 715 aparelhos com linhas legadas, várias linhas por aparelho e a versão
subindo no meio da janela (285/286, 428/429, 571/572), e em amostras de 5 e 1.000; os
números da tabela escritos por extenso; a comparação `1.10.0` × `1.9.5`; as linhas
ilegíveis; a janela na virada do ano. 13/13 mutações pegas.

## 2026-10-21 (2) — O jogo novo toma dias pela adoção, e a fila antiga não muda (T120 da spec 010, F-7)

**Contexto.** Com a conta da adoção pronta (T119), falta o job usá-la: o jogo do dia
sai de `gerador.escolher_jogo`, rodízio puro pela data entre Pontinhos e damas, e o
tipo, a modalidade e a variante de cada jogo contam `dias // len(JOGOS_DO_RODIZIO)`. A
R-23 da spec 010 pede que a adoção decida **só** os dias do jogo novo, com um cadeado de
365 dias idênticos com adoção zero. Código em produção: o backend publica a cada push.

**Decisão.** (1) **`gerador.JOGOS_EM_ADOCAO = ("quatro",)`**, separado de
`JOGOS_DO_RODIZIO`, que **nunca** recebe o jogo novo: um 3º jogo naquela tupla mudaria
o divisor do rodízio de tipos e poria a fila do Pontinhos e das damas inteira fora de
fase. (2) `escolher_jogo(..., frequencias=)` pergunta primeiro se o dia é do jogo novo;
se não for, devolve **exatamente** a resposta de antes. O dia tomado só deixa de
publicar o tipo antigo daquela vez. (3) **Os dias do jogo novo saem de uma rotação
irracional** (`adocao.dia_do_jogo_novo`): o dia é dele quando a parte fracionária de
`dias × 0,618…` (a razão áurea) cai em `[0, 1/N)`. Um `dias % N == 0` com N par tomaria
sempre os dias do mesmo jogo antigo e, dentro deles, sempre o mesmo resto do rodízio de
tipos (o travamento em fase de 10/09/2026). Medido em 3.650 dias: 1/N dos dias, metade
pares e metade ímpares, cada tipo do Pontinhos (7) e das damas (4, e 16 com as
modalidades) perde a mesma parte, e dois dias seguidos nunca saem. (4) **Zero aparelhos
na versão = o jogo novo não aparece** (`adocao.NAO_APARECE`): é o dia em que o backend
vai ao ar antes de o app chegar às lojas, e é o que o cadeado de "adoção zero" pede;
basta um aparelho para o 1 em 6 valer. (5) **O pleno é 1 em 3 pela mesma regra**, e não
o jogo entrando no rodízio, pelo motivo do item 1. (6) A vizinhança vale para o jogo
novo (vizinho dele devolve o dia ao rodízio antigo), um jogo do rodízio passado como
novo é `ValueError`, e dois jogos novos ao mesmo tempo começam a janela em pontos
diferentes da volta. (7) **A amostra é lida UMA vez por execução** (`ler_frequencias`
em `job/__main__.py`, `RepositorioDoJob.avistamentos_da_adocao`, sem filtro de
`ic_legado`), vira uma linha no log e no resumo (*"quatro (>= 1.4.0): 2 de 5
aparelhos (40.0%) entre 2026-10-14 e 2026-10-20 -> 1 dia em 4"*) e o **mesmo** objeto
vai a `cobrir_um_dia` e, por ele, a `gerar_candidatos`, que escolhe o jogo de novo por
dentro. (8) A versão mínima do jogo é a menor `co_versao_minima` das publicações dele
no ar (`versao_minima_do_jogo`, lida do editorial). (9) Uma falha na leitura da amostra
**sobe**, como as outras leituras do começo da execução: uma "adoção zero" calada
tiraria o jogo novo do ar para sempre.

**Consequência, hoje.** No `des` e no `prd` nenhum aparelho tem a 1.4.0 (o app é
`1.3.1+16`), então a faixa é "não aparece" e a fila é a de antes. O Quatro passa a
tomar dias sozinho quando o primeiro aparelho com a 1.4.0 abrir o desafio. O medidor de
variantes continua sem medir a virada pelo alvo `no-ar` (`no_ar_e_fora_do_rodizio`),
agora de forma permanente: ele não passa faixa ao `escolher_jogo`.

**Alternativas consideradas.** (a) Pôr o Quatro em `JOGOS_DO_RODIZIO` no pleno:
recusada pelo item 1. (b) `dias % N`: recusada pelo travamento em fase. (c) Um sorteio
pela semente do dia: idempotente também, mas com intervalos irregulares (dois dias
seguidos possíveis) e sem a garantia de distribuição igual. (d) Contar a vez do jogo
novo pelas aparições dele: depende da faixa de cada dia passado, que muda com a
adoção. O tipo do Quatro segue `escolher_tipo` como os outros: os dias dele não têm
período, então o rodízio de tipos não trava. (e) 1 em 6 já com zero aparelhos (a
tabela da T003 ao pé da letra): recusada pelo item 4.

**Testes.** `tests/unitarios/test_adocao_nao_muda_a_fila.py` (43 casos: as funções de
antes copiadas, com a tupla e o divisor por extenso; 365 dias × 4 vizinhanças × 3
formas de "sem jogo novo" iguais; com o jogo novo no ar, todo dia que não é dele igual,
inclusive o tipo; a ligação no job) e `test_adocao.py` (64, com a regra dos dias).
18/18 mutações pegas.

## 2026-10-21 (3) — Forçar o jogo novo no `des`, e o portão por jogo (T121 da spec 010)

**Contexto.** Com a adoção decidindo os dias do jogo novo (T120), o Quatro só entra na
fila quando houver aparelho com a 1.4.0, e nenhum há. A fase 4a precisa de um desafio
do Quatro no `des` agora (T125) e de um portão que o confira (T126, R-24 da spec 010):
`scripts/conferir_portao_t050.py` só sabia conferir o desafio de hoje, e exigia que os
jogos publicados fossem exatamente Pontinhos e damas.

**Decisão.** (1) **`rodar_job_local.py --forcar-jogo quatro`** só aceita jogo de
`gerador.JOGOS_EM_ADOCAO` e é recusado com `--ambiente prd` **antes** de qualquer outra
coisa (nem a confirmação o libera, nem a URL do `prd` é lida). (2) **Nenhum caminho novo
no gerador**: o script entrega ao job a faixa `Frequencia(um_dia_em=1)` no lugar da adoção
lida (`principal(frequencias_forcadas=)` → `_executar_com_banco` → `executar`, que pula
`ler_frequencias` e escreve "FORCADA" no log e no resumo). "1 dia em 1" é a janela
inteira da regra dos dias, e a vizinhança faz a alternância (Quatro, antigo, Quatro). O
Railway chama `principal()` sem argumento, e nenhuma variável de ambiente leva a faixa:
a fila de produção não tem como recebê-la. (3) **`conferir_portao_t050.py --jogo quatro`**:
(a) exige o jogo pedido, no formato dele (`FORMATO_POR_JOGO`, `sequencia_lances`) e com
modalidade; (c) confere o desafio publicado mais próximo de hoje daquele jogo
(`_dia_conferido`), pela rota `GET /v1/desafios/{id}` quando ele não é o de hoje (o envio
da resolução só confere o vínculo desafio-dia, e a escrita é desfeita no fim); a partida
da escrita leva a extensão do Quatro (`partida_do_portao`), com as duas colunas `NOT NULL`
da `jogo_quatro.tb001_partida`: a abertura sai do tamanho da sequência publicada (par =
a pessoa, J1, abriu; contrato `extensao-log-quatro.md` §3), a preferência vai `j1`, e o
`co_versao_motor` é o que o app grava (`dart_1.1.1`, conferido por teste contra
`versao_do_motor_quatro.dart`); (d) soma os cinco cadeados do Quatro (contrato, regras,
medidas, executável, extensão). (4) **Uma mudança sem `--jogo`, de propósito**: (a)
passa a exigir os jogos do rodízio e a aceitar os em adoção (`julgar_jogos_publicados`);
antes era igualdade, e o primeiro desafio do Quatro no `des` deixaria o portão da 009
vermelho para sempre. Jogo estranho (a velha) continua reprovando. As listas do portão
são escritas no script (ele troca a `DATABASE_URL` antes de importar a API) e conferidas
por teste contra as do job.

**Alternativas consideradas.** (a) Uma variável de ambiente para forçar o jogo: recusada,
uma variável esquecida no Railway poria o Quatro na fila do `prd`. (b) Um caminho
"jogo forçado" em `cobrir_um_dia`: recusado, duplicaria a escolha do jogo e o gerador
(que escolhe de novo por dentro) não o veria. (c) No portão, exigir que o desafio de hoje
seja do jogo pedido: recusada, a fila anda uma semana à frente e o portão esperaria dias
por um dado já gravado. (d) Mover o desafio do Quatro para hoje dentro da transação
desfeita: recusada, as leituras correm fora dela e o portão conferiria um banco
inventado.

**Consequência para a T125.** O job só gera dia ainda não coberto; com a fila do `des`
seis dias à frente (21/10), o comando passa a pedir `--dias` = dias cobertos + 4, e não
3. Fumaça contra o `des` em 21/10 (`--jogo quatro --sem-escrita`): roda até o fim, (a) e
(c) reprovam pela falta de desafio do Quatro, (b) e (d) passam.

**Testes.** `tests/unitarios/test_rodar_job_local.py` (8), `test_portao_t050_por_jogo.py`
(29) e dois casos em `test_adocao_nao_muda_a_fila.py`; 20/20 mutações pegas.

## 2026-10-21 (4) — A adoção gradual, inteira: o desenho, as alternativas e o app 1.3.1 (T122, T123 da spec 010)

**Contexto.** O Quatro em Linha é o primeiro jogo do Desafio do Dia que o app em campo
não tem: ele chega na 1.4.0, e a 1.3.1 está nas lojas. Publicar um desafio do Quatro é,
para quem não atualizou, um dia sem desafio. A RF-DES-025/026 (spec 009) pedia que um
jogo ou tipo novo entrasse aos poucos, conforme a versão se espalha, sem ajuste manual;
a busca da R-23 (spec 010) confirmou que nada disso existia: `escolher_jogo` era rodízio
puro pela data, e a versão do app só era gravada para quem já tinha sido barrado
(`desafio_dia.tb007`) e no diagnóstico do motor nativo (`log.tb002`). As peças foram
entrando uma a uma, cada uma com a sua entrada: a amostra ("2026-10-20 (8)", T118), a
conta e as faixas ("2026-10-21 (1)", T119), os dias do jogo novo ("(2)", T120) e o
caminho do `des` ("(3)", T121). Esta entrada junta o desenho e registra a conferência
do outro lado, a do app que não atualizou.

**Decisão.** (1) **Medir com o que já viaja.** A amostra é o `X-App-Version` do
`GET /v1/desafios/hoje`, que o app 1.3 em campo já chama a cada abertura da Home: uma
linha por aparelho por dia local (`log.tb004_aparelho_dia`, migração `0036`). (2)
**Calcular sem banco.** `job/adocao.py`: a fração dos aparelhos vistos em 7 dias cuja
maior versão alcança a mínima do jogo novo, e a faixa que sai dela (não aparece · 1 em 6
· 1 em 4 · 1 em 3), em constantes nomeadas. (3) **Não mexer no que roda.** O jogo novo
mora em `gerador.JOGOS_EM_ADOCAO`, nunca em `JOGOS_DO_RODIZIO`, e nos dias que não são
dele `escolher_jogo` devolve exatamente o que devolvia (cadeado: 365 dias com adoção zero
dão a fila de antes). (4) **Uma leitura por execução**, registrada no log, para duas
execuções do mesmo dia escolherem o mesmo jogo. (5) **Genérico**: vale para qualquer jogo
com `co_versao_minima` acima do que há em campo. (6) **O servidor entrega, o app
decide.** O desafio do Quatro vai a todos pela mesma rota, com `versao_minima_app`
`1.4.0`; o 1.3.1 o lê, confere a compatibilidade (o jogo primeiro), cai na tela de
atualizar e grava o dia impedido, que a chama conta como dia jogado (RF-DES-021/024, já
existentes desde 10/09/2026).

**Alternativas consideradas.** (a) **Force-update para a 1.4.0** no dia do lançamento:
recusada, tiraria o app de quem não atualizou para proteger um desafio por dia; o
force-update fica para contrato quebrado (FR-028 da spec 005). (b) **Filtrar por versão
no servidor**, servindo ao 1.3.1 um desafio de outro jogo no mesmo dia: recusada, seriam
dois desafios do dia, com dois quadros e dois rankings, e "um desafio é publicado uma vez
só" (spec 009, Blocos T a X). (c) **Frequência ajustada à mão** (Remote Config ou variável do
Railway): recusada, a RF-DES-025 pede sem ajuste manual, e uma variável esquecida é a
forma de o `prd` receber o que não devia (a mesma razão da alternativa (a) da T121). (d)
**Esperar 100% de adoção**: recusada, não chega nunca (aparelho parado na gaveta conta). (e)
**Amostra por SDK de analytics**: recusada, o job não lê o Analytics, e a 1.3 em campo
não ganharia um evento novo; a amostra só vê as versões antigas porque vem de uma rota
que elas já chamam.

**Motivo.** O Quatro entra sem que nenhuma versão em campo perca o laço diário: quem tem
a 1.4.0 o joga na frequência que a base comporta, e quem não tem vê a tela de atualizar
naquele dia e não perde a chama por isso.

**A conferência do app 1.3.1 (T122).** `tests/unitarios/test_quatro_num_app_1_3.py`, 6
casos, pela porta HTTP de verdade com `X-App-Version: 1.3.1`: o `GET /hoje` entrega o
desafio do Quatro (montado com a receita, o editorial e a posição reproduzida pelo
árbitro do job, e não à mão) com `versao_minima_app` `1.4.0` e com todos os campos que o
parser da tag `v1.3.1+16` exige sem valor padrão; o `POST /impedido` grava o dia LOCAL
(01h30 UTC de 20/10 = 19/10 no Brasil) com `jogo_desconhecido`/`quatro`, a versão do
CABEÇALHO e a exigida do BANCO, uma linha só na repetição; o ramo do `UNION` de
`recalcular_chama` que lê os dias impedidos, **tirado do código-fonte e não reescrito**,
devolve esse dia; e a sequência 17, 18, (19 impedido), 20/10 dá 4, contra 1 sem ele. O
banco é o SQLite de `banco_de_aparelho_sqlite.py` com a `tb007` na forma da `0021`. Três
mutações (o fuso ignorado, a versão fora do cabeçalho, a subconsulta da versão exigida),
três pegas. ⚠️ **A metade do app** está em
`arena-sagaz-frontend/test/modulos/desafio_do_dia/logica/compatibilidade_test.dart`
(grupo "T122"): a mesma resposta passa pelo parser sem `DesafioInvalido` e cai fora pelo
JOGO, e o par com o Quatro no inventário cabe. Vale para o 1.3.1 porque o parser, a regra
e a camada de dados do desafio são idênticos na tag e no HEAD de 21/10 (`git diff --stat`
vazio). ⚠️ **O que nenhum dos dois prova** é o Postgres (o `UUID`, o `JSONB`, o outro
ramo da chama): isso fica para a T125, com o desafio do Quatro de verdade no `des`.

## 2026-10-21 (5) — O 3º motor na imagem do job (registro da T110 da spec 010)

**Contexto.** O job do Desafio do Dia joga e prova com os motores Dart compilados
("executável prova de que código saiu"), e o Quatro em Linha é o terceiro jogo com motor
espelhado. A T110 (20/10/2026) pôs o motor dele no `Dockerfile.job`; o registro técnico
ficou no guia de produção da spec 010 (`specs/010-jogo-quatro-em-linha/guia-producao.md`
§4), e faltava a entrada aqui.

**Decisão.** O estágio `motor` do `Dockerfile.job` compila `/motor/quatro` (`dart pub
get` e `dart run bin/compilar_servidor_de_lances_quatro.dart`, que carimba o SHA-256 dos
onze arquivos de `lib/`), copia o binário para `/usr/local/bin/servidor_de_lances_quatro`
e o aponta por `ENV MOTOR_DART_QUATRO`. O portão do build é
`RUN python scripts/conferir_motor_dart_quatro.py`, depois dos outros três: as duas
travas da abertura (o carimbo dos fontes e o SHA-256 do contrato lido por `--contrato`) e
os 27 lances da CPU de duas partidas do dono no `des` (15/10/2026), comparados com a
telemetria que o aparelho gravou. `tests/unitarios/test_imagem_do_job.py` tira a lista de
motores do código (`motores/*/jogador_dart*.py`), e um jogo novo com motor entra nele
sozinho.

**Alternativas** (escritas na T123, depois do fato). (a) Uma imagem por jogo: recusada, o job é um só e escolhe
o jogo do dia por dentro. (b) Baixar o binário pronto de um artefato de CI: recusada, a
imagem deixaria de provar que o executável saiu dos fontes que ela carrega. (c) Conferir
o motor só na abertura, em produção: recusada, um motor divergente apareceria como job
`Crashed` às 06h, e não como build reprovado.

**Motivo.** O mesmo das damas e do Pontinhos: o lance do gabarito sai do mesmo código que
o aparelho roda, e uma divergência reprova o build antes de chegar à fila. Na virada nada
muda no console do Railway (o `ENV` vem da imagem); o build fica alguns segundos mais
longo.

## 2026-10-21 (6) — O Quatro faltava nas dimensões do job, e um dia ruim derrubava a execução (T125 da spec 010)

**Contexto.** A 1ª geração do Quatro no `des` (`rodar_job_local.py --forcar-jogo quatro
--dias 10`, rodada pelo dono em 21/10) gerou e mediu o dia 28/10 inteiro (a
`quatro_virada`, com a régua fora da escada na Pita e publicada como a mais próxima) e
caiu no `INSERT`: `fk001_perfil`, `(perfil-b14f0660, quatro, cacau)` ausente de
`desafio.tb903_perfil_dificuldade`. O perfil só lia os contratos das damas e do
Pontinhos; o carimbo dos motores (`tb904`) também não tinha o Quatro, e a `fk002_motor`
recusaria logo depois. Os dois cadeados (`test_regua_e_alvo.py`,
`test_motor_decifravel.py`) listavam `("damas", "pontinhos")` à mão e ficaram verdes.
E um segundo defeito, independente: depois do erro, os dias 29 e 30 e a auditoria
caíram com `InFailedSQLTransactionError`, porque o `except` do laço por dia não desfazia
a transação abortada. Nada ficou gravado no `des` (o dia caiu antes do `commit`).

**Decisão.** (1) `job/perfil.py` lê também `contrato_quatro.json`: uma linha por
mascote, com o `js_perfil` **por modalidade** (no Quatro os números são da modalidade,
e uma modalidade sem garantia de quase perfeição nem oferece o Magno), nos nomes do
pedido ao executável (`para_pedido`). (2) `job/motor.py` ganha `_motores_do_quatro`, na
forma das damas (`dart`, `resumo_do_carimbo`, `contrato`; sem `tflite`). (3) Os
cadeados tiram a lista de jogos do gerador (`JOGOS_DO_RODIZIO` + `JOGOS_EM_ADOCAO`):
`test_todo_jogo_do_job_tem_PERFIL` e `test_todo_jogo_do_job_tem_MOTOR`. (4) O `except`
do laço por dia chama `sessao.rollback()` (protegido: a conexão pode ter caído junto);
cada dia bom já fecha a sua transação em `publicar_desafio`, então nada publicado volta.
Caso: `test_um_erro_do_BANCO_num_dia_nao_derruba_os_SEGUINTES`, com um duplo que imita
a regra do Postgres (erro aborta, só o `rollback` destrava); a mutação sem o `rollback`
reprova.

**Consequência.** A versão do perfil vira `perfil-75d0f148` para os três jogos, porque
ela é o hash de todos os contratos juntos. É inofensivo (os números das damas e do
Pontinhos não mudaram, e as linhas e os desafios antigos ficam com a versão deles), e
está no guia de produção da spec 010 (§4) para ninguém estranhar no `prd`.

**Alternativas consideradas.** (a) Versão de perfil por jogo, para o Quatro não mudar a
das damas: recusada, a versão é UMA por execução do job (`__main__.py` a lê uma vez e a
carimba em todo desafio e medição), e torná-la por jogo mudaria o carimbo de todas as
linhas sem ganho. (b) Gravar as dimensões do Quatro só quando ele entrar no rodízio:
recusada, o jogo em adoção já gera (é para isso que a adoção existe), e a FK o recusa
no primeiro dia. (c) Fechar a sessão e abrir outra por dia, em vez do `rollback`:
recusada por ora, mudaria o desenho de conexão da T049j (a sessão é solta durante a
geração e retomada); o `rollback` resolve o caso com uma linha.

**Lição.** Não é a primeira vez neste projeto que um cadeado com a lista de jogos escrita à mão
fica verde e cego com um jogo novo (ver a memória "jogo novo entra nos cadeados" do
app). Lista de jogos em teste sai de onde o código a declara.

---

## 2026-10-21 (7) — Faltava posição no "Vença em N" e no "Segure": a fase e o orçamento, não o lado (T124c da spec 010, defeito 2)

**Contexto.** A régua de 20/10 (entrada "2026-10-20 (5)") deixou *"Vença {personagem} em
até N lances"* (`quatro_vencer_em_n`) e *"Segure {personagem}: não perca a partida"*
(`quatro_segurar_magno`) sem candidato. Os dois tipos pedem vencer ou não perder, que é o
que os personagens tentam: a régua os mede de verdade, e o que faltava era POSIÇÃO. A T124c
propunha duas saídas, escolher o lado da posição ou um acervo dirigido por tipo, e mandava
medir antes de mexer.

**A medição.** `scripts/medir_fases_das_posicoes_quatro.py` (novo): para cada comprimento de
posição de 8 a 34 lances, até 80 posições distintas do acervo Magno × Tex, o que a busca
PROVA para quem tem a vez, separado pelo lado (o do Magno ou o do Tex na partida de origem).
Antes, um controle: um lance antes do fim de partidas decididas, quem venceu vence em 1 -
**20 de 20**. Depois, 2.160 posições em 105 s. O acervo tem 396 partidas: o Magno vence
318, o Tex 56, e 22 empatam.

| pergunta | 12 a 18 lances (o preparo de hoje) | 22 a 28 lances |
|---|---|---|
| vitória forçada em exatamente 5 lances (9 meios-lances) | 3 de 560 | 39 de 560 (7%); no lado do Magno, 35 de 295 (12%) |
| vitória forçada em exatamente 6 lances (11 meios-lances) | 9 de 560 | 42 de 560 (7,5%) |
| passa na prova inteira do Segure | 17 de 560 (3,0%) | 20 de 560 (3,6%) |

No total, a prova do Segure passa em 4,1% das posições do lado do Magno e em 3,1% das do
lado do Tex: **o lado quase não muda nada**, e a fase muda pouco (de 3% a 6%).

**Decisão (minha, pela delegação de 12/09, `DECISOES-do-dono.md` §8k-0).**

1. O preparo do `quatro_vencer_em_n` passa de **12 para 22** lances, nas duas variantes
   (`{lances: 5}` e `{lances: 6}`). A suposição escrita no editorial, "a vitória em 5 é
   coisa de meio de jogo", estava errada: com 12 a 18 lances as vitórias que a busca prova
   estão a 14-23 meios-lances.
2. `TENTATIVAS_POR_JOGO["quatro"]` passa de **20 para 40** por candidato (de 60 para 120
   posições por dia). É o que resolve o Segure: com 3,6%, 60 tentativas dão ~2 candidatos
   por dia (a régua viu `[3, 0, 0]`), e 120 dão ~4. Cada tentativa custa centésimos de
   segundo nessa fase; o caro (gabarito e régua) só acontece para quem passou na prova, e
   esses são no máximo três.

**Alternativas consideradas.** (a) Escolher o lado da pessoa no sorteio: dobraria a taxa
do "Vença em N" (de 7% para 12%), mas pedia um campo novo no editorial e um parâmetro no
sorteio, e não ajuda o Segure; recusada enquanto o orçamento bastar. (b) Um acervo dirigido
(partidas Magno × Magno, por exemplo, para mais empates): recusada por ora, a taxa de hoje
basta com o orçamento maior, e trocar o acervo desloca a fila de todos os tipos do Quatro.
(c) Mudar o N para caber no preparo antigo: o melhor com 12 a 18 lances é o N=8, com 15 de
560 (2,7%), menos da metade do que o N=5 tem com 22 a 28; recusada.

⚠️ **O que ainda não se sabe:** se os candidatos caem na escada. A régua de 20/10 achou o
`{lances: 6}` fácil (a Cacau venceu 0,70, com um candidato só) e o Segure fora por 0,02. Isso
é a remedição do dono, com `medir_variantes_do_editorial.py <tipo> --com-regua`, que decide
se os dois sobem (2 de 3 dias na escada, como na T124b).

**A remedição, no mesmo dia** (`medir_variantes_do_editorial.py <tipo> --com-regua`, uns
30 s por tipo; o critério de 20/10: candidato e escada em 2 de 3 dias):

| tipo e variante | candidatos `[d1,d2,d3]` | dias na escada | solução | veredito |
|---|---|---|---|---|
| Segure | APERTADO `[3, 2, 2]` | ✅ 2 de 3 (o 1º erra por 0,02) | 18,1 | **sobe** |
| Vença em 5 | SEM DESAFIO `[0, 3, 3]` | 2 de 3, mas o dia 1 sem candidato | 9,0 | fica fora |
| Vença em 6 | APERTADO `[3, 2, 3]` | ⛔ 1 de 3 (os outros dois erram por 0,02) | 10,8 | fica fora |
| Vença em 7 (nova) | ✅ FOLGA `[3, 3, 3]` | ✅ **3 de 3**, o 1º candidato de cada dia | 11,7 | **sobe** |

⚠️ **O gargalo do "Vença em 5" mudou de lugar.** Com o preparo 22 a posição existe (no dia 1,
sete passaram na prova), mas o gabarito joga contra o adversário do dia, que erra, e vence em
2 a 4 lances: abaixo do piso de 9 meios-lances, o candidato cai. Com N=7 a vitória contra quem
erra ainda fica acima do piso. ⛔ Baixar o piso só para este tipo foi recusado: desafio de 1, 2
ou 3 jogadas não merece o nome (critério do dono, §8zzzl).

**Decisão:** sobem o Segure e o *"Vença {personagem} em até 7 lances"*; o 5 e o 6 ficam
documentados no `EDITORIAL_FORA_DO_AR`. A promoção é a mesma da T124b (receita e editorial no
ar, vetores de verificação, as duas fábricas do app).

**Lição.** A frase que justificava o preparo ("é coisa de meio de jogo") era uma suposição
sobre o jogo escrita como fato, e ninguém a mediu até a régua dar `[0, 0, 0]`. O botão de
preparo de um tipo novo sai de uma tabela por fase, e não da intuição sobre o jogo.

## 2026-10-21 (8) — O "Segure" e o "Vença em até 7" no ar, com os vetores (T124c da spec 010)

**Contexto.** A remedição da entrada (7) aprovou dois tipos: *"Segure {personagem}: não perca
a partida"* (`quatro_segurar_magno`) e *"Vença {personagem} em até 7 lances"*
(`quatro_vencer_em_n`, só a variante `{lances: 7}`). Promover é o mesmo gesto da T124b
(entrada "2026-10-20 (7)"): receita e editorial no ar, vetores de verificação, e o app
julgando os vetores com as duas fábricas do Quatro.

**O que mudou.**

1. `job/tipos_de_desafio.py`: as duas receitas saíram de `RECEITAS_FORA_DO_AR` e entraram em
   `RECEITAS`, depois da virada. Fora do ar ficam sete (a única coluna, aposentada, e as seis
   que esperam o defeito 1).
2. `job/editorial.py`: o Segure entrou no `EDITORIAL` como foi medido (preparo 22, só o
   Magno). O "Vença em N" entrou **só com a variante 7**. ⚠️ **O 5 e o 6 não ficaram no
   `EDITORIAL_FORA_DO_AR`**, como a entrada (7) previa: um tipo mora num lado só (o cadeado
   `test_cada_tipo_do_quatro_mora_de_UM_lado_so`), e o tipo agora está no ar. Ficaram
   **comentados dentro do `EDITORIAL`**, com a medição, como a `{caixas: 4, turnos: 2}` do
   Pontinhos que saiu em 12/09 - nada é apagado, e quem quiser reabri-los acha o número ao
   lado.
3. **Onze vetores** (`quatro-vencer-em-7-*` e `quatro-segure-*`, gerados por
   `scripts/gerar_vetores_verificacao.py`, `vetores_do_quatro_de_21_10`), com a posição-base
   da virada. O "Vença em 7" tem o limite dos dois lados (vence no 7º lance: cumpre; no 8º:
   não cumpre), uma vitória cedo, a derrota e um lance depois do fim (`dado_invalido`). O
   Segure tem o empate de tabuleiro cheio, a mesma fita sem o último lance, a vitória da
   pessoa, a derrota, a pessoa como J2 perdendo e uma coluna cheia (`dado_invalido`). As fitas
   longas foram achadas por uma busca e conferidas pelo árbitro (o empate termina em
   `tabuleiro_cheio`; as vitórias, em `alinhou`). O formato do vetor subiu para
   `_vetor_do_quatro`, que os três tipos usam; os vetores da virada saíram byte a byte iguais.

**Por que os vetores do Segure são os que importavam.** É o primeiro tipo do Quatro no ar com
**predicado** (`quatro_perdeu`). Na T124b, tirar as portas do Quatro do juiz do app
sobrevivia, porque a virada não as consulta. Agora dois vetores só existem por elas: o empate
fecha num lance do **adversário** (a porta `terminou_ate`: o juiz tem de avaliar o lance que
encerra a partida, seja de quem for), e a partida sem o último lance responde `None`, que nunca
é `igual false` (quem respondesse `false` no meio daria o desafio a quem abandonasse).

**Alternativas consideradas.** (a) Deixar o 5 e o 6 no `EDITORIAL_FORA_DO_AR` com o tipo no
ar: duas fontes para o mesmo tipo, recusado pelo cadeado e pela regra "promover é mover". (b)
Apagar as duas variantes: recusado ("nada é apagado"), e a medição delas responde a pergunta
de quem um dia quiser um "Vença em 5".

**Prova.** Mutações no Dart (5 de 5 pegas): as portas fora do juiz do teste, a exceção do
lance do adversário que encerra, `quatro_perdeu` falso no meio da partida, `menor_ou_igual`
virando `menor`, e o perdeu medido do lado errado. No Python, 5 de 5: as quatro equivalentes
no juiz e no medidor, e a receita do Segure trocada para `diferente true` (aceitaria o `None`).

**Um cadeado que precisou aprender o predicado.** `test_e_nenhum_tipo_NO_AR_tambem_e_cumprido_por_quem_nao_fez_nada`
(`test_tipos_propostos.py`) quebrou com o Segure: o fixture de quem não jogou só tinha
medidas, e o avaliador recusa predicado sem resposta (`ChegadaInvalida`). Ganhou
`PREDICADOS_DE_QUEM_NAO_JOGOU = {"quatro_perdeu": None}`, a resposta do medidor de produção
antes do fim. É o primeiro tipo da família "aguente" no ar, o caso que o docstring dele
previa, e é ele que pega a 5ª mutação acima.

⚠️ **Lacuna antiga, anotada e não consertada aqui:** nada confere que o `js_chegada` gravado
num vetor é o que a `RECEITAS[tipo].montar(...)` de hoje produz. Mudar uma receita sem rodar
o gerador de vetores passaria calado nos dois julgadores.

## 2026-10-21 (9) — Um jogador que persegue o objetivo do Quatro, e o que ele mostrou (T124c da spec 010, defeito 1)

**Contexto.** Nos seis tipos do Quatro que pedem um jeito de vencer ou de jogar (diagonal,
golpe duplo, linha de cinco, encostadas, sem o meio, bloquear), a régua de 20/10 mediu o
cumprimento por acaso: o personagem joga para vencer e não lê o objetivo. A T124c pedia um
solucionador que persiga o objetivo e erre conforme o nível, medido de forma pareada e com
controle **antes** de ligar qualquer entrada em `gerador.SOLUCIONADOR_POR_TIPO`.

**O que foi feito.** `motores/quatro/perseguir_objetivo_quatro.py` (o irmão de
`motores/damas/perseguir_coroacao.py`) e `scripts/medir_perseguir_vs_vencer_quatro.py`
(retomável, todos os núcleos, saída em `medicoes/`, §8zzzm). Nenhuma regra reescrita: quem diz
se um lance cumpre o objetivo é o medidor de produção (`feitos_quatro.medir` + `avaliar`).
Quatro passos: cumprir agora; não encerrar a partida sem o objetivo; não deixar vitória
imediata ao adversário; a nota do objetivo (uma por tipo). O nível é uma **mistura**: com a
probabilidade do nível (Cacau 0,25 · Pita 0,50 · Tex 0,80 · Magno 1,00), o lance de perseguir;
senão, o lance do motor Dart naquele nível.

**v1 (só a nota) REPROVOU no controle** (30 posições por tipo, contra o Tex): perseguindo
"só vencer", venceu 111 de 174 partidas, contra 140 do Magno. Uma heurística de um lance joga
pior que a busca, e a tabela media isso. **v2:** o lance de perseguir consulta a busca do
executável (teto de 200 mil nós por candidato): com vitória provada em algum lance, escolhe
entre os que vencem o que mais aproxima do objetivo; sem vitória provada, joga o lance do nível,
tirando só os provadamente perdidos. **Controle da v2: 48 de 57 contra 45 do Magno** - passa.

**A v2, 10 posições por tipo** (amostra de direção, e não de veredito; a de 30 é comando do
dono), cumpriu / venceu, contra o Tex:

| tipo | Magno que só vence | Cacau · Pita · Tex · Magno perseguindo |
|---|---|---|
| diagonal | 8 / 8 | 7 · 7 · 7 · 8 |
| golpe duplo | 0 / 8 | 0 · 1 · 0 · 0 (o Magno perseguindo vence 4) |
| linha de cinco | 1 / 8 | 2 · 0 · 1 · 1 (vence 4) |
| encostadas | 5 / 6 | 3 · 6 · 7 · 8 |
| sem o meio (7) | 7 / 7 | 4 · 4 · 5 · 5 |
| bloquear | 3 / 8 | 5 · 5 · 4 · 5 |

**O que isso diz, tipo a tipo.** (a) **Encostadas:** o único com ganho e com escada (o Magno
perseguindo cumpre 8, o que só vence 5). É o candidato a ligar. (b) **Golpe duplo e linha de
cinco:** ninguém chega, nem perseguindo; quem recusa a vitória "do jeito errado" deixa de vencer.
O defeito é da POSIÇÃO: a prova de hoje só diz "o objetivo cabe no tabuleiro", e esses dois
precisam de uma prova de que ele é FORÇÁVEL, como a do "Vença em N". (c) **Diagonal:** sem ganho;
o Magno já vence pela diagonal nessas posições, então a régua de 20/10 media o tipo melhor do que
se supôs. (d) **Sem o meio:** o Magno que só vence cumpre 7 de 7; confirma "fácil e curto", e o
perseguidor não muda isso. (e) **Bloquear:** ganho pequeno e escada plana.

**Alternativas consideradas.** Uma busca dirigida ao objetivo dentro do motor Dart (o terminal
da busca valendo só a vitória que cumpre o objetivo): é o caminho mais forte, mas mexe no motor
espelhado e no executável carimbado; fica para depois da medição de 30, e só para os tipos em que
a v2 não basta. Uma busca em Python: lenta demais para a régua (milhares de decisões por tipo).

⛔ **Nada ligado ainda.** `SOLUCIONADOR_POR_TIPO` recebe `(arbitro, estado)`, sem nível nem
desafio, e a régua chama o solucionador sem nível. Ligar o perseguidor pede mudar essa
interface, e espera a medição de 30 posições.

### A medição de 30 posições (o dono rodou, 147 s) e a decisão por tipo

**Controle: passa** - somando os seis tipos, o perseguidor no nível do Magno perseguindo "só
vencer" venceu 148 de 174 partidas, contra 140 do Magno. ⚠️ A linha do "sem o meio" (19 contra 23)
não é um controle limpo: o filtro da coluna central é do TIPO, e o controle também o sofre. Defeito
do script, anotado; não muda a leitura dos outros cinco.

| tipo | Magno que só vence | perseguindo: Cacau · Pita · Tex · Magno | decisão |
|---|---|---|---|
| diagonal | 0,47 | 0,40 · 0,53 · 0,60 · 0,73 | **ligar** (ganho de 0,27, escada crescente) |
| encostadas | 0,70 | 0,50 · 0,63 · 0,80 · 0,90 | **ligar** (ganho de 0,20, escada crescente) |
| bloquear | 0,33 | 0,33 · 0,47 · 0,50 · 0,43 | não ligar: ganho pequeno, e o Magno abaixo do Tex |
| golpe duplo | 0,00 | 0,00 · 0,13 · 0,03 · 0,13 | não ligar: falta a prova de objetivo FORÇÁVEL |
| linha de cinco | 0,03 | 0,13 · 0,07 · 0,07 · 0,10 | idem |
| sem o meio | 0,96 | 0,79 · 0,75 · 0,83 · 0,79 | não ligar: fácil para todos, a posição é curta demais |

**Decisão (minha, pela delegação de 12/09, §8k-0).** O perseguidor entra como solucionador da
régua e da geração **só na diagonal e nas encostadas**; depois, a régua remede os dois, e quem cair
na escada em 2 de 3 dias sobe como na T124b. A Cacau alta na média (0,40 e 0,50) não reprova: a
régua julga candidato a candidato, contra o personagem do dia, e escolhe o que cai na escada; a
média precisava mostrar ganho e degraus, e mostra. Os outros quatro ficam em `RECEITAS_FORA_DO_AR`,
cada um com o defeito escrito acima, que não é de régua.

### A ligação (no mesmo dia)

O solucionador próprio deixou de receber `(arbitro, estado)` e passou a receber um
`job/solucionadores.ContextoDoSolucionador`: o árbitro, o jogador, a posição publicada, a de
agora, o **nível de quem resolve** (Sagaz na geração, o mascote medido na régua), a semente do
lance, o lance que o motor daria naquele nível e a linha de chegada. A chegada entra por
`solucionadores.com_chegada`, nos dois lugares que conhecem o candidato (a geração e a bancada da
régua), e por isso o `__main__` e o medidor de variantes não mudaram. O arquiteto da cadeia longa
do Pontinhos segue igual, por um adaptador de uma linha. `SOLUCIONADOR_POR_TIPO` ganhou
`quatro_vencer_diagonal` e `quatro_encostadas`, os dois que a medição aprovou. ⚠️ O lance de quem
resolve, vindo de solucionador, continua sem `co_acao` (já era assim na cadeia longa): o teste de
ponta a ponta das encostadas passou a exigir o motivo só nos lances do adversário. Testes novos em
`test_solucionadores.py`; mutações da ligação 4 de 4 pegas (o nível do adversário no lugar do
mascote, a chegada esquecida na bancada e na geração, o registro sem as encostadas). Suíte
3.611 verde.

⬜ **Próximo passo, comando do dono:** a régua dos dois com o perseguidor
(`medir_variantes_do_editorial.py <tipo> --com-regua`); quem cair na escada em 2 de 3 dias sobe
como na T124b.

### A régua com o perseguidor v2, e a v3 (no mesmo dia)

**A régua da v2 (o dono rodou):** diagonal FOLGA `[3, 3, 3]`, mas na escada só em 1 de 3 dias;
encostadas FOLGA, em 0 de 3. Nos dois, quem saiu da faixa foi a **Cacau** (diagonal 0,40 e 0,50;
encostadas 0,80, 0,30 e 0,30, com teto 0,20). **A causa era do desenho:** na v2 o lance de quando o
nível NÃO persegue também passava pelos filtros (cumprir agora, não encerrar sem o objetivo, não
entregar a vitória), e esses filtros são competência - a Cacau virava uma jogadora atenta.

**v3:** o lance do nível sai **cru**, com os erros dele; filtros e prova só no ramo de perseguir. O
Magno (que persegue sempre) e o controle não mudam. **Medição pareada da v3** (30 posições, 46 s):

| tipo | Cacau (0-0,20) | Pita (0,05-0,45) | Tex (0,45-0,85) | Magno (0,75-1) |
|---|---|---|---|---|
| diagonal | 0,07 | 0,27 | 0,50 | 0,73 |
| encostadas | 0,23 | 0,30 | 0,77 | 0,90 |

Teste novo (o lance cru sai mesmo sendo a vitória do jeito errado); a mutação que devolve o filtro
ao lance cru é pega. ⬜ O dono roda a régua dos dois de novo.

### A régua da v3, e a promoção da diagonal e das encostadas

**A régua da v3 (o dono rodou):** diagonal FOLGA `[3, 3, 3]`, **na escada em 2 de 3 dias** (dia 1:
Cacau 0,20 · Tex 0,60 · Magno 1,00; dia 2: Cacau 0,10 · Pita 0,30 · Magno 1,00; dia 3 errou por
0,02, a Pita em 0,00). Encostadas FOLGA `[3, 3, 3]`, **na escada em 2 de 3 dias** (dia 1: Cacau 0 ·
Tex 0,80 · Magno 1,00; dia 2: Cacau 0 · Pita 0,40 · Magno 1,00; dia 3 errou por 0,02, a Pita em
0,50). O critério da T124b (2 de 3) fecha: **os dois sobem.**

**A promoção** (a mesma da T124b): receitas em `RECEITAS` e publicações em `EDITORIAL`, com o
selo da medição e o comentário de 20/10 marcado como "antes"; fora do ar ficam cinco (única coluna,
aposentada; golpe duplo e linha de cinco, à espera de uma prova de objetivo forçável; sem o meio,
à espera de posições mais longas; bloquear, sem escada com o perseguidor). **Oito vetores**
(`vetores_do_quatro_perseguidos`): na diagonal, a vitória pela diagonal, a vitória pela horizontal
(o jeito errado), a diagonal do ADVERSÁRIO e uma coluna inexistente; nas encostadas, cinco no alvo
exato (o alvo é relativo: duas da posição mais três), quatro com vitória (uma a menos), a derrota e
um lance depois do fim. Testes que usavam os dois como "tipo fora do ar" passaram a ler os dois
lados; o `_gerar` de `test_gerador_do_quatro.py` leva tipo no ar pelo caminho NORMAL (o gerador
recusa, com razão, receita "em avaliação" de tipo publicado), fixando o jogo e o tipo do dia com
`mock.patch`. Suíte 3.638 verde; app `test/core/desafios/` + `logica/` do desafio 915 verdes.
Mutações: Dart 2 de 2 e Python 2 de 2 (as medidas do fim contadas na vitória do adversário; o
`>=` virando `>`).

## 2026-10-21 (10) — A prova de objetivo FORÇÁVEL, e a medição que decide o golpe duplo, a linha de cinco e o "sem o meio" (T124c da spec 010)

**Contexto.** O "plano do que sobra" da T124c (combinado com o dono em 21/10, `tasks.md` da spec
010) tem quatro passos; estes são o 1 e o 2. A régua com o perseguidor ("2026-10-21 (9)") mostrou
que, no golpe duplo e na linha de cinco, nem o perseguidor no nível do Magno alcança o objetivo: a
prova de geração de hoje ("ao alcance") só diz que o tabuleiro COMPORTA o objetivo.

**Decisão 1 - a prova forçável** (`ProvadorQuatro.objetivo_forcavel`, `job/provas_quatro.py`): a
pessoa CUMPRE o objetivo à força, faça o adversário o que fizer. É a árvore E/OU do "sem o meio"
com outra folha. A árvore virou uma só (`_forca` / `_todas_as_respostas`, com uma `_Arvore` que
carrega o que muda): o "sem o meio" passa a regra do LANCE (`permitido`: fora da coluna do meio) e
a folha "vitória dela"; a forçável passa a folha "a partida acabou e a linha de chegada vale", com
`feitos_quatro.medir` + `avaliar` - ⛔ a regra do objetivo não é escrita de novo. A poda é a mesma
(toda folha pedida é uma vitória da pessoa; sem a vitória forçada livre, a restrita não existe), e
os tetos são os do "sem o meio" como palpite de partida (`MAXIMO_FORCAVEL = 15` meios-lances,
`PERGUNTAS_FORCAVEL = 400`). ⚠️ Serve só a chegadas que dependem do TABULEIRO final: as respostas
são guardadas por tabuleiro, e uma medida de caminho (lances no meio, ameaças bloqueadas) leria a
de outro caminho - por isso a proibição do "sem o meio" mora no lance, e não na folha.
⛔ **Ainda fora de `PROVAS`**: o golpe duplo e a linha de cinco continuam com a prova "ao alcance"
até a medição abaixo dizer se a forçável cabe no gerador.

**Alternativas.** Pescaria offline com acervo próprio (fica para o caso de a taxa sair
raríssima); ensinar o objetivo à busca do executável (recusada: o app não precisa disso, e seria
uma segunda escrita da regra, em Dart).

**Decisão 2 - a medição** (`scripts/medir_objetivo_forcavel_quatro.py`, comando do dono,
§8zzzm: retomável, todos os núcleos, saída em `medicoes/`). Fase 1, por comprimento: quantas
posições do acervo passam na forçável (separando a recusa do "estourou o teto de perguntas") e a
distância da vitória sem o meio. Fase 2, a hipótese do dono (*"o Tex e o Magno bloqueiam demais"*):
o perseguidor no nível do Magno contra os QUATRO adversários, nas mesmas posições da medição de
21/10 (`alcance`) e nas que passaram na forçável (`forcavel`). Controles antes dos números: na fase
1, toda partida do acervo terminada com cinco em linha ou duas linhas no mesmo lance tem de passar
em 1 lance um lance antes do fim, e a posição em que só a linha de quatro vence tem de reprovar
(ensaio: 21 de 21 nos dois tipos, e o jeito errado reprovando); na fase 2, o controle "só vencer"
por adversário. `_jogar` do script pareado ganhou o parâmetro `adversario` (o padrão continua o
Tex) para não haver segunda escrita da partida.

**A sondagem que motivou o teto como coluna** (90 s, 152 posições de 14 a 30 lances): poucas
passam, e muitas estouram as 400 perguntas em ~1 s - é a forma de árvore que cresce quando a
vitória livre sobrevive a quase todo lance. Por isso a tabela separa "estourou" de "recusou", e o
resumo dá as perguntas das que passaram.

Testes: `test_provas_quatro.py` 38 (oito casos novos: o golpe em 1 que não é linha de cinco e o
contrário, o jeito errado nos dois tipos, o jogador 2, uma posição do acervo forçável em 8, sem
vitória livre, o teto de perguntas, e o nó E sozinho); `test_medir_objetivo_forcavel_quatro.py` 6.
Mutações: prova 5 de 5 (a folha sempre verdadeira, a fita desde o tabuleiro vazio, o `permitido`
ignorado, o teto ignorado, e a resposta do adversário que encerra aceita - esta sobreviveu à 1ª
rodada: é a segunda guarda da poda, e ganhou um caso que chama o nó E direto); script 6 de 6.
Suíte do backend 3.653 verde (21 pulados).

### A medição (o dono rodou, 150 s + 177 s)

**Controles:** fase 1, 21 de 21 nos dois tipos e o jeito errado reprovando; fase 2, o perseguidor
"só vencer" vence tanto quanto o Magno contra os quatro adversários (golpe: 30×29, 29×25, 25×22,
13×12; cinco: 30×26, 28×26, 24×23, 22×17). Os números medem os tipos.

**(a) A forçável é RARÍSSIMA no acervo:** golpe duplo 3 de 1.080 posições (0,3%), linha de cinco 6
(0,6%), quase todas com 21 a 33 lances jogados; 86 estouraram o teto de perguntas em cada tipo
(~8%, nem sim nem não), e as que passaram gastaram bem menos que ele (mediana 90 e 195, máxima 172
e 296 de 400). Com as 120 posições por dia do gerador, isso dá menos de um candidato por dia: a
prova no gerador, sozinha, não alimenta o tipo.

**(b) O "sem o meio":** 36 de 1.080 passam (3,3%), com a vitória sem o meio a 2 a 6 lances,
espalhadas de 10 a 25 lances jogados; com 4 lances ou mais, 13 (1,2%).

**(c) A hipótese do dono, nas posições de hoje (`alcance`, n=30), o perseguidor no nível do Magno
cumpre:** golpe duplo 0,23 (Cacau) · 0,27 (Pita) · 0,13 (Tex) · 0,07 (Magno); linha de cinco 0,30
· 0,13 · 0,10 · 0,20. O adversário forte atrapalha no golpe duplo, mas **nem contra a Cacau passa
de 0,30**: o defeito é a posição, e não o adversário. **Nas posições forçáveis** (n=3 e n=6), o
perseguidor cumpre **1,00 contra os quatro**, e até o Magno que só quer vencer cumpre 0,50 a 0,83.
Restringir `co_personagens` a Cacau e Pita não conserta o tipo; a posição forçável conserta contra
qualquer adversário. ⚠️ E levanta a dúvida oposta: com o Magno cumprindo sem perseguir, a escada
pode sair plana (fácil para todos) - só a régua responde.

## 2026-10-21 (11) — A defesa do JOGO, e a pescaria do golpe duplo, da linha de cinco e do "sem o meio" (T124c da spec 010)

**Contexto.** O dono decidiu (`DECISOES-do-dono.md` §8zzzn) que esses três tipos vêm de uma
pescaria offline com acervo maior, e com muitos lances da pessoa. Antes de escrever a pescaria,
uma sondagem dimensionou a prova forçável em posições com a vitória livre a 5 a 12 lances (47
posições, teto de 23 meios-lances e 3.000 perguntas): **0 golpes duplos e 0 linhas de cinco**
passaram, 13 estouraram em cada, e uma prova chegou a 53 s. A prova supõe um adversário que LÊ o
objetivo e só o sabota (aceita perder a partida, desde que não do jeito pedido); com muitos lances
pela frente, ele sempre desmancha a forma. Nenhum personagem joga assim.

**Decisão 1 - a defesa do jogo** (`provas_quatro.DEFESA_DO_JOGO`, parâmetro `defesa` de
`objetivo_forcavel` e de `sem_o_meio`): no nó do adversário contam só as respostas que o MOTOR
daria - a que não perde (ou que a busca não decidiu) e, quando todas perdem, as que adiam a derrota
ao máximo (todas as empatadas nessa distância). Nas mesmas 47 posições: **4 golpes duplos (8 a 10
lances da pessoa), 9 linhas de cinco (6 a 11) e 5 "sem o meio" (5 a 9)**. ⚠️ O padrão continua a
defesa do OBJETIVO: as provas do gerador não mudam. Decisão minha, dentro dos critérios da §8k-0
("não muito curtos", "de preferência muitos lances"), comunicada ao dono; a régua com o
perseguidor continua decidindo, nível a nível, se cada tipo sobe - um personagem que erra pode,
em tese, desviar da linha provada, e é a régua que mede isso.

**Alternativas.** A defesa do objetivo com um acervo muito maior (quase nada com muitos lances,
a qualquer tamanho razoável); o adversário de cada nível na árvore (o ε sorteado não cabe numa
prova, e a régua já mede isso).

**Decisão 2 - a pescaria** (`scripts/pescar_posicoes_forcaveis_quatro.py`, comando do dono,
§8zzzm). Acervo PRÓPRIO, em quatro confrontos (Magno×Tex, Magno×Pita, Tex×Pita, Tex×Tex; o mais
forte troca de cor a cada partida); ⛔ o acervo do gerador não é tocado (os cinco tipos no ar
sorteiam dele). Cada posição distinta com a vitória livre entre o piso do gabarito (9 meios-lances)
e o teto (23) passa pelas três provas com a defesa do jogo, numa ordem embaralhada e fixa (uma
pescaria interrompida é uma amostra do acervo inteiro). O banco
(`dados/jogo_quatro/banco_forcavel_tradicional.json`, versionado: o job no Railway vai lê-lo) e o
relatório são reescritos do diário a cada execução, inclusive no Ctrl+C. O controle de antes
(com a defesa do jogo) é o da medição: um lance antes do fim passa em 1, o jeito errado reprova.
A partida de autoplay é a do extrator (`jogar_autoplay`, generalizada do `jogar_partida`; as quatro
primeiras partidas saíram idênticas às do acervo gravado, mesmo motor).

**A estimativa** (da sondagem): ~40 s de CPU por posição na faixa com 2.000 perguntas, ~23% das
posições na faixa; 400 partidas → ~1 a 1,5 h em 16 processos. Esperado (pelas taxas da sondagem):
centenas de posições por tipo.

**A falsa "morte do motor".** Na sondagem um processo do motor Dart "não respondeu"; a reprodução
mostrou que ele morria exatamente no `timeout` que eu tinha posto no comando (114,8 s de 115; 170
de 170). A memória do motor ficou estável (19 a 34 MB em 1.100 buscas). Não é defeito do motor.

Testes: `test_provas_quatro.py` 45 (as duas defesas em posições do acervo, com a recusa da defesa
do objetivo DEFINITIVA; a escolha das respostas com resultados à mão);
`test_pescar_posicoes_forcaveis_quatro.py` 7. Mutações: defesa 6 de 6; pescaria 6 de 6. Suíte 3.667 verde (21 pulados).

## 2026-10-21 (12) — O banco pescado entra no gerador (T124c da spec 010)

**A pescaria (o dono rodou, 34 s + 1.984 s).** Controles: 21 de 21 nos dois tipos, o jeito errado
reprovando. 400 partidas em quatro confrontos, 4.984 posições distintas, 1.092 com a vitória livre
entre 5 e 12 lances. Passaram, com a defesa do jogo: **golpe duplo 46, linha de cinco 110, "sem o
meio" 112**; a maioria do golpe e da linha de cinco entre 7 e 10 lances da pessoa, o "sem o meio"
mais concentrado em 5 e 6. Por confronto, Tex×Tex (28 · 40 · 32) e Magno×Tex (12 · 56 · 31)
rendem muito mais que Magno×Pita e Tex×Pita (partidas mais curtas, menos posições). ⚠️ ~700
posições estouraram as 2.000 perguntas no golpe duplo e na linha de cinco: uma segunda passada só
nelas, com teto maior, renderia mais - não é urgente.

**Decisão: o gerador tira esses três tipos do banco** (`job/banco_forcavel_quatro.py`; o arquivo
`dados/jogo_quatro/banco_forcavel_tradicional.json` vai ao Git). O módulo é o dono do formato (a
pescaria importa dele o caminho, a versão, os tipos e o mínimo de lances jogados), confere versão
e modalidade, e sorteia com o **piso de publicação de 7 lances da pessoa** (`PISO_DE_LANCES_DA_
PESSOA`): sobram 44 · 94 · 60. O piso é escolha minha pelos critérios do dono (§8k-0, "não muito
curtos", "entre duas, entra a mais longa") e pela frase de 21/10 (*"resolver o desafio em tão
poucos lances do jogador humano é muito ruim"*), na régua do "Vença em 7". No gerador:

- a posição vem do banco, e não do acervo; o preparo não se aplica (no editorial, o "preparo"
  desses tipos passou a ser o comprimento mínimo de uma posição do banco, 8, e o teto cobre o
  tabuleiro a partir dela: 34 meios-lances. O "sem o meio" perdeu o teto da prova, 15, porque o
  banco tem vitórias de até 12 lances);
- a prova NÃO é refeita (a da pescaria é mais forte que a "ao alcance" de `PROVAS`, e custa até
  minutos por posição);
- o perseguidor fica ligado nos três (`SOLUCIONADOR_POR_TIPO`): nas posições forçáveis ele cumpriu
  1,00 contra os quatro adversários (fase 2 da medição), e no "sem o meio" é quem não joga na
  coluna central;
- ⛔ um tipo do banco sem posição acima do piso FALHA ALTO (`BancoSemPosicao`), em vez de cair
  calado no acervo.

Não repetir continua sendo a assinatura conferida contra o histórico antes de publicar (T049i).

Testes: `test_gerador_do_quatro.py` (o banco no lugar do acervo e sem a prova, os outros tipos no
acervo, o perseguidor nos três, o piso, o banco gravado com os três tipos, a recusa de modalidade
e formato, e o teto cobrindo a posição mais curta do banco). Mutações 6 de 6.

**Ensaio de ponta a ponta** (motor de verdade, um candidato por tipo): os três geraram candidato na
1ª tentativa, com a posição do banco e o gabarito do perseguidor - contra a Pita, soluções de 11,
11 e 9 meios-lances. ⚠️ Abaixo dos 7 lances provados contra quem defende bem, porque a Pita erra:
acima do piso do gabarito (9), mas é o que a régua tem de mostrar por personagem.

Suíte do backend: 3.678 verdes e 1 falha - o cadeado `test_o_registro_liga_SO_os_tipos_que_a_medicao_aprovou`,
que existe para que ligar um perseguidor obrigue a dizer qual medição o aprovou. Ganhou os três
tipos, cada um com a sua medição no docstring; o arquivo dele, 6 verdes.

## 2026-10-21 (13) — O golpe duplo e a linha de cinco no ar; o "sem o meio" fica fora (T124c da spec 010)

**A régua com o banco (o dono rodou, 31 s, 39 s e 61 s).** Golpe duplo: FOLGA `[3, 3, 3]`, **na
escada em 3 de 3 dias** (Cacau 0,20/0 · Pita 0,30 · Tex 0,80 · Magno 0,90/0,80), solução média 12,6
meios-lances; o piso do gabarito descartou candidatos de 5 meios-lances, como devia. Linha de
cinco: FOLGA `[3, 3, 3]`, **na escada em 2 de 3** (o 1º dia errou por 0,05: o Tex em 1,00),
solução 15,4. "Sem o meio": FOLGA `[3, 3, 3]`, **na escada em 1 de 3** (os outros erraram por 0,03 -
a Cacau em 0,30 - e por 0,02 - a Pita em 0,00), solução 16,3.

**Decisão: sobem o golpe duplo e a linha de cinco** (o critério da T124b, 2 de 3 dias); o "sem o
meio" fica em `RECEITAS_FORA_DO_AR` - perto, e remedível. A promoção é a da T124b: receitas e
publicações MOVIDAS para `RECEITAS`/`EDITORIAL` com o selo da medição, e **oito vetores**
(`vetores_do_quatro_do_banco`): em cada tipo, o jeito certo (duas linhas na mesma peça; cinco em
linha), o jeito errado (a vitória pela linha de baixo, de quatro e UMA linha só), o jeito certo
feito pelo ADVERSÁRIO, e um dado inválido. Fitas achadas por sorteio a partir da base `s3 s3 s4
s4` e conferidas pelo medidor de produção. Testes que retratavam os lados ajustados
(`test_receitas_do_quatro.py`: sete no ar; `test_gerador_do_quatro.py`: três fora). **No ar, sete
tipos do Quatro** (virada, vença em 7, Segure, diagonal, encostadas, golpe duplo, linha de cinco).

Suíte do backend: 3.704 verdes e 1 falha - `test_a_receita_monta_uma_chegada_VALIDA`, cujo
dicionário de parâmetros precisa de TODAS as chaves dos tipos no ar (o comentário dele prevê
exatamente isto): ganhou `linhas` e `tamanho`, e o arquivo, 38 verdes. App: `test/core/desafios/`
e a lógica do desafio, 925 verdes (eram 915: os vetores novos). Mutações: Dart 2 de 2 e Python 2 de
2 (o lance final fechando sempre UMA linha; a maior linha nunca passando de quatro), cada uma pega
pelo vetor "cumpriu" do próprio tipo.

## 2026-10-21 (14) — O diagnóstico do "bloquear", e o "sem o meio" remedido em 9 dias (T124c da spec 010)

**Contexto.** Sobram dois tipos do Quatro fora do ar. (a) **Bloquear** ("Bloqueie 3 ameaças do
adversário e não perca"): a régua de 20/10 deu 0 de 3 dias na escada, e o perseguidor não a
consertou (Cacau 0,33 · Pita 0,47 · Tex 0,50 · Magno 0,43, entrada "(9)"). O passo 4 do plano é
DIAGNÓSTICO, não posição: medir antes de mexer. Hipótese: quem joga melhor vence cedo, e o
adversário cria menos ameaças para bloquear. (b) **Sem o meio**: na escada em 1 de 3 dias
(entrada "(13)").

**(a) `scripts/diagnosticar_bloquear_quatro.py`.** As partidas são as da régua, pelo caminho
da régua: a posição de `gerador.gerar_candidatos` (o tipo em avaliação, com os botões do
`EDITORIAL_FORA_DO_AR`), a bancada de `gerador.bancada`, e cada partida de
`regua.tentativa_com_motor`, com um `julgar` que só guarda a fita e devolve o julgamento
verdadeiro. Os QUATRO personagens resolvem contra os QUATRO adversários (a régua não mede o
mascote contra ele mesmo; o relatório separa a "visão da régua"). Por partida, do lado de quem
resolve: turnos com ameaça jogável do adversário, turnos com ameaça dupla, bloqueios (a conta do
medidor do desafio), "venceu no lugar de tapar", ameaças ignoradas, desfecho e duração. A
partida é refeita pelas funções do medidor (`feitos_quatro._reproduzir`, `casas_de_ameaca`,
`_casa_ocupada`), sem segunda escrita. Controles: quatro partidas montadas à mão (bloqueio,
ignorada, dupla, vitória no lugar) param o script se contarem errado; e, partida a partida, os
bloqueios do script = os do medidor, e o veredito da régua = "bloqueou 3 e não perdeu". Segue a
§8zzzm (diário por dia, retomável; um processo por dia, o motor fechado com a thread do dia).
Testes 15; mutações 10 de 10. Ensaio de 1 dia × 1 execução (22 s): os dois controles em 16 de 16;
e um primeiro sinal, de uma posição só: contra a Cacau ninguém viu ameaça nenhuma (todos
venceram antes, de 3 a 13 meios-lances).

**(b) Decisão (minha, pela delegação de 12/09, §8k-0): remedir o "sem o meio" em 9 dias, e não
subir o piso.** Os dois dias fora erraram para lados OPOSTOS - um com a Cacau alta demais (0,30),
o outro com a Pita baixa demais (0,00) -, e por pouco (0,03 e 0,02, uma execução em 10). Subir o
piso de lances deixaria o desafio mais difícil: consertaria o primeiro dia e afundaria o segundo.
E remedir os mesmos 3 dias não adianta: a medição é determinística (a semente sai do dia), e
devolveria o mesmo 1 de 3. Por isso a bancada ganhou `--dias=N` (padrão 3; com `=`, porque um `9`
solto seria lido como o alvo): os 3 dias de sempre e mais 6. **Critério: a mesma proporção da
T124b, 2 de 3 = 6 de 9.** Se cair abaixo, o lado dos erros decide: Cacau alta na maioria → piso
maior; Pita baixa na maioria → o banco está difícil demais para ela, e o piso não ajuda. Testes 2
(62 no arquivo); mutações 5 de 5.

**Alternativas.** Subir o piso agora (recusada: os erros apontam para lados opostos); relaxar o
critério para 1 de 3 (recusada: é o critério com que os outros sete subiram); aumentar as
execuções da sonda (10 → 20): mexe em todos os tipos, e o problema é de posição, não de execução.

**Comandos do dono.**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\diagnosticar_bloquear_quatro.py
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_sem_o_meio --com-regua --dias=9
```

### O resultado do diagnóstico (o dono rodou)

Controles: **1.680 de 1.680** nas duas contas. 21 posições (9 dos 30 dias sem candidato - em
parte artefato do script, que pede 1 candidato e por isso tenta 40 posições, e não as 120 do
job), 5 execuções por par.

| na visão da régua | cumpriu | perdeu | não perdeu, < 3 | turnos com ameaça | bloqueios | ignoradas | meios-lances |
|---|---|---|---|---|---|---|---|
| Cacau | 0,00 | 0,88 | 0,12 | 1,0 | 0,3 | 0,7 | 6,8 |
| Pita | 0,01 | 0,71 | 0,29 | 1,0 | 0,7 | 0,3 | 10,0 |
| Tex | 0,04 | 0,42 | 0,55 | 1,2 | 1,1 | 0,1 | 13,0 |
| Magno | 0,17 | 0,13 | 0,70 | 1,6 | 1,5 | 0,0 | 14,1 |

**Leitura.** (1) Há escada, crescente, mas **inteira abaixo do alvo** (o Magno em 0,17, o alvo
dele é 0,75): no caminho da régua o tipo não é "plano", é difícil demais para todos. (2) A
hipótese acertou o JEITO de falhar e errou o porquê: os fracos falham perdendo (ignoram a ameaça),
os fortes falham sem perder e com menos de 3 bloqueios - mas o Magno vê MAIS ameaças que os outros
(1,6), e não menos, porque a partida dele dura mais. (3) A causa é a POSIÇÃO: nessas partidas o
adversário cria, em média, uma ou duas ameaças tapáveis, e nunca há três para bloquear. Nem
contra o Magno o Magno passa de 2,5. (4) **Trocar o número não conserta**: recontado do diário,
com 2 ameaças a régua daria Cacau 0,00 · Pita 0,04 · Tex 0,13 · Magno 0,32, e com 1, 0,03 · 0,12 ·
0,34 · 0,62 - o Magno abaixo do piso nos dois. (5) A prova de geração (`bloquear`) é o furo: ela
aceita a posição porque a CONTINUAÇÃO do autoplay Magno × Tex bloqueou 3, e essa é uma partida só;
as partidas da régua, com outras sementes e outros níveis, quase nunca repetem isso.

⬜ **A decisão é do dono** (como a §8zzzn e a aposentadoria da única coluna, §8zzzl): pescar
posições de pressão (a prova pedindo 3 bloqueios em VÁRIAS continuações com o adversário do
nível, e não numa só) ou aposentar o tipo.

**Decisão do dono (21/10/2026, `DECISOES-do-dono.md` §8zzzo): o `quatro_bloquear` foi
APOSENTADO**, como a única coluna: continua em `RECEITAS_FORA_DO_AR`/`EDITORIAL_FORA_DO_AR`,
marcado, e não vai ao ar. O texto do objetivo e do feito fica no app (não faz mal, e evita mexer
em quatro cadeados do `.arb`).

## 2026-10-22 (1) — O "sem o meio" sai do rodízio da Cacau (T124c da spec 010)

**Contexto.** A régua do `quatro_sem_o_meio` em 9 dias (entrada "2026-10-21 (14)", critério 6 de 9)
deu **5 de 9** na escada. O critério que eu tinha escrito ("Cacau alta → piso maior; Pita baixa →
o piso não ajuda") não serviu: os erros não eram de um lado, eram de um **adversário**. O dono
rodou também 18 dias (ainda sem restrição, porque a mudança não tinha entrado): **9 de 18**.

| adversário do dia | dias | na escada | os que ficaram fora |
|---|---|---|---|
| Cacau | 04, 08, 12, 16 | **0 de 4** | fácil demais: Pita 0,60 a 0,80 (faixa 0,05-0,45), Tex 0,90-1,00 |
| Pita | 01, 05, 09, 13, 17 | 2 de 5 | fácil demais: Cacau 0,30 (duas vezes), Tex 1,00 |
| Tex | 02, 06, 10, 14, 18 | 4 de 5 | fácil demais: Cacau 0,30 e Pita 0,50 |
| Magno | 03, 07, 11, 15 | 3 de 4 | difícil demais: Pita 0,00 |

**Leitura.** (1) Oito dos nove erros são de fácil demais, e a metade deles está contra a Cacau,
onde nenhum dos 12 candidatos calibrou: com a Cacau defendendo, a Pita vence sem o meio de 6 a 10
em 10, e os níveis deixam de se separar. Os descartes abaixo do piso de 9 meios-lances aparecem
nos dias contra a Cacau e a Pita, pelo mesmo motivo. (2) Sem a Cacau, os mesmos dados dariam 9 de
14 (64%), abaixo da proporção do critério (12 de 18 = 67%). ⚠️ É uma conta feita DEPOIS de ver os
dados, e não prova: com três personagens o rodízio muda o adversário de cada data, e os
candidatos mudam junto.

**Decisão (do dono, `DECISOES-do-dono.md` §8zzzp):** `co_personagens=("pita", "tex", "magno")` no
`EDITORIAL_FORA_DO_AR`. Precedente: a cadeia longa do Pontinhos (`("cacau", "pita")`, pelo motivo
inverso). O cadeado de `test_receitas_do_quatro.py` virou uma tabela (`RESTRICOES_DE_PERSONAGEM`):
o Segure só contra o Magno, o "sem o meio" sem a Cacau, e todo outro tipo no rodízio inteiro.
Mutação (restrição removida) pega.

**Alternativas.** Subir o piso do banco (`PISO_DE_LANCES_DA_PESSOA`, 7 → 9; sobrariam 33 das 60
posições): ataca o "fácil demais", mas o piso é medido contra quem DEFENDE o jogo, e contra a
Cacau a vitória sai em 2 a 4 lances seja qual for o piso - fica como a próxima alavanca se os
erros contra a Pita continuarem. Restringir a Tex e Magno (7 de 9 nos mesmos dados): mesma conta
depois de ver os dados, e o dono aprovou Pita, Tex e Magno. Aposentar: prematuro, com 4 de 5 e 3
de 4 nos dois adversários fortes.

**Comando do dono (≈5 min; critério 12 de 18 na escada):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_sem_o_meio --com-regua --dias=18
```

### O resultado com a restrição (o dono rodou, 22/10)

**11 de 18 na escada**, um dia abaixo do critério (12). Nenhum dia contra a Cacau (a restrição
pegou). Por adversário: Pita **3 de 6** · Tex 4 de 6 · Magno 4 de 6. Dos sete dias fora, **seis são
de fácil demais** (a Cacau a 0,30-0,50 ou o Tex a 1,00) e um de difícil demais (a Pita a 0,00 contra
o Magno). Cinco dos sete erram por 0,05 ou menos (uma partida em dez num mascote); o dia 10/10 erra
por 0,15 (Cacau 0,50 e Tex 1,00, contra a Pita). Não promovido. ⬜ A decisão volta ao dono: só
contra Tex e Magno (8 de 12 nestes dados, conta feita depois de vê-los) ou posições mais longas do
banco (piso de lances da pessoa 7 → 9: sobram 33 de 60).

## 2026-10-22 (2) — O "sem o meio" com piso de 9 lances da pessoa (T124c da spec 010)

**Contexto.** Com a restrição da entrada "2026-10-22 (1)" (Pita, Tex e Magno), a régua de 18
dias deu 11 de 18 na escada, um abaixo do critério, e seis dos sete erros foram de fácil demais.
O dono escolheu posições mais longas, mantendo os três adversários (`DECISOES-do-dono.md`
§8zzzq): *"Não vejo problemas em termos desafios em jogadas mais longas, desde que sejam
alcançáveis."*

**Decisão.** O piso de lances da pessoa do banco pescado passa a ser **por tipo**, em
`job/banco_forcavel_quatro.py`: `PISO_POR_TIPO = {"quatro_sem_o_meio": 9}` e `piso_do_tipo`, que
devolve o padrão (`PISO_DE_LANCES_DA_PESSOA = 7`) para os outros. O `sortear` pergunta ao
`piso_do_tipo` quando ninguém passa `piso=` (o gerador e a bancada da régua não passam), então há
**um** lugar que decide. O golpe duplo e a linha de cinco ficam com 7: foram medidos e publicados
assim (entrada "2026-10-21 (13)"). No banco gravado, o "sem o meio" tem 60 posições, e 33 delas
com 9 ou mais lances da pessoa (9: 9 · 10: 14 · 11: 7 · 12: 3). "Alcançável" é o que a pescaria
já provava: o objetivo é forçável contra quem defende o jogo.

**Alternativas.** (1) Subir o `PISO_DE_LANCES_DA_PESSOA` inteiro para 9: mudaria dois tipos que
já estão no ar sem remedi-los. (2) Um campo de piso no `EDITORIAL`: o piso é da posição do banco,
e não da publicação; e o gerador já tira a posição do banco antes de olhar o editorial. (3) Só
contra Tex e Magno: recusada pelo dono.

**Testes** (`tests/unitarios/test_gerador_do_quatro.py`, 3 casos novos e 1 ajustado): os pisos
por extenso (9 / 7 / 7, sem ler a constante que se confere) e todo tipo da tabela é do banco; no
banco gravado, 200 sorteios do "sem o meio" sem `piso=` dão 9 ou mais (e o banco tem posição
abaixo de 9, para a recusa ser exercida), e o golpe duplo continua alcançando 7 e 8; e o caminho
do GERADOR inteiro, com um banco de mentira de duas posições (8 e 9 lances), só entrega a de 9 ao
gabarito. Mutações **6 de 6** pegas: o 9 trocado por 8, o nome do tipo errado na tabela, o golpe
duplo com 9, o `piso_do_tipo` devolvendo o padrão, o `sortear` usando o padrão, e o gerador
passando o padrão.

**Comando do dono (≈5 min; critério 12 de 18 na escada → promover como na T124b):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_sem_o_meio --com-regua --dias=18
```

## 2026-10-22 (3) — O "sem o meio" no ar (T124c da spec 010)

**Contexto.** O dono rodou a régua de 18 dias com o piso de 9 lances da pessoa (entrada "2026-10-22
(2)") e sem a Cacau como adversária (entrada "2026-10-22 (1)"). Resultado: **FOLGA**, 3 de 3
candidatos em todos os 18 dias, solução média de 15,7 meios-lances, e **escada em 13 de 18 dias**
(o critério combinado é 12). Os cinco dias de fora (01, 07, 10, 16 e 18/10) erraram todos para o
**mesmo lado**, o de fácil demais, e por pouco: o Tex vencendo 9 ou 10 em 10 contra a Pita (banda
0,45 a 0,85), a Cacau 3 ou 4 em 10 contra a Pita (banda até 0,20), a Pita 5 em 10 contra o Magno
(banda até 0,45); o maior erro foi 0,12. Nos 13 dias na escada, o candidato escolhido foi o 1º em
nove e o 2º em quatro.

**Decisão.** Promovido como na T124b: a receita sai de `RECEITAS_FORA_DO_AR` e entra em `RECEITAS`
(`job/tipos_de_desafio.py`), e a publicação sai de `EDITORIAL_FORA_DO_AR` e entra em `EDITORIAL`
(`job/editorial.py`), com o `co_personagens=("pita", "tex", "magno")` e os botões medidos (preparo
do banco, teto do tabuleiro inteiro). O app já tinha o texto (`desafioObjetivoQuatroSemOMeio`) e a
capacidade declarada (`capacidades_deste_app.dart`). **No ar, oito tipos do Quatro**; fora do ar ficam só os dois
aposentados (`quatro_unica_coluna`, §8zzzl, e `quatro_bloquear`, §8zzzo).

**Vetores** (`scripts/gerar_vetores_verificacao.py`, `vetores_do_quatro_sem_o_meio`, quatro novos;
73 no total, as duas cópias regeradas): a vitória pela linha de baixo sem nenhum lance da fita na
coluna 4 (cumpre: a peça da pessoa na coluna 4 veio do **preparo**, e a medida só conta a fita); a
vitória que passou **uma vez** pela coluna 4 (não cumpre: pega quem julgasse só a vitória, ou
trocasse `<= 0` por `<= 1`); a derrota sem tocar no meio (não cumpre: pega quem julgasse só a
coluna); e uma coluna que não existe (dado inválido).

**Testes.** Retratos ajustados: `test_receitas_do_quatro.py` (o conjunto no ar ganha o "sem o
meio"), `test_gerador_do_quatro.py` (fora do ar, 2 tipos; e o caso do caminho normal passa a
procurar o 1º dia do Quatro cujo tipo **não** vem do banco pescado, porque o rodízio passou a dar o
"sem o meio" ao dia que ele usava, e os tipos do banco não passam pela prova que o caso anota),
`test_medidor_de_variantes.py` (o caso dos `--dias` mede o `quatro_bloquear`, que continua fora do
ar: o medidor recusa, com saída 2, tipo do Quatro no ar) e `test_perseguir_objetivo_quatro.py` (a
receita lida de `RECEITAS`). Suíte 3.735 + os 3 ajustados. Mutação: a medida
`lances_na_coluna_central` zerada no medidor, **1 de 1** pega de cada lado (Python por
`test_julgamento_do_desafio.py`, Dart por `vetores_verificacao_test.dart`, no vetor da passagem
pelo meio).

## 2026-10-22 (4) — "Encoste N peças em até M lances", fora do ar e medido (T143 da spec 010)

**Contexto.** A proposta aprovada pelo dono (`DECISOES-do-dono.md` §8zzzr; o texto em
`arena-sagaz-frontend/specs/010-jogo-quatro-em-linha/PROPOSTA-revisao-catalogo-quatro.md` §1): o
primeiro tipo do Quatro que **fecha no meio** da partida. A medida (`pecas_encostadas`) já existia;
o que muda é a janela curta (`lances_do_jogador`, a do "Coroe em até N lances" das damas) e a falta
da `vitoria` na chegada.

**Decisões.**

1. **A migração `0037_tipos_quatro_meio`** (aprovada pelo dono, §8zzzr item 9): 50
   `quatro_encoste` e 51 `quatro_figura` em `desafio.tb901_tipo_desafio`. A faixa 40-49 está
   cheia. Migração própria, porque a 0035 já está aplicada no `des`. ✅ **Aplicada no `des` pelo
   dono em 22/10/2026**, antes do push que levou o Encoste ao ar (ver a entrada (6)). ⛔ No `prd`
   não.
2. **A receita** (`RECEITAS_FORA_DO_AR["quatro_encoste"]`): janela `lances_do_jogador` M,
   cláusula `pecas_encostadas >= pecas`. O `pecas` é absoluto e sai da posição, pela conta que já
   existia (`parametros_efetivos`: `E + a_mais`), com o `a_mais` escrito como `M + k`.
3. **A grade é M de 5 a 7 × k de 1 a 2, e não M de 3 a 5 como a proposta dizia.** O piso do
   gabarito é de 9 meios-lances (`MINIMO_DE_MEIOS_LANCES_PADRAO`, a regra do dono de 11/09 contra o
   desafio resolvido em 3 lances): com M = 3 ou 4 a solução inteira caberia em 5 ou 7 meios-lances,
   e nenhum candidato passaria. O teto de cada variante é `2M - 1` (depois do M-ésimo lance da
   pessoa a janela fechou), e `ic_chegada_encerra_partida = False`.
4. **A prova da geração** (`ProvadorQuatro.encoste`): a posição não pode estar provada perdida; o
   alvo tem de estar acima de `E + M` (senão é "jogue colado", que todos cumprem); e a posição
   precisa de pelo menos `k` peças **soltas** da pessoa (sem vizinha da mesma cor), porque só
   juntar uma solta rende duas encostadas num lance. Sondagem no acervo antes (preparo 10 a 15):
   S ≥ 1 em 71% das posições, S ≥ 2 em 36%.
5. **O perseguidor ganhou um ramo** (`FECHAM_NO_MEIO`): fora de uma vitória provada, ele jogava o
   lance do nível e só desempatava pela nota. Serve a quem pede um jeito de vencer; no "Encoste"
   ele mediria o nível jogando para vencer. Agora, nos tipos que fecham no meio, a prova só tira os
   lances provadamente perdidos e a nota escolhe entre os outros. A nota é `100 × encostadas +
   comum`: juntar uma solta vale 200, jogar colado 100.

**A medição pareada** (`scripts/medir_perseguir_vs_vencer_quatro.py`, que aprendeu o tipo e um
**controle próprio**: o mesmo desafio com o alvo de jogar colado, `E + M`, que quem persegue bem
cumpre quase sempre). 30 posições, variante M = 5 e k = 1, contra o Tex (menos de 1 minuto):

| modo | cumpriu |
|---|---|
| controle (alvo de jogar colado) | **30 de 30** |
| Magno que só vence | 10 de 30 |
| perseguidor Cacau · Pita · Tex · Magno | 9 · 23 · 25 · **30** de 30 |

O perseguidor é competente (o controle) e muda o resultado (30 contra 10): **ligado em
`SOLUCIONADOR_POR_TIPO`**. A escada sobe a cada degrau, mas nesta variante a Cacau (0,30) e a Pita
(0,77) ficam acima da banda: fácil demais com k = 1 e M = 5. Quem decide entre as seis é a régua.

**Ensaio sem régua, 1 dia** (`medir_variantes_do_editorial.py quatro_encoste --dias=1`): as seis
variantes em FOLGA (3 de 3), soluções de 9,0 a 11,7 meios-lances, 88 s.

**Testes.** `test_provas_quatro.py` (o encoste: juntar 1 e 2 passam, 3 recusa "há 2", o alvo de
jogar colado recusa, o M conta, a posição perdida recusa; o cadeado das provas com onze tipos);
`test_perseguir_objetivo_quatro.py` (juntar vale mais que jogar colado; o Magno persegue sem
vitória provada e nem pede o lance do nível; o lance provado perdido sai mesmo sendo o melhor);
`test_receitas_do_quatro.py` (a dimensão lida da 0035 e da 0037, com a figura ainda sem receita;
o `ic_chegada_encerra_partida` conferido nos dois sentidos, `FECHAM_NO_MEIO`; nas partidas reais, a
leitura direta do "Encoste" é a da janela, e o juiz fecha dentro dela); `test_gerador_do_quatro.py`
(o teto do encoste é a janela, 9 · 11 · 13, acima do piso; três tipos fora do ar);
`test_solucionadores.py` (o encoste ligado). O app ganhou o texto e a capacidade (T144).

**Comando do dono (≈14 min; o que olhar primeiro abaixo):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_encoste --com-regua --dias=9
```

Nove dias, e não dezoito: as seis variantes em 18 dias passariam de 25 minutos, e o medidor não é
retomável (§8zzzm). Critério da triagem: **6 de 9 dias na escada**. As que passarem vão aos 18 dias
(12 de 18), com o editorial já sem as que caíram.

### O resultado da triagem (o dono rodou, 22/10; 1.816 s)

As seis em FOLGA (3 de 3 todos os dias). Dias na escada, critério 6 de 9:

| variante | na escada | |
|---|---|---|
| M5 k1 | 5 de 9 | ⛔ sai (a Pita fica alta; o pareado já dava 0,77) |
| M5 k2 | **8 de 9** | ✅ |
| M6 k1 | 6 de 9 | ✅ |
| M6 k2 | 6 de 9 | ✅ |
| M7 k1 | 6 de 9 | ✅ |
| M7 k2 | 5 de 9 | ⛔ sai |

Os erros vão aos dois lados, quase todos por 0,02 a 0,05. O dono escolheu os 18 dias para as
quatro (`DECISOES-do-dono.md` §8zzzr item 12), e recusou promover já o M5 k2 pelos 8 de 9.

## 2026-10-22 (5) — O medidor de variantes fica retomável, em processos e com arquivo (T143 da spec 010)

**Contexto.** Os 18 dias do "Encoste" (§8zzzr item 12) caem na regra da §8zzzm (medição que passa
de ~20 minutos é retomável, usa todos os núcleos e grava o relatório num arquivo), e o
`scripts/medir_variantes_do_editorial.py` não tinha nenhuma das três. A triagem de 9 dias levou
30 minutos, com a régua em 8 threads e os dias em série.

**Decisões.**

1. **A rodada COM RÉGUA é a retomável; a sem régua continua serial e só na tela.** A sem régua leva
   segundos ou poucos minutos, e a maratona e os casos antigos dependem dela como está.
2. **A unidade é uma variante num dia** (`medir_um_dia`), e é a mesma função nos dois caminhos: o
   serial chama em laço, o retomável chama uma por processo. Os botões viajam como `dict` de valores
   simples (`botoes_da_candidata`), porque vão para outro processo (pickle) e para a chave do diário
   (JSON).
3. **O diário** `medicoes/medir_variantes_do_editorial/diario.jsonl`: uma linha por unidade, com
   `flush` na hora. Rodar o mesmo comando pula o que já está nele; uma linha cortada por Ctrl+C é
   pulada na leitura e a unidade volta a ser medida. A chave é o que a unidade mede (tipo,
   parâmetros, botões, dia, régua) e **a impressão do código** (SHA-256 dos `.py` de `job/` e
   `motores/`): mudou o gerador, o editorial ou a régua, a linha antiga não vale mais. A ordem da
   variante na grade fica fora da chave, para tirar uma variante não invalidar as outras.
   ⚠️ A impressão não vê o executável compilado do motor Dart; se ele mudar sozinho, apague a pasta.
4. **Processos** (`--processos=N`, padrão: os núcleos lógicos menos um). Dentro de cada processo a
   régua roda em série (`DESAFIO_REGUA_PARALELA=1` no inicializador do pool): com a régua em 8
   threads seriam 15 × 8 = 120 motores para 16 núcleos. Cada unidade roda numa thread que morre no
   fim, e `liberar_de_threads_mortas` fecha o motor dela.
5. **`--do-dia=N`**: mede só a partir do N-ésimo dia da mesma lista (`dias_da_rodada`). Com
   `--dias=18 --do-dia=10`, os dias 10 a 18, que se somam aos 9 da triagem.
6. **O relatório** `relatorio_<alvo>.txt` sai do diário inteiro e conta, por variante, **"NA ESCADA
   em X de N dias"**, com o dia sem candidato contado como fora. O veredito vem da régua como
   `bool` (`_regua_do_dia`), e não lido de volta do texto da linha.
7. **A grade do "Encoste" no editorial ficou com as quatro** (M5 k2, M6 k1, M6 k2, M7 k1).

**Testes.** `test_medidor_de_variantes.py` ganhou 15 casos (o `--do-dia` e o `--processos` com os
inválidos; o corte dos dias na lista; os botões até o gerador, e as listas que voltam a tupla; o diário com uma linha por unidade;
o retomar que não mede nada; o Ctrl+C que perde só a unidade em andamento e a linha cortada; a
versão do código; a chave sem a ordem; a impressão; a régua em série no pool; o `principal` com
régua indo ao retomável; o nome do relatório; o piso 0 que chega ao gerador). O cadeado de texto de `test_piso_de_meios_lances.py` foi para a forma nova (`botoes["piso"]`). **Mutações: 14 de 14 pegas.** Uma sobreviveu na
primeira passada, e mostrou uma guarda dobrada: o filtro por versão nas linhas lidas repetia a
versão que já está na chave. O filtro saiu, e a mutação passou a ser a da chave.

**Fumaça** (as quatro variantes num dia, 4 processos): as quatro unidades em paralelo, com a régua "em 1 thread" dentro de cada
processo; de 61 a 150 s por unidade (a de M5 k2 é a mais rápida: o primeiro candidato já cai na
escada); 2,5 minutos no total; as quatro NA ESCADA no dia 1, como na triagem. Nenhum motor ficou
vivo depois do fim. Com 36 unidades (4 variantes × 9 dias) em 15 processos são três levas: **~10 a
15 minutos** (a régua em série divide os núcleos com mais processos, e cada unidade fica mais
lenta que na fumaça).

**Comando do dono:**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_encoste --com-regua --dias=18 --do-dia=10
```

Critério: **12 de 18 dias na escada**, somando os 9 da triagem aos 9 desta rodada (M5 k2 precisa
de 4 de 9; M6 k1, M6 k2 e M7 k1, de 6 de 9).

## 2026-10-22 (6) — "Encoste N peças em até M lances" no ar (T143 da spec 010)

**Contexto.** A rodada dos dias 10 a 18 (o dono rodou, com o medidor retomável da entrada (5))
fechou a régua de 18 dias das quatro variantes que passaram na triagem.

**O resultado** (FOLGA `[3] × 18` nas quatro; critério 12 de 18 dias na escada):

| variante | dias 1-9 | dias 10-18 | total |
|---|---|---|---|
| M5 k2 | 8 | 4 | **12/18** ✅ no limite |
| M6 k1 | 6 | 6 | **12/18** ✅ |
| M6 k2 | 6 | 6 | **12/18** ✅ |
| M7 k1 | 6 | 7 | **13/18** ✅ |

Nos dias 10 a 18, 12 dias ficaram fora da escada, errando por 0,02 a 0,12: 9 para o lado do
fácil demais (a Cacau, a Pita ou o Tex acima da faixa) e 3 para o do difícil. O M5 k2 caiu de 8 de 9 para 4 de 9 na segunda metade: a triagem de 9 dias
o tinha como o melhor, e os 18 dias o puseram no limite. É o motivo de a triagem não promover
sozinha.

**Decisões.**

1. **Receita e editorial movidos para o ar** (`RECEITAS`, `EDITORIAL`), com as quatro variantes.
   Nove tipos do Quatro no ar; fora, os dois aposentados.
2. **Sete vetores** `quatro-encoste-*`, um por leitura errada que um juiz poderia ter: cumprir e
   DEPOIS perder (cumpriu, no lance 5, e a partida segue até o adversário vencer no 8); o alvo no
   último lance da janela; o alvo um lance depois da janela (não cumpre); vencer com menos peças
   que o alvo (não cumpre); o exemplo do dono da proposta §1 (A, B e C lado a lado, D em cima de
   B: 4 peças), com o alvo 4 (cumpre) e com o alvo 5 (não cumpre: são 4 peças e 5 pares de
   vizinhas, e quem contasse encostos diria que cumpriu); e o dado inválido.
3. **`_vetor_do_quatro` ganhou `feitos_ate`**: no tipo que fecha no meio, o juiz devolve os feitos
   do instante em que decidiu (o lance que cumpriu, ou o fim da janela), e a fita pode seguir
   depois dele (RF-DES-213). Sem o corte, o vetor esperaria os feitos da fita inteira.
4. **O cadeado "quem não fez nada não cumpre" aprendeu as medidas do Quatro**
   (`MEDIDAS_DE_QUEM_NAO_JOGOU`). Até aqui toda chegada do Quatro tinha `vitoria`, que falha
   antes e poupava o avaliador de ler a medida seguinte; o Encoste é só medida. As encostadas de
   quem não jogou são as da posição (`ENCOSTADAS_DE_EXEMPLO`), o mesmo `E` que a conferência soma
   ao `a_mais` para dar o alvo.
5. **Os casos do medidor retomável passaram a usar o `quatro_bloquear`** (aposentado, medível pelo
   nome): o medidor recusa o tipo do Quatro no ar. Um deles passava **sem rodar o laço** depois da
   promoção (a lista fora do ar ficou vazia), e ganhou a trava do tamanho.

**Provas.** O juiz do servidor mutado de dois jeitos: a janela ignorada (pega pelo "alcançou depois
da janela") e o juiz que só olha o fim da janela (pego pelo "cumpriu e depois perdeu", no
veredito e no lance). No app, os sete vetores passam no juiz em Dart
(`vetores_verificacao_test.dart`), com a cópia regerada.

⚠️ **A `0037_tipos_quatro_meio` vem ANTES do push**: o push publica o job com o Encoste no ar, e
sem ela o job gravaria um desafio de tipo 50 que o banco recusa. Em 22/10 o `des` estava na
`0036`, e o commit da promoção esperou. ✅ **O dono aplicou no mesmo dia**: `identificar_banco.py`
disse DES; `upgrade` de `0036_log_aparelho` para `0037_tipos_quatro_meio`; o
`conferir_migracao_desafio.py` fechou OK (20 tabelas, 20 VIEWs, 20/20 com as colunas na ordem,
`tb901_tipo_desafio` com 26 linhas). Conferido depois por `consultar_des.py`: 50 `quatro_encoste`
e 51 `quatro_figura`. Só então o push. ⛔ No `prd` não.

## 2026-10-23 — A cláusula `figura` no juiz dos dois lados (T146 da spec 010)

**Contexto.** "Forme a figura" (o tipo 51, `quatro_figura`, aprovado em 22/10: `docs/DECISOES-do-dono.md`
§8zzzr) precisa de uma pergunta que a linha de chegada não sabia fazer: *este desenho está no
tabuleiro?* O dono confirmou a recomendação (a) da proposta (§8zzzr item 10): um **terceiro tipo
de cláusula**, ao lado de `medida` e `predicado`.

**Decisões.**

1. **A forma:** `{"tipo": "figura", "desenho": [".X.", "XOX", ".X."], "espelhar": false}`. O
   desenho são as linhas de cima para baixo (`X` da pessoa, `O` do adversário, `_` vazia, `.`
   qualquer coisa); vale em qualquer lugar do tabuleiro, não gira, e `espelhar` aceita o espelho
   da esquerda para a direita. **Só esses três campos**: `comparador`, `chave` ou `valor` numa
   figura são recusados, como o `n` numa janela `partida`. `espelhar` é obrigatório e tem de ser
   booleano (o `1` é recusado: o Python o aceitaria como `True`, o Dart não).
2. **A figura é uma classe própria** (`ClausulaDeFigura`), e não campos opcionais na `Clausula`:
   quem lê `chave`/`comparador` (o chip de progresso, o "não deu", `chaves_de_medida`) continua
   lendo só as duas de sempre. No Dart a mãe é `sealed` (`ClausulaDaChegada`): um `switch` que
   esqueça a figura não compila. Os dois consumidores do app (`progresso_do_objetivo.dart`) a
   tratam como **condição** (sem contador: ou está, ou não está).
3. **A grade vem do JOGO**, por uma porta nova do prefixo (`grade_ate` no `julgar` do servidor,
   `PortasDoPrefixo.gradeAte` no app), como `quatro_perdeu` e "a partida acabou" já vinham: linhas
   de cima para baixo, `+1`/`-1`/`0`, com donos **absolutos**. Quem traduz `X`/`O` é o juiz, que
   sabe de quem é o desafio. Só o Quatro a entrega (`feitos_quatro.grade` · `gradeDoQuatro`).
4. **Jogo que não entrega a grade RECUSA a chegada antes de olhar a fita** (`ChegadaInvalida`).
   Sem a pergunta na entrada, uma fita sem lance da pessoa dentro da janela sairia "não cumpriu",
   calada. E a grade só é montada quando há figura: os outros tipos não pagam a reconstrução.
5. **O juiz não confere** caber no tabuleiro, ficar de pé com a gravidade ou não ser uma linha de
   quatro: é do catálogo de figuras (T147). Figura maior que o tabuleiro simplesmente nunca
   aparece.
6. **Só o lance da pessoa fecha a conta**, como em toda chegada (o `julgar` não mudou nisso): uma
   figura que o adversário completa só vale no lance seguinte da pessoa, se ainda houver janela.
   ⚠️ **Para a T147:** como peça não sai do tabuleiro no tradicional, isso só pesa quando a última
   casa preenchida de uma coluna da figura é `O`; nas 19 figuras da proposta o `O` tem sempre um
   `X` por cima. O catálogo pode recusar a figura em que não tenha.

**Alternativas consideradas** (a proposta §2): um predicado `quatro_figura` com a grade no `valor`
(esconderia um parâmetro onde ninguém o procura, num predicado que é "sem parâmetro"); um tipo de
desafio por figura (cada figura nova pediria texto novo e versão nova do app). Descartadas pela
§8zzzr.

**Provas.** Treze vetores `quatro-figura-*` em `contratos/vetores-verificacao-desafio.json` (93 no
total), com a chegada escrita à mão (a receita é a T147) e um `_TipoDaFigura` no lugar dela no
gerador: a figura longe do canto; um lance depois da janela; o espelho aceito e recusado; o
losango com o `O` do adversário e a cruz da pessoa no lugar dele; o L formado só pelo adversário;
o U oco e o U cheio; o `_` ocupado; o `_` que existe no lance 9 e é ocupado no 10 (fecha no 9); a
pessoa sendo o J2; e o dado inválido. Os dois juízes concordam nos 93. O cadeado dos vocabulários
(`test_vetores_verificacao.py`) aprendeu que a figura não tem `comparador`. Os testes de unidade
estão em `tests/unitarios/test_clausula_figura.py` e no espelho do app, `clausula_figura_test.dart`.
**Mutações 16/16** (oito por lado: `O`, `_` e `X` afrouxados, espelho sempre, um topo a menos,
sem a recusa da entrada, a grade de cabeça para baixo, `espelhar` numérico). A primeira rodada deu
14/16: o `O` aceitando a casa vazia sobrevivia nos dois lados, porque nenhum caso tinha o miolo
vazio (no Quatro a gravidade não deixa); o caso entrou nos dois testes.

⚠️ **Nada vai ao ar com isto**: o tipo 51 não tem receita nem editorial. O push publica o juiz novo
no job e na API, e as chegadas de hoje (sem figura) são julgadas como antes.

## 2026-10-23 (2) — "Forme a figura": o catálogo como dado e a geração, fora do ar (T147 da spec 010)

**Contexto.** Com a cláusula `figura` no juiz (entrada anterior), faltava o tipo 51 ter de onde
tirar as figuras e como gerar uma posição para elas. A proposta (`PROPOSTA-revisao-catalogo-quatro.md`
§2) fixou o primeiro lote, as recusas e a ideia do prazo relativo; o dono a aprovou (§8zzzr).

**Decisões.**

1. **O catálogo é dado, num arquivo só**: `job/figuras_quatro.py`, `FIGURAS_QUATRO`, onze
   figuras com nome, desenho, `espelhar` e família. O primeiro lote (T, +, z, =, losango, c, i),
   os controles (quadrado, L) e o teto (V grande, xis). Figura nova é uma linha ali: o desenho
   viaja na chegada publicada, e o app não precisa de versão nova. O nome fica nos parâmetros
   (`{"figura": "t", "folga": 2}`), e a receita lê o desenho do catálogo pelo nome.
2. **Cinco recusas** (`figuras_quatro.recusas`), com cadeado: fora do formato (a leitura do
   juiz); uma casa `_` embaixo de uma peça (não fica de pé); não cabe no tabuleiro; uma linha de
   `alinhar` peças da pessoa (formá-la é vencer); e **a última peça de alguma coluna é do
   adversário**. A quinta é nova, e vem da decisão 6 da entrada anterior: só o lance da pessoa
   fecha a conta, e com o `O` no topo de uma coluna a figura poderia se completar num lance do
   adversário depois do prazo. As onze passam nas cinco.
3. **O prazo sai da posição**: `M = distância + folga` (`editorial.parametros_efetivos`, com
   `distancia=`, como as encostadas). A distância (`figuras_quatro.distancia`) é, entre os lugares
   onde a figura cabe sem conflito de cor (e o espelho, quando vale), o menor número de casas a
   ocupar: os `X` que faltam, os `O` que faltam, e os **apoios** (casas vazias fora da figura,
   embaixo de uma peça dela). Figura sem lugar livre de conflito: a posição é descartada no
   gerador. A distância fica nos parâmetros publicados (`distancia_da_figura`), ao lado do prazo
   que saiu dela.
4. **A prova** (`provas_quatro.figura`) recalcula a distância da posição (não confia no
   parâmetro) e recusa: a posição provada perdida (a recusa comum); a figura sem lugar; a já
   formada ou formável num lance (distância < 2, a recusa 5 da proposta); a longe demais
   (distância > 6); e o prazo menor que a distância (a recusa 6). ⚠️ **A faixa 2 a 6 é
   provisória**: a sondagem da distância no acervo é a T148.
5. **33 variantes fora do ar** (onze figuras × folga 1, 2 e 3), preparo 10 como o Encoste,
   `ic_chegada_encerra_partida=False`, as medidas de saída do Quatro (as encostadas pontuam). O
   teto do gabarito da variante é o do maior prazo possível (`2 × (6 + folga) - 1`: 13, 15 e
   17), e **o gerador o aperta para `2M - 1` em cada candidato**: depois do M-ésimo lance da
   pessoa a janela fechou.
6. **A frase de feito e a do objetivo ainda não existem**: as duas nascem no app com o texto do
   tipo (T149), e os manifestos são regerados de lá. O cadeado das medidas do feito aceita, por
   ora, o tipo fora do ar sem entrada.

**Alternativas consideradas.** Um M fixo por variante (o Encoste usa): numa posição em que a
figura está a 2 casas ele sobraria, e numa em que está a 7 faltaria (a proposta, recusa 6). O
catálogo num JSON em `contratos/`: nada além do job o lê, e um dicionário Python com os desenhos
como texto continua sendo dado (nenhuma linha de código por figura).

**Provas.** `tests/unitarios/test_figuras_quatro.py` (51 casos): a tabela da
proposta por extenso (peças `X`/`O`, apoios, maior linha, lugares) para as onze; as recusas, com
as figuras que a proposta tirou, cada uma pelo motivo dela; a distância em tabuleiros escritos à
mão (vazio, peça da pessoa, do adversário, apoio, `O` já posto, `_` ocupado, espelho, sem lugar);
e **cada figura formada numa partida de verdade**: o árbitro joga uma fita que monta a figura no
canto sem ninguém vencer, e o juiz de produção diz "cumpriu" no último lance (o da pessoa) com o
prazo exato, e "não cumpriu" com um lance a menos. A prova com o executável real
(`test_provas_quatro.py`) e o teto apertado no gerador (`test_gerador_do_quatro.py`). Os
cadeados do Quatro que listam tipos ou leem `chave` em toda cláusula aprenderam o tipo novo.
**Mutações 16/16.** Uma fumaça do gerador (quadrado, losango e T, folga 3, seis posições cada)
mostrou o caminho inteiro: a distância medida, o prazo, e a prova recusando a perdida, a
formável num lance e a longe demais.

⚠️ **Nenhum candidato sai ainda, e é esperado**: o gabarito joga para vencer, e não para formar
a figura. O perseguidor da figura, a sondagem e a régua são a T148. Nada vai ao ar com este
push: o tipo está em `RECEITAS_FORA_DO_AR`.

## 2026-10-23 (3) — "Forme a figura": a sondagem, o perseguidor e a medição pareada (T148 da spec 010)

**Contexto.** Com o catálogo e a geração prontos (entrada anterior), faltavam os passos 3 a 6 da
proposta (`PROPOSTA-revisao-catalogo-quatro.md` §2, "Como medir"): a sondagem da distância, a
prova (ou a pescaria), o perseguidor com controle e a régua. Esta entrada fecha os três primeiros
que cabem a mim; a régua é comando do dono.

**1. A sondagem da distância** (`scripts/sondar_distancia_das_figuras_quatro.py`, 2 s). Controle:
no tabuleiro vazio, a distância de cada figura é peças mais apoios (11 de 11). Nas 1.722 posições
distintas que o gerador sorteia (10 a 16 lances jogados):

| figura | 0-1 | 2-6 (a faixa) | 7+ ou sem lugar |
|---|---|---|---|
| t | 7 | 83% | 289 |
| mais | 22 | 91% | 133 |
| z | 285 | 83% | 0 |
| igual | 325 | 81% | 0 |
| losango | 327 | 80% | 19 |
| c | 25 | 98% | 2 |
| i | 891 | 48% | 0 |
| quadrado | 192 | 88% | 7 |
| l | 175 | 90% | 0 |
| v_grande | 1 | 41% | 1.013 |
| xis | 87 | 85% | 170 |

Nenhuma figura fica sem lugar, e a pior (o V grande) ainda cai na faixa em 41% das posições: a
faixa de 2 a 6 da T147 deixa de ser provisória e **fica como está**. ⚠️ O "i" e o L nunca passam
de 4 casas (são 4 peças, e no chão não pedem apoio).

**2. A prova forçável não serve à figura, e não foi adaptada.** A de hoje
(`ProvadorQuatro.objetivo_forcavel`) poda pelos ramos em que a pessoa VENCE à força (toda folha
dela é uma vitória do jeito pedido); a figura não pede vencer. Contra a defesa do jogo (toda
resposta que não perde) a árvore teria fator ~7 nos dois lados e ⛔ quase nunca provaria nada: o
adversário pode pôr a peça em qualquer casa da figura sem perder. A garantia de que a figura é
alcançável fica com o **gabarito** (o perseguidor no nível do Magno tem de formá-la contra o
adversário do dia) e a de que é justa, com a **régua**.

**3. O perseguidor da figura** (`motores/quatro/perseguir_objetivo_quatro.py`):

- a conta da distância desceu para `motores/quatro/distancia_da_figura_quatro.py`
  (`motores/` não importa `job/`; o catálogo delega), com o `quem` **explícito**: depois do lance
  da pessoa a vez é do adversário, e medir pela vez mediria a figura dele;
- o `cumpre` passa a grade ao `avaliar` quando a chegada tem figura (sem ela, `ChegadaInvalida`);
- `quatro_figura` em `FECHAM_NO_MEIO`;
- a nota soma TODOS os lugares da figura (`1000 / 3^custo`), avaliados **depois do bloqueio**: se
  o lance deixa a pessoa com uma só casa de vitória, o adversário (que não lê o objetivo, mas
  bloqueia toda vitória pronta) põe a peça ali;
- e o ramo de perseguir **não consulta a prova** na figura (`TIPOS_SEM_A_PROVA`).

**A medição pareada, e o controle que não fechou.** `scripts/medir_perseguir_vs_vencer_quatro.py`
aprendeu a figura por VARIANTE (`quatro_figura:<figura>:<folga>`; os controles são o quadrado e o
L com folga 3). As versões medidas no controle (30 posições cada, contra o Tex):

| versão da nota | quadrado | L |
|---|---|---|
| v1: só o lugar mais perto, com a prova | 19 | 22 |
| soma dos lugares, com a prova | 20 | 21 |
| pior caso depois da resposta (2 meios-lances) | 8 | 7 |
| soma, sem a prova | 23 | 23 |
| média depois da resposta, sem a prova | 24 | 24 |
| **soma depois do bloqueio, sem a prova (a que ficou)** | **23** | **25** |

O pior caso paralisa (qualquer figura se tapa com uma resposta, e todo lance passa a valer igual).
⚠️ **O controle fica em ~0,80, abaixo do "quase sempre" que a proposta pedia.** O que se apurou:

- a falha **não depende do adversário**: contra a Cacau, a Pita e o Magno o perseguidor-Magno
  formou de 19 a 23 de 30, o mesmo que contra o Tex;
- nem da posição de saída: o número de ameaças do adversário (0, 1, 2 ou mais: 73%, 77% e 73%
  de cumprimento), o lado de quem resolve (68% e 80%) e a posição aberta ou já decidida pela busca
  (69% e 64%) não separam as falhas;
- o rastro lance a lance mostrou três modos de falha, ⚠️ **sem contagem de quantas falhas são de
  cada um**: (a) a casa que falta à figura é a 4ª de uma linha que uma peça que JÁ estava no
  tabuleiro completa, e o adversário é obrigado a bloqueá-la. ⚠️ Não é a ameaça da própria figura:
  o bloqueio na ponta da barra do L não desfaz o L (observação do dono, 23/10). É a figura
  deslocada em relação às peças antigas: na posição #14 do L, a coluna 3 tinha X nas linhas 1 a 3,
  o L com a barra ali não cabia (o pé seria do adversário), e o único L possível pedia a casa
  (3, 4), a 4ª da vertical; (b) o adversário ocupa a última casa pelo jogo dele; (c) a posição
  fica tão tensa que quase todo lance entrega a vitória ou a ganha (vencer sem a figura também
  perde o desafio). ⚠️ A nota que prevê o bloqueio (a que ficou) mediu o mesmo que a soma sem ela
  (23 a 25 de 30 nas duas): ela não prova que (a) é a causa dos ~20%;
- ⚠️ **e há margem**: uma busca exaustiva dos lances da pessoa contra as respostas REAIS do Tex
  (determinísticas pela semente) formou o L em 5 das 6 falhas, quase sempre com poucas respostas.
  Ela sabe o que o adversário vai jogar, e o perseguidor não pode saber; mas mostra que o teto
  não é o da posição.

**O lote** (folga 2; os controles na 3), cumpriu de 30:

| figura | Magno que só vence | Cacau · Pita · Tex · Magno perseguindo |
|---|---|---|
| L (3) | 4 | 6 · 13 · 23 · **25** |
| igual | 6 | 7 · 13 · 24 · **24** |
| quadrado (3) | 2 | 7 · 11 · 18 · **23** |
| i | 1 | 6 · 16 · 22 · **23** |
| losango | 5 | 8 · 14 · 22 · **23** |
| z | 5 | 4 · 13 · 15 · **19** |
| c | 0 | 0 · 7 · 11 · **14** |
| t | 0 | 0 · 3 · 8 · **9** |
| v_grande | 0 | 0 · 1 · 7 · **7** |
| xis | 2 | 4 · 3 · 7 · **7** |
| mais | 0 | 0 · 1 · 3 · **3** |

O ganho sobre o Magno que só vence é grande em todas (0 a 6 contra 3 a 25), e a escada sobe a
cada degrau nas figuras de 4 peças: **ligado em `SOLUCIONADOR_POR_TIPO`**. As de 5 peças (c, t,
mais, V, xis) ficam baixas para o próprio Magno.

**4. O piso de 9 meios-lances, conferido no gerador.** Uma fumaça de 1 dia (quadrado, igual,
losango e T, folga 2) com e sem o piso: sem ele, as soluções têm de 3 a 7 meios-lances (o desafio
"de 10 segundos" que o dono recusou); com ele, os 3 candidatos saem igual, em 22 a 63 s, depois de
descartar 12 a 22 posições curtas. O piso não mata o tipo: escolhe as posições em que formar a
figura leva 5 lances ou mais, e nelas o gabarito já provou que o perseguidor-Magno forma. ⚠️ É
nessas posições, e não nas 30 do pareado, que a régua mede.

**Alternativas consideradas.** Adaptar a prova forçável à figura (a poda pela vitória não vale, e
contra a defesa do jogo ela quase nunca provaria); um perseguidor com busca que consulte o
adversário (ele conheceria a resposta do personagem do dia, e a régua mediria quem sabe o futuro,
e não uma pessoa); mais variantes da nota (as cinco medidas param todas perto de 0,80).

**Provas.** `test_perseguir_objetivo_quatro.py` (o lance que forma a figura achado com a grade; o
Magno persegue sem pedir o lance do nível; a prova não é consultada; a soma vale mais com mais
lugares; o bloqueio da vitória pronta entra na nota, e com duas não entra);
`test_figuras_quatro.py` (o `quem` explícito vence a vez; os custos e a distância leem a mesma
conta); `test_solucionadores.py` (a figura ligada). **Mutações 11/11.**

⚠️ **Nada vai ao ar com este push**: o tipo continua em `RECEITAS_FORA_DO_AR`. O perseguidor
ligado só é usado quando o gerador gera a figura, o que hoje só o medidor faz.

**Comando do dono (a triagem de 9 dias; ~40 min a 1h30, retomável):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_figura --com-regua --dias=9
```

As 33 variantes (onze figuras × folga 1 a 3) em 9 dias: 297 unidades, contra as 36 do Encoste
(~15 min); uma unidade sozinha (quadrado, folga 2, 1º dia) levou 45 s e gerou os 3 candidatos
com o piso ativo. Pode ser interrompida com Ctrl+C e retomada com o mesmo comando. Critério da triagem, como no Encoste:
**6 de 9 dias na escada**; as que passarem vão aos 18 dias (12 de 18). ⚠️ Prioridade do dono
(§8zzzr): figura que só ficar na escada contra os adversários fracos sobe com `co_personagens`
restrito, em vez de ficar fora - a triagem diz qual.

## 2026-10-23 (4) — "Forme a figura": a triagem de 9 dias e a grade dos 18 (T148 da spec 010)

**Contexto.** A triagem da entrada anterior rodou (297 unidades, 6,9 h de CPU somadas;
`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura.txt`). Critério combinado:
6 de 9 dias na escada.

**O resultado**, dias na escada por folga 1 · 2 · 3:

| figura | folga 1 | folga 2 | folga 3 |
|---|---|---|---|
| t | 5 | **6** | **7** |
| mais | 5 | 4 | 4 |
| z | 4 | 4 | **6** |
| igual | **6** | **7** | 5 |
| losango | **7** (apertado: 2 de 3) | **6** | 5 |
| c | **6** | 5 | **6** |
| i | 3 (sem desafio em 2 dias) | **6** (no limite: 1 de 3) | **6** (apertado) |
| quadrado | 3 (no limite) | **7** | **7** |
| l | 4 (sem desafio em 1 dia) | 5 | 4 |
| v_grande | 4 | 4 | 4 |
| xis | 5 | 5 | **7** |

**Decisão.** As 14 em negrito (8 figuras) ficam no editorial, escritas como pares
`(figura, folga)`, e vão aos 18 dias (os dias 10 a 18, critério 12 de 18, como o Encoste). As
outras 19 saem do editorial; ⚠️ **as figuras continuam no catálogo** (`figuras_quatro.py`): a
figura é dado, e sai só a variante. Cadeado novo:
`test_as_variantes_da_figura_sao_as_14_da_triagem_e_do_catalogo` (um nome errado não daria
erro, só um dia sem candidato). O `test_na_figura_o_teto_do_gabarito_e_o_prazo_DESTE_candidato`
passa a ler 15, o teto da nova variante 0 (T, folga 2).

**O mais, o L e o V grande não são o caso da §8zzzr item 7.** O relatório não imprime o
adversário do dia, mas ele é o mascote que falta na linha da régua (quem enfrenta não se mede
contra si). Separando por ele, os dias fora dessas três figuras se concentram com a **Cacau e a
Pita de adversário** (de 1 a 3 dias na escada em 4 ou 5), e com o **Magno de adversário** ficam na
escada em 1 ou 2 dias de 2. É o contrário do que o item 7 previa ("só na escada contra os
fracos"), e com 2 ou 3 dias por adversário não dá para afirmar mais do que isso: a regra do item
7 não se aplica, e restringir essas figuras ao Tex e ao Magno seria outra decisão (do dono). O
tipo não falta na 1.4.0: são 8 figuras.

**De passagem: o docstring de `_potencial_da_figura`** (`motores/quatro/perseguir_objetivo_quatro.py`)
dizia que a pessoa "arma as próprias linhas e o adversário bloqueia a casa da figura". O certo,
como na entrada anterior: o bloqueio só derruba a figura quando a casa que falta é a 4ª de uma
linha que uma peça ANTIGA completa (a #14 do L), e a nota que prevê o bloqueio mediu o mesmo que
sem ela. Ficou para agora porque mudar `motores/` troca o carimbo do diário; com `--do-dia=10`
os dias 1 a 9 não são medidos de novo, e a poda do editorial já trocava o carimbo.

**Alternativas consideradas.** Levar as 33 aos 18 dias (as 19 de fora precisariam de 7 a 9 dias
na escada em 9 para chegar a 12, o que nenhuma triagem mostrou); restringir o mais, o L e o V
grande à Cacau e à Pita já agora (os dados apontam o contrário).

**Comando do dono (os dias 10 a 18; ~20 a 40 min, retomável):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_figura --com-regua --dias=18 --do-dia=10
```

São 14 × 9 = 126 unidades (43% do tempo de CPU da triagem). Eu leio
`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura.txt` e somo aos 9 dias daqui:
12 de 18 promove (T150).

## 2026-10-23 (5) — "Forme a figura": a régua de 18 dias, e a promoção espera o app (T148/T150 da spec 010)

**Contexto.** Os dias 10 a 18 das 14 variantes rodaram (o relatório sobrescreveu o da
triagem; os 9 primeiros estão na entrada anterior). Critério: 12 de 18 dias na escada.

**O resultado** (triagem + dias 10 a 18):

| variante | dias 1-9 | dias 10-18 | 18 dias |
|---|---|---|---|
| z 3 | 6 | 6 | **12** (no limite) |
| igual 1 | 6 | 8 | **14** (um dia com 1 candidato só) |
| igual 2 | 7 | 8 | **15** |
| i 2 | 6 | 8 | **14** |
| i 3 | 6 | 8 | **14** |
| quadrado 2 | 7 | 8 | **15** |
| quadrado 3 | 7 | 6 | **13** |
| xis 3 | 7 | 6 | **13** |
| t 2 · t 3 | 6 · 7 | 4 · 4 | 10 · 11 |
| losango 1 · 2 | 7 · 6 | 2 · 4 | 9 · 10 |
| c 1 · c 3 | 6 · 6 | 4 · 4 | 10 · 10 |

**Passam 8 variantes, de 5 figuras** (z, igual, i, quadrado, xis). O editorial fica com elas,
ainda fora do ar. O T, o losango e o C saem, como o mais, o L e o V grande na triagem; as onze
figuras continuam no catálogo.

**Por adversário, nos 18 dias** (o adversário é o mascote que falta na linha da régua): com a
**Cacau** de adversário, 12 das 14 ficaram na escada em 0 a 2 dias de 4 (o quadrado, em 4 e 3);
com o **Magno**, em 2 a 4 de 4. É o mesmo sinal da triagem, e o contrário do que a §8zzzr item
7 previa ("só na escada contra os fracos"). Excluir a Cacau do adversário (como o "sem o meio",
§8zzzp) é decisão do dono, e está perguntada.

**A promoção (T150) espera a T149, e não o contrário.** Ao mover a receita e o editorial para o
ar, cinco cadeados quebraram. Quatro são contas escritas à mão, que a promoção atualiza
(`test_cada_tipo_do_quatro_mora_de_UM_lado_so`, `test_o_alvo_quatro_mede_os_tipos_fora_do_ar`,
o `figura` nos parâmetros de exemplo de `test_a_receita_monta_uma_chegada_VALIDA`, e os dois de
`test_tipos_propostos.py`: o "quem não fez nada" precisa entregar a grade, e o "nenhuma proposta
repete a chegada" lê `comparador`, que a cláusula `figura` não tem). O quinto é a dependência
real: `test_medidas_do_feito.py` recusa tipo no ar cuja frase de feito o app não declara
(`desafioObjetivoQuatroFigura` em `medidasDoFeitoPorObjetivo`, e o manifesto regerado). Isso é
a T149. A mudança foi desfeita; antes da T149, um push publicaria no `des` um desafio que o app
mostraria como "atualize o app".

**O que entra agora:**

- o editorial com as 8 variantes (fora do ar), e o cadeado dos pares passa a 8;
- o `test_na_figura_o_teto_do_gabarito_e_o_prazo_DESTE_candidato` lê 17, o teto da nova
  variante 0 (Z, folga 3). ⚠️ Nas posições desse caso nenhum prazo chega a 8 lances, então o
  15 também passaria: o caso trava o aperto para `2M - 1`, e não o teto declarado;
- **cinco vetores novos, `quatro-figura-no-ar-*`**, um por figura que vai ao ar, com a chegada
  montada pela própria receita (os 13 da T146 conferem a regra com desenhos escritos à mão). Se
  o catálogo mudar um desenho, o vetor muda junto. O gerador lê a receita dos dois dicionários
  (`_RECEITA_DA_FIGURA`), e a promoção não precisa mexer nele; o substituto `_TipoDaFigura` saiu.
  Os 93 vetores antigos saíram idênticos; o juiz em Dart concorda nos 98.

**Alternativas consideradas.** Promover agora e deixar o push esperar a T149 (como o Encoste
esperou a 0037): não serve, porque o commit teria a suíte vermelha; segurar o push não segura
o teste.

## 2026-10-23 (6) — "Forme a figura": as dezenove figuras numa rodada de 36 dias (spec 010)

**Contexto.** As duas rodadas anteriores mediram só o primeiro lote da proposta (11 das 19
figuras válidas). O dono decidiu medir tudo de uma vez, com uma janela maior, e refinar depois
(`DECISOES-do-dono.md` §8zzzs).

**Decisão.**

1. **O segundo lote entra no catálogo** (`job/figuras_quatro.py`, família `segundo_lote`): ⊥
   (`t_invertido`), `piramide`, `u` (oco ou cheio), `v`, `escada`, `n`, `i_longo` e
   `igual_sanduiche`, com os desenhos da tabela da proposta. Os números da tabela (peças, apoios,
   maior linha, lugares) entram por extenso em `test_figuras_quatro.py`; as oito passam nas
   recusas e se formam numa partida de verdade. A sondagem (1.722 posições): todas acham lugar,
   de 58% (o `v`, que tem 3 peças) a 93% (o ⊥) das posições na faixa de 2 a 6.
2. **O editorial volta à grade completa**, ainda fora do ar: 19 figuras × folga 1 a 3 = 57
   variantes (o cadeado passa a ser a grade, com 57 por extenso). Os resultados das rodadas de
   9 e 18 dias ficam no comentário como registro.
3. **O relatório separa por adversário.** A régua não mede o adversário do dia
   (`regua.medir_candidato`), então a linha cita três mascotes e o que falta é ele
   (`adversario_da_linha`). Cada variante ganha a linha "por adversario do dia", e o fim do
   relatório, um QUADRO com o total, o por adversário e o que sobraria **sem a Cacau** - uma
   leitura dos mesmos dias, e não uma medição com a restrição (com ela, o rodízio de
   adversários mudaria de dia). `MASCOTES` é escrito no script e conferido contra
   `regua.ESCADA_ALVO`.

**Fumaça.** Um dia, sem régua: o `v` (folga 2) gerou 2 de 3 candidatos em 65 s, e o igual
sanduíche, 3 de 3 em 30 s.

**Alternativas consideradas.** Medir só o segundo lote, e depois a restrição sem a Cacau numa
rodada própria (eram duas rodadas a mais para o dono); manter 18 dias (com quatro adversários
em rodízio, 4 ou 5 dias por adversário, pouco para decidir a restrição).

**Comando do dono (36 dias; ~5 a 7 h, retomável - pode rodar à noite e ser interrompido):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_figura --com-regua --dias=36
```

São 57 × 36 = 2.052 unidades. ⚠️ O catálogo e o editorial mudaram, então o diário não aproveita
as rodadas anteriores: tudo é medido com o código de agora. Eu leio
`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura.txt`, começando pelo QUADRO.


## 2026-10-23 (7) — "Forme a figura": os 36 dias, a poda e o resgate sem a Cacau (spec 010)

**Contexto.** A rodada de 36 dias das 57 variantes terminou (entrada anterior; relatório em
`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura.txt`). Critério: 24 de 36 dias na
escada. Decisão do dono em `DECISOES-do-dono.md` §8zzzt.

**O resultado.** Passam **12 variantes, de 7 figuras**, com os quatro adversários:

| figura | folga | dias na escada |
|---|---|---|
| igual | 1 · 2 · 3 | 29 · 29 · 28 |
| quadrado | 2 · 3 | 30 · 26 |
| i | 2 · 3 | 27 · 27 |
| i_longo | 2 · 3 | 26 · 25 |
| igual_sanduiche | 3 | 28 |
| z · xis | 3 · 3 | 24 · 24 (no limite) |

⚠️ **A medição é determinística**: os dias 1 a 18 desta rodada repetiram a régua de 18 dias
variante a variante (z 3: 12; igual 2: 15; t 3: 11; losango 1: 9...).

⚠️ **Contra a Cacau de adversário os substitutos fortes resolvem MENOS**: nos dias em que ela é
a adversária, somando as 57 variantes, o Magno ficou abaixo da faixa dele 258 vezes, o Tex 183,
a Pita 70 (acima, só 19 e 4). Hipótese, não conferida: o substituto não lê o objetivo e, contra
uma adversária fraca, ganha a partida sem formar a figura. O diário só registra
"resolveu ou não".

**Decisão.**

1. **O editorial fica com 20 variantes**, ainda fora do ar: as 12 aprovadas (`co_personagens`
   `None`) e as **8 do resgate sem a Cacau** (`_FIGURA_SEM_A_CACAU`, pita, tex e magno), que
   lidas sem os dias da Cacau passaram de 18 de 27: t 1 · 2 · 3 (18, 20, 22), piramide 1 (21),
   i_longo 1 (19), igual_sanduiche 2 (19), losango 1 e v_grande 3 (18, no limite). A variante 0
   continua o Z com folga 3 (teto 17).
2. **A restrição é por variante**, a primeira do editorial. O job já a lia da variante
   publicada (`job/__main__.py`, `publicacao.co_personagens`); **o medidor não**: lia sempre a
   da variante 0 (`botoes_da_candidata`). Agora a `Candidata` tem `personagens`, com a marca
   `HERDA_OS_PERSONAGENS` para as de estudo (`None` já quer dizer "os quatro"), e as candidatas
   do editorial, no ar e fora dele, saem de uma função só (`candidata_da_publicacao`) - eram
   duas cópias, e a correção numa só deixaria o "Forme a figura" (fora do ar) medido errado.
   Casos: `test_cada_variante_chega_ao_gerador_com_os_ADVERSARIOS_dela` e
   `test_as_candidatas_do_editorial_levam_os_ADVERSARIOS_de_cada_variante` (2/2 mutações pegas).
   O cadeado `test_so_os_tipos_restritos_fogem_do_rodizio` aceita a restrição por variante só
   no `quatro_figura`, com a lista do resgate por extenso.
3. **Rodada de confirmação** (comando abaixo): as 20 variantes. As 12 aprovadas são o
   CONTROLE: pela determinística, têm de repetir os números de cima; diferença ali é defeito do
   medidor, e não resultado.
4. Os vetores `quatro-figura-no-ar-*` das figuras novas no ar (i_longo, igual_sanduiche e as
   que o resgate aprovar) entram na T150, depois da confirmação, de uma vez.

**Alternativas consideradas.** Tirar a Cacau do tipo inteiro (21 variantes pela releitura, mas a
pessoa perderia a adversária mais fácil em todo dia de figura, e seria preciso medir as 21 de
novo); subir só as 12 (o T, a pirâmide e o losango ficariam fora da 1.4.0); medir só as 8 (o
diário não aproveita as 12, porque a impressão do código muda com o editorial, e um filtro por
variante seria opção nova no medidor para poupar ~45 minutos de máquina sem ninguém olhando - e
perderia o controle).

**Comando do dono (20 variantes × 36 dias; ~1 h a 1 h 30, retomável):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_figura --com-regua --dias=36
```

O relatório das 57 variantes ficou guardado em `medicoes/medir_variantes_do_editorial/relatorio_quatro_figura_57_variantes_36_dias.txt`
(a rodada nova grava por cima do `relatorio_quatro_figura.txt`). Eu o leio direto: primeiro o
QUADRO, e nele as 12 de controle.

## 2026-10-23 (8) — "Forme a figura": a confirmação do resgate sem a Cacau (spec 010)

**Contexto.** O dono rodou a confirmação da entrada anterior (20 variantes, 36 dias). Critério de
sempre, 24 de 36 dias na escada (`DECISOES-do-dono.md` §8zzzt item 3). Relatório guardado em
`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura_confirmacao_20_variantes_36_dias.txt`.

**O controle fechou.** As 12 aprovadas repetiram o QUADRO das 57 variantes número a número (os
dias na escada, a divisão por adversário e o "sem a Cacau"): o medidor que aprendeu a ler a
restrição por variante não mudou nada nas variantes sem restrição.

**O resgate.** Sem a Cacau no rodízio de adversários (Pita, Tex e Magno, 12 dias cada):

| variante | lida sem a Cacau (de 27) | medida (de 36) | |
|---|---|---|---|
| losango 1 | 18 | **29** | ✅ |
| i_longo 1 | 19 | **26** | ✅ |
| t 1 · 3 | 18 · 22 | 23 · 23 | ⛔ por um dia |
| v_grande 3 | 18 | 23 | ⛔ por um dia |
| igual_sanduiche 2 | 19 | 22 | ⛔ |
| t 2 · piramide 1 | 20 · 21 | 20 · 20 | ⛔ |

⚠️ **A releitura errou para os dois lados**: o losango, lido no limite, foi a melhor do resgate;
o t 3, lido com folga, caiu. Com outros dias no rodízio o resultado muda mais do que a conta
previa - foi o motivo da confirmação.

⚠️ **No T o problema não é a Cacau**: por adversário do dia, o T 1 fica 6/12 contra a Pita, 8/12
contra o Tex e 9/12 contra o Magno (o T 3: 6 · 7 · 10). Os dias que caem são de substitutos
FORTES abaixo da faixa (o Magno em 0,40-0,70 onde a faixa pede 0,75), e não de fracos acima.
Restringir aos adversários fracos não o salvaria.

**Decisão (aplica o critério já escrito).** O editorial do `quatro_figura` fica com **14
variantes de 8 figuras**, ainda fora do ar: as 12 com os quatro adversários e o losango 1 e o
i_longo 1 sem a Cacau. Saem t 1 · 2 · 3, piramide 1, igual_sanduiche 2 e v_grande 3 (as figuras
continuam no catálogo). Cadeados atualizados: `test_as_variantes_da_figura_sao_as_da_poda_dos_36_dias`
e `RESGATE_DA_FIGURA_SEM_A_CACAU` (mutação "losango sem restrição" pega pelos dois).

**Alternativas consideradas.** Afrouxar o critério para o T, que perdeu por um dia em duas
folgas (recusada: o limiar foi escrito antes da medição, e é o mesmo dos outros tipos); restringir
o T aos adversários Tex e Magno (a releitura dá 17 de 24, mas tira justamente o adversário fácil
que o dono quis garantir no §8zzzr item 7, e precisaria de outra confirmação) - fica como pergunta
ao dono, sem nada mudado.

**Próximo.** T149 (o app: frase do feito, objetivo, capacidade, miniatura do artefato), depois a
T150 promove as 14 com os vetores `quatro-figura-no-ar-*` das figuras novas (i_longo,
igual_sanduiche, losango).

## 2026-10-27 — "Forme a figura": o desenho viaja também no enunciado (T149 da spec 010)

**Contexto.** A frase do tipo é uma só para todas as figuras (*"Forme esta figura em até 5 lances
contra Tex"*), e o app desenha a figura ao lado dela em sete lugares (o artefato
`design/arena-q4-figura*.jsx`). Até aqui o desenho só viajava na chegada (a cláusula `figura`,
T146). ⚠️ Mas o Histórico lê os dias do mês pelo `meu-mes`, que traz o OBJETIVO de cada dia e
não a chegada: o dia passado de figura sairia com *"Forme esta figura"* e figura nenhuma.

**Decisão (minha, técnica).** A receita `quatro_figura` passa a pôr o desenho também em
`js_objetivo.figura` (a lista de linhas, como na cláusula), lido do MESMO item do catálogo
(`job/figuras_quatro.py`). O app MOSTRA pelo enunciado, em toda tela, e JULGA pela chegada. O
novo cadeado `test_o_enunciado_leva_o_MESMO_desenho_da_chegada` (as 19 figuras) trava que os
dois sejam iguais: divergindo, a pessoa veria uma figura e seria julgada por outra.

- O `js_objetivo` já levava o que não é espaço de frase (`variante`, `modalidade`); o ICU
  ignora valor que a frase não usa.
- Nada publicado muda: o tipo está fora do ar (a T150 o promove), e nenhum desafio de figura
  foi gravado com o `js_objetivo` antigo.
- No mesmo passo: a frase de feito do app (`desafioFeitoQuatroFiguraEmLances`, só a janela
  gasta) entrou no manifesto `contratos/medidas_do_feito.json`, a cópia
  `contratos/frases_objetivo_pt.json` foi regerada, e `test_medidas_do_feito.py` deixou de
  esperar a figura sem entrada (o auxiliar `_janela_da_receita` passa um nome de figura do
  catálogo, porque o parâmetro dela é um nome, e não uma contagem).

**Alternativas consideradas.** (a) Mandar a chegada no `meu-mes` - mudaria a rota e o
consumidor do mês para servir a um tipo só, e a chegada é mais do que a tela precisa; (b) o
Histórico sem a figura - o pedido do dono é a miniatura "em todo lugar onde a frase aparece"
(T149); (c) o app mostrar pela chegada onde ela existe e pelo enunciado no Histórico - duas
fontes para o mesmo desenho, que divergiriam em silêncio. Ficou uma fonte para mostrar.

**Fecha a pergunta do T da entrada "2026-10-23 (8)"** (decisão do dono, 27/10/2026,
`DECISOES-do-dono.md` §8zzzt item 7): o T fica **fora da 1.4.0**, sem a restrição a Tex e
Magno e sem nova confirmação. Continua no catálogo, sem variante no editorial. A T150 promove
as 14 variantes de 8 figuras.

## 2026-10-27 (2) — "Forme a figura": a exclamação vai à régua, e a figura em metade dos dias do Quatro (spec 010)

**Contexto.** Antes da T150, o dono viu o que ela poria no ar e pediu duas coisas
(`DECISOES-do-dono.md` §8zzzu, no frontend): a exclamação, que nunca foi medida, e que a
figura não fosse rara. Com um tipo entre dez, sem peso, ela sairia em menos de 1 dia por mês
no começo da adoção do Quatro (1 dia em 6 do calendário) e em 1 por mês no rodízio pleno.

**Decisão 1: a exclamação entra no catálogo e é medida antes da T150.** O desenho é
`X X X O X`, de cima para baixo, numa coluna (`job/figuras_quatro.py`, família
`terceiro_lote`). A casa entre o ponto e a haste é `O`, e não `.`: com a peça da pessoa ali a
coluna viraria uma torre de 4 (vitória) antes de a figura fechar. As contas são as do i longo
(4 X, 1 O, nenhum apoio, maior linha 3, 14 lugares), de que ela é o espelho vertical. As três
folgas entram no `EDITORIAL_FORA_DO_AR`, com os quatro adversários, depois das 14 aprovadas.

**Comando do dono (17 variantes × 36 dias; ~1 h a 1 h 15, retomável):**

```powershell
cd D:\Desenvolvimento\arena-sagaz\arena-sagaz-backend
.venv\Scripts\python -u scripts\medir_variantes_do_editorial.py quatro_figura --com-regua --dias=36
```

A impressão do código mudou, então o diário não aproveita nada: as 14 aprovadas são medidas
de novo e servem de CONTROLE (a medição é determinística; diferença nelas é defeito do
medidor). O relatório grava por cima de `relatorio_quatro_figura.txt`; os das duas rodadas
anteriores estão guardados com nome próprio na mesma pasta. Critério de sempre: 24 de 36
dias na escada. A variante da exclamação que não passar sai do editorial antes da promoção.

⚠️ **Enquanto a medição roda, nada muda em `job/` nem em `motores/` nesta pasta**: a
impressão cobre esses `.py`, e os processos do medidor importam o código. A regra da
frequência e a T150 são escritas num *worktree* e entram depois.

**Decisão 2: a figura ocupa metade dos dias do Quatro.** O Pontinhos e as damas continuam
com os mesmos dias; o que muda é a divisão dos dias do Quatro (um sim, um não para a figura).
Em 30 dias do Desafio do Dia: 2 a 3 dias de figura no começo, 5 no rodízio pleno. A regra entra
com a T150.

**Alternativas consideradas.** Medir a exclamação depois da 1.4.0 (cabe, a figura é dado; o
dono preferiu antes) e não incluí-la. Para a frequência: deixar sem peso, 2 de cada 3 dias e
todos os dias do Quatro (os outros nove tipos ficariam raros ou sairiam).

## 2026-10-27 (3) — "Forme a figura" no ar, e em metade dos dias do Quatro (T150 da spec 010)

**Contexto.** A T149 pôs a figura no app; a T150 a promove. Antes dela, o dono pediu que a figura
não fosse rara (entrada anterior; `DECISOES-do-dono.md` §8zzzu item 4). Escrito num *worktree*
(`arena-sagaz-backend-t150`, branch `t150-figura`) enquanto a régua da exclamação rodava na pasta
principal: a impressão do código do medidor cobre `job/` e `motores/`.

**Decisão 1: a promoção.** `quatro_figura` saiu de `RECEITAS_FORA_DO_AR` e de
`EDITORIAL_FORA_DO_AR` e entrou em `RECEITAS` e `EDITORIAL` (promover é mover). Vetores
`quatro-figura-no-ar-*` novos para o i longo, o igual sanduíche e o losango (uma fita por
figura, do tabuleiro vazio, que fecha no último lance da janela); o juiz em Dart concorda nos
três (`test/core/desafios/vetores_verificacao_test.dart`). Cadeados atualizados:
os que a retomada de 23/10 listava (`test_cada_tipo_do_quatro_mora_de_UM_lado_so`,
`test_o_alvo_quatro_mede_os_tipos_fora_do_ar` 3 → 2, `test_a_receita_monta_uma_chegada_VALIDA`
com `figura`, e os dois de `test_tipos_propostos.py`: a grade vazia de quem não jogou e a forma
de uma cláusula `figura`, que não tem chave nem comparador).

**Decisão 2: o tipo em destaque** (`gerador.TIPO_EM_DESTAQUE = {"quatro": "quatro_figura"}`).
- **O tipo:** `escolher_tipo` devolve a figura quando o dia anterior do Quatro na fila NÃO foi de
  figura e o seguinte (se já existir: buraco no meio da fila) também não; senão, o rodízio de
  sempre sem ela. No fim da fila, que é o caso de todo dia, isso é exatamente um sim, um não.
- **A fila** é lida por `RepositorioDoJob.vizinhos_do_destaque`: o tipo do dia anterior e do
  seguinte daquele jogo (`LIMIT 1`, **sem janela**: no começo da adoção o Quatro tem um dia em
  seis, e a janela de 30 dias da `tipos_recentes` não serve para "o anterior") e quantas vezes a
  figura já saiu. Só roda no dia de um jogo com destaque no ar; os outros jogos ficam exatamente
  como eram (sem consulta a mais). ⛔ Sem a fila, `escolher_tipo` recusa alto o jogo com
  destaque: um padrão "sem vizinhos" poria a figura em todo dia do Quatro, calado.
- **A variante:** o destaque anda UMA variante por aparição (`escolher_variante`,
  `vezes_do_destaque`), e não pelo odômetro da data. Pela data, a variante só trocaria a cada
  volta dos tipos (no Quatro, ~18 dias de calendário), e com a figura em metade dos dias a mesma
  figura sairia três vezes seguidas. Por isso a **ordem do editorial virou a ordem em que as
  figuras aparecem**, e foi intercalada: vizinhas nunca são a mesma figura (nem a última com a
  primeira), e as "em pé" (i, i longo, exclamação) nunca ficam lado a lado. A variante 0
  continua o Z 3 (os botões de referência do medidor).
- O medidor de variantes ganhou o botão do destaque (medindo a figura, "sem vizinhos"; medindo
  outro tipo do Quatro, "ontem foi figura").

Testes: `tests/unitarios/test_tipo_em_destaque.py` (19: a regra, a simulação de 40 dias do Quatro
com exatamente 20 de figura alternados, duas voltas de variantes sem figura repetida em dias
seguidos, as três consultas, e a ligação em `cobrir_um_dia`) e
`test_figuras_vizinhas_no_editorial_sao_diferentes`. Mutações 6/6.

**Alternativas consideradas.** Decidir a metade pela data (a paridade da vez do Quatro): os dias
do Quatro saem de uma conta de adoção que muda de faixa, e a paridade trocaria de fase a cada
mudança, com duas figuras seguidas ou nenhuma por semanas; a fila diz o que de fato saiu.
Guardar o índice da variante no banco para o rodízio da figura: pediria migração, e a contagem
das aparições dá o mesmo número sem ela. Deixar o odômetro da data para a variante da figura:
recusada pelo efeito na tela (a mesma figura três vezes seguidas).

**Decisão 3: a régua da exclamação (entrada anterior) a deixou FORA.** Os 36 dias com as 17
variantes (`medicoes/medir_variantes_do_editorial/relatorio_quatro_figura.txt`, 27/10):

| variante | dias na escada | por adversário (cacau · pita · tex · magno) | sem a Cacau |
|---|---|---|---|
| exclamação 1 | 11 de 36 | 0 · 4 · 2 · 5 de 9 | 11 de 27 |
| exclamação 2 | 19 de 36 | 1 · 5 · 6 · 7 de 9 | 18 de 27 |
| exclamação 3 | 21 de 36 | 3 · 4 · 7 · 7 de 9 | 18 de 27 |

O critério é 24 de 36 com os quatro adversários (`DECISOES-do-dono.md` §8zzzu item 3), e
nenhuma folga chega. As 14 aprovadas, medidas de novo na mesma rodada como CONTROLE,
repetiram número por número o quadro da confirmação de 23/10: a impressão do código mudou e o
medidor continua determinístico. Saíram do editorial as três folgas e o vetor da exclamação
(que nunca chegou a um commit); a figura continua no catálogo (`job/figuras_quatro.py`), como
o T e o "+". O editorial fica com **14 variantes de 8 figuras**, na ordem intercalada.

**Alternativa considerada:** o resgate sem a Cacau, como no losango e no i longo 1. As folgas 2
e 3 ficam exatamente no limiar lido (18 de 27), mas a fraqueza não é a Cacau: é a Pita (4 e 5
de 9), que seria uma das substitutas nos dias da Cacau, e o T mostrou na confirmação de 23/10
que substituta fraca derruba o resgate. Ficaria para outra rodada de ~1 h, que o dono não
pediu; a figura é dado, e pode voltar depois da 1.4.0 sem versão nova do app.


## 2026-10-27 (4) — O painel inverte datas e esvazia o calendário; o modo de teste do `des`; a geração em sequência

**Contexto.** O dono quer testar no aparelho todos os tipos de desafio do Quatro antes da 1.4.0:
resolver o de hoje, limpar as resoluções, trazer outro tipo para hoje, resolver de novo. Três
travas do painel impediam o ciclo, e a fila do job não sabia gerar um tipo escolhido. As
decisões do dono estão em `DECISOES-do-dono.md` §8zzzv do app.

**Decisão 1: inverter duas datas (`servico.inverter_dias`, rota `/painel/desafios/inverter`), no
`des` e no `prd`.** Os dois desafios saem do seu dia, então as travas de produção valem para os
DOIS: dia passado, dia com tentativa, janela baixada e "só aprovado vai a um dia". O
`id_desafio_dia` de cada um é preservado (`UPDATE` do vínculo, e não `DELETE` + `INSERT`).
⚠️ **A troca é em três passos, com um dia de estacionar (`DIA_DE_ESTACIONAR`, 01/01/1900)**:
`un001_dia` não é `DEFERRABLE`, e o Postgres confere a unicidade a cada linha, então um `UPDATE`
que trocasse as duas datas de uma vez recusaria a primeira linha. Cada passo confere a data de
origem no `WHERE`; se algum não acha a linha (outra aba mexeu), a transação é desfeita e a rota
responde 409.

**Decisão 2: esvaziar (`servico.esvaziar`, rota `/painel/desafios/esvaziar`), no `prd` também.**
Descarta (⛔ não apaga, RF-DES-012c) e desagenda todo desafio do primeiro dia destravado em
diante: o dia seguinte ao fim da janela baixada; no modo de teste, hoje. Motivo e confirmação
são exigidos pelo SERVIÇO, e não só pelo `required` do HTML. Fora do modo de teste, um desafio
com tentativa depois da janela para tudo antes de escrever (não deveria existir).

**Decisão 3: o modo de teste (`api/desafios/painel/modo_de_teste.py`).** Libera a janela baixada
para inverter e esvaziar, e acrescenta "Limpar resoluções" (`servico.limpar_resolucoes`), o único
ponto do painel que apaga. ⛔ Dia passado nunca é tocado, e dia com tentativa só troca de data
depois de limpo. **Duas travas**, porque o painel roda em dois lugares e o local aponta para o
banco que o dono escolher no pórtico: (1) `PAINEL_MODO_DE_TESTE`, que o supervisor do pórtico
liga só quando o banco escolhido é o `des` (e remove quando é o `prd`, mesmo herdada); (2)
`configuracoes.eh_producao` falso (`AMBIENTE=producao` no serviço `prd` do Railway).
A limpeza apaga, nesta ordem: `tb003_resolucao` (o `CASCADE` leva `tb004` da resolução, `tb006`
e `tb008`), o resto de `tb004_xp_desafio` do dia (consolo e AJUSTE do teto, sem âncora), as
`tb002_tentativa` (o `CASCADE` leva `tb005` e o consolo) e `tb007_desafio_impedido` (aponta para
o vínculo sem `CASCADE`; ganhou a constante `TB_DESAFIO_IMPEDIDO` em `modelos_evento.py`). As
partidas do log ficam (append-only). ⚠️ **O XP já somado em `progressao.tb001_progressao_usuario`
não volta**: é um total sem extrato por dia. ⚠️ **O teto de 30 XP é por VÍNCULO** (`_creditar`
lê o já creditado pelo `id_desafio_dia`), então cada desafio trazido para hoje paga o seu XP.
O SQL novo foi planejado (`EXPLAIN`, sem executar) contra o `des` numa transação somente-leitura:
os sete comandos sem erro.

**Decisão 4: a geração em sequência (`job/sequencia_de_tipos.py`).** `rodar_job_local.py
--sequencia "quatro_figura[figura=z], quatro_segurar_magno, quatro_vencer_em_n@tex"` gera
aqueles tipos, um por dia livre, na ordem; `--jogo quatro` sozinho, um de cada tipo no ar. Só no
`des`. Genérica: o nome do tipo diz o jogo. Escolhas: sem colchetes vale a PRIMEIRA variante do
editorial (e não o odômetro da data: quem testa quer saber o que sai); a lista é conferida
inteira ANTES do motor (tipo fora do ar, variante inexistente, personagem recusado, jogo
errado, todos numa mensagem); o tipo forçado chega ao `gerar_candidatos` (`tipo_forcado`) para as
duas escolhas concordarem; pedido que falha NÃO é reprisado e passa o dia ao pedido seguinte;
acabada a lista o job para de gerar; a fila NÃO é compactada nessa execução (a compactação
puxaria desafios de depois para os dias livres); sem `--dias`, o plano vai ao teto (30). Pedido
que falhou ou sobrou sai com código 1.

**Alternativas consideradas.** Apagar os desafios ao esvaziar (o pedido original do dono):
recusada por ele mesmo, depois da proposta — o descarte tem o mesmo efeito na tela e não exige
apagar régua e medições em cascata. Tornar `un001_dia` `DEFERRABLE` para trocar num `UPDATE` só:
pediria migração numa tabela que já está no `prd`, por uma troca que três `UPDATE` resolvem.
Limpar só as resoluções do dono: recusada por ele. Escolher a variante pelo odômetro da data
dentro da sequência: tornaria imprevisível o que sai.

**Testes.** `tests/unitarios/test_painel_troca_e_modo_de_teste.py` (41: as duas travas, a troca
com as travas dos dois lados, a troca interrompida desfeita, a limpeza, o esvaziamento nos dois
modos, a página e as rotas) e `tests/unitarios/test_sequencia_de_tipos.py` (22: a leitura, a
conferência, a ordem, a falha sem reprise, a lista que acaba, a que sobra, a fila sem
compactação, e o controle com compactação). `tests/unitarios/test_rodar_job_local.py` ganhou
os casos das opções novas (o `prd` recusa, não se combinam com `--forcar-jogo`, a ordem chega
ao job, o plano vai a 30, e a sequência inválida para ANTES do motor), e
`painel/testes/test_supervisor.py` o do modo de teste só com o `des`. ⚠️ **Um vazamento
antigo apareceu na suíte inteira**: a fixture do lançador fazia `delenv` de
`DESAFIO_DIAS_A_COBRIR` ausente, o que não registra nada para desfazer, e o `--dias 10` de um
caso esticava o plano dos testes seguintes (o caso dos pedidos que sobram viu 9 dias em vez de
7). Agora `setenv` vem antes do `delenv`, ali e no arquivo novo. Mutações: 6 de 6 no painel; no job, 2 de 3 na primeira rodada (a
reprise no pedido sobreviveu, porque no duble ela falhava sozinha; o caso ganhou uma reprise que
sempre dá certo e passou a pegá-la) e 1 equivalente (não parar no fim da lista só imprime).


## 2026-10-27 (5) — O painel desenha o Quatro em Linha (o dia do Quatro respondia 500)

**Contexto.** Relato do dono: ao clicar em 28/10/2026 no calendário do painel, o primeiro dia
do Quatro no `des`, a página respondia *Internal Server Error*. Reproduzido com os dados do
`des` (leitura): `desenho.posicao` mandava toda posição `sequencia_lances` para o desenho do
Pontinhos, e o Quatro grava o MESMO formato (com `co_jogo: "quatro"` e `["s4", ...]`); o
Pontinhos tentou ler `s4` como traço (`H_0_1`) e estourou com `ValueError`.

**Decisão.** O desenho desvia para `desenho.quatro` quando a posição diz `co_jogo: "quatro"`,
na porta de entrada (`posicao`) e na fita (`_quadros`, que serve o gabarito e a partida de
alguém). ⚠️ **Quem monta o tabuleiro é o árbitro** (`MotorQuatro.tabuleiro`): no Quatro a
posição não é a lista de lances, porque a casa onde a peça para depende da gravidade, e o topo
de `desenho.py` manda pedir regra ao árbitro em vez de reescrevê-la. O import fica dentro da
função, e qualquer recusa do árbitro (sequência torta, modalidade desconhecida) vira o aviso
desenhado com o motivo, nunca um 500. O calendário ganhou o nome e a sigla do jogo
(`ROTULO_DO_JOGO`, `SIGLA_DO_JOGO`). `motores/__init__.py` registra o terceiro consumidor.

**Alternativas consideradas.** Aplicar a gravidade no próprio desenho (contar as peças da
coluna): seria a segunda escrita de uma regra, que é o defeito que o projeto persegue. Criar
um formato próprio do Quatro no banco: pediria migração e mudaria o que o app e o juiz já leem.

**O que ficou de fora, e por quê.** O raio-x do painel para uma tentativa do Quatro continua
sem quadros: `quadro.SQL_LANCES` junta só as jogadas do Pontinhos e das damas, e para o Quatro
o `co_lance` vem nulo (a fita fica vazia, e o painel diz que não dá para montar; não quebra).
A mesma consulta serve o Raio-X do APP, que também não tem replay do Quatro (`replayDoHub`
devolve `null` para ele). As duas metades são uma tarefa só, de produto, e foram levadas ao
dono antes de entrarem.

**Testes.** `tests/unitarios/test_desenho_quatro_no_painel.py` (8): o dia do relato abre; as
peças são as do árbitro (8 azuis e 7 vermelhas, 27 furos vazios); a peça cai no chão; a fita
quadro a quadro com o aro de ouro no último lance e "você" para o `vez_de`; sequência torta e
modalidade desconhecida viram aviso; a sequência concatenada vale sem a lista; e o controle
(o Pontinhos continua indo para o Pontinhos). Mutações: 2 de 2 (o desvio na porta de entrada e
na fita).


## 2026-10-27 (6) — O painel pinta o Quatro com as cores da TELA, e desenha a figura

**Contexto.** Olhando a fita do gabarito de um "Forme a figura" (vez do `-1`), o dono perguntou
que figura era aquela e por que o último lance também era vermelho. O último lance é mesmo de
quem resolve (são 9 lances, 5 dele e 4 do Magno, e o juiz só fecha a figura num lance de quem
resolve); o defeito era a COR: o painel pintava com o sinal cru do motor, e no app quem resolve
é sempre o J1 da tela, azul (`EstadoPartidaQuatro.jogadorDoSinalDoMotor` traduz pela vez da
posição publicada). Com `vez_de = -1`, as cores do painel saíam trocadas em relação ao telefone.

**Decisão.** `desenho.quatro` pinta pelo PAPEL: azul para quem tem a vez na posição publicada,
vermelho para o adversário. A figura do objetivo (`js_objetivo.figura`) passa a ser desenhada
ao lado da frase no cartão (`desenho.figura_quatro`: `X` azul, `O` vermelho, `_` vazia, `.`
pontilhada), com a legenda. A madeira do tabuleiro virou a faia clara do app (`PLACA_QUATRO`,
`BORDA_QUATRO`, de `CoresTabuleiroQuatro.clara`), a pedido do dono (estava escura). E, no modo de
teste, o aviso da janela baixada passou a dizer que a caixa de teste libera a troca (antes
contradizia o botão logo acima).

**Testes.** `test_desenho_quatro_no_painel.py` ganhou as cores pelo papel (7 azuis de quem
resolve, 8 vermelhas do personagem que abriu; na fita, a peça de cada lance seu entra azul), a
figura com os quatro símbolos e o cartão que a mostra, e a madeira clara. Mutação: as cores
cruas do motor reprovam 2 casos.

## 2026-10-27 (7) — O painel realça o feito no quadro do lance que cumpre o objetivo (T154 da spec 010)

**Contexto.** Pedido do dono (27/10/2026, `DECISOES-do-dono.md` §8zzzx): na fita do painel, o
quadro do lance que cumpre o objetivo devia mostrar O QUÊ foi cumprido, como o app mostra (a
figura contornada desde a T149, a linha vencedora desde a T063). Até aqui o quadro-chave tinha só
a borda dourada e o aro da última jogada; num "Forme a figura" de 9 lances, o dono procurava o Z
no tabuleiro.

**Decisão.** No Quatro, o quadro-chave (o `lance_chave` do gabarito, o
`nu_lance_cumpre_desafio` da partida de quem jogou) contorna o feito:

1. **A FIGURA**, quando a chegada tem cláusula `figura`: as casas são as da MESMA busca do juiz.
   `motores/nucleo/chegada.py` ganhou `encontrar_figura` (o ONDE, com o canto e o desenho que
   casou, original ou espelho), e `figura_formada` passou a ser ela reduzida a sim ou não - o par
   exato do app (`encontrarFigura` e `figuraFormada`). O lado é o `vez_de`, o mesmo `jogador`
   com que o job julga. O desenho é o do app: a faixa sálvia sobre uma faixa escura, abraçando a
   UNIÃO das casas (as emendas entre vizinhas), por baixo das peças.
2. **A LINHA VENCEDORA**, senão: as linhas do desfecho do árbitro (`regras.desfecho`), todas -
   o golpe duplo sai com as duas -, numa cápsula de ouro com o contorno escuro por baixo (o ouro
   sozinho some na madeira clara, como o aro), por cima das peças.
3. **Nada**, quando o quadro-chave não tem nem uma nem outra (o "Encoste", que fecha no meio).

Para isso o painel passou a ler `js_chegada` (pela VIEW `desafio.vw001_desafio`, que já a
expunha): no `DesafioNoPainel` (as três consultas que o montam) e no `RaioX`.

**Alternativas.** (a) Usar o `figura` do enunciado (`js_objetivo.figura`), que o painel já lia:
recusada - ele não traz o `espelhar`, e o realce tem de ser o que o JUIZ julgou; (b) contornar
o feito em todo quadro em que ele aparece: recusada - na partida de quem continuou depois do
objetivo (RF-DES-213), o contorno marca o INSTANTE do feito, e não onde o Z ainda está; (c) uma
busca da figura própria do painel: recusada - seria uma segunda escrita da regra, a forma de
todos os episódios de divergência.

**Falha.** Chegada que o juiz recusaria, ou um erro no juiz ou no árbitro durante o realce: o
quadro sai sem o contorno, nunca um 500 na página do dia. Figura pedida que não está no
tabuleiro (um gabarito torto) não contorna o vazio, e a linha vencedora, havendo, continua
contornada.

**Conferência.** Os 14 desafios do Quatro do `des` desenhados no quadro-chave e convertidos em
imagem com o Chrome headless: o xis, o Z e o losango (com o vermelho do meio dentro do
contorno) em sálvia; a vitória, a diagonal, a linha de cinco e as duas linhas do golpe duplo na
cápsula; o "Encoste" e o "Segurar o Magno" sem realce.

**Testes.** `test_clausula_figura.py` (+3: as casas sem o `.`, o desenho espelhado que casou, o
primeiro lugar da busca como no app) e `test_desenho_quatro_no_painel.py` (+13: o Z real do
`des` e o lado de quem resolve, só no quadro-chave e por baixo das peças, a geometria da emenda,
a vitória e a cápsula por cima, a linha sem a chegada, as duas linhas do golpe duplo, o
"Encoste", a figura ausente, a chegada inválida, o raio-x que continua depois do objetivo, a
página e o banco entregando a chegada). Mutações: 16 de 16 pegas.

## 2026-10-27 (8) — O "Forme a figura" diz o NOME da figura (T152 da spec 010)

**Contexto.** O dono tinha pedido que a frase do desafio trouxesse a figura como parâmetro, como
traz o número de lances (`DECISOES-do-dono.md` §8zzzw). A T149 fixara uma frase só para todas as
figuras ("Forme esta figura…"), e no painel ele não sabia qual era a figura sem olhar o desenho.

**Decisão.**

1. **O job publica o CÓDIGO da figura** no enunciado: `codigo_figura` no `js_objetivo` de toda
   variante de `quatro_figura` (`CHAVE_CODIGO_DA_FIGURA` em `job/figuras_quatro.py`). O código é o
   nome do catálogo (`z`, `igual`, `i_longo`…), que já era o identificador estável - por isso um
   nome do catálogo não se renomeia. Sem migração: `js_objetivo` é JSONB.
2. **A chave gravada continua `desafioObjetivoQuatroFigura`** (a genérica). Quem lê troca para a
   nomeada, `desafioQuatroFiguraNomeada` ("Forme {figura} em até…"), quando conhece o código: o
   app pelos três `.arb`, e o painel pela cópia `contratos/frases_objetivo_pt.json`, que passou a
   levar também a frase nomeada e os nomes (`PREFIXOS_DA_COPIA` em
   `api/desafios/painel/frase_objetivo.py`). A chave do nome é `desafioNomeFiguraQuatro` mais o
   código em PascalCase (`chave_do_nome_da_figura`), a mesma regra do app.
3. **Código ausente ou desconhecido cai na frase genérica**, no app e no painel: figura nova vai
   ao ar sem versão nova do app, e só o nome espera a versão seguinte.
4. **O manifesto das figuras no ar**: `contratos/figuras_quatro_no_ar.json`, gerado por
   `scripts/gerar_figuras_quatro_no_ar.py` a partir de `editorial.codigos_das_figuras_no_ar()`,
   com cópia byte-idêntica no app (`specs/010-jogo-quatro-em-linha/contracts/figuras-quatro-no-ar.json`).
   O cadeado que exige o nome nos três idiomas mora no APP: travar o job impediria publicar a
   figura antes da versão nova.

**Alternativas.** (a) O nome pronto, em português, no `js_objetivo`: recusada - sairia num idioma
só; (b) `{figura}` dentro da própria `desafioObjetivoQuatroFigura`: recusada - quando o app não
conhece o código não há o que pôr no lugar de `{figura}`, e a frase sem nome tem de continuar
existindo (a 1.4.0 em campo, diante de uma figura que só a 1.5.0 nomeia); (c) o artigo na frase ("Forme um {figura}"): recusada - o artigo muda com
a figura em pt e es; (d) o cadeado no backend: recusada, pelo item 4.

**Operação.** Os dias de figura gerados ANTES deste deploy não têm o código e mostram a frase
genérica (no app e no painel). No `des`, gerar de novo a sequência depois do push.

**Testes.** `test_figuras_quatro_no_ar.py` (o manifesto bate com o editorial; o código vai em
toda variante) e `test_frases_objetivo.py` (+12: o nome sai, o código composto, ausente /
desconhecido / não-texto caem na genérica, a cópia sem a frase nomeada, só o "Forme a figura"
troca, o PascalCase, a chave igual à do job, toda figura no ar com nome na cópia).

## 2026-10-27 (9) — O Raio-X do Quatro: o servidor entrega os lances (T153 da spec 010)

**Contexto.** Quem resolvia um desafio do Quatro e abria o Raio-X não via a partida. O
`SQL_LANCES` (`api/desafios/quadro.py`) juntava só as extensões do Pontinhos e das damas, e para
o Quatro o `co_lance` vinha `NULL`; o raio-x do painel, que lê o mesmo SQL
(`painel/estatisticas.py`), ficava sem quadros pelo mesmo motivo. O dono decidiu que é
imprescindível na 1.4.0 (`DECISOES-do-dono.md` §8zzzx).

**Decisão.**

1. **O `SQL_LANCES` junta `jogo_quatro.vw002_jogada`** (a VIEW, que já traz o tipo por extenso) e
   escreve o lance na notação do motor: a letra do tipo colada na coluna (`'s' || 4` = `s4`), a
   forma do gabarito e da posição publicada. O mesmo tocador serve aos três sujeitos, e o painel
   não precisou mudar.
2. **A letra mora em `LETRA_DO_TIPO_DE_LANCE_QUATRO`** (`{"soltar": "s"}`), e o `CASE` do SQL é
   montado dele. A fonte da verdade continua o contrato (`tipos_de_lance`); o dicionário existe
   porque `api/` não importa `motores/`. O cadeado `test_a_letra_do_lance_do_quatro_e_a_do_contrato`
   compara os dois e exige uma letra por tipo em todas as modalidades (o log guarda o tipo, e não a
   modalidade junto).
3. **Tipo sem letra sai `NULL`** (o sentinela `desconhecido` do ingestor): o `||` com `NULL` dá
   `NULL`, nunca um `4` sem tipo, e o app recusa o replay em que falta um lance.

**Alternativas.** (a) Montar o texto em Python, depois da consulta, lendo o contrato pelos motores:
recusada - o SQL tem dois consumidores (o Raio-X e o painel), e a API passaria a depender da camada
dos motores; (b) uma coluna `co_letra` na dimensão `tb903_tipo_lance`: recusada - migração para
um dado que o contrato já tem, e que passaria a existir em dois lugares sem cadeado; (c) servir
`co_tipo_lance` e `nu_coluna` separados e o app montar: recusada - o app teria de saber de onde
veio cada lance, que é o `if` por sujeito que `lance_do_replay.dart` existe para evitar.

**Conferido no `des`** (somente leitura, `consultar_des.py`): a partida de desafio do Quatro mais
recente devolveu os 12 lances, `s2`, `s1`, `s1`, `s4`..., em ordem.

**Testes.** `test_quadro_do_dia.py` (+2: o `JOIN` com a VIEW e a letra no `co_lance`; a letra é a
do contrato). O app ganhou o `case 'quatro'` em `replayDoHub` (front, mesma data).

## 2026-10-27 (10) — O "hoje" do job é o dia UTC, e não o do computador

**Contexto.** O dono relatou: *"O painel de curadoria dos desafios considera `Hoje` utilizando
fuso horário do meu PC, enquanto o App (que está correto) considera o fuso em Greenwich."* A
página do painel já usava UTC (`hoje_utc` em `api/desafios/painel/rotas.py`; conferido às 21h03
de Brasília, ela dizia 28/10). Quem lia o relógio do PC era o **job**: `executar()` fazia
`dt_hoje = dt_hoje or date.today()`, e o docstring prometia "em UTC". No Railway as duas contas
coincidem (o fuso do container é UTC); no botão "Gerar desafios" do painel local, que roda o job
na máquina do dono (UTC-3), das 21h à meia-noite o job planejava os dias e compactava a fila a
partir de **ontem**.

**Decisão.** `job/__main__.py` ganha `hoje_utc(agora=None)`: o instante convertido para UTC e só
então a data. `executar()` sem `dt_hoje` pergunta a ela. O parâmetro `agora` existe para o teste
fingir "21h30 em Brasília" sem congelar o relógio do processo.

**Alternativas.** (a) Fixar `TZ=UTC` no `painel-local.cmd` e no supervisor do pórtico: recusada -
conserta um caminho de execução e deixa o defeito para o próximo (`rodar_job_local.py` direto do
PowerShell), e esconde a dependência; (b) importar o `hoje_utc` do painel: recusada - `job/` não
importa de `api/desafios/painel/`, e são duas linhas.

**Testes.** `test_principal_do_job.py` (+3): 21h30 de 27/10 em Brasília é 28/10 e 20h59 ainda é
27/10; sem argumento, o relógio em UTC; e `executar()` sem `dt_hoje` planeja a partir do que o
`hoje_utc` devolveu. Mutação conferida: com `date.today()` de volta, o terceiro cai.

## 2026-10-27 (11) — A virada do Quatro tem de PARECER perdida à vista (ameaça a mais e heurística de uma ameaça)

**Contexto.** O dono recusou no painel o desafio de virada de 28/10 no `des` (174ed86e,
`s4s5s4s4s1s5s4s5s5s3s6s4s6`): a Cacau não parecia estar ganhando. A prova
(`ProvadorQuatro.virada`) pedia só a heurística abaixo de zero para a pessoa. Com a vez da
pessoa, o adversário tem quase sempre uma peça a mais, e a heurística sai a favor dele por poucos
pontos: aquela posição deu +2 para a Cacau, sem ameaça de nenhum lado. As outras três viradas do
`des` davam +11, +20 e +22, nenhuma com o valor de uma ameaça na linha certa (32). A régua as
aprovou porque mede a dificuldade, e não a premissa.

**Decisão** (dono, `DECISOES-do-dono.md` §8zzzy: *"precisa ficar visualmente claro para o
usuário que ele está em clara desvantagem"*). A virada pede, antes da busca:

1. o adversário com **mais casas de ameaça** que a pessoa (`feitos_quatro.casas_de_ameaca`,
   todas as casas vazias, e não só as jogáveis);
2. a heurística a favor dele de pelo menos `LIMIAR_DA_VIRADA` = `PESO_AMEACA_NA_PARIDADE` = 32,
   espelho de `pesoAmeacaNaParidadeQuatro` (um teste lê o fonte Dart).

As duas contas são baratas e vêm antes da busca; os `dados` da prova levam as duas contagens.

**Medido no acervo de autoplay (5.707 posições distintas com 12 lances ou mais).** A aparência
antiga: 3.232. A nova: 1.224 (870 tinham a ameaça a mais sem a heurística, 30 o contrário). Com a
vitória forçada da pessoa provada: 184, das quais 22 vencem no 1º lance e o gerador já as
descarta (`vitoria_imediata_quatro`). Sobram ~160, ~2,8% do acervo: com 40 × 3 tentativas, ~3
candidatos por dia de virada.

**Alternativas.** (a) Só subir o limiar da heurística: recusada - a heurística soma a posição das
peças, que a pessoa não enxerga; a ameaça é o que se vê. (b) A pessoa sem ameaça nenhuma: a mais
clara, mas deixa 50 posições (~0,9%), ~1 por 120 tentativas, com o risco de dia sem virada.
Fica como o próximo passo se as aprovadas ainda não parecerem claras.

**Testes.** `test_provas_quatro.py`: sem ameaça a mais recusa antes da busca (inclusive com as
ameaças empatadas); o limite 31/32; a aparência sem vitória provada reprova; o limiar é o peso do
fonte Dart; e com o executável, a posição do desafio recusado agora reprova, e a nova
`VIRADA_A_VISTA` (5 ameaças contra 1, -63, vence em 3) passa.

**Pendente.** Remedir a variante com a régua (`medir_variantes_do_editorial.py quatro
--com-regua`), porque as posições aprovadas mudam; e descartar no painel as quatro viradas antigas
do `des`.

## 2026-10-27 (12) — No modo de teste do painel, a janela baixada também não trava o DESCARTE

**Contexto.** Para tirar do `des` as viradas antigas do Quatro (entrada (11)), o dono tentou
descartá-las e o painel recusou: *"O painel, mesmo no ambiente DES não está deixando eu descartar
desafios"*. O modo de teste (entrada (4), `DECISOES-do-dono.md` §8zzzv) liberou a janela baixada
para inverter datas e esvaziar, mas não para o descarte de um desafio só, e as viradas estavam
nos próximos dias.

**Decisão.** `ServicoCuradoria.descartar` ganha `modo_de_teste` (padrão `False`, o lado seguro):
com ele, a guarda `_exigir_fora_da_janela_baixada` não roda. A rota passa
`modo_de_teste_ligado()`, e a página mostra o formulário de descarte no dia da janela, com a nota
dizendo que ele está liberado ali. Continuam valendo o dia passado (nunca se toca) e o de hoje com
tentativa: a mensagem, no modo de teste, manda limpar as resoluções antes. Trocar a data e tirar
do calendário, no dia da janela, continuam travados (a troca mora na caixa de teste).

**Alternativas.** (a) Descartar pelo "Esvaziar de hoje em diante": recusada - leva junto os
desafios bons dos outros tipos. (b) Descartar por SQL: recusada - escrita em dado é comando do
dono, e o painel já tem o ato com motivo.

**Testes.** `test_painel_troca_e_modo_de_teste.py` (+9): o serviço recusa na janela sem o modo e
descarta com ele; hoje com tentativa manda limpar; o dia passado é recusado; a página oferece o
descarte só no modo de teste, só ele, e mantém o "Aprovar" do candidato; e a rota passa o modo
adiante. Mutações conferidas: sem o argumento na rota cai 1 caso; com a guarda sempre ligada
caem 4.

## 2026-10-27 (13) — A virada nova não achava posição: preparo 16 e 120 tentativas só para ela; e o medidor remede o Quatro no ar

**Contexto.** Depois da prova nova (entrada (11)) e do descarte da virada de 28/10, o dono relatou:
*"Não está gerando o novo desafio do dia"*. O 28/10 (o "hoje" do app, em UTC) ficou vazio: com
todos os outros tipos do Quatro nos dias vizinhos, o rodízio escolhe a virada para ele, e ela
não achava posição. Simulado sem gravar (`medir_um_dia` com o gerador de verdade): com o preparo
12 e as 40 tentativas do Quatro (× 3 candidatos = 120 posições), saíram 0, 0, 1, 1, 0 e 3
candidatos em seis dias. Nos motivos, ~70% das posições sem ameaça a mais do adversário, ~20% sem
a heurística de uma ameaça, ~10% sem a vitória provada, e as provadas, muitas vezes, com a solução
contra o adversário do dia abaixo do piso de 9 meios-lances.

No mesmo pedido, o medidor recusou `no-ar:quatro_virada`: nenhum tipo do Quatro no ar podia ser
remedido, porque o gerador tiraria o jogo da data e o Quatro não é do rodízio (T120).

**Medido em 18 dias (28/10 a 14/11), sem régua, dias sem candidato:** preparo 14, 16 e 18 com 120
posições: 2, 2 e 3. Preparo 12 com 360: 2 (soluções de 9 a 27 meios-lances, 7,5 s por dia).
**Preparo 16 com 360: nenhum**, 2 a 3 candidatos por dia, soluções de 9 a 25 (mediana 13), 2,3 s
por dia.

**Decisão.** (1) `gerador.TENTATIVAS_POR_TIPO = {"quatro_virada": 120}`, que vence o número do
jogo; (2) o editorial da virada passa ao preparo 16 (teto `CASAS - 16`); (3) o medidor passa
`tipo_forcado` ao gerador para o tipo no ar de jogo fora do rodízio (o mesmo parâmetro da geração
em sequência, entrada (4)), e `no-ar:<tipo>` o aceita. O alvo `no-ar` de todos os jogos continua
sem o Quatro, por preço; o nome sem prefixo recusa e indica o `no-ar:<tipo>`.

**Alternativas.** (a) Subir o número do JOGO: recusada - pagaria o triplo em todos os tipos do
Quatro para resolver um. (b) Banco pescado, como o golpe duplo (§8zzzn): mais robusto, mas pede
uma pescaria offline, e as 360 tentativas já cobriram os 18 dias. Fica como o passo seguinte se a
régua mostrar dias vazios. (c) Preparo 12 com 360: soluções mais longas, mas dias vazios e três
vezes o tempo. (d) Afrouxar a heurística e manter só as ameaças: não medido; mexeria no critério
visual que o dono aprovou.

⚠️ No caminho, uma pista falsa: rodadas com o `timeout` do shell em volta acusaram "o motor Dart
não respondeu". Era o `timeout` encerrando o motor antes do Python; sem ele, a mesma rodada fecha,
e a memória do motor ficou estável em ~37 MB.

**Testes.** `test_gerador_de_candidatos.py`: a virada tenta 120 posições e a diagonal 40 (contadas
pela semente, com a prova trocada por uma que sempre recusa). `test_medidor_de_variantes.py`: o
tipo do Quatro vai forçado, o do rodízio não, e `no-ar:quatro_virada` é aceito.

**Régua (rodada pelo dono em 28/10/2026, `medir_variantes_do_editorial.py no-ar:quatro_virada
--com-regua`, dias 1 a 3 de outubro, 26 s):** ✅ **FOLGA** - 3 candidatos em cada um dos 3 dias, e
a escada Pita < Tex < Magno em **3 de 3**. Vitórias em 10 partidas de cada mascote a partir da
posição publicada (o adversário do dia é o que a régua não mede):

| dia | adversário | candidato | Cacau | Pita | Tex | Magno |
|---|---|---|---|---|---|---|
| 01/10 | Pita | 1º de 3 | 1/10 | - | 8/10 | 9/10 |
| 02/10 | Tex | 1º de 3 | 2/10 | 2/10 | - | 10/10 |
| 03/10 | Magno | 2º de 3 | 0/10 | 2/10 | 5/10 | - |

Solução média de 16,3 meios-lances. A Cacau fica entre 0 e 2 em 10: a virada é difícil para quem
joga ao acaso, como o tipo pede. O banco pescado (alternativa (b)) não é necessário.

## 2026-10-28 — O replay serve a linha de chegada: o Raio-X do Quatro realça o feito (T156 da spec 010)

**Contexto.** O dono formou o losango num "Forme a figura" (28/10/2026, `DECISOES-do-dono.md`
§8zzzz item 2): na partida o losango ficou contornado, e no Raio-X (T153) a parada do objetivo
mostrava só o tabuleiro com o aro da última peça. O app sabe achar a figura (`encontrarFigura`, o
juiz comum, T149) e sabe em que parada o objetivo caiu (`nu_lance_objetivo`), mas não sabia QUAL
figura o desafio pedia: a resposta do replay não trazia a linha de chegada, e o Raio-X abre por
portas que não têm o desafio em mãos (o quadro, o histórico, a notificação) - o mesmo motivo que
já tinha trazido a modalidade (18/09) e o personagem (T085m).

**Decisão.** `_de_onde_se_parte` (`api/desafios/servico_quadro.py`), que monta os campos comuns
aos dois ramos do replay, passa a servir **`parametros`**: o `js_chegada` do desafio, com o MESMO
nome do desafio publicado, lido por `SQL_DIA_DO_DESAFIO` (`d.js_chegada`, da
`desafio.vw001_desafio`) e guardado em `ContextoDoQuadro.js_chegada`. O app o lê com o leitor que
já tinha (`LinhaDeChegada.doJson`). Campo ADITIVO: app antigo o ignora; app novo com servidor antigo
fica sem o contorno da figura (a linha da vitória continua, porque sai da partida). Não revela nada:
o desafio publicado já leva a chegada, e o replay só abre depois de a trava de spoiler soltar.

No gabarito, a parada do feito é o `lance_chave` do `js_solucao` (que o replay já servia dentro de
`lances`): o `nu_lance_objetivo` dele continua `None`, de propósito (sem estrela na barra).

**Alternativas.** (a) Servir só o desenho da figura (`figura`): recusada - uma forma reduzida
própria desta rota, e o app teria um segundo leitor; com a chegada inteira, uma cláusula nova do
mesmo tipo chega sem mudar o servidor. (b) O app buscar o desafio pelo id antes de montar o
replay: recusada - mais uma ida à rede por porta, e o histórico olha um dia que o app não guarda.
(c) O servidor achar a figura e mandar as casas: recusada - seria a terceira escrita da busca da
figura (já são duas, Dart e Python, presas por vetores), e o app é quem desenha.

**Testes.** `test_quadro_do_dia.py` (+1: `test_o_replay_leva_a_LINHA_DE_CHEGADA_nos_dois_ramos`; e
`d.js_chegada` entrou no cadeado das colunas do `SQL_DIA_DO_DESAFIO`). O app, mesma data, no front.

## 2026-10-30 — A recusa da reconciliação e do merge do convidado vai para o log (T166 da spec 010)

**Contexto.** Em 9 das 47 contas do `prd`, o bônus de XP das conquistas dos jogos não chega ao
servidor nem ao ranking. A causa é o 2º defeito de progressão da 1.4.0
(`arena-sagaz-frontend/specs/010-jogo-quatro-em-linha/RETOMADA-progressao-1.4.0.md` §2): o
`POST /v1/sincronizacao/reconciliar` recusa o retrato do aparelho com 422
`progressao_inconsistente` (vitórias + derrotas + empates passam das partidas) a cada
sincronização, e para sempre, porque os contadores só sobem. Ninguém via a recusa:
`log.tb001_evento_sync_rejeitado` só recebia os eventos do LOTE reprovados e continuava com 0
linhas no `prd`. O dono esperava ver ali as recusas de progressão
(`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzzz9).

**Decisão.** `ServicoSincronizacao._arquivar_recusa` (`api/sincronizacao/servico.py`): quando a
validação recusa a reconciliação ou o merge do convidado, o serviço grava a linha pelo
`arquivar_evento_rejeitado` de sempre e **faz o `commit` antes de levantar o 422**. A rota só
confirma no sucesso; sem esse `commit`, a sessão fecharia no erro e o banco desfaria a linha.
Confirmar ali é seguro porque a validação é o primeiro passo dos dois casos de uso: não há outra
escrita pendente na sessão. As colunas seguem as linhas do lote: `co_tipo` = `reconciliacao` |
`merge_convidado`, `co_motivo` = `rejeitado_contrato` (a categoria de toda reprovação na
validação), `de_codigo` = o código do 422, `js_payload` = o retrato, e no merge `co_evento` = o
`co_lote_migracao`. **A resposta não muda**: se arquivar ou confirmar falhar, a sessão é
desfeita, o servidor anota a pilha no log, e o app recebe o mesmo 422 (a 1.3.1 em campo não
enxerga diferença). Sem migração: a tabela não tem `CHECK` em `co_tipo` nem em `co_motivo`.
⛔ A validação (`validacao.py`) não mudou.

Uma linha por recusa, sem filtrar repetição (decisão do dono, 30/10/2026): a contagem diz quantas
vezes cada aparelho tentou, e mostra os aparelhos com app antigo que continuarem presos. A
estimativa pelas partidas das 9 contas é de menos de 200 linhas por dia.

**Alternativas.** (a) `co_motivo` = o código da validação (como sugeria o documento de retomada):
recusada - as linhas do lote já guardam o código em `de_codigo` e a categoria em `co_motivo`, e o
índice `(co_motivo, dh_registro)` seria partido por código. (b) Uma sessão própria para o log:
recusada - mais uma conexão por recusa e um caminho que os testes de contrato não alcançam; o
`commit` na sessão da requisição basta, porque nada mais está pendente nela. (c) Uma linha por
conta, tipo, código e dia: recusada pelo dono - perde a contagem de tentativas, com volume baixo.

**Achado na mesma consulta (para a T170).** Em 2 contas a linha do próprio servidor já não fecha a
soma (`c1d497ac`: 56 + 90 + 8 = 154 em 152 partidas; `1ca98aad`: 40 em 39): a reconciliação
também faz `GREATEST` campo a campo, e dois blocos que fecham sozinhos, juntados assim, deixam de
fechar.

**Testes.** `tests/contratos/test_recusa_de_progressao_arquivada.py` (27): o retrato real da conta
A, um caso por código de recusa nas duas rotas, o 422 igual com o log falhando no INSERT e no
`commit`, a ordem arquivar → confirmar → recusar, e a rota real sobre um SQLite de memória em que
a linha sobrevive ao 422 (com o controle de que, sem `commit`, a linha some). Controles: a
reconciliação e o merge aceitos não arquivam, o 400 sem lote não arquiva, e o lote de eventos
segue com um `commit` só. Mutação: 11 de 11 mortas (sem o `commit`, sem arquivar em cada rota, o
`commit` antes de arquivar, as colunas trocadas, sem o `rollback`, o log relançando o erro); o
teste do SQLite, sozinho, derruba as duas do `commit`.

## 2026-10-30 (2) — O servidor credita o bônus de TODAS as conquistas ao inseri-las (T167 da spec 010)

**Contexto.** O 2º defeito de progressão da 1.4.0: o bônus de XP das conquistas dos jogos só
chegava ao servidor pela reconciliação (`GREATEST` do total do aparelho), e em 9 contas do `prd`
ela é recusada com 422 - o bônus nunca chegava ao ranking (a conta A tem 345 XP a menos). O
cabeçalho de `conquistas_do_desafio.py` e a docstring de `gravar_conquista` diziam que o bônus dos
jogos "já subia como parcela da partida"; ⚠️ não subia: `partida.tb003_xp_partida` com
`nu_tipo_xp = 5` nunca teve uma linha no `prd`. Só as conquistas do Desafio do Dia eram creditadas
pelo servidor (desde 05/10/2026).

**Decisão.** (Decisões técnicas delegadas pelo dono, `DECISOES-do-dono.md` §8zzzz10 do app.)

1. **Uma tabela só, com as 91 conquistas**: `api/sincronizacao/bonus_das_conquistas.py`
   (`git mv` de `conquistas_do_desafio.py`, porque o nome antigo ficaria falso), com
   `BONUS_DAS_CONQUISTAS` e `bonus_da_conquista`. `_creditar_bonus_do_desafio` virou
   `_creditar_bonus_da_conquista`.
2. **O crédito acontece na INSERÇÃO**, pelos dois caminhos que já creditavam o desafio: o evento
   `conquista` (`xmax = 0`) e o merge do convidado (`RETURNING` do `DO NOTHING`). ⛔ **A
   reconciliação nunca credita** (risco R2): o total dela já é o `GREATEST` com o total do
   aparelho, que inclui o bônus. O reenvio e o segundo aparelho caem no `DO UPDATE`/`DO NOTHING` e
   não pagam de novo. Código desconhecido (de um app mais novo) grava e dá zero.
3. **O cadeado é um arquivo comum**, `arena-sagaz-frontend/test/core/progressao/bonus_das_conquistas.json`:
   o app compara o `catalogoConquistas` com ele (`bonus_das_conquistas_test.dart`), e
   `tests/unitarios/test_bonus_das_conquistas.py` compara esta tabela com ele. A expressão regular
   de antes só enxergava as 6 conquistas do desafio (o catálogo é montado por funções atalho).
4. ⛔ **O valor de uma conquista publicada não muda mais**, e os 91 números estão congelados à mão
   no teste. O app em campo soma o bônus do catálogo DELE; mudar os dois lados juntos deixaria o
   cadeado do arquivo verde e o app antigo mostrando um número diferente do ranking - um problema
   novo para quem não atualizou, que o dono proibiu (§8zzzz10). Conferido no histórico de
   `conquistas.dart`: nenhum valor mudou desde a primeira versão (só a forma de escrever), e desde a
   1.3.1 só entraram as do Quatro.

**O que muda para quem NÃO atualizar (1.3.1 e anteriores).** O corpo dos eventos não mudou; o
servidor passa a creditar o mesmo número que o aparelho já soma. Nas contas com a reconciliação
aceita, o total do servidor termina igual ao do aparelho, em qualquer ordem (provado no `des`). Nas
9 contas com a reconciliação recusada, cada conquista NOVA passa a chegar ao ranking; as antigas
esperam o backfill (T171). O total do servidor não passa do do aparelho: o app adota por
`GREATEST` e nunca soma. A única forma de o servidor ficar acima é o merge de um convidado numa
conta que já tinha progresso no aparelho (o re-key local fica com a linha de maior XP, sem somar);
ali o servidor já ficava acima antes, pelo XP das partidas do convidado, e o bônus que ele passa a
pagar é o das conquistas que o convidado de fato trouxe.

**Risco que fica (já existia).** Forjar eventos de conquista rende no máximo a soma da tabela
(18.290 XP), uma vez por conta - o que a reconciliação aceita já permitia.

**Alternativas.** (a) Uma tabela irmã só dos jogos, ao lado da do desafio: recusada - duas tabelas
para a mesma regra, e um código podia cair nas duas ou em nenhuma. (b) O servidor ler o catálogo
do app em tempo de execução: recusada - o servidor não tem o app ao lado em produção. (c) Mandar o
bônus no evento: recusada - o valor viria do aparelho, e o servidor perderia a autoridade sobre ele.
(d) Creditar também na reconciliação quando a conquista é nova: recusada - pagaria em dobro.

**Testes.** `tests/unitarios/test_bonus_das_conquistas.py` (111, com os casos do crédito que
moravam em `test_conquistas_do_desafio.py`; "conquista de jogo não paga" virou "agora paga"): as 91
conquistas pelo evento, o reenvio, o código desconhecido, o merge (paga só o que inseriu, não paga o
retry do lote), a reconciliação que nunca paga, a tabela = o arquivo comum, os valores congelados.
`scripts/conferir_bonus_das_conquistas_t167.py`: o app real contra o `des` numa transação desfeita,
com os corpos e cabeçalhos da 1.3.1 - (a) evento antes da reconciliação 90/90, (b) reconciliação
antes do evento 90/90, (c) reenvio e segundo aparelho 60, (d) a conta recusada recebe 170 pelo
evento e a recusa fica no log (a T166 no Postgres), (e) o merge paga 80 → 180 sem repetir o
`nivel_5`, e o retry e os eventos do convidado ficam em 180, (f) código desconhecido 50, (g) 0
contas e 0 linhas de log depois do `ROLLBACK`. **Controle da prova:** rodada com o servidor de
antes (só o desafio paga), ela reprova (a), (c), (d) e (e) onde o bônus não chegava - (d) dá 50 no
lugar de 170, o defeito das 9 contas -, e (b) e (f) passam nos dois, como devem (eles conferem que
nada paga em dobro, o que o servidor antigo também cumpria). Mutação: 11 de 11 no backend (sem crédito, crédito no
`DO UPDATE`, crédito no `DO NOTHING` do merge, merge sem crédito, crédito na reconciliação, crédito
de zero, valor trocado, código faltando, código a mais, sem a guarda do tipo, só o desafio pagando)
e 3 de 3 no app (bônus mudado no catálogo, no arquivo, código faltando no arquivo).

## 2026-10-30 (3) — O resultado explícito da partida em `partida.tb001_partida` (T168 da spec 010)

**Contexto.** A causa raiz do 2º defeito de progressão da 1.4.0
(`arena-sagaz-frontend/specs/010-jogo-quatro-em-linha/RETOMADA-progressao-1.4.0.md` §2 e §3.D):
nas damas, `nu_placar_j1` e `nu_placar_j2` guardam o número de **peças restantes** no fim da
partida. Um empate legítimo por repetição ou lances sem captura com 5×3 peças era contado como
`empate` no aparelho (`ProgressaoProvider.registrarPartida`) e como **vitória** no servidor
(`_incrementar_progressao` e `partida.vw001_partida`, que olhavam só para o placar). Na junção
campo a campo por `GREATEST`, `V + D + E` passava de `nu_partidas` e o
`POST /v1/sincronizacao/reconciliar` passava a recusar o retrato do aparelho com 422 para sempre.

**Decisão.** (Folha de aval assinada pelo dono em 30/10/2026,
`arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzzz10 e `data-model.md` §10.)

1. **Migração `0038_resultado_da_partida`** (`down_revision = "0037_tipos_quatro_meio"`):
   - `partida.tb001_partida` ganha `co_resultado VARCHAR(10)` anulável, **sem `DEFAULT`**, com
     `ck_partida_resultado CHECK (co_resultado IS NULL OR co_resultado IN ('venceu_j1', 'venceu_j2', 'empate'))`
     (sempre do ponto de vista do Jogador 1; em `vs_cpu` o humano é o J1). `NULL` distingue com
     honestidade "o app não informou" (histórico, `1.3.1` em campo, ou 1ª leva `em_andamento`) de
     resultado informado.
   - `partida.vw001_partida` é atualizada por `CREATE OR REPLACE VIEW` listando as 18 colunas
     anteriores por nome (sem `p.*`, que duplicaria `co_resultado`), preservando na posição 19
     `COALESCE(p.co_resultado, CASE WHEN p.nu_placar_j1 > p.nu_placar_j2 THEN 'venceu_j1' WHEN p.nu_placar_j2 > p.nu_placar_j1 THEN 'venceu_j2' ELSE 'empate' END)::text AS co_resultado`
     (o `::text` mantém o tipo `text` da VIEW anterior), na posição 20 `(p.qt_usos_poder > 0) AS ic_com_poder`
     e acrescentando na 21ª posição `(p.co_resultado IS NOT NULL) AS ic_resultado_informado`.
     Conferido via `pg_depend` no `des` e no `prd` que nenhuma outra VIEW depende de
     `partida.vw001_partida` (`jogo_damas.vw003_recusa` faz JOIN direto com `partida.tb001_partida`).
2. **Ingestão e contagem (`api/sincronizacao/repositorio.py`)**:
   - `normalizar_resultado_partida` sanitiza `co_resultado` antes do SQL: valores fora dos três
     códigos válidos (caixa errada, espaço, número, booleano, estrutura) viram `None` com
     `logger.warning`. Nunca recusa na validação (`validacao.py` não mudou) e nunca deixa estourar o
     `CHECK` no `SAVEPOINT` (o que jogaria o evento em `falhas` e faria o app apagar a partida da
     outbox para sempre).
   - `gravar_evento` grava `:co_resultado` no `INSERT` e `co_resultado = EXCLUDED.co_resultado` no
     `ON CONFLICT (co_evento) DO UPDATE ... WHERE co_status = 'em_andamento'` (a 2ª leva do desafio
     fecha a partida trazendo o desfecho).
   - `desfecho_da_partida` alimenta `_incrementar_progressao` (e `FakeRepoSincronizacao`): quando
     `co_resultado` vem válido, **confia** nele sem cruzar com o placar (pois o objetivo é contar o
     mesmo desfecho que o app contou, e `co_resultado` só move V/D/E — o XP continua vindo das
     parcelas validadas); quando é `None`, deduz do placar como hoje.
   - `vitorias_por_jogo` já lia `co_resultado = 'venceu_j1'` de `partida.vw001_partida`, passando
     automaticamente a refletir o `COALESCE` (um empate de damas 5×3 deixa de inflar as vitórias de
     damas). A chama (`recalcular_chama`) só usa dias locais jogados (`co_status = 'concluida'`) e
     não depende de `co_resultado`.

**O que muda para quem NÃO atualizar (`1.3.1` e anteriores).** Zero regressão (§8zzzz10): a `1.3.1`
não envia `co_resultado`, a coluna grava `NULL`, `desfecho_da_partida` e `vw001_partida` caem na
comparação do placar e devolvem exatamente os mesmos números de hoje.

**Alternativas.** (a) Recusar `co_resultado` inválido em `validacao.py`: recusada - `rejeitados` é
descartado da outbox pelo app, perdendo a partida; sanitizar para `NULL` preserva a partida e cai
no fallback da `1.3.1`. (b) Cruzar `co_resultado` com o placar nos jogos que não são damas:
recusada - criaria lista de jogos por nome no ingestor genérico e poderia divergir de uma variante
futura cujo placar não seja o critério único de vitória. (c) `DROP VIEW` + `CREATE VIEW` no
`upgrade()`: recusada - `CREATE OR REPLACE VIEW` com a coluna nova na 21ª posição evita janela sem
a VIEW durante o deploy (`DROP VIEW` fica só no `downgrade()` local).

**Testes.** `tests/unitarios/test_resultado_da_partida.py` (56 casos): funções puras e sanitização,
`validar_evento` intacta, parâmetros SQL do repositório real (corpos exatos da `1.3.1`, empate de
damas 5×3 na `1.4.0`, derrota com mais peças, 8 tipos inválidos, `pvp_local`, duas levas, cadeado
das colunas SQL), migração `0038` (anulável sem `DEFAULT`, `CHECK`, execução real do `SELECT` da
VIEW num SQLite de memória conferindo as 21 colunas na ordem e os 6 cenários do `COALESCE`,
`downgrade`) e rota HTTP `POST /v1/sincronizacao/eventos`. `tests/unitarios/test_vitorias_por_jogo.py`
(+3 casos com a VIEW real em SQLite: empate 5×3 não conta vitória, controle sem `co_resultado`
vale o placar, vitória com menos peças prevalece) e `test_ingestor_e_expiracao.py` (`co_resultado`
no cadeado do `DO UPDATE`). Aplicada no `des` (`0038_resultado_da_partida (head)`) e provada em
transação desfeita por `scripts/conferir_resultado_da_partida_t168.py`: `(a)` `1.3.1` idêntica e
`ic_resultado_informado = False`, `(b)` empate de damas 5×3 dá `E=1, V=0, vitorias_por_jogo={}` e
`/reconciliar` 200, `(c)` inválido sanitizado para `NULL` com `ck_partida_resultado` ativo no
Postgres, `(d)` duas levas + trava `WHERE co_status = 'em_andamento'`, `(e)` `vitorias_por_jogo`
por jogo, `(f)` controle 5×3 sem `co_resultado` dá `V=1`, `(g)` 0 contas e 0 partidas no `des` após
o `ROLLBACK`. Mutação: **9 de 9 mortas** (sem normalização, sem coluna no `INSERT`, sem coluna no
`DO UPDATE`, progressão só pelo placar, sem fallback da `1.3.1`, `COALESCE` invertido na VIEW, sem
`ic_resultado_informado`, sem `ck_partida_resultado`, `FakeRepoSincronizacao` só pelo placar).
Suíte completa do backend: **4.478 verdes** (38 pulados).

---

## 2026-10-30 (4) — Reconciliação de progressão: contadores `(partidas, V, D, E)` em bloco e auto-reparo (T170 da spec 010)

**Contexto.** Na releitura de `progressao.tb001_progressao_usuario` no `prd` em 30/10/2026
(`RETOMADA-progressao-1.4.0.md` §2 e §3.E), duas das 47 contas já estavam com
`nu_vitorias + nu_derrotas + nu_empates > nu_partidas` na própria linha do servidor:
`c1d497ac-76d8-4273-a743-a1356de6b64a` (`152` partidas, `56 + 90 + 8 = 154`) e
`1ca98aad-afe0-4352-8594-79fd4459039c` (`39` partidas, `16 + 14 + 10 = 40`). Em ambas, 100% das
partidas que pontuam estão no log (`partida.vw001_partida`: `152 = 56/90/6` e `39 = 16/14/9`). Quem
produziu o excesso foi `RepositorioSincronizacao.reconciliar_progressao`, que aplicava `GREATEST`
campo a campo sobre dois retratos que fechavam a soma isoladamente (o do servidor deduzido pelo
placar das damas e o do aparelho contando os empates reais), e devolvia a linha quebrada para o app.

**Decisão** (dono, 30/10/2026, `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzzz10):
1. **`validacao.py` permanece intocada** — `validar_reconciliacao` e `validar_progressao_convidado`
   continuam recusando `nu_vitorias + nu_derrotas + nu_empates > nu_partidas` com 422
   (`progressao_inconsistente`).
2. **`RepositorioSincronizacao.reconciliar_progressao` (`api/sincronizacao/repositorio.py`)**:
   - `nu_xp_total`, `nu_sequencia_atual` e `dt_ultimo_dia_jogado` continuam por `GREATEST`, e
     `conquistas` por união sem pagamento de bônus;
   - o bloco `(nu_partidas, nu_vitorias, nu_derrotas, nu_empates)` passa a ser atualizado **de um
     lado só** (`escolher_bloco_contadores_reconciliacao`): como `EXCLUDED` já passou por
     `validar_reconciliacao` (é sempre consistente), as quatro colunas mudam juntas para `EXCLUDED`
     quando `EXCLUDED.nu_partidas > prog.nu_partidas` (evento de partida perdido) **ou** quando a
     linha atual do servidor está inconsistente (`prog.nu_vitorias + prog.nu_derrotas +
     prog.nu_empates > prog.nu_partidas`, auto-reparo); nos demais casos o servidor preserva o seu
     bloco atual inteiro.
3. **Reparo das 2 linhas existentes no `prd` (comando do dono)**: como os aparelhos de `c1d497ac` e
   `1ca98aad` já receberam a resposta inconsistente no passado, o dono roda junto do backfill (T171)
   um `UPDATE` dinâmico que recalcula `nu_vitorias`, `nu_derrotas` e `nu_empates` a partir de
   `partida.vw001_partida` (`WHERE ic_pontua AND co_status = 'concluida'`) exclusivamente para linhas
   com `WHERE (nu_vitorias + nu_derrotas + nu_empates) > nu_partidas` (sem números fixos).

**O que muda para quem NÃO atualizar (`1.3.1` e anteriores).** Zero regressão (§8zzzz10): o corpo de
`POST /v1/sincronizacao/reconciliar` não muda; quando uma `1.3.1` envia um retrato que fecha a soma
com distribuição V/D/E diferente da do servidor no mesmo número de partidas, o XP/chama/data/
conquistas sobem normalmente e o servidor **não** fabrica mais uma linha com `V + D + E > partidas`.

**Alternativas.** (a) Afrouxar `validacao.py` para aceitar `V + D + E > partidas`: recusada — ela é a
barreira anti-fraude que impediu linhas contaminadas pelo defeito 1 de subirem ao servidor.
(b) Trocar o bloco no empate `EXCLUDED.nu_partidas >= prog.nu_partidas`: recusada — permitiria que um
app `1.3.1` sem eventos perdidos sobrescrevesse a contagem derivada do log do servidor a cada
reconciliação ociosa.

**Testes.** `tests/unitarios/test_juncao_em_bloco_t170.py`: cadeado de `validacao.py` (Conta A
inconsistente e Conta B contaminada recusadas; Conta A consertada aceita), funções puras, SQL real de
`reconciliar_progressao` em SQLite de memória (corpo exato da `1.3.1`, aparelho atrasado com V/D/E
maiores, aparelho à frente substituindo o bloco inteiro inclusive reduzindo contadores individuais,
auto-reparo de `c1d497ac` e `1ca98aad`, Conta A subindo a 5.960 XP sem dobrar bônus, primeira linha)
e paridade de `FakeRepoSincronizacao` na rota HTTP. Prova contra o Postgres real do `des` em
transação desfeita: `scripts/conferir_juncao_em_bloco_t170.py` (`(a)..(f)` verdes, incluindo o
`UPDATE` dinâmico do dono e `0` rastros após `ROLLBACK`). Mutação: **10 de 10 mortas** (afrouxar
`validacao.py`, travar `nu_partidas`, voltar `nu_vitorias`/`nu_derrotas`/`nu_empates` para `GREATEST`
individual, `>=` no lugar de `>` no SQL e na função pura, remover auto-reparo no SQL e na função
pura, e `FakeRepoSincronizacao` campo a campo). Suíte completa do backend: **4.496 verdes**
(38 pulados).

---

## 2026-10-30 (5) — Backfill dinâmico do bônus de conquistas nas 9 contas abaixo de zero (T171 da spec 010)

**Contexto.** Antes da T167 (30/10/2026), o servidor só creditava na inserção o bônus das conquistas do
Desafio do Dia (`desafio_%`); o bônus das conquistas dos jogos e da conta dependia de
`POST /v1/sincronizacao/reconciliar`. Nas contas cuja reconciliação foi recusada com 422
(`V + D + E > partidas`, defeito 2) ou que fecharam o app antes de reconciliar, as conquistas entraram
em `progressao.tb002_conquista_usuario`, mas `nu_xp_total` ficou atrás de
`partidas_xp + desafio_xp + bonus_total` em **9 das 47 contas** do `prd`.

**Por que não creditar `-diferença` nem filtrar por `dh_desbloqueio > dh_atualizacao`.**
1. Creditar `-diferença` às cegas inflaria o XP acima do aparelho: na Conta A do dono (`3fc7be86`),
   `nu_xp_total` no servidor é `5.660`, a fórmula dá `-345`, mas o iPhone real tem **`5.960`** (faltam
   `300`, exatamente as 3 conquistas não-desafio desbloqueadas após `03/09`; os `-45` são resíduo
   histórico que não existe nem no aparelho — creditar `345` levaria o servidor a `6.005 > 5.960`, e o
   app adotaria por `GREATEST`). O mesmo ocorre em `bdc1ee66` (`diferença = -200`, últimas 3 conquistas
   não-desafio somam `150`, resíduo `-50`).
2. Filtrar por `c.dh_desbloqueio > g.dh_atualizacao` tampouco funciona: toda partida e toda resolução de
   desafio atualiza `tb001_progressao_usuario.dh_atualizacao = now()` sem pagar conquistas pendentes
   (na Conta A `dh_atualizacao` é `2026-10-30 13:36:52`, posterior às 3 conquistas perdidas — daria `0`).

**Decisão** (dono, 30/10/2026, `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzzz10 — **Opção A**):
SQL 100% dinâmico (sem `id_usuario` nem valores fixos), entregue junto do reparo de `V/D/E` da T170 em
`arena-sagaz-frontend/specs/010-jogo-quatro-em-linha/backfill-progressao-t170-t171.sql` e no executor
transacional `scripts/aplicar_backfill_progressao_t171.py` (rodado pelo dono no `prd` na T174, depois da
migração `0038` e do deploy do backend com T166-T170):
1. Para cada conta com `falta = -(nu_xp_total - partidas_xp - desafio_xp - bonus_total) > 0`, agrupa as
   conquistas não-desafio (`co_conquista NOT LIKE 'desafio_%'`) por instante `dh_desbloqueio`, acumula de
   trás para frente (`ORDER BY dh_desbloqueio DESC`) e escolhe o **maior sufixo cronológico `<= falta`**
   (`credito_sufixo`);
2. Se `credito_sufixo = 0` e a conta possui lote de merge de convidado em
   `progressao.tb003_lote_migracao` e ao menos uma conquista não-desafio (caso de `462775e9`, em que
   `+151` de XP pré-log do convidado reduziu o buraco de `-290` para `-139`, menor que o último lote
   `220`), credita `MIN(falta, total_bonus_nao_desafio)`.

**Créditos medidos em somente-leitura nas 47 contas do `prd` (`consultar_prd.py`, 30/10/2026):**
- `c1d497ac`: `2.720 + 1.530 = 4.250` (`dif: -1.530 → 0`) + V/D/E `152: 56/90/8 → 56/90/6`;
- `2985d614`: `155 + 390 = 545` (`dif: -390 → 0`);
- `3fc7be86` (Conta A): `5.660 + 300 = 5.960` (`dif: -345 → -45`);
- `59094f79`: `3.464 + 240 = 3.704` (`dif: -240 → 0`);
- `1ca98aad`: `2.180 + 220 = 2.400` (`dif: -220 → 0`) + V/D/E `39: 16/14/10 → 16/14/9`;
- `bdc1ee66`: `11.470 + 150 = 11.620` (`dif: -200 → -50`);
- `51f1d858`: `6.385 + 170 = 6.555` (`dif: -170 → 0`);
- `4fa4623c`: `37.720 + 150 = 37.870` (`dif: -150 → 0`);
- `462775e9`: `2.522 + 139 = 2.661` (`dif: -139 → 0`);
- Demais 38 contas: `0`. Segunda execução: **`0` linhas** (idempotente).

**Testes.** `tests/unitarios/test_backfill_progressao_t171.py` (6 testes cobrindo cadeado entre o `.sql`
da spec, o executor Python e as 91 conquistas de `BONUS_DAS_CONQUISTAS`, simulação em SQLite das 9
contas reais do `prd` + 5 controles + idempotência, filtros de `vw001_partida`, guarda de excesso do log
e travas de ambiente/transação). Prova contra o Postgres real do `des` em transação desfeita:
`scripts/conferir_backfill_t171.py` (`(a)..(f)` verdes e `0` rastros após `ROLLBACK`). Mutação:
**10 de 10 mortas**. Suíte completa do backend: **4.502 verdes** (38 pulados).

## 2026-11-11 — O site deixa de ser só do Jogo dos Pontinhos: quatro jogos, Desafio do Dia e vídeo

**Contexto.** A landing (`site/index.html`) nasceu em julho/2026, quando o app só tinha o Jogo dos
Pontinhos, e continuava falando só dele (título, descrição, capturas, "rede neural") três versões
depois: hoje são Damas, Jogo da Velha, Pontinhos e Quatro em Linha, mais o Desafio do Dia. O site é o
"marketing URL" e a "Support URL" das duas lojas, então ele contradizia a ficha que as lojas exibem.

**Decisão** (pedido do dono, 11/11/2026):
1. **O copy sai das fichas das lojas da 1.4.0**
   (`arena-sagaz-frontend/specs/010-jogo-quatro-em-linha/textos-fichas-lojas.md`), nos 3 idiomas, e
   não é reescrito à parte: site e loja não podem prometer coisas diferentes.
2. **Seções novas:** "Os jogos" (um cartão por jogo, com captura) e "Desafio do Dia"; o trio "por
   dentro" virou arena + escolha do rival + ranking, e é a única vitrine que troca com o tema (as
   capturas de partida dos jogos só existem no claro). FAQ ganhou "jogar com um amigo" e "preciso de
   conta?"; a do "sem internet" passou a dizer que o desafio do dia chega pela rede.
3. **Nenhum travessão longo (`—`) na página**, só o hífen comum (pedido do dono). Há teste.
4. **Telas novas com nomes novos** (`jogo_<jogo>_<idioma>.webp`, `desafio_do_dia_<idioma>.webp`,
   `vitrine_<tela>_<idioma>[_escuro].webp`), geradas das capturas cruas de iOS (1320x2868 → 440x956).
   Reaproveitar `cap_<idioma>_<n>.webp` com outro conteúdo faria quem visitou no último dia ver a tela
   antiga (cache de 1 dia). As 9 antigas foram **arquivadas** em `site/_arquivo/capturas_ago2026/` pelo
   `mover_com_log.ps1` (fora de `site/img/`, logo não são servidas; e fora da imagem Docker pelo
   `.dockerignore`).
5. **Vídeo no hero:** a prévia da App Store (`previa_app_store_loja_<idioma>.mp4`, 886x1920, 27 s,
   ~4,5 MB) dentro da moldura de celular, cuja proporção é praticamente a mesma. Sem autoplay e com
   `preload="none"`: só baixa quem aperta o play. Rota nova `/video/{nome}` com lista de permissão,
   servida do **disco** por `FileResponse`, que atende `Range` (206): o Safari do iPhone não toca
   vídeo sem isso. Há teste para o 206.

**Alternativas consideradas.**
- *Vídeo do YouTube embutido:* derrubaria a regra do site autocontido (teste `..._nao_depende_de_CDN`)
  e poria rastreamento de terceiros na página. Descartado.
- *Os vídeos horizontais (YouTube 1920x1080, cabeçalho da Apple 3840x1646):* não cabem na linguagem
  da página, que mostra o app sempre numa moldura de celular, e são 1,5x a 3x maiores.
- *Vídeo na memória, como as imagens:* ~13 MB nos 3 idiomas, em cada processo da API, para um botão
  que pouca gente aperta. O disco basta.
- *Desenhar as seções novas no Claude Design antes:* as seções reaproveitam só peças que o site já
  tinha (moldura `.fone`, `.ponto`, `.kicker`, grade do "Diferencial"). Se o dono quiser uma
  reformulação visual de verdade, ela nasce lá.

## 2026-11-11 (2) — `/baixar`: um link só, para as redes sociais, que leva cada celular à sua loja

**Contexto.** A bio do Instagram, o sticker de link dos Stories, o Threads e a legenda do Status do
WhatsApp aceitam **um** link, e quem toca nele pode ter iPhone ou Android. Até aqui não havia link
nenhum que servisse aos dois: o site (`/`) obriga a rolar e escolher, e cada passo a mais entre o toque e
a loja perde gente.

**Decisão** (pedido do dono, 11/11/2026):
1. `GET`/`HEAD` em **`/baixar`** (apelidos **`/download`** e **`/descargar`**) olha o User-Agent:
   iPhone/iPad/iPod → App Store (`https://apps.apple.com/app/id6790198320`, **sem país**, para a Apple
   mandar cada um à loja do seu país); Android → Google Play. Detecção pelo nome do **aparelho**, não do
   navegador: o navegador interno do Instagram ("Instagram ..."), do Facebook ("FBAN"/"FB_IAB") e do
   Threads ("Barcelona") acrescenta a marca dele, mas mantém "iPhone"/"Android".
2. **302**, nunca 301 (o 301 fica guardado em navegadores e proxies e congelaria o destino), com
   **`Cache-Control: no-store`** e **`Vary: User-Agent, Accept-Language`** (a mesma URL responde
   diferente por aparelho; sem isso um cache no caminho poderia entregar a loja de um iPhone a um
   Android).
3. O resto (computador, robô de prévia de link, sem User-Agent) recebe uma **página pequena com os dois
   selos** (`site/baixar.html`, montada no import nos 3 idiomas, escolhidos pelo `Accept-Language`),
   com as tags `og:` para a prévia do WhatsApp/Instagram e `noindex`.
4. **iPad moderno:** desde o iPadOS 13 ele se diz "Macintosh", igual a um Mac; o servidor não tem como
   separar. A página de escolha traz um script que, com "Macintosh" **e** `navigator.maxTouchPoints > 1`,
   faz `location.replace` para a App Store. A URL vai num atributo do `<html>`, não dentro do script,
   porque lá o escape de `&` não seria decodificado (e a etapa de campanha vai pôr `&` na URL).
5. Endereços **https** das lojas, não `itms-apps://`/`market://`: o https abre o app da loja quando ele
   existe e não quebra quando não existe (ou num computador).
6. **Isento do rate limit** (`api/nucleo/rate_limit.py`): o limite é por IP, e a operadora põe milhares
   de celulares atrás do mesmo IP (CGNAT); um story que viraliza estouraria 120/min com gente de
   verdade, e cada `429` é uma instalação perdida sem erro visível. A resposta não toca banco nem disco.
7. **Sem banco.** Contagem de cliques não foi feita; se valer a pena, é proposta à parte.

**Alternativas consideradas.**
- *Encurtador de terceiros (bit.ly e afins):* põe um domínio alheio no meio do caminho de toda
  instalação (se ele cair, mudar de plano ou de regra, o link da bio morre), mostra a marca dele em vez
  da nossa e entrega os dados de clique a outra empresa. O nosso domínio já existe e já é confiável para
  as lojas.
- *Dois stickers/links (um por loja):* o Instagram só aceita um link na bio, o Status do WhatsApp mostra
  um link por vez, e cada escolha a mais na frente do usuário custa toques e gente.
- *Página só com os selos para todo mundo:* funciona, mas acrescenta um toque para 100% dos visitantes
  de celular, que são quase todos. Ela ficou só para quem não dá para identificar.

## 2026-11-12 — `sharparena.santiagodata.com` e a origem no `/baixar` (cards de compartilhamento)

**Contexto.** O ecossistema vai ganhar cards de compartilhamento (PRD na raiz:
`docs/PRD_Cards_de_Compartilhamento.md`): o jogador compartilha de dentro do app, e o dono publica
um convite do Desafio do Dia nos stories dele. O link de cada card é o `/baixar` e seus apelidos. Quem
joga em inglês conhece o app como **Sharp Arena**, e um link `arenasagaz.santiagodata.com/baixar`
mostraria o nome e a palavra em português.

**Decisão** (dono, 12/11/2026):
1. **Um subdomínio novo, `sharparena.santiagodata.com`, que é só um redirecionamento da Cloudflare**
   (`302`, preservando caminho e query) para `arenasagaz.santiagodata.com`. O link em inglês passa a ser
   `sharparena.santiagodata.com/download`; português e espanhol continuam em
   `arenasagaz.santiagodata.com/baixar` e `/descargar`. Não exige código. ⚠️ A primeira ideia era
   pendurar o nome no serviço do `prd`, mas **o plano Hobby da Railway permite dois domínios próprios
   por serviço**, e o `prd` já usa os dois (`arenasagaz.` e `api.arenasagaz.`). Passo a passo no PRD,
   §5.3.
2. **A "etapa de campanha" prevista em 11/11 (2) entra:** o `/baixar` repassa à loja uma origem
   (`?o=`) de uma **lista fechada** (Google Play: `referrer=utm_source%3D<origem>`; App Store: link de
   campanha `ct=`/`pt=`). Quem conta são as lojas; o servidor **continua sem contar nem gravar nada**.
   **Implementado no mesmo dia** (entrada seguinte).

**Alternativas consideradas.**
- *Domínio próprio curto (`arenasagaz.app` / `sharparena.app`):* US$ 8,20 no 1º ano e US$ 14,20 depois,
  cada um, e soaria estranho no idioma errado. O link vai sempre num lugar tocável (legenda, sticker,
  texto), então o comprimento não importa, e o subdomínio sai de graça.
- *Um endereço só, em português, para todos os idiomas:* funciona, mas mostra a quem joga em inglês um
  nome que ele não vê no app.
- *Repassar qualquer `?o=`:* deixaria qualquer um escrever o que quisesse nos relatórios das lojas.

## 2026-11-12 (2) — A origem no `/baixar` e o `GET /v1/card-do-dia` (cards de compartilhamento)

**Contexto.** Fase 1 do PRD dos cards (raiz, `docs/PRD_Cards_de_Compartilhamento.md`, §9): sem versão
nova do app, o `/baixar` passa a repassar a origem, e a página do card do dia (Flutter web, só do
dono) precisa de uma leitura para desenhar os stories.

**Decisão.**
1. **A origem (`?o=`).** Lista fechada `story`, `app-desafio`, `app-partida` (`api/site/baixar.py`,
   `ORIGENS`); fora dela, ignorada em silêncio. Google Play: `&referrer=utm_source%3D<origem>`. App
   Store: `?pt=<provedor>&ct=<origem>&mt=8`, **só quando `APPLE_PROVEDOR` estiver preenchido**: sem o
   `pt` a Apple ignora o `ct`, então o iPhone vai para a loja pura. A página de escolha (computador)
   passou a ser montada por (idioma, origem), 12 no total, e os selos dela também levam a origem.
   O servidor continua sem contar nem gravar nada.
2. **`GET /v1/card-do-dia`** (`api/card_do_dia/`), pública e só de leitura:
   - o desafio vigente no **mesmo formato do `/hoje`** (`DesafioPublicado`), para a página reaproveitar
     o código do app que o lê. ⚠️ **Não é o `/hoje` reaproveitado:** ele anota a visita do aparelho
     (T118), e a página no navegador entraria na amostra de adoção como um aparelho que não existe;
   - a **agenda** (`agenda.py`, pura): o **dia de publicação** é o dia de Brasília em que o desafio
     começou às 21h, ou seja, o dia UTC do desafio menos um. Quarta, sexta, sábado e domingo; o
     pedido de ajuda é o 2º story do domingo; o Magno numa quarta a cada 14 dias a partir de
     18/11/2026. Layout (3) e papel (4) andam um passo por publicação, e nunca repetem em dois posts
     seguidos. Os stories saem mesmo em dia de folga (a página tem "ver mesmo assim");
   - os **números do Magno** (`magno.py`): só vs CPU, só sagaz, só concluída (os critérios de
     `ferramentas/consultas_sql/partidas_por_nivel_dificuldade.sql`); a partida com "voltar jogada"
     conta. Dias sem perder, recorde (maior intervalo entre derrotas) e o placar do período (o mês
     corrente; na 1ª quinzena, o mês anterior inteiro), por jogo e para os quatro juntos. Cache de
     10 min na memória do processo;
   - `Cache-Control: no-store` (a página é aberta às 21h em ponto) e `X-Robots-Tag: noindex`.
3. **O card D só sai quando impressiona**: a placa com 14 dias ou mais sem perder; o placar com 50
   partidas ou mais e **nenhuma** derrota no período. Os quatro jogos juntos antes de um jogo só; a
   placa e o placar se alternam. ⚠️ **Os dois limites são provisórios** (PRD §8): a consulta
   `ferramentas/consultas_sql/card_do_dia_magno.sql` (raiz) mostra os números reais do prd para o
   dono decidir. Sem número que valha, a quarta do Magno vira um convite comum.
4. **As legendas** moram em `agenda.py` (rascunho meu, à espera do dono). As do convite têm as
   lacunas `{objetivo}` e `{jogo}`, que a página preenche com o texto do app: o servidor não tem as
   frases dos objetivos, e duplicá-las aqui faria as duas cópias divergirem.

**Alternativas consideradas.**
- *A agenda na página (Dart):* mudar um dia ou um limite exigiria um build novo da página; aqui é um
  deploy do backend, e a regra se testa com `pytest`.
- *Agregar os números do Magno no SQL:* a conta do recorde (intervalos entre derrotas) fica ilegível
  em SQL; as partidas contra o Magno são poucas, e a página é aberta quatro vezes por semana.
- *`zoneinfo("America/Sao_Paulo")`:* a imagem enxuta não garante a base de fusos; Brasília é UTC-3
  fixo desde 2019.

## 2026-11-12 (3) — A página do card do dia servida em `/card-do-dia/`, e a grade do Quatro pela API

**Contexto.** A página do card do dia (Flutter web, só do dono) precisava de um endereço, e o site
do backend só tem rotas explícitas, sem *catch-all* (`api/site/rotas.py`).

**Decisão.**
1. **Um `StaticFiles` montado sob o prefixo `/card-do-dia`** (`api/site/pagina_card_do_dia.py`), e
   não na raiz: só o que começa com o prefixo chega aos arquivos, e o resto continua com o 404 em JSON
   da API. `X-Robots-Tag: noindex` e `Cache-Control: no-cache` em toda resposta. Sem o build na pasta,
   nada é montado. O build (`site/card-do-dia/`, ~5,7 MB, sem o CanvasKit, que vem da CDN do Google, e
   sem os assets pesados do app) é saída de `card-do-dia/publicar.ps1`, no repositório raiz.
2. **`grade_quatro` na resposta do `/v1/card-do-dia`** (`api/card_do_dia/grade_quatro.py`): o motor
   do Quatro do app usa inteiros de 64 bits e não compila para web; o árbitro daqui reproduz a posição,
   como o painel de curadoria já faz para desenhar. A pessoa sai em azul.

**Alternativas consideradas.**
- *Hospedagem estática à parte (Cloudflare Pages, GitHub Pages):* exigiria CORS para a API e um
  segundo lugar de deploy; servida daqui, a página fala com a mesma origem.
- *Uma rota por arquivo do build:* frágil a cada versão do Flutter, que muda os nomes dos arquivos.

## 2026-11-12 (4) — Card do dia: as legendas aprovadas e o limite do Magno com os números do prd

- **Legendas** (`api/card_do_dia/agenda.py`): aprovadas pelo dono. A do pedido de ajuda passa a abrir
  com o texto dele, "Pode me dar uma ajuda a expandir meu App?".
- **Limite da placa do Magno: 30 dias sem perder** (era 14, provisório). Os números do prd em
  12/11/2026: os quatro jogos juntos, 8 dias (o Magno do Quatro perdeu 5 vezes em novembro, a última
  em 04/11); Pontinhos, 104; damas, 54; velha, 36. "Há 14 dias" não impressiona, e com 30 ainda sobram
  três jogos que valem. **O placar continua em 50 partidas e nenhuma derrota no período**: só o
  Pontinhos de outubro passava (58 e 0). Na primeira quarta do Magno (18/11/2026), sai a placa do
  Pontinhos (110 dias).
- O `des` passou a rodar a branch `cards-compartilhamento` em 12/11/2026, para o teste no celular.

## 2026-11-12 (5) — Derrota do Magno no card do dia: só a vitória SEM poder

**Decisão do dono.** No card D, a derrota do Magno é a vitória da pessoa **sem nenhum poder usado**
(`co_resultado = 'venceu_j1' AND qt_usos_poder = 0`, em `api/card_do_dia/magno.py`); a partida com
poder continua contando como partida. O card diz isso com um asterisco: "* derrotas sem uso de
poderes". Inverte o que eu tinha escrito na entrada (2), em que a vitória com poder contava.

**No prd, em 12/11/2026** (`scripts/consultar_prd.py`, só leitura): as 28 derrotas do Magno foram
todas sem poder, e só 15 partidas contra ele usaram algum. A regra não muda nenhum número hoje.

**Alternativa considerada:** contar toda vitória. O dono preferiu que o número diga "vencer o Magno
sozinho", e o asterisco mantém o card honesto.

## 2026-11-19 — O ingestor do xadrez (T109 da spec 012) e o destino da recusa anulável

**Contexto.** O app passou a mandar a partida do xadrez pelo log (T107), com a chave `xadrez` na
partida (as recusas dentro) e em cada jogada (`arena-sagaz-frontend/specs/012-jogo-xadrez/contracts/extensao-log-xadrez.md`).
As tabelas são as da `0039`, que ainda não foi aplicada em banco nenhum (T068).

**Decisões.**
- **`co_casa_destino` da `jogo_xadrez.tb003_recusa` aceita NULL** (decisão do dono, 19/11/2026,
  §8zzzz41 do `DECISOES-do-dono.md` do app): o toque numa peça sem lance não tem destino. A `0039`
  foi corrigida no próprio arquivo (`091a14140`), sem `ALTER`, porque ainda não tinha `upgrade`.
- **O ingestor** (`api/sincronizacao/repositorio.py`): `xadrez` em `_EXTENSOES_CONHECIDAS`,
  `_gravar_partida_xadrez`, `_gravar_recusas_xadrez` e `_gravar_jogada_xadrez`, com cinco dimensões
  novas em `dimensoes.py` (regra da recusa, motivo da parada, início, motivo do fim, ação). Código
  desconhecido vai ao 9999 com o texto cru em `js_extra` (a recusa não tem `js_extra`: fica no
  aviso do log, como nas damas); início ausente vai ao 9999 em vez de estourar o `NOT NULL`;
  `ic_xeque` nulo vira `FALSE`.
- **`co_versao_motor` do xadrez vai como veio** (`rust_0.10.0`): a normalização das damas
  (`_versoes_do_motor`) prefixa `dart_` no que não tem prefixo, e o xadrez nunca teve motor Dart.
- **Casa fora da forma na recusa não estoura o `CHECK`:** a origem ruim descarta a recusa (com
  aviso), o destino ruim vira `NULL`. Um 500 ali travaria a fila do aparelho para sempre, e uma
  recusa é dado acessório (a mesma assimetria da V-5).

**Alternativas consideradas:** passar a recusa ruim adiante e deixar o `CHECK` recusar (a fila do
aparelho travaria); gravar o destino igual à origem (decisão do dono, recusada).

**Testes:** `tests/unitarios/test_contrato_extensao_xadrez.py` (42): as travessias X-1 a X-6, com
as linhas das dimensões lidas do SQL da `0039`, o payload conferido contra os `VARCHAR(n)` e os
`CHECK` da migração (com o controle de que os predicados pegam o que o banco recusaria) e os códigos
que o motor Rust espelhado emite. ⚠️ **Nada disto está no `des`:** a branch `jogo-xadrez` só existe
local até a T002, e a `0039` sobe antes do código (T068).

## 2026-11-20 — Os vetores do xadrez no portão do build (T064) e a 0040 com o bloco 60-79 (T067)

**Contexto.** A fase 2 da spec 012 (o servidor do desafio). A T064 pedia os vetores de paridade
do xadrez em `tests/dados/`; a T067, os onze tipos e as dezenove medidas do `data-model.md` §3 da
spec, nos dois lados do catálogo de feitos.

**Decisões.**
- **Os vetores moram em `contratos/vetores-paridade-xadrez.json`, e não em `tests/dados/`:** o
  `.dockerignore` deixa `tests/` fora da imagem do job, e a conferência que importa (o executável
  compilado para Linux joga igual ao laboratório e ao app) é a do portão 3e do `Dockerfile.job`,
  onde ela nunca pula. Os vetores das damas e do Quatro já moram em `contratos/`. O código é um
  só, `motores/xadrez/paridade_xadrez.py`, usado pelo `pytest` e por
  `scripts/conferir_motor_xadrez.py`. 284 de 284.
- **A `0040_desafio_xadrez`:** tipos 60-70 e medidas 60-78, conferidos livres contra o head da
  `main` (a `0038`) e a `0039`. As dezenove medidas passam do bloco de dez: o cadeado de blocos
  (`test_catalogo_feito_paridade.py`) diz `xadrez: (60, 79)`, e o próximo jogo começa no 80.
- **Um cadeado novo, `test_migracao_desafio_xadrez_bate_com_data_model.py`:** as linhas da `0040`
  contra as duas tabelas do `data-model.md` §3 que o dono validou (abrindo as linhas agrupadas
  `60-64 | pecas_comidas_peao · _cavalo ...`). A `versao` do catálogo fica 1, como na entrada das
  sete do Quatro.
- **O push com a `0040` ainda não aplicada não quebra o `des`:** o job só traduz chave em número
  nos tipos com receita, e o xadrez não tem nenhuma até a T078.

**Alternativas consideradas:** `tests/dados/` com uma exceção no `.dockerignore` (um arquivo de
teste dentro da imagem, contra a regra do arquivo); a faixa 60-69 para as medidas, deixando nove
para outro bloco (o mesmo jogo partido em dois blocos).

## 2026-11-20 (2) — O juiz do xadrez e os vetores dele (T069 da spec 012)

**Contexto.** A fase 2 da spec 012. O desafio do xadrez é julgado no aparelho (o medidor do app,
T070) e aqui (o juiz), e o xadrez é o primeiro jogo sem árbitro em Python: toda regra vem do
executável `servidor_de_lances_xadrez`.

**Decisões.**
- **Duas metades em `motores/xadrez/feitos_xadrez.py`:** `reproduzir` pergunta ao executável
  (`aplicar` com as marcas, lance a lance, sempre com a posição inteira para a repetição tripla
  contar) e devolve os passos (fatos e marcas depois de cada lance); `medir` é pura sobre os
  passos e devolve as 22 medidas (as 19 do xadrez mais `vitoria`, `empate`, `lances_do_jogador`).
  `jogador_xadrez.aplicar` ganhou o parâmetro `marcas`. Nenhuma regra de xadrez em Python: a única
  leitura de casa é a fileira no nome (`"f8"[-1]`), para o marco da última fileira.
- **No juiz, a fita é reproduzida UMA vez**, e os prefixos medem os passos guardados (o `julgar`
  pede cada prefixo; reproduzir cada um seria um processo conversando ao quadrado). A modalidade
  vem da posição publicada, e não de `co_modalidade`. O `jogador` de cada lance tem de alternar
  (no xadrez não há lance extra); fora disso é `dado_invalido`. **Sem `terminou_ate`**: nenhum dos
  onze tipos se cumpre num lance do adversário.
- **A troca** (RF-XDR-201): ordem 2 = a peça `minha` come a `dele`, contada no lance da captura;
  ordem 1 = a `dele` comeu a `minha` no lance anterior e a pessoa come essa peça na casa em que
  ela parou. **No máximo uma troca por lance** (retomar o cavalo com outro bispo cumpre as duas
  ordens com uma captura só).
- **`classes.comida` é opcional** no `xadrez_comer_com` (sem ela, qualquer peça comida pela classe
  `come` conta), para a T073 poder publicar "coma 2 peças com o cavalo" sem formato novo.
- **"`lances_do_jogador = N`" da tabela do contrato §2 é a janela de N lances MAIS a cláusula
  `lances_do_jogador ≥ N`**, a forma do `pontinhos_paciencia`: só a janela deixaria cumprir quem
  jogasse um lance e saísse. As chegadas dos vetores são montadas pelo gerador até a T072, que tem
  de montar as mesmas pelas receitas.
- **Os vetores** (32: os oito casos obrigatórios do contrato §3 e um "cumpre" e um "não cumpre" por
  tipo) moram em `contratos/vetores-juiz-xadrez.json`, com a cópia do app em
  `test/modulos/jogos/xadrez/vetores_juiz_xadrez.json` (o gerador escreve as duas). Cada lance leva
  os fatos e as marcas do motor; o lance recusado leva o código (`recusa`). O veredito e algumas
  medidas são escritos à mão, e o gerador para se o juiz discordar (pegou um vetor meu errado no
  1º dia: o rei para d2, casa que o cavalo atacava).
- **`test_feitos_xadrez.py` em três níveis:** a medida sobre os fatos gravados (nunca pula, com o
  executável desligado), o motor de hoje (pula só sem compilar: os mesmos fatos, o juiz inteiro, o
  gerador reproduz o arquivo) e as cópias (pula sem o app ao lado). Os três testes da auditoria que
  usavam `"xadrez"` como jogo sem medidor passaram ao canário `mancala`.

**Alternativas consideradas:** reproduzir cada prefixo pelo executável (correto e lento); guardar
só os lances nos vetores e deixar cada lado pedir os fatos ao seu motor (o app tem a DLL nos testes,
mas aí o vetor não seria "fita de fatos → medidas", e o CI daqui não teria como conferir a conta sem
o executável); contar a troca separadamente por ordem (duas trocas numa captura).

## 2026-11-20 (3) — Dois vetores do juiz do xadrez a mais, pedidos pelo medidor do app (T070)

**Contexto.** O medidor do app (`medidor_desafio_xadrez.dart`, T070) só é testado pelos vetores: o
estado dele vem do motor, e não há como lhe passar fatos escritos à mão. Duas mutações escaparam
lá (a ordem 1 sem conferir a casa da peça que comeu; o `xadrez_comer_com` sem conferir a peça
comida), regras que aqui só tinham teste de unidade.

**Decisão.** Dois vetores novos **no fim** do arquivo (34; o diff é só acréscimo, nenhum vetor
publicado mudou): `xadrez-troca-ordem-1-comendo-outro-cavalo` e
`xadrez-comer-com-o-cavalo-um-bispo-nao-e-peao`. Regra para os próximos: o caso que só um lado
consegue testar à mão vira vetor, para valer nos dois.

**Alternativas consideradas:** um duplo do motor no app que devolvesse fatos escritos à mão (uma
segunda fonte de fatos, justamente o que os vetores existem para evitar).

## 2026-11-20 (4) — Os textos do xadrez no painel (T071) e as receitas dos onze tipos (T072)

**Contexto.** A T071 pôs no app as frases dos onze objetivos do xadrez, e o dono pediu a peça com
nome e concordância também no cartão de feito (`arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8zzzz58). A peça viaja como código no `js_objetivo`, e o `.arb` escolhe o nome com `select` — que o
renderizador do painel de curadoria recusava de propósito. A T072 cria as receitas, que até aqui
existiam só como `chegada_do_tipo` no gerador dos vetores do juiz.

**Decisão.**
- **O painel aprendeu o `select`** (`api/desafios/painel/frase_objetivo.py`): o ramo do código, ou o
  `other`; recursivo, para o plural dentro do ramo (o `comer_com`: "2 peões"). O que ele continua
  recusando é o `selectordinal` e o resto do ICU. A cópia `contratos/frases_objetivo_pt.json` ganhou
  as onze frases; `contratos/medidas_do_feito.json` subiu para `nu_versao` 2, com
  `pecas_do_objetivo` (os códigos de peça que o cartão repete).
- **As onze receitas em `RECEITAS_FORA_DO_AR`** (`job/tipos_de_desafio.py`, números 60 a 70 da
  `0040`), com as chegadas do contrato §2: janela `lances_do_jogador`, a cláusula
  `lances_do_jogador ≥ N` nos três "Passe N", e a espiã viva (`espia_comida ≤ 0`) nos cinco da espiã,
  montada por função (cada chegada recebe o seu dicionário).
- **O gerador dos vetores do juiz monta as chegadas pelas receitas**, e o arquivo saiu
  byte-idêntico (SHA-256 `9df826e9…` antes e depois, nas duas cópias). O teste novo
  `tests/unitarios/test_receitas_do_xadrez.py` confere vetor a vetor que a receita devolve
  exatamente a chegada gravada (os parâmetros são lidos dela: N da janela, K da 1ª cláusula, o tipo
  de peça do `nao_perder`), e que os valores da frase são exatamente os espaços da frase.
- **As peças não vêm do editorial**: espiã, alvo, classes e o par da troca são da posição do dia
  (`job/posicoes_xadrez.py`, T073), que os acrescenta aos parâmetros. O editorial
  (`EDITORIAL_FORA_DO_AR`, `VERSAO_MINIMA_DO_XADREZ = "1.6.0"`) guarda só os números, como **palpite
  de partida sem medida**: K = 2 nas contagens, 3 nos xeques seguidos (teto 4, PRD §8.4), N = 8 nos
  "em até N", 10 nos "Passe N" e 5 no mate; teto do gabarito = a janela (`2N − 1` meios-lances),
  piso 9, e 3 no mate (o mate em 2 da T074). A régua (T077) decide.
- **As medidas de saída seguem o molde das damas**: nos tipos de contagem, o número do objetivo
  0,6 (faixa de 0 a K) e a economia de lances 0,4; nos de marco (atravessar, alvo, troca, mate), a
  economia sozinha, com o marco a peso zero; nos três "Passe N", a própria cláusula que não volta
  atrás com peso 1 (binários por natureza, como a Paciência e o Sobreviva), com
  `lances_do_jogador` a peso zero.

**Alternativas consideradas:** um nome de peça por chave (`desafioNomePecaXadrez*`, como as figuras
do Quatro), que obrigaria o painel a saber qual valor é peça; gravar os parâmetros em cada vetor
(vetor não se edita: a chegada já carrega os números); pontuar o critério nos tipos de marco (vale
1 para todo mundo que cumpriu, e não separa ninguém).

## 2026-11-20 (5) — As posições dos desafios do xadrez e a escolha das peças (T073)

**Contexto.** Dez dos onze tipos partem da base equilibrada do início adiantado (RF-XDR-186, R-22),
e cinco deles precisam de uma espiã, um alvo, uma classe ou um par escolhidos sobre a posição.

**Decisão.** `job/posicoes_xadrez.py`, no molde dos acervos do Pontinhos e do Quatro: recebe o
`random.Random` já semeado pelo dia (mesmo dia, mesma posição, mesmas peças) e sorteia da base
(`espelho_laboratorio/jogos/jogo_xadrez/posicoes/posicoes_adiantadas.txt`); a posição que não serve
(`PosicaoNaoServe`) é pulada com o mesmo sorteio, e nenhuma em 200 é `SemPosicaoXadrez`. A pessoa
joga com a cor da vez. As regras:
- espiã: peça da pessoa, nunca o rei (RF-XDR-192); no `atravessar`, só torre, dama ou cavalo e fora
  da última fileira;
- alvo: peça do adversário, nunca o rei;
- `comer_com`: `come` é uma classe da pessoa; `comida`, uma classe do adversário com pelo menos K
  peças, ou fica de fora (opcional no contrato);
- `nao_perder`: uma classe que a pessoa tem (sem campo na posição: só a chegada a usa);
- troca: um dos quatro pares (bispo↔cavalo nas duas direções, torre↔torre, dama↔dama), só se existe.

⚠️ **O FEN é lido como tabela**, como o app faz em `pecas_do_fen_xadrez.dart`: nenhuma regra de
xadrez aqui. O teste confere a leitura contra o motor (toda origem de `lances_legais` é peça da cor
da vez) e que o motor aceita as marcas escolhidas no `aplicar`. ⚠️ **Caber não é ser possível**: se a
espiã consegue cumprir contra a Pita, quem diz é o gabarito (T076); a posição que não passar volta
para cá como defeito de escolha (§8zzzz57 item 5).

**Alternativas consideradas:** pedir ao motor uma operação nova que liste as peças (mudaria o crate
e os binários das três plataformas por uma leitura de texto); sortear a classe comida mesmo sem K
peças (um desafio impossível, que o gabarito só recusaria depois de jogar).

## 2026-11-21 — O perseguidor do xadrez, as provas e o xadrez no gerador (T076 da spec 012)

**Contexto.** Em dez dos onze tipos do xadrez vencer não é o objetivo, e o dono decidiu que eles
nascem com o perseguidor (`DECISOES-do-dono.md` §8zzzz57), antes da primeira régua. Faltavam o
perseguidor, a prova de cada tipo e o caminho da posição da T073 até o gabarito.

**Decisão.**
- `motores/xadrez/perseguir_objetivo_xadrez.py`, no molde do Quatro e sem regra de xadrez em Python:
  (a) o lance que cumpre agora, pelo medidor de produção (`feitos_xadrez.medir`) e pelo avaliador da
  chegada, dentro da janela (`prefixo_da_janela`); (b) saem o lance que encerra a partida sem o
  objetivo, o que deixa ao adversário um mate em um, e o que viola o que não volta atrás (a espiã
  comível, a peça do `nao_perder` comível, um xeque ao alcance no `sem_levar_xeque`); (c) a nota do
  tipo (a tabela da T076 no `tasks.md`); empate de nota: o lance do nível, se estiver entre os
  empatados, depois o que deixa menos peças comíveis, depois o sorteio da semente do lance. O nível é a
  mistura do Quatro (0,25 · 0,50 · 0,80 · 1,00), com o lance cru fora da probabilidade. Mais o
  pseudo-tipo de controle `xadrez_vencer`, para a T076a.
- **As perguntas ao motor, por lance da pessoa** (medido em 20 posições da base: 34 lances legais em
  média; `aplicar` 0,16 ms, `radar` 0,05 ms, `buscar` da Cacau 1,5 ms, do Magno 117 ms): um `aplicar`
  com as marcas e um `radar` por candidato, um `buscar` da Cacau por candidato (o mate em um sai em todo
  nível antes do sorteio), e o próprio do tipo (até ~1 150 `aplicar` no `sem_levar_xeque`; 1 a 3 na
  ordem 1 da troca; um `estado` com a vez trocada no `espia_alvo`). No ensaio, ~1,2 s por partida de
  oito lances contra o Tex (2,3 s no `sem_levar_xeque`).
- **As quatro decisões técnicas** (o dono deixou as técnicas comigo, 21/11): "perde a partida" = o
  mate em um, sem prova mais funda (~4 s por lance com o Magno por candidato); no `nao_perder` o
  filtro olha a peça DO DESAFIO, a da cláusula, e as outras só desempatam; no `espia_alvo` "a espiã
  ataca o alvo" é perguntado ao motor com a vez trocada no FEN (`fen_xadrez.fen_com_a_vez_trocada`;
  o motor recusa com `fen_invalido` quando o outro lado está em xeque, e a nota é 0); a promoção dos
  candidatos é sempre a dama.
- `job/provas_xadrez.py`: `EstadoXadrez` (com o FEN de depois, para o painel), o
  `JogadorDoDesafioXadrez` (`decidir`/`escolher_lance` pelo `buscar`, com a `acao` do motor como
  `co_acao`; `aplicar`; o processo é o da thread), os problemas de mate (`mate_em ≤ N`, origem
  `problemas_lichess`) e as `PROVAS` dos 11 tipos (cadeado): a recusa comum (partida viva, objetivo que
  não cai no 1º lance) e, nos tipos em que a peça tem de andar, a espiã ou a classe com lance agora.
- `job/gerador.py`: o ramo do xadrez (a posição da T073 ou o problema, com o mesmo sorteio do
  candidato; as peças nos parâmetros; a prova antes do gabarito), a bancada, a versão do motor e a
  modalidade lida do contrato; `regua.PARALELISMO_POR_JOGO["xadrez"] = "maquina"`;
  `posicao_inicial.vez_de_quem_resolve` (a posição do xadrez não tem `vez_de`: a pessoa é `+1`).
  ⚠️ **O xadrez fica fora de `RECUSA_POR_JOGO`** por decisão do dono (§8zzzz59): o desafio pode
  depender de um erro sorteado do adversário, como nas damas e no Quatro.
- A leitura do FEN como tabela subiu de `job/posicoes_xadrez.py` para `motores/xadrez/fen_xadrez.py`
  (o perseguidor a usa, e `motores/` não importa de `job/`); os nomes antigos continuam como
  reexporte. `solucionadores.perseguidor_do_xadrez` está escrito, e ⛔ **nenhum tipo do xadrez entra
  em `SOLUCIONADOR_POR_TIPO` antes da T076a** (há teste).

⚠️ **Pendente para a publicação (T078/T082):** `posicao_inicial.conferir` não conhece o FEN do
xadrez (o ramo `fen` é o das damas, e pede `versao`); por ora um candidato do xadrez só sai do gerador
para a medição. ⚠️ **E a folga do prazo** (pedido do dono, 21/11): a T076a grava em que lance o objetivo caiu e
quantos erros sorteados do adversário houve antes; o dono decidiu no mesmo dia que **não há folga**
(`DECISOES-do-dono.md` §8zzzz60): o N continua o do editorial, e os dois números ficam como
informação.

**Testes.** `test_perseguir_objetivo_xadrez.py` (26, posições montadas à mão, cada passo e cada nota)
e `test_provas_xadrez.py` (20: o cadeado, a prova de que cada thread fala com o seu processo, as recusas, os problemas, o jogador, o gerador de ponta a
ponta no mate e na base com o perseguidor ligado só no teste, a bancada da régua). Doze mutações,
todas pegas (duas escaparam na primeira rodada e ganharam caso: o desempate pelo lance do nível e a
troca sem retomada). O canário de "jogo desconhecido mede em série" (`test_regua_e_alvo.py`) era o xadrez, e passou a ser a `mancala`. Suíte do backend: 5 101 verdes antes do ajuste do canário (a única falha era ele).

**Alternativas consideradas:** uma busca dirigida em Rust (mais forte, e muda o crate e os binários
das três plataformas antes de saber se precisa: §8zzzz57 item 6); a prova pela busca do Magno em cada
candidato (cara demais por lance); o Radar sem saber qual peça ataca o alvo (mais barato, e mediria
outra coisa).

## 2026-11-21 (2) — A medição pareada do perseguidor do xadrez, e os nove tipos ligados (T076a)

**Contexto.** A §8zzzz57 manda medir o perseguidor antes da régua: o controle e, tipo a tipo, o
perseguidor contra o Magno que só vence, nas mesmas posições e sementes. O dono rodou
`scripts/medir_perseguir_vs_vencer_xadrez.py` com os dez tipos (30 posições por tipo e 30 partidas
inteiras do controle, contra o Tex; 330 unidades, ~6 s a 14 s cada).

**Resultado.**
- **Controle:** o perseguidor de "só vencer" venceu 30 de 30, como o Magno cru (0 empates, 0
  derrotas). Os filtros não o fazem jogar pior.
- **Por tipo** (Magno que só vence → Magno perseguindo; a escada Cacau / Pita / Tex / Magno):
  `espia_proteger` 0,73 → 0,93 (0,63 / 0,60 / 0,77 / 0,93); `sem_levar_xeque` 0,43 → 0,87 (0,33 /
  0,50 / 0,70 / 0,87); `nao_perder` 0,67 → 0,83 (0,50 / 0,53 / 0,63 / 0,83); `troca` 0,40 → 0,53
  (0,30 / 0,43 / 0,47 / 0,53); `espia_atravessar` 0,03 → 0,43 (0,23 / 0,33 / 0,37 / 0,43);
  `comer_com` 0,07 → 0,17; `espia_alvo` 0,07 → 0,17; `xeques_seguidos` 0,13 → 0,17; `espia_xeque`
  0,00 → 0,10 (os quatro com escada crescente a partir de zero); `espia_comer` 0,03 → 0,07, com a
  escada 0,00 / 0,10 / 0,13 / 0,07, que não cresce.
- **A folga** (só informação, §8zzzz60): nos tipos "em até N", poucos cumpriram no último lance (0 a
  3 de 30), com 1 a 4 erros sorteados do adversário antes, em média.

**Decisão (técnica).** Os nove tipos com ganho e escada crescente entram em
`gerador.SOLUCIONADOR_POR_TIPO`, com os números ao lado. O `espia_comer` fica com o Magno cru (sem
escada), e o `dar_mate` nunca entra. Nos sete em que nem o Magno perseguindo passa de 0,75 contra o
Tex, o defeito é da posição (§8zzzz57 item 5), e o gerador já o filtra: a posição em que o gabarito
não chega é descartada. A pergunta que sobra é se sobra candidato por dia, e é a régua (T077) que
responde. Medido antes de passar o comando: o `xadrez_troca` com a régua levou 56 s nos 3 dias e
saiu `SEM DESAFIO` (dias com 0, 3 e 1 candidatos), na escada em 2 de 3 dias.

⚠️ **Leitura para a T077:** os três "Passe N" ficam fáceis para a Cacau contra o Tex (0,50 a 0,63),
e a escada da régua pede 0 a 0,20 para ela: o risco é "banal". Nos quatro de 0,10 a 0,17, o risco é
o contrário, `SEM DESAFIO`. A nota desses quatro e a do `espia_comer` só enxerga o que o lance faz
agora (a captura, o xeque); olhar um lance adiante é o remédio provável, e vai ao dono com os
números da régua antes de mudar.

**Alternativas consideradas:** ligar só os cinco que passaram com folga (os quatro de 0,10 a 0,17
ficariam com o Magno cru, que é pior em todos eles); ligar também o `espia_comer` (a escada não
cresce, e a regra da T076a é ganho E escada).

## 2026-11-21 (3) — A régua nos onze tipos do xadrez (T077): só a troca cai na escada

**Contexto.** Com o perseguidor ligado nos nove tipos da T076a, o dono rodou
`scripts/medir_variantes_do_editorial.py xadrez --com-regua` (3 dias, 3 candidatos por dia, 10
execuções por mascote; os números do editorial são os PALPITES da T072).

**Resultado** (rótulo · dias com candidato · dias na escada):
- `xadrez_troca` (8 lances): SEM DESAFIO · [0, 3, 1] · **2 de 3 na escada** (cacau 0,20 e 0,10,
  pita 0,20, tex 0,50, magno 0,80). O único que passa; o defeito é o dia sem candidato.
- **Os três "Passe N" sobram candidato e são BANAIS**: `espia_proteger` (10) FOLGA · 0 de 3 (cacau
  0,50 / 0,40 / 0,20, pita 0,70); `sem_levar_xeque` (10) FOLGA · 0 de 3 (cacau 0,50 / 0,40, pita 0,70 /
  0,50); `nao_perder` (8) FOLGA · 1 de 3 (cacau 0,60 num dia, magno 0,20 noutro).
- `xadrez_dar_mate` (5): FOLGA · 0 de 3, **por pouco** (errando por 0,02, 0,02 e 0,07): a Pita
  nunca dá o mate (0,00, com piso 0,05), e o Tex fica em 0,90 num dia e 0,30 noutro.
- `espia_atravessar` (8): APERTADO · [3, 2, 2] · 1 de 3 (o Magno em 0,70 e 0,40).
- **Os cinco de captura e de xeque não sobram candidato, e são duros**: `comer_com` [0, 1, 1],
  `espia_alvo` [1, 0, 0], `espia_comer` [1, 0, 0], `espia_xeque` [2, 0, 1], `xeques_seguidos`
  [2, 0, 2]; 0 de 3 na escada em todos, com o Magno de 0,10 a 0,40.

**Leitura.** Três problemas diferentes, e cada um pede o seu remédio: (1) os "Passe N" fáceis demais
para a Cacau e a Pita: o número de lances é a alavanca, e mexer nele é decisão do dono (a
duração do desafio); (2) os cinco de captura e de xeque: a nota do perseguidor só enxerga o lance de
agora (remédio técnico provável: olhar um lance adiante), e o K = 2 em 8 lances contra o Tex pode
ser alto; (3) o mate e a troca, por pouco: técnicos (a escolha dos problemas pelo número de lances do
mate, e mais tentativas por dia). Nada foi promovido: a T078 espera o dono (`tasks.md`: "se algum
tipo não passar, o ponto vai ao dono com o número antes de qualquer remendo").

## 2026-11-21 (4) — Depois da régua: mais lances, a nota um lance adiante, a espiã que age sem peão e o mate em até 3

**Contexto.** A régua da T077 ("2026-11-21 (3)") reprovou dez dos onze tipos. O dono decidiu
(`DECISOES-do-dono.md` §8zzzz61): mais lances nos "Passe N" e nos de captura e de xeque, sem baixar o
K, e tentar embarcar os onze. O resto era técnico.

**Decisão.**
- **O editorial** (`EDITORIAL_FORA_DO_AR`): proteger a espiã e sem levar xeque 10 → 15; não perder
  8 → 12; os cinco de captura e de xeque 8 → 12; atravessar 8 → 10; troca fica em 8; o mate
  **5 → 3**. O mate é o tamanho do PROBLEMA que manda (o sorteio só pega mate em N ou menos), e foi
  medido: 12 problemas por tamanho, 5 execuções por personagem, contra adversários sorteados —
  mate em 2 = Cacau 0,25 / Pita 0,43 / Tex 0,76 / Magno 1,00; em 3 = 0,09 / 0,36 / 0,42 / 1,00; em 4 =
  0,06 / 0,00 / 0,09 / 1,00; em 5 = 0,00 / 0,09 / 0,00 / 0,98. Só o 2 e o 3 cabem na escada.
- **A nota um lance adiante** nos quatro de captura e de xeque (`perseguir_objetivo_xadrez`, item 5
  do topo): cumprir agora vale `PESO_DO_AGORA` (10), e soma-se o que a pessoa alcançaria se jogasse
  de novo, pela vez trocada no FEN (as peças que a espiã ou a classe que come poderiam comer, os
  xeques que a espiã ou qualquer peça poderia dar).
- **A espiã que age nunca é um peão** (`posicoes_xadrez.TIPOS_EM_QUE_A_ESPIA_AGE`: comer, xeque,
  alvo). Olhando as partidas: em 8 de 12 do "coma 2 peças com a espiã" ela era um peão, que quase
  nunca come duas peças em 12 lances. Era o defeito de POSIÇÃO da §8zzzz57 item 5. No "proteja a
  espiã" o peão continua valendo.
- **Mais tentativas por dia**: `TENTATIVAS_POR_JOGO["xadrez"] = 20` (60 por dia), o número do
  Pontinhos; a troca tinha um dia sem candidato e os de captura, dois.

**A 2ª medição pareada** (16 posições por tipo, N = 12, contra o Tex; o Magno que só vence → o Magno
perseguindo, e a escada): `espia_comer` 0,19 → **0,62** (0,19 / 0,25 / 0,25 / 0,62; com peão e a nota
nova, 0,06); `espia_xeque` 0,44 → **0,75** (0,06 / 0,38 / 0,62 / 0,75); `xeques_seguidos` 0,12 → 0,44;
`comer_com` 0,06 → 0,25; `espia_alvo` 0,00 → 0,25. Com a escada crescente nos cinco, o `espia_comer`
entra em `SOLUCIONADOR_POR_TIPO`: os dez sem vitória estão ligados (o cadeado mudou junto). A 1ª
rodada da T076a está guardada em `medicoes/.../diario_v1_nota_do_lance_2026-11-21.jsonl` (e a
intermediária, com peão, em `diario_v2_...`).

**Testes.** As notas na escala nova (o agora vale 10; o que se alcança, 1 por peça ou xeque), dois
casos novos do lance adiante, e a espiã sem peão (pelos 40 dias e por um FEN escrito à mão, com oito
peões e um cavalo). Suíte do backend: 5 108 verdes.

**Alternativas consideradas:** baixar o K para 1 (recusado pelo dono); escolher a espiã pela força
(só dama, torre e cavalo, como no atravessar: o bispo come e dá xeque bem, e tirá-lo empobreceria a
frase); uma busca dirigida em Rust (§8zzzz57 item 6: só se o perseguidor não bastar).

## 2026-11-21 (5) — A 2ª régua do xadrez: quatro tipos na escada, todos com candidato

**Contexto.** Com os ajustes de "2026-11-21 (4)", o dono rodou de novo
`scripts/medir_variantes_do_editorial.py xadrez --com-regua` (3 dias, 10 execuções por mascote).

**Resultado** (dias na escada · o que errou):
- **Na escada (2 de 3 dias):** `xadrez_dar_mate` (3 lances; FOLGA), `xadrez_espia_atravessar` (10),
  `xadrez_espia_comer` (12) e `xadrez_troca` (8; agora FOLGA, sem o dia vazio).
- **1 de 3**, errando por 0,02 a 0,12 nos outros dias, para lados diferentes: `espia_proteger` (15; o
  Tex em 0,40 num dia, a Pita em 0,50 noutro), `nao_perder` (12; a Cacau em 0,30 e 0,40),
  `sem_levar_xeque` (15; a Cacau em 0,30 num dia, o Tex em 0,10 noutro) e `xeques_seguidos` (12; o
  Magno em 0,60 nos dois dias que erraram).
- **0 de 3:** `espia_alvo` (12; errando por 0,02, 0,03 e 0,05), `espia_xeque` (12; o Magno em 0,50 e
  0,70) e `comer_com` (12; APERTADO, o Magno em 0,50 e 0,70).
- **Todos os onze tiveram candidato todos os dias**, menos o `comer_com` num dia (2, 3, 3). Na 1ª
  régua, seis ficavam sem desafio.

**Leitura.** Dois casos. (1) Onde o Magno não chega ao piso dele (0,75), a alavanca é a decidida pelo
dono, mais lances: `espia_xeque`, `xeques_seguidos` e `comer_com` vão de 12 para 15. (2) Os outros
erram por pouco e para os dois lados: com 10 execuções por mascote, 0,02 de distância média é UM
mascote uma partida fora. Três dias não separam o acaso do defeito; a 3ª rodada mede em **9 dias**
(`--dias=9`, como o "sem o meio" do Quatro, 21/10/2026), os onze tipos, inclusive os quatro que
passaram, para confirmá-los.

## 2026-11-21 (6) — A 3ª régua do xadrez, em 9 dias: só o "coma 2 com a espiã" passa

**Contexto.** Com os números de "2026-11-21 (5)" (xeque com a espiã, xeques seguidos e comer com a
classe a 15 lances), o dono rodou `medir_variantes_do_editorial.py xadrez --com-regua --dias=9`. O
critério é o da triagem do Quatro ("2026-10-22 (4)"): **6 de 9 dias na escada**.

**Resultado** (dias na escada · os dias fora, por quanto e para que lado):
- `espia_comer` (12): **6/9** ✅ — fora por 0,02 a 0,10, para os dois lados.
- `espia_atravessar` (10) e `espia_xeque` (15): 5/9 — difícil (o Magno abaixo de 0,75, 3 vezes cada).
- `sem_levar_xeque` (15): 4/9 — os dois lados.
- `nao_perder` (12): 3/9 — fácil (a Cacau alta, 3 vezes). `troca` (8): 3/9 — difícil (o Tex e o Magno
  baixos, 7 de 10). `xeques_seguidos` (15): 3/9 — só difícil (o Magno baixo, 4 vezes; por 0,02 a 0,05).
- `espia_proteger` (15): 2/9 — fácil (a Cacau e a Pita altas, 6 de 8). `dar_mate` (3): 2/9 — difícil
  (a Pita e o Tex baixos, 6 de 9).
- `comer_com` (15) e `espia_alvo` (12): 1/9 — os dois lados, sem padrão.
- **Nenhum dia sem candidato** (o `comer_com` teve 2 num dia; os outros, 3 em todos).
- **O dia em que a Cacau é a adversária quase nunca cai na escada**: 0 de 2 em oito dos onze tipos.
  Sem esses dias, o `espia_atravessar` fica em 5 de 7.

**Leitura.** A rodada de 3 dias superestimou: a troca e o mate, que pareciam passar (2 de 3), ficam em
3 e 2 de 9. Os erros são pequenos (o job publica o mais perto da escada, e quase todos erram por 0,02
a 0,08), mas o critério é a escada. Os remédios ao alcance: mais lances onde erra por difícil (a
alavanca do dono, §8zzzz61); onde erra por fácil, mais lances também, mas os "Passe N" já estão em 15 e
12; tirar a Cacau dos adversários, como o "sem o meio" do Quatro ("2026-10-22 (1)"); e a reserva das
duas espiãs (§8zzzz62) para o que não tem padrão. Os pontos foram ao dono antes de qualquer mudança.

## 2026-11-21 (7) — Por que o "comer o alvo" e o "comer com a classe" não davam certo, e a 4ª rodada

**Contexto.** O dono pediu mais tentativas nos dois piores tipos (1 de 9 na régua) antes da reserva
das duas espiãs, com a pergunta: *"Não está dando certo por que? A peça espiã é comida antes de
concluir o desafio?"* (`DECISOES-do-dono.md` §8zzzz63). E pôs o teto em 20 lances, mantendo a Cacau.

**O diagnóstico** (16 posições de cada tipo, os quatro personagens tentando com o perseguidor,
contra a Pita e o Tex: 96 partidas por tipo, ~30 s). **A espiã comida não é a causa**, a não ser
quando quem tenta é a Cacau (14 de 32, o esperado). Com o Tex e o Magno, quase sempre **a janela
acaba**:
- **comer o alvo:** o alvo longe do alcance — torre 1 de 30 (peão 14 de 36); o bispo espião 0 de 12
  (metade dos alvos ficava na outra cor de casa, onde o bispo nunca chega); a 2-3 casas 10 de 24, a
  6-7 casas 2 de 36; e, em 19 das 75 que falharam, **outra peça da própria pessoa comeu o alvo**,
  deixando o desafio impossível;
- **comer com a classe:** a janela acabava com 0 capturas em 54 de 70; com a torre de classe comida,
  0 de 42.

**Decisão (técnica).**
- `posicoes_xadrez`: o alvo nunca é torre (`PECAS_LONGE_DO_ALCANCE`), fica a até 4 casas da espiã
  (`DISTANCIA_MAXIMA_DO_ALVO`, a distância do rei, pelo nome das casas) e, com o bispo espião, na
  mesma cor de casa (`cor_da_casa`); a classe comida nunca é torre nem dama.
- O perseguidor: no `espia_alvo`, sai o lance em que outra peça come o alvo; no `comer_com`, ficam os
  lances que deixam MENOS peças da classe que come comíveis (a peça que come é como a espiã).
- O editorial, até o teto de 20 (§8zzzz63), onde o erro tem lado: proteger 15 → 20, não perder 12 →
  15, atravessar 10 → 12, xeque com a espiã e xeques seguidos 15 → 18, troca 8 → 10, comer com a classe
  15 → 20; o mate 3 → 2 (só o mate em 2: na medida por tamanho, Cacau 0,25 / Pita 0,43 / Tex 0,76 /
  Magno 1,00). Sem lado, o N fica (sem levar xeque 15, comer o alvo 12).

**O diagnóstico depois** (as mesmas 96 partidas): comer o alvo — o Magno de 11 para **25 de 32**, o
Tex de 3 para **11 de 16**, a Pita de 2 para 7 de 16; comer com a classe — o Magno de 3 para **12 de
32** (0,38), ainda longe do piso dele (0,75). ⚠️ O comer com a classe é o candidato à reserva das duas
espiãs (§8zzzz62), se a 4ª régua o confirmar.

**Testes.** O alvo ao alcance (pelos dias e por um FEN escrito à mão, com o bispo em c1 e alvos nas
duas cores), a classe comida sem torre nem dama, o alvo que outra peça comeria, a peça que come que
seria comida de volta. Seis mutações, todas pegas. Suíte 5 113 verdes.

## 2026-11-21 (8) — A 4ª régua do xadrez: três tipos passam, e a 5ª rodada mede como o job

**Contexto.** A 4ª régua (9 dias, depois das correções do "(7)") pôs três tipos no critério de 6 de 9
dias na escada: **comer com a classe 6/9** (era 1/9, o candidato à reserva das duas espiãs), **coma 2
com a espiã 6/9** e **não perder 6/9**. Os outros: xeque com a espiã 5/9; proteger e sem levar xeque
4/9; comer o alvo e atravessar 3/9; troca e xeques seguidos 2/9; o mate 1/9. Relatório arquivado em
`medicoes/medir_variantes_do_editorial/relatorio_xadrez_rodada4_2026-11-21.txt` (fora do Git).

**O que os números dizem** (lidos dia a dia, e com o primeiro candidato que encaixou):
- **A sonda era mais rígida que o job.** Ela media 10 execuções por mascote; o job mede 20
  (`regua.EXECUCOES_PADRAO`). Com 10, a taxa anda de 0,10 em 0,10 e as bordas da escada (0,05 · 0,45 ·
  0,75 · 0,85) ficam inalcançáveis: um Tex em 9 de 20 (0,45), que o job aceita, na sonda sai 0,40 ou
  0,50. **18 dos 47 dias reprovados** erravam só por isso: um mascote 0,05 fora, os outros dentro.
- **Três candidatos são poucos para o xadrez.** Pela posição em que o primeiro encaixou, a chance de
  um candidato cair na escada vai de 8% (troca, xeques seguidos) a 30% (comer com a classe). Com três,
  1 − (1 − 0,30)³ = 66% dos dias; com seis, 88%. A posição do xadrez varia muito de um sorteio para o
  outro, e o custo de mais candidatos só aparece nos dias ruins (a régua para no primeiro que encaixa).
- **O mate é tudo ou nada por problema.** Medidos 600 problemas de mate em 2 (10 execuções, um
  adversário sorteado): a Pita dá 0,0 ou 1,0 na grande maioria, e só **27 (4,5%)** caem na escada. O
  rating do Lichess não separa (de 3% a 6% em toda faixa). Não é o N (o dono já decidiu sem folga,
  §8zzzz60) e não é a escada: é o acervo.
- **Os dois de xeque erram para o lado difícil**: o Magno em 0,40 a 0,70 nos xeques seguidos, o Tex em
  0,00 a 0,40 no xeque com a espiã.
- Os outros (proteger, sem levar xeque, comer o alvo, atravessar, troca) erram para os dois lados em
  dias diferentes; o N não tem lado para onde ir.

**Decisão (técnica).**
1. **A sonda mede com as 20 execuções do job** (`EXECUCOES_DA_SONDA_DE_REGUA =
   regua.EXECUCOES_PADRAO`, cadeado em `test_medidor_de_variantes.py`). O preço: a parte da régua da
   rodada leva o dobro.
2. **O xadrez pede seis candidatos por dia** (`gerador.CANDIDATOS_POR_JOGO`, lido pelo job e pela
   medição por `gerador.candidatos_por_dia`; os outros jogos continuam em três). Os seis gabaritos (2 a
   5 s cada) são sempre pagos; a régua dos candidatos 4 a 6, só quando os três primeiros falham.
3. **O mate sorteia de um acervo calibrado.** `scripts/calibrar_mate_xadrez.py` mede cada problema de
   mate em 2 contra cada adversário, com a `regua.tentativa_com_motor` do job (20 execuções, o teto do
   editorial), e grava em `dados/jogo_xadrez/calibracao_do_mate.json` (no Git) os que caíram na
   escada, com a versão do motor. O sorteio do dia (`provas_xadrez.problemas_calibrados`) escolhe entre
   os calibrados contra o adversário do dia; o gerador passa o personagem adiante. Sem o arquivo, com
   outro motor, outro N ou nenhum problema daquele adversário, volta ao acervo inteiro **e avisa no
   log** (o job não para). ⛔ A régua do dia continua medindo: a calibração escolhe o acervo, não
   aprova o candidato. Conferido: dos 28 calibrados nos 100 primeiros problemas, **19 continuam na
   escada** com outras sementes (68% por candidato; com seis candidatos, o dia quase nunca fica sem).
   O script para cedo (o mascote mais seletivo primeiro, a Pita; e dentro dele, quando a contagem já
   não volta à faixa): 100 problemas × 4 adversários em 26 s, os 2 500 em ~11 min.
4. **Os dois de xeque vão ao teto**, 18 → 20 lances (`editorial.py`). Os outros N ficam.
5. A impressão do código do diário da medição passa a incluir os `.json` de `dados/jogo_xadrez/`: uma
   calibração nova muda a posição sorteada sem mudar um `.py`.

**Alternativas consideradas.** (a) O N por adversário do dia (mais curto contra a Cacau, mais longo
contra o Magno): os dias contra o Magno têm o Tex baixo, mas os dias contra a Cacau têm a Pita alta
**e** o Magno baixo ao mesmo tempo, então não há um N que acerte; e mudaria a forma do editorial, que o
dono pediu para manter. (b) Filtrar o mate pelo rating: medido, não separa. (c) Trocar o mate pela
reserva das duas espiãs: é decisão do dono (§8zzzz62) e só se pergunta se a 5ª régua reprovar o mate
com o acervo calibrado. (d) Folga de lances no mate: o dono já decidiu que não (§8zzzz60).

**Testes.** O sorteio só dos calibrados contra o adversário (e não contra outro), os quatro casos em
que a calibração não serve (com o aviso), sem adversário nada muda, o gerador levando o adversário ao
sorteio, seis candidatos no xadrez e três nos outros, o job pedindo o número ao gerador, a sonda com
as 20 do job, os dados do xadrez na impressão; o script de calibração com uma `tentar` de mentira (a
faixa em acertos de 20, a semente, o parar cedo, o adversário fora da medida, o arquivo gravado). Nove
mutações, todas pegas.

## 2026-11-21 (9) — A 5ª régua do xadrez: seis passam; a troca sai para as duas espiãs, e a 6ª rodada

**Contexto.** A 5ª régua (9 dias, com as 20 execuções do job, 6 candidatos por dia, o mate de acervo
calibrado e os dois de xeque a 20 lances; ~1 h, 14,6 h de unidades em 15 processos) pôs seis tipos
no critério: **mate 9/9** (era 1/9), **comer com a classe 8/9**, **coma 2 com a espiã 8/9**,
**proteger 7/9**, **xeque com a espiã 7/9**, **não perder 7/9**. Faltam atravessar e sem levar xeque
(5/9), comer o alvo e xeques seguidos (4/9) e a troca (2/9). A calibração do mate (2 500 problemas × 4
adversários, ~35 min no Ryzen) deixou na escada 68 problemas contra a Cacau, 174 contra a Pita, 354
contra o Tex e 52 contra o Magno (`dados/jogo_xadrez/calibracao_do_mate.json`, commit `5718a3b2d`).
Relatório em `medicoes/medir_variantes_do_editorial/relatorio_xadrez.txt` (fora do Git; arquivado como
`relatorio_xadrez_rodada5_2026-11-21.txt` antes da 6ª).

**Decisões do dono** (`DECISOES-do-dono.md` §8zzzz64): a troca sai e as duas espiãs entram no lugar
dela (linha 71 do `tb901` aprovada, sem medida nova; as N capturas valem de qualquer uma das duas); o
critério continua 6 de 9.

**Os dias reprovados, por lado** (o candidato menos errado de cada dia):
- **atravessar** erra para o lado fácil (a Pita em 0,55 e 0,60; a Cacau e o Tex 0,05 acima) → 12 → 11;
- **sem levar xeque**, também fácil (a Pita em 0,50 e 0,65; a Cacau 0,05 acima) → 15 → 14;
- **comer o alvo** erra para os dois lados (o Tex 0,05 abaixo duas vezes, a Pita 0,10 acima duas vezes,
  a Cacau 0,10 acima): o N fica;
- **xeques seguidos** erra para o lado difícil (o Magno de 0,65 a 0,70 em quatro dias) e já está no teto.

**A chance por candidato** (pela posição do primeiro que encaixou): de 10% a 15% nos quatro que faltam,
45% no mate. Com seis candidatos, 48% a 61% dos dias; com nove, 62% a 76%. **O xadrez passa a pedir
nove** (`gerador.CANDIDATOS_POR_JOGO`). A régua para no primeiro que encaixa, e os candidatos 7 a 9 só
são medidos nos dias em que os seis primeiros falham.

**Um defeito do perseguidor nos xeques seguidos**, achado ao investigar o Magno baixo: o "um lance
adiante" troca a vez no FEN, e depois de um lance que DÁ xeque o adversário está em xeque, e o motor
recusa a posição trocada (é inválida). A conta dava 0 para todo xeque, e todos empatavam. Agora
(`_xeque_que_continua`): para um xeque, a fração das respostas do adversário depois das quais a pessoa
ainda tem xeque, a peso `PESO_DA_SEQUENCIA = 5` (menor que o `PESO_DO_AGORA`); e o "ao alcance" de um
lance sem xeque fica abaixo de um xeque (com a dama no centro ele chegava a 10 e empatava com o
xeque). ⚠️ **O ganho medido foi nenhum**: nas 96 partidas do diagnóstico, o Magno cumpre 11 de 32
antes e depois. A maioria das falhas chega a 2 xeques seguidos e não ao 3º: o rei que se defende
escapa, e isso pede uma busca de sequência forçada, não uma nota. As correções ficam (estão certas e
não custam tempo); se os xeques seguidos não passarem na 6ª, o ponto volta ao dono.

**Testes.** O xeque que continua contra o que deixa o rei escapar (Qe4+ × Qc6+), a posição trocada
recusada depois do xeque, o lance sem xeque abaixo de qualquer xeque, nove candidatos no xadrez.
Quatro mutações, todas pegas.

## 2026-11-21 (10) — A 6ª régua do xadrez: nove de dez passam; as duas espiãs escritas, e a 7ª rodada

**Contexto.** A 6ª régua (9 dias, 20 execuções, nove candidatos por dia, atravessar 11, sem levar
xeque 14 e o perseguidor dos xeques seguidos que vê o xeque que continua; 17,4 h de unidades em 15
processos) pôs **nove dos dez tipos que ficam** no critério de 6 de 9 dias (o dono,
`DECISOES-do-dono.md` §8zzzz64):

| tipo | 5ª | 6ª |
|---|---|---|
| dar mate | 9/9 | 9/9 |
| coma 2 com a espiã | 8/9 | 9/9 |
| xeque com a espiã | 7/9 | 9/9 |
| comer com a classe | 8/9 | 8/9 |
| proteger a espiã | 7/9 | 8/9 |
| não perder | 7/9 | 8/9 |
| atravessar | 5/9 | **8/9** |
| sem levar xeque | 5/9 | **7/9** |
| xeques seguidos | 4/9 | **6/9** |
| comer o alvo | 4/9 | 5/9 |
| troca (sai) | 2/9 | 3/9 |

Relatório arquivado em `medicoes/medir_variantes_do_editorial/relatorio_xadrez_rodada6_2026-11-21.txt`
(fora do Git). Dos 99 dias, 80 acharam um candidato na escada (21 no 1º, 21 no 2º, 14 no 3º, 24 do
4º ao 9º) e 19 não (6 deles da troca).

**O comer o alvo erra pelos dois lados, por pouco**: nos quatro dias reprovados, o menos errado
erra por 0,02 a 0,03 na média (o Tex 0,05 abaixo duas vezes, a Pita 0,10 acima duas vezes). Mudar o N
não conserta erro dos dois lados. Ele foi de 3 a 4 e 5 dias com 3, 6 e 9 candidatos, ~9% por
candidato: com nove, 57% dos dias; **com doze, 68%** (`gerador.CANDIDATOS_POR_JOGO["xadrez"] = 12`).
O custo é o dos dias ruins: os candidatos 10 a 12 só são medidos quando os nove primeiros falham.

**As duas espiãs (tipo 71), escritas** (a decisão do dono, §8zzzz64):
- **Banco**: `migrations/versions/0041_desafio_xadrez_duas_espias.py`, uma linha só na `tb901`
  (71, `xadrez_duas_espias`, 'Coma com as duas espias'), sem medida nova; o `data-model.md` §3.1 da
  spec 012 tem a linha, e o cadeado da 0040 lê as duas migrações. ⚠️ **Aplicada pelo dono.**
- **Medidor** (os dois lados, `feitos_xadrez.py` e `medidor_desafio_xadrez.dart`): as marcas
  `espia` e `espia2` (`MARCAS_DAS_ESPIAS`). As cinco medidas da espiã valem para qualquer uma; o lance
  conta uma vez (só uma peça anda, mas um lance pode descobrir o xeque da outra). Com uma espiã, a
  conta é a de antes: **os 34 vetores antigos saíram byte a byte iguais** ao regerar, e quatro vetores
  novos entraram no fim (as duas somam; uma só também vale; a 2ª comida encerra; e o controle com uma
  espiã, em que a mesma peça comida não é espiã e não viola nada).
- **A posição** (`posicoes_xadrez.escolher_segunda_espia`): outra peça da pessoa, nunca o rei nem um
  peão (as duas têm de comer), e de **classe diferente** da 1ª. ⚠️ Escolha de TEXTO: a frase nomeia as
  duas ("o cavalo e a torre"), e "o bispo e o bispo" não se lê. Os dois bispos do exemplo do dono
  pediriam outra frase; fica para quando ele quiser.
- **A prova**: as duas espiãs têm de ter lance na posição publicada.
- **O perseguidor**: o filtro protege as duas (nenhuma pode ficar comível) e a nota é a do "coma com a
  espiã" com as duas: comer agora com qualquer uma, mais as peças que as duas juntas alcançariam.
- **O editorial**: duas variantes, porque não há medida: 3 peças em 12 lances (o "coma com a espiã" é
  2 em 12, e com duas peças comendo a mesma janela fica mais fácil) e 2 em 10. Num dia sem régua, a 2ª
  teve várias soluções abaixo do piso (3 a 4 lances): sinal de fácil, a régua confirma.
- **O texto** (pt/en/es): "Coma 3 peças com as suas duas espiãs, o cavalo e a torre, em até 12 lances
  contra Tex"; o cartão: "3 peças comidas pelas espiãs, o cavalo e a torre, em 9 lances". O espaço da
  2ª peça é `espia2`, sem sublinhado, porque vira parâmetro de método no Dart gerado.
- **A troca** fica no banco (69), na receita e no editorial, fora do ar, com o aviso de que saiu: a
  promoção (T078) não a leva.

⚠️ **A tela da partida de desafio (T079 em diante) tem de marcar AS DUAS espiãs**: ela ainda não
existe, e o registro fica na T078 do `tasks.md`.

**Rodapé do relatório.** O "COMO LER" dizia "o job pede 3 candidatos" também no xadrez: agora diz o
número do jogo (do mesmo `gerador.candidatos_por_dia` que o job lê).

**Testes.** As duas espiãs na posição (classes diferentes, nunca peão; só uma classe além dos peões
não serve; os outros tipos continuam com uma espiã), no perseguidor (as duas a salvo, com o controle de
uma espiã; a captura de qualquer uma vale o agora), na migração (só o 71, nenhuma medida), nas
receitas e nos vetores; no app, as frases e o cartão nos três idiomas e os vetores pelo medidor. Cinco
mutações (a 2ª marca tirada do medidor dos dois lados, o filtro e a nota do perseguidor, a classe
repetida na posição), todas pegas.

## 2026-11-21 (11) — A 7ª régua do xadrez: os onze passam, e as duas variantes das duas espiãs ficam

**Contexto.** A 7ª régua mediu só os dois que faltavam, já com doze candidatos por dia (histórico
"(10)"): `xadrez_duas_espias` (as duas variantes) e `xadrez_espia_alvo`, 9 dias cada, um depois do
outro. Relatórios em `medicoes/medir_variantes_do_editorial/relatorio_xadrez_duas_espias.txt` e
`relatorio_xadrez_espia_alvo.txt` (fora do Git).

| tipo | variante | dias na escada |
|---|---|---|
| duas espiãs | 3 peças em 12 lances | **7/9** ✅ |
| duas espiãs | 2 peças em 10 lances | **8/9** ✅ |
| comer o alvo | 12 lances | **7/9** ✅ (era 5/9) |

**Os doze candidatos é que fizeram o alvo passar**: dois dos sete dias dele só encaixaram no
candidato 11 e no 12; com nove, ele teria ficado de novo em 5 de 9. Os dois dias reprovados erram por
0,02 (o Tex 0,05 abaixo da faixa, nos dois).

**Com isso, os onze tipos do xadrez da 1.6.0 estão no critério do dono** (6 de 9 dias,
`DECISOES-do-dono.md` §8zzzz64): os nove da 6ª régua e estes dois.

**Decisão (técnica, minha): as duas variantes das duas espiãs ficam no editorial.** As duas passam, e
o odômetro do job alterna entre elas: "2 em 10" é a mais calibrada (8/9), e "3 em 12" é a que menos se
parece com o "coma 2 com a espiã" (2 em 12), o que a pessoa nota ao ver os dois tipos na mesma semana.
Alternativa considerada: ficar só com a de 8/9 (a diferença de um dia em nove é do tamanho do acaso).

**Próximo:** a promoção (T078): os onze vão para `RECEITAS`/`EDITORIAL` (a troca fica fora do ar),
com os vetores de verificação do xadrez nos dois lados. ⚠️ Promover não põe o xadrez na fila: quem o
põe é a adoção (T079), e ela começa em zero.

## 2026-11-21 (12) — A promoção do xadrez (T078): os onze no ar, com 33 vetores de verificação

**Contexto.** Com os onze tipos no critério (histórico "(11)"), a T078 os leva ao ar. "No ar" aqui é
estar em `RECEITAS` e `EDITORIAL`, com vetor de verificação: ⚠️ **não põe o xadrez na fila**. Quem dá
dias ao xadrez é a adoção (T079), que começa em zero, e a versão mínima é a 1.6.0.

**O que mudou.**
- **`job/tipos_de_desafio.py` e `job/editorial.py`**: os blocos dos onze MOVERAM de
  `RECEITAS_FORA_DO_AR`/`EDITORIAL_FORA_DO_AR` para `RECEITAS`/`EDITORIAL`, com o texto inteiro (a
  história das sete réguas fica ao lado dos números). A troca ficou fora do ar, nos dois.
- **33 vetores de verificação** (`scripts/gerar_vetores_verificacao.py`, `vetores_do_xadrez`, no fim do
  arquivo; de 101 para 134, nenhuma linha antiga mudou): para cada tipo, o "cumpre" e o "não cumpre por
  pouco" saem dos vetores do JUIZ do xadrez (montados pelo gerador deles, e não lidos do arquivo), e o
  "dado inválido" é o 1º lance do "cumpre" ao contrário (sai de uma casa sem peça da pessoa). O
  veredito e os feitos são do juiz de produção, e o motor confirmou a recusa dos onze inválidos.
  Alternativa considerada: escrever fitas novas, e foi recusada porque seriam uma segunda fonte de
  casos para a mesma regra (os do juiz já têm en passant, roque, promoção, xeque descoberto,
  repetição).
- **No app**, os vetores do xadrez são julgados em
  `test/modulos/jogos/xadrez/vetores_verificacao_xadrez_test.dart`, porque o medidor pergunta ao Rust, e a
  biblioteca dos testes só é apontada pelo `flutter_test_config.dart` daquela pasta. O
  `test/core/desafios/vetores_verificacao_test.dart` os pula, e ganhou um cadeado: todo jogo do arquivo é
  julgado lá ou no arquivo declarado em `jogosJulgadosEmOutroArquivo`, e o xadrez tem os 33. O mesmo vale
  para o "toda medida cabe no extrato" (`extrato_da_resolucao_test.dart`).
- **Os cadeados genéricos do job** passaram a ver o xadrez: `editorial.PECAS_DO_XADREZ_DE_EXEMPLO` entra
  em `parametros_para_conferencia` (as peças que a POSIÇÃO poria nos parâmetros; o editorial nunca as
  guarda), as medidas de "quem não jogou" ganharam as do xadrez (todas em zero), e a comparação "a
  proposta julga igual a um tipo no ar" passou a considerar o JOGO (o "dê mate em N" e o "vença em N" do
  Quatro têm a mesma conjunção e não são o mesmo tipo). O exemplo de "jogo sem tipo no ar" passou do
  xadrez para a velha.

⚠️ **Fica para a T082** (a publicação no `des`): `posicao_inicial.conferir` ainda não confere o FEN do
xadrez (a posição do xadrez, contrato §1, não tem `versao`), e a `0041` tem de estar aplicada no `des`
antes de a adoção dar o primeiro dia ao xadrez.

## 2026-11-21 (13) — O xadrez em adoção (T079), a posição dele conferida, e a 1.5.0 e a sonda (T080, T081)

**Contexto.** Os onze tipos estão no ar no código (histórico "(12)") e a `0041` está aplicada no `des`.
Faltava o xadrez ganhar dias (a adoção) e o job conseguir publicá-lo: até aqui a posição do xadrez caía
na conferência das DAMAS (o formato dos dois é `fen`) e morria pela falta da `versao`.

**O que mudou.**
- **A adoção (T079).** `JOGOS_EM_ADOCAO = ("quatro", "xadrez")`, nunca em `JOGOS_DO_RODIZIO`. ⚠️ O
  deslocamento passou a ser **fixo por jogo** (`gerador.DESLOCAMENTO_DA_ADOCAO = {"quatro": 0.0,
  "xadrez": 0.5}`), e não `indice / len(...)`: a conta antiga dava o mesmo 0 ao Quatro só porque ele
  vinha primeiro na tupla, e uma reordenação trocaria os dias dele calada. Com 0 e 0,5 as janelas
  (`[d, d + 1/N)`, N ≥ 3) nunca se tocam, em nenhuma combinação de faixas: o xadrez nunca toma um dia
  do Quatro. Jogo em adoção sem deslocamento declarado é `ValueError`. Cadeados em
  `test_adocao_nao_muda_a_fila.py`: com adoção 0 (os dois jogos), 365 dias dão a fila de antes; os dias
  do Quatro com o xadrez em qualquer faixa são os de hoje; as janelas não se tocam; e em
  `test_adocao.py`, a versão mínima do xadrez é a 1.6.0 (o 1.5.0 não o faz aparecer). Alternativa
  considerada: manter `indice / len` e só travar a ordem da tupla, recusada porque o 3º jogo mudaria o
  denominador de todos.
- **A conferência do FEN do xadrez.** `posicao_inicial.conferir` separa o xadrez pelo `jogo` de dentro da
  posição (como o Quatro, pelo `co_jogo`), antes da `versao`. `_conferir_xadrez`: as chaves do contrato
  §1 e nenhuma outra, a modalidade do desafio, a `origem`; **o motor** (`estado`, sem lance) lê o FEN,
  diz a vez (tem de ser a `cor_da_pessoa`) e se a partida acabou (não pode); e, lendo o FEN como tabela,
  as marcas apontam para peças da cor certa (as espiãs da pessoa, o alvo do adversário, as duas espiãs
  de classes diferentes) e as `classes`/`troca` falam de peças que existem. Nenhuma regra de xadrez em
  Python. Teste: `test_posicao_inicial_xadrez.py` (a posição que o job sorteia nos onze tipos, três
  sementes cada, passa; 25 defeitos recusados com o motivo).
- **O portão (para a T082).** `conferir_portao_t050.py` aceita `--jogo xadrez`: o formato `fen`, os seis
  cadeados do xadrez em (d), a partida de prova com a extensão do xadrez (`co_inicio = desafio`, o FEN
  publicado, a cor da pessoa como J1, a versão do motor no formato do app) e, em (a), o xadrez cobrado
  pela `cor_da_pessoa` no lugar do `vez_de` (`SQL_POSICOES_INCOMPLETAS`): sem isso, o 1º desafio de
  xadrez no `des` deixaria vermelho também o portão da 009.
- ⛔ **A fita da auditoria e a do replay não juntavam o xadrez** (`job/auditoria.SQL_FITA`,
  `api/desafios/quadro.SQL_LANCES`): é o defeito que derrubou o job todo dia com o Quatro em 11/11/2026,
  e só não se repetiu porque nenhum desafio de xadrez tinha ido ao ar. As duas ganharam o
  `LEFT JOIN jogo_xadrez.vw002_jogada x` e o `x.co_lance` (o replay, também a FEN de antes). O cadeado
  agora sai da lista do gerador (todo jogo de `JOGOS_DO_RODIZIO` e `JOGOS_EM_ADOCAO` tem o seu `JOIN`
  nas duas), e a auditoria do xadrez de ponta a ponta confere os onze "cumpre" pelo lote.
- **A 1.5.0 recebendo o dia de xadrez (T080).** `test_xadrez_num_app_1_5.py`, no molde do Quatro na 1.3:
  os cabeçalhos da 1.5.0 (a `main` do app, `958fd93c`), o desafio servido em cada um dos onze tipos
  passa no parser da 1.5.0 (`fen` com `tabuleiro` texto e `posicao` nula), o dia impedido gravado com
  `1.5.0`/`1.6.0`, a chama segura. E a partida de xadrez de um app 1.6.0 num backend sem o ingestor (o da
  `main`) é aceita pela validação (que não mudou) e vai ao aviso de extensão desconhecida.
- **A sonda (T081).** `test_sonda_xadrez.py` cresceu: a sonda atravessa `feitos_xadrez` e o juiz pela
  `modalidade` da posição, e a regra dela (o empate dos 30 lances) chega ao veredito: a mesma fita, com o
  relógio em 58 meios-lances, empata na sonda (o "proteja a espiã por 3 lances" não é cumprido, e o
  lance depois do fim é dado inválido) e cumpre no tradicional. O cadeado de fonte se estendeu a
  `motores/juiz.py` e `motores/nucleo/`.

- ⛔ **As duas dimensões que o job grava antes de tudo não conheciam o xadrez** (`job/perfil.py`, a
  `tb903`, e `job/motor.py`, a `tb904`): é a 1ª tentativa da T125 do Quatro de novo, e os dois cadeados
  que saem da lista do gerador (`test_todo_jogo_do_job_tem_PERFIL` e `..._MOTOR`) pegaram assim que o
  xadrez entrou na adoção. O perfil ganhou o contrato do xadrez (um bloco por modalidade, a forma do
  Quatro; ⚠️ a versão do perfil muda para todos, como na entrada do Quatro, sem mudar número nenhum).
  O motor ganhou a linha do xadrez com `rust` (quem escolhe o lance), o `resumo_do_carimbo` dos fontes
  do crate e a versão do contrato. ⚠️ **E o carimbo do desafio do xadrez mudou de forma**: era
  `rust_0.10.0` (a versão do crate, o que o APP grava no log), e passou a `xadrez-rust-<8 hex>`
  (`contrato_xadrez.versao_do_motor_no_espelho`), dos hashes do espelho com o prefixo
  `jogos/jogo_xadrez/`, como `quatro-dart-<8 hex>`: é o que torna a linha da `tb904` decifrável sem o
  Git (o cadeado "o carimbo se refaz a partir da linha"). O `contrato_xadrez.versao_do_motor` (o
  `rust_X`) não mudou: é o do log do app e o da calibração do mate. Nenhum desafio de xadrez estava
  gravado com o formato antigo. Alternativa considerada: abrir no cadeado uma exceção para o xadrez
  (um carimbo que não se decifra), recusada: a linha valeria menos que a dos outros três jogos.

⚠️ **Achado, para decidir antes das telas do desafio** (não trava a T082): para o formato `fen`, a API
serve só o `tabuleiro` (o FEN) e descarta a `posicao` (`api/desafios/publicacao.posicao_publicada`). Nas
damas basta; no xadrez, a `cor_da_pessoa`, as `marcas`, as `classes` e a `troca` ficam no banco e não
chegam ao app 1.6.0, cujo medidor as lê. ⛔ Servir a posição inteira em `posicao` junto com o `tabuleiro`
quebraria a 1.5.0 (o parser dela recusa os dois juntos, e o `DesafioInvalido` não grava o dia impedido).

## 2026-11-21 (14) — O 1º job do xadrez no `des`: faltava o `veredito` do árbitro

**Contexto.** O dono rodou o passo 1 da T082 (`--sequencia "xadrez_dar_mate, xadrez_espia_comer"`). As
dimensões entraram (perfil: 16 linhas novas; motor: a linha do xadrez), mas os dois pedidos caíram em
`AttributeError: 'ArbitroXadrez' object has no attribute 'veredito'`: a prova de término do job
(`estado_terminal.provar_termino`, chamada por `cobrir_um_dia`) pergunta ao árbitro se a partida acabou,
e o do xadrez só sabia de quem é a vez. A régua da T077 não passa por essa prova, e por isso nada a
denunciou antes. Nenhum desafio foi gravado; o portão reprovou só em (a) e (c), pela falta dele.

**O que mudou.** `ArbitroXadrez.veredito` pergunta ao motor (`estado`, §2.1) e traduz o fim: o motivo
como veio e o vencedor no sinal do log (a cor que venceu comparada com a `cor_da_pessoa`: ela é o `+1`;
empate, `0`). O árbitro pergunta ao MESMO motor do jogador (o injetado, ou o da thread). Medido antes de
devolver o comando: a prova de término (o Magno dos dois lados, até 200 meios-lances) levou 0 s no mate
e de 8 a 11 s nas três posições da base, todas terminando (mate, repetição, material insuficiente).
Cadeados em `test_provas_xadrez.py`: sem fim, o mate da pessoa (`+1`) e o do adversário (`-1`, com a
pessoa de pretas), o empate (`0`), a prova de término pelo caminho do job, e o árbitro de todo jogo do
gerador respondendo `veredito`.

## 2026-11-21 (15) — O resto da posição do xadrez chega ao app: `complemento_posicao`

**Contexto.** Achado da T080: no formato `fen` a resposta de `/v1/desafios/*` (e a do Raio-X) servia só
a FEN, em `tabuleiro` (`publicacao.posicao_publicada`). A `cor_da_pessoa`, as `marcas`, as `classes` e a
`troca` que o job grava em `js_posicao_inicial` não chegavam ao app 1.6.0, e sem elas a tela não sabe
qual peça é a espiã. A posição inteira em `posicao` junto com o `tabuleiro` é `DesafioInvalido` na 1.5.0,
que não grava o dia impedido (a chama de quem não atualizou cairia).

**Decisão** (delegada pelo dono, `arena-sagaz-frontend/docs/DECISOES-do-dono.md` §8zzzz66): campo novo
e opcional `complemento_posicao` no `DesafioPublicado` e no `_de_onde_se_parte` do Raio-X, montado por
`publicacao.complemento_publicado`: no formato `fen`, o `js_posicao_inicial` menos `fen`, `versao` e
`vez_de` (`CHAVES_QUE_A_FEN_JA_DIZ`); vazio vira `null`. Nas damas (`{versao, fen, vez_de}`) e no
`sequencia_lances` sai `null`, e a resposta delas não muda.

**Alternativas consideradas:** a posição inteira com a FEN dentro (a FEN em duas fontes); `formato_posicao`
novo (quebra a 1.5.0); as marcas em `parametros` (mistura posição com chegada); rota própria.

**Cadeados.** `tests/unitarios/test_xadrez_num_app_1_5.py`: os tipos do xadrez no ar continuam passando no
parser da 1.5.0 e agora trazem o complemento (tudo menos a FEN, com a `cor_da_pessoa`); as damas continuam
com `null`; e a função pura nas três formas de posição.

## 2026-11-22 — O app antigo dos cadeados do xadrez é a 1.4.0, e não a 1.5.0

**Contexto.** A 1.5.0+19 (os cards de compartilhamento) não foi às lojas: a próxima versão
publicada, a **1.6.0+20**, leva os cards e o xadrez juntos (`arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8zzzz67). A versão em campo é a 1.4.0+18 (frontend `2f35759a`), e os cadeados que simulavam "o app
antigo" falavam da 1.5.0.

**Decisão.** Os cadeados passam a valer para a 1.4.0. `tests/unitarios/test_xadrez_num_app_1_5.py`
virou `test_xadrez_num_app_1_4.py` (`git mv`), com os cabeçalhos da 1.4.0 (`X-App-Version: 1.4.0`, e o
`Accept-Language` só com a língua, `pt`, que é o que a 1.4.0 manda). O `test_adocao.py` ganha a
1.4.0+18 como a versão em campo (a 1.5.0+19 continua no caso, como aparelho de teste). O comentário do
`CHEGAM_NA_1_6_0` diz por que não há grupo da 1.5.0 (os cards não trouxeram conquista). A
`VERSAO_MINIMA_DO_XADREZ` fica em `1.6.0`.

**Por que bastou trocar o número.** O caminho do desafio no app é idêntico entre a 1.4.0+18 e a
1.5.0+19 (`desafio.dart`, `compatibilidade.dart`, `capacidades_deste_app.dart`, `cliente_api.dart`,
`registro_de_impedimento.dart`, conferido por `git diff` em 22/11/2026): o que a 1.5.0 aceitava, a 1.4.0
aceita. 21 casos verdes.

**Alternativa considerada:** manter o nome `..._1_5.py` e só trocar o conteúdo (o nome mentiria sobre
o app que o arquivo simula).

## 2026-11-22 (2) — O painel de curadoria desenha o xadrez

**Contexto.** O dono vai testar no aparelho os 12 tipos do xadrez pelo ciclo do Quatro (resolver
o de hoje, limpar as resoluções, trazer outro para hoje; `arena-sagaz-frontend/docs/DECISOES-do-dono.md`
§8zzzz69), e pediu o painel "funcionando perfeitamente" com o xadrez. Até aqui `desenho.posicao` e a
fita mandavam todo formato `fen` para as damas: a FEN do xadrez virava um tabuleiro de damas sem
sentido, e o lado de quem resolve vinha do `vez_de`, que a posição do xadrez não tem.

**Decisão.** Um bloco "Xadrez" em `api/desafios/painel/desenho.py`, separado por
`eh_do_xadrez` (`"jogo": "xadrez"` na posição) antes das damas, em `posicao` e em `_quadros`:
- **a FEN lida como tabela** (`ler_fen_xadrez`), sem regra de xadrez: o motor é o executável Rust
  da imagem do job, que a API não tem;
- o tabuleiro **virado para quem resolve** (`cor_da_pessoa`), com as peças dela em azul embaixo e as
  do adversário em vermelho (as cores do app, `pictogramas_xadrez.dart`), as coordenadas nas
  bordas, a espiã com o selo do olho e o alvo com a estrela (os cantos do app);
- a fita (gabarito e raio-x) com o quadro de ANTES de cada lance, como nas damas: o trajeto, as
  comidas (`comidas_no_lance_xadrez`) e as marcas que andam com a peça (`seguir_marcas_xadrez`),
  as duas pela diferença entre a FEN de antes e a de depois que o motor gravou (o en passant, o
  roque que leva a torre espiã e a promoção sem regra); o título em palavras
  (`descrever_lance_xadrez`, "dama d3 > h3, come o(a) peao");
- quem resolve no xadrez é o `+1` (o J1), no gabarito e no log;
- `pagina.py`: "Xadrez"/"Xdz" nos rótulos e uma legenda das cores sob o tabuleiro.

**Alternativas consideradas:** perguntar ao motor do xadrez (a API não o tem, e um painel que
dependesse dele cairia no Railway); peças por letra (o dono não é enxadrista); um campo novo com as
marcas a cada lance no log ou no gabarito (migração e mudança no job por uma página interna, quando
a diferença das FENs basta).

**Testes.** `tests/unitarios/test_desenho_xadrez_no_painel.py` (18): o dia do xadrez abre com o
xadrez e a legenda; as damas continuam nas damas; a FEN como tabela; de brancas e de pretas (azul
embaixo, colunas viradas); os selos; en passant, roque, promoção e captura comum pela diferença das
FENs; a fita do gabarito REAL do 28/11 do `des` (títulos, lados e o lance-chave); a fita que segue a
espiã; a fita do log; FEN e lance tortos sem 500. Os 182 do painel continuam verdes. E as páginas
foram montadas com os dois desafios de xadrez reais do `des`, numa transação somente-leitura, e
vistas no navegador.

## 2026-11-24 — O card do dia conhece o xadrez (T132b da spec 012)

**Contexto.** O dono pediu que o card do dia (a página `card-do-dia/` dos stories e o
`GET /v1/card-do-dia`) previsse o 5º jogo. O levantamento mostrou que a rota já entregava tudo o que
o xadrez precisa (o `DesafioPublicado` traz o FEN no `tabuleiro` e a cor da pessoa e as marcas no
`complemento_posicao`, desde 21/11), e que a consulta do Magno já contava as partidas do xadrez no
escopo "todos juntos" (ela não filtra o jogo). Faltavam o escopo próprio do xadrez e a página.

**Decisão.**
- `api/card_do_dia/magno.py`: `"xadrez"` em `JOGOS`, para o card D poder dizer "no Xadrez" quando
  só ele impressiona. Nenhum campo novo na rota: a página lê o FEN e o complemento do `desafio`.
- **O que fica de propósito como está**, com o motivo no código: os papéis da rotação (`PAPEIS`; um
  papel do xadrez é desenho do Claude Design e mudaria a rotação) e a legenda "o mais difícil dos
  quatro" (aprovada pelo dono palavra por palavra; a troca espera o aval dele).
- A consulta da raiz `ferramentas/consultas_sql/card_do_dia_magno.sql`: o grupo "(os quatro)" virou
  "(todos)".

**Alternativas consideradas:** um campo `grade_xadrez` pronto, como a `grade_quatro` (desnecessário:
o FEN é texto e a página o lê; a grade do Quatro existe porque o motor dele não compila para web);
excluir o xadrez do escopo "todos juntos" até a frase mudar (esconderia uma derrota real do Magno
num número que se diz verdadeiro).

**Testes.** `tests/unitarios/test_card_do_dia.py`: o xadrez ganha escopo e entra no "todos juntos";
a rota com um desafio de xadrez entrega o FEN e o complemento (a cor e as marcas) e nenhuma grade.

## 2026-11-26 — As páginas legais dizem a qual app se aplicam (recusa da Play na 1.6.0, 1ª e 2ª rodadas)

**Contexto.** A Google Play recusou a 1.6.0 em 26/11/2026 (decisão automática): o link de exclusão
de conta do formulário de segurança de dados (`https://arenasagaz.santiagodata.com/legal/en/exclusao-conta`)
"não faz referência à entidade (nome do aplicativo, desenvolvedor ou empresa) mencionada na ficha".
Até a 1.4.0 a página passava porque os títulos em pt-BR/es-419 traziam "Arena Sagaz"; na 1.6.0 (v7)
a marca saiu dos títulos nos três idiomas (`Xadrez, Damas e Jogo da Velha` / `Chess, Checkers & Tic Tac Toe`
/ `Ajedrez, Damas y Tres en Raya`), com o desenvolvedor exibido como `Fernando da Silva`.

Na **1ª tentativa** (`c4909aee1`), incluiu-se apenas um `<p class="app">` no idioma da página e
reenviou-se minutos depois; a Play recusou pela **2ª vez** com a mesma mensagem automática, por quatro
motivos combinados:
1. **Peso semântico de `<title>` e `<h1>`:** o `<title>` (`Account Deletion - Sharp Arena`) e o `<h1>`
   do Markdown (`Account Deletion - Arena Sagaz`) continuavam citando apenas as marcas, ausentes dos
   títulos da 1.6.0.
2. **Link único global × múltiplos idiomas e versões na loja:** o formulário de segurança de dados
   aceita um único URL (`/legal/en/exclusao-conta`), mas o próprio e-mail de recusa identificou o app
   pelo título em português (`Xadrez, Damas e Jogo da Velha`), e na loja pública ainda estavam no ar
   os títulos da 1.4.0 (`Sharp Arena: Checkers & Dots`, `Arena Sagaz: Damas e Velha`, `Arena Sagaz:
   Damas y Raya`) retidos pela publicação gerenciada. A página em inglês só citava o título novo em inglês.
3. **Cache HTTP de 1 hora (`Cache-Control: public, max-age=3600`):** a rota vigente autorizava o
   crawler do Google a reaproveitar por 60 minutos a página antiga lida no 1º envio (~19h30).
4. **Robôs de verificação (`HEAD` e rate limit):** `@router.get` respondia `405` a pedidos `HEAD`, e
   `/legal/*` não estava na lista de isentos de `api/nucleo/rate_limit.py`.

**Decisão.**
1. **Entidade no `<title>`, no `<h1>` único e no bloco de abertura (`api/legal/rotas.py`):** nas nove
   páginas legais (`/legal/{pt,en,es}/{termos,privacidade,exclusao-conta}`), o `<h1>` vindo do Markdown
   é substituído na renderização web para que tanto `<title>` quanto o único `<h1>` tragam o nome do
   documento, o título da 1.6.0 no idioma da página, as duas marcas (`Sharp Arena` / `Arena Sagaz`) e
   o desenvolvedor (`Fernando da Silva`, sem sobrenome do meio, por decisão do dono). Logo abaixo do
   `<h1>`, `<p class="app">` cita os títulos da 1.6.0 nos **três** idiomas, os títulos anteriores da
   1.4.0, as duas marcas, `Fernando da Silva` (`Santiago Data`) e o pacote `com.santiagodata.arenasagaz`.
2. **Continua sendo moldura da página web, e não texto do documento:** o markdown de `legal/1.0/` não
   muda, e `/v1/legal` continua entregando o mesmo texto e `co_versao == "1.0"` ao app.
3. **Entrega HTTP para robôs das lojas:** a rota vigente (`/legal/<idioma>/<doc>`) e o índice passam a
   responder `Cache-Control: no-cache` (a rota versionada `/legal/1.0/...` permanece `immutable`);
   todas as rotas HTML sob `/legal` atendem `GET` e `HEAD`; e `/legal` + `/legal/*` entram nos isentos
   do rate limit (`api/nucleo/rate_limit.py`), mantendo `/v1/legal/*` sob o limite normal.
4. **URL mantida:** o endereço cadastrado no Play Console permanece
   `https://arenasagaz.santiagodata.com/legal/en/exclusao-conta`, sem query string (decisão do dono).

**Alternativas consideradas.**
- *Uma `legal/1.1` mudando os `.md`:* forçaria todos os jogadores a aceitarem os termos novamente no app
  por uma linha de identificação que não altera direitos.
- *Adicionar query string na URL do formulário da Play:* descartado pelo dono para manter o endereço
  limpo no cadastro; `Cache-Control: no-cache` resolve o cache do lado do servidor.
- *Voltar a marca para o título da ficha:* desnecessário — a política da Play aceita título descritivo
  desde que a página legal referencie o título da ficha e o desenvolvedor.

⚠️ **Mudou o título do app numa loja ou o nome do desenvolvedor? Atualize `_TITULO_LOJA` e
`_IDENTIFICACAO` em `api/legal/rotas.py`**, e os testes em `tests/unitarios/test_legal.py` e
`tests/unitarios/test_rate_limit.py`.

## 2026-11-27 — O site com o Xadrez: cinco jogos, o texto da v7 e as telas da 1.6.0

**Contexto.** O site (`site/index.html`, o "marketing URL" e a "Support URL" das duas lojas) tinha os
quatro jogos e o texto das fichas da 1.4.0 (entrada de 11/11/2026). A 1.6.0 traz o Xadrez, e o hub
e a aba do desafio do app mudaram junto: o hub mostra cinco jogos com o selo "Novo" no Xadrez, e o
desafio pode ser de xadrez.

**Decisão** (pedido do dono, 26/11/2026; branch `site-xadrez`, merge só com o aval dele, porque o
push da `main` é o deploy e o site só anuncia o xadrez quando o app estiver no ar):
1. **O texto sai das fichas da v7** (`arena-sagaz-frontend/specs/012-jogo-xadrez/textos-fichas-lojas.md`),
   nos 3 idiomas: o hero e o título com os cinco jogos, "Cinco clássicos", o exemplo do desafio de
   xadrez da ficha ("Coma 2 peças com o seu bispo espião em até 12 lances contra Pita"), "os cinco
   jogos" no "Sem internet" e no FAQ. O cartão do Xadrez resume o bloco "Novidade: Xadrez" da ficha,
   e o FAQ ganhou "Não sei jogar xadrez. Dá para aprender?", com a resposta tirada das novidades
   da App Store (o guia de cada peça, o roque, o en passant e a promoção, e a Cacau que ainda está
   aprendendo).
2. **Telas da 1.6.0, com nomes novos** (o cache das imagens é de 1 dia), das capturas cruas de iOS
   de 26/11/2026 (1320x2868 → 440x956, WebP 82): `jogo_xadrez_<idioma>` (a `16_xadrez_partida`, a
   tela de partida limpa, como as dos outros jogos; a `15_xadrez_roque` tem a folha do lance especial
   por cima), `desafio_xadrez_<idioma>` (a aba Hoje com um desafio de xadrez) e
   `vitrine_inicio_<idioma>[_escuro]` (o hub de cinco jogos, também o pôster do vídeo). As telas dos
   rivais e do ranking não mudaram e ficaram.
3. **O vídeo do topo é a prévia da App Store da 1.6.0**, `previa_xadrez_<idioma>.mp4` (886x1920, 27 s,
   ~4,7 MB, o mesmo formato da anterior).
4. **As peças da 1.4.0 foram arquivadas** em `site/_arquivo/site_1.4.0_nov2026/` pelo
   `mover_com_log.ps1` (o hub de quatro jogos, o desafio do Quatro em Linha e a prévia antiga), com o
   de-para em `docs/reorganizacao/de_para_reorganizacao.csv` da raiz.
5. **A grade dos jogos virou `flex` centralizado**: cinco cartões em quatro colunas deixariam o 5º
   sozinho no canto. Agora são 3 + 2 no computador, 2 + 2 + 1 no tablet e um por linha no celular,
   com as mesmas peças (`.fone`, `.jogo-item`).
6. **Testes novos**: o vídeo e o pôster que o JS monta existem nos três idiomas (eles ficam fora do
   `data-tela` que o teste das capturas varre, e um nome velho deixaria o vídeo sem tocar); e o texto
   visível não diz mais "quatro jogos".

**Alternativas consideradas.**
- *Só acrescentar o cartão do Xadrez e manter o hub e o desafio da 1.4.0:* o site mostraria um hub
  de quatro jogos logo abaixo de um título que fala de cinco.
- *Cinco colunas no computador:* cada cartão ficaria com ~186 px, e as descrições quebrariam em seis
  ou sete linhas.
- *Desenhar no Claude Design antes:* como em 11/11, só peças que o site já tinha; a única mudança de
  arranjo é a grade 3 + 2, perguntada ao dono junto com a página local.

## 2026-12-01 — Alemão e francês no backend (spec 013 do app, bloco D)

**Contexto.** A 1.6.1 do app ganha o alemão e o francês. O backend escrevia a lista
"pt, en, es" em sete lugares, e um idioma esquecido num dicionário cairia calado em
português ou no inglês.

**Decisão.** Uma fonte única, `api/nucleo/idiomas.py` (`IdiomaSuportado`,
`IDIOMAS_DO_APP`), com cinco idiomas; perfil, aceite legal, `Accept-Language`, tópicos
de notificação, envio por tópico, página de baixar e frases da reação derivam dela. As
frases e a página de `de`/`fr` nascem como cópia do inglês (a tradução é a T076/T077). A
mudança é aditiva: `pt`, `en` e `es` respondem como antes. A `legal/1.0/` não mudou, travada por SHA-256
(`test_legal_1_0_imutavel.py`); a 1.1 e o `api/legal/rotas.py` ficam para a T116.

**Alternativas consideradas.** Derivar cada lista da outra sem módulo novo (recusado: o
`Literal` é o que dá o 422 com a lista dos aceitos, e precisa de um dono só).

**Observação.** Quatro testes antigos usavam `de`/`fr` como "idioma que não temos" ou
fixavam os três tópicos (`test_dependencias`, `test_site`, `test_notificacoes`,
`test_notificacao_de_reacao`): só essas linhas mudaram (o italiano no lugar de `de`/`fr`,
e os cinco tópicos). A suíte inteira: 5.584 passaram, 41 pulados.

## 2026-12-01 — Os selos das lojas em alemão e francês (spec 013 do app)

**Contexto.** A página de baixar em `de` e `fr` não tinha selo próprio e usava o inglês. O
dono pediu os localizados.

**Decisão.** Os selos oficiais, das mesmas origens de 04/08: Apple pela ferramenta oficial
(`tools.applemediaservices.com`, que hoje redireciona para
`toolbox.marketingtools.apple.com`, variante preta, `de-de` e `fr-fr`, o SVG como veio) e
Google (`play.google.com/intl/en_us/badges/static/images/badges/<idioma>_badge_web_generic.png`,
só redimensionado de 646x250 para 269x104, o tamanho dos outros). O selo francês da Apple é
mais largo (126,5 x 40 contra 119,7 x 40); a página já define só a altura, e a largura
acompanha. Cadeado: `test_a_pagina_de_cada_idioma_tem_os_selos_dele`.

## 2026-12-02 — O legal 1.1 no disco, e a versão vigente escolhida por variável (spec 013 do app)

**Contexto.** A 1.1 dos textos legais (alemão e francês incluídos, o item 1 com o desenvolvedor)
foi aprovada pelo dono em 02/12/2026. Só pode **valer** depois de o backend estar no `prd` e
de a virada ser decidida; mas a pasta tem de existir antes, para o `des` provar. Antes disso
a versão vigente era a mais alta que existisse no disco, e criar `legal/1.1/` a faria valer
na hora, no `prd` também.

**Decisão.** (1) `legal/1.1/{pt,en,es,de,fr}/{termos,privacidade,exclusao-conta}.md` entra no
disco. (2) A versão vigente passa a poder ser **forçada** pela variável de ambiente
`LEGAL_VERSAO_VIGENTE` (`api/legal/rotas.py`, `versao_forcada_do_ambiente`); sem ela, vale a
mais alta no disco, como sempre. Uma versão forçada sem pasta aborta a subida com a lista do
que existe. (3) O `prd` sobe com `LEGAL_VERSAO_VIGENTE=1.0` até a virada (passo 3 do
`guia-producao.md` §3 da spec 013); o `des` roda sem ela e mostra a 1.1. (4) A moldura HTML (o
`<p class="app">` com os títulos das lojas) vale só na 1.0; o seletor de idioma mostra só os
idiomas que a pasta da versão tem. (5) `conftest.py` na raiz faz `os.environ.setdefault` da
variável em `1.0`, para a suíte de antes (que fala da 1.0) continuar valendo sem mudança
(SC-006); na virada o valor passa a `1.1`.

**Alternativas consideradas.** Criar a `1.1` só na hora da virada (recusado: o `des` não
provaria nada antes, e o texto não passaria pela revisão de quem lê o disco); um arquivo de
configuração versionado em vez da variável (recusado: a virada é uma decisão de operação,
reversível sem deploy, como o `ENV_VERSAO_VIGENTE` já deixa).

**Observação.** `test_legal_1_0_imutavel.py` segue travando a 1.0 por SHA-256; os testes
novos são `test_legal_versao_vigente.py`, `test_legal_referencias.py` e `test_legal_1_1.py`.

## 2026-12-15 — A calibração do mate do xadrez refeita para o motor 0.12.0

**Contexto.** O log do job do `des`, trazido pelo dono para outra conferência, mostrava a cada sorteio
*"acervo inteiro, sem calibracao: calibrada com o motor rust_0.10.0, e o de hoje e rust_0.12.0"*. O
motor do xadrez subiu para a 0.11.0 (23/11) e a 0.12.0 (24/11) e a calibração de 21/11 não foi refeita;
o sorteio voltou ao acervo inteiro, como projetado. No `des`, o mate de 21/12 saiu fora da escada (a
Pita 0/20 contra o Magno, nenhum dos 12 candidatos coube). A `main` tem os mesmos dois arquivos. Por
leitura do `prd` em 15/12: sete desafios de xadrez gerados desde o lançamento, **nenhum de mate**, então
o defeito não chegou a ninguém.

**Decisão.** Refazer a medição (`scripts/calibrar_mate_xadrez.py`, rodado pelo dono) e versionar o
resultado. Problemas na escada, de 2 500:

| adversário | motor 0.10.0 | motor 0.12.0 | em comum |
|---|---|---|---|
| Cacau | 68 | 460 | 22 |
| Pita | 174 | 200 | 54 |
| Tex | 354 | 423 | 128 |
| Magno | 52 | 58 | 6 |

Quase nada é comum às duas: a lista antiga não servia para o motor de hoje, e ignorá-la estava certo.

**Alternativas consideradas.** Aceitar a calibração de outra versão do motor, com aviso: a coluna "em
comum" mostra por que não.

⚠️ **Motor novo do xadrez, calibração nova**: entra na lista de quem subir a versão do crate.

## 2026-12-16 - A semente do desafio vai no replay do quadro (spec 014, T108)

**Contexto.** O Raio-X do aplicativo refaz a partida de quem jogou e a do gabarito a partir da posição
inicial e dos lances. No gamão isso não basta: os dados de cada vez saem da semente publicada, e o log
do quadro traz só os movimentos.

**Decisão.** `nu_semente` entra na `SQL_DIA_DO_DESAFIO` e no `ContextoDoQuadro`, e o replay ganha o campo
`semente`, nos dois ramos (quem jogou e o gabarito), em todos os jogos. É aditivo: o aplicativo antigo
ignora o campo, e o novo, sem ele, não mostra o replay do gamão em vez de mostrar dados inventados.

**Alternativas.** Mandar os dados vez a vez pediria uma consulta a mais nas tabelas do gamão, com um ramo
por jogo numa rota que hoje não conhece jogo nenhum.

**Não é segredo novo:** o desafio publicado já leva a semente ao aparelho de quem o joga.

## 2026-12-22 — O site com o Gamão: seis jogos, o texto da v9 e as telas da 1.7.0

**Contexto.** A 1.7.0 está no ar nas duas lojas, e o site (`site/index.html`) ainda falava de cinco
jogos, com o hub, o desafio e o vídeo da 1.6.0.

**Decisão** (pedido do dono, 22/12/2026, direto na `main`, sem branch própria). O mesmo caminho da
entrada de 27/11/2026:
1. **O texto sai das fichas da v9** (`arena-sagaz-frontend/specs/014-jogo-gamao/textos-fichas-lojas.md`),
   nos 3 idiomas: "Seis clássicos", o gamão no hero, no desafio do dia e no rodapé, e "os seis jogos" no
   "Sem internet" e no FAQ. O FAQ ganhou "Nunca joguei gamão. Dá para aprender?", com a resposta das
   novidades da App Store. O cartão do Gamão nomeia Cacau, Pita e Tex, porque o Magno não joga; há teste.
2. **O cartão do Gamão é o terceiro**, na ordem da descrição curta das fichas (Xadrez, Damas, Gamão): o
   Xadrez segue na frente, e a novidade fecha a primeira linha. A grade passa a 3 + 3 sem mudar o CSS.
3. **Telas e vídeo da 1.7.0, com nomes novos** (o cache é de 1 dia), das capturas cruas de iOS de
   21/12/2026 (1320x2868 → 440x956, WebP 82): `jogo_gamao`, `desafio_gamao`, `vitrine_arena[_escuro]` (o
   hub de seis jogos, também o pôster) e `previa_gamao_<idioma>.mp4` (886x1920, 26,5 s, ~5 MB). As telas
   dos rivais e do ranking não mudaram e ficaram.
4. **As peças da 1.6.0 foram arquivadas** em `site/_arquivo/site_1.6.0_dez2026/` pelo `mover_com_log.ps1`.
5. **Correção no caminho:** o site ainda dizia que o app tem três idiomas. São cinco desde a 1.6.1
   (alemão e francês); o FAQ e o bloco "Claro ou escuro" foram corrigidos.

**Alternativas consideradas.** *Pôr o Gamão em primeiro, como o hub do app:* o Xadrez é o jogo mais
procurado e abre as fichas, e site e loja têm de contar a mesma história. *Traduzir a página para o alemão
e o francês agora:* é outro trabalho (selos, telas e textos próprios), fora deste pedido.

---

## 2026-12-22 — O mês escolhido no Histórico e as partidas terminadas por jogo (spec 015 do app, T006 a T009)

**Contexto.** Na 1.8.0 a tela do Histórico do Desafio do Dia ganha setas de mês, e o convite do
tutorial aparece para quem terminou menos de 3 partidas do jogo. A rota do mês só respondia o atual, e o
servidor só contava vitórias.

**Decisão.** Dois acréscimos, sem migração:
1. **`GET /v1/desafios/meu-mes?mes=AAAA-MM`**, com o campo novo `primeiro_mes` (o mês do primeiro
   desafio aprovado e publicado até hoje). O corte é o menor entre o fim do mês e hoje: nenhum dia futuro
   sai. `422 mes_invalido` para o malformado e o vazio; `404 mes_sem_desafio`, com o mesmo corpo, para o
   mês que vem e para antes do primeiro, porque uma resposta diferente contaria que já há algo aprovado.
2. **`partidas_terminadas_por_jogo`** na progressão, nas duas saídas: a `concluida` em qualquer modo, mais
   a do desafio **resolvido**. Pelo status, quem para no objetivo parece ter largado a partida.

**A prova de que a 1.7.0 não sente.** `tests/unitarios/corpos_da_1_7_0.py` guarda a resposta da rota
gravada antes da mudança; sem `mes`, ela é a mesma, caractere a caractere, com um campo a mais no fim.

**Alternativas recusadas.** *Validar o mês pelo `Query` do FastAPI:* o `422` dele não traz `codigo`, que é
o que o app lê. *Tratar `?mes=` vazio como o mês atual:* esconderia um defeito do app. *Contar as
terminadas pelo status:* somaria a tentativa largada, ou perderia o desafio resolvido.

---

## 2026-12-23 — O registro de uso do tutorial (spec 015 do app, T052 a T056)

**Contexto.** A 1.8.0 leva o tutorial no tabuleiro aos seis jogos, e o dono quer saber se ele funciona:
quem aceita o convite, até que passo vai e onde para. Na 1.7.0 isso ia no `js_extra` da partida do gamão,
que só sobe com conta: o convidado, a resposta que mais interessa, ficava de fora.

**Decisão.** A tabela `log.tb005_uso_tutorial` (migração `0044`, validada pelo dono em 23/12/2026) e
`POST /v1/tutoriais/usos`, no módulo `api/tutoriais/`:
1. **A linha é do aparelho que a criou.** O identificador nasce no app, e o reenvio cai na mesma linha: fica
   o maior passo e o maior tempo de cada passo, e só o `INSERT` escreve a pessoa. A exclusão de conta a
   esvazia, e um reenvio atrasado não a traz de volta.
2. **Token que não vale é `401`**, e não convidado como nas outras rotas de conta opcional: aqui isso
   gravaria sem pessoa, para sempre, a linha de uma conta. O app guarda a linha e tenta depois.
3. **O que o banco recusaria sai como `422`.** O app descarta um `422` e reenvia um `500`. Isso vale também
   para escrever a recusa: o `422` padrão do FastAPI repete o valor recusado e estoura com um `NaN` ou um
   emoji cortado. Por isso a rota tem uma `APIRoute` própria, que diz o lugar e não o valor.

⚠️ **A `0044` vem antes do deploy**, no `des` e no `prd`: sem a tabela, a exclusão de conta quebra.

**A prova no Postgres.** Os testes rodam o upsert num SQLite, com seis trechos trocados. O que é só do
Postgres (a junção dos JSON, `GREATEST`, `LEAST`) roda no `des` pelo `scripts/conferir_uso_do_tutorial.py`, que
importa as mesmas expressões e as aplica a duas linhas escritas num `SELECT` só-leitura. Com a `0044` no `des`
(24/12/2026), o `--transacao-desfeita` do mesmo script roda o upsert inteiro e a exclusão de conta, e desfaz tudo.

**Alternativas recusadas.** *Trocar o `422` da API inteira:* muda a resposta de rotas publicadas sem
necessidade. *Uma tabela filha para o tempo por passo:* até 20 linhas por uso para uma pergunta só, que
`jsonb_each_text` responde.
